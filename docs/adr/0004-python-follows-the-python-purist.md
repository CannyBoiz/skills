# Python follows the Python purist where the TypeScript rules conflict

`cannyboiz-python-style` carries the identity of `cannyboiz-typescript-style` into Python on FastAPI, and keeps its rule numbers. Where a TypeScript rule conflicts with idiomatic Python, the skill follows the **Python purist**: PEP 8 and the FastAPI, Pydantic and pytest docs. Mainstream Python isn't the Java-style OOP the TypeScript PURIST rules push back against, so following it costs the identity nothing. The eight conflicts resolve like this:

- **File names**: `snake_case.py`, since a module with a hyphen can't be imported.
- **Fixed value sets**: `StrEnum`. The TypeScript reason to avoid `enum`, non-erasable syntax, doesn't exist in Python.
- **Module shape**: module functions by default, and a class for anything that holds state, instead of the Hono path's factory closures.
- **Data shapes**: Pydantic models at the boundaries and frozen dataclasses inside, since in Python the class is the schema.
- **Wiring**: FastAPI's `Depends`, with one `@lru_cache` provider per I/O client and the lifespan creating and closing them, instead of a hand-written composition root.
- **Expected failures**: raised as `ProblemError` subclasses, the NestJS path's model, instead of the Hono path's Outcomes.
- **Test doubles**: pytest fixtures, `app.dependency_overrides` and `monkeypatch`, with `mock.patch` only for third-party code that can't be wrapped.
- **Version policy**: the newest Python minor that every native dependency ships wheels for, instead of "latest of everything".

Two of these carry identity as well as accent, and keep it: every expected failure still has a stable `code`, so clients never branch on English text, and every fake is still strict, built on `create_autospec` with unplanned calls raising, so a test can't pass for the wrong reason.

## Considered Options

- **Port the TypeScript rules as written**: rejected. Kebab-case modules don't import, Outcomes and closures read as foreign to a Python developer, and the reason for banning `enum` doesn't apply.
- **A Python path inside `cannyboiz-typescript-style`**: rejected. Most of its text is TypeScript-specific, its path choice reads `package.json`, and its description would load it in Python repos for the wrong reasons.
- **Typical Python as the yardstick everywhere**, including the identity rules: rejected. Typical FastAPI code answers `{"detail": ...}` with 422 and uses permissive `MagicMock`s, the two habits the identity exists to avoid.
- **SQLModel, as the FastAPI tutorial teaches**: rejected for SQLAlchemy 2. One class for row and contract lets a response carry the whole row (R15), the contracts package would import an ORM (R13), and it's still on 0.0.x versions.

## Consequences

The Python and TypeScript skills disagree on purpose, so a reader comparing them shouldn't "fix" one toward the other:

- **Failures.** Python raises, as the NestJS path throws; the Hono path returns Outcomes. A Python function's signature doesn't list its expected failures.
- **Strictness.** Contract models forbid unknown fields but aren't `strict=True`, because FastAPI validates decoded JSON as Python objects and strict mode would reject every datetime, UUID and enum sent as a string. Strictness comes from `StrictInt`, `StrictFloat`, `StrictBool` and `IsoDatetime` per field.
- **JSON names.** Python services use their models' `snake_case` field names. Problem Details keeps `code`, `requestId` and `errors` on every stack, so one client handles errors from both.
- **Contracts across languages.** A TypeScript consumer can't import a Pydantic model, so a Python service commits its `openapi.json` and consumers generate their types from it.
- **Dependencies.** `cannyboiz-dependency-management` covers pnpm only. Python's dependency rules (uv, a one-day `exclude-newer`, the hotfix exemption, the update check) live in the Python skill's `tooling.md` until a uv version of that skill is worth splitting out. The Python opt-in in `AGENTS.md` triggers the update check, as the pnpm opt-in does.
- **Scope.** ML and AI work (services whose main job is serving a model, training scripts, notebooks, eval harnesses, data pipelines) follows neither skill. If it needs a Python style, it gets its own: this skill's evidence comes from CRUD backends only, and that code often has no HTTP API and no PostgreSQL. An ordinary backend that calls a model follows this skill around the call, and the call itself is a model seam for `cannyboiz-eval-first`.
