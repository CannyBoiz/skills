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
