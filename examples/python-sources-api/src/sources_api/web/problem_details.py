import logging
from http import HTTPStatus

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from sources_api.problems import ProblemError
from sources_api.web.request_id import request_id_of

logger = logging.getLogger(__name__)


def problem(
    request: Request, status: int, code: str, detail: str, **extensions: object
) -> JSONResponse:
    body = {
        "type": "about:blank",
        "title": HTTPStatus(status).phrase,
        "status": status,
        "code": code,
        "detail": detail,
        **extensions,
        "requestId": request_id_of(request),
    }
    return JSONResponse(body, status_code=status, media_type="application/problem+json")


async def answer_expected(request: Request, error: ProblemError) -> JSONResponse:
    return problem(request, error.status, error.code, error.detail, **error.extensions)


async def answer_invalid_request(
    request: Request, error: RequestValidationError
) -> JSONResponse:
    errors = [
        # loc starts with "body", "query" or "path"; the path is relative to it.
        {
            "path": ".".join(str(part) for part in issue["loc"][1:]),
            "message": issue["msg"],
        }
        for issue in error.errors()
    ]
    return problem(
        request,
        400,
        "request_invalid",
        "The request has invalid fields.",
        errors=errors,
    )


async def answer_http_error(request: Request, error: HTTPException) -> JSONResponse:
    # An unknown route, a wrong method or a body over the limit: the status
    # decides the code.
    status = HTTPStatus(error.status_code)
    return problem(request, status.value, status.name.lower(), status.description)


async def answer_unexpected(request: Request, error: Exception) -> JSONResponse:
    logger.exception("requestId=%s", request_id_of(request), exc_info=error)
    return problem(request, 500, "internal_error", "An unexpected error occurred.")
