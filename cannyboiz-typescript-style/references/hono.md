# Hono path

Read this when the repo depends on `hono`, or the user chose Hono for a new backend. It holds what `SKILL.md` leaves to the path: R1, R4, R5 and R7 to R10 in full, the Hono half of R3 and R13 to R19, the tooling, the pitfalls and the canonical example.

Ports and adapters, written with functions instead of classes. Rules are labelled **KEEP** or **PURIST**, as in `SKILL.md`.

## Docs and other skills

For Hono API details, use the official `hono` skill from the Hono team, and hono.dev. Install the skill alongside this one if it's missing (`claude plugin install hono --marketplace honojs/skills`). To read the docs, fetch the index at `https://hono.dev/llms.txt`, then request individual pages with the `Accept: text/markdown` header.

## Rules

### Code style

#### R1 · Modules are factory functions that return a typed API (KEEP)

Build each module as `createX(deps): X`, where `X` is an interface listing the module's public operations. Private state lives in the closure; helpers are unexported functions. Test fakes are factories too (`createFakeStorage()`). Write a class only where a library requires one (`new Hono()`, `new S3Client()`). Constructor parameter properties are out with the rest of non-erasable syntax (R2).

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

#### R3 · Naming and file conventions, the Hono half (KEEP)

- Factories are `createX`; route factories are `create<Boundary><Resource>Routes`, for example `createAdminSourceRoutes`.
- Write named and exported functions as declarations; small local helpers may be arrow functions.
- Tests are `*.test.ts`; tests needing real infrastructure are `*.integration.test.ts`.
- Relative imports include the `.ts` extension; `rewriteRelativeImportExtensions` makes `tsc` emit `.js`.
- An expected failure's code is its Outcome code (R9).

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

### Wiring

#### R7 · Pass dependencies in; wire once in a composition root (KEEP)

Every factory receives what it needs as parameters. One function, `createApp(config)`, creates the real implementations and passes them down. I/O clients are created there and nowhere else: no module-level singletons, no DI container.

**Why.** The seam is visible in the code, tests can swap any dependency, and the order of startup and shutdown is explicit.

```ts
// Returns the data module too, so the caller can close its pool on shutdown.
export function createApp(config: BackendConfig) {
  const data = createDataModule(config.databaseUrl, config.databaseTimeoutMs);
  const app = createBackendApp(() => data.checkReadiness(), {
    adminApiToken: config.adminApiToken,
    data,
  });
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
- `OutcomeCode` composes built-in utility types, so it stays within the type budget (R18).

**Why.** Each status and detail is written once. A new outcome code fails typecheck until it has a row, whereas an `if` chain lets the new code fall through to `c.json(...)` and answer a failure with status 200.

### Types and validation

#### R13 · Contracts, the Hono half (KEEP)

Hono's RPC client (`hc`) can derive a TypeScript client's types from the routes, but it can't serve clients written in other languages, so the shared schemas stay the contract. Treat `hc` as an optional convenience for TypeScript consumers only.

#### R14 · Validation carries the type, the Hono half (PURIST)

Validation middleware carries the schema's output type, so `c.req.valid("json")` already has it.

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

export function validateJson<Schema extends ZodType>(schema: Schema) {
  return validateRequest("json", schema);
}
```

#### R15 · The data module parses its results (KEEP)

Results leaving the data module are mapped to the contract shape and parsed with the strict response schema there, so every route returns a parsed value.

#### R18 · Type tests, the Hono half (KEEP)

`validateRequest` and `validateJson` pass `sValidator`'s generics through, so they get a type test. `refuseWith` only composes built-in utility types (R10) and needs none. A type test for `validateJson`:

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

#### R16 · HTTP tests, the Hono half (KEEP)

Route tests call `app.request(...)` on the app `createBackendApp` builds. The default tier passes fakes in; the integration tier passes the real data module on real PostgreSQL.

#### R17 · Strict fakes, the Hono half (KEEP)

Tests build the app through the same factory as production and pass fakes in.

