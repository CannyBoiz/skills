import re
import uuid
from collections.abc import Awaitable, Callable

from fastapi import Request, Response

# Reuses a client's X-Request-Id only when it's short and plain, so it can't
# inject into logs.
_SAFE_REQUEST_ID = re.compile(r"[\w\-=]{1,255}")


async def assign_request_id(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    incoming = request.headers.get("x-request-id", "")
    request_id = incoming if _SAFE_REQUEST_ID.fullmatch(incoming) else str(uuid.uuid4())
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-Id"] = request_id
    return response


def request_id_of(request: Request) -> str:
    value: object = getattr(request.state, "request_id", None)
    return value if isinstance(value, str) else str(uuid.uuid4())
