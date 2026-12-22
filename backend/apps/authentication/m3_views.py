import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authentication.models import AuthToken, EcLink, PendingPairing, User
from common.auth import BearerAuthenticationError, verify_bearer
from common.errors import error_response
from common.signatures import validate_request_metadata, verify_request_signature


LOGIN_DUMMY_HASH = make_password("m3-dummy-password")
WRONG_DEVICE_MESSAGE = "This account is registered on another phone. Visit the office to move it."
TOKEN_LIFETIME_SECONDS = 1800


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=64)
    password = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)

    def validate_username(self, value):
        return value.strip().lower()


class LoginView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response(
                "invalid_credentials",
                "Invalid username or password.",
                status.HTTP_401_UNAUTHORIZED,
            )

        data = serializer.validated_data
        account = (
            User.objects.using("platform")
            .filter(username=data["username"])
            .first()
        )
        password_valid = check_password(
            data["password"],
            account.password if account else LOGIN_DUMMY_HASH,
        )
        if account is None or not account.is_active or not password_valid:
            return error_response(
                "invalid_credentials",
                "Invalid username or password.",
                status.HTTP_401_UNAUTHORIZED,
            )

        metadata_error = validate_request_metadata(request)
        if metadata_error == "stale_request":
            return error_response(
                "stale_request",
                "The request is stale.",
                status.HTTP_400_BAD_REQUEST,
            )
        if metadata_error or not verify_request_signature(
            request,
            account.device_key_public,
        ):
            return error_response(
                "wrong_device",
                WRONG_DEVICE_MESSAGE,
                status.HTTP_403_FORBIDDEN,
            )

        raw_token = secrets.token_urlsafe(32)
        expires_at = timezone.now() + timedelta(seconds=TOKEN_LIFETIME_SECONDS)
        AuthToken.objects.using("platform").create(
            token_hash=hashlib.sha256(raw_token.encode("ascii")).hexdigest(),
            account_id=account.id,
            expires_at=expires_at,
        )
        return Response(
            {
                "access_token": raw_token,
                "account_type": account.type,
                "account_expiry_date": (
                    account.account_expiry_date.isoformat()
                    if account.account_expiry_date
                    else None
                ),
                "expires_in": TOKEN_LIFETIME_SECONDS,
            },
            status=status.HTTP_200_OK,
        )


class SignedAccountView(APIView):
    authentication_classes = []
    permission_classes = []

    def get_account(self, request):
        try:
            account = verify_bearer(request, using="platform")
        except BearerAuthenticationError:
            return None, error_response(
                "unauthorized",
                "Authentication is required.",
                status.HTTP_401_UNAUTHORIZED,
            )
        if not verify_request_signature(request, account.device_key_public):
            return None, error_response(
                "invalid_signature",
                "A valid request signature is required.",
                status.HTTP_400_BAD_REQUEST,
            )
        return account, None


class EcStatusView(SignedAccountView):
    def get(self, request):
        account, error = self.get_account(request)
        if error:
            return error

        linked = EcLink.objects.using("platform").filter(
            student_account_id=account.id,
        ).exists()
        if linked:
            state = "linked"
        elif account.ec_setup_failed:
            state = "setup_failed"
        elif PendingPairing.objects.using("platform").filter(
            account_id=account.id,
        ).exists():
            state = "pending"
        else:
            state = "none"
        return Response({"status": state}, status=status.HTTP_200_OK)


class EcStatusAckView(SignedAccountView):
    def post(self, request):
        account, error = self.get_account(request)
        if error:
            return error
        User.objects.using("platform").filter(pk=account.id).update(
            ec_setup_failed=False,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)
