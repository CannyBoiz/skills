# CannyBoiz skills

Agent skills that carry CannyBoiz's conventions into every repo CannyBoiz works in.

## Language

**CannyBoiz**:
The owner whose conventions these skills encode, and the name every skill, plugin and marketplace here carries (`cannyboiz` where a name must be lowercase).
_Avoid_: Kanku

**Install**:
A skill being present on a machine, so Claude Code or Antigravity can load it in any repo there. A machine installs; a repo never does.
_Avoid_: global installation, opt-in

**Opt-in**:
The section of a repo's `AGENTS.md` that names a skill, so sessions in that repo follow it. A repo opts in; it works only on a machine where the skill is installed.
_Avoid_: install, enable

**Nest default**:
What the official NestJS documentation and `nest new` produce for the project's major version. Where the documentation offers several options, it is the one this skill names.
_Avoid_: Modern Nest, Nest purist, Nest standard

**Python purist**:
A developer who writes idiomatic, mainstream Python, by PEP 8 and the FastAPI, Pydantic and pytest docs. `cannyboiz-python-style` follows the Python purist wherever a TypeScript rule conflicts with it (ADR 0004).
_Avoid_: Pythonic, typical Python

**Model seam**:
A seam whose output comes from a trained model or an LLM, so no oracle gives one right answer on every run. It gets eval-first instead of TDD.
_Avoid_: probabilistic seam, nondeterministic code

**Eval-first**:
CannyBoiz's way of building a model seam: its bar and a frozen eval set are agreed before any model or prompt exists, and it ships only by beating simpler alternatives on them.
_Avoid_: EDD, eval-driven development

**Baseline**:
A simpler alternative to the model at a model seam, scored on the same eval set. The baselines, ordered from the simplest, form the baseline ladder. The last score on the main branch is never called a baseline.
_Avoid_: rung

**Eval spec**:
The agreement on a model seam's job, metric, bar and margin, made before building it. It is not the spec `/to-spec` writes, though that spec can carry it.
_Avoid_: spec (on its own), SPEC
