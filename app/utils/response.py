from http import HTTPStatus
from typing import Any

from app.models.response import ApiResponse


def success(
    data: Any = None,
    message: str = "Request successful",
    status_code: HTTPStatus = HTTPStatus.OK,
) -> ApiResponse:
    """Build a SUCCESS response."""
    return ApiResponse(
        statusCode=status_code.value,
        status="SUCCESS",
        data=data,
        message=message,
    )


def error(
    message: str = "Something went wrong",
    data: Any = None,
    status_code: HTTPStatus = HTTPStatus.INTERNAL_SERVER_ERROR,
) -> ApiResponse:
    """Build an ERROR response."""
    return ApiResponse(
        statusCode=status_code.value,
        status="ERROR",
        data=data,
        message=message,
    )
