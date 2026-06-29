"""
HireLens AI – Custom exceptions and global error handlers.

Domain exceptions extend HireLensException so that one handler
catches every application-level error and returns a consistent
JSON payload to clients.

Error envelope:
    {
        "error": {
            "code":    "ENTITY_NOT_FOUND",
            "message": "Job with id job_abc not found.",
            "detail":  null          # optional extra context
        }
    }
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────
# Base exception
# ──────────────────────────────────────────────────────────────────
class HireLensException(Exception):
    """Root exception for all domain errors."""

    http_status: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    code: str = "INTERNAL_ERROR"

    def __init__(self, message: str, detail: Any = None) -> None:
        self.message = message
        self.detail = detail
        super().__init__(message)

    def to_dict(self) -> dict:
        return {
            "error": {
                "code": self.code,
                "message": self.message,
                "detail": self.detail,
            }
        }


# ──────────────────────────────────────────────────────────────────
# Concrete domain exceptions
# ──────────────────────────────────────────────────────────────────
class EntityNotFoundError(HireLensException):
    """Raised when a requested resource does not exist."""
    http_status = status.HTTP_404_NOT_FOUND
    code = "ENTITY_NOT_FOUND"


class ParsingError(HireLensException):
    """Raised when JD or resume text cannot be parsed."""
    http_status = status.HTTP_422_UNPROCESSABLE_ENTITY
    code = "PARSING_ERROR"


class EmbeddingError(HireLensException):
    """Raised when the embedding service fails."""
    http_status = status.HTTP_503_SERVICE_UNAVAILABLE
    code = "EMBEDDING_ERROR"


class ScoringError(HireLensException):
    """Raised when the scoring engine encounters an unrecoverable state."""
    http_status = status.HTTP_500_INTERNAL_SERVER_ERROR
    code = "SCORING_ERROR"


class KnowledgeBaseError(HireLensException):
    """Raised on ontology / RAG retrieval failures."""
    http_status = status.HTTP_503_SERVICE_UNAVAILABLE
    code = "KB_ERROR"


class NotImplementedServiceError(HireLensException):
    """Raised by placeholder service stubs that are not yet implemented."""
    http_status = status.HTTP_501_NOT_IMPLEMENTED
    code = "NOT_IMPLEMENTED"


# ──────────────────────────────────────────────────────────────────
# FastAPI exception handlers
# ──────────────────────────────────────────────────────────────────
async def http_error_handler(request: Request, exc: HireLensException) -> JSONResponse:
    logger.error(
        "HireLensException | code=%s | path=%s | message=%s",
        exc.code, request.url.path, exc.message,
        exc_info=exc,
    )
    return JSONResponse(status_code=exc.http_status, content=exc.to_dict())


async def validation_error_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    logger.warning("Validation error | path=%s | errors=%s", request.url.path, exc.errors())
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Request payload failed validation.",
                "detail": exc.errors(),
            }
        },
    )
