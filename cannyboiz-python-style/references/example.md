# Canonical example: creating and listing Sources

Every rule applied, with the tooling defaults. This is the shape to copy for a new feature. It runs as shown: Ruff, pyright in strict mode, import-linter and both test tiers pass on it.

```text
pyproject.toml          the tooling.md configuration
alembic.ini, migrations/   from `alembic init -t async migrations`
openapi.json            committed contract (R13)
src/sources_api/
  main.py               app, lifespan, handlers, routers (R7, R10)
  settings.py           Settings and get_settings (R7)
  problems.py           ProblemError (R9)
  openapi.py            writes openapi.json (R13)
  contracts/            Pydantic models only (R13)
  data/                 tables, Store, its errors (R5, R12)
  web/                  dependencies, Problem Details, request IDs, routes (R4, R6, R10)
tests/
  support.py            strict_fake and helpers (R17)
  conftest.py           default-tier client (R16)
  routes/admin/         route tests
  integration/          real PostgreSQL (R16)
```

## Contracts (R2, R13)

```python
# src/sources_api/contracts/common.py
from typing import Annotated

from pydantic import AwareDatetime, BaseModel, BeforeValidator, ConfigDict, Field
from pydantic_core import PydanticCustomError


def _require_string(value: object) -> object:
    # Lax mode would also accept a Unix timestamp; the contract allows
    # ISO 8601 strings only.
    if not isinstance(value, str):
        # Not ValueError, whose message Pydantic prefixes with "Value error, ".
        raise PydanticCustomError(
            "iso_datetime_type", "Input should be an ISO 8601 string"
        )
    return value


type IsoDatetime = Annotated[AwareDatetime, BeforeValidator(_require_string)]


class FieldError(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    path: str
    message: str


class ProblemDetails(BaseModel):
    """Every error body (R11), documented in openapi.json for generated clients."""

    # RFC 9457 allows extension members, so this one contract allows extra fields.
    model_config = ConfigDict(extra="allow", frozen=True)

    type: str
    title: str
    status: int
    code: str
    detail: str
    # Problem Details keeps requestId's casing on every stack (ADR 0004).
    request_id: str = Field(alias="requestId")
    errors: list[FieldError] | None = None
```

```python
# src/sources_api/contracts/sources.py
from pydantic import AwareDatetime, BaseModel, ConfigDict, HttpUrl, PositiveInt

from sources_api.contracts.common import IsoDatetime


class CreateSourceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    url: HttpUrl
    published_at: IsoDatetime | None


class SourceResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: PositiveInt
    url: str
    published_at: AwareDatetime | None


class SourceListResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    items: list[SourceResponse]
```

## Expected failures (R8, R9)

```python
# src/sources_api/problems.py
from typing import ClassVar


class ProblemError(Exception):
    """An expected failure, answered as Problem Details with its code (R8, R9)."""

    code: ClassVar[str]
    status: ClassVar[int]
    detail: ClassVar[str]

    def __init_subclass__(cls) -> None:
        super().__init_subclass__()
        # A subclass missing one fails at import, not on the request that raises it.
        missing = [
            name for name in ("code", "status", "detail") if not hasattr(cls, name)
        ]
        if missing:
            raise TypeError(f"{cls.__name__} must define {', '.join(missing)}")

    def __init__(self, **extensions: object) -> None:
        super().__init__(self.detail)
        self.extensions = extensions


class UnauthorizedError(ProblemError):
    code = "unauthorized"
    status = 401
    detail = "A valid admin token is required."
```

```python
# src/sources_api/data/errors.py
from sources_api.problems import ProblemError


class SourceUrlConflictError(ProblemError):
    code = "source_url_conflict"
    status = 409
    detail = "A Source with this URL already exists."
```

## Data package (R1, R5, R12, R15)

```python
# src/sources_api/data/__init__.py
from sources_api.data.errors import SourceUrlConflictError
from sources_api.data.store import Store

__all__ = ["SourceUrlConflictError", "Store"]
```

```python
# src/sources_api/data/tables.py
from datetime import datetime

from sqlalchemy import DateTime, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class SourceRow(Base):
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    url: Mapped[str] = mapped_column(String(2048), unique=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
```

```python
# src/sources_api/data/store.py
from psycopg.errors import UniqueViolation
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from sources_api.contracts.sources import (
    CreateSourceRequest,
    SourceListResponse,
    SourceResponse,
)
from sources_api.data.errors import SourceUrlConflictError
from sources_api.data.tables import SourceRow


class Store:
    """The app's only way to the database; the engine never leaves this package (R5)."""

    def __init__(self, database_url: str) -> None:
        self._engine = create_async_engine(database_url, pool_pre_ping=True)
        self._sessions = async_sessionmaker(self._engine, expire_on_commit=False)

    async def create_source(self, request: CreateSourceRequest) -> SourceResponse:
        row = SourceRow(url=str(request.url), published_at=request.published_at)
        try:
            async with self._sessions.begin() as session:
                session.add(row)
        except IntegrityError as error:
            # The constraint decides, so concurrent duplicates can't both succeed.
            if isinstance(error.orig, UniqueViolation):
                raise SourceUrlConflictError from error
            raise
        return SourceResponse.model_validate(row, from_attributes=True)

    async def list_sources(self) -> SourceListResponse:
        async with self._sessions() as session:
            rows = await session.scalars(select(SourceRow).order_by(SourceRow.id))
            items = [
                SourceResponse.model_validate(row, from_attributes=True) for row in rows
            ]
        return SourceListResponse(items=items)

    async def check_readiness(self) -> None:
        async with self._engine.connect() as connection:
            await connection.execute(text("select 1"))

    async def close(self) -> None:
        await self._engine.dispose()
```

