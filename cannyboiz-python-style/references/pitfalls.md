# Common pitfalls

The traps an agent is most likely to fall into, especially when copying examples from the FastAPI docs, tutorials or other skills. Each solution names the rule.

| Problem | Solution |
|---|---|
| Database calls inside a route | Move them into the data package's `Store` (R4, R5) |
| `raise HTTPException(404, "…")` for a domain failure | Raise a `ProblemError` subclass with a stable code (R8, R9) |
| Error bodies like `{"detail": "..."}`, or a 422 for validation | Problem Details through the handlers, with 400 for validation (R10, R11) |
| `ConfigDict(strict=True)` on a request model | It rejects every string sent for a datetime, a UUID or an enum. Use `StrictInt`, `StrictFloat` and `StrictBool` per field, and `IsoDatetime` for request datetimes (R13) |
| A custom validator's message reaches the client as `Value error, …` | Raise `PydanticCustomError(type, message)` instead of `ValueError` (R11) |
| `IsoDatetime` on a response model | It rejects the `datetime` a row carries. Responses use `AwareDatetime` (R13) |
| A response built with `**row.__dict__`, or a table class returned as the response | `XResponse.model_validate(row, from_attributes=True)` in the data package (R15) |
| SQLModel table classes used as contracts | Keep table classes and contract models separate (R13, R15) |
| `response_model=` repeating the return annotation | The return annotation alone (R4); Ruff's `FAST001` flags it |
| `store: Store = Depends(get_store)` | An `Annotated` alias, `store: StoreDep` (R7); Ruff's `FAST002` flags it |
| `os.environ["X"]` read inside a module | Read it in `Settings` and pass it in (R7) |
| A missing setting prints `DATABASE_URL`, password included, in the startup error | `hide_input_in_errors=True` in the `Settings` model config (R7) |
| `secrets.compare_digest(token, expected)` on `str` | Compare `.encode()`d bytes: a non-ASCII token raises `TypeError` and answers 500 (R19) |
| `ValueError: invalid interpolation syntax` from Alembic with a percent-encoded password | Double the `%` before `config.set_main_option` in `env.py` |
| A module-level `engine = create_async_engine(...)` imported by routes | An `@lru_cache` provider function, reached through `Depends` (R7) |
| A bare `Mock()` or `MagicMock()` in place of a dependency | `strict_fake` (R17) |
| `mock.patch("sources_api.data.store.Store.create_source")` | Override the dependency with a fake (R17) |
| `with TestClient(app)` in the default tier | Without `with`, so the lifespan doesn't connect to a database (R16) |
| Overrides leaking into the next test | Clear `app.dependency_overrides` in the fixture's teardown (R17) |
| `Base.metadata.create_all()` in tests or at startup | Apply the Alembic migrations, so the tests check them too (R16) |
| An integer path id past the column's range (`/lessons/99999999999`) answers 500 from PostgreSQL | Bound it in one shared alias, `Annotated[int, Path(ge=1, le=2_147_483_647)]` for an `Integer` column (R15) |
| Check-then-insert for uniqueness | Let the constraint decide and translate `UniqueViolation` (R12) |
| A blocking call or CPU-heavy work (`time.sleep`, a sync HTTP client, a sync driver, a long computation) inside `async def` | It blocks the event loop for every request. An async client, a `def` route (FastAPI runs it in a thread pool), or a separate worker for long CPU work; Ruff's `ASYNC` rules catch common blocking calls |
| `typing.cast` or `# type: ignore` to quiet pyright | Fix the types so they flow, or confine the library's `Any` to one commented wrapper (R14) |
| A lifespan annotated `-> AsyncIterator[None]` | `-> AsyncGenerator[None]`; pyright reports the old form as deprecated |
| `StarletteDeprecationWarning` about `httpx` from `TestClient` | Depend on `fastapi[standard]`, which brings `httpx2` ([tooling.md](tooling.md)) |
| `from testcontainers.postgres import PostgresContainer` | `testcontainers.community.postgres`; the old path is deprecated |
| `openapi.json` lists a 422 `HTTPValidationError` the app never sends | `responses` with `4XX` and `5XX` mapped to `ProblemDetails` on `FastAPI()` (R11) |
| A test of the 500 path gets the exception instead of the response, and the server logs each unexpected error twice | Starlette re-raises after the 500 handler: build that test's client with `TestClient(app, raise_server_exceptions=False)`, and expect the second log line (R10) |
| Expecting Problem Details for a body over the limit | FastAPI answers it with a plain-text 413 before the handlers run (R10) |
| An import or API from docs written for a newer version | Check the installed version first (`uv tree --depth 1`) |
