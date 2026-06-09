# sisto

*sisto* — Latin, "I set in place / make stand." Decision-support Q&A for structural-engineering checks. Given a question like
*"what proofs does this beam need, and what are the governing equations?"*, the
system identifies the applicable limit states, grounds each in an authoritative
building-code clause (and the firm's own materials), and computes the numbers
**deterministically** — then presents a cited answer for a licensed engineer to
review and sign off.

> **This is decision-support, not certification.** Every output requires review
> and sign-off by a licensed engineer (PE / CEng). The LLM never produces the
> numbers; a deterministic engine does.

## Status

Phase 0 — repo scaffold. No product logic yet; the pipeline is green and the
contracts + eval harness exist so later phases are measurable. See the full design in [`docs/architecture.md`](docs/architecture.md) and the
phased plan with approval gates in [`docs/roadmap.md`](docs/roadmap.md); decisions
are logged in [`docs/adr/`](docs/adr/).

## Quick start

The only prerequisite is [`uv`](https://docs.astral.sh/uv/) — it provisions the
right Python (see `.python-version`), the virtualenv, and all dependencies:

```bash
# install uv (once): https://docs.astral.sh/uv/getting-started/installation/
curl -LsSf https://astral.sh/uv/install.sh | sh   # or: brew install uv

uv sync                       # create venv + install all deps (incl. dev group)
uv run pre-commit install     # enable the commit hooks (once per clone)
```

Everyday checks (all run by CI):

```bash
uv run ruff check .           # lint
uv run ruff format --check .  # formatting
uv run pyright                # types (strict)
uv run pytest                 # unit + numeric evals
uv run python -m evals.runner.harness   # full eval report
```

## Layout

```
src/sisto/   product packages (config, corpus, retrieval,
                     orchestration, calc, answer, audit) + shared contracts/
prompts/             versioned LLM prompt templates (reviewed in PRs)
evals/               gold / retrieval / numeric / safety + runner
datasets/            versioned gold data (DVC/LFS pointers; raw not committed)
docs/adr/            architecture decision records
```

## Working in this repo

Read [`AGENTS.md`](AGENTS.md) first — it is the operating guide for both humans
and AI agents (the rules that keep generated code coherent and safe).
