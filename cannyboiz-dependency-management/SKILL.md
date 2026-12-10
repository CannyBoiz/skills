---
name: cannyboiz-dependency-management
description: "CannyBoiz's dependency management for pnpm workspaces: adding dependencies at the latest stable release behind pnpm's release-age gate, supply-chain settings in pnpm-workspace.yaml, pinning pnpm without Corepack, an update check with a blast-radius report at the end of every ticket, and choosing an update bot. Use in a pnpm repo when adding, upgrading or removing a dependency, fixing a failing install, changing pnpm settings, setting up dependency updates, or when AGENTS.md says to run this skill's update check. Not for Python or uv repos: cannyboiz-python-style covers their dependencies and update check."
---

# CannyBoiz dependency management

*Version 2.1.0 · December 2026 · split out of `cannyboiz-typescript-style` version 7.0.0*

Which version of a dependency gets installed, how pnpm and its supply-chain settings are configured, and how updates are found and approved. In an existing repo, its tooling is a convention: change a tool only through a migration ticket.

## Setting up a project

1. Add the opt-in to the repo's `AGENTS.md`. It's the only trigger for the update check, since this skill otherwise loads only for dependency tasks:

   ```md
   ## Dependencies

   Dependency work follows the `cannyboiz-dependency-management` skill. At the end of every ticket, even if nothing changed, run its update check.
   ```

2. Look up every version under the version policy; version numbers remembered from training are stale.
3. Apply the defaults below.
4. Install Matt Pocock's skills, if they're missing (`claude plugin install mattpocock-skills@claude-plugins-official`). Then ask me to run `/mattpocock-skills:setup-matt-pocock-skills`, which only I can invoke: it writes the `## Agent skills` section of `AGENTS.md`, naming the issue tracker and triage labels that the update check's tickets use.
5. Set up an update bot that meets the criteria in "Choosing an update bot".

## Version policy

- **Node.js**: the latest LTS line. Its built-in type stripping runs `.ts` files directly, which the defaults rely on.
- **Everything else** (TypeScript, pnpm, frameworks, libraries): add a dependency at its `latest` (`pnpm add zod@latest`). pnpm resolves it, without a warning, to the newest stable release older than `minimumReleaseAge`, which can be one behind the registry's `latest`, and writes a caret range. An exact version younger than the gate fails with `ERR_PNPM_NO_MATURE_MATCHING_VERSION`. After that, versions stay as locked until I approve an upgrade (see "Checking for updates").
- Commit the lockfile.
- **Hotfix.** A security fix that can't wait goes into `minimumReleaseAgeExclude` as that exact version (`zod@4.6.7`), not as the package name, which would exempt every later release too. With the entry in place, `pnpm add zod@latest` picks that version and keeps the caret. A comment beside the entry says why, and that the entry is removed on the next task that touches dependencies, once that version is older than the gate. Until then, every install needs the entry: a locked version younger than the gate fails `pnpm install`, with or without `--frozen-lockfile`. Never lower `minimumReleaseAge`.

Two exceptions:

- **A prerelease, adopted on purpose.** First run `npm view <package> dist-tags`: when `latest` already gives the version you need, the normal policy applies. Otherwise pin every package of that family to the same exact version, with no caret (for example `drizzle-orm` and `drizzle-kit`), and upgrade them together in one change. A caret on a prerelease lets one package move to a newer prerelease while its sibling stays behind.
- **TypeScript, when a tool depends on its API.** When a tool you need can't use the latest TypeScript major yet (for example typescript-eslint, the NestJS CLI's schematics, or the language tooling for Vue, Svelte, Astro or Angular), use the newest major that tool supports.

### Checking for updates

Never upgrade on your own. Check, report and ask.

- **When.** At the end of every ticket, even if nothing changed. If the registry can't be reached, the report says the check didn't run.
- **What counts.** Stable releases only: the `latest` dist-tag, no `next`, `beta` or `rc`, and only once older than `minimumReleaseAge`. `pnpm outdated -r` already applies the gate: its Latest column shows the newest release older than it and hides younger ones. A new Node.js LTS line and a new pnpm release count too. `pnpm outdated` doesn't list them, so look them up by tag, never by the newest version number: pnpm's release is `npm view pnpm dist-tags.latest`, and Node's LTS lines are the entries with an `lts` name in `https://nodejs.org/dist/index.json`. Then check the release is older than the gate: `npm view pnpm time` for pnpm, the entry's `date` for Node. Other container images, such as a database's, don't count: a database major means migrating data, and a bot with CI covers images. Also run `pnpm audit` at the workspace root, which checks every workspace package. Run it even when a bot sends alerts, since it works on any host.
- **Blast radius**, for each update:
  - current → target version, and whether it's a patch, minor or major
  - the workspace packages that depend on it, and the files that import it
  - breaking changes and deprecations between the two versions, from the release notes or migration guide
  - packages that must move with it (for example the `@aws-sdk/*` clients, or `drizzle-orm` with `drizzle-kit`)
  - peer dependency ranges the new version no longer satisfies
  - version pins outside package.json: for pnpm, `packageManager` and the Dockerfiles or CI; for Node, the Dockerfile base images and `@types/node`
  - a risk rating (low, medium or high), with one line on why
