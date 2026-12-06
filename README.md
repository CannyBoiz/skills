# skills

CannyBoiz's agent skills, `cannyboiz-typescript-style`, `cannyboiz-dependency-management` and `cannyboiz-eval-first`, shipped together as the `cannyboiz` Claude Code plugin.

## Install

```sh
claude plugin install cannyboiz --marketplace git@github.com:CannyBoiz/skills.git
```

This installs at user scope, so all three skills load in every repo on the machine. The repo is private, so the SSH URL needs a GitHub key with access to it.

## Update

```sh
claude plugin marketplace update cannyboiz
claude plugin update cannyboiz@cannyboiz
```

Restart Claude Code to apply. Every push to `main` is a release; add a release step before anyone else installs.
