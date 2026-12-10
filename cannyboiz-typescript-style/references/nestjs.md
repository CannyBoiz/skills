# NestJS path

Read this when the repo depends on `@nestjs/core`, or the user chose NestJS for a new backend. It holds what `SKILL.md` leaves to the path: R1, R4, R5 and R7 to R10 in full, the NestJS half of R3, R14 to R17 and R19, the tooling, the pitfalls and the canonical example.

The path follows the **Nest default**: what the official NestJS documentation and `nest new` produce for the project's major version, v12 when this was written. A Nest or Spring developer reads the code without learning a house style; the shared rules in `SKILL.md` are what the house adds. Rules are labelled:

- **NEST DEFAULT**: what the docs and `nest new` prescribe.
- **PICK**: the docs offer several options, and the rule names one.
- **KEEP**: the docs leave it open, and the rule carries a shared habit into Nest.

## Docs

For API details, read the official docs at docs.nestjs.com for the installed major.

## Rules

### Code style

#### R1 · Providers are classes, injected by class (NEST DEFAULT)

Write controllers, services, modules, guards, filters and interceptors as classes with Nest's decorators. A dependency arrives as a constructor parameter property and is injected by its class:

```ts
@Injectable()
export class SourcesService {
  constructor(@InjectDrizzle() private readonly db: NodePgDatabase) {}
}
```

- A provider gets no interface or injection token for the sake of a test: tests replace it with `overrideProvider` (R17).
- A third-party I/O client lives inside a service of your own (`StorageService` holding the `S3Client`), so tests replace the service, never the client.
- Middleware with no dependencies is a plain function, as the docs suggest. So is any other stateless helper.
- Data stays plain objects typed by schemas (R2, R13).

**Why.** Nest's container resolves dependencies from constructor types, and every Nest developer expects this shape. Factories inside a Nest app would mix two styles for no reason.

#### R3 · Naming and file conventions, the NestJS half (NEST DEFAULT)

- Classes and files follow the Nest CLI: `SourcesModule` in `sources.module.ts`, `SourcesController` in `sources.controller.ts`, `SourcesService` in `sources.service.ts`. Exceptions are `<Problem>Exception`, such as `SourceUrlConflictException`, in `sources.exceptions.ts`.
- Relative imports end in `.js`, in every package of the repo. The extension names the emitted file, not the `.ts` source.
- HTTP tests with fakes are `test/*.e2e-spec.ts`; tests on real PostgreSQL are `test/*.integration-spec.ts` (R16). A `*.spec.ts` beside the source tests logic worth a unit test.

### Structure

#### R4 · Controllers stay thin (NEST DEFAULT)

A controller method receives validated input through its parameter decorators (R14), calls the services it needs and returns the result. Business rules, queries and the choice of failure live in services. A controller may orchestrate several services, for example reading a record, inspecting the stored object through `StorageService`, then completing it. Extract a service for such a sequence when a second controller needs the same one. Each resource is a feature module (R6) that holds its controller and service.

A controller answers a failure by letting the service's exception propagate (R8). It never takes `@Res()` to set a status, because that bypasses the interceptors, including the response parse (R15).

**Why.** Every rule lives in one place and can be tested without HTTP. A service invented for one route's sequence is ceremony without payoff.

#### R5 · Services own their queries (NEST DEFAULT)

Register the ORM's Nest integration once, in `AppModule`, with its connection settings from `ConfigService` (R7). Each feature service injects the ORM the way the docs' page for it shows (`@InjectDrizzle()`, `@InjectRepository(Source)`, `PrismaService`) and writes its own queries, with no repository class in between. ORM types stay inside the service: its public methods take and return contract-shaped values (R13, R15). The schema and the migrations live in `src/database/`.

**Why.** Every ORM page in the Nest docs puts the queries in the service. Keeping ORM types inside it means controllers, the response parse and the fakes see only the contract, so one fake service (R17) replaces the whole data path.

### Wiring

#### R7 · Nest's container wires the app; configuration comes from ConfigService (NEST DEFAULT)

`AppModule` is the composition root: it loads configuration, registers the database and the global enhancers, and imports the feature modules. Every provider receives its dependencies through its constructor.

