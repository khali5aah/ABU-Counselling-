import hashlib
import re
from datetime import datetime, timezone

from rest_framework import status

from apps.authentication.models import AuthToken, User


class BearerAuthenticationError(Exception):
    pass


def verify_bearer(request, using):
    authorization = request.headers.get("Authorization", "")
    match = re.fullmatch(r"Bearer ([A-Za-z0-9_-]{32,})", authorization)
    if not match:
        raise BearerAuthenticationError

    token_hash = hashlib.sha256(match.group(1).encode("ascii")).hexdigest()
    token = AuthToken.objects.using(using).filter(token_hash=token_hash).first()
    if token is None or token.expires_at <= datetime.now(timezone.utc):
        raise BearerAuthenticationError
    try:
        return User.objects.using(using).get(pk=token.account_id)
    except User.DoesNotExist as exc:
        raise BearerAuthenticationError from exc


def bearer_error_response():
    from common.errors import error_response

    return error_response("unauthorized", "Authentication is required.", status.HTTP_401_UNAUTHORIZED)
