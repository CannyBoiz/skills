from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

# Starlette's class, so the router's own 404 and 405 reach this handler too.
from starlette.exceptions import HTTPException

from sources_api.contracts.common import ProblemDetails
from sources_api.problems import ProblemError
from sources_api.web import problem_details
from sources_api.web.dependencies import get_store
from sources_api.web.request_id import assign_request_id
from sources_api.web.routes import admin


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None]:
    # Creating the Store at startup makes a bad DATABASE_URL fail fast.
    store = get_store()
    yield
    await store.close()


app = FastAPI(
    title="Sources API",
    lifespan=lifespan,
    max_body_size=1024 * 1024,
    # A 4XX entry also stops FastAPI documenting its own 422 (R11). shortcut: FastAPI
    # files the model under application/json as well; post-process app.openapi() if a
    # client generator needs application/problem+json alone.
    responses={
        status_class: {
            "model": ProblemDetails,
            "content": {
                "application/problem+json": {
                    "schema": {"$ref": "#/components/schemas/ProblemDetails"}
                }
            },
        }
        for status_class in ("4XX", "5XX")
    },
    exception_handlers={
        ProblemError: problem_details.answer_expected,
        RequestValidationError: problem_details.answer_invalid_request,
        HTTPException: problem_details.answer_http_error,
        Exception: problem_details.answer_unexpected,
    },
)
app.middleware("http")(assign_request_id)
app.include_router(admin.router)
