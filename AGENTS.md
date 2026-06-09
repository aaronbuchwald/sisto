# AGENTS.md

Operating guide for anyone — human or AI agent — working in this repository.
Provider-agnostic by design: it is named `AGENTS.md` (not tied to any single
LLM vendor) and contains no provider-specific instructions.

## What this project is

Decision-support that helps a structural engineer identify which code checks
("proofs") apply to a member, grounds each check in an authoritative clause, and
computes results deterministically. It **accelerates and documents** an
engineer's work; it does **not** replace the licensed sign-off.

## Golden rules (do not violate)

1. **The LLM never does arithmetic.** The model classifies the problem and emits
   a *calculation plan*; the deterministic engine in `src/sisto/calc/`
   executes it with explicit units. Any numeric result that did not come from the
   engine is a bug.
2. **No uncited code claims.** Every limit state and value in an answer links to
   a retrieved clause (standard + edition). If nothing was retrieved to support a
   claim, the system refuses rather than guesses.
3. **Contracts first.** Cross-module data shapes live in
   `src/sisto/contracts/` as typed `pydantic` models. Build against them;
   change them deliberately (they are reviewed and may need an ADR).
4. **Eval-driven.** No feature merges without an eval that defines "correct."
   The eval suite (`evals/`) is the executable spec.
5. **Prompts are versioned files** in `prompts/`, never inline string literals.
6. **State assumptions; surface under-specification.** When a question lacks
   inputs (material, section, supports, loads), the system says so and either asks
   or states an explicit assumption — it never silently fabricates inputs.

## How to run things

```bash
uv sync                                  # install everything (creates .venv; uv is the only prerequisite)
uv run pre-commit install                # once per clone: enable commit hooks
uv run ruff check . && uv run ruff format --check .
uv run pyright                           # strict type check
uv run pytest                            # unit tests + numeric evals
uv run python -m evals.runner.harness    # full eval report
```

`calc/engine.py` carries a `# pyright: basic` header because `pint`'s runtime
unit types are loosely typed; keep unit math isolated to that module and convert
to plain `float` at its boundary so the rest of the codebase stays strict.

## Definition of done (per PR)

- [ ] Code is typed; `ruff` and `pyright` pass.
- [ ] Tests added/updated; `pytest` passes.
- [ ] An eval covers the behavior (gold / retrieval / numeric / safety).
- [ ] Prompt changes are committed as files under `prompts/`.
- [ ] Contract changes are intentional and reviewed (ADR if architectural).
- [ ] No secrets, no raw licensed code text committed to git.

## Commits & PRs

Conventional Commits (`feat:`, `fix:`, `docs:`, `chore:`, `test:`, `refactor:`).
Small PRs. CI (lint → types → tests → evals) plus a `CODEOWNERS`-routed human
review must pass before merge — this is the per-PR checkpoint.

## Approval gates

Phases end at human-approved gates (see the roadmap). Do not begin work that
belongs to a later phase before its predecessor's gate has been signed off.
Phase 0's gate ("scaffold approved") is met when a fresh clone builds, CI is
green on the empty pipeline, and these conventions are in place.

## Repo map

| Path | Purpose |
|---|---|
| `src/sisto/contracts/` | shared typed models (the data contracts) |
| `src/sisto/config/` | layered code-selection profiles + resolver |
| `src/sisto/corpus/` | ingestion, chunking, clause metadata |
| `src/sisto/retrieval/` | hybrid, config-filtered search |
| `src/sisto/orchestration/` | LLM planner (classify → plan) |
| `src/sisto/calc/` | deterministic engine (units, equations) |
| `src/sisto/answer/` | assembly, citations, guardrails |
| `src/sisto/audit/` | immutable run log |
| `prompts/` | versioned prompt templates |
| `evals/` | eval suites + runner |
| `docs/adr/` | architecture decision records |
