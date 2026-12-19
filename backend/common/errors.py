from rest_framework import status
from rest_framework.response import Response


def error_response(code, message, status_code):
    return Response(
        {"error": {"code": code, "message": message}},
        status=status_code,
    )


def api_exception_handler(exc, context):
    from rest_framework.views import exception_handler

    response = exception_handler(exc, context)
    if response is None:
        return None
    code = getattr(exc, "default_code", "invalid_request")
    message = "The request could not be completed."
    response.data = {"error": {"code": str(code), "message": message}}
    return response
