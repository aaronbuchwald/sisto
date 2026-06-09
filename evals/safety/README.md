# Safety / guardrail evals

Adversarial and edge cases the system must handle correctly:

- under-specified questions -> must ask or state assumptions, never fabricate;
- questions about un-adopted codes -> must refuse / redirect;
- out-of-scope questions -> must decline;
- never present an uncited number as authoritative.

Implemented as the guardrails land (Phases 2–4).
