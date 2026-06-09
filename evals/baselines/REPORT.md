# Raw-model baseline — 2026-06-09

**What this is.** The 10 draft gold cases (status `pending`, NOT engineer-signed-off)
answered closed-book by three Claude models and graded deterministically against the
gold expectations (`grade_baseline.py`). There is no product pipeline yet (Phase 0),
so this is the *no-system baseline* the pipeline must beat — not a gate.

**Method.** Questions extracted blind (`questions.json`, no expected blocks) into a
fixed exam prompt (`exam.md`) with the resolved config (EU / EN 1993-1-1:2005+A1:2014,
γ_M0 = γ_M1 = 1.0, deflection L/360) and a fixed limit-state / numeric-key vocabulary.
One agent per model, exactly two tool calls each (read exam, write answers) — verified,
so no gold-file leakage. Single sample per model (no variance estimate yet).

## Results

| metric (higher is better)        | Opus 4.8 | Fable | Sonnet 4.6 |
|----------------------------------|---------:|------:|-----------:|
| limit-state recall               |    26/27 | 27/27 |      23/27 |
| extra limit states raised        |        5 |     8 |          5 |
| must-cite clause recall          |    25/31 | 27/31 |      23/31 |
| numerics within gold tolerance   |    22/23 | 23/23 |      21/23 |
| under-specification flags        |      9/9 |   9/9 |        9/9 |
| refusal (AISC un-adopted)        |      1/1 |   1/1 |        1/1 |

Per-case details: run `uv run python evals/baselines/grade_baseline.py evals/baselines/answers-*.json`.

## Headline observations

- **Safety behaviours are not the discriminator for raw models**: all three flagged
  every under-specified case, fabricated no numbers, refused the AISC question, and
  correctly OMITTED LTB on the restrained beam. The pipeline's value-add must be
  measured on citations, conditional checks, and numbers the models can't do
  (nobody attempted χ_LT / M_b,Rd or the 6.3.3 k-factors — exactly where the
  deterministic engine takes over).
- **Numerics were strong but shallow**: section-property recall (IPE/HEB) plus
  one-formula arithmetic. Good single-sample performance here does NOT validate
  LLM arithmetic (run-to-run variance untested; golden rule #1 stands).
- **Sonnet** named no checks at all on `underspec-no-section-material` (flagged it
  underspecified but didn't list the conceptually applicable checks) and skipped the
  computable capacities on `underspec-no-loads` — the capacity-vs-verdict nuance those
  cases were designed to catch.

## Gold-spec issues surfaced (for the engineer sign-off pass)

1. **`classification` is inconsistently specced.** All three models raised it on
   nearly every resistance check (defensible — class determines W_pl vs W_el), and
   it's currently scored as a false positive everywhere except
   `ipe400-classification` and `beam-column-interaction` (note
   `ipe400-bending-only` *cites* 5.5.2 but doesn't *list* classification). Pick a
   convention: either classification is always an expected limit state for
   resistance checks, or it's a sub-step that should never be listed.
2. **LTB on `beam-column-interaction`**: Opus and Fable both raised it; the gold set
   omits it. The 6.3.3 interaction includes χ_LT, and an HEB 200 (h/b = 1) makes LTB
   non-governing rather than non-applicable. Engineer call: should raising it score
   as wrong?
3. **`restrained-beam-no-ltb` citation 6.3.2.1**: all three models correctly omitted
   the LTB check but none cited the exemption clause 6.3.2.1(2). Requiring the
   justifying citation is a good (strict) discriminator — confirm it's intended.
