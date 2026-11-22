# Tooling

Read this when setting up a project, together with the tooling section of the path reference ([hono.md](hono.md) or [nestjs.md](nestjs.md)). In an existing repo, its tooling is a convention (`SKILL.md` step 1): change a tool only through a migration ticket.

## Setting up a project

1. Add the opt-in to the new repo's `AGENTS.md`, so later sessions load the skill:

   ```md
   ## TypeScript style

   Server-side TypeScript follows the `cannyboiz-typescript-style` skill.
   ```

2. Add dependencies and set up pnpm with the `cannyboiz-dependency-management` skill.
3. Apply the defaults below, then the path's.

## Version policy

Versions are chosen, pinned and upgraded by the `cannyboiz-dependency-management` skill.

- **Check the installed major version** before using version-specific APIs, or before following docs and other skills, which may describe a newer major than the project uses.

## Documentation

Look up current documentation instead of relying on memory; the path reference says where.

## Defaults

These hold on both paths. The path reference adds the web framework, the TypeScript major, the development loop, and the linter and formatter.

| Concern | Default | Notes |
|---|---|---|
| Package manager | pnpm workspaces, one root lockfile | Add a task runner only when plain `pnpm --filter` scripts are outgrown. The pnpm version, supply-chain settings and updates follow the `cannyboiz-dependency-management` skill |
| Module system | ESM only (`"type": "module"`) | |
| TypeScript config | The snippet below, for every workspace package | On the Hono path the app uses it too; the NestJS app keeps the one `nest new` generates |
| Workspace packages | Build a package before running or testing the packages that depend on it | `exports` points `types` at `src/*.ts` for live editor types and `default` at `dist/*.js`, which is what Node loads |
| Production | Compile with `tsc`, run the emitted JavaScript | `tsc --noEmit` is the type-check gate in CI; type stripping checks nothing |
| Tests | Vitest across the whole repo | One runner and one assertion style (R17) |
| Validation | Zod, through the path's validation (R14) | |
| ORM | Flexible, meeting the criteria below | Prior experience: Drizzle with Drizzle Kit |
| Frontend | Flexible, meeting the criteria below | Prior experience: React with Vite, Vitest and Testing Library |

### tsconfig.json

```json
{
  "compilerOptions": {
    "target": "ESNext",
    "module": "NodeNext",
    "strict": true,
    "verbatimModuleSyntax": true,
    "erasableSyntaxOnly": true,
    "rewriteRelativeImportExtensions": true,
    "skipLibCheck": true,
    "types": ["node"],
    "rootDir": "src",
    "outDir": "dist"
  },
  "include": ["src/**/*.ts"]
}
```

- `verbatimModuleSyntax` enforces `import type`; `erasableSyntaxOnly` enforces R2.
- TypeScript 7 rejects `outDir` without an explicit `rootDir` (TS5011).
- `types` lists the global type packages explicitly.
- A package with a config file at its root, such as the data package's `drizzle.config.ts`, sets `"rootDir": "."` so `tsc` checks that file too. Its `exports` then point at `dist/src/`.

## Choosing an ORM

Any ORM or query builder fits if it can:

1. stay inside the data layer, with nothing ORM-specific in that layer's public API: the data package on the Hono path, the services on the NestJS path (R5);
2. report constraint violations with a stable error code, either the database's own (PostgreSQL's `23505`) or a documented ORM equivalent, so the data layer can turn them into expected failures (R12);
3. run multi-step changes in one transaction and lock rows (`FOR UPDATE`) inside it (R12);
4. generate or apply migrations from files committed to the repo;
5. type query results precisely enough that no casts are needed (R14).

Drizzle meets all five. Prisma or Kysely, for example, can meet them too. On the NestJS path, prefer an ORM with a Nest integration in the docs (TypeORM, Drizzle, Prisma, MikroORM, Sequelize).

## Choosing a frontend

This is guidance for choosing the stack at project start; the skill sets no rules for frontend code. Any framework fits if it can:

1. import the shared contracts package, so request and response types come from the same Zod schemas as the backend (R13);
2. decide what to show from the Problem Details `code`, never by parsing the English `detail` (R11);
3. run its tests on Vitest with a user-centred testing library.

React with Vite meets all three. A frontend that type-checks the contracts package's source sets `allowImportingTsExtensions`, which requires `noEmit`; the `create-vite` react-ts template sets both. When a framework's tooling depends on TypeScript's API, the TypeScript exception in `cannyboiz-dependency-management` applies.
