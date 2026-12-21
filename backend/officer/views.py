import hashlib
import hmac
import os
import secrets
import uuid
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from officer.models import (
    ClaimInsert,
    OfficerSession,
    OfficerUser,
    RegistryPerson,
)
from common.errors import error_response
from common.phone import InvalidPhoneNumber, normalize_phone_number
from common.protocols import SmsDeliveryError
from claims.services import expire_expired_claims


SESSION_COOKIE = "officer_session"
CSRF_COOKIE = "officer_csrf"
SESSION_SECONDS = 30 * 60
DUMMY_PASSWORD_HASH = make_password("m3-officer-dummy-password")
CLAIM_ALREADY_WAITING_MESSAGE = "a claim of this type is already waiting for this number"


def _token_hash(token):
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def _csrf_token(token):
    return hmac.new(
        settings.SECRET_KEY.encode("utf-8"),
        f"officer-csrf:{token}".encode("ascii"),
        hashlib.sha256,
    ).hexdigest()


def _no_store(response):
    response["Cache-Control"] = "no-store"
    response["Vary"] = "Cookie"
    return response


def _set_session_cookies(response, raw_token, csrf_token):
    response.set_cookie(
        SESSION_COOKIE,
        raw_token,
        max_age=SESSION_SECONDS,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="Strict",
        path="/officer/api/v1/",
    )
    response.set_cookie(
        CSRF_COOKIE,
        csrf_token,
        max_age=SESSION_SECONDS,
        httponly=False,
        secure=settings.COOKIE_SECURE,
        samesite="Strict",
        path="/",
    )


def _validation_error():
    return error_response(
        "validation_error",
        "Please correct the supplied fields.",
        status.HTTP_422_UNPROCESSABLE_ENTITY,
    )


class StaffLoginSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=64)
    password = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)

    def validate_username(self, value):
        return value.strip().lower()


class StaffLoginView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        serializer = StaffLoginSerializer(data=request.data)
        if not serializer.is_valid():
            return _no_store(
                error_response(
                    "invalid_credentials",
                    "Invalid username or password.",
                    status.HTTP_401_UNAUTHORIZED,
                )
            )

        data = serializer.validated_data
        officer = (
            OfficerUser.objects.using("officer")
            .filter(username=data["username"])
            .first()
        )
        password_valid = check_password(
            data["password"],
            officer.password_hash if officer else DUMMY_PASSWORD_HASH,
        )
        if officer is None or not officer.is_active or not password_valid:
            return _no_store(
                error_response(
                    "invalid_credentials",
                    "Invalid username or password.",
                    status.HTTP_401_UNAUTHORIZED,
                )
            )

        raw_token = secrets.token_urlsafe(32)
        csrf_token = _csrf_token(raw_token)
        OfficerSession.objects.using("officer").create(
            token_hash=_token_hash(raw_token),
            officer_user_id=officer.id,
            expires_at=timezone.now() + timedelta(seconds=SESSION_SECONDS),
        )
        response = Response(
            {"account_type": "officer", "csrf_token": csrf_token},
            status=status.HTTP_200_OK,
        )
        _set_session_cookies(response, raw_token, csrf_token)
        return _no_store(response)


class OfficerAPIView(APIView):
    authentication_classes = []
    permission_classes = []

    def get_session(self, request, *, unsafe):
        raw_token = request.COOKIES.get(SESSION_COOKIE, "")
        if not raw_token:
            return None, None, error_response(
                "unauthorized",
                "Authentication is required.",
                status.HTTP_401_UNAUTHORIZED,
            )
        session = (
            OfficerSession.objects.using("officer")
            .select_related("officer_user")
            .filter(token_hash=_token_hash(raw_token))
            .first()
        )
        now = timezone.now()
        if (
            session is None
            or session.expires_at <= now
            or not session.officer_user.is_active
        ):
            if session is not None:
                session.delete(using="officer")
            return None, None, error_response(
                "unauthorized",
                "Authentication is required.",
                status.HTTP_401_UNAUTHORIZED,
            )

        expected_csrf = _csrf_token(raw_token)
        if unsafe and not hmac.compare_digest(
            expected_csrf,
            request.headers.get("X-CSRF-Token", ""),
        ):
            return None, None, error_response(
                "unauthorized",
                "Authentication is required.",
                status.HTTP_403_FORBIDDEN,
            )

        expires_at = now + timedelta(seconds=SESSION_SECONDS)
        OfficerSession.objects.using("officer").filter(pk=session.pk).update(
            expires_at=expires_at,
        )
        session.expires_at = expires_at
        request.officer_session = session
        request.officer_raw_token = raw_token
        return session, raw_token, None

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        _no_store(response)
        raw_token = getattr(request, "officer_raw_token", None)
        session = getattr(request, "officer_session", None)
        if raw_token and session:
            _set_session_cookies(response, raw_token, _csrf_token(raw_token))
        if getattr(request, "clear_officer_cookies", False):
            response.delete_cookie(
                SESSION_COOKIE,
                path="/officer/api/v1/",
                samesite="Strict",
            )
            response.delete_cookie(CSRF_COOKIE, path="/", samesite="Strict")
        return response