## Settings and dependencies (R7, R19)

```python
# src/sources_api/settings.py
from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Otherwise a validation error prints every input, DATABASE_URL's password too.
    model_config = SettingsConfigDict(hide_input_in_errors=True)

    database_url: str
    admin_api_token: SecretStr


@lru_cache
def get_settings() -> Settings:
    # The one place that reads the environment (R7).
    return Settings.model_validate({})
```

```python
# src/sources_api/web/dependencies.py
import secrets
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from sources_api.data import Store
from sources_api.problems import UnauthorizedError
from sources_api.settings import Settings, get_settings

type SettingsDep = Annotated[Settings, Depends(get_settings)]


@lru_cache
def get_store() -> Store:
    # The only place a Store is created; lifespan closes it (R7).
    return Store(get_settings().database_url)


type StoreDep = Annotated[Store, Depends(get_store)]

_bearer = HTTPBearer(auto_error=False)


def require_admin(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    settings: SettingsDep,
) -> None:
    token = credentials.credentials if credentials else ""
    expected = settings.admin_api_token.get_secret_value()
    # Bytes, because compare_digest raises TypeError on a non-ASCII str.
    if not secrets.compare_digest(token.encode(), expected.encode()):
        raise UnauthorizedError
```

## Problem Details and request IDs (R10, R11)

```python
# src/sources_api/web/problem_details.py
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
```

```python
# src/sources_api/web/request_id.py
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
```

## Routes (R4, R6, R14)

```python
# src/sources_api/web/routes/admin/__init__.py
from fastapi import APIRouter, Depends

from sources_api.web.dependencies import require_admin
from sources_api.web.routes.admin import sources

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)])
router.include_router(sources.router)
```

```python
# src/sources_api/web/routes/admin/sources.py
from fastapi import APIRouter, Response

from sources_api.contracts.sources import (
    CreateSourceRequest,
    SourceListResponse,
    SourceResponse,
)
from sources_api.web.dependencies import StoreDep

router = APIRouter(prefix="/sources")


@router.post("", status_code=201)
async def create_source(
    body: CreateSourceRequest, store: StoreDep, response: Response
) -> SourceResponse:
    source = await store.create_source(body)
    response.headers["Location"] = f"/api/admin/sources/{source.id}"
    return source


@router.get("")
async def list_sources(store: StoreDep) -> SourceListResponse:
    return await store.list_sources()
```

## The app (R7, R10, R19)

```python
# src/sources_api/main.py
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
```

## Migrations (R5)

`alembic init -t async migrations` generates `migrations/env.py`. Replace its `target_metadata = None` line with these. The URL comes from the settings, so `alembic.ini` needs no `sqlalchemy.url`:

```python
# migrations/env.py
from sources_api.data.tables import Base  # noqa: E402
from sources_api.settings import get_settings  # noqa: E402

# The URL comes from the app's settings, never from alembic.ini. The config parser
# treats % as interpolation, so a percent-encoded password needs it doubled.
config.set_main_option("sqlalchemy.url", get_settings().database_url.replace("%", "%%"))
target_metadata = Base.metadata
```

## Contract export and its test (R13)

```python
# src/sources_api/openapi.py
"""Writes the API contract to openapi.json for consumers' generated clients (R13)."""

import json
from pathlib import Path

from sources_api.main import app

if __name__ == "__main__":
    Path("openapi.json").write_text(json.dumps(app.openapi(), indent=2) + "\n")
```

```python
# tests/test_openapi.py
import json
from pathlib import Path

from sources_api.main import app

COMMITTED = Path(__file__).parents[1] / "openapi.json"


def test_the_committed_openapi_json_matches_the_app() -> None:
    # Consumers generate their clients from the committed file, so it must not drift.
    assert json.loads(COMMITTED.read_text()) == app.openapi(), (
        "openapi.json is stale: run `uv run python -m sources_api.openapi`"
    )
```

## Default tier (R16, R17)

