import json
from pathlib import Path

from sources_api.main import app

COMMITTED = Path(__file__).parents[1] / "openapi.json"


def test_the_committed_openapi_json_matches_the_app() -> None:
    # Consumers generate their clients from the committed file, so it must not drift.
    assert json.loads(COMMITTED.read_text()) == app.openapi(), (
        "openapi.json is stale: run `uv run python -m sources_api.openapi`"
    )