class StaffLogoutView(OfficerAPIView):
    def post(self, request):
        session, _, error = self.get_session(request, unsafe=True)
        if error:
            return error
        session.delete(using="officer")
        request.clear_officer_cookies = True
        return Response(status=status.HTTP_204_NO_CONTENT)


class EmergencyContactSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    phone_number = serializers.CharField(max_length=32)
    explained_to_student = serializers.BooleanField()

    def validate_phone_number(self, value):
        try:
            return normalize_phone_number(value)
        except InvalidPhoneNumber as exc:
            raise serializers.ValidationError("Enter a valid phone number.") from exc


class RegistrationSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=255)
    student_id = serializers.CharField(max_length=64)
    phone_number = serializers.CharField(max_length=32)
    account_expiry_date = serializers.DateField()
    emergency_contact = EmergencyContactSerializer(required=False, allow_null=True)

    def validate_full_name(self, value):
        return value.strip()

    def validate_student_id(self, value):
        return value.strip().upper()

    def validate_phone_number(self, value):
        try:
            return normalize_phone_number(value)
        except InvalidPhoneNumber as exc:
            raise serializers.ValidationError("Enter a valid phone number.") from exc

    def validate_account_expiry_date(self, value):
        if value <= timezone.localdate():
            raise serializers.ValidationError("Choose a future expiry date.")
        return value

    def validate_emergency_contact(self, value):
        if value is not None and not value["explained_to_student"]:
            raise serializers.ValidationError("The contact must be explained to the student.")
        return value


def _send_welcome_message(phone_number):
    try:
        from messaging import get_sms_sender
    except ImportError as exc:
        raise SmsDeliveryError("SMS sender is not available.") from exc
    server_host = os.getenv("SERVER_HOST", "localhost")
    text = (
        "You have been registered. Install the app within 7 days and confirm "
        f"your number: http://{server_host}/registered"
    )
    get_sms_sender().send(phone_number, text)


class RegistrationCreateView(OfficerAPIView):
    def post(self, request):
        _, _, error = self.get_session(request, unsafe=True)
        if error:
            return error

        contact_data = request.data.get("emergency_contact")
        if isinstance(contact_data, dict) and contact_data.get("explained_to_student") is not True:
            return error_response(
                "ec_not_explained",
                "Explain the emergency contact to the student first.",
                status.HTTP_400_BAD_REQUEST,
            )

        serializer = RegistrationSerializer(data=request.data)
        if not serializer.is_valid():
            return _validation_error()
        values = serializer.validated_data
        expire_expired_claims(skip_locked=False)
        now = timezone.now()
        claim_expiry = now + timedelta(days=7)
        pairing_value = secrets.token_hex(16) if values.get("emergency_contact") else None
        welcome_result = {"sent": True}

        def send_welcome_after_commit(phone_number):
            try:
                _send_welcome_message(phone_number)
            except SmsDeliveryError:
                welcome_result["sent"] = False

        try:
            with transaction.atomic(using="officer"):
                registry_person = RegistryPerson.objects.using("officer").create(
                    id=uuid.uuid4(),
                    full_name=values["full_name"],
                    student_id=values["student_id"],
                    phone_number=values["phone_number"],
                    ec_name=(
                        values["emergency_contact"]["name"].strip()
                        if values.get("emergency_contact")
                        else None
                    ),
                    ec_phone_number=(
                        values["emergency_contact"]["phone_number"]
                        if values.get("emergency_contact")
                        else None
                    ),
                    role="student",
                    account_expiry_date=values["account_expiry_date"],
                    registered_on=timezone.localdate(),
                )
                ClaimInsert.objects.using("officer").create(
                    id=uuid.uuid4(),
                    type=ClaimInsert.ClaimType.REGISTRATION,
                    phone_number=values["phone_number"],
                    ec_phone_number=(
                        values["emergency_contact"]["phone_number"]
                        if values.get("emergency_contact")
                        else None
                    ),
                    account_expiry_date=values["account_expiry_date"],
                    pairing_value=pairing_value,
                    expires_at=claim_expiry,
                )
                if values.get("emergency_contact"):
                    ClaimInsert.objects.using("officer").create(
                        id=uuid.uuid4(),
                        type=ClaimInsert.ClaimType.EMERGENCY_CONTACT,
                        phone_number=values["emergency_contact"]["phone_number"],
                        pairing_value=pairing_value,
                        expires_at=claim_expiry,
                    )
                transaction.on_commit(
                    lambda: send_welcome_after_commit(values["phone_number"]),
                    using="officer",
                )
        except IntegrityError as exc:
            cause = exc.__cause__
            constraint_name = getattr(getattr(cause, "diag", None), "constraint_name", None)
            if (
                constraint_name == "claim_type_phone_uniq"
                or "claim.type, claim.phone_number" in str(exc)
            ):
                return error_response(
                    "claim_already_waiting",
                    CLAIM_ALREADY_WAITING_MESSAGE,
                    status.HTTP_409_CONFLICT,
                )
            return _validation_error()

        return Response(
            {
                "registry_id": str(registry_person.id),
                "welcome_message_sent": welcome_result["sent"],
            },
            status=status.HTTP_201_CREATED,
        )


