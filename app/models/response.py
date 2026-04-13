from typing import Any

from pydantic import BaseModel


class ApiResponse(BaseModel):
    """Unified response envelope for all API endpoints."""

    statusCode: int
    status: str  # "SUCCESS" | "ERROR"
    data: Any = None
    message: str
