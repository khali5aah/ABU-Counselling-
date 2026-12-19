import hashlib
import hmac

from django.conf import settings


def hash_code(code):
    secret = settings.HMAC_CODE_SECRET.encode("utf-8")
    return hmac.new(secret, code.encode("utf-8"), hashlib.sha256).hexdigest()


def verify_code(code, expected_hash):
    return hmac.compare_digest(hash_code(code), expected_hash)
