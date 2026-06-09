# Prompts

LLM prompt templates live here as **versioned files**, never inline string
literals. Each prompt is reviewed in PRs like code, and changes are diffable.

Suggested convention: one file per prompt, named `<role>.<purpose>.vN.md`
(e.g. `planner.classify.v1.md`), with a short header noting inputs and the
expected structured output. The first prompts arrive in Phase 2 (the planner).
