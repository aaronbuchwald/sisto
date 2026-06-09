# Structural Engineering Q&A — Build Roadmap

**Companion to:** [`architecture.md`](architecture.md). This is the *how we build it* plan: phased delivery, a human-approved gate at the end of each phase, a from-scratch repo scaffolded from a modern cookiecutter, CI from commit #1, and AI-first development practices throughout.

**Stack assumption:** Python (the calc engine needs `pint`/`sympy`; the RAG and eval ecosystems are strongest here). Flag if you'd rather a different primary language — it changes the scaffold but not the phase structure.

**Two kinds of checkpoint:**
- **Per-PR checkpoint** — every change is a pull request that must pass CI (lint, types, tests, evals) *and* a human code review before merge. This is continuous, not a phase boundary.
- **Phase gate** — a scheduled human approval where a defined reviewer signs off that the phase's exit criteria are met before the next phase starts. These are the numbered gates below.

---

## Phase 0 — Foundations & repo from scratch

**Goal:** a reproducible, CI-green, AI-legible repository with zero product logic — just the skeleton everything else hangs on.

**Cookiecutter / template.** Scaffold with a modern uv-based template — **`cookiecutter-uv`** (Florian Maas) or Claudio Jolowicz's **Hypermodern Python** are both solid; `cookiecutter-uv` is the leaner fit. It gives you, out of the box: `uv` for dependency/venv management, `ruff` (lint + format), `mypy`/`pyright`, `pytest` + coverage, `pre-commit`, `tox`/`nox`, GitHub Actions CI, `mkdocs` for docs, and release tooling. Don't hand-roll this — start from the template, then prune.

**Target repo structure** (monorepo, src-layout):

```
sisto/
├── README.md
├── CLAUDE.md                  # agent operating instructions (see AI-first below)
├── pyproject.toml             # uv-managed deps, ruff/mypy/pytest config
├── uv.lock
├── .pre-commit-config.yaml
├── .github/
│   ├── workflows/ci.yml       # lint → type → test → eval → build
│   ├── PULL_REQUEST_TEMPLATE.md
│   └── CODEOWNERS             # routes reviews to the right humans (gate enforcement)
├── docs/
│   ├── adr/                   # Architecture Decision Records (ADR-0001 = stack)
│   └── index.md
├── src/sisto/
│   ├── config/                # config service: layered profiles, schema, loader
│   ├── corpus/                # ingestion, chunking, metadata, embeddings
│   ├── retrieval/             # hybrid search, config-filtered
│   ├── orchestration/         # LLM planner (classify → plan), prompts/
│   ├── calc/                  # deterministic engine: equation objects, pint units
│   ├── answer/                # assembly, citations, guardrails
│   ├── audit/                 # immutable run log
│   └── contracts/             # shared typed models (pydantic): the data contracts
├── prompts/                   # versioned prompt templates (text, reviewable in PRs)
├── evals/
│   ├── gold/                  # the 5–10 seed questions + expected answers
│   ├── retrieval/             # clause-recall cases
│   ├── numeric/               # textbook worked examples
│   ├── safety/                # under-specified / un-adopted-code / out-of-scope
│   └── runner/                # harness + LLM-as-judge rubrics
├── datasets/                  # versioned gold data (DVC or git-lfs pointers)
└── tests/                     # unit + integration
```

**AI-first development practices baked in here:**

- **`CLAUDE.md` at the root** — how an agent should work in this repo: architecture summary, the LLM-never-does-arithmetic rule, where contracts live, how to run evals, commit conventions, "definition of done." This is the single highest-leverage file for AI-assisted development.
- **Contracts-first** — shared `pydantic` models in `contracts/` define the config profile, equation object, calc plan, and answer schema. Agents and humans build *against* these typed boundaries, which keeps generated code coherent across modules.
- **Spec/eval-driven development** — no feature merges without an eval that defines "correct." The eval suite is the executable spec, which is exactly what makes AI-generated implementations safe to accept.
- **Strict typing + lint as guardrails** — `ruff` + `pyright` in `--strict` run pre-commit and in CI; agent-written code that drifts fails fast and locally.
- **Prompts as versioned files** — every prompt lives in `prompts/`, reviewed in PRs and version-pinned, never inlined as string literals. Diffs to prompts are first-class changes.
- **LLM observability from day one** — wire tracing (e.g. Langfuse / OpenLLMetry) so every model call is logged with inputs, outputs, latency, cost, and prompt version.
- **ADRs** — record significant decisions (stack, code family, vector store) as numbered ADRs so context survives for both humans and agents.
- **Conventional commits + PR template** — small, reviewable PRs with a checklist (tests added? eval added? prompt change documented? contract change reviewed?).

**CI pipeline (`ci.yml`), runs on every PR:** `uv sync` → `ruff check` + `ruff format --check` → `pyright` → `pytest` (unit + integration, coverage gate) → **eval suite** (numeric exact-match always; retrieval + gold-answer on a fast subset per-PR, full nightly) → build/package. Branch protection blocks merge unless all green **and** CODEOWNERS-routed human review approves.

