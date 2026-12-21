import re
import secrets
import uuid
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authentication.models import (
    AuditEvent,
    KeyListEntry,
    PendingPairing,
    User,
)
from common.auth import BearerAuthenticationError, verify_bearer
from common.codes import hash_code, verify_code
from common.errors import error_response
from common.phone import InvalidPhoneNumber, normalize_phone_number
from common.protocols import SmsDeliveryError
from common.signatures import validate_request_metadata, verify_request_signature
from messaging import get_sms_sender

from .models import Claim, SmsChallenge
from .rate_limits import (
    admit_start,
    clear_attempts,
    is_blocked,
    record_wrong_attempt,
)
from .services import queue_key_alert, resolve_pairing


NO_REGISTRATION_MESSAGE = (
    "No registration found for this number. Please visit the counseling office."
)
CHALLENGE_NOT_FOUND_MESSAGE = "Challenge not found."
INVALID_CODE_MESSAGE = "The code is incorrect."
CHALLENGE_BLOCKED_MESSAGE = "Too many incorrect attempts. Request a new code."
CHALLENGE_NOT_CONFIRMED_MESSAGE = "The challenge has not been confirmed."
USERNAME_TAKEN_MESSAGE = "This username is already taken."
WEAK_PASSWORD_MESSAGE = "Choose a stronger password."
CHALLENGE_TTL = timedelta(minutes=10)


class StartClaimSerializer(serializers.Serializer):
    phone_number = serializers.CharField(max_length=32)

    def validate_phone_number(self, value):
        try:
            return normalize_phone_number(value)
        except InvalidPhoneNumber as exc:
            raise serializers.ValidationError(
                "Enter a valid phone number."
            ) from exc


class ConfirmClaimSerializer(serializers.Serializer):
    challenge_id = serializers.UUIDField()
    code = serializers.RegexField(r"^[0-9]{6}$")


class ChallengeIdSerializer(serializers.Serializer):
    challenge_id = serializers.UUIDField()


class ActivateClaimSerializer(serializers.Serializer):
    challenge_id = serializers.UUIDField()
    username = serializers.CharField(max_length=32)
    password = serializers.CharField(max_length=128, trim_whitespace=False)
    device_key_public = serializers.CharField(max_length=4096, allow_blank=False)
    approval_key_public = serializers.CharField(max_length=4096, allow_blank=False)
    share_public_key = serializers.RegexField(
        r"^age1[a-z0-9]{20,}$",
        required=False,
        max_length=256,
    )

    def validate_username(self, value):
        normalized = value.strip().lower()
        if not re.fullmatch(r"[a-z][a-z0-9_]{2,29}", normalized):
            raise serializers.ValidationError("Enter a valid username.")
        return normalized


def _client_address(request):
    return request.META.get("REMOTE_ADDR", "")


def _get_live_challenge(challenge_id, *, lock=False):
    queryset = SmsChallenge.objects.using("claims")
    if lock:
        queryset = queryset.select_for_update()
    return queryset.filter(
        pk=challenge_id,
        expires_at__gt=timezone.now(),
    ).first()


def _get_live_claim(challenge):
    return (
        Claim.objects.using("claims")
        .filter(
            type=challenge.claim_type,
            phone_number=challenge.phone_number,
            expires_at__gt=timezone.now(),
        )
        .first()
    )


def _signature_error(request, public_key=None):
    if not hasattr(request, "m3_request_id"):
        metadata_error = validate_request_metadata(request)
        if metadata_error == "stale_request":
            return error_response(
                "stale_request",
                "The request is stale.",
                status.HTTP_400_BAD_REQUEST,
            )
        if metadata_error:
            return error_response(
                "invalid_signature",
                "A valid request signature is required.",
                status.HTTP_400_BAD_REQUEST,
            )
    if not public_key or not verify_request_signature(
        request,
        public_key,
    ):
        return error_response(
            "invalid_signature",
            "A valid request signature is required.",
            status.HTTP_400_BAD_REQUEST,
        )
    return None


def _is_username_conflict(exc):
    cause = exc.__cause__
    constraint_name = getattr(getattr(cause, "diag", None), "constraint_name", None)
    if constraint_name == "account_username_key":
        return True
    return "account.username" in str(cause or exc)


