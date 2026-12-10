# Axes, vocabulary and where the style stands

Background for `SKILL.md`: the vocabulary, the five axes TS codebases differ along, where this style sits on each, and every rule's Spring/.NET root. Read it to explain why code is shaped this way; the rules themselves live in `SKILL.md` and the path references (`hono.md`, `nestjs.md`).

## Rule labels

- **KEEP**: a Spring/.NET habit that translates well into TypeScript. Keep it, written in TS idiom.
- **PURIST**: a place where a C#/Java instinct fights TypeScript. Follow the idiomatic TS way instead.

A KEEP rule names its **Spring/.NET root** and what **a TS developer reads it as**. That pairing is the point of the recipe: the identity stays, the accent goes.

## Vocabulary

Some terms are established; others are a working vocabulary created while analyzing my code. The five axes are a framework for this recipe, not an industry standard.

| Term | Status | Meaning here |
|---|---|---|
| Axis (the five axes) | Invented here | A dimension along which TS codebases differ. The grouping is ours; the categories inside mostly use established names. |
| TS/JS purist | Invented here | Shorthand for a developer who writes idiomatic, mainstream TypeScript. Not someone who rejects classes or types on principle. |
| Typical TS developer | Invented here | A generalization from common practice in Hono, Express and Fastify projects, tutorials and open source. Not survey data. |
| KEEP / PURIST | Invented here | The rule labels above. |
| Path | Recipe-specific | One of the style's two framework variants, Hono or NestJS, each with its own reference file. |
| Nest default | Recipe-specific | What the NestJS docs and `nest new` produce for the project's major version; where the docs offer options, the one the skill names. The NestJS path's yardstick. |
| NEST DEFAULT / PICK | Invented here | NestJS path labels: a rule that is the Nest default, or a rule that names one of several options the docs offer. |
| Type complexity budget | Invented here | R18's limit on how complex types may get in feature code |
| Outcome | Recipe-specific | The discriminated union an operation returns: `{ ok: true; value } \| { ok: false; code }` (R9). |
| Outcome code | Recipe-specific | A `snake_case` string naming an expected failure, carried in an Outcome's `code`, e.g. `source_url_conflict`. |
| Refusal table | Recipe-specific | The one table mapping every outcome code to a status and a `detail` (R10). |
| `refuseWith` | Recipe-specific | Helper that answers an outcome code as Problem Details, from a route's overrides or else from the refusal table (R10). |
| Strict fake | Recipe-specific | An injected fake whose operations reject unless the test overrides them (R17). |
| Fat handler | Informal | A route callback containing validation, data access, rules and formatting. Close to Martin Fowler's "transaction script". |
| Functional dependency injection | Informal | Passing dependencies as function parameters instead of resolving them from a container. |
| Type gymnastics | Informal | Type-level programming with conditional, recursive and template literal types |
| Factory function | Established | A function that builds and returns an object, typically `createX(deps)`. |
| Composition root | Established | The one place where an application's dependencies are created and wired (Mark Seemann, from the .NET DI literature). |
| Ports and adapters / hexagonal | Established | Core logic talks to the outside world through interfaces (ports) with swappable implementations (adapters). Alistair Cockburn. |
| Errors as values | Established | Returning failures as data instead of throwing them, like Rust's `Result` or Go's `error`. |
| Discriminated union | Established (TS) | A union of object types told apart by a literal field, e.g. `ok: true` vs. `ok: false`. |
| Problem Details | Standard | RFC 9457 JSON error format: `type`, `title`, `status`, `detail`, `instance`, plus extensions. |
| Test double / fake | Established | A stand-in for a real dependency in tests (Gerard Meszaros). |
| Module mocking | Common | Replacing an imported module through the test runner, e.g. `vi.mock`. |

## The five axes

Codebases differ along several independent axes, and any real codebase picks one category on each. Axes 1 to 3 came first; axes 4 and 5 were added after comparing my code with typical TS code.

### Axis 1: How code is written

| Category | What it looks like | Common in |
|---|---|---|
| Class-based OOP | `class UserService { constructor(private repo: Repo) {} }`, often with decorators | NestJS, Angular, TypeORM; developers from Java/C# |
| Factory functions + interfaces | `createUserService(repo): UserService` returns an object literal; private state lives in the closure | Express, Fastify and Hono codebases that care about testability |
| Plain module functions | `export async function getUser(id)` importing whatever it needs | Most modern TS; the most common style |
| Functional | Immutability, pure functions, composition. Light end: `map`/`filter`, no mutation. Heavy end: fp-ts, Effect | Light end everywhere; heavy end in niche teams |
| Schema-driven (a layer) | A Zod schema is the source of truth for both runtime validation and the static type | Combined with any of the above; very TS-specific |

### Axis 2: How the project is structured

