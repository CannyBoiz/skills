# Tooling

Read this when setting up a project, or when adding, upgrading or removing a dependency. In an existing repo, its tooling is a convention (`SKILL.md` step 1): change a tool only through a migration ticket.

## Setting up a project

1. Add the opt-in to the new repo's `AGENTS.md`, so later sessions load the skill. It's also the only trigger for the update check, since this file otherwise loads only for setup and dependency tasks:

   ```md
   ## Python style

   Server-side Python follows the `cannyboiz-python-style` skill. At the end of every ticket, even if nothing changed, run the update check in its `tooling.md`.
   ```

2. Install the official FastAPI skill: `uvx library-skills install --skill fastapi --yes --claude`.
3. Create the project with `uv init --app --package <name>`, and choose the Python version under the version policy below.
4. Add dependencies at their latest stable release (`uv add "fastapi[standard]" pydantic-settings "sqlalchemy[asyncio]" "psycopg[binary]" alembic`, then `uv add --dev pytest ruff pyright import-linter "testcontainers[postgres]"`), and apply the defaults below.
5. Run `alembic init -t async migrations` and point `env.py` at the data package ([example.md](example.md)).
6. Install Matt Pocock's skills, if they're missing (`claude plugin install mattpocock-skills@claude-plugins-official`). Then ask me to run `/mattpocock-skills:setup-matt-pocock-skills`, which only I can invoke: it writes the `## Agent skills` section of `AGENTS.md`, naming the issue tracker and triage labels that the update check's tickets use.

## Defaults

| Concern | Default | Notes |
|---|---|---|
| Project and packages | uv, with one committed `uv.lock` | `uv run` for every command. A uv workspace only for services deployed separately |
| Layout | src layout, one package | Subpackages for real boundaries (R5, R6), enforced by import-linter |
| Web framework | FastAPI, through `fastapi[standard]` | The extra brings the FastAPI CLI, Uvicorn and `httpx2`, which `TestClient` needs. `[tool.fastapi] entrypoint` lets `fastapi dev` and `fastapi run` find the app |
| Validation | Pydantic, through FastAPI (R13) | Configuration through `pydantic-settings` (R7) |
| ORM | SQLAlchemy 2 async, Alembic and psycopg 3 | Not SQLModel, though the FastAPI tutorial uses it ([ADR 0004](../../docs/adr/0004-python-follows-the-python-purist.md)) |
| Type checker | pyright in strict mode | The CI gate. ty is still in beta on 0.0.x versions, whose diagnostics change between releases; revisit it once it has a stable release |
| Lint and format | Ruff, configured below | One tool for both |
| Package boundaries | import-linter, configured below | `lint-imports` is a CI gate |
| Tests | pytest, with `TestClient` and testcontainers (R16) | `filterwarnings = ["error"]`, so a deprecation fails the run instead of scrolling past |

### pyproject.toml

```toml
[project]
requires-python = ">=3.<minor>"  # the minor chosen under the version policy

[tool.uv]
required-version = ">=0.9.17"  # the first uv that reads a relative exclude-newer
exclude-newer = "1 day"

[tool.fastapi]
entrypoint = "<package>.main:app"

[tool.ruff]
extend-exclude = ["migrations/versions"]

[tool.ruff.lint]
select = ["E", "W", "F", "I", "N", "UP", "B", "SIM", "RUF", "ASYNC", "PT", "FAST", "ANN", "DTZ", "T20"]

[tool.pyright]
include = ["src", "tests"]
typeCheckingMode = "strict"

[tool.pytest]
addopts = ["-m", "not integration", "--strict-markers"]
markers = ["integration: needs real PostgreSQL"]
filterwarnings = ["error"]

[tool.importlinter]
root_package = "<package>"
include_external_packages = true

[[tool.importlinter.contracts]]
name = "Layers"
type = "layers"
layers = [
    "<package>.openapi",
    "<package>.main",
    "<package>.web",
    "<package>.data",
    "<package>.contracts | <package>.problems | <package>.settings",
]

[[tool.importlinter.contracts]]
name = "Only the data package reaches the database"
type = "forbidden"
source_modules = [
    "<package>.openapi",
    "<package>.main",
    "<package>.web",
    "<package>.contracts",
    "<package>.problems",
    "<package>.settings",
]
forbidden_modules = ["sqlalchemy", "psycopg"]
allow_indirect_imports = true

[[tool.importlinter.contracts]]
name = "Contracts, problems and data stay framework-free"
type = "forbidden"
source_modules = [
    "<package>.contracts",
    "<package>.problems",
    "<package>.settings",
    "<package>.data",
]
forbidden_modules = ["fastapi", "starlette"]
allow_indirect_imports = true
```

- `ANN` enforces R2's annotations, `FAST` flags a redundant `response_model` and a `Depends()` default outside `Annotated`, and `ASYNC` catches common blocking calls inside `async def`.
- `allow_indirect_imports` lets `web` import `data`, which imports SQLAlchemy; without it, the forbidden contract also fails on that indirect chain.
- Generated migrations are excluded from Ruff, and pyright checks only `src` and `tests`.

## Dependencies

The `cannyboiz-dependency-management` skill covers pnpm only. Until a uv version of it exists, these rules hold in Python repos.

### Version policy

- **Python**: the newest minor that every native dependency the project needs ships wheels for. A native dependency can lag a new Python release by months. Check each one's files on PyPI before raising the minor; `uv python pin` writes `.python-version`, and `requires-python` matches it.
- **Everything else**: add at the latest stable release with `uv add <package>`. uv resolves the newest release older than `exclude-newer` and writes a `>=` lower bound; `uv.lock` pins the exact version. Commit the lockfile. Versions stay as locked until I approve an upgrade.
- **Cooldown.** `exclude-newer = "1 day"` matches pnpm's `minimumReleaseAge: 1440` in the TypeScript repos. Never shorten it to unblock an install.
- **Hotfix.** A security fix that can't wait gets an exemption for its package, pinned to that exact version so the exemption admits nothing later, with a comment saying why and that it's removed on the next dependency task once the version is older than the cooldown:

  ```toml
  [tool.uv]
  # Hotfix for <advisory>: remove once <package> <version> is older than exclude-newer.
  exclude-newer-package = { <package> = false }
  constraint-dependencies = ["<package>==<version>"]
  ```

### Checking for updates

Never upgrade on your own. At the end of every ticket, run `uv lock --upgrade --dry-run`, which respects the cooldown, so it lists only releases you could install. Report each available update with its current and target version, the packages that depend on it, and its breaking changes from the release notes. Then ask me. On yes, the upgrade is its own commit, made after the ticket's work and passing every gate. On no, write it as a ticket with the needs-triage label, as the TypeScript repos do.