class StartClaimView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        serializer = StartClaimSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response(
                "invalid_phone",
                "Enter a valid phone number.",
                status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        phone_number = serializer.validated_data["phone_number"]
        if not admit_start(phone_number, _client_address(request)):
            return error_response(
                "rate_limited",
                "Too many requests. Please wait and try again.",
                status.HTTP_429_TOO_MANY_REQUESTS,
            )

        now = timezone.now()
        claim = None
        for claim_type in (
            Claim.ClaimType.REGISTRATION,
            Claim.ClaimType.EMERGENCY_CONTACT,
        ):
            candidate = (
                Claim.objects.using("claims")
                .filter(
                    type=claim_type,
                    phone_number=phone_number,
                    expires_at__gt=now,
                )
                .first()
            )
            if claim is None and candidate is not None:
                claim = candidate

        if claim is None:
            return error_response(
                "no_registration",
                NO_REGISTRATION_MESSAGE,
                status.HTTP_404_NOT_FOUND,
            )

        challenge_id = uuid.uuid4()
        code = f"{secrets.randbelow(1_000_000):06d}"
        challenge = SmsChallenge.objects.using("claims").create(
            id=challenge_id,
            phone_number=phone_number,
            claim_type=claim.type,
            code_hash=hash_code(code),
            expires_at=now + CHALLENGE_TTL,
        )

        try:
            get_sms_sender().send(
                phone_number,
                f"Your verification code is {code}. It expires in 10 minutes.",
            )
        except SmsDeliveryError:
            SmsChallenge.objects.using("claims").filter(pk=challenge.id).delete()
            return error_response(
                "server_error",
                "Something went wrong. Please try again.",
                status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {"challenge_id": str(challenge_id)},
            status=status.HTTP_200_OK,
        )


class ConfirmClaimView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        serializer = ConfirmClaimSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response(
                "validation_error",
                "Please correct the supplied fields.",
                status.HTTP_400_BAD_REQUEST,
            )

        challenge_id = serializer.validated_data["challenge_id"]
        code = serializer.validated_data["code"]
        challenge = _get_live_challenge(challenge_id)
        if challenge is None or _get_live_claim(challenge) is None:
            return error_response(
                "challenge_not_found",
                CHALLENGE_NOT_FOUND_MESSAGE,
                status.HTTP_404_NOT_FOUND,
            )

        if challenge.confirmed:
            return error_response(
                "challenge_not_found",
                CHALLENGE_NOT_FOUND_MESSAGE,
                status.HTTP_404_NOT_FOUND,
            )

        if is_blocked(str(challenge_id)):
            return error_response(
                "challenge_blocked",
                CHALLENGE_BLOCKED_MESSAGE,
                status.HTTP_423_LOCKED,
            )

        if not verify_code(code, challenge.code_hash):
            if record_wrong_attempt(str(challenge_id)):
                return error_response(
                    "challenge_blocked",
                    CHALLENGE_BLOCKED_MESSAGE,
                    status.HTTP_423_LOCKED,
                )
            return error_response(
                "invalid_code",
                INVALID_CODE_MESSAGE,
                status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic(using="claims"):
            locked = _get_live_challenge(challenge_id, lock=True)
            claim = _get_live_claim(locked) if locked is not None else None
            if locked is None or locked.confirmed or claim is None:
                return error_response(
                    "challenge_not_found",
                    CHALLENGE_NOT_FOUND_MESSAGE,
                    status.HTTP_404_NOT_FOUND,
                )
            ec_phone_number = claim.ec_phone_number
            locked.confirmed = True
            locked.save(using="claims", update_fields=("confirmed",))

        clear_attempts(str(challenge_id))
        return Response(
            {
                "claim_type": challenge.claim_type,
                "ec_phone_number": ec_phone_number,
            },
            status=status.HTTP_200_OK,
        )


class ActivateClaimView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        serializer = ActivateClaimSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response(
                "validation_error",
                "Please correct the supplied fields.",
                status.HTTP_400_BAD_REQUEST,
            )
        values = serializer.validated_data
        signature_error = _signature_error(
            request,
            values["device_key_public"],
        )
        if signature_error:
            return signature_error

        challenge = _get_live_challenge(values["challenge_id"])
        if challenge is None or not challenge.confirmed:
            return error_response(
                "challenge_not_confirmed",
                CHALLENGE_NOT_CONFIRMED_MESSAGE,
                status.HTTP_400_BAD_REQUEST,
            )

        try:
            validate_password(
                values["password"],
                user=User(username=values["username"]),
            )
        except DjangoValidationError:
            return error_response(
                "weak_password",
                WEAK_PASSWORD_MESSAGE,
                status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        account_id = uuid.uuid4()
        try:
            with transaction.atomic(using="claims"):
                locked_challenge = _get_live_challenge(
                    values["challenge_id"],
                    lock=True,
                )
                claim = (
                    Claim.objects.using("claims")
                    .select_for_update()
                    .filter(
                        type=locked_challenge.claim_type if locked_challenge else "",
                        phone_number=locked_challenge.phone_number if locked_challenge else "",
                        expires_at__gt=timezone.now(),
                    )
                    .first()
                )
                if (
                    locked_challenge is None
                    or not locked_challenge.confirmed
                    or claim is None
                ):
                    return error_response(
                        "challenge_not_confirmed",
                        CHALLENGE_NOT_CONFIRMED_MESSAGE,
                        status.HTTP_400_BAD_REQUEST,
                    )

                is_contact = claim.type == Claim.ClaimType.EMERGENCY_CONTACT
                if is_contact and "share_public_key" not in values:
                    return error_response(
                        "validation_error",
                        "A share public key is required for an emergency contact.",
                        status.HTTP_400_BAD_REQUEST,
                    )
                if not is_contact and "share_public_key" in values:
                    return error_response(
                        "validation_error",
                        "A share public key is not allowed for this claim.",
                        status.HTTP_400_BAD_REQUEST,
                    )
                if User.objects.using("claims").filter(
                    username=values["username"],
                ).exists():
                    return error_response(
                        "username_taken",
                        USERNAME_TAKEN_MESSAGE,
                        status.HTTP_409_CONFLICT,
                    )

                account = User.objects.using("claims").create(
                    id=account_id,
                    username=values["username"],
                    password=make_password(values["password"]),
                    type=(
                        User.AccountType.EMERGENCY_CONTACT
                        if is_contact
                        else User.AccountType.STUDENT
                    ),
                    account_expiry_date=claim.account_expiry_date,
                    device_key_public=values["device_key_public"],
                    approval_key_public=values["approval_key_public"],
                )

                if is_contact:
                    KeyListEntry.objects.using("claims").create(
                        account_id=account.id,
                        public_key=values["share_public_key"],
                        active=True,
                    )
                    AuditEvent.objects.using("claims").create(
                        kind=AuditEvent.Kind.KEY_LIST_ADDED,
                        account_id=account.id,
                    )
                    queue_key_alert("added")

                if claim.pairing_value:
                    PendingPairing.objects.using("claims").create(
                        account_id=account.id,
                        pairing_value=claim.pairing_value,
                    )
                    resolve_pairing(account, claim.pairing_value)

                challenge_id = locked_challenge.id
                claim.delete(using="claims")
                locked_challenge.delete(using="claims")
                clear_attempts(str(challenge_id))
        except IntegrityError as exc:
            if not _is_username_conflict(exc):
                raise
            return error_response(
                "username_taken",
                USERNAME_TAKEN_MESSAGE,
                status.HTTP_409_CONFLICT,
            )

        return Response(status=status.HTTP_201_CREATED)


class LinkExistingClaimView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        if set(request.data) != {"challenge_id"}:
            return error_response(
                "validation_error",
                "Please correct the supplied fields.",
                status.HTTP_400_BAD_REQUEST,
            )
        serializer = ChallengeIdSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response(
                "validation_error",
                "Please correct the supplied fields.",
                status.HTTP_400_BAD_REQUEST,
            )

        try:
            account = verify_bearer(request, "claims")
        except BearerAuthenticationError:
            return error_response(
                "unauthorized",
                "Authentication is required.",
                status.HTTP_401_UNAUTHORIZED,
            )
        signature_error = _signature_error(request, account.device_key_public)
        if signature_error:
            return signature_error

        with transaction.atomic(using="claims"):
            account = (
                User.objects.using("claims")
                .select_for_update()
                .filter(pk=account.pk)
                .first()
            )
            challenge = _get_live_challenge(
                serializer.validated_data["challenge_id"],
                lock=True,
            )
            claim = (
                Claim.objects.using("claims")
                .select_for_update()
                .filter(
                    type=challenge.claim_type if challenge else "",
                    phone_number=challenge.phone_number if challenge else "",
                    expires_at__gt=timezone.now(),
                )
                .first()
            )
            if (
                account is None
                or challenge is None
                or not challenge.confirmed
                or claim is None
            ):
                return error_response(
                    "challenge_not_confirmed",
                    CHALLENGE_NOT_CONFIRMED_MESSAGE,
                    status.HTTP_400_BAD_REQUEST,
                )
            if (
                account.type != User.AccountType.EMERGENCY_CONTACT
                or claim.type != Claim.ClaimType.EMERGENCY_CONTACT
            ):
                return error_response(
                    "wrong_claim_type",
                    "This claim cannot be linked to the signed-in account.",
                    status.HTTP_403_FORBIDDEN,
                )

            if claim.pairing_value:
                PendingPairing.objects.using("claims").create(
                    account_id=account.id,
                    pairing_value=claim.pairing_value,
                )
                resolve_pairing(account, claim.pairing_value)

            challenge_id = challenge.id
            claim.delete(using="claims")
            challenge.delete(using="claims")
            clear_attempts(str(challenge_id))
        return Response(status=status.HTTP_200_OK)


@api_view(["GET"])
def last_code(request):
    if settings.DJANGO_ENV != "test":
        return error_response("not_found", "Not found.", status.HTTP_404_NOT_FOUND)

    from messaging import get_sms_sender

    phone_number = request.GET.get("phone", "")
    messages = getattr(get_sms_sender(), "messages", ())
    for message in reversed(messages):
        if message.to_e164 == phone_number:
            match = re.search(r"\b([0-9]{6})\b", message.text)
            if match:
                return Response({"code": match.group(1)}, status=status.HTTP_200_OK)
    return error_response("not_found", "Not found.", status.HTTP_404_NOT_FOUND)
