# Common pitfalls

Traps an agent is most likely to fall into, especially when copying examples from docs or other skills. Each solution names the rule in `SKILL.md`.

| Problem | Solution |
|---|---|
| A cast right after a validator (`c.req.valid("json") as X`) | Fix the validator's generics so the type flows (R14) |
| A route returns an outcome code with status 200 | Answer the outcome with `refuse(c, result.code)` (R10) |
| A handler written as a separate controller function, losing its inferred param and input types | Write it inline in the route definition (R4) |
| `createFactory()` from `hono/factory` to share the Env type, as the Hono skill advises | Pass the Env type as the generic of `new Hono<Env>()` in each route factory (R4) |
| Installing `@hono/cli@next` with `npm install -D` because the Hono skill says to | In an existing repo, add a tool only through a migration ticket, with the repo's package manager and the prerelease pin policy ([tooling.md](tooling.md)); verify routes with `app.request` tests (R16) |
| Database calls inside a handler | Move them into the data module (R4, R5) |
| `c.req.json<T>()` treated as validated input | Use validator middleware with a schema; a type argument checks nothing (R13) |
| Error bodies like `{ error: "..." }` copied from an example | Problem Details with a stable `code` (R11) |
| `process.env.X!` read inside a module | Read config in the composition root and pass it in (R7) |
| `vi.mock` of a project module | Inject a fake through the factory (R17) |
| Check-then-insert for uniqueness | Let the constraint decide and translate `23505` (R12) |
| An import or API from docs written for a different major version | Check the installed version first ([tooling.md](tooling.md)) |
| A relative import ending in `.js`, or with no extension, copied from docs | Use `.ts` (R3). `.js` passes `tsc`, Vitest and the production build, and fails only under type stripping in dev |
| Setting `minimumReleaseAge: 0`, or lowering it, to unblock an install | Exclude that one version in `minimumReleaseAgeExclude` instead ([tooling.md](tooling.md)) |
| `pnpm audit --fix`, which adds the patched version to `minimumReleaseAgeExclude` with no comment | Add the comment the hotfix rule asks for: why the entry is there, and when to remove it ([tooling.md](tooling.md)) |
| pnpm settings written to `.npmrc` | Put them in `pnpm-workspace.yaml`. Since pnpm 11, `.npmrc` keeps only auth, registry, TLS, proxy and `local-address` settings, and pnpm ignores any other setting there |