```ts
// src/app.module.ts
const configSchema = z.object({
  DATABASE_URL: z.url(),
  PORT: z.coerce.number().default(3000),
});
export type Config = z.infer<typeof configSchema>;

@Module({
  imports: [
    ConfigModule.forRoot({ isGlobal: true, validationSchema: configSchema }),
    DrizzleModule.forRootAsync({
      inject: [ConfigService],
      useFactory: (config: ConfigService<Config, true>) => ({
        drizzle,
        connection: config.get("DATABASE_URL", { infer: true }),
      }),
    }),
    SourcesModule,
  ],
  providers: [
    {
      provide: APP_PIPE,
      useFactory: () =>
        new StandardSchemaValidationPipe({
          exceptionFactory: (issues) => new RequestValidationException(issues),
        }),
    },
    { provide: APP_FILTER, useClass: ProblemDetailsFilter },
    { provide: APP_INTERCEPTOR, useClass: StandardSchemaSerializerInterceptor },
  ],
})
export class AppModule {}
```

- Configuration loads once through `ConfigModule`, validated at startup by a Zod schema. Providers read it through `ConfigService<Config, true>` with `{ infer: true }`, so its types come from the schema (R14). No provider reads `process.env`.
- I/O clients live in providers, which the container creates once; nothing holds one at module level. `app.enableShutdownHooks()` (R19) lets providers close them in `onModuleDestroy`.
- Global pipes, filters and interceptors are `APP_*` providers in `AppModule`, not `app.useGlobal*()` calls in `main.ts`, because tests build from `AppModule` and never run `main.ts`.

**Why.** It's the same seam as a composition root: every dependency is visible in a constructor, tests swap any provider, and the container owns the order of startup and shutdown.

### Failures

#### R8 · Expected failures are thrown with a stable code (NEST DEFAULT)

A failure that is part of the domain (not found, conflict, not editable) is a `ProblemException` subclass (R9), thrown by the service that detects it. Anything else thrown (the database is down, a bug, malformed data from a dependency) reaches the filter (R10) as an unexpected error and answers 500.

**Why.** It's Nest's exception layer, which every Nest developer expects. The cost, compared with the Hono path's Outcomes, is that an operation's type no longer lists its expected failures, so the code on each exception class is what keeps them explicit.

#### R9 · One exception base carries the code (NEST DEFAULT)

The docs advise "your own exception hierarchy, in which your custom exceptions inherit from the base `HttpException` class." Here the hierarchy's root is `ProblemException`. It holds the status, the code (R3), the `detail` and any extension fields, and passes the code to Nest as `errorCode`:

```ts
// src/errors/problem.exception.ts
// Every expected failure carries a stable code; the filter (R10) writes it as Problem Details.
export class ProblemException extends HttpException {
  constructor(
    status: HttpStatus,
    readonly code: string,
    detail: string,
    readonly extensions: Record<string, unknown> = {},
  ) {
    super(detail, status, { errorCode: code });
  }
}

// src/sources/sources.exceptions.ts
export class SourceUrlConflictException extends ProblemException {
  constructor() {
    super(HttpStatus.CONFLICT, "source_url_conflict", "A Source with this URL already exists.");
  }
}
```

- Each status and `detail` is written once, in its exception class.
- A failure that carries data passes it as an extension: `super(HttpStatus.UNPROCESSABLE_ENTITY, "lesson_publication_incomplete", "…", { missing })`.
- A route that deliberately answers a code differently catches that exception in its controller and throws its own.

**Why.** Each exception class names its status, so no code can lack one. `errorCode` keeps Nest's default body right even where the filter doesn't run.

#### R10 · One filter writes Problem Details (NEST DEFAULT)

One catch-everything filter, registered as `APP_FILTER` (R7), answers every error as Problem Details (R11):

```ts
// src/errors/problem-details.filter.ts
@Catch()
export class ProblemDetailsFilter implements ExceptionFilter {
  private readonly logger = new Logger(ProblemDetailsFilter.name);

  constructor(private readonly httpAdapterHost: HttpAdapterHost) {}

  catch(exception: unknown, host: ArgumentsHost) {
    const { httpAdapter } = this.httpAdapterHost;
    const status =
      exception instanceof HttpException ? exception.getStatus() : HttpStatus.INTERNAL_SERVER_ERROR;
    const requestId = requestContext.getStore()?.requestId ?? randomUUID();
    const problem = describe(exception, status);
    if (problem.code === "internal_error") {
      this.logger.error(`requestId=${requestId}`, exception instanceof Error ? exception.stack : String(exception));
    }
    const response = host.switchToHttp().getResponse();
    httpAdapter.setHeader(response, "Content-Type", "application/problem+json");
    httpAdapter.reply(
      response,
      { type: "about:blank", title: STATUS_CODES[status], status, ...problem, requestId },
      status,
    );
  }
}

// Expected failures carry their own code. Other 4xx errors (an unknown route, a body
// over the limit) take theirs from the status. Everything else hides its details.
function describe(exception: unknown, status: number) {
  if (exception instanceof ProblemException) {
    return { code: exception.code, detail: exception.message, ...exception.extensions };
  }
  if (exception instanceof HttpException && status < 500) {
    return { code: HttpStatus[status]?.toLowerCase() ?? "http_error", detail: exception.message };
  }
  return { code: "internal_error", detail: "An unexpected error occurred." };
}
```

