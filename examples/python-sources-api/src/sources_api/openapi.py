"""Writes the API contract to openapi.json for consumers' generated clients (R13)."""

import json
from pathlib import Path

from sources_api.main import app

if __name__ == "__main__":
    Path("openapi.json").write_text(json.dumps(app.openapi(), indent=2) + "\n")
