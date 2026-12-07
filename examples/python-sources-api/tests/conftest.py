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