**Why.** It's the docs' "catch everything" filter, written once, so no response leaves in Nest's default `{ statusCode, message }` shape, and no 5xx leaks its message.

### Types and validation

#### R14 · Validation through Standard Schema (PICK)

Request bodies, queries and params are validated by the contract schemas through Nest's Standard Schema support: `@Body({ schema: createSourceRequestSchema })`, with `StandardSchemaValidationPipe` registered as `APP_PIPE` (R7), so every `{ schema }` is checked. Its `exceptionFactory` throws a `RequestValidationException`, which the filter writes with an `errors` list (R11):

```ts
// src/errors/request-validation.exception.ts
type Issue = { message: string; path?: ReadonlyArray<PropertyKey | { key: PropertyKey }> };

export class RequestValidationException extends ProblemException {
  constructor(issues: ReadonlyArray<Issue>) {
    super(HttpStatus.BAD_REQUEST, "request_invalid", "The request has invalid fields.", {
      errors: issues.map((issue) => ({
        path: (issue.path ?? [])
          .map((segment) => String(typeof segment === "object" ? segment.key : segment))
          .join("."),
        message: issue.message,
      })),
    });
  }
}
```

The parameter's type annotation is the one place the schema's type can't flow, since a decorator can't type its parameter, so the compiler never checks it. Annotate it with the type derived from the same schema: `input: CreateSourceRequest` next to `createSourceRequestSchema`. class-validator DTO classes stay out, although the docs list them first.

**Why.** The contracts package is shared with the frontend (R13), which a decorated class can't be. Nest v12 validates Standard Schema natively, so Zod needs no extra library.

#### R15 · The serializer parses responses (PICK)

`StandardSchemaSerializerInterceptor`, registered as `APP_INTERCEPTOR` (R7), parses each response against the schema its handler names with `@SerializeOptions({ schema })`. Every handler that returns a body names one. Services return contract-shaped values (R5), so the serializer parses a mapped row, never a raw one. A mismatch answers 500.

**Why.** The same schemas parse both directions, and each handler states its response contract next to its route.

### Testing

#### R16 · HTTP tests, the NestJS half (NEST DEFAULT)

A test builds the app from `AppModule` with `Test.createTestingModule`, replaces providers with `overrideProvider` (R17), and creates the app on the `NodeAdapter` through `configureApp` (R19), as production does. It sends requests with `app.inject()`, which needs no listening server. The default tier overrides the feature services. The integration tier overrides nothing and points `DATABASE_URL` at real PostgreSQL. Both tiers supply the configuration `AppModule` validates, through Vitest's `test.env` or a setup file.

#### R17 · Strict fakes, the NestJS half (KEEP)

Fakes replace providers with `overrideProvider(SourcesService).useValue(fake)`, on the module graph production uses. The strict fake takes the class, so only the class's own methods reject, and Nest finds no lifecycle hooks on it:

```ts
// test/strict-fake.ts
// Every method of `type` rejects unless the test overrides it, so a call the test
// didn't expect fails loudly. Other names stay undefined, so Nest sees no
// onModuleInit or other lifecycle hook on the fake.
export function createStrictFake<T extends object>(type: { prototype: T }, overrides: Partial<T>): T {
  return new Proxy(overrides as T, {
    get: (target, name) =>
      Reflect.get(target, name) ??
      (name in type.prototype ? () => Promise.reject(new Error(`${String(name)} not used`)) : undefined),
  });
}
```

A typed stub, injected the same way: `vi.fn<SourcesService["createSource"]>().mockRejectedValue(new SourceUrlConflictException())`.

### Security

#### R19 · Security at the edge, the NestJS half (NEST DEFAULT)

`configureApp` holds what `main.ts` applies to the app, so tests run it too:

```ts
// src/configure-app.ts
// main.ts and the tests both call this, so tests run the same middleware as production.
export function configureApp(app: NestNodeApplication): NestNodeApplication {
  app.use(helmet());
  app.use(requestId);
  app.enableShutdownHooks();
  return app;
}
```

