# Model seams reach eval-first through the AGENTS.md opt-in

`/implement` and `/implement-spec` are Matt Pocock's skills, loaded from a plugin cache that every update overwrites, and they only say to call `tdd` at pre-agreed seams. So the switch to `cannyboiz-eval-first` at a model seam has to come from outside them. An `## Evals` opt-in in each ML repo's `AGENTS.md` routes every seam by R11, and has `/to-spec` record each model seam's eval spec. The skill's description is a backup trigger. The update check in `cannyboiz-dependency-management` is triggered the same way.

## Considered Options

- **Fork `/implement` into a cannyboiz skill**: rejected. The fork drifts from upstream, and `/implement-spec` would need a fork too.
- **The description alone**: rejected. `/implement` names `tdd` explicitly, and an explicit instruction usually beats a description match.
- **A `PreToolUse` hook on the `Skill` tool, shipped in the plugin**: held back, not rejected. It can't see which seam `tdd` was called for. Plugin hooks also run in every repo where the plugin is enabled, so the hook would still need the opt-in as its gate. Its one gain is timing: the reminder lands as `tdd` loads, inside subagents too. It gets built, gated on the opt-in, only if the test round shows an agent calling `tdd` on a model seam despite the opt-in.

## Consequences

- In a repo without the opt-in, a model seam gets `tdd` whenever the description trigger loses to `/implement`'s explicit instruction.
- Every ML repo carries the opt-in, so changing how routing works later means editing each of them.
