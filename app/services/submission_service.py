from http import HTTPStatus

from boto3.dynamodb.conditions import Key

from app.core.logging_config import get_logger
from app.db.dynamodb import generate_request_id, get_submissions_table, db_available
import app.db.dynamodb as dynamodb_mod
from app.db.mock_store import (
    mock_get_all_submissions,
    mock_get_submission,
    mock_get_submissions_by_user,
    mock_put_submission,
    mock_update_status,
)
from app.models.response import ApiResponse
from app.models.submission import StatusUpdate, SubmissionCreate
from app.utils.response import error, success

logger = get_logger(__name__)

VALID_STATUSES = {"Approved", "Rejected", "Cancelled"}


def _is_db_available() -> bool:
    return dynamodb_mod.db_available


async def submit_form(submission: SubmissionCreate) -> ApiResponse:
    """Save a new form submission to DynamoDB (or mock store) with status=Pending."""

    base_item = {
        "form_id": submission.form_id,
        "form_name": submission.form_name,
        "submission_date": submission.submission_date,
        "submitted_by": submission.submitted_by,
        "form_data": submission.form_data,
    }

    if _is_db_available():
        request_id = generate_request_id()
        item = {**base_item, "request_id": request_id, "status": "Pending"}
        table = get_submissions_table()
        table.put_item(Item=item)
        logger.info("submit_form | dynamo | request_id=%s", request_id)
    else:
        item = mock_put_submission(base_item)
        logger.info("submit_form | mock   | request_id=%s", item["request_id"])

    return success(
        data=item,
        message=f"Submission created with request ID: {item['request_id']}",
        status_code=HTTPStatus.CREATED,
    )


async def get_submission(request_id: str) -> ApiResponse:
    """Fetch a single submission by request_id."""
    logger.info("get_submission | request_id=%s", request_id)

    if _is_db_available():
        table = get_submissions_table()
        response = table.get_item(Key={"request_id": request_id})
        item = response.get("Item")
    else:
        item = mock_get_submission(request_id)

    if not item:
        return error(
            message=f"Submission not found: {request_id}",
            status_code=HTTPStatus.NOT_FOUND,
        )

    return success(data=item, message="Submission fetched successfully")


async def get_all_submissions() -> ApiResponse:
    """Fetch all submissions."""
    logger.info("get_all_submissions called")

    if _is_db_available():
        table = get_submissions_table()
        response = table.scan()
        items = response.get("Items", [])
    else:
        items = mock_get_all_submissions()

    return success(data=items, message=f"Fetched {len(items)} submission(s)")


async def get_submissions_by_user(submitted_by: str) -> ApiResponse:
    """Fetch all submissions for a specific user."""
    logger.info("get_submissions_by_user | submitted_by=%s", submitted_by)

    if _is_db_available():
        table = get_submissions_table()
        response = table.query(
            IndexName="gsi_submitted_by",
            KeyConditionExpression=Key("submitted_by").eq(submitted_by),
        )
        items = response.get("Items", [])
    else:
        items = mock_get_submissions_by_user(submitted_by)

    return success(data=items, message=f"Fetched {len(items)} submission(s) for user: {submitted_by}")


async def update_submission_status(request_id: str, status_update: StatusUpdate) -> ApiResponse:
    """Update the status of a submission (approve / reject / cancel)."""
    if status_update.status not in VALID_STATUSES:
        return error(
            message=f"Invalid status: '{status_update.status}'. Must be one of: {', '.join(VALID_STATUSES)}",
            status_code=HTTPStatus.BAD_REQUEST,
        )

    logger.info(
        "update_submission_status | request_id=%s | status=%s | approved_by=%s",
        request_id,
        status_update.status,
        status_update.approved_by,
    )

    if _is_db_available():
        table = get_submissions_table()

        # Check if submission exists
        existing = table.get_item(Key={"request_id": request_id})
        if not existing.get("Item"):
            return error(
                message=f"Submission not found: {request_id}",
                status_code=HTTPStatus.NOT_FOUND,
            )

        # Build update expression
        update_expr = "SET #s = :status, approved_by = :approved_by"
        expr_values = {
            ":status": status_update.status,
            ":approved_by": status_update.approved_by,
        }
        expr_names = {"#s": "status"}

        if status_update.comments:
            update_expr += ", comments = :comments"
            expr_values[":comments"] = status_update.comments

        response = table.update_item(
            Key={"request_id": request_id},
            UpdateExpression=update_expr,
            ExpressionAttributeNames=expr_names,
            ExpressionAttributeValues=expr_values,
            ReturnValues="ALL_NEW",
        )
        updated_item = response["Attributes"]
    else:
        updated_item = mock_update_status(
            request_id,
            status_update.status,
            status_update.approved_by,
            status_update.comments,
        )
        if updated_item is None:
            return error(
                message=f"Submission not found: {request_id}",
                status_code=HTTPStatus.NOT_FOUND,
            )

    return success(
        data=updated_item,
        message=f"Submission {request_id} status updated to: {status_update.status}",
    )
