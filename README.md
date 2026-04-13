# Alcon BFF API

A FastAPI Backend-for-Frontend (BFF) that handles form submissions and stores them in DynamoDB.

## Architecture

```
Client (Angular / any UI)
        ↓ (POST /submit-request)
FastAPI Backend (BFF) — CORS + Logging + Request-ID
        ↓
DynamoDB (local or AWS)
```

## Setup

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate

# Install as editable package (reads pyproject.toml)
pip install -e .
```

## Configuration

Copy `.env` and update values:

| Variable | Description | Default |
|----------|-------------|---------|
| `DYNAMODB_ENDPOINT_URL` | DynamoDB endpoint | `http://localhost:8001` |
| `DYNAMODB_REGION` | AWS region | `us-east-1` |
| `DYNAMODB_TABLE_NAME` | Submissions table name | `submissions` |
| `DYNAMODB_COUNTER_TABLE_NAME` | Counter table for auto-IDs | `counters` |
| `AWS_ACCESS_KEY_ID` | AWS access key (use `local` for local) | `local` |
| `AWS_SECRET_ACCESS_KEY` | AWS secret key (use `local` for local) | `local` |
| `CORS_ALLOWED_ORIGINS` | JSON array of allowed origins | `["http://localhost:4200"]` |
| `LOG_LEVEL` | Logging level | `INFO` |

## Run

```bash
# Option 1 — via Makefile (recommended)
make start

# Option 2 — via python module
python -m app

# Option 3 — via uvicorn directly
uvicorn app.main:app --reload
```

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/submit-request` | Submit a form (generates request ID) |
| GET | `/request` | List all submissions |
| GET | `/request?user_id=mayank` | Filter by user |
| GET | `/request/{request_id}` | Get submission by request ID |
| PATCH | `/request/{request_id}/status` | Approve / Reject / Cancel |
| GET | `/health` | Health check |
| GET | `/docs` | Swagger UI |

## DynamoDB Table Design

### Submissions Table
- **PK**: `request_id` (e.g. `REQ-20260408-0001`)
- **GSI-1**: `form_id` (PK) + `submission_date` (SK)
- **GSI-2**: `submitted_by` (PK) + `submission_date` (SK)

### Counters Table
- Atomic counter for auto-increment request IDs

## Postman Collection

Import `postman/Alcon_BFF_API.postman_collection.json` into Postman.

## Production-Ready Features

- **Pydantic Settings** — validated, typed config from `.env`
- **DynamoDB** — auto-creates tables on startup
- **Auto-increment Request IDs** — `REQ-YYYYMMDD-NNNN` format
- **Request-ID middleware** — unique ID per request for traceability
- **Global exception handler** — clean JSON error responses
- **Structured logging** — timestamped, levelled, with request context
- **CORS middleware** — configured for Angular frontend
- **Standardised responses** — `{statusCode, status, data, message}` envelope
