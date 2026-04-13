from fastapi import APIRouter, Query

from app.models.response import ApiResponse
from app.models.submission import StatusUpdate, SubmissionCreate
from app.services.submission_service import (
    get_all_submissions,
    get_submission,
    get_submissions_by_user,
    submit_form,
    update_submission_status,
)

router = APIRouter(tags=["Submissions"])


@router.post("/submit-request", response_model=ApiResponse, status_code=201)
async def create_submission(submission: SubmissionCreate):
    """Submit a new form. Generates a unique request ID and sets status to Pending."""
    return await submit_form(submission)


@router.get("/request", response_model=ApiResponse)
async def list_submissions(user_id: str | None = Query(default=None)):
    """Fetch submissions. Optionally filter by user_id query param."""
    if user_id:
        return await get_submissions_by_user(user_id)
    return await get_all_submissions()


@router.get("/request/{request_id}", response_model=ApiResponse)
async def get_submission_by_id(request_id: str):
    """Fetch a single submission by its request ID."""
    return await get_submission(request_id)


@router.patch("/request/{request_id}/status", response_model=ApiResponse)
async def update_status(request_id: str, status_update: StatusUpdate):
    """Update submission status (Approved / Rejected / Cancelled)."""
    return await update_submission_status(request_id, status_update)
