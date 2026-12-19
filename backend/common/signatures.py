import base64
import hashlib
import threading
import time
import uuid

from cryptography.exceptions import InvalidSignature, UnsupportedAlgorithm
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec


class ReplayCache:
    def __init__(self):
        self._seen = {}
        self._lock = threading.Lock()

    def consume(self, request_id, request_time, now=None):
        now = int(time.time()) if now is None else now
        try:
            if uuid.UUID(request_id).version != 4 or abs(now - int(request_time)) > 300:
                return False
        except (TypeError, ValueError):
            return False

        with self._lock:
            expired = [key for key, expiry in self._seen.items() if expiry < now]
            for key in expired:
                del self._seen[key]
            if request_id in self._seen:
                return False
            self._seen[request_id] = now + 300
            return True


replay_cache = ReplayCache()


def signed_string(method, path_and_query, body, request_time, request_id):
    body_hash = hashlib.sha256(body).hexdigest()
    return "\n".join(
        (
            method.upper(),
            path_and_query,
            body_hash,
            str(request_time),
            str(request_id),
        )
    )


def validate_request_metadata(request):
    timestamp = request.headers.get("X-Request-Time")
    request_id = request.headers.get("X-Request-Id")
    signature = request.headers.get("X-Signature")
    if not timestamp or not request_id or not signature:
        return "invalid_signature"
    try:
        request_time = int(timestamp)
        parsed_id = uuid.UUID(request_id)
    except (TypeError, ValueError):
        return "invalid_signature"
    if parsed_id.version != 4 or abs(int(time.time()) - request_time) > 300:
        return "stale_request"
    if not replay_cache.consume(request_id, request_time):
        return "stale_request"
    request.m3_signature = signature
    request.m3_request_time = timestamp
    request.m3_request_id = request_id
    return None


def verify_signature(public_key_der_b64, message, signature_b64):
    try:
        public_key_der = base64.b64decode(public_key_der_b64, validate=True)
        signature = base64.b64decode(signature_b64, validate=True)
        key = serialization.load_der_public_key(public_key_der)
        if not isinstance(key, ec.EllipticCurvePublicKey) or key.curve.name != "secp256r1":
            return False
        key.verify(signature, message.encode("utf-8"), ec.ECDSA(hashes.SHA256()))
        return True
    except (ValueError, TypeError, InvalidSignature, UnsupportedAlgorithm):
        return False


def verify_request_signature(request, public_key_der_b64):
    body = (
        request.m3_raw_body
        if hasattr(request, "m3_raw_body")
        else request.body
    )
    message = signed_string(
        request.method,
        request.get_full_path(),
        body,
        request.headers.get("X-Request-Time", ""),
        request.headers.get("X-Request-Id", ""),
    )
    return verify_signature(
        public_key_der_b64,
        message,
        request.headers.get("X-Signature", ""),
    )
