# CannyBoiz skills

Agent skills that carry CannyBoiz's conventions into every repo CannyBoiz works in.

## Language

**CannyBoiz**:
The owner whose conventions these skills encode, and the name every skill, plugin and marketplace here carries (`cannyboiz` where a name must be lowercase).
_Avoid_: Kanku

**Install**:
A skill being present on a machine, so Claude can load it in any repo there. A machine installs; a repo never does.
_Avoid_: global installation, opt-in

**Opt-in**:
The section of a repo's `AGENTS.md` that names a skill, so sessions in that repo follow it. A repo opts in; it works only on a machine where the skill is installed.
_Avoid_: install, enable

**Nest default**:
What the official NestJS documentation and `nest new` produce for the project's major version. Where the documentation offers several options, it is the one this skill names.
_Avoid_: Modern Nest, Nest purist, Nest standard
