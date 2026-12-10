# skills

CannyBoiz's agent skills, `cannyboiz-typescript-style`, `cannyboiz-python-style`, `cannyboiz-dependency-management` and `cannyboiz-eval-first`, shipped together as the `cannyboiz` Claude Code plugin.

## Install

```sh
claude plugin install cannyboiz --marketplace git@github.com:CannyBoiz/skills.git
```

This installs at user scope, so every skill loads in every repo on the machine. The repo is private, so the SSH URL needs a GitHub key with access to it.

## Update

```sh
claude plugin marketplace update cannyboiz
claude plugin update cannyboiz@cannyboiz
```

Restart Claude Code to apply.

## Releases

The plugin's version is the `version` in its entry in `.claude-plugin/marketplace.json`. Claude Code updates an installed plugin only when that version changes, so a push to `main` reaches nobody until the version is bumped. Bump it by the biggest change to any skill since the last release:

- **major**: a skill's major bump, or a skill removed or renamed, since a repo's opt-in names the skill
- **minor**: a skill's minor bump, or a new skill
- **patch**: only skill patches, or fixes outside the skills

Then publish a GitHub release tagged `v<version>` on `main`, with each skill's version in its notes.

## Examples

`examples/python-sources-api` is the project `cannyboiz-python-style/references/example.md` is copied from. After changing it, run its gates, then `python3 scripts/build-python-example.py` to copy it into the skill.
