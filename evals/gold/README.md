# Gold evals — the executable spec

One file per seed question, authored and **signed off by a licensed engineer**.
These define what "correct" means and are the headline regression suite.

1. Copy `_TEMPLATE.gold.yaml` to `<short-id>.gold.yaml`.
2. Fill in the question verbatim and the `expected` block: which limit states
   must be raised, which clauses must be cited, expected numeric results (with
   tolerances), and whether the question is under-specified. For refusal cases,
   set `must_refuse: true` and keep `limit_states`/`must_cite`/`numeric` empty —
   the pass condition is a refusal, and producing a cited answer is a FAIL.
3. Set `status: ready` and fill `signed_off_by` once an engineer approves.

This is the highest-leverage input to capture from your engineer friend — until
these are signed off, the gold suite reports `pending` and cannot gate.