| Category | What it looks like | Common in |
|---|---|---|
| Fat handler | Everything inside the route callback | Tutorials, small APIs, Next.js API routes |
| Layered | Controller → service → repository, split by technical role | Spring, ASP.NET, NestJS, Express projects copying them |
| Feature-based (vertical slices) | One folder per feature holding its routes, logic, schema and tests | Increasingly the default in modern TS |
| Clean / hexagonal | Core logic imports no framework; ports and adapters at the edges | DDD-minded teams, large backends |
| Framework-driven | The framework decides: file-based routing, server actions | Next.js, Remix, SvelteKit |

### Axis 3: How dependencies are wired

| Category | What it looks like | Common in |
|---|---|---|
| DI container | Decorators or a registry resolve dependencies | NestJS, tsyringe, InversifyJS |
| Manual injection | Dependencies passed into factories, wired once in a composition root | Testability-focused codebases; Go |
| Direct imports | `import { db } from "./db"` anywhere | Most lightweight TS backends |
| Request context | Middleware attaches dependencies to the request (`c.var`, `res.locals`) | Hono and Express apps, often for per-request data |

### Axis 4: How failures are handled

| Category | What it looks like | Common in |
|---|---|---|
| Exceptions + global handler | Throw (e.g. `HTTPException`), catch once in `onError` | Typical TS; Spring/.NET |
| Errors as values, light | Return a literal union or `{ ok: false, code }` | Growing in TS; Go |
| Errors as values, heavy | `Result`/`Either` types from neverthrow, fp-ts or Effect | Niche, FP-minded teams |
| Split by kind | Expected failures returned as values, unexpected ones thrown | Rust (`Result` vs. panic), careful TS codebases |

A sub-axis is the **error format**: an ad hoc `{ error: "message" }` (typical TS) versus a standard like RFC 9457 Problem Details with a stable code (supported by ASP.NET Core and Spring 6, rarer in TS).

### Axis 5: How code is tested

| Category | What it looks like | Common in |
|---|---|---|
| Module mocking | `vi.mock("../db")` swaps imports through the test runner | Typical TS with direct imports |
| Injected fakes | Tests build the app with fake dependencies passed in | Manual-injection codebases; Go |
| Real dependencies only | Every test runs against a real test database | Many TS projects that skip unit tests |
| Container mocks | Mockito or Moq registered in the DI container | Spring/.NET |

A second dimension is **where tests assert**: at the HTTP boundary (status, body, headers) or on internals (which method was called, in what order).

## Where the style stands

| Axis | Spring/.NET default | Hono path | NestJS path | Typical TS developer |
|---|---|---|---|---|
| 1. Code style | Classes with annotations/attributes | Factory functions + interfaces (`createDataModule`, `createAdminSourceRoutes`, `Storage`) | Classes injected by class (`SourcesService`, `SourcesController`) | Plain module functions |
| 1. Types and validation | DTO classes with validation annotations | A shared Zod contracts package | The same package, through Nest's Standard Schema support | Zod, often defined per route |
| 2. Structure | Controller → service → repository | Two layers: thin routes → a data module package; routes grouped by boundary, then resource | Feature modules: thin controllers → services that own their queries | Feature folders, or fat handlers |
| 3. Wiring | DI container | Manual injection from one composition root (`createApp`) | Nest's container, with `AppModule` as the composition root | Direct imports of a shared `db` |
| 4. Failures | Exceptions + global handler | Split by kind: Outcomes for expected failures, thrown errors for unexpected ones | Exceptions with a stable code (`ProblemException`), one catch-everything filter | Exceptions + `onError` |
| 4. Error format | Framework Problem Details or custom error DTOs | RFC 9457 Problem Details with stable `code` and `requestId` | The same | Ad hoc `{ error: string }` |
| 5. Testing | Container mocks (Mockito/Moq) | Strict injected fakes asserting at the HTTP boundary, typed spies for effects a client can't see; an integration tier on real PostgreSQL | The same, with fakes passed to `overrideProvider` and requests sent with `app.inject()` | `vi.mock`, or a real test database only |

### Reading the table

The Hono path isn't a muddled middle between OOP and purist TypeScript. It's a third, recognized tradition: **ports and adapters written with functions**. It's close to idiomatic Go: `createAdminSourceRoutes(data)` is Go's `NewSourceHandler(store)`, and Outcomes play the role of Go's returned errors. Every piece is standard in at least one world. What keeps it readable is applying the rules consistently.

The NestJS path is the other tradition, the Spring one: an opinionated framework with a container, closest to Spring Boot. It keeps the identity (contracts, Problem Details, database invariants, HTTP-boundary tests with strict fakes) and takes Nest's accent instead of plain TypeScript's, so a Nest or Spring developer reads it without learning a house style.

### What turns a middle ground into an anti-pattern

1. **Ceremony without payoff.** `I`-prefixed interfaces with exactly one implementation, decorators and a DI container hand-added to a small Hono app, abstract base classes. Java written in TypeScript.
2. **Inconsistency.** The same kind of failure thrown in one module and returned in another; classes here and factories there for no reason. Readers start wondering whether the difference means something.

## Rules at a glance

R1, R4, R5 and R7 to R10 in this table describe the Hono path; the NestJS path's versions follow it.

