# ADR-0001: Tech stack and AI-first development practices

- **Status:** Accepted
- **Date:** 2026-06-09
- **Deciders:** Aaron Buchwald (+ tech lead at Gate 0)

## Context

We are building a structural-engineering decision-support system from scratch.
Two forces shape the stack: (1) the deterministic calculation engine needs
mature units and symbolic-math libraries; (2) the codebase will be built largely
with AI assistance, so it must be highly legible and guarded by fast, objective
checks.

## Decision

**Language: Python (>= 3.11).** The calc engine relies on `pint` (units) and the
broader scientific/RAG ecosystem (`pydantic`, embeddings, eval tooling) is
strongest in Python.

**Tooling:** `uv` (env + deps, lockfile), `ruff` (lint + format), `pyright`
(strict types), `pytest` (+coverage), `pre-commit`, GitHub Actions CI.

**AI-first practices, enforced not aspirational:**

- `AGENTS.md` (provider-agnostic) as the single operating guide.
- Contracts-first: shared `pydantic` models in `contracts/`.
- Eval-driven: the `evals/` suite is the executable spec; CI gates on it.
- Prompts as versioned files in `prompts/`.
- Strict typing + lint as guardrails so AI-generated drift fails fast.

## Consequences

- Easier: coherent multi-module generation against typed boundaries; objective
  review; reproducible envs.
- Harder/committed: `pint`'s loose runtime typing forces us to isolate unit math
  in `calc/` (file-level `# pyright: basic`) and convert to `float` at its edge.
- We commit to writing an eval before merging behavior — slower per-PR, far safer
  to accept AI-written implementations.

## Alternatives considered

- **TypeScript** — great tooling and types, but weaker units/symbolic-math and
  scientific ecosystem for the engine. Rejected for v1.
- **Poetry/pip-tools instead of uv** — workable, but `uv` is faster and gives a
  single tool for python/venv/deps/lock.
- **mypy instead of pyright** — comparable; `pyright` chosen for speed and
  editor integration. Revisit if CI ergonomics favor mypy.
