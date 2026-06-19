from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status


def custom_exception_handler(exc, context):
    """
    Transforms all DRF errors into:
    { "detail": "...", "code": "..." }
    """
    response = exception_handler(exc, context)

    if response is not None:
        data = response.data

        # Already in our format
        if isinstance(data, dict) and "detail" in data and "code" in data:
            return response

        # DRF default: {"detail": ErrorDetail(...)}
        if isinstance(data, dict) and "detail" in data:
            detail = data["detail"]
            code = getattr(detail, "code", "error") if hasattr(detail, "code") else "error"
            response.data = {"detail": str(detail), "code": code}
            return response

        # Field validation errors — flatten first error
        if isinstance(data, dict):
            for field, errors in data.items():
                if isinstance(errors, list) and errors:
                    first = errors[0]
                    code = getattr(first, "code", "validation_error")
                    message = f"{field}: {str(first)}"
                    response.data = {"detail": message, "code": code}
                    return response

        # Fallback
        response.data = {
            "detail": str(data),
            "code": "error",
        }

    return response
