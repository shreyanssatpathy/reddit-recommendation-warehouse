# DE + AI Portfolio Project — Candidate Ideas

## Framing

There are two distinct claims being made, and they are not the same project:

- **AI *in* the pipeline** — the data platform serves an AI use case, or an LLM is
  itself a transformation step.
- **AI *for* the pipeline** — agents are used to build, test, document, and debug
  the platform faster.

The strongest portfolio piece does the first as the product and the second as the
visible method (agent-authored dbt models, generated tests, a `docs/AI_WORKFLOW.md`
recording what was delegated and what wasn't).

Hiring managers have seen a hundred RAG chatbots. What almost none of those projects
show is **evaluation, cost per record, data contracts, and idempotency** — which is
exactly the gap real companies are stuck in, and exactly what separates a data
engineer from someone who followed a LangChain tutorial.

---

## 1. LLM as an ETL transform: unstructured → structured, with an eval harness

Scrape a corpus of free text and make an LLM the extraction step that turns it into
a governed, queryable table.

- **Data:** job postings via public Greenhouse/Lever JSON endpoints; or SEC EDGAR
  filings; or openFDA recall notices; or city council minutes.
- **The AI job:** pull structured facts out of prose — skills, seniority, comp range,
  remote policy, tools mentioned — into a strict schema with enforced types.
- **What makes it engineering, not a demo:** content-hash caching so unchanged docs
  are never re-extracted; cost tracked per 1k records; a hand-labeled golden set of
  ~200 rows with precision/recall reported in the README; a confidence threshold
  routing low-scoring extractions to a human review queue; drift monitoring when the
  model or prompt version changes.
- **Why companies care:** every enterprise has a pile of PDFs and free-text fields it
  wants in a warehouse. This is the most *actually deployed* AI-in-pipeline pattern
  right now.

## 2. Semantic layer + text-to-SQL that doesn't hallucinate

Build a properly dimensional model on scraped data, define a semantic layer over it
(dbt metrics, or a custom YAML spec), and have the agent generate queries against
**metrics**, not raw tables.

- **The point:** naive text-to-SQL fails in production because the warehouse is a
  swamp. The fix is data modeling. That is the whole pitch — "AI use cases fail
  without foundations" — rendered as working code.
- **What to ship:** a 50-question eval suite with expected results; guardrails
  (read-only role, row/byte caps, query timeout); a mandatory "ambiguous — here's
  what I'd need to know" path; every answer citing which model and metric it came from.
- **Killer demo move:** run the same 50 questions against the raw scraped tables *and*
  against the semantic layer, and put the accuracy delta in the README. That chart is
  the interview.

## 3. Agentic pipeline reliability — incident triage and test generation

Orchestrate with Dagster (asset-based lineage makes this natural), then add two agents.

- **Triage agent:** on a failed test or breached freshness SLA, gather the failing
  asset, upstream lineage, recent code changes, and sample bad rows, then write a
  structured incident report with a ranked hypothesis and a suggested fix.
- **Test-authoring agent:** profile a new table's distributions and propose dbt tests
  as a PR to approve or reject.
- **Demo trick:** chaos-inject failures — null-bomb a column, stall a source, change a
  schema — and show the agent catching each. Building the fault injector is itself a
  strong signal.
- **Why it lands:** this is the "I make myself 3x more productive" claim with receipts.
  Log the acceptance rate of agent suggestions honestly, including rejections.
- **Note:** leans hardest on prior orchestration experience of the five.

## 4. Entity resolution: deterministic blocking + LLM for the hard tail

Join messy public sources that don't share keys — SEC EDGAR company names ↔
USAspending contract awards ↔ job postings ↔ news mentions.

- **The architecture:** cheap deterministic blocking and fuzzy matching handles ~90%;
  the LLM adjudicates only the ambiguous residue. Report cost and accuracy for
  LLM-everything vs. hybrid vs. rules-only.
- **Why it's underrated:** entity resolution is a genuinely hard, genuinely universal
  problem and far less crowded as a portfolio topic than RAG. Shows cost-aware system
  design, which is a senior signal.

## 5. Embeddings as a managed, incremental data asset

Take a corpus that actually changes over time (arXiv, 8-K filings, city permits) and
treat the vector index as a first-class materialized asset rather than a nightly full
rebuild.

- **The engineering:** content-hash-based selective re-embedding, chunk versioning,
  backfill and replay, hybrid keyword+vector retrieval, recall@k measured against a
  labeled set.
- **The headline:** "re-embedding only changed chunks cut cost 94% and index lag from
  6h to 8m."
- **Caveat:** the *work* is excellent but "RAG pipeline" reads generic on a resume.
  Name it for the infrastructure, not the AI.

---

## Recommendation

**#1 as the spine, #2 layered on top.** They compose into one coherent story on a
single dataset:

```
scrape → LLM extraction into a contracted schema → dimensional model
       → semantic layer → governed natural-language interface
```

That is "I build the foundation, then the AI use case on it" as a literal architecture
diagram. Then fold in a light version of #3 — agent-generated dbt tests plus the AI
workflow doc — to cover the productivity claim.

### Stack

Modest, but still reads current:

| Layer | Choice |
| --- | --- |
| Language | Python |
| Storage | DuckDB locally (or Postgres) |
| Transform | dbt-core |
| Orchestration | Dagster |
| LLM | Claude API |
| Interface | Streamlit or FastAPI |
| CI | GitHub Actions running the eval suite on every PR |

Total LLM spend should land well under $50. No Kubernetes, no Kafka, no Spark unless
the data genuinely needs it — inventing scale you don't have is a tell.

### Two things to be deliberate about

1. Scrape from official APIs and bulk downloads where they exist, rather than
   HTML-scraping sites whose terms forbid it.
2. Put eval numbers, cost-per-record, and the architecture diagram at the **top** of
   the README. Most reviewers give you ninety seconds.

### Open question

Which direction, and which domain? Subject matter matters more than people expect —
you'll be debugging this data at 11pm and caring about it helps.

Default suggestion if there's no strong preference: **job-market data**. It's free,
legitimately API-accessible, genuinely messy in the ways that make LLM extraction
worth doing, and every interviewer has an opinion about it.
