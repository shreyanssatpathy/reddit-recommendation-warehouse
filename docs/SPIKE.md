# Spike Findings — Phase 2

Status: **provisional GO**, with one design change and two steps still outstanding.

Measurements in `docs/DATA_PROFILE.md`. Scripts in `scripts/spike/`.

## Summary

The project is viable, but **not as scoped in the PRD**. Random sampling of 200,000
reviews would have produced a comparison graph with a mean degree of 0.16 — a
scatter of isolated nodes that fails SM-4 and makes every demo query return nothing.
The fix is cheap and changes only the ingestion step.

## What was measured

| Question | Answer |
|---|---|
| OQ-1 — mention rate | **6.07%** corpus-wide; 6.52% in Headphones & Earbuds. Clears the 5% go threshold. |
| OQ-2 — narrow to subcategory? | **Yes, but not for the expected reason.** See below. |
| OQ-3 — which relation types | `prior owned` (2.39%) and `comparative` (2.15%) dominate; `returned` (0.42%) is too rare to evaluate at 250 labels. |
| Catalog coverage | 100% of sampled reviews join to the 1.61M-item catalog. |

## Correction to OQ-2

The PRD assumed narrowing to a subcategory would raise mention density. **It does
not.** Signal rate is flat at 5–6.6% across every Electronics subcategory — people
compare products at the same rate whether they're buying headphones or hard drives.

Narrowing is still right, for two different reasons:

1. **A coherent entity space.** Resolving "the XM4" against 1.61M Electronics items
   spanning cables, TVs and warranties is a harder and less meaningful problem than
   resolving it against a few thousand headphones.
2. **A connected graph.** Products only form edges with products people actually
   cross-shop. Cables and camera lenses never reference each other.

**Decision: `categories[3] = 'Headphones & Earbuds'`**, excluding Cases, Earpads,
Adapters and Extension Cords — accessories dilute the catalog without adding edges.

## The design change: sample by product, not by review

This is the spike's main finding.

| Strategy | Products | Candidates | Mean degree |
|---|---|---|---|
| Random 200k reviews | ~63,286 | ~10,111 | **0.16** |
| Top 1,000 products by review volume | 1,000 | 9,033 | **9.0** |

Selecting the top ~1,000 most-reviewed headphone products and taking all their
reviews yields roughly the same candidate count for the same LLM spend, but
concentrates those candidates into a graph that is ~56x denser.

It is also self-reinforcing: heavily-reviewed products are the ones *other* reviews
name as reference points, so inbound degree concentrates on the same nodes. The
sampling frame and the mention distribution agree with each other.

**Adopt top-1,000 products.** Top-500 is denser still (17.3) but narrows the catalog
enough to make entity resolution trivial, which costs a depth section.

## Cheap filter design

Confirmed by measurement: `length >= 200 chars AND strong regex signal`.

- Length alone spans 1.42% (<100 chars) to 30.45% (800+) — a 21x spread, free to
  compute, so it gates everything upstream of the regex.
- Combined pass-through on the target slice: **5.06%**, roughly 9,000 LLM calls
  against a 200k-review build.
- Cost implication: extraction lands in the low single-digit dollars. **The cost
  narrative should be efficiency and architecture, not dollars saved** — "$3 instead
  of $60" does not impress anyone.
- Filter *recall* is still unmeasured. The 100 no-signal rows in the golden set
  exist to measure it (OQ-4). If the regex is missing many real mentions, precision
  gains are irrelevant.

## Risks

| Risk | Severity | Mitigation |
|---|---|---|
| Cheap-filter recall unknown — silently discarded mentions never surface | **High** | 100 negative-class golden rows, measured in Phase 5 |
| Resolvable-mention yield unknown: 9,000 candidates ≠ 9,000 edges | **High** | Blocked on the extraction test below |
| `returned` relation too rare to evaluate | Medium | Fold into `replaced_by` or report without a metric |
| Two thirds of corpus under 200 chars is dead weight in `fact_review` | Low | Expected; it is the denominator, and that is its purpose |

## Outstanding before this gate closes

1. **Hand-read of 50 reviews** — delivered to Shreyans as
   `data/spike/reviews-to-read.md` (not committed; raw review data stays out of the
   repo). Determines the relation taxonomy and what breaks a rigid schema.
2. **Draft extraction over ~200 candidates** — blocked: no `ANTHROPIC_API_KEY` is
   available in this environment. This measures the one number that decides whether
   candidates convert to edges, and no architecture should be committed without it.

## Provisional recommendation

**GO**, conditional on the extraction test. Change to the PRD: ingestion selects the
top 1,000 products in `Headphones & Earbuds` and takes all their reviews, rather than
random-sampling 200k reviews from Electronics.
