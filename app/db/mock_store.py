"""In-memory mock store — used as a fallback when DynamoDB is unavailable.

Mirrors the DynamoDB operations so the API returns the same shape of data
the UI sent, with mock request_id and status values.
"""

from datetime import datetime, timezone

from app.core.logging_config import get_logger

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# In-memory storage
# ---------------------------------------------------------------------------
_submissions: dict[str, dict] = {}
_counter: int = 0


def _next_request_id() -> str:
    """Generate a mock request ID: MOCK-YYYYMMDD-NNNN."""
    global _counter
    _counter += 1
    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    return f"MOCK-{today}-{_counter:04d}"


# ---------------------------------------------------------------------------
# CRUD operations — same signatures / return shapes as the real DynamoDB calls
# ---------------------------------------------------------------------------

def mock_put_submission(item: dict) -> dict:
    """Store a submission and return the full item (with request_id & status)."""
    request_id = _next_request_id()
    item = {**item, "request_id": request_id, "status": "Pending"}
    _submissions[request_id] = item
    logger.info("mock_store | put | request_id=%s", request_id)
    return item


def mock_get_submission(request_id: str) -> dict | None:
    """Retrieve a single submission by request_id, or None."""
    return _submissions.get(request_id)


def mock_get_all_submissions() -> list[dict]:
    """Return every submission in the store."""
    return list(_submissions.values())


def mock_get_submissions_by_user(submitted_by: str) -> list[dict]:
    """Return submissions filtered by submitted_by."""
    return [s for s in _submissions.values() if s.get("submitted_by") == submitted_by]


def mock_update_status(request_id: str, status: str, approved_by: str, comments: str | None = None) -> dict | None:
    """Update the status of a submission. Returns the updated item or None."""
    item = _submissions.get(request_id)
    if item is None:
        return None
    item["status"] = status
    item["approved_by"] = approved_by
    if comments:
        item["comments"] = comments
    logger.info("mock_store | update_status | request_id=%s | status=%s", request_id, status)
    return item
