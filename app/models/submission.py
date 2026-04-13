from typing import Any

from pydantic import BaseModel, field_validator


# ---------------------------------------------------------------------------
# Submission Schemas
# ---------------------------------------------------------------------------
class SubmissionCreate(BaseModel):
    """Schema for submitting a new form."""

    form_id: str
    form_name: str
    submission_date: str
    submitted_by: str
    form_data: dict[str, Any]

    @field_validator("form_id", mode="before")
    @classmethod
    def coerce_form_id(cls, v: Any) -> str:
        """Accept int or str from the UI and always store as string."""
        return str(v)


class StatusUpdate(BaseModel):
    """Schema for approving / rejecting a submission."""

    status: str  # "Approved" | "Rejected" | "Cancelled"
    approved_by: str
    comments: str | None = None