| Rule | Axis | Label | Spring/.NET root | A TS developer reads it as |
|---|---|---|---|---|
| R1 Factory modules | Code style | KEEP | A service class implementing an interface | A factory function, common and unsurprising |
| R2 No C#/Java carry-overs | Code style | PURIST | Replaces `enum Status`, `IUserService`, DTO classes, annotating every variable | Idiomatic TS |
| R3 Naming and files | Code style | KEEP | — | Ordinary conventions, kept identical across projects |
| R4 Thin handlers | Structure | KEEP | Thin controllers | Routes calling modules, the most common split in Express and Hono |
| R5 One persistence package | Structure | KEEP | A repository layer or data access project | A workspace package with a narrow public API, idiomatic in pnpm monorepos |
| R6 Real boundary, then resource | Structure | KEEP | — | Feature folders when nothing else divides the code |
| R7 Composition root | Wiring | KEEP | Constructor injection wired in `Program.cs` or a `@Configuration` class | Manual DI, less common than direct imports but immediately understandable |
| R8 Return expected, throw unexpected | Failures | KEEP | Exceptions, sharpened into Rust's `Result` vs. panic split | Errors as values, familiar from Go and Rust and growing in TS |
| R9 Outcomes | Failures | KEEP | `Result<T>` / OneOf | The same shape as Zod's `safeParse` result |
| R10 One refusal table | Failures | KEEP | — | — |
| R11 Problem Details | Failures | KEEP | ASP.NET Core `ProblemDetails` / Spring 6 `ProblemDetail` | Less common than `{ error }`, but a published standard needs no explanation |
| R12 Database invariants | Failures | KEEP | — | — |
| R13 Schema as source of truth | Types | KEEP | Shared DTO assemblies or OpenAPI contracts | Schema-first, mainstream in modern TS |
| R14 No `as` | Types | PURIST | Replaces `c.req.valid("json") as CreateSourceRequest` | Idiomatic TS |
| R15 Parse at every boundary | Types | KEEP | — | Some TS developers call output parsing redundant; keep it anyway |
| R18 Type complexity budget | Types | KEEP | Using annotation processors, source generators and reflection-based frameworks without writing them yourself; level 3 is TypeScript's version of that machinery | Normal restraint for application code |
| R16 Test each thing where it lives | Testing | KEEP | — | HTTP tests through `app.request` are common in Hono; schema and fault tests are rare |
| R17 Strict injected fakes | Testing | KEEP | Contrasts with container mocks (Mockito/Moq) | Less common than `vi.mock` with direct imports, but easy to follow once the strict-fake helper's comment explains it |
| R19 Security at the edge | Security | KEEP | The Spring Security filter chain and the ASP.NET Core middleware pipeline (request size limits, CORS policy, authentication middleware) | Standard Hono middleware |

On the NestJS path:

| Rule | NestJS path | Label | Spring root |
|---|---|---|---|
| R1 Providers are classes | `@Injectable()` classes injected by class | NEST DEFAULT | `@Service` beans with constructor injection |
| R4 Thin controllers | Controllers call services; services hold the rules | NEST DEFAULT | Thin `@RestController` |
| R5 Services own their queries | The ORM's Nest integration, injected into services | NEST DEFAULT | Spring Data repositories used by services |
| R7 Nest's container | `AppModule` as composition root, `ConfigService` for configuration | NEST DEFAULT | The Spring container and `@ConfigurationProperties` |
| R8–R10 Exceptions | `ProblemException` subclasses, one catch-everything filter | NEST DEFAULT | Exceptions mapped to `ProblemDetail` in `@ControllerAdvice` |
| R14 Standard Schema validation | `@Body({ schema })` with the contract schemas | PICK | Bean Validation on DTOs |
| R15 Serializer parses responses | `StandardSchemaSerializerInterceptor` with `@SerializeOptions({ schema })` | PICK | Jackson with response DTOs |
| R19 Node adapter | `@nestjs/platform-node`, helmet, guards, throttler | NEST DEFAULT | The Security filter chain |

The two PURIST rules share one theme: **let TypeScript's type system carry more weight than C# habits assume.** Everything about structure, boundaries and testing is identity worth keeping.

## Maintaining this skill

- When I break a rule on purpose, I note why next to the rule. When the skill changes, I bump its version (major.minor.patch) at the top of `SKILL.md`: the major when a rule changes so that existing code would need a migration ticket, the minor for a new rule or guidance, and the patch for fixes that change no rule.
- Test changes with realistic prompts, then check each result against R1 to R19. Run each prompt on a Hono repo and on a NestJS repo, where its feature doesn't exist yet; ez-dk-citizen already has the first two:
  - "Add a route to delete a Draft Lesson, returning 409 if it isn't a Draft."
  - "Add a data module operation that renames a Source, with not-found and URL-conflict cases."
  - "Here's an Express handler from a tutorial; rewrite it in my style."
  - "Start a new backend for a lesson-planning app." (Checks the Hono-or-NestJS question and its recommendation.)
- The recipe should describe how I actually write TypeScript, not how I once planned to.
