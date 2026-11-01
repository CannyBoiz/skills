# Tooling

Read this when setting up a project or touching dependencies. In an existing repo, its tooling is a convention (`SKILL.md` step 1): change a tool only through a migration ticket.

## Setting up a project

1. Add the opt-in to the new repo's `AGENTS.md`, so later sessions load the skill:

   ```md
   ## TypeScript style

   Server-side TypeScript follows the `kanku-typescript-style` skill.
   ```

2. Look up every version under the version policy; version numbers remembered from training are stale.
3. Apply the defaults below.
4. Install the official Hono skill alongside this one, if it's missing (`gh skill install honojs/skills hono --agent claude-code --scope user`). The "Other skills" paragraph in `SKILL.md` says how the two split responsibilities.

## Version policy

- **Node.js**: the latest LTS line. Its built-in type stripping runs `.ts` files directly, which the defaults rely on.
- **Everything else** (TypeScript, pnpm, frameworks, libraries): the latest stable release. Add a dependency at its `latest` (`pnpm add zod@latest`). On any task that touches dependencies, run `pnpm outdated -r` and report what is behind.
- Commit the lockfile.
- **Check the installed major version** before using version-specific APIs, or before following docs and other skills, which may describe a newer major than the project uses. For example, Hono v5 moves the runtime adapters out of `hono` (`hono/bun` becomes `@hono/bun`), so `hono/<runtime>` imports exist only on v4.

Two exceptions:

- **A prerelease, adopted on purpose.** First run `npm view <package> dist-tags`: when `latest` already gives the version you need, the normal policy applies. Otherwise pin every package of that family to the same exact version, with no caret (for example `drizzle-orm` and `drizzle-kit`), and upgrade them together in one change. A caret on a prerelease lets one package move to a newer prerelease while its sibling stays behind.
- **TypeScript, when a tool depends on its API.** When a tool you need can't use the latest TypeScript major yet (for example typescript-eslint, or the language tooling for Vue, Svelte, Astro or Angular), use the newest major that tool supports.

## Documentation

Look up current documentation instead of relying on memory. For Hono, fetch the index at `https://hono.dev/llms.txt`, then request individual pages with the `Accept: text/markdown` header.

## Defaults

| Concern | Default | Notes |
|---|---|---|
| Package manager | pnpm workspaces, one root lockfile | Add a task runner only when plain `pnpm --filter` scripts are outgrown |
| Module system | ESM only (`"type": "module"`) | |
| TypeScript config | The snippet below | |
| Running TS in development | Node's type stripping, e.g. `node --watch src/index.ts` | No `tsx`. Needs erasable syntax (R2), `.ts` relative imports (R3), and no tsconfig `paths`, since Node ignores tsconfig. Use relative imports; a workspace package is for a real boundary (R5, R6), not for a shorter path. package.json `imports` won't work either, because `rewriteRelativeImportExtensions` leaves their `.ts` in the `tsc` output |
| Workspace packages | Build a package before running or testing the packages that depend on it | `exports` points `types` at `src/*.ts` for live editor types and `default` at `dist/*.js`, which is what Node loads (R5) |
| Production | Compile with `tsc`, run the emitted JavaScript | `tsc --noEmit` is the type-check gate in CI; type stripping checks nothing |
| Tests | Vitest across the whole repo | One runner and one assertion style (R17) |
| Lint and format | Biome, configured as below | |
| Web framework | Hono | Install the official Hono agent skill alongside this one for API details (`SKILL.md`, "Other skills") |
| Validation | Zod through `@hono/standard-validator` | Any Standard Schema library plugs in the same way |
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
- A package with a config file at its root, such as the data package's `drizzle.config.ts`, sets `"rootDir": "."` so `tsc` checks that file too. Its `exports` then point at `dist/src/` (R5).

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

## Choosing an ORM

Any ORM or query builder fits if it can:

1. live entirely inside the data package, with nothing ORM-specific in the module's public API (R5);
2. report constraint violations with a stable error code, either the database's own (PostgreSQL's `23505`) or a documented ORM equivalent, so the module can turn them into outcomes (R12);
3. run multi-step changes in one transaction and lock rows (`FOR UPDATE`) inside it (R12);
4. generate or apply migrations from files committed to the repo;
5. type query results precisely enough that no casts are needed (R14).

Drizzle meets all five. Prisma or Kysely, for example, can meet them too.

## Choosing a frontend

This is guidance for choosing the stack at project start; the skill sets no rules for frontend code. Any framework fits if it can:

1. import the shared contracts package, so request and response types come from the same Zod schemas as the backend (R13);
2. decide what to show from the Problem Details `code`, never by parsing the English `detail` (R11);
3. run its tests on Vitest with a user-centred testing library.

React with Vite meets all three. A frontend that type-checks the contracts package's source sets `allowImportingTsExtensions`, which requires `noEmit`; the `create-vite` react-ts template sets both. When a framework's tooling depends on TypeScript's API, the TypeScript exception above applies.