```python
# tests/support.py
from collections.abc import Callable
from unittest.mock import create_autospec

from sources_api.data import Store
from sources_api.main import app
from sources_api.web.dependencies import get_store

ADMIN = {"Authorization": "Bearer admin-token"}


def strict_fake[T](spec: type[T], **overrides: Callable[..., object]) -> T:
    """A fake whose public methods all raise unless the test overrides them (R17).

    create_autospec also rejects unknown attributes and calls with the wrong arguments,
    so a route that calls something the test didn't expect fails loudly.
    """
    fake = create_autospec(spec, spec_set=True, instance=True)
    for name in dir(spec):
        if name.startswith("_") or not callable(getattr(spec, name)):
            continue
        unexpected = AssertionError(f"{spec.__name__}.{name} was not expected")
        getattr(fake, name).side_effect = overrides.pop(name, unexpected)
    if overrides:
        raise TypeError(f"{spec.__name__} has no methods {sorted(overrides)}")
    return fake


def use_store(store: Store) -> None:
    app.dependency_overrides[get_store] = lambda: store
```

```python
# tests/conftest.py
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from sources_api.main import app
from sources_api.settings import Settings, get_settings


@pytest.fixture
def client() -> Iterator[TestClient]:
    # No `with`, so lifespan doesn't run and nothing connects to a database.
    app.dependency_overrides[get_settings] = lambda: Settings(
        database_url="postgresql+psycopg://unused",
        admin_api_token=SecretStr("admin-token"),
    )
    yield TestClient(app)
    app.dependency_overrides.clear()
```

```python
# tests/routes/admin/test_sources.py
from fastapi.testclient import TestClient

from sources_api.contracts.common import ProblemDetails
from sources_api.contracts.sources import CreateSourceRequest, SourceResponse
from sources_api.data import SourceUrlConflictError, Store
from tests.support import ADMIN, strict_fake, use_store


async def _conflict(request: CreateSourceRequest) -> SourceResponse:
    raise SourceUrlConflictError


def test_a_duplicate_source_url_answers_409_source_url_conflict(
    client: TestClient,
) -> None:
    use_store(strict_fake(Store, create_source=_conflict))

    response = client.post(
        "/api/admin/sources",
        headers=ADMIN,
        json={"url": "https://example.com/source", "published_at": None},
    )

    assert response.status_code == 409
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["code"] == "source_url_conflict"
    ProblemDetails.model_validate(response.json())


def test_a_non_ascii_token_answers_401(client: TestClient) -> None:
    use_store(strict_fake(Store))

    response = client.get(
        "/api/admin/sources", headers={b"Authorization": "Bearer tökén".encode()}
    )

    assert response.status_code == 401
    assert response.json()["code"] == "unauthorized"


def test_a_unix_timestamp_for_published_at_answers_400(client: TestClient) -> None:
    use_store(strict_fake(Store))

    response = client.post(
        "/api/admin/sources",
        headers=ADMIN,
        json={"url": "https://example.com/source", "published_at": 1767225600},
    )

    assert response.status_code == 400
    assert response.json()["errors"] == [
        {"path": "published_at", "message": "Input should be an ISO 8601 string"}
    ]


def test_an_unknown_field_answers_400_with_its_path(client: TestClient) -> None:
    use_store(strict_fake(Store))

    response = client.post(
        "/api/admin/sources",
        headers=ADMIN,
        json={"url": "https://example.com/source", "published_at": None, "tag": "x"},
    )

    assert response.status_code == 400
    assert response.json()["code"] == "request_invalid"
    assert [error["path"] for error in response.json()["errors"]] == ["tag"]
    ProblemDetails.model_validate(response.json())
```

## Integration tier (R12, R16)

Use the PostgreSQL major the project runs in production.

```python
# tests/integration/conftest.py
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from testcontainers.community.postgres import PostgresContainer

from sources_api.main import app
from sources_api.settings import get_settings
from sources_api.web.dependencies import get_store


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    with PostgresContainer("postgres:16", driver="psycopg") as postgres:
        yield postgres.get_connection_url()


@pytest.fixture
def live_client(
    database_url: str, monkeypatch: pytest.MonkeyPatch
) -> Iterator[TestClient]:
    monkeypatch.setenv("DATABASE_URL", database_url)
    monkeypatch.setenv("ADMIN_API_TOKEN", "admin-token")
    get_settings.cache_clear()
    get_store.cache_clear()
    migrations = Config("alembic.ini")
    command.upgrade(migrations, "head")
    # With `with`, lifespan runs, so the real Store connects.
    with TestClient(app) as client:
        yield client
    command.downgrade(migrations, "base")
    get_settings.cache_clear()
    get_store.cache_clear()
```

```python
# tests/integration/test_sources.py
import pytest
from fastapi.testclient import TestClient

from tests.support import ADMIN

pytestmark = pytest.mark.integration


def test_a_second_source_with_the_same_url_answers_409(live_client: TestClient) -> None:
    source = {
        "url": "https://example.com/source",
        "published_at": "2026-01-01T00:00:00Z",
    }

    first = live_client.post("/api/admin/sources", headers=ADMIN, json=source)
    second = live_client.post("/api/admin/sources", headers=ADMIN, json=source)

    assert first.status_code == 201
    assert first.headers["location"] == f"/api/admin/sources/{first.json()['id']}"
    assert second.status_code == 409
    assert second.json()["code"] == "source_url_conflict"
    listed = live_client.get("/api/admin/sources", headers=ADMIN).json()["items"]
    assert [item["url"] for item in listed] == ["https://example.com/source"]
```
