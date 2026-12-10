# skills

CannyBoiz's agent skills, `cannyboiz-typescript-style`, `cannyboiz-python-style`, `cannyboiz-dependency-management` and `cannyboiz-eval-first`, shipped together as the `cannyboiz` plugin for Claude Code and Antigravity (`agy`).

## Install

`cannyboiz-eval-first` also needs [mattpocock/skills](https://github.com/mattpocock/skills), since it takes over from his `/implement` and `tdd` at model seams. [kanku-wsl-setup](https://github.com/CannyBoiz/kanku-wsl-setup#agent-skills) covers installing it and the other open-source skills used alongside these.

### Claude Code

```sh
claude plugin install cannyboiz --marketplace git@github.com:CannyBoiz/skills.git
```

This installs at user scope, so every skill loads in every repo on the machine. The repo is private, so the SSH URL needs a GitHub key with access to it.

### Antigravity (`agy`)

```sh
agy plugin install https://github.com/CannyBoiz/skills
```

This installs at user scope (`~/.gemini/config/plugins/cannyboiz`), so every skill loads in every repo on the machine. The repo is private, so git needs HTTPS access to GitHub (for example via `gh auth setup-git`).

## Update

### Claude Code

```sh
claude plugin marketplace update cannyboiz
claude plugin update cannyboiz@cannyboiz
```

Restart Claude Code to apply.

### Antigravity (`agy`)

```sh
agy plugin install https://github.com/CannyBoiz/skills
```

Re-running `install` replaces the existing installation. Run `/skills reload` or start a new session to pick up changes.

## Releases

The plugin's version is the `version` in its entry in `.claude-plugin/marketplace.json`, and the same number in `.antigravity-plugin/plugin.json`: bump both together. Claude Code updates an installed plugin only when that version changes, so a push to `main` reaches nobody until the version is bumped.

Then publish a GitHub release tagged `v<version>` on `main`, with each skill's version in its notes.

## Examples

`examples/python-sources-api` is the project `cannyboiz-python-style/references/example.md` is copied from. After changing it, run its gates, then `python3 scripts/build-python-example.py` to copy it into the skill.
