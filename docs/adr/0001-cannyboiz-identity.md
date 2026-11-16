# Everything carries the cannyboiz name

The skills, plugin and marketplace in this repo are named `cannyboiz` (`cannyboiz-typescript-style`, `cannyboiz-dependency-management`, `cannyboiz@cannyboiz`), not `kanku`, so every name seen after installing matches the install address `CannyBoiz/skills`. The rename happened before the plugin first shipped, when it cost about 20 lines here and one opt-in in `ez-dk-citizen`; every later opt-in and install would have raised that cost.

## Considered Options

- **Keep `kanku` everywhere**: free, but leaves the install address and the names disagreeing.
- **Plugin `cannyboiz`, skills `kanku-*`**: rejected, since it mixes both names in one skill name (`cannyboiz:kanku-typescript-style`).

## Consequences

The GitHub display name "Kanku/Can" and repos such as `kanku-wsl-setup` keep the old name on purpose. They don't depend on these skills, so renaming them is a separate decision, not a missed spot.
