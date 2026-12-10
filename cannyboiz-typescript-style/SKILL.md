---
name: cannyboiz-typescript-style
description: "CannyBoiz's style for server-side TypeScript on Hono or NestJS: Zod contracts with no casts, RFC 9457 Problem Details with stable codes, invariants enforced by the database, security at the edge, and HTTP-boundary tests with strict injected fakes. Use when the repo's AGENTS.md or CLAUDE.md names cannyboiz-typescript-style, when starting a new TypeScript backend, or when the user asks for their style."
---

# CannyBoiz TypeScript style

*Version 9.1.0 · December 2026 · derived from my first Hono app (the ez-dk-citizen backend), with a NestJS path added for opinionated, Spring-like backends*

The Spring/.NET discipline of explicit boundaries, explicit dependencies and stable contracts, in TypeScript that a developer of the chosen framework reads without friction. The style has two paths, one per framework:

- **Hono**: ports and adapters, written with functions instead of classes ([references/hono.md](references/hono.md)).
- **NestJS**: the Nest default, with classes, Nest's container and Nest's exceptions ([references/nestjs.md](references/nestjs.md)).

This file holds the rules both paths share; the path reference holds the rest. Shared rules are labelled **KEEP** (a Spring/.NET habit that translates well, written in TS idiom) or **PURIST** (the idiomatic TS way, chosen over a C#/Java instinct).

The skill covers server-side TypeScript and the workspace packages it uses: routes, modules, contracts and their tests. When the user asks why code is shaped this way, or how it compares to typical TS, read [references/axes.md](references/axes.md).

## Steps

1. **Read the repo's conventions**: `AGENTS.md` / `CLAUDE.md`, ADRs, specs, and patterns the code applies consistently. A convention the repo has decided wins over any rule here or in the path reference; the rules fill what the repo leaves open. Where the repo and a rule differ, write the task in the repo's style, and end your report by proposing a migration ticket that converts the whole convention in one PR, unless the repo's tracker already has one. Each repo keeps one convention per concern.
2. **Choose the path.**
   - In an existing repo, `package.json` decides: a dependency on `@nestjs/core` means NestJS, one on `hono` means Hono. A class, decorator or exception that the NestJS path prescribes is that path's rule, so it needs no migration ticket.
   - For a new backend, ask the user "Hono or NestJS?", with a recommendation and a one-line reason:
     - **Hono** for an edge or serverless runtime (Cloudflare Workers, Deno, Bun, a cold-start-sensitive Lambda), or a small API with one boundary and a few resources.
     - **NestJS** for a long-running Node server with several feature areas, one that needs Nest's integrations (queues, websockets, scheduled jobs, microservice transports, GraphQL), or a team that knows Spring or Nest.
     - **NestJS** when the context doesn't decide.
   - Read the chosen path's reference, and only that one.
3. **Setting up a project**: read [references/tooling.md](references/tooling.md) first. For dependency work, use the `cannyboiz-dependency-management` skill.
4. **Write** by the rules here and in the path reference, copying the shapes in the path's canonical example.
5. **Done** when every rule, R1 to R19, has been checked against the change, here and in the path reference, and each difference from a rule is either fixed or follows a named repo convention. Before finishing, check the change against [references/pitfalls.md](references/pitfalls.md) and the path reference's pitfalls, the traps agents fall into most often.

## Rules

**Where each rule lives.** R1, R4, R5 and R7 to R10 live in the path reference. A rule marked *(continues in the path reference)* states here what holds on both paths, and the path reference adds how its framework does it, under the same number.

**Other skills.** For framework and library API details, defer to their official skills and documentation; the path reference names them. This skill decides structure and style. When an API example elsewhere conflicts with a rule here or in the path reference (validation, error bodies, where data access lives, configuration), the rule wins. When this skill says nothing about how an API works, the official source wins. Docs and other skills may describe a newer major than the project uses, so check the installed version first ([references/tooling.md](references/tooling.md)).

### Code style

#### R2 · Drop the C#/Java carry-overs (PURIST)

- Name interfaces for what they are: `DataModule`, not `IDataModule`.
- Use `interface` for an API that gets implemented; use `type` for unions, derived types and everything else.
- Express a fixed set of values as a Zod enum, a string literal union or an `as const` array, never as an `enum`, and leave out `namespace`. Constructor parameter properties follow the path's R1.
- Keep data as plain objects typed by schemas, with no DTO classes and no getters or setters.
- Type a value that isn't checked yet as `unknown`, never `any`, and narrow it by parsing.
- Annotate the public surface (exported functions, module interfaces, public methods); let TypeScript infer locals and internal return types. Leave an exported function's return type off where an annotation would widen what it infers: a function returning a Hono app or route group (R4), the Outcome helpers `ok` and `fail` (R9), and helpers that carry a library's generics (R18).
- Share code through functions, not abstract base classes. The NestJS path's exceptions (R9) are the one class hierarchy.

**Why.** These habits make TS read as "Java in TypeScript". `enum` and `namespace` are also non-erasable syntax: the frontend's `erasableSyntaxOnly` rejects them in the shared contracts package, and on the Hono path Node's type stripping rejects them everywhere.

```ts
// Instead of: enum LessonStatus { Draft, Published, Archived }
export const lessonStatusSchema = z.enum(["DRAFT", "PUBLISHED", "ARCHIVED"]);
export type LessonStatus = z.infer<typeof lessonStatusSchema>;
```

#### R3 · Naming and file conventions (KEEP) *(continues in the path reference)*

- Files are `kebab-case.ts`. Type tests are `*.test-d.ts` (R18).
- Schemas are `xRequestSchema` / `xResponseSchema`; the types `XRequest` / `XResponse` derive from them.
- The code of an expected failure is `snake_case`, named `<subject>_<problem>`: `lesson_not_found`, `source_url_conflict`.
- Domain terms keep their glossary capitalization in messages: "A Source with this URL already exists."
- Comments explain *why*, in one or two sentences.
- The project's formatter decides formatting.

### Structure

#### R6 · Group by a real boundary, then by resource (KEEP)

Split code first along a boundary that is real for the system: different clients, different authentication or different deployment, such as an admin API and a public mobile API. Then split by resource (`sources.ts`, `lessons.ts`). Where no such boundary exists, use feature folders.

**Why.** Structure should explain the system, not follow fashion. Feature folders are the TS default and are fine when nothing else divides the code.

### Failures

#### R11 · Errors are Problem Details with stable codes (KEEP)

Every error response is RFC 9457 `application/problem+json`, with a stable `code` and the `requestId`. Validation failures add an `errors` array of `{ path, message }`. Responses carry no stack traces, SQL or schema-library internals.

**Why.** Clients branch on `code`, not on English text, and `requestId` connects a user's report to the logs.

#### R12 · The database enforces invariants (KEEP)

- Uniqueness and relational rules are database constraints. The code that runs the query catches the driver error (PostgreSQL `23505` for a unique violation) and turns it into the expected failure (R8).
- A state rule ("only a Draft can be edited") reads its row `FOR UPDATE`, or applies a conditional `UPDATE … WHERE status = …`, inside the transaction that writes.
- Multi-step changes run in one transaction.
- Every read that a write depends on is locked or is part of the write itself.

**Why.** An unlocked read before a write lets two concurrent requests both pass the check. A constraint or a lock can't be raced.

### Types and validation

#### R13 · The schema is the source of truth (KEEP)

Define request and response shapes once, as Zod schemas in a shared contracts package that holds only schemas and depends on nothing but Zod. Derive types with `z.infer`, and never hand-write a type that duplicates a schema. Reject unknown request fields with `z.strictObject`.

**Why.** One definition drives runtime validation, the static types and the frontend client. With no framework code in the contracts package, the frontend and the backend share it safely; a decorated DTO class can't be shared that way.

```ts
// packages/contracts/src/schemas.ts
import { z } from "zod";

export const createSourceRequestSchema = z.strictObject({
  url: z.url({ protocol: /^https?$/ }),
  publishedAt: z.iso.datetime({ offset: true }).nullable(),
});
export type CreateSourceRequest = z.infer<typeof createSourceRequestSchema>;

export const sourceResponseSchema = z.strictObject({
  id: z.number().int().positive(),
  url: z.string(),
  publishedAt: z.iso.datetime({ offset: true }).nullable(),
});
export type SourceResponse = z.infer<typeof sourceResponseSchema>;

export const sourceListResponseSchema = z.strictObject({
  items: z.array(sourceResponseSchema),
});
export type SourceListResponse = z.infer<typeof sourceListResponseSchema>;
```

#### R14 · Types flow from schemas, with no `as` (PURIST) *(continues in the path reference)*

Validation carries the schema's output type to the handler, so a route compiles with no cast. `as const` and `satisfies` are fine. A cast is allowed only inside a small, commented helper whose public type stays exact, such as the strict test fake in R17. A cast that forces callers to cast again is a bug.

**Why.** In C#, a cast is checked at runtime and throws if it's wrong. In TypeScript, `as` is erased at compile time: it checks nothing and only silences the compiler, so if a schema and a type drift apart, the cast hides it.

#### R15 · Parse at every boundary (KEEP) *(continues in the path reference)*

Parse incoming requests, responses from external services, and every result on its way to a client. For a result, first map the row to the contract shape (a `Date` becomes an ISO string, internal columns drop), then parse it with the strict response schema. Inside a boundary, trust the types.

**Why.** The ORM's types describe database rows, not API responses. Parsing on the way out guarantees every response matches the contract the frontend relies on, at a small runtime cost. Parsing with the response schema also means a response can only contain fields the contract lists, never a whole database row. A raw row fails a strict response schema on every call, which is why the mapper comes first.

#### R18 · Keep a type complexity budget (KEEP)

| Level | What it includes | Where it belongs |
|---|---|---|
| 1. Using types | Annotations, interfaces, unions, utility types (`Partial`, `Pick`, `ReturnType`, `Awaited`) | Everywhere |
| 2. Writing light types | Constrained generics, discriminated unions, `keyof`, indexed access (`DataModule["createSource"]`), `satisfies`, `as const`, schema-derived types | Everywhere |
| 3. Type gymnastics | Conditional types with `infer`, recursive types, template literal types, key-remapping mapped types | Only in small shared helpers that wrap a library's generics |

Keep feature code at levels 1 and 2. Level 3 means a type you write yourself; composing built-in utility types stays at levels 1 and 2 however deeply it nests. Level 3 lives only in small shared helpers that wrap a library's generics, such as a validation helper. Each such helper gets a one-line comment saying what it infers. A shared helper that writes level-3 types, or passes a library's generics through, gets a type test: Vitest's `expectTypeOf` in a `*.test-d.ts` file. A failed `expectTypeOf` is a compile error, so the `tsc --noEmit` gate already checks it, with no separate `vitest --typecheck` run. If a type is harder to read than the code it describes, simplify it, even at the cost of a little duplication.

**Why.** Let libraries such as Zod, the framework and the ORM do the gymnastics, and consume their inference. Clever types are hard to review, produce unreadable error messages and slow down the type checker. A helper that can't carry a library's types through is the usual reason casts appear (R14), so fix the helper's types instead of casting.

### Testing

#### R16 · Test each thing where it lives (KEEP) *(continues in the path reference)*

1. **Behaviour, through HTTP.** Route tests send requests to the app in process and assert what a client sees: status, Problem Details `code`, body, headers, and persisted effects observed through later requests. Each route gets a test for every failure code it can answer, sent to that route: a 404 tested on a neighbouring route doesn't cover a new one. Run two tiers: a default tier with injected fakes and no Docker, and an integration tier on real PostgreSQL.
2. **The schema, where it's defined.** Write rows directly and assert that PostgreSQL accepts or rejects them: constraints, cascades and migrations.
3. **Faults HTTP can't cause, through the database handle.** Inject a forced rollback or a held lock.

An effect a client can't observe through HTTP, such as a storage cleanup or a log line, is asserted on a runner spy (R17). Everything else is asserted on what a client sees or what the database stores. Add end-to-end tests where a flow crosses several services. Name each test as a sentence that describes behaviour.

**Why.** Tests survive refactors and document the API contract. The schema and the faults are tested where they live, because HTTP can't reach them.

#### R17 · Fake dependencies by injection, strictly (KEEP) *(continues in the path reference)*

Tests build the app the way production does and inject fakes into it.

- A **strict fake** rejects every operation the test didn't override, so an unexpected call fails loudly.
- An override is a plain async function or a typed `vi.fn<Api["operation"]>()` stub with an implementation (`mockResolvedValue`, `mockRejectedValue`, `mockImplementation`). A stub without one returns `undefined`: the compiler accepts it, the route turns it into a 500, and the test can pass for the wrong reason.
- A fake holds only the state the code under test needs, such as an object one call stores and a later call reads. Calls a client can't see are observed with a runner spy (a `vi.fn()` override, or `vi.spyOn(fake, "deleteObject")`) and asserted with `toHaveBeenCalledWith`.
- Project modules and I/O clients always arrive through injection; `vi.mock` of project modules stays out. Patching runtime globals through the runner is fine: fake timers (`vi.useFakeTimers()`), `Date`, `console`.
- A third-party I/O client that can't be injected is wrapped in a module of your own (R1), injected like any other.
- On another runner, use its equivalents (node:test: `mock.fn`, `mock.method`, `mock.timers`).

**Why.** Tests use the same seam as production, and nothing depends on the test runner's module system. Module mocking exists for code that imports its dependencies directly; injection already provides the seam, so using both would mean two ways to replace the same dependency. Most TS developers reach for `vi.mock`, so keep the comment that explains the strict-fake helper.

### Security

#### R19 · Apply security basics at the edge (KEEP) *(continues in the path reference)*

- Limit the request body size on every route that accepts a body.
- Set security headers on every response.
- Authenticate and authorize protected routes before the handler runs. CORS controls which browser origins may call the API; it is not authorization.
- Never authorize based on identifiers the client sends, such as a user ID in the body or query. Derive identity from the verified credential.
- Load secrets from configuration in one place (R7). Never put them in source code, logs, or variables bundled into a frontend.
- Rate-limit endpoints that check a password or issue a credential (login, token exchange, password reset), at the reverse proxy or in the app.
- In greenfield projects, prefer the framework's built-in middleware over hand-written equivalents. In brownfield projects, keep existing custom middleware unless a ticket says otherwise.

**Why.** These checks belong at the boundary, applied once, so feature code never has to remember them. R15 already limits responses to the fields the contract lists.
