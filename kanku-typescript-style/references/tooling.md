# Tooling

Read this when setting up a project or touching dependencies, and at the end of every ticket, for the update check. In an existing repo, its tooling is a convention (`SKILL.md` step 1): change a tool only through a migration ticket.

## Setting up a project

1. Add the opt-in to the new repo's `AGENTS.md`, so later sessions load the skill:

   ```md
   ## TypeScript style

   Server-side TypeScript follows the `kanku-typescript-style` skill.
   ```

2. Look up every version under the version policy; version numbers remembered from training are stale.
3. Apply the defaults below.
4. Install the official Hono skill alongside this one, if it's missing (`gh skill install honojs/skills hono --agent claude-code --scope user`). The "Other skills" paragraph in `SKILL.md` says how the two split responsibilities.
5. Install Matt Pocock's skills, if they're missing (`claude plugin install mattpocock-skills@claude-plugins-official`). Then ask me to run `/mattpocock-skills:setup-matt-pocock-skills`, which only I can invoke: it writes the `## Agent skills` section of `AGENTS.md`, naming the issue tracker and triage labels that the update check's tickets use.
6. Set up an update bot that meets the criteria in "Choosing an update bot".

## Version policy

- **Node.js**: the latest LTS line. Its built-in type stripping runs `.ts` files directly, which the defaults rely on.
- **Everything else** (TypeScript, pnpm, frameworks, libraries): add a dependency at its `latest` (`pnpm add zod@latest`). pnpm resolves it, without a warning, to the newest stable release older than `minimumReleaseAge`, which can be one behind the registry's `latest`, and writes a caret range. An exact version younger than the gate fails with `ERR_PNPM_NO_MATURE_MATCHING_VERSION`. After that, versions stay as locked until I approve an upgrade (see "Checking for updates").
- Commit the lockfile.
- **Check the installed major version** before using version-specific APIs, or before following docs and other skills, which may describe a newer major than the project uses. For example, Hono v5 moves the runtime adapters out of `hono` (`hono/bun` becomes `@hono/bun`), so `hono/<runtime>` imports exist only on v4.
- **Hotfix.** A security fix that can't wait goes into `minimumReleaseAgeExclude` as that exact version (`zod@4.6.7`), not as the package name, which would exempt every later release too. With the entry in place, `pnpm add zod@latest` picks that version and keeps the caret. A comment beside the entry says why, and that the entry is removed on the next task that touches dependencies, once that version is older than the gate. Until then, every install needs the entry: a locked version younger than the gate fails `pnpm install`, with or without `--frozen-lockfile`. Never lower `minimumReleaseAge`.

Two exceptions:

- **A prerelease, adopted on purpose.** First run `npm view <package> dist-tags`: when `latest` already gives the version you need, the normal policy applies. Otherwise pin every package of that family to the same exact version, with no caret (for example `drizzle-orm` and `drizzle-kit`), and upgrade them together in one change. A caret on a prerelease lets one package move to a newer prerelease while its sibling stays behind.
- **TypeScript, when a tool depends on its API.** When a tool you need can't use the latest TypeScript major yet (for example typescript-eslint, or the language tooling for Vue, Svelte, Astro or Angular), use the newest major that tool supports.

### Checking for updates

Never upgrade on your own. Check, report and ask.

- **When.** At the end of every ticket, whatever it changed. If the registry can't be reached, the report says the check didn't run.
- **What counts.** Stable releases only: the `latest` dist-tag, no `next`, `beta` or `rc`, and only once older than `minimumReleaseAge`. `pnpm outdated -r` already applies the gate: its Latest column shows the newest release older than it and hides younger ones. A new Node.js LTS line and a new pnpm release count too; `pnpm outdated` doesn't list them, so look them up and filter by age yourself (`npm view pnpm time`). Other container images, such as a database's, don't count: a database major means migrating data, and a bot with CI covers images. Also run `pnpm audit` at the workspace root, which checks every workspace package. Run it even when a bot sends alerts, since it works on any host.
- **Blast radius**, for each update:
  - current → target version, and whether it's a patch, minor or major
  - the workspace packages that depend on it, and the files that import it
  - breaking changes and deprecations between the two versions, from the release notes or migration guide
  - packages that must move with it (for example the `@aws-sdk/*` clients, or `drizzle-orm` with `drizzle-kit`)
  - peer dependency ranges the new version no longer satisfies
  - version pins outside package.json: for pnpm, `packageManager` and the Dockerfiles or CI; for Node, the Dockerfile base images and `@types/node`
  - a risk rating (low, medium or high), with one line on why
