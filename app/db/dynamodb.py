import boto3
from botocore.config import Config as BotoConfig
from botocore.exceptions import ClientError

from app.core.config import settings
from app.core.logging_config import get_logger

logger = get_logger(__name__)

_dynamodb_resource = None
_submissions_table = None
_counters_table = None

# Flag set during lifespan — True when DynamoDB is reachable
db_available: bool = False

_boto_config = BotoConfig(
    connect_timeout=3,
    read_timeout=3,
    retries={"max_attempts": 1},
)


def get_dynamodb_resource():
    """Return the shared DynamoDB resource (lazy singleton)."""
    global _dynamodb_resource
    if _dynamodb_resource is None:
        _dynamodb_resource = boto3.resource(
            "dynamodb",
            endpoint_url=settings.DYNAMODB_ENDPOINT_URL,
            region_name=settings.DYNAMODB_REGION,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            config=_boto_config,
        )
    return _dynamodb_resource


def get_submissions_table():
    """Return the submissions table handle."""
    global _submissions_table
    if _submissions_table is None:
        _submissions_table = get_dynamodb_resource().Table(settings.DYNAMODB_TABLE_NAME)
    return _submissions_table


def get_counters_table():
    """Return the counters table handle (for auto-increment IDs)."""
    global _counters_table
    if _counters_table is None:
        _counters_table = get_dynamodb_resource().Table(settings.DYNAMODB_COUNTER_TABLE_NAME)
    return _counters_table


def create_tables() -> None:
    """Create DynamoDB tables if they don't exist (for local development)."""
    dynamodb = get_dynamodb_resource()
    existing = [t.name for t in dynamodb.tables.all()]

    # -----------------------------------------------------------------------
    # Counters table — stores atomic counters for request_id generation
    # -----------------------------------------------------------------------
    if settings.DYNAMODB_COUNTER_TABLE_NAME not in existing:
        dynamodb.create_table(
            TableName=settings.DYNAMODB_COUNTER_TABLE_NAME,
            KeySchema=[
                {"AttributeName": "counter_name", "KeyType": "HASH"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "counter_name", "AttributeType": "S"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        logger.info("Created table: %s", settings.DYNAMODB_COUNTER_TABLE_NAME)
    else:
        logger.info("Table already exists: %s", settings.DYNAMODB_COUNTER_TABLE_NAME)

    # -----------------------------------------------------------------------
    # Submissions table
    #   PK: request_id (e.g. REQ-20260408-0001)
    #   GSI-1: form_id (PK) + submission_date (SK)
    #   GSI-2: submitted_by (PK) + submission_date (SK)
    # -----------------------------------------------------------------------
    if settings.DYNAMODB_TABLE_NAME not in existing:
        dynamodb.create_table(
            TableName=settings.DYNAMODB_TABLE_NAME,
            KeySchema=[
                {"AttributeName": "request_id", "KeyType": "HASH"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "request_id", "AttributeType": "S"},
                {"AttributeName": "form_id", "AttributeType": "S"},
                {"AttributeName": "submitted_by", "AttributeType": "S"},
                {"AttributeName": "submission_date", "AttributeType": "S"},
            ],
            GlobalSecondaryIndexes=[
                {
                    "IndexName": "gsi_form_id",
                    "KeySchema": [
                        {"AttributeName": "form_id", "KeyType": "HASH"},
                        {"AttributeName": "submission_date", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
                {
                    "IndexName": "gsi_submitted_by",
                    "KeySchema": [
                        {"AttributeName": "submitted_by", "KeyType": "HASH"},
                        {"AttributeName": "submission_date", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        logger.info("Created table: %s", settings.DYNAMODB_TABLE_NAME)
    else:
        logger.info("Table already exists: %s", settings.DYNAMODB_TABLE_NAME)


def generate_request_id() -> str:
    """Generate a human-readable auto-increment request ID.

    Format: REQ-YYYYMMDD-NNNN (e.g. REQ-20260408-0001)
    Uses DynamoDB atomic counter for uniqueness.
    """
    from datetime import datetime, timezone

    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    counter_key = f"request_id_{today}"

    table = get_counters_table()
    response = table.update_item(
        Key={"counter_name": counter_key},
        UpdateExpression="SET counter_value = if_not_exists(counter_value, :start) + :inc",
        ExpressionAttributeValues={":start": 0, ":inc": 1},
        ReturnValues="UPDATED_NEW",
    )
    seq = int(response["Attributes"]["counter_value"])
    return f"REQ-{today}-{seq:04d}"
