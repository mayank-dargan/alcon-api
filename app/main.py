import uuid
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.submissions import router as submission_router
from app.core.config import settings
from app.core.logging_config import get_logger, setup_logging
from app.db.dynamodb import create_tables
import app.db.dynamodb as dynamodb_mod
from app.models.response import ApiResponse
from app.utils.response import error, success

setup_logging()
logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Lifespan — startup / shutdown hooks
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator:
    """Manage shared resources (e.g. DynamoDB tables)."""
    logger.info("Starting up Alcon BFF API")
    try:
        create_tables()
        dynamodb_mod.db_available = True
        logger.info("DynamoDB tables ready")
    except Exception:
        dynamodb_mod.db_available = False
        logger.warning(
            "DynamoDB is not available — running in MOCK mode (in-memory store)"
        )
    yield
    logger.info("Shut down Alcon BFF API")


app = FastAPI(
    title="Alcon BFF API",
    version="1.0.0",
    lifespan=lifespan,
)


# ---------------------------------------------------------------------------
# Middleware
# ---------------------------------------------------------------------------

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    """Attach a unique request-id to every request for traceability."""
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    request.state.request_id = request_id
    logger.info("REQ %s %s | request_id=%s", request.method, request.url.path, request_id)
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    logger.info(
        "RES %s %s | status=%d | request_id=%s",
        request.method,
        request.url.path,
        response.status_code,
        request_id,
    )
    return response


# ---------------------------------------------------------------------------
# Global exception handler
# ---------------------------------------------------------------------------
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Catch-all so unhandled errors return a clean JSON response."""
    request_id = getattr(request.state, "request_id", "unknown")
    logger.exception("Unhandled error | request_id=%s", request_id)
    resp = error(
        message="Internal server error",
        data={"request_id": request_id},
        status_code=HTTPStatus.INTERNAL_SERVER_ERROR,
    )
    return JSONResponse(status_code=resp.statusCode, content=resp.model_dump())


# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------
app.include_router(submission_router)


@app.get("/health", tags=["Health"], response_model=ApiResponse)
async def health_check():
    """Health check endpoint."""
    mode = "dynamodb" if dynamodb_mod.db_available else "mock"
    return success(
        data={"mode": mode},
        message="Service is healthy",
    )
