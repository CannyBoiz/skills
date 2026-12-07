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
