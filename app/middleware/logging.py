import time
import uuid
import structlog

from fastapi import Request
from structlog.contextvars import clear_contextvars, bind_contextvars

logger = structlog.get_logger()


async def log_middleware(request: Request, call_next):
    clear_contextvars()
    operation_id = str(uuid.uuid4())[:8]
    bind_contextvars(operation_id=operation_id)  # короткий id

    start = time.perf_counter()
    response = await call_next(request)

    logger.info(
        "request",
        method=request.method,
        path=request.url.path,
        status=response.status_code,
        operation_id=operation_id[:8],
        duration_ms=round((time.perf_counter() - start) * 1000),
    )
    return response