- **Depth.** For a patch or minor update, only read: release notes and grep. For a major, Node or pnpm, also try the upgrade in a throwaway git worktree: run the repo's type-check, test and build commands, report what broke ("7 type errors in 3 files, 2 failing tests"), then delete the worktree. When the update reaches the data package, run the integration tests too, since route tests use injected fakes (R17) and never touch the ORM or driver. Otherwise the report says they weren't run.
- **Report.** End the report with an "Updates available" section. Advisories come first, each pointing at the hotfix rule. Then each major, as its own entry with its own yes/no. Then all patch and minor updates as one short entry, with one combined blast radius and one yes/no. Then ask me directly.
- **On yes.** The upgrade is its own commit, made after the ticket's work is committed and never mixed into its diff. It goes through "Check the installed major version" first, and the type-check, tests and build must pass. If the ticket's work isn't committed yet, write the upgrade as a ticket with the AFK-ready triage label instead, carrying the blast radius.
- **On no.** Write the declined upgrade as a ticket in the repo's issue tracker with the needs-triage label, carrying the blast radius. Never use the AFK-ready label, because an AFK agent would then upgrade without my yes. Use the ticket format of Matt Pocock's skills, which this format derives from (step 5 of "Setting up a project"): one file per ticket, with a `Status:` line from the repo's triage-label mapping. With no tracker, the report is enough. (In ez-dk-citizen this gives `.scratch/dependency-upgrades/issues/NN-<package>-<version>.md` with `Status: needs-triage`.)
- **Already ticketed, or in a bot PR.** Later checks list an update that already has a ticket or an open bot PR ("Choosing an update bot") as one line with its link. When it's picked up, work out or refresh its blast radius first.

## Documentation

Look up current documentation instead of relying on memory. For Hono, fetch the index at `https://hono.dev/llms.txt`, then request individual pages with the `Accept: text/markdown` header.

## Defaults

| Concern | Default | Notes |
|---|---|---|
| Package manager | pnpm workspaces, one root lockfile | Add a task runner only when plain `pnpm --filter` scripts are outgrown. No Corepack: the root package.json sets `"packageManager": "pnpm@<exact version>"`. `pmOnFail: ignore` keeps the lockfile one document that GitHub's dependency graph can read, so pnpm doesn't switch itself to that version. CI and container images enforce the pin instead: in GitHub Actions, `pnpm/action-setup` with no `version` input reads `packageManager`; container images and other CI run `npm install --global pnpm@<exact version>`. An upgrade bumps the pin and the images in one change; `pnpm self-update <version>` rewrites the pin |
| Supply chain | pnpm's supply-chain defaults, written out | The `pnpm-workspace.yaml` snippet below |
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
| Update bot | Flexible, meeting the criteria below | Version-update PRs only in a repo with CI |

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

### pnpm-workspace.yaml

```yaml
packages:
  - apps/*
  - packages/*

# pnpm's supply-chain defaults, written out so a change of default can't loosen them.
minimumReleaseAge: 1440
minimumReleaseAgeStrict: true
blockExoticSubdeps: true
strictDepBuilds: true

# One-document lockfile, so GitHub's dependency graph reads it; CI and images enforce the pnpm pin.
pmOnFail: ignore

allowBuilds:
  esbuild: true
```

- Writing `minimumReleaseAge` out isn't a no-op. pnpm's built-in default is lenient: when no version in range is old enough, it installs a too-young one and adds it to `minimumReleaseAgeExclude` itself. Set explicitly, the gate is strict and the install fails instead; `minimumReleaseAgeStrict` keeps it strict if that rule changes.
- `allowBuilds` lists only the dependencies whose build scripts you've reviewed. With `strictDepBuilds`, an unlisted build script fails the install.
- `blockExoticSubdeps` keeps git and tarball URLs out of transitive dependencies.
- Since pnpm 11, pnpm reads its settings from `pnpm-workspace.yaml` or the global `config.yaml`, not from `.npmrc` ([pitfalls.md](pitfalls.md)).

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

## Choosing an update bot

The update check runs only while an agent works a ticket, and a deployed app can sit idle for months, so a bot runs alongside it. Any bot fits if it:

1. runs on a schedule, whether or not an agent is working, and notifies me of security advisories in the repo's dependencies;
2. waits out a cooldown on new releases at least as long as `minimumReleaseAge`, so its PRs don't fail to install;
3. handles pnpm workspaces and updates the one root lockfile;
4. groups patch and minor updates into one PR, and gives each major its own;
5. never merges on its own, so I approve every upgrade, as with the update check.

The bot opens version-update PRs only when the repo has CI that runs the type-check, tests and build on every PR. Without CI, it sends security alerts only, and version updates come from the update check.

- **Dependabot**: a GitHub repo that needs nothing beyond the criteria. It's built in: alerts are a repo setting, and the config lives in `.github/dependabot.yml`.
- **Renovate**: repos on other hosts (GitLab, Bitbucket, Azure DevOps, self-hosted), and repos that need a dashboard issue holding every PR until I tick it (`dependencyDashboardApproval`), or updates to versions in files it doesn't parse on its own, such as `npm install --global pnpm@<version>` in a Dockerfile.

Neither bot reads pnpm's `minimumReleaseAge`, so set its own cooldown: Dependabot's `cooldown` (3 days by default) or Renovate's `minimumReleaseAge` (off by default). Dependabot alerts, and Renovate's alerts on GitHub, come from GitHub's dependency graph, which reads `pnpm-lock.yaml` only as one YAML document; `pmOnFail: ignore` in the `pnpm-workspace.yaml` snippet keeps it that way.
