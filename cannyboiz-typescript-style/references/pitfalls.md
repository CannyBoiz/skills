# Common pitfalls

Traps an agent is most likely to fall into on either path, especially when copying examples from docs or other skills. Each path reference adds its own. Each solution names the rule.

| Problem | Solution |
|---|---|
| Database calls inside a handler | Move them into the data layer (R4, R5) |
| Error bodies like `{ error: "..." }` copied from an example | Problem Details with a stable `code` (R11) |
| `process.env.X!` read inside a module | Read config in one place and pass it in (R7) |
| `vi.mock` of a project module | Inject a fake (R17) |
| Check-then-insert for uniqueness | Let the constraint decide and translate `23505` (R12) |
| An import or API from docs written for a different major version | Check the installed version first ([tooling.md](tooling.md)) |