class RegistrationSearchSerializer(serializers.Serializer):
    query = serializers.CharField(max_length=128, allow_blank=False)


class RegistrationSearchView(OfficerAPIView):
    def post(self, request):
        _, _, error = self.get_session(request, unsafe=True)
        if error:
            return error
        serializer = RegistrationSearchSerializer(data=request.data)
        if not serializer.is_valid():
            return _validation_error()
        query = serializer.validated_data["query"].strip()
        results = RegistryPerson.objects.using("officer").filter(
            Q(full_name__icontains=query)
            | Q(student_id__icontains=query)
            | Q(phone_number__icontains=query)
        )[:50]
        return Response(
            {"results": [_registry_data(person) for person in results]},
            status=status.HTTP_200_OK,
        )


class RegistryEditSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=255, required=False)
    student_id = serializers.CharField(max_length=64, required=False)
    phone_number = serializers.CharField(max_length=32, required=False)
    ec_name = serializers.CharField(max_length=255, allow_null=True, required=False)
    ec_phone_number = serializers.CharField(max_length=32, allow_null=True, required=False)
    account_expiry_date = serializers.DateField(required=False)

    def validate_full_name(self, value):
        return value.strip()

    def validate_student_id(self, value):
        return value.strip().upper()

    def validate_phone_number(self, value):
        try:
            return normalize_phone_number(value)
        except InvalidPhoneNumber as exc:
            raise serializers.ValidationError("Enter a valid phone number.") from exc

    def validate_ec_phone_number(self, value):
        if value is None:
            return value
        try:
            return normalize_phone_number(value)
        except InvalidPhoneNumber as exc:
            raise serializers.ValidationError("Enter a valid phone number.") from exc

    def validate_account_expiry_date(self, value):
        if value <= timezone.localdate():
            raise serializers.ValidationError("Choose a future expiry date.")
        return value


def _registry_data(person):
    return {
        "registry_id": str(person.id),
        "full_name": person.full_name,
        "student_id": person.student_id,
        "phone_number": person.phone_number,
        "ec_name": person.ec_name,
        "ec_phone_number": person.ec_phone_number,
        "role": person.role,
        "account_expiry_date": person.account_expiry_date.isoformat(),
        "registered_on": person.registered_on.isoformat(),
    }


class RegistryDetailView(OfficerAPIView):
    def _get_person(self, request, registry_id, *, unsafe):
        _, _, error = self.get_session(request, unsafe=unsafe)
        if error:
            return None, error
        try:
            parsed_id = uuid.UUID(str(registry_id))
        except ValueError:
            return None, _validation_error()
        person = (
            RegistryPerson.objects.using("officer")
            .filter(pk=parsed_id)
            .first()
        )
        if person is None:
            return None, _validation_error()
        return person, None

    def get(self, request, registry_id):
        person, error = self._get_person(request, registry_id, unsafe=False)
        if error:
            return error
        return Response(_registry_data(person), status=status.HTTP_200_OK)
    def patch(self, request, registry_id):
        person, error = self._get_person(request, registry_id, unsafe=True)
        if error:
            return error
        serializer = RegistryEditSerializer(data=request.data, partial=True)
        if not serializer.is_valid():
            return _validation_error()
        for field, value in serializer.validated_data.items():
            setattr(person, field, value)
        try:
            person.save(using="officer", update_fields=list(serializer.validated_data))
        except IntegrityError:
            return _validation_error()
        return Response(_registry_data(person), status=status.HTTP_200_OK)
