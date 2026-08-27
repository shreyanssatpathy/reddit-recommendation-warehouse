# PRD — Product Recommendation Warehouse

Phase 1 output. Requirement IDs are stable; later phases reference them.
No implementation detail here — that's Phase 3 onward.

## 1. Problem and success metrics

Product reviews carry comparison knowledge that star ratings cannot encode: which
product someone abandoned, what they replaced it with, what they weighed it against
and why one won. A 4-star rating compresses all of that to a single number, and
keyword search can't recover it because the signal is expressed in prose
("I had the Anker before this", "not as good as the XM4 but half the price").

This project extracts those relationships into a queryable comparison graph.

| ID | Success metric | Target |
|---|---|---|
| SM-1 | Extraction F1, held-out set, core fields | >= 0.80 |
| SM-2 | Entity resolution accuracy on labelled mentions | >= 0.85 |
| SM-3 | Total LLM spend across the project | <= $50 |
| SM-4 | Graph density: products with degree >= 3 | >= 200 |
| SM-5 | Quickstart reproducible from clean clone | verified by execution |

SM-4 is the one that decides whether the project is interesting. A graph nobody can
ask a useful question of is a failed build regardless of extraction accuracy.

## 2. Users and journeys

**Primary: a hiring manager reviewing the repo.** Lands on the README, needs to
judge competence in ninety seconds. Journey: headline numbers -> architecture
diagram -> one depth section -> the honest gaps list.

**Secondary: an analyst asking comparison questions.** Journey: pick a product ->
see what it's compared against, what replaced it, what it replaced -> filter by use
case or price barrier.

## 3. Functional requirements

| ID | Requirement |
|---|---|
| FR-1 | Ingest a category subset of Amazon Reviews 2023 into an immutable bronze layer |
| FR-2 | Cheap filter identifying reviews likely to contain a cross-product mention, without an LLM call |
| FR-3 | LLM extraction of cross-product mentions into a typed, schema-enforced structure |
| FR-4 | Content-hash caching so unchanged input is never extracted twice |
| FR-5 | Resolve free-text product mentions to catalog ASINs |
| FR-6 | `fact_mention` at atomic grain: one row per (review, mentioned product) |
| FR-7 | `fact_review` at review grain, covering every ingested review including those with no mention |
| FR-8 | Conformed dimensions: product, date, relation type, use case |
| FR-9 | Semantic layer metric definitions as code |
| FR-10 | Demo queries answered end to end, with lineage back to source reviews |
| FR-11 | Frozen golden eval set, split tuned / held-out, covering both filter classes |
| FR-12 | Eval harness reporting per-field precision, recall and F1 |
| FR-13 | Per-stage cost tracking materialised as a warehouse table |
| FR-14 | Every extracted row stamped with `prompt_version`, `model_id`, `schema_version` |

## 4. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-1 | LLM spend ceiling $50, enforced in code, not by convention |
| NFR-2 | Extraction F1 >= 0.80 on held-out set for core fields |
| NFR-3 | Entity resolution accuracy >= 0.85 |
| NFR-4 | Full pipeline re-run from bronze completes in <= 30 minutes |
| NFR-5 | No raw review data committed to the repo, ever |
| NFR-6 | Reviewer IDs hashed at ingestion; raw IDs never reach marts |
| NFR-7 | Every stage idempotent — re-running produces no duplicates |
| NFR-8 | Reproducible from a clean clone via a quickstart verified by execution |
| NFR-9 | Prompt-injection attack success rate < 5% on the adversarial slice |
| NFR-10 | Source provenance and licence status stated plainly in the README |

## 5. Non-goals for v1

Deliberate exclusions, stated so they read as decisions rather than omissions.

- **Natural-language query interface.** Scoped as a follow-on enhancement project.
  The semantic layer is built; only the NL front end is deferred.
- **Streaming or incremental ingestion.** The corpus is static (ends Sept 2023).
  Pure batch, full refresh.
- **Cloud warehouse.** DuckDB locally. 200k rows do not need a cluster.
- **Multi-category.** One category, possibly narrowed to a subcategory — see OQ-1.
- **A recommender model.** This is a warehouse of recommendations people made,
  not a system that makes them.

## 6. Open questions

| ID | Question | Owner | Resolved by |
|---|---|---|---|
| OQ-1 | What fraction of reviews contain a resolvable cross-product mention? **Decision rule: if under 5%, narrow to a subcategory rather than grow the sample.** Graph density depends on this and nothing else can be sized until it's known. | Claude | Phase 2 spike |
| OQ-2 | Electronics whole, or a subcategory (e.g. headphones)? Concentration produces a denser graph than breadth at equal cost. | Shreyans | Phase 2, after OQ-1 |
| OQ-3 | Which relation types are frequent enough to model? (`replaced_by`, `compared_against`, `upgraded_from`, others). Rare types can't be evaluated at 250 labels. | Claude | Phase 2 |
| OQ-4 | Cheap-filter precision/recall target — the whole cost story rests on it. | Claude | Phase 5 |

## 7. Constraints

- **Timeline:** 2-3 weeks at ~10 hrs/week. 20-30 hours total.
- **Agreed cut order if over budget:** observability beyond freshness checks, then
  the CI coverage gate, then entity resolution measured twice rather than three times.
- **Target roles:** generalist data engineering. README stays balanced across the
  depth areas rather than leading with one; end-to-end completeness matters more
  than depth in any single part.
- **Labelling budget:** ~250 rows, Opus pre-labelled and human-verified, split
  ~150 with mentions / ~100 without so the cheap filter can be measured too.
