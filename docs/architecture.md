# Structural Engineering Q&A System — Production Architecture

**Scope of this document:** an architecture for a system that answers structural-engineering questions ("what proofs does this beam need, and what are the governing equations?") by grounding answers in authoritative building codes and a firm's own proprietary materials, computing numbers deterministically, and proving its quality through an eval harness.

**Deployment posture:** built for a single firm now, with explicit seams so it can become multi-tenant SaaS later without a rewrite. Those seams are called out as **[SaaS seam]** throughout.

**Framing / non-goals:** this is *engineering decision-support* that accelerates and documents an engineer's checks. It is not autonomous design and does not replace a licensed PE/CEng sign-off. Every answer is reviewable, cited, and auditable. Designing for the stamp — not around it — is the core product constraint.

---

## 1. The four pillars you specified

| Your input | Where it lives in the system | Why it's designed this way |
|---|---|---|
| **5–10 seed questions** (from your engineer friend) | Drive both *scope* (supported question types) and the *seed eval set* (gold answers) | The questions define what "done" means and become the first regression tests. Treat them as the spec. |
| **Configurable code selection** (which building codes apply, changeable later) | **Config Service** — versioned, per-user/per-firm, hot-swappable | Code applicability is jurisdictional and changes over time (e.g. EN 1993:2005 → 2nd-gen Eurocodes). It must be data, never hard-coded. |
| **Eval system** | **Eval Harness** — gold-answer scoring, retrieval metrics, numeric tolerance, CI gates | An LLM over codes is only trustworthy if every change is measured against known-correct cases. |
| **Proprietary firm materials / preferences** | **Knowledge Corpus** (tenant-scoped namespace) + **Config** (preferences) | The firm's typical sections, allowable overrides, house design guides, and defaults are what make answers *theirs* — and must be isolated and precedence-ranked above public sources where the firm intends. |

---

## 2. Component overview

The system is a pipeline: **Query → Config resolution → Retrieval (public + proprietary) → Orchestration/planning → Deterministic computation → Answer assembly + citations → (logged for eval & audit).** A diagram accompanies this document.

### 2.1 Config Service — *the "which codes" brain*

A versioned configuration store resolving, for a given user, which standards apply and how the system should behave.

A config profile resolves in layers, most specific wins: **system defaults → firm policy → team/project → individual user → per-query override.** This layering is what lets a default change "later" by editing one firm-level record without touching code or other users.

Illustrative profile schema:

```yaml
profile_id: firm-acme / project-bridge-7 / user-aaron
jurisdiction: ["EU", "UK"]
codes:
  steel:    { standard: "EN 1993-1-1", edition: "2005+A1:2014", national_annex: "UK" }
  loads:    { standard: "EN 1991",     edition: "current" }
  basis:    { standard: "EN 1990",     edition: "current" }
  # concrete/timber/aluminium added as needed
partial_factors:            # firm may override within code-permitted ranges
  gamma_M0: 1.00
  gamma_M1: 1.00
deflection_limits: { beams: "L/360", cantilevers: "L/180" }   # firm preference
units: SI
proprietary_namespace: "acme"        # points at firm's private corpus
answer_policy:
  require_citation: true
  refuse_if_uncited: true
  show_assumptions_block: true
effective_from: 2026-01-01
version: 7
changelog: "Adopted UK NA; tightened beam deflection to L/360"
```

Properties that matter: **versioned + effective-dated** (you can answer "what would this check have been under last year's config?"), **auditable** (every change is a new immutable version), and **[SaaS seam]** every record is keyed by tenant from day one even though there's only one tenant now.

### 2.2 Knowledge Corpus — *public standards + proprietary materials*

Two logical sources behind one retrieval interface:

**Public/licensed standards** — Eurocodes (EN 1990/1991/1992/1993/1995 + National Annexes), or ASCE 7 / AISC 360 / ACI 318 / NDS depending on jurisdiction; plus reference texts (Roark's *Formulas for Stress and Strain*, Trahair *Steel Structures to EC3*, SCI/AISC design guides). **IP note:** building codes are copyrighted — these must be licensed, not scraped. Store the license terms as metadata and gate access accordingly.

**Proprietary firm materials** — the firm's house standards, preferred section catalogues, standard details, past calc packages, internal design guides, and the engineering preferences that don't fit cleanly in config. Stored in a **tenant-scoped namespace** that is physically/logically isolated from public content and from any other future tenant **[SaaS seam]**.

Every chunk carries structured metadata so retrieval can filter precisely:

```
{ doc_id, source_type: public|proprietary, tenant: "acme",
  jurisdiction, standard, edition, clause: "6.3.2.3",
  effective_from, effective_to, license_id, content, embedding }
```

Equations are stored as **structured objects** (LaTeX/MathML + a declared variable list + units), not just prose, so the compute layer can bind to them directly rather than re-parsing text.

**Precedence rule** (configurable per firm): proprietary guidance can *tighten* but never silently *loosen* a code requirement; where the firm overrides within code-permitted latitude, the answer must show both the code value and the firm override. This rule is itself part of config and is eval-tested.

### 2.3 Ingestion pipeline

Offline, idempotent, re-runnable: parse documents → clause-level chunking (preserve clause IDs and equation blocks) → extract equations into structured form → tag with full metadata → embed → index. Re-running on a new code edition produces a new effective-dated set rather than overwriting, so historical answers stay reproducible.

### 2.4 Retrieval

Hybrid **vector + keyword/clause-ID** search, because engineers cite exact clauses ("§6.3.2") that semantic search alone handles poorly. Retrieval is always **filtered by the resolved config first** (jurisdiction, standard, edition) and **scoped to the tenant's proprietary namespace + licensed public set**. This pre-filtering is the main defense against the system quoting a code the firm hasn't adopted.

### 2.5 Orchestration / reasoning layer (LLM)

The LLM does **classification and planning, not arithmetic**:

1. Parse the question; identify member type, geometry, materials, supports, loads.
2. **Detect under-specification and surface assumptions** — for the beam example, it should flag the missing section, material, loads, and restraint conditions and either ask or state explicit assumptions. This behavior is a first-class, eval-tested requirement, not a nicety.
3. Select the governing limit states (ULS: bending, shear, LTB, buckling, interaction, local effects; SLS: deflection, vibration).
4. Retrieve the supporting clauses for each check.
5. Emit a structured **calculation plan**: an ordered list of checks, each naming its equation object, required inputs, and the clause it derives from.

The plan is data the compute layer executes — keeping the LLM out of the numbers.

### 2.6 Deterministic calculation engine — *the single most important reliability decision*

A non-LLM engine executes the plan: Python with a units library (`pint`) for dimensional safety, equation objects evaluated symbolically/numerically (e.g. `sympy` + numpy), optionally an FE backend for cases beyond closed form. Every result is reproducible, unit-checked, and traceable to its equation and clause. **LLMs are unreliable at multi-step arithmetic; this layer removes that failure mode entirely.** Missing inputs cause an explicit "insufficient data" return, never a guessed number.

### 2.7 Answer assembly + guardrails

Compose the response: stated assumptions block → per-check results (capacity vs. demand, pass/fail, utilisation) → **every value linked to its clause + edition** → explicit disclaimer requiring engineer review. Guardrails: **refuse if no supporting clause was retrieved** (no hallucinated code references), bound-check outputs for physical plausibility, and never present output as certified.

### 2.8 Human-in-the-loop & audit

An engineer reviews and (outside the system) stamps. Every query persists an **immutable audit record**: inputs, resolved config version, retrieved clause IDs + editions, the calculation plan, computed results, model/prompt versions, and reviewer action. This is both the liability trail and the raw material for evals (§3).

---

## 3. Eval system

The eval harness is what lets you change a prompt, a model, the corpus, or a config and *know* you didn't regress. Four layers:

**1. Gold-answer (end-to-end) evals.** Your 5–10 seed questions, each with an expert-verified expected answer: which limit states *should* be raised, which clauses *should* be cited, and the expected numeric results (with tolerances). Scored on: did it identify the right checks? cite the right clauses? compute within tolerance? correctly flag under-specification? This is the headline regression suite and grows over time from real reviewed queries.

**2. Retrieval evals.** Independent of answer quality: for a query, were the correct clauses in the top-k? Precision/recall on clause IDs. Catches corpus/embedding regressions early.

**3. Numeric evals.** Worked textbook/code examples with known closed-form answers run straight through the calc engine, asserted to tight tolerance. Catches unit and formula-binding bugs deterministically.

**4. Safety/guardrail evals.** Adversarial and edge cases: under-specified questions (must ask or assume, never fabricate), questions about un-adopted codes (must refuse/redirect), out-of-scope questions, and "does it ever present uncited numbers as authoritative?"

Operationally: evals run in **CI on every change** with pass thresholds gating deploys; an **LLM-as-judge** (with rubric) scores the qualitative parts while numeric/retrieval parts are exact-matched; variance is handled by running each case multiple times and reporting pass-rate, not a single sample. **[SaaS seam]** eval sets are namespaced per tenant so a firm's proprietary expectations don't leak.

---

## 4. Single-firm-now → SaaS-later seams

The architecture is internal-first but every one of these is built in from day one, because retrofitting them is expensive:

- **Tenant key on everything** — config records, corpus chunks, eval sets, audit logs all carry a `tenant` field even with one tenant. Isolation is enforced at the retrieval/query layer now.
- **Config as layered data** — adding a tenant is adding a firm-level config record, not a code change.
- **Proprietary namespace isolation** — one firm's private materials are already partitioned; a second tenant is a new namespace, not a new schema.
- **License metadata per source** — entitlement checks already exist, so per-tenant code licensing is a data question later.
- **Stateless services + per-tenant config resolution** — horizontal scaling and noisy-neighbor controls slot in without restructuring.

What you can *defer*: per-tenant billing, self-serve onboarding UI, tenant admin console, and cross-tenant analytics. None of these affect the core data model, so deferring them is safe.

---

## 5. Suggested build phases

1. **Spine (weeks):** ingest one code family (e.g. EC3 steel) for one jurisdiction; config service with a single firm profile; retrieval; calc engine with a handful of checks (bending, shear, LTB, deflection); answer assembly with citations. Wire the 5–10 seed questions as the first gold evals — build the eval harness *alongside* the spine, not after.
2. **Proprietary layer:** ingest the firm's house standards/preferences; implement precedence rules; add proprietary-aware evals.
3. **Breadth:** add limit states, member/connection types, and additional code families per demand from real reviewed queries.
4. **Hardening / SaaS-readiness:** load-test, formalize tenant isolation tests, edition-update pipeline, observability, and the tenant admin surface when the second customer is real.

---

## 6. Open questions / pushback for you

A few decisions materially shape the build — worth resolving early, several depend on tomorrow's questions:

- **Jurisdiction & code family first?** Eurocode vs. AISC drives ingestion, the calc engine's equation set, and eval gold answers. Pick one to start; the architecture handles others later but v1 should be deep, not broad.
- **Scope of "questions":** are the 5–10 conceptual ("what checks apply?") or fully numeric ("here are the loads/section — does it pass?")? The former needs strong retrieval + planning; the latter needs the calc engine working end-to-end on day one. Likely both, but the *first* milestone should target one.
- **Code licensing.** Confirm the firm holds (or will license) digital rights to the standards you'll ingest. This is a hard gate — it blocks ingestion and can't be worked around by scraping.
- **What counts as a correct answer for evals?** Your engineer friend should define, per seed question, the must-cite clauses and expected numeric results with tolerances. Without that, evals can't be objective. This is the highest-leverage thing to capture tomorrow.
- **Proprietary precedence policy.** Confirm the rule "firm guidance may tighten but not silently loosen code minima" matches how the firm actually wants overrides to behave — it's configurable, but the default needs to be right.

---

*This is decision-support, not certification. All outputs require review and sign-off by a licensed engineer.*