- `main.ts` creates the app with `NestFactory.create(AppModule, new NodeAdapter())`, from `@nestjs/platform-node` 12.3 or later, calls `configureApp`, and listens on the configured port.
- The body limit is the adapter's default, 100kb for JSON. Raise it where needed with `app.useBodyParser("json", { limit: "1mb" })` in `configureApp`.
- `@nestjs/authentication` authenticates requests through its global guard, and authorization is a guard too.
- `@nestjs/throttler` rate-limits the endpoints that check a password or issue a credential.
- `requestId` gives each request the ID that Problem Details (R11) and the logs carry:

```ts
// src/request-id.ts
export const requestContext = new AsyncLocalStorage<{ requestId: string }>();

// Reuses a client's X-Request-Id only when it's short and plain, so it can't inject into logs.
const safeRequestId = /^[\w\-=]{1,255}$/;

export function requestId(request: IncomingMessage, response: ServerResponse, next: () => void) {
  const incoming = request.headers["x-request-id"];
  const id = typeof incoming === "string" && safeRequestId.test(incoming) ? incoming : randomUUID();
  response.setHeader("X-Request-Id", id);
  requestContext.run({ requestId: id }, next);
}
```

## Tooling

Read with [tooling.md](tooling.md) when setting up a project. Start from `nest new`, and keep what it generates, with these changes:

| Concern | Default | Notes |
|---|---|---|
| Project | `nest new backend --directory apps/backend --package-manager pnpm --type esm --skip-git`, inside the pnpm workspace | Standard mode. Nest CLI monorepo mode has no place for the frontend |
| HTTP adapter | `@nestjs/platform-node` 12.3 or later, replacing `@nestjs/platform-express` | The docs recommend it from v12.3, and it becomes the default in v13 |
| TypeScript | 6, the v12 schematics' peer dependency | The TypeScript exception in `cannyboiz-dependency-management` |
| tsconfig | The generated one, with `"strict": true` if it's off | Decorators need `experimentalDecorators` and `emitDecoratorMetadata`, so Node's type stripping can't run the app |
| Running in development | `nest start --watch` | |
| Build | `nest build`, which runs `tsc` in standard mode | `tsc --noEmit` stays the CI gate |
| Tests | Vitest, as `nest new --type esm` generates | |
| Lint and format | oxlint and Prettier, as generated. Lint with `oxlint --type-aware` (with `oxlint-tsgolint`), which turns on `no-floating-promises` | One linter and formatter for the whole repo, contracts and frontend included |
| Validation | Zod through Nest's Standard Schema support (R14) | No class-validator or class-transformer |
| ORM | Its Nest integration, registered in `AppModule` (R5) | Drizzle: `@nestjs/drizzle` |

## Pitfalls

| Problem | Solution |
|---|---|
| `@Body({ schema: x }) input: Y`, with `Y` from another schema | Annotate with the type derived from the same schema; the compiler can't check it (R14) |
| `@Body({ schema })` or `@Param({ schema })` whose schema import is `undefined`, for example from a stale build of the contracts package | `StandardSchemaValidationPipe` skips a missing schema without an error, so nothing is validated. Build the contracts package before running or testing the app ([tooling.md](tooling.md)), and give each route a 400 test that asserts the service was never called (R16) |
| A handler that returns a body with no `@SerializeOptions({ schema })` | Name the response schema on every handler that returns a body (R15) |
| A DTO class or entity that `nest g resource` generated, kept as the API's type | Replace it with the contract schemas (R13, R14) |
| A provider class imported with `import type` | Import it as a value. With `import type`, the constructor's metadata loses the class, and Nest can't resolve the dependency (R1) |
| `throw new NotFoundException("…")` in a service | Throw a `ProblemException` subclass with a stable code (R8, R9) |
| `@Res()` to set a status | Throw the exception and let the filter answer (R4, R10) |
| `app.useGlobalPipes()`, `useGlobalFilters()` or `useGlobalInterceptors()` in `main.ts` | Register them as `APP_*` providers in `AppModule`, which tests build from (R7) |
| An e2e test that calls `createNestApplication()` with no adapter | Pass `new NodeAdapter()` and call `configureApp`; with no adapter, the test runs on Express (R16) |
| `DrizzleModule.forRoot({ connection: process.env.DATABASE_URL! })`, copied from the docs | `forRootAsync` with `ConfigService` (R7) |
| `configService.get<string>("X")` | `ConfigService<Config, true>` with `{ infer: true }`, so the type comes from the schema (R7, R14) |
| `synchronize: true`, copied from the TypeORM docs | Migrations from committed files ([tooling.md](tooling.md), ORM criterion 4) |
| A relative import ending in `.ts`, or with no extension | End it in `.js` (R3) |

