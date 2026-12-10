---
name: cannyboiz-python-style
description: "CannyBoiz's style for server-side Python backends on FastAPI that aren't ML or AI work: Pydantic contracts with no casts, RFC 9457 Problem Details with stable codes, invariants enforced by the database, and HTTP-boundary tests with strict injected fakes, written the way a Python purist writes Python. Use when the repo's AGENTS.md or CLAUDE.md names cannyboiz-python-style, when starting a new Python backend, or when the user asks for their style in Python."
---

# CannyBoiz Python style

The identity of `cannyboiz-typescript-style` (explicit boundaries, explicit dependencies, stable contracts), in Python that a Python developer reads without friction. Where a TypeScript rule conflicts with idiomatic Python, the Python purist wins ([ADR 0004](../docs/adr/0004-python-follows-the-python-purist.md)). Rules are labelled **KEEP** (the shared identity, written in Python idiom) or **PURIST** (the Python purist's way, chosen over the TypeScript rule). Rule numbers match the TypeScript skill, so R12 is the same concern in both.

The skill covers server-side Python backends on FastAPI that aren't ML or AI work: routes, the data package, contracts and their tests. A service whose main job is serving a model is out of scope, and so are training scripts, notebooks, eval harnesses and data pipelines; don't apply these rules to them. In an ordinary backend that calls a model, the call is a model seam, built by `cannyboiz-eval-first`. Everything around it follows this skill, and the model's client is an I/O client like any other (R7). When the user asks why code is shaped this way, or how it compares to typical Python or to the TypeScript skill, read [references/axes.md](references/axes.md).

## Steps

1. **Read the repo's conventions**: `AGENTS.md` / `CLAUDE.md`, ADRs, specs, and patterns the code applies consistently. A convention the repo has decided wins over any rule here; the rules fill what the repo leaves open. Where the repo and a rule differ, write the task in the repo's style, and end your report by proposing a migration ticket that converts the whole convention in one PR, unless the repo's tracker already has one. Each repo keeps one convention per concern.
2. **Check the framework.** `pyproject.toml` decides. On FastAPI, every rule applies. On another framework (Django, Litestar, Flask), apply only the framework-neutral rules (R2, R3, R6, R11, R12, R13's model rules, R14, R15, R18) and say so in your report. A new backend is FastAPI.
3. **Setting up a project**: read [references/tooling.md](references/tooling.md) first. It also holds the dependency rules.
4. **Write** by the rules here, copying the shapes the repo's code already uses. Read [references/example.md](references/example.md) only in a new project, or for a shape the repo doesn't have yet.
5. **Done** when every rule, R1 to R19, has been checked against the change, each difference from a rule is either fixed or follows a named repo convention, and the gates pass: `ruff format --check`, `ruff check`, `pyright`, `lint-imports`, `pytest` and `pytest -m integration`. If Docker isn't running, the integration tier can't run: say so in your report instead of calling the work done. Before finishing, check the change against [references/pitfalls.md](references/pitfalls.md).

**Other skills.** For FastAPI API details, use the official FastAPI skill, which matches the installed version; install it if it's missing (`uvx library-skills install --skill fastapi --yes --claude`). This skill decides structure and style. When an API example elsewhere conflicts with a rule here (validation, error bodies, where data access lives, configuration), the rule wins. When this skill says nothing about how an API works, the official source wins. Check the installed version (`uv tree --depth 1`) before following docs, which may describe a newer one.

## Rules

### Code style

#### R1 · Functions by default; a class holds state (PURIST)

- Stateless logic is module-level functions.
- A class is for an object that holds state for its lifetime (a connection pool, an HTTP client, a model loaded into memory) or that a library requires. Its constructor takes what it needs, and its private attributes start with `_`.
- A package's public names are the ones its `__init__.py` imports and lists in `__all__`. Its other modules are internal.

**Why.** That's the Python default, and it gives the same seams as the TypeScript factories: one object per stateful dependency, injected where it's used (R7) and faked from its class (R17). Closures returning a dict of functions would read to a Python developer the way `IUserService` reads to a TypeScript one.

#### R2 · Drop the C#/Java and TypeScript carry-overs (PURIST)

- No `I`, `Abstract` or `Base` prefix on an interface. Write a `typing.Protocol` only when two real implementations exist or the consumer must not import the implementation; otherwise depend on the concrete class. Share code through functions, not abstract base classes.
- A fixed set of values is a `StrEnum` when it's stored or crosses a boundary, and a `Literal` union for a small set of parameter values.
- Boundary data is a Pydantic model (R13). Internal values are `@dataclass(frozen=True, slots=True)`. No getters or setters; `@property` only for a derived value.
- Type a value that isn't checked yet as `object`, never `Any`, and narrow it with `isinstance` or by parsing (R15).
- Annotate every function's parameters and return type; let the type checker infer locals.
- Use current syntax: `X | None`, built-in generics, PEP 695 `type` aliases and `def f[T]()`.

**Why.** The TypeScript reason to avoid `enum` (non-erasable syntax) doesn't exist in Python: a `StrEnum` is idiomatic, Pydantic validates it, and OpenAPI shows it as an enum. Annotations go on every signature, not only the public surface: an unannotated parameter is unknown to the checker (pyright's strict mode reports it, and mypy skips the function's body), and Ruff's `ANN` rules enforce it.

#### R3 · Naming and file conventions (KEEP)

- PEP 8 names: modules and packages `snake_case`, classes `PascalCase`, functions and variables `snake_case`, constants `UPPER_SNAKE_CASE`. Exception classes end in `Error`.
- Contract models are `XRequest` / `XResponse`. The model is the type, so it takes no `Schema` suffix.
- The code of an expected failure is `snake_case`, named `<subject>_<problem>`: `source_url_conflict`. Its exception class is the code in PascalCase plus `Error`: `SourceUrlConflictError`.
- Domain terms keep their glossary capitalization in messages: "A Source with this URL already exists."
- Tests are `test_*.py` under `tests/`, mirroring the package's path. Tests needing real infrastructure live in `tests/integration/` and carry the `integration` marker.
- Imports are absolute: `from sources_api.data import Store`.
- Comments and docstrings explain *why*, in one or two sentences.
- Ruff's formatter decides formatting.

### Structure

#### R4 · Routes stay thin (KEEP)

A path operation declares its input as typed parameters, calls the dependencies it needs and returns a contract model. Business rules, SQL and status decisions live below it. A route may orchestrate several dependencies; extract a function for a sequence when a second route needs the same one. The return annotation declares the response type, with no `response_model` argument. The success status goes in the decorator's `status_code`, and headers through a `Response` parameter.

**Why.** Every rule lives in one place and can be tested without HTTP. FastAPI reads the response type from the return annotation, so writing it twice lets the two drift.

#### R5 · One package owns persistence (KEEP)

One subpackage, `data`, owns the SQLAlchemy tables, the engine and its sessions. Alembic's migrations sit at the repo root, where `alembic init` puts them, and import only the data package's metadata. `data` is the only package that imports `sqlalchemy` or the driver. Its public API is a class, `Store`, whose methods take and return contract models or raise expected failures (R8), never ORM rows or HTTP responses.

Design the data package for the one process that uses it. A package boundary is not a future service boundary.

**Why.** Python can't hide a dependency the way a pnpm package's `exports` can, so an import-linter contract enforces the boundary in CI instead of discipline ([references/tooling.md](references/tooling.md)).

#### R6 · Group by a real boundary, then by resource (KEEP)

Split code first along a boundary that is real for the system: different clients, different authentication or different deployment, such as an admin API and a public mobile API. Each boundary is one `APIRouter` carrying that boundary's authentication dependency, with one module per resource below it (`routes/admin/sources.py`). Where no such boundary exists, split by feature.

**Why.** Structure should explain the system, not follow fashion.

### Wiring

#### R7 · Wire through FastAPI's dependencies (PURIST)

- `app` is a module-level `FastAPI()` in `main.py`, as the FastAPI docs and CLI expect. It registers the lifespan, the exception handlers (R10), middleware and routers.
- Configuration is one `pydantic-settings` class, loaded once by an `@lru_cache` function, `get_settings()`. Nothing else reads `os.environ`. Secrets are `SecretStr`, and the class sets `hide_input_in_errors=True`, so a validation error can't print one.
- Each I/O client has one `@lru_cache` provider function, such as `get_store()`, the only place it's created. The lifespan calls it at startup, so bad configuration fails fast, and closes it on shutdown.
- Routes receive dependencies through `Annotated` aliases: `type StoreDep = Annotated[Store, Depends(get_store)]`. A function that needs a dependency takes it as a parameter. Nothing imports a client instance.

**Why.** It's FastAPI's documented seam: every dependency is a function the app resolves and a test overrides through `app.dependency_overrides` (R17), with no container and no module-level client to patch.

### Failures

#### R8 · Expected failures are raised with a stable code (PURIST)

A failure that is part of the domain (not found, conflict, not editable) is a `ProblemError` subclass (R9), raised where it's detected, usually in the data package. Anything else raised (the database is down, a bug, malformed data from a dependency) reaches the catch-all handler (R10) as unexpected and answers 500. Never raise FastAPI's `HTTPException` for a domain failure: its body carries no code.

**Why.** Python raises; asking forgiveness is the language's way. It's the NestJS path's model, not the Hono path's Outcomes. The cost is the same as on Nest: a function's signature no longer lists its expected failures, so the code on each exception class is what keeps them explicit.

#### R9 · One exception base carries the code (PURIST)

`ProblemError` lives in a framework-free module, `problems.py`. It declares `code`, `status` and `detail` as class variables, and `__init_subclass__` rejects a subclass that misses one:

```python
# src/sources_api/problems.py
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


# src/sources_api/data/errors.py
class SourceUrlConflictError(ProblemError):
    code = "source_url_conflict"
    status = 409
    detail = "A Source with this URL already exists."
```

- Each status and `detail` is written once, in its exception class.
- A failure that carries data passes it as keyword arguments, which become extension fields: `raise LessonPublicationIncompleteError(missing=fields)`.
- A route that deliberately answers a code differently catches that exception and raises its own.

**Why.** Each class is a row of the TypeScript skill's refusal table, checked when the module loads. Because `problems.py` imports no framework, the data package can raise these without depending on FastAPI.

#### R10 · One set of handlers writes Problem Details (KEEP)

`main.py` registers four exception handlers, all writing through one `problem()` function ([references/example.md](references/example.md)):

| Exception | Answer |
|---|---|
| `ProblemError` | Its status, `code`, `detail` and extensions |
| `RequestValidationError` | 400, `request_invalid`, with an `errors` list of `{ path, message }` |
| Starlette's `HTTPException` (an unknown route, a wrong method) | Its status, with the code taken from the status name: `not_found` |
| `Exception` | 500, `internal_error`, logged with the `requestId`; the message stays out of the response |

Starlette re-raises the exception after the `Exception` handler answers, so the server logs the traceback a second time, and a test of the 500 path builds its client with `TestClient(app, raise_server_exceptions=False)`.

FastAPI answers a body over `max_body_size` (R19) with a plain-text 413 before any handler runs. It's the one response that isn't Problem Details, so clients branch on its status.

**Why.** No response leaves in FastAPI's default `{"detail": ...}` shape, and no 500 leaks its message.

#### R11 · Errors are Problem Details with stable codes (KEEP)

Every error response is RFC 9457 `application/problem+json`, with a stable `code` and the `requestId`. Validation failures add an `errors` array of `{ path, message }` and answer 400, as on the TypeScript paths, not FastAPI's default 422. The extension names `code`, `requestId` and `errors` are the same on every stack, so one client handles errors from a TypeScript and a Python service alike. Responses carry no tracebacks, SQL or Pydantic internals. `FastAPI(responses=...)` maps `4XX` and `5XX` to the contracts' `ProblemDetails` model, so `openapi.json` documents this shape; a `4XX` entry also stops FastAPI documenting its own 422.

**Why.** Clients branch on `code`, not on English text, and `requestId` connects a user's report to the logs.

#### R12 · The database enforces invariants (KEEP)

- Uniqueness and relational rules are database constraints. The data package catches SQLAlchemy's `IntegrityError`, checks the driver's error (`isinstance(error.orig, UniqueViolation)`, psycopg's class for PostgreSQL `23505`) and raises the expected failure (R8).
- A state rule ("only a Draft can be edited") reads its row with `select(...).with_for_update()`, or applies a conditional `update(...).where(LessonRow.status == "DRAFT")` and checks the row count, inside the transaction that writes.
- Multi-step changes run in one transaction: one `async with sessions.begin()` block.
- Every read that a write depends on is locked or is part of the write itself.

**Why.** An unlocked read before a write lets two concurrent requests both pass the check. A constraint or a lock can't be raced.

### Types and validation

#### R13 · The model is the source of truth (KEEP)

- Request and response shapes are Pydantic models in `contracts`, a subpackage that imports nothing but Pydantic. The model is both the runtime validator and the static type, so never hand-write a `TypedDict` or dataclass that duplicates one.
- Every contract model sets `ConfigDict(extra="forbid", frozen=True)`: an unknown request field fails validation, and OpenAPI shows `additionalProperties: false`.
- Don't set `strict=True` on a model. FastAPI validates decoded JSON as Python objects, where strict mode rejects every string sent for a datetime, a UUID or an enum. For numbers and booleans that must not arrive as strings, use `StrictInt`, `StrictFloat` and `StrictBool`. For a request datetime, use the contracts' `IsoDatetime`, which accepts only an ISO 8601 string with an offset. Response models use `AwareDatetime`, since they're built from rows.
- JSON field names are the model's `snake_case` field names, with no alias generator.
- The service that serves an API owns its contract. FastAPI generates OpenAPI from the models; `openapi.json` is committed, consumers such as a TypeScript frontend generate their types from it, and a test fails when the committed file drifts from the app.

**Why.** One definition drives validation, the static types and every client. A TypeScript consumer can't import a Pydantic model, so the committed spec plays the part the shared Zod package plays on the TypeScript paths.

#### R14 · Types flow from models, with no casts (KEEP)

FastAPI hands each route its parameters already typed, so a route needs no cast. No `typing.cast`, and no `# type: ignore` or `# pyright: ignore`. An `Any` from a library stays inside one small, commented function whose own signature is exact: the strict fake helper (R17), or a wrapper at the edge of a library with incomplete types (an SDK without type stubs, such as boto3) whose comment says what the library actually returns.

**Why.** Like TypeScript's `as`, `cast` checks nothing at runtime; it only silences the checker, so a model and a type that drift apart stay hidden.

#### R15 · Parse at every boundary (KEEP)

FastAPI parses requests from the route's typed parameters. The data package builds each result with `XResponse.model_validate(row, from_attributes=True)`, which reads only the fields the contract lists and validates them, and FastAPI serializes the model the route returns. Path and query parameters are parsed too: bound an integer id to its column's range in one `Annotated` alias in the routes module, such as `type LessonId = Annotated[int, Path(ge=1, le=2_147_483_647)]` for an `Integer` column, so an id out of range answers 400, not a database error. Responses from external services, files and model inference are parsed with a model or a `TypeAdapter` where they enter. Inside a boundary, trust the types.

**Why.** The ORM's types describe rows, not API responses. Building the contract model from the row means a response can only contain the fields the contract lists, never a whole row.

#### R18 · Keep a type complexity budget (KEEP)

| Level | What it includes | Where it belongs |
|---|---|---|
| 1. Using types | Annotations, unions, built-in generics, `Protocol`, `Literal` | Everywhere |
| 2. Writing light types | Generic functions and classes with bounds, `Annotated` aliases, `TypeGuard` and `TypeIs`, `Self`, model-derived types | Everywhere |
| 3. Type gymnastics | `ParamSpec` and `Concatenate`, `TypeVarTuple`, `@overload` sets, recursive aliases, metaclass and descriptor typing | Only in small shared helpers that wrap a library's types |

Keep feature code at levels 1 and 2. Each level-3 helper gets a one-line comment saying what it infers, and a type test: `typing.assert_type` calls in a `test_*.py` file, which `pyright` checks with no extra run. If a type is harder to read than the code it describes, simplify it, even at the cost of a little duplication.

**Why.** Let Pydantic, FastAPI and SQLAlchemy do the type-level work and consume their inference.

### Testing

#### R16 · Test each thing where it lives (KEEP)

1. **Behaviour, through HTTP.** Route tests send requests with FastAPI's `TestClient` and assert what a client sees: status, Problem Details `code`, body, headers, and persisted effects observed through later requests. Run two tiers: a default tier that overrides dependencies with fakes, using the client without `with`, so the lifespan doesn't run and nothing connects; and an integration tier, `pytest -m integration`, on real PostgreSQL from testcontainers, with the migrations applied and the client used in a `with` block.
2. **The schema, where it's defined.** Write rows directly and assert that PostgreSQL accepts or rejects them: constraints, cascades, and each migration's upgrade and downgrade.
3. **Faults HTTP can't cause, through the session.** Inject a forced rollback or a held lock.

An effect a client can't observe through HTTP, such as a storage cleanup, is asserted on the fake: `fake.delete_object.assert_awaited_once_with(key)`. Everything else is asserted on what a client sees or what the database stores. Name each test as a sentence that describes behaviour: `test_a_duplicate_source_url_answers_409_source_url_conflict`.

**Why.** Tests survive refactors and document the API contract. The schema and the faults are tested where they live, because HTTP can't reach them.

#### R17 · Fake dependencies by injection, strictly (KEEP)

- Tests replace dependencies through `app.dependency_overrides`, the seam production resolves, and a fixture clears the overrides after each test.
- A **strict fake** fails loudly on anything the test didn't plan for. `strict_fake(Store, create_source=...)` builds `create_autospec(Store, spec_set=True, instance=True)` and makes every method the test didn't override raise, so unexpected calls, unknown attributes and wrong arguments all fail.
- An override is a plain function, async when the method is.
- Never a bare `Mock` or `MagicMock` in place of a dependency: an unconfigured call returns another mock, which is truthy, so a route can pass its test for the wrong reason.
- `monkeypatch` handles environment variables, time and runtime globals. Your own modules are never patched. A third-party I/O client is wrapped in a class of your own (R1) and injected like any other; `mock.patch` stays for third-party code that can't be wrapped.

**Why.** Tests use the same seam as production. Most Python developers reach for `mock.patch` and `MagicMock`, so keep the docstring that explains the strict-fake helper.

### Security

#### R19 · Apply security basics at the edge (KEEP)

- Limit the request body: `FastAPI(max_body_size=...)`, raised for a router or a single route that needs more.
- Set security headers on every response at the reverse proxy; Starlette ships no middleware for them.
- Authenticate and authorize protected routes before the handler runs: a dependency on the boundary's router (`dependencies=[Depends(require_admin)]`) that raises a `ProblemError`. Compare secrets as bytes with `secrets.compare_digest`; on a `str` it raises `TypeError` for non-ASCII input, which answers 500. CORS (`CORSMiddleware`) controls which browser origins may call the API; it is not authorization.
- Never authorize based on identifiers the client sends, such as a user ID in the body or query. Derive identity from the verified credential.
- Load secrets through the settings class (R7) as `SecretStr`. Never put them in source code, logs, or variables bundled into a frontend.
- Rate-limit endpoints that check a password or issue a credential, at the reverse proxy or in the app.
- In greenfield projects, prefer FastAPI's and Starlette's built-in options over hand-written equivalents. In brownfield projects, keep existing custom middleware unless a ticket says otherwise.

**Why.** These checks belong at the boundary, applied once, so feature code never has to remember them. R15 already limits responses to the fields the contract lists.
