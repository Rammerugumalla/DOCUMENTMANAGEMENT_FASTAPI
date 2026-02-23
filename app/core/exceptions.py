# File: E:\python\document_management_api\app\core\exceptions.py
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
import logging
import traceback
from typing import Any, Dict

# Configure logger
logger = logging.getLogger("document_management_api")
logger.setLevel(logging.INFO)
handler = logging.StreamHandler()
formatter = logging.Formatter(
    "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)
handler.setFormatter(formatter)
logger.addHandler(handler)


# -----------------------------
# HTTP Exceptions (404, 401, 403, etc.)
# -----------------------------
async def http_exception_handler(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    """
    Handles standard HTTP exceptions.
    Returns JSON response with a consistent structure.
    """
    logger.warning(f"HTTP Exception | Path: {request.url} | Status: {exc.status_code} | Detail: {exc.detail}")

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": exc.detail,
            "error_code": exc.status_code
        },
    )


# -----------------------------
# Global / Unexpected Exceptions (500)
# -----------------------------
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    Handles all uncaught exceptions and logs the error.
    """
    logger.error(f"Unhandled Exception | Path: {request.url} | Error: {str(exc)}")
    logger.error(traceback.format_exc())

    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "message": "Internal Server Error",
            "error_code": 500
        },
    )
