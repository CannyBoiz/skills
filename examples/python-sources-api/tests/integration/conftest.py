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