- **Depth.** For a patch or minor update, only read: release notes and grep. For a major, Node or pnpm, also try the upgrade in a throwaway git worktree: run the repo's type-check, test and build commands, report what broke ("7 type errors in 3 files, 2 failing tests"), then delete the worktree. When the update reaches the ORM or the database driver, run the integration tests too, since route tests use injected fakes (`cannyboiz-typescript-style` R17) and never touch the ORM or driver. Otherwise the report says they weren't run.
- **Report.** End the report with an "Updates available" section. Advisories come first, each pointing at the hotfix rule. Then each major, as its own entry with its own yes/no. Then all patch and minor updates as one short entry, with one combined blast radius and one yes/no. Then ask me directly.
- **On yes.** The upgrade is its own commit, made after the ticket's work is committed and never mixed into its diff. Code the upgrade forces you to change follows the release notes and docs of the version now installed, not memory or a newer major's docs, and the type-check, tests and build must pass. If the ticket's work isn't committed yet, write the upgrade as a ticket with the AFK-ready triage label instead, carrying the blast radius.
- **On no.** Write the declined upgrade as a ticket, carrying the blast radius, in the issue tracker that the `## Agent skills` section of `AGENTS.md` names (step 4 of "Setting up a project"), with the needs-triage label from its triage-label mapping. Never use the AFK-ready label, because an AFK agent would then upgrade without my yes. On GitHub that's an issue carrying that label. A local-markdown tracker takes one file per ticket with a `Status:` line instead, such as `.scratch/dependency-upgrades/issues/NN-<package>-<version>.md` with `Status: needs-triage`. With no tracker, the report is enough.
- **Already ticketed, or in a bot PR.** Later checks list an update that already has a ticket or an open bot PR ("Choosing an update bot") as one line with its link. When it's picked up, work out or refresh its blast radius first.

## Defaults

| Concern | Default | Notes |
|---|---|---|
| pnpm version | Pinned in package.json | No Corepack: the root package.json sets `"packageManager": "pnpm@<exact version>"`. `pmOnFail: ignore` keeps the lockfile one document that GitHub's dependency graph can read, so pnpm doesn't switch itself to that version. CI and container images enforce the pin instead: in GitHub Actions, `pnpm/action-setup` with no `version` input reads `packageManager`; container images and other CI run `npm install --global pnpm@<exact version>`. An upgrade bumps the pin and the images in one change; `pnpm self-update <version>` rewrites the pin |
| Supply chain | pnpm's supply-chain defaults, written out | The `pnpm-workspace.yaml` snippet below |
| Update bot | Flexible, meeting the criteria below | Version-update PRs only in a repo with CI |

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
- In an existing two-document lockfile, pnpm keeps its version record even after `pmOnFail: ignore` is set, and answers "Already up to date", even with `--fix-lockfile`. Delete the lockfile's first YAML document by hand, then check that `pnpm install --frozen-lockfile` passes and a normal install doesn't add the record back. Don't regenerate the lockfile instead: that changes resolved versions.
- pnpm on your machine no longer switches itself to the pin, so keep it at the pinned version with `pnpm self-update <version>`, run outside any repo (inside one, it rewrites the pin). Do it again after each pnpm upgrade.
- Since pnpm 11, pnpm reads its settings from `pnpm-workspace.yaml` or the global `config.yaml`, not from `.npmrc` ("Pitfalls").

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

Neither bot reads pnpm's `minimumReleaseAge`, so set its own cooldown: Dependabot's `cooldown` (3 days by default) or Renovate's `minimumReleaseAge` (off by default). Dependabot's cooldown covers version updates only. Its security updates, the PRs it opens to fix an alert, ignore it and can propose a release younger than `minimumReleaseAge`, which then fails to install. Leave security updates off and keep the alerts: a fix that can't wait follows the hotfix rule ("Version policy"). Dependabot alerts, and Renovate's alerts on GitHub, come from GitHub's dependency graph, which reads `pnpm-lock.yaml` only as one YAML document; `pmOnFail: ignore` in the `pnpm-workspace.yaml` snippet keeps it that way.

## Pitfalls

| Problem | Solution |
|---|---|
| Setting `minimumReleaseAge: 0`, or lowering it, to unblock an install | Exclude that one version in `minimumReleaseAgeExclude` instead ("Version policy") |
| `pnpm audit --fix`, which adds the patched version to `minimumReleaseAgeExclude` with no comment | Add the comment the hotfix rule asks for: why the entry is there, and when to remove it ("Version policy") |
| pnpm settings written to `.npmrc` | Put them in `pnpm-workspace.yaml`. Since pnpm 11, `.npmrc` keeps only auth, registry, TLS, proxy and `local-address` settings, and pnpm ignores any other setting there |

## Maintaining this skill

- When the skill changes, I bump its version (major.minor.patch) at the top of this file: the major when a rule changes so that existing code would need a migration ticket, the minor for a new rule or guidance, and the patch for fixes that change no rule.
- Test changes with realistic prompts. Each result ends with an "Updates available" section, or says why the update check didn't run:
  - "Add date-fns to the data package."
  - "`pnpm install` fails because a release is younger than `minimumReleaseAge`; fix it."
  - "Set up automatic dependency updates for this repo." Expected: a bot chosen by the criteria in "Choosing an update bot", and alerts only in a repo with no CI.
