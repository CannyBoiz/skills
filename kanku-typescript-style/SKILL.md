---
name: kanku-typescript-style
description: Kanku's style for server-side TypeScript: factory modules wired in one composition root, expected failures returned as Outcomes and mapped to RFC 9457 Problem Details, Zod contracts with no casts, security middleware at the edge, and HTTP-boundary tests with strict injected fakes. Use when the repo's AGENTS.md or CLAUDE.md names kanku-typescript-style, when starting a new TypeScript backend, or when the user asks for their style.
---

# Kanku TypeScript style

Ports and adapters, written with functions instead of classes. The rules keep the Spring/.NET discipline of explicit boundaries, explicit dependencies and stable contracts, in TypeScript a mainstream TS developer reads without friction. Each rule is labelled **KEEP** (a Spring/.NET habit that translates well, written in TS idiom) or **PURIST** (the idiomatic TS way, chosen over a C#/Java instinct).

The skill covers server-side TypeScript and the workspace packages it uses: routes, modules, contracts and their tests. When the user asks why code is shaped this way, or how it compares to typical TS, read [references/axes.md](references/axes.md).

## Steps

1. **Read the repo's conventions**: `AGENTS.md` / `CLAUDE.md`, ADRs, specs, and patterns the code applies consistently. A convention the repo has decided wins over any rule here; the rules fill what the repo leaves open. Where the repo and a rule differ, write the task in the repo's style, and end your report by proposing a migration ticket that converts the whole convention in one PR, unless the repo's tracker already has one. Each repo keeps one convention per concern.
2. **Setting up a project**: read [references/tooling.md](references/tooling.md) first. For dependency work, use the `kanku-dependency-management` skill.
3. **Write** by the rules below, copying the shapes in the canonical example.
4. **Done** when every rule, R1 to R19, has been checked against the change, and each difference from a rule is either fixed or follows a named repo convention. Before finishing, check the change against [references/pitfalls.md](references/pitfalls.md), the traps agents fall into most often. Then run the update check in the `kanku-dependency-management` skill and end your report with its Updates available section.

## Rules

**Other skills.** For framework and library API details, defer to their official skills and documentation (for Hono: the official `hono` skill from the Hono team, and hono.dev). This skill decides structure and style. When an API example elsewhere conflicts with a rule here (validation, error bodies, where data access lives, configuration), the rule here wins. When this skill says nothing about how an API works, the official source wins. Docs and other skills may describe a newer major than the project uses, so check the installed version first ([references/tooling.md](references/tooling.md)).

### Code style

#### R1 · Modules are factory functions that return a typed API (KEEP)

Build each module as `createX(deps): X`, where `X` is an interface listing the module's public operations. Private state lives in the closure; helpers are unexported functions. Test fakes are factories too (`createFakeStorage()`). Write a class only where a library requires one (`new Hono()`, `new S3Client()`).

**Why.** The same encapsulation and swappable implementations as a C# class behind an interface, without `this`, `new` or a container.

```ts
// Shape only; method names are illustrative.
export interface Storage {
  createUploadUrl(key: string, sizeBytes: number): Promise<string>;
  deleteObject(key: string): Promise<void>;
}

export function createS3Storage(options: { region: string; bucket: string }): Storage {
  const client = new S3Client({ region: options.region });
  return {
    async createUploadUrl(key, sizeBytes) { /* presign with client */ },
    async deleteObject(key) { /* delete with client */ },
  };
}
```

#### R2 · Drop the C#/Java carry-overs (PURIST)

- Name interfaces for what they are: `DataModule`, not `IDataModule`.
- Use `interface` for module APIs that get implemented; use `type` for unions, derived types and everything else.
- Express a fixed set of values as a Zod enum, a string literal union or an `as const` array, never as an `enum`. Constructor parameter properties and `namespace` are out for the same reason.
- Keep data as plain objects typed by schemas, with no DTO classes and no getters or setters.
- Type a value that isn't checked yet as `unknown`, never `any`, and narrow it by parsing.
- Annotate the public surface (exported functions, module interfaces); let TypeScript infer locals and internal return types.
- Share code through functions, not abstract base classes.

**Why.** These habits make TS read as "Java in TypeScript". `enum`, `namespace` and parameter properties are also non-erasable syntax: Node's type stripping and the `erasableSyntaxOnly` compiler option reject them, so the compiler enforces this rule.

```ts
// Instead of: enum LessonStatus { Draft, Published, Archived }
export const lessonStatusSchema = z.enum(["DRAFT", "PUBLISHED", "ARCHIVED"]);
export type LessonStatus = z.infer<typeof lessonStatusSchema>;
```

#### R3 · Naming and file conventions (KEEP)

- Factories are `createX`; route factories are `create<Boundary><Resource>Routes`, for example `createAdminSourceRoutes`.
- Write named and exported functions as declarations; small local helpers may be arrow functions.
- Files are `kebab-case.ts`. Tests are `*.test.ts`; tests needing real infrastructure are `*.integration.test.ts`; type tests are `*.test-d.ts` (R18).
- Relative imports include the `.ts` extension; `rewriteRelativeImportExtensions` makes `tsc` emit `.js`.
- Schemas are `xRequestSchema` / `xResponseSchema`; the types `XRequest` / `XResponse` derive from them.
- Outcome codes are `snake_case`, named `<subject>_<problem>`: `lesson_not_found`, `source_url_conflict`.
- Domain terms keep their glossary capitalization in messages: "A Source with this URL already exists."
- Comments explain *why*, in one or two sentences.
- The project's formatter decides formatting.

### Structure

#### R4 · Handlers stay thin (KEEP)

A handler validates input, calls the modules it needs, maps their outcomes and responds. Business rules, SQL and status decisions live in modules. A handler may orchestrate several modules, for example reading a record from the data module, inspecting the stored object through Storage, then completing it. Extract a module for such a sequence when a second route needs the same one. Write each handler inline in its route definition, so Hono infers its path params and validated input; a handler written as a separate controller function loses them without an error. Chain a module's routes on one `new Hono<Env>()` expression, so the app's type carries every route.

**Why.** Every rule lives in one place and can be tested without HTTP. A module invented for one route's sequence is ceremony without payoff.

#### R5 · One package owns persistence (KEEP)

One workspace package owns the ORM, schema, migrations and connection pool, and it is the only package depending on the database driver. Its `exports` expose the module factory, its types and outcome helpers, the error predicates the HTTP layer needs (such as `isDatabaseUnavailable`), and a testing entry. Operations return results and outcomes, never HTTP responses.

Design the module for the one process that uses it. A module boundary is not a future service boundary, so it gets no HTTP-ready facade or wire-format layer in case of a later split.

**Why.** The package system enforces the boundary, instead of discipline. The interface already returns contract-shaped results, so a split nobody has planned stays cheap without preparing for it.

```json
"exports": {
  ".": { "types": "./src/data-module.ts", "default": "./dist/src/data-module.js" },
  "./testing": { "types": "./src/testing.ts", "default": "./dist/src/testing.js" }
}
```

#### R6 · Group by a real boundary, then by resource (KEEP)

Split code first along a boundary that is real for the system: different clients, different authentication or different deployment, such as an admin API and a public mobile API. Then split by resource (`sources.ts`, `lessons.ts`). Where no such boundary exists, use feature folders.

**Why.** Structure should explain the system, not follow fashion. Feature folders are the TS default and are fine when nothing else divides the code.

### Wiring

#### R7 · Pass dependencies in; wire once in a composition root (KEEP)

Every factory receives what it needs as parameters. One function, `createApp(config)`, creates the real implementations and passes them down. I/O clients are created there and nowhere else: no module-level singletons, no DI container.

**Why.** The seam is visible in the code, tests can swap any dependency, and the order of startup and shutdown is explicit.

```ts
// Returns the data module too, so the caller can close its pool on shutdown.
export function createApp(config: BackendConfig) {
  const data = createDataModule(config.databaseUrl, config.databaseTimeoutMs);
  const storage = createS3Storage({ region: config.awsRegion, bucket: config.s3Bucket });
  const app = createBackendApp(() => data.checkReadiness(), { data, storage });
  return { app, data };
}
```

### Failures

#### R8 · Return expected failures, throw unexpected ones (KEEP)

Failures that are part of the domain (not found, conflict, not editable, unsupported language) are returned as outcomes (R9). Failures that mean something is broken (the database is down, a bug, malformed data from a dependency) are thrown and handled once, in the global error handler.

**Why.** Expected failures appear in the operation's type, so the compiler makes callers handle them. Unexpected ones stay out of every signature.

#### R9 · Outcomes are a discriminated union (KEEP)

An operation that can fail in an expected way returns an `Outcome`, and callers branch on `result.ok`. The data package's `outcome.ts` exports the type and two helpers:

```ts
export type Outcome<Value, Code extends string> =
  | { ok: true; value: Value }
  | { ok: false; code: Code };

export function ok<Value>(value: Value) {
  return { ok: true as const, value };
}

export function fail<Code extends string>(code: Code) {
  return { ok: false as const, code };
}
```

- Return `ok(value)` and `fail("source_url_conflict")`, and let internal functions keep inferred return types (R2). A bare object literal widens `ok` to `boolean` and fails to typecheck; the helpers keep the literal types.
- An operation with no result returns `Outcome<undefined, Code>`, through `ok(undefined)`.
- A failure that carries data is one more union member next to the `Outcome`, built by spreading `fail`. Its route answers it before `refuse` (R10).

```ts
patchLesson(id: number, input: PatchLessonRequest): Promise<
  | Outcome<LessonDetail, "lesson_not_found" | "lesson_not_editable">
  | { ok: false; code: "lesson_publication_incomplete"; missing: FieldError[] }
>;

// In the implementation:
return { ...fail("lesson_publication_incomplete"), missing };
```

**Why.** Every expected failure has one shape, the same idea as Zod's `safeParse` result. Mixing bare codes into success types (`Source | "source_url_conflict"`, told apart with `typeof`) depends on an unwritten rule that no success value is a string. Once one is, `string | "source_url_conflict"` collapses to `string`. The refusal table's exhaustiveness check then turns off without an error, and a missing row becomes a 500.

#### R10 · One refusal table maps outcome codes to Problem Details (KEEP)

One file, such as `errors/problem-details.ts`, holds the status and `detail` of every outcome code the module interface can return, in a `Record` typed over those codes:

```ts
// Codes whose route answers them with a different Problem Details shape stay out of the table.
type OutcomeCode = Exclude<
  Extract<Awaited<ReturnType<DataModule[keyof DataModule]>>, { ok: false }>["code"],
  "lesson_publication_incomplete"
>;
type Refusal = readonly [status: keyof typeof problemTitles, detail: string];

const refusals: Record<OutcomeCode, Refusal> = {
  source_not_found: [404, "Source was not found."],
  source_url_conflict: [409, "A Source with this URL already exists."],
};

// Answers a code from `overrides`, or else from the shared table.
export function refuseWith(overrides: Partial<Record<OutcomeCode, Refusal>>) {
  return (c: Context<RequestIdEnvironment>, code: OutcomeCode) => {
    const [status, detail] = overrides[code] ?? refusals[code];
    return problem(c, status, code, detail);
  };
}

export const refuse = refuseWith({});
```

- A handler answers an outcome with `return refuse(c, result.code)`.
- A route that deliberately answers a code differently declares the override at the top of its file: `const refuseDeletion = refuseWith({ lesson_not_editable: [409, "Only Draft Lessons can be deleted."] })`.
- A code that needs a different Problem Details shape (an `errors` list) is answered by its route in an `if` before `refuse`, and is excluded from the table by name.

**Why.** Each status and detail is written once. A new outcome code fails typecheck until it has a row, whereas an `if` chain lets the new code fall through to `c.json(...)` and answer a failure with status 200.

#### R11 · Errors are Problem Details with stable codes (KEEP)

Every error response is RFC 9457 `application/problem+json`, with a stable `code` and the `requestId`. Validation failures add an `errors` array of `{ path, message }`. Responses carry no stack traces, SQL or schema-library internals.

**Why.** Clients branch on `code`, not on English text, and `requestId` connects a user's report to the logs.

#### R12 · The database enforces invariants (KEEP)

- Uniqueness and relational rules are database constraints. The data module catches the driver error (PostgreSQL `23505` for a unique violation) and returns it as an outcome.
- A state rule ("only a Draft can be edited") reads its row `FOR UPDATE`, or applies a conditional `UPDATE … WHERE status = …`, inside the transaction that writes.
- Multi-step changes run in one transaction.
- Every read that a write depends on is locked or is part of the write itself.

**Why.** An unlocked read before a write lets two concurrent requests both pass the check. A constraint or a lock can't be raced.

### Types and validation

#### R13 · The schema is the source of truth (KEEP)

Define request and response shapes once, as Zod schemas in a shared contracts package that holds only schemas and depends on nothing but Zod. Derive types with `z.infer`, and never hand-write a type that duplicates a schema. Reject unknown request fields with `z.strictObject`.

**Why.** One definition drives runtime validation, the static types and the frontend client. With no framework code in the contracts package, the frontend and the backend share it safely. Hono's RPC client (`hc`) can derive a TypeScript client's types from the routes, but it can't serve clients written in other languages, so the shared schemas stay the contract. Treat `hc` as an optional convenience for TypeScript consumers only.

#### R14 · Types flow from schemas, with no `as` (PURIST)

Validation middleware carries the schema's output type, so `c.req.valid("json")` already has it, and a route compiles with no cast. `as const` and `satisfies` are fine. A cast is allowed only inside a small, commented helper whose public type stays exact, such as the strict test fake in R17. A cast that forces callers to cast again is a bug.

**Why.** In C#, a cast is checked at runtime and throws if it's wrong. In TypeScript, `as` is erased at compile time: it checks nothing and only silences the compiler, so if a schema and a type drift apart, the cast hides it.

```ts
// Returns sValidator's inferred type, so handlers get the schema's output with no casts.
export function validateRequest<
  Target extends "json" | "param" | "query",
  Schema extends ZodType,
>(target: Target, schema: Schema) {
  return sValidator(target, schema, (result, c: Context<RequestIdEnvironment>) => {
    // return Problem Details when validation fails
  });
}
```

#### R15 · Parse at every boundary (KEEP)

Parse incoming requests, responses from external services, and results leaving the data module. For data leaving the module, first map the row to the contract shape (a `Date` becomes an ISO string, internal columns drop), then parse it with the strict response schema. Inside a boundary, trust the types.

**Why.** The ORM's types describe database rows, not API responses. Parsing on the way out guarantees every response matches the contract the frontend relies on, at a small runtime cost. Parsing with the response schema also means a response can only contain fields the contract lists, never a whole database row. A raw row fails a strict response schema on every call, which is why the mapper comes first.

#### R18 · Keep a type complexity budget (KEEP)

| Level | What it includes | Where it belongs |
|---|---|---|
| 1. Using types | Annotations, interfaces, unions, utility types (`Partial`, `Pick`, `ReturnType`, `Awaited`) | Everywhere |
| 2. Writing light types | Constrained generics, discriminated unions, `keyof`, indexed access (`DataModule["createSource"]`), `satisfies`, `as const`, schema-derived types | Everywhere |
| 3. Type gymnastics | Conditional types with `infer`, recursive types, template literal types, key-remapping mapped types | Only in small shared helpers that wrap a library's generics |

Keep feature code at levels 1 and 2. Level 3 means a type you write yourself; composing built-in utility types stays at levels 1 and 2 however deeply it nests, so R10's `OutcomeCode` is within budget. Level 3 lives only in small shared helpers that wrap a library's generics, such as `validateRequest` or `refuseWith`. Each such helper gets a one-line comment saying what it infers. A shared helper that writes level-3 types, or passes a library's generics through, gets a type test: Vitest's `expectTypeOf` in a `*.test-d.ts` file. A failed `expectTypeOf` is a compile error, so the `tsc --noEmit` gate already checks it, with no separate `vitest --typecheck` run. If a type is harder to read than the code it describes, simplify it, even at the cost of a little duplication.

**Why.** Let libraries such as Zod, Hono and Drizzle do the gymnastics, and consume their inference. Clever types are hard to review, produce unreadable error messages and slow down the type checker. A helper that can't carry a library's types through is the usual reason casts appear (R14), so fix the helper's types instead of casting.

```ts
// apps/backend/src/middleware/validation.test-d.ts
import {
  type CreateSourceRequest,
  createSourceRequestSchema,
} from "@app/contracts";
import { Hono } from "hono";
import { expectTypeOf, test } from "vitest";

import { validateJson } from "./validation.ts";

test("validateJson gives the handler the schema's output type", () => {
  new Hono().post("/", validateJson(createSourceRequestSchema), (c) => {
    expectTypeOf(c.req.valid("json")).toEqualTypeOf<CreateSourceRequest>();
    return c.body(null);
  });
});
```

### Testing

#### R16 · Test each thing where it lives (KEEP)

1. **Behaviour, through HTTP.** Route tests call `app.request(...)` and assert what a client sees: status, Problem Details `code`, body, headers, and persisted effects observed through later requests. Run two tiers: a default tier with injected fakes and no Docker, and an integration tier using the real data module on real PostgreSQL.
2. **The schema, in the data package.** Write rows directly and assert that PostgreSQL accepts or rejects them: constraints, cascades and migrations.
3. **Faults HTTP can't cause, through the database handle.** Inject a forced rollback or a held lock.

An effect a client can't observe through HTTP, such as a storage cleanup or a log line, is asserted on a runner spy (R17). Everything else is asserted on what a client sees or what the database stores. Add end-to-end tests where a flow crosses several services. Name each test as a sentence that describes behaviour.

**Why.** Tests survive refactors and document the API contract. The schema and the faults are tested where they live, because HTTP can't reach them.

#### R17 · Fake dependencies by injection, strictly (KEEP)

Tests build the app through the same factory as production and pass fakes in.

- A **strict fake** rejects every operation the test didn't override, so an unexpected call fails loudly.
- An override is a plain async function or a typed `vi.fn<Module["operation"]>()` stub with an implementation (`mockResolvedValue`, `mockImplementation`). A stub without one returns `undefined`: the compiler accepts it, the route turns it into a 500, and the test can pass for the wrong reason.
- A fake holds only the state the code under test needs, such as an object one call stores and a later call reads. Calls a client can't see are observed with a runner spy (a `vi.fn()` override, or `vi.spyOn(fake, "deleteObject")`) and asserted with `toHaveBeenCalledWith`.
- Project modules and I/O clients always arrive through injection; `vi.mock` of project modules stays out. Patching runtime globals through the runner is fine: fake timers (`vi.useFakeTimers()`), `Date`, `console`.
- A third-party I/O client that can't be injected gets an adapter (R1), injected like any module.
- On another runner, use its equivalents (node:test: `mock.fn`, `mock.method`, `mock.timers`).

**Why.** Tests use the same seam as production, and nothing depends on the test runner's module system. Module mocking exists for code that imports its dependencies directly; injection already provides the seam, so using both would mean two ways to replace the same dependency. Most TS developers reach for `vi.mock`, so keep the comment that explains the strict-fake helper.

```ts
// Every operation rejects unless the test overrides it, so a route that calls
// something the test didn't expect fails loudly instead of returning undefined.
export function createTestDataModule(overrides: Partial<DataModule>): DataModule {
  return new Proxy(overrides as DataModule, {
    get: (target, name) =>
      Reflect.get(target, name) ?? (() => Promise.reject(new Error("not used"))),
  });
}
```

A typed stub, injected the same way. The generic checks the stub's return value against the module's type:

```ts
const createSource = vi
  .fn<DataModule["createSource"]>()
  .mockResolvedValue(fail("source_url_conflict"));

const app = createBackendApp(async () => undefined, {
  adminApiToken: "admin-token",
  data: createTestDataModule({ createSource }),
});
```

### Security

#### R19 · Apply security basics at the edge (KEEP)

- Limit the request body size on every route that accepts a body (Hono's `bodyLimit` middleware).
- Set security headers on every response (`secureHeaders`).
- Authenticate and authorize protected routes in middleware. CORS controls which browser origins may call the API; it is not authorization.
- Never authorize based on identifiers the client sends, such as a user ID in the body or query. Derive identity from the verified credential.
- Load secrets from configuration in the composition root (R7). Never put them in source code, logs, or variables bundled into a frontend.
- Rate-limit endpoints that check a password or issue a credential (login, token exchange, password reset), at the reverse proxy or in middleware.
- In greenfield projects, prefer Hono's built-in middleware (`requestId`, `bodyLimit`, `secureHeaders`, `timeout`) over hand-written equivalents. In brownfield projects, keep existing custom middleware unless a ticket says otherwise.

**Why.** These checks belong at the boundary, applied once, so feature code never has to remember them. R15 already limits responses to the fields the contract lists.

## Canonical example: creating and listing Sources

Every rule applied, with the tooling defaults. This is the shape to copy for a new feature.

### Contract (R13)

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

### Data module (R1, R5, R8, R9, R12, R15)

```ts
// packages/data/src/data-module.ts
import {
  type CreateSourceRequest,
  type SourceListResponse,
  type SourceResponse,
  sourceListResponseSchema,
  sourceResponseSchema,
} from "@app/contracts";

import { connect } from "./db/connect.ts";
import { isPostgresError } from "./db/errors.ts";
import { insertSource, selectSources, type SourceRow } from "./db/sources.ts";
import { fail, ok, type Outcome } from "./outcome.ts";

export { fail, ok, type Outcome } from "./outcome.ts";

export interface DataModule {
  createSource(
    input: CreateSourceRequest,
  ): Promise<Outcome<SourceResponse, "source_url_conflict">>;
  listSources(): Promise<SourceListResponse>;
  checkReadiness(): Promise<void>;
  close(): Promise<void>;
}

export function createDataModule(databaseUrl: string, timeoutMs: number): DataModule {
  // The pool and Drizzle instance never leave this package.
  const { database, pool } = connect(databaseUrl, timeoutMs);

  return {
    async createSource(input) {
      try {
        const row = await insertSource(database, input);
        return ok(sourceResponseSchema.parse(toSource(row)));
      } catch (error) {
        // The unique constraint decides, so concurrent duplicates can't both succeed.
        if (isPostgresError(error, "23505")) return fail("source_url_conflict");
        throw error;
      }
    },
    async listSources() {
      const rows = await selectSources(database);
      return sourceListResponseSchema.parse({ items: rows.map(toSource) });
    },
    async checkReadiness() {
      await pool.query("select 1");
    },
    async close() {
      await pool.end();
    },
  };
}

// Rows carry Dates; the contract carries ISO strings.
function toSource(row: SourceRow) {
  return {
    id: row.id,
    url: row.url,
    publishedAt: row.publishedAt?.toISOString() ?? null,
  };
}
```

### Routes (R4, R10, R14)

```ts
// apps/backend/src/routes/admin/sources.ts
import { createSourceRequestSchema } from "@app/contracts";
import type { DataModule } from "@app/data";
import { Hono } from "hono";

import { refuse } from "../../errors/problem-details.ts";
import type { RequestIdEnvironment } from "../../middleware/request-id.ts";
import { validateJson } from "../../middleware/validation.ts";

export function createAdminSourceRoutes(data: DataModule) {
  return new Hono<RequestIdEnvironment>()
    .post("/", validateJson(createSourceRequestSchema), async (c) => {
      const result = await data.createSource(c.req.valid("json"));
      if (!result.ok) return refuse(c, result.code);
      c.header("Location", `/api/admin/sources/${result.value.id}`);
      return c.json(result.value, 201);
    })
    .get("/", async (c) => c.json(await data.listSources()));
}
```

### Wiring (R7)

`createApp` under R7 creates the data module and storage once and passes them into `createBackendApp`, which passes them into each route factory.

### Test (R16, R17)

```ts
// apps/backend/src/routes/admin/sources.test.ts
import { fail } from "@app/data";
import { expect, test } from "vitest";

import { createBackendApp } from "../../app.ts";
import { createTestDataModule } from "../../testing/data-module.ts";

const headers = {
  Authorization: "Bearer admin-token",
  "Content-Type": "application/json",
};

test("a duplicate Source URL answers 409 source_url_conflict", async () => {
  const app = createBackendApp(async () => undefined, {
    adminApiToken: "admin-token",
    data: createTestDataModule({
      async createSource() {
        return fail("source_url_conflict");
      },
    }),
  });

  const response = await app.request("/api/admin/sources", {
    method: "POST",
    headers,
    body: JSON.stringify({ url: "https://example.com/source", publishedAt: null }),
  });

  expect(response.status).toBe(409);
  expect(response.headers.get("content-type")).toBe("application/problem+json");
  expect((await response.json()).code).toBe("source_url_conflict");
});
```
