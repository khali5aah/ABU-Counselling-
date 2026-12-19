from django.conf import settings
from django.http import JsonResponse

from common.signatures import validate_request_metadata


def _error(code, message, status):
    return JsonResponse(
        {"error": {"code": code, "message": message}},
        status=status,
    )


class RequestSignatureMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        prefixes = getattr(settings, "SIGNED_PATH_PREFIXES", ())
        if any(request.path.startswith(prefix) for prefix in prefixes):
            request.m3_raw_body = request.body
            if request.path == "/api/v1/auth/login/":
                return self.get_response(request)
            error = validate_request_metadata(request)
            if error == "invalid_signature":
                return _error(error, "A valid request signature is required.", 400)
            if error:
                return _error(error, "The request is stale.", 400)
        return self.get_response(request)
