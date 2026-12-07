"""Copies examples/python-sources-api into cannyboiz-python-style/references/example.md.

Run it after the example project passes its gates, so the example stays one that runs.
"""

import pathlib

REPO = pathlib.Path(__file__).resolve().parents[1]
root = REPO / "examples" / "python-sources-api"
out = REPO / "cannyboiz-python-style" / "references" / "example.md"

def block(path: str) -> str:
    text = (root / path).read_text().rstrip("\n")
    return f"```python\n# {path}\n{text}\n```\n"

sections = [
    ("# Canonical example: creating and listing Sources\n\n"
     "Every rule applied, with the tooling defaults. This is the shape to copy for a new feature. "
     "It runs as shown: Ruff, pyright in strict mode, import-linter and both test tiers pass on it.\n\n"
     "```text\n"
     "pyproject.toml          the tooling.md configuration\n"
     "alembic.ini, migrations/   from `alembic init -t async migrations`\n"
     "openapi.json            committed contract (R13)\n"
     "src/sources_api/\n"
     "  main.py               app, lifespan, handlers, routers (R7, R10)\n"
     "  settings.py           Settings and get_settings (R7)\n"
     "  problems.py           ProblemError (R9)\n"
     "  openapi.py            writes openapi.json (R13)\n"
     "  contracts/            Pydantic models only (R13)\n"
     "  data/                 tables, Store, its errors (R5, R12)\n"
     "  web/                  dependencies, Problem Details, request IDs, routes (R4, R6, R10)\n"
     "tests/\n"
     "  support.py            strict_fake and helpers (R17)\n"
     "  conftest.py           default-tier client (R16)\n"
     "  routes/admin/         route tests\n"
     "  integration/          real PostgreSQL (R16)\n"
     "```\n", []),
    ("## Contracts (R2, R13)\n", ["src/sources_api/contracts/common.py", "src/sources_api/contracts/sources.py"]),
    ("## Expected failures (R8, R9)\n", ["src/sources_api/problems.py", "src/sources_api/data/errors.py"]),
    ("## Data package (R1, R5, R12, R15)\n", ["src/sources_api/data/__init__.py", "src/sources_api/data/tables.py", "src/sources_api/data/store.py"]),
    ("## Settings and dependencies (R7, R19)\n", ["src/sources_api/settings.py", "src/sources_api/web/dependencies.py"]),
    ("## Problem Details and request IDs (R10, R11)\n", ["src/sources_api/web/problem_details.py", "src/sources_api/web/request_id.py"]),
    ("## Routes (R4, R6, R14)\n", ["src/sources_api/web/routes/admin/__init__.py", "src/sources_api/web/routes/admin/sources.py"]),
    ("## The app (R7, R10, R19)\n", ["src/sources_api/main.py"]),
    ("## Migrations (R5)\n\n`alembic init -t async migrations` generates `migrations/env.py`. Replace its `target_metadata = None` line with these. The URL comes from the settings, so `alembic.ini` needs no `sqlalchemy.url`:\n", []),
    ("## Contract export and its test (R13)\n", ["src/sources_api/openapi.py", "tests/test_openapi.py"]),
    ("## Default tier (R16, R17)\n", ["tests/support.py", "tests/conftest.py", "tests/routes/admin/test_sources.py"]),
    ("## Integration tier (R12, R16)\n\nUse the PostgreSQL major the project runs in production.\n", ["tests/integration/conftest.py", "tests/integration/test_sources.py"]),
]
parts = []
for heading, files in sections:
    parts.append(heading)
    if heading.startswith("## Migrations"):
        env = (root / "migrations/env.py").read_text()
        start = env.index("from sources_api.data.tables import Base")
        end = env.index("target_metadata = Base.metadata") + len("target_metadata = Base.metadata")
        parts.append("```python\n# migrations/env.py\n" + env[start:end] + "\n```\n")
    for f in files:
        parts.append(block(f))
out.write_text("\n".join(parts))
print(f"Wrote {out.relative_to(REPO)}")