```ts
// Every operation rejects unless the test overrides it, so a route that calls
// something the test didn't expect fails loudly instead of returning undefined.
// `then` and symbols stay undefined, so awaiting or inspecting the fake calls nothing.
export function createTestDataModule(overrides: Partial<DataModule>): DataModule {
  return new Proxy(overrides as DataModule, {
    get: (target, name) =>
      Reflect.get(target, name) ??
      (name === "then" || typeof name === "symbol"
        ? undefined
        : () => Promise.reject(new Error(`${name} not used`))),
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

#### R19 · Security at the edge, the Hono half (KEEP)

- Limit the body size with Hono's `bodyLimit` middleware, and set security headers with `secureHeaders`.
- Authenticate and authorize protected routes in middleware.
- In greenfield projects, the built-in middleware to prefer is `requestId`, `bodyLimit`, `secureHeaders` and `timeout`.

## Tooling

Read with [tooling.md](tooling.md) when setting up a project.

| Concern | Default | Notes |
|---|---|---|
| Web framework | Hono | Install the official Hono agent skill alongside this one for API details |
| Validation | Zod through `@hono/standard-validator` | Any Standard Schema library plugs in the same way |
| TypeScript | The latest major, per `cannyboiz-dependency-management` | |
| Running TS in development | Node's type stripping, e.g. `node --watch src/index.ts` | No `tsx`. Needs erasable syntax (R2), `.ts` relative imports (R3), and no tsconfig `paths`, since Node ignores tsconfig. Use relative imports; a workspace package is for a real boundary (R5, R6), not for a shorter path. package.json `imports` won't work either, because `rewriteRelativeImportExtensions` leaves their `.ts` in the `tsc` output |
| tsconfig | The snippet in tooling.md, for the app and every package | |
| Lint and format | Biome, configured as below | |

- **Check the installed major version.** For example, Hono v5 moves the runtime adapters out of `hono` (`hono/bun` becomes `@hono/bun`), so `hono/<runtime>` imports exist only on v4.

### biome.json

```json
{
  "$schema": "./node_modules/@biomejs/biome/configuration_schema.json",
  "vcs": { "enabled": true, "clientKind": "git", "useIgnoreFile": true },
  "formatter": { "enabled": true, "indentStyle": "space" },
  "linter": {
    "enabled": true,
    "rules": {
      "preset": "recommended",
      "style": { "noNonNullAssertion": "off" },
      "nursery": {
        "noFloatingPromises": "error",
        "useConsistentFunctionStyle": {
          "level": "warn",
          "options": { "style": "declaration", "allowArrowFunctions": true }
        }
      }
    }
  },
  "javascript": { "formatter": { "quoteStyle": "double" } },
  "assist": { "enabled": true, "actions": { "source": { "organizeImports": "on" } } }
}
```

- `useConsistentFunctionStyle` flags only function expressions stored in variables (`const f = function () {}`); declarations and arrow functions both pass (R3).
- Exclude generated migration folders through `files.includes`, e.g. `"!packages/data/drizzle"`.

## Pitfalls

| Problem | Solution |
|---|---|
| A cast right after a validator (`c.req.valid("json") as X`) | Fix the validator's generics so the type flows (R14) |
| A route returns an outcome code with status 200 | Answer the outcome with `refuse(c, result.code)` (R10) |
| A handler written as a separate controller function, losing its inferred param and input types | Write it inline in the route definition (R4) |
| `createFactory()` from `hono/factory` to share the Env type, as the Hono skill advises | Pass the Env type as the generic of `new Hono<Env>()` in each route factory (R4) |
| Installing `@hono/cli@next` with `npm install -D` because the Hono skill says to | In an existing repo, add a tool only through a migration ticket, with the repo's package manager and the prerelease pin policy (`cannyboiz-dependency-management`); verify routes with `app.request` tests (R16) |
| `c.req.json<T>()` treated as validated input | Use validator middleware with a schema; a type argument checks nothing (R13) |
| A relative import ending in `.js`, or with no extension, copied from docs | Use `.ts` (R3). `.js` passes `tsc`, Vitest and the production build, and fails only under type stripping in dev |

## Canonical example: creating and listing Sources

Every rule applied, with the tooling defaults. This is the shape to copy for a new feature. The contract is the one in `SKILL.md` R13.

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

`createApp` under R7 creates the data module once and passes it, with the admin token, into `createBackendApp`, which passes them into each route factory. Another I/O client, such as R1's Storage, is created there too and passed down the same way.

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
