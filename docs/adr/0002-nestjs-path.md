# NestJS is a second framework path, chosen per greenfield

`cannyboiz-typescript-style` covers NestJS as well as Hono. Nest is opinionated and close to Spring, so a Spring or Nest developer reads a Nest backend without learning a house style. A new backend starts with the agent asking "Hono or NestJS?" and recommending one from the project (NestJS when the context doesn't decide); an existing repo's `package.json` decides. The NestJS rules follow the **Nest default** for v12, and where the docs offer options, the skill names a pick:

- **Zod contracts** over class-validator DTO classes, although the docs list class-validator first and most Nest code uses it: the contracts package is shared with the frontend, and a decorated class can't be.
- **`StandardSchemaSerializerInterceptor`** over `ClassSerializerInterceptor`, so the same Zod schemas parse responses.
- **No `enum`**, matching the docs' literal union. The contracts package can't hold one anyway: the frontend type-checks it with `erasableSyntaxOnly`.
- **`NodeAdapter`** over Express and Fastify: the docs recommend it from v12.3, it becomes the default in v13, and Nest's benchmark puts it about 5% ahead of Fastify.

## Considered Options

- **Two skills, one per framework**: rejected. The rules both paths share (contracts, Problem Details, database invariants, no casts, strict fakes) would exist twice and drift, and the "Hono or NestJS?" question would have no home.
- **Typical Nest as the yardstick** (what most Nest developers write): rejected. No source records it, and it points at pre-v12 defaults (CommonJS, Jest, ESLint, Passport) and at class-validator.
- **Hono rules with exceptions for Nest**: rejected. Nest needs classes, its container and its exceptions, so most structure rules would be exceptions, and step 1 would have proposed a migration ticket in every Nest repo.

## Consequences

The paths disagree on purpose, so a reader comparing them shouldn't "fix" one toward the other:

- **Failures.** Hono returns expected failures as Outcomes and maps them through one refusal table. Nest throws exceptions that extend `HttpException` and carry an `errorCode`, as the Nest docs advise, and one filter writes Problem Details. On the Nest path, an operation's type no longer lists its expected failures.
- **Persistence.** Hono keeps the ORM in one workspace package. Nest services query the ORM directly, as every Nest ORM page shows, and return contract-shaped values; only convention stops another file from importing the driver.
- **Tooling.** Nest repos pin TypeScript 6 (the v12 schematics' peer dependency), import relative files with `.js`, lint with oxlint, and can't run on Node's type stripping, which rejects decorators.
