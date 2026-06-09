# sisto — engineering handoff

*sisto* (Latin, "I make stand") is decision-support that helps a structural
engineer identify which code checks ("proofs") apply to a member, grounds each in
an authoritative clause (and the firm's own materials), and computes results
**deterministically** — then presents a cited answer for a licensed engineer to
review and sign off. It accelerates and documents the work; it does **not**
replace the stamp.

This file is the takeover brief: read it, then read `AGENTS.md`,
`docs/architecture.md`, and `docs/roadmap.md`. Everything you need to continue is
in this repo.

---

## 0. First: clean the environment and reach a green pipeline

This repo was scaffolded inside a network-isolated sandbox, so dependencies were
never installed and the toolchain was never run here. Do this first, on a real
machine with network:

```bash
# If a leftover sandbox venv or stray git locks exist, remove them:
rm -rf .venv .git
# (The earlier `structural-qa/` directory is the pre-rename copy — delete it.)

uv sync                                   # provisions Python 3.11 + deps, writes uv.lock
uv run ruff check . && uv run ruff format --check .
uv run pyright                            # strict
uv run pytest                             # unit tests + numeric evals
uv run python -m evals.runner.harness     # eval report (gold cases show 'pending')

uv run pre-commit install                 # enable commit hooks
git init -b main && git add -A
git commit -m "chore: sisto Phase 0 scaffold"
git add uv.lock && git commit -m "chore: lock dependencies"
```

If `ruff`, `pyright`, and `pytest` are green and the harness runs, **Gate 0
("scaffold approved") is met.** The numeric eval asserts the bending engine
returns 461.5 kN·m; if that passes, the deterministic core works.

> Note: the scaffold could not be lint/type/test-run in the sandbox (no PyPI
> access, Python 3.10 only). Modules were syntax-verified offline. Expect to fix
> at most minor lint/type nits on first run; the structure is sound.

---

## 1. Non-negotiable rules (full version in `AGENTS.md`)

1. **The LLM never does arithmetic.** Numbers come only from `src/sisto/calc/`.
2. **No uncited code claims.** Every value links to a clause; otherwise refuse.
3. **Contracts first.** Build against the typed models in `src/sisto/contracts/`.
4. **Eval-driven.** No behavior merges without an eval that defines "correct."
5. **Prompts are versioned files** in `prompts/`, never inline literals.
6. **State assumptions; never fabricate missing inputs.**

Do not start work that belongs to a later phase before its gate is signed off.

---

## 2. What already exists (Phase 0)

```
AGENTS.md                 operating guide (provider-agnostic)
docs/architecture.md      full system design
docs/roadmap.md           phased plan + human-approved gates
docs/adr/0001-...md       stack & AI-first decisions
src/sisto/contracts/      typed models: config, equation, plan, answer, citation
src/sisto/calc/engine.py  deterministic engine (EC3 bending; pint units) — REAL
src/sisto/config/loader.py layered, most-specific-wins config resolution — REAL
src/sisto/{corpus,retrieval,orchestration,answer,audit}/  interfaces + guardrail
evals/gold/_TEMPLATE.gold.yaml   the gold-eval spec format
evals/numeric/            real pytest numeric eval against the engine
evals/runner/harness.py   discovers gold cases, reports pass/pending/fail
.github/workflows/ci.yml  lint → types → tests → evals
```

`Retriever`, `Planner`, and `AuditSink` are typed Protocols with no
implementation yet — that is intentional; they are the seams for Phase 2.

---

## 3. Your tasks, in order

### Gate 1 — Eval spec (do as soon as the seed questions arrive)
- For each of the engineer's 5–10 questions, copy `evals/gold/_TEMPLATE.gold.yaml`
  to `evals/gold/<id>.gold.yaml` and fill `expected` (limit states, must-cite
  clauses, numeric results + tolerances, under-specified flag).
- Set `status: ready` + `signed_off_by` only after the engineer approves.
- This is the highest-leverage work; it makes every later phase measurable.

### Gate 2 — Vertical slice (one code family, end-to-end)
- Pick the first jurisdiction/code family (likely EC3 steel) and record it as
  `docs/adr/0002-first-code-family.md`.
- Ingest a small licensed corpus subset into `src/sisto/corpus/` (clause-tagged).
- Implement a concrete `Retriever` (hybrid, config-filtered) and a `Planner`
  whose prompt lives in `prompts/planner.classify.v1.md`.
- Extend `calc/engine.py` with shear, LTB, and deflection checks (each with a
  numeric eval).
- Wire question → plan → engine → `assemble_answer`; an engineer reviews one real
  worked answer (e.g. the 6 m beam) and approves correctness + citations.

### Gate 3+ — see `docs/roadmap.md`
Proprietary firm materials + config hot-swap; then breadth/hardening; then the
SaaS seams (already designed in, deferred until a second customer is real).

---

## 4. How to work (per-PR checkpoint)

Small PRs. Conventional Commits (`feat:`, `fix:`, `test:`, `docs:`, `chore:`).
Every PR must pass CI (lint → types → tests → evals) **and** human review before
merge. Add an eval for any behavior change. Keep unit math inside `calc/` and
convert to plain floats at its boundary so the rest of the code stays strict.

---

## 5. Paste-able takeover prompt for Claude Code

> You are taking over the `sisto` project (structural-engineering decision-support).
> Read `HANDOFF.md`, `AGENTS.md`, `docs/architecture.md`, and `docs/roadmap.md`
> first. Then complete Section 0 of the handoff to reach a green pipeline and
> confirm Gate 0. Do not implement Phase 2 work until I provide the engineer's
> seed questions for the gold evals. Follow the six non-negotiable rules —
> especially: the LLM never computes numbers, and no uncited code claims. Propose
> a short plan before writing code, and keep PRs small with an eval per change.
