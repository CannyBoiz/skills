# Where the style stands

*Version 1.0.0 · November 2026 · derived from `cannyboiz-typescript-style` version 9.0.0, following [ADR 0004](../../docs/adr/0004-python-follows-the-python-purist.md)*

Background for `SKILL.md`: what the labels mean here, where the style sits against the Python purist and the TypeScript skill, and what each rule became. Read it to explain why code is shaped this way; the rules themselves live in `SKILL.md`.

## Labels and vocabulary

- **KEEP**: the identity shared with `cannyboiz-typescript-style`, written in Python idiom: explicit boundaries, explicit dependencies, stable contracts, database invariants, HTTP-boundary tests with strict fakes.
- **PURIST**: a rule where the TypeScript skill conflicts with idiomatic Python. The Python purist's way wins, and the identity rides on top where one exists.
- **Python purist**: a developer who writes idiomatic, mainstream Python, by PEP 8 and the FastAPI, Pydantic and pytest docs.

The identity stays and the accent goes, as in the TypeScript skill. The accent is now Python's.

## The five axes

| Axis | Python purist | This style | TypeScript Hono path |
|---|---|---|---|
| 1. Code style | Module functions; classes for data and state | The same: functions by default, a class when it holds state (R1) | Factory functions returning interfaces |
| 1. Types and validation | Pydantic models, lax by default | Pydantic contracts with `extra="forbid"` and strict scalars (R13) | A shared Zod contracts package |
| 2. Structure | Routers with queries in the path operations, as the SQL tutorial shows | Thin routes, one data package behind import-linter, boundary then resource (R4 to R6) | Thin routes, one data package behind `exports` |
| 3. Wiring | `Depends`, with a module-level engine, as the SQL tutorial shows | `Depends` with `@lru_cache` providers; the lifespan creates and closes them (R7) | Manual injection from `createApp` |
| 4. Failures | `HTTPException` with a message | `ProblemError` subclasses with stable codes, one set of handlers (R8 to R10) | Outcomes and one refusal table |
| 4. Error format | `{"detail": ...}`, 422 for validation | RFC 9457 Problem Details, 400 for validation (R11) | The same |
| 5. Testing | `TestClient` with `dependency_overrides`, `monkeypatch` | `TestClient` with strict autospec fakes through `dependency_overrides`; an integration tier on real PostgreSQL (R16, R17) | Strict injected fakes, `app.request` |

### Reading the table

On axes 1 to 3 the style is the purist's, sharpened: the same tools, used with one rule each. On axis 4 it takes the purist's mechanism (raising) and the NestJS path's discipline (a stable code on every exception class). On axis 5 it keeps the TypeScript identity, injected strict fakes, through FastAPI's own seam.

The two skills disagree on purpose, so a reader comparing them shouldn't "fix" one toward the other. ADR 0004 lists where.

## Rules at a glance

| Rule | Label | What it became in Python | A Python developer reads it as |
|---|---|---|---|
| R1 Functions, classes for state | PURIST | Replaces the Hono factories | The Python default |
| R2 No carry-overs | PURIST | `StrEnum` allowed, `Protocol` only with two implementations, every signature annotated | Idiomatic, typed Python |
| R3 Naming and files | KEEP | PEP 8 names and `snake_case.py` modules | PEP 8 |
| R4 Thin routes | KEEP | Return annotation as the response type | Ordinary FastAPI |
| R5 One persistence package | KEEP | `data` with a `Store` class, enforced by import-linter | A repository class that returns API contracts and raises HTTP-coded failures: deliberate, for one process |
| R6 Real boundary, then resource | KEEP | One `APIRouter` per boundary | Ordinary FastAPI routers |
| R7 FastAPI's dependencies | PURIST | `@lru_cache` providers, `Annotated` aliases, lifespan | The FastAPI docs' pattern |
| R8 Raise expected failures | PURIST | Replaces Outcomes; the NestJS path's model | Custom exceptions, as usual, with a stable code |
| R9 One exception base | PURIST | `ProblemError` checked by `__init_subclass__` | A small exception hierarchy |
| R10 One set of handlers | KEEP | Four `exception_handlers` | Ordinary FastAPI handlers |
| R11 Problem Details | KEEP | The same body as the TypeScript paths | Less common than `{"detail"}`, but a published standard |
| R12 Database invariants | KEEP | `IntegrityError` with psycopg's `UniqueViolation` | Careful SQLAlchemy |
| R13 The model is the truth | KEEP | Pydantic contracts; committed `openapi.json` for other languages | Mainstream FastAPI, stricter than default |
| R14 No casts | KEEP | No `cast`, no `type: ignore` | Strict typing, rarer than in TypeScript |
| R15 Parse at every boundary | KEEP | `model_validate(row, from_attributes=True)` | Normal Pydantic use |
| R16 Test each thing where it lives | KEEP | Two tiers on `TestClient`, testcontainers | Common in FastAPI projects; schema and fault tests are rare |
| R17 Strict fakes | KEEP | `strict_fake` over `create_autospec` | Less common than `mock.patch`, easy to follow with the helper's docstring |
| R18 Type budget | KEEP | Python's level-3 features, `assert_type` tests | Normal restraint |
| R19 Security at the edge | KEEP | `max_body_size`, router dependencies, `SecretStr`, the reverse proxy | Standard FastAPI and deployment practice |

## Maintaining this skill

- When the skill changes, I bump its version (major.minor.patch) at the top of this file: the major when a rule changes so that existing code would need a migration ticket, the minor for a new rule or guidance, and the patch for fixes that change no rule.
- [example.md](example.md) is copied from a project that passes every gate. Change the project first, run the gates, then copy the files again; never edit the example by hand.
- Test changes with realistic prompts on a FastAPI repo, then check each result against R1 to R19:
  - "Add a route to delete a Draft Lesson, returning 409 if it isn't a Draft."
  - "Add a Store method that renames a Source, with not-found and URL-conflict cases."
  - "Here's a FastAPI handler from a tutorial; rewrite it in my style."
- The recipe should describe how I actually write Python, not how I once planned to.