> **GATE 0 — "Scaffold approved."** *Reviewer: tech lead.* Repo builds from a fresh clone with one command; CI is green on an empty pipeline; `CLAUDE.md`, contracts, and ADR-0001 exist; branch protection + CODEOWNERS enforce the per-PR checkpoint. **Nothing product-specific is built until this passes.**

---

## Phase 1 — Eval spine & contracts

**Goal:** define "correct" before building anything that has to be correct.

- Encode the **5–10 seed questions** as gold eval cases: for each, the must-raise limit states, must-cite clauses, and expected numeric results with tolerances — **authored/verified by your engineer friend.**
- Freeze the data **contracts** (config profile, equation object, calc plan, answer) as typed models.
- Build the **eval runner** + LLM-as-judge rubrics; wire numeric/retrieval/safety harnesses. They run **red** (no implementation yet) — that's the point.

> **GATE 1 — "Eval spec approved."** *Reviewers: engineer (gold answers) + tech lead (contracts).* The seed questions have signed-off expected outputs; contracts are frozen; the harness runs and reports. This gate makes every later phase objectively measurable.

---

## Phase 2 — Vertical slice (one code family, end-to-end)

**Goal:** one real answer, all the way through, correct and cited.

- One jurisdiction + one code family (e.g. EC3 steel). Ingest a small licensed corpus subset; clause-tagged.
- Config service with a single firm profile (selecting that code).
- Retrieval (hybrid, config-filtered) returning the right clauses.
- Calc engine implementing a starter set: bending, shear, LTB, deflection — with `pint` units.
- Orchestration planner + answer assembly with citations + the "refuse if uncited" guardrail.
- **Numeric evals pass** on textbook examples; gold evals pass for the in-scope seed questions.

> **GATE 2 — "First check passes end-to-end."** *Reviewer: engineer.* Reviews a real worked answer (e.g. the 6 m beam) and confirms correct checks, correct clauses, correct numbers, and an honest assumptions/under-specification block. Demonstrates the architecture works before investing in breadth.

---

## Phase 3 — Proprietary layer & config maturity

**Goal:** answers that are recognizably *the firm's*.

- Ingest proprietary firm materials into the tenant-scoped namespace; implement the precedence rule (tighten-not-loosen) and show code-value-vs-firm-override in answers.
- Full config layering (system → firm → project → user → query) and a live **hot-swap of a code edition / a deflection-limit change** to prove "changeable later" works without code edits.
- Proprietary-aware evals added to the suite.

> **GATE 3 — "Firm-grounded answers approved."** *Reviewers: firm principal + engineer.* Confirms answers correctly apply house standards and preferences, overrides behave per policy, and a config change propagates correctly. This is the gate that proves the product fits the firm.

---

## Phase 4 — Breadth & hardening

**Goal:** production-ready depth, safety, and traceability.

- Add limit states, member/connection types, and (if needed) a second code family — each new capability gated by a new gold eval.
- Full **guardrail/safety evals**; complete **audit log**; observability dashboards; secrets/licensing-entitlement checks; performance.
- Formalize the human-in-the-loop review workflow and the disclaimer/sign-off surface.

> **GATE 4 — "Production-readiness review."** *Reviewers: tech lead + engineer + (security/compliance).* Eval thresholds met across all four suites; audit trail complete and immutable; licensing verified; HITL workflow exercised. Approval to use on real (reviewed) work.

---

## Phase 5 — SaaS-readiness *(deferred until a second customer is real)*

**Goal:** flip the pre-built seams on.

- Tenant-isolation test suite (prove no cross-tenant retrieval/config/eval leakage); tenant admin surface; per-tenant licensing; load/scale testing; billing/onboarding.

> **GATE 5 — "Multi-tenant go/no-go."** *Reviewers: tech lead + security.* Isolation proven under test; scale validated. Because tenancy seams were built in Phase 0–3, this is activation, not a rewrite.

---

## How the gates and AI-first flow fit together

Day-to-day, an agent (or engineer + agent) picks a task that already has an eval defining done, works against the typed contracts, opens a small PR, and CI + a human reviewer form the **per-PR checkpoint**. Phases accumulate those PRs toward exit criteria; the **phase gate** is a heavier, scheduled human approval by a *named* reviewer against written exit criteria. The eval suite is what makes both checkpoints fast and objective — it's the same artifact that lets you trust AI-generated code and lets a reviewer approve a gate without re-deriving everything by hand.

**Open decisions to lock early:** primary language (assumed Python), first jurisdiction/code family, vector store + LLM provider (record each as an ADR), and who holds the named reviewer role at each gate. The most urgent remains Phase 1's gold answers — capture those from your engineer friend first, since they unblock everything measurable.

---

*Decision-support, not certification. All outputs require licensed-engineer review and sign-off.*