## Canonical example: creating and listing Sources

Every rule applied, with the tooling defaults. This is the shape to copy for a new feature. The contract is the one in `SKILL.md` R13. The wiring is R7's `AppModule` and R19's `configureApp`. The exception is R9's `SourceUrlConflictException`. Authentication (R19) is left out, to keep the example to one feature.

### Service (R1, R5, R8, R12, R15)

```ts
// src/sources/sources.service.ts
import type { CreateSourceRequest, SourceListResponse, SourceResponse } from "@app/contracts";
import { Injectable } from "@nestjs/common";
import { InjectDrizzle } from "@nestjs/drizzle";
import type { NodePgDatabase } from "drizzle-orm/node-postgres";

import { isPostgresError } from "../database/postgres-errors.js";
import { type SourceRow, sources } from "../database/schema.js";
import { SourceUrlConflictException } from "./sources.exceptions.js";

@Injectable()
export class SourcesService {
  constructor(@InjectDrizzle() private readonly db: NodePgDatabase) {}

  async createSource(input: CreateSourceRequest): Promise<SourceResponse> {
    try {
      const [row] = await this.db
        .insert(sources)
        .values({ url: input.url, publishedAt: input.publishedAt ? new Date(input.publishedAt) : null })
        .returning();
      return toSource(row);
    } catch (error) {
      // The unique constraint decides, so concurrent duplicates can't both succeed.
      if (isPostgresError(error, "23505")) throw new SourceUrlConflictException();
      throw error;
    }
  }

  async listSources(): Promise<SourceListResponse> {
    const rows = await this.db.select().from(sources).orderBy(sources.id);
    return { items: rows.map(toSource) };
  }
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

### Controller and module (R1, R4, R6, R14, R15)

```ts
// src/sources/sources.controller.ts
import {
  type CreateSourceRequest,
  createSourceRequestSchema,
  type SourceListResponse,
  type SourceResponse,
  sourceListResponseSchema,
  sourceResponseSchema,
} from "@app/contracts";
import { Body, Controller, Get, Post, SerializeOptions } from "@nestjs/common";

import { SourcesService } from "./sources.service.js";

@Controller("api/admin/sources")
export class SourcesController {
  constructor(private readonly sources: SourcesService) {}

  @Post()
  @SerializeOptions({ schema: sourceResponseSchema })
  createSource(
    @Body({ schema: createSourceRequestSchema }) input: CreateSourceRequest,
  ): Promise<SourceResponse> {
    return this.sources.createSource(input);
  }

  @Get()
  @SerializeOptions({ schema: sourceListResponseSchema })
  listSources(): Promise<SourceListResponse> {
    return this.sources.listSources();
  }
}

// src/sources/sources.module.ts
@Module({ controllers: [SourcesController], providers: [SourcesService] })
export class SourcesModule {}
```

### Test (R16, R17)

```ts
// test/sources.e2e-spec.ts
import { type NestNodeApplication, NodeAdapter } from "@nestjs/platform-node";
import { Test } from "@nestjs/testing";
import { afterEach, expect, test } from "vitest";

import { AppModule } from "../src/app.module.js";
import { configureApp } from "../src/configure-app.js";
import { SourceUrlConflictException } from "../src/sources/sources.exceptions.js";
import { SourcesService } from "../src/sources/sources.service.js";
import { createStrictFake } from "./strict-fake.js";

let app: NestNodeApplication;
afterEach(() => app.close());

async function startApp(sources: Partial<SourcesService>) {
  const moduleRef = await Test.createTestingModule({ imports: [AppModule] })
    .overrideProvider(SourcesService)
    .useValue(createStrictFake(SourcesService, sources))
    .compile();
  app = configureApp(moduleRef.createNestApplication<NestNodeApplication>(new NodeAdapter()));
  await app.init();
}

test("a duplicate Source URL answers 409 source_url_conflict", async () => {
  await startApp({
    async createSource() {
      throw new SourceUrlConflictException();
    },
  });

  const response = await app.inject({
    method: "POST",
    url: "/api/admin/sources",
    payload: { url: "https://example.com/source", publishedAt: null },
  });

  expect(response.statusCode).toBe(409);
  expect(response.headers["content-type"]).toBe("application/problem+json");
  expect(response.json().code).toBe("source_url_conflict");
});
```
