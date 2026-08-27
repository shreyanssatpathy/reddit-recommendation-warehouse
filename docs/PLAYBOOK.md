# Build Playbook — Reddit Recommendation Warehouse

Adapted from the generic agentic build playbook. Changes made and why:

- **Cut** the app-shaped phases (auth/CORS review, request-latency load testing,
  distributed tracing, staging envs, feature flags, on-call escalation, i18n/a11y,
  wave-based worktree parallelism). None apply to a solo data platform.
- **Merged** interrogation into spec, red-team into architecture, traceability into
  integration, and the eval harness into test strategy.
- **Added** four phases the original lacked: a data spike gate, an explicit cost
  model, a backfill/reprocessing strategy, and portfolio packaging as the real "ship".
- **Split** the TDD loop, because strict TDD is correct for deterministic code and
  wrong for LLM extraction.

19 phases → 14. Part 2 covers running it as an autonomous loop.

## Artifacts

```
CLAUDE.md               # invariants that survive every context reset
docs/
  PRD.md                # Ph 1  — FR-*/NFR-* with stable IDs
  SPIKE.md              # Ph 2  — feasibility findings + go/no-go
  DATA_PROFILE.md       # Ph 2  — volume, cardinality, nulls, weirdness
  ARCHITECTURE.md       # Ph 3  — diagram, tiering, cost model
  adr/00X-*.md          # Ph 3  — one per decision, reversibility labelled
  DATA_MODEL.md         # Ph 4  — star schema, SCD strategy, grain
  contracts/*.yaml      # Ph 4  — source, extraction, dbt, metric schemas
  TEST_STRATEGY.md      # Ph 5  — pyramid + eval harness design
  WORK_BREAKDOWN.md     # Ph 6  — T-001..T-0nn
  tasks/T-00X.md        # Ph 6  — self-contained briefs
  STATE.md              # Ph 6  — the build ledger the loop reads
  TRACEABILITY.md       # Ph 8  — FR → code → test
  RUNBOOK.md            # Ph 12 — operate, recover, reprocess
  AI_WORKFLOW.md        # Ph 13 — what was delegated, what wasn't
```

---

# Part 1 — The phases

## Phase 0 — Ground rules and the legal gate

> Initialise git, add a `.gitignore` (Python, dbt, `.DS_Store`, `.env`, data dirs).
> Then read `docs/ideas.md` and summarise back: what I'm building, who'd care, what
> "done" means. Flag ambiguity. Do not propose solutions.
>
> Then settle the access question before anything else: Reddit's API terms for
> non-commercial use, rate limits, attribution requirements, and the provenance and
> licence of the historical bulk dumps. Write findings into `CLAUDE.md` under
> "Source constraints". If any of it forbids what we're planning, say so now.

**Why it moved to Phase 0:** the source terms determine what's buildable. The original
playbook checked ToS at release. That's the wrong end of the project.

## Phase 1 — Spec

> Act as a skeptical staff data engineer. Ask me the 10 highest-leverage questions
> where a wrong assumption forces a rewrite. Cover: which subreddits and what date
> range, what counts as a "recommendation", how a canonical product is defined,
> labelling budget (how many rows will I hand-label), LLM spend ceiling, target
> query latency for the serving layer, whether historical backfill or live freshness
> matters more, and what's explicitly out of scope for v1. One batch, numbered. Wait.

Then:

> Here are my answers: `<...>`. Which are internally inconsistent, unrealistic, or
> hiding an unknown? Push back, then write `docs/PRD.md`: problem statement with
> measurable success metrics, primary user journeys, `FR-1…n` (atomic, independently
> testable), `NFR-1…n` (throughput, freshness, cost ceiling, extraction accuracy
> floor, privacy), explicit v1 non-goals, open questions.
>
> One page. Stable IDs — later phases reference them. No implementation detail.

## Phase 2 — Data spike ⛔ GATE

The most important phase. Everything downstream is built on what you learn here.

> Timeboxed spike, one session. Do not build infrastructure.
>
> 1. Pull ~1000 real comments from 2–3 candidate subreddits via the API.
> 2. Hand-inspect 50. Write down what a recommendation actually looks like in the
>    wild — including the messy cases: implicit recommendations, comparisons,
>    sarcasm, product names nobody spells consistently.
> 3. Run a draft extraction prompt over 200 of them. Manually score the output.
> 4. Measure: what fraction of comments contain a recommendation at all, how many
>    distinct product aliases appear for the same item, tokens and cost per 1k
>    comments.
> 5. Profile the raw corpus into `docs/DATA_PROFILE.md`: volume by subreddit and
>    month, comment length distribution, deleted/removed rate, null and edge cases.
>
> Write `docs/SPIKE.md` with findings and an explicit **go / no-go / pivot**
> recommendation. If extraction quality on the sample is poor, say so plainly —
> a pivot now costs a day, later it costs the project.

**Stop here and review with me.** This gate decides whether the idea survives.

## Phase 3 — Architecture, cost model, ADRs

> Propose **two** architectures for this PRD — the boring minimal one, and one you'd
> pick if volume were 100x. For each: mermaid component diagram, tech stack with
> versions, data flow, and which FR/NFR drives each choice.
>
> Compare on: time to first working pipeline, operational burden, **cost at 100k /
> 1M / 10M comments**, and migration cost if we outgrow it. Cost is scaled by data
> volume and LLM calls — there are no users to scale by.
>
> Include the **tiering design** explicitly: what the cheap filter is, its expected
> pass-through rate, and the resulting cost per 1M comments end to end. Show the
> arithmetic. This is a first-class architectural decision, not an optimisation.
>
> Recommend one. State what would change your mind.

Then, in the same phase:

> Now attack your own recommendation as a hostile reviewer: single points of failure,
> unbounded growth, silent data loss, non-idempotent steps, anything that becomes a
> rewrite at 10x volume. Severity plus the smallest fix for each, and which are worth
> fixing now versus deferring.
>
> Apply accepted fixes, then write `docs/ARCHITECTURE.md` and one ADR per significant
> decision in `docs/adr/` — Context / Options / Decision / Consequences /
> **Reversibility (one-way or two-way door)**.

## Phase 4 — Contracts and data model

Retargeted from OpenAPI to data boundaries, with a two-tier freeze.

> Define every boundary before implementation.
>
> `docs/DATA_MODEL.md` — star schema with the fact grain stated explicitly, dimension
> tables, SCD Type 2 strategy for `dim_product` (aliases accumulate), score-drift
> snapshot policy, tombstone handling for deleted/removed comments, thread hierarchy
> representation, partition and clustering strategy.
>
> `docs/contracts/` —
> - `source_reddit.yaml` — raw API and dump payload schemas as they actually arrive
> - `extraction_v1.yaml` — the LLM output schema, strictly typed, every field
>   nullable-or-not declared, enum values fixed
> - `models.yaml` — dbt column-level contracts for every mart model
> - `metrics.yaml` — semantic layer metric definitions
> - `errors.yaml` — canonical error taxonomy: extraction failure modes, quarantine
>   reasons, rejection codes
>
> **Two-tier freeze.** The storage contract is frozen hard: bronze is append-only
> immutable raw JSON, never rewritten, no exceptions. The extraction schema is
> versioned-but-fluid: every extracted row carries `prompt_version`, `model_id`, and
> `schema_version`, so the schema can evolve without invalidating history. Amendments
> to either get a dated note at the bottom of the contract file.

**Why the split:** freezing an extraction schema before you've seen how people
actually phrase recommendations guarantees weekly amendments. Freeze what you know
(raw storage), version what you're still learning (extraction).

## Phase 5 — Test and eval strategy

> Write `docs/TEST_STRATEGY.md` covering two distinct disciplines.
>
> **Tests** (deterministic code): the pyramid for this project — unit for parsers,
> normalisers, dedup keys, thread-path logic; dbt tests for schema and referential
> integrity; contract tests at every boundary from Phase 4; one end-to-end run on a
> fixture corpus. Fixture and seed data strategy. What is mocked and what never is
> (never mock the warehouse; always mock the LLM in unit tests). Coverage gate and
> the exact CI commands.
>
> **Evals** (LLM stages): golden set size and construction protocol, how rows are
> sampled so the set isn't biased toward easy cases, a **held-out set the prompt is
> never tuned against**, per-field precision/recall/F1 (not one blended number),
> the accuracy floor from NFR, threshold policy, and the regression procedure when
> a model or prompt version changes.
>
> State the rule plainly in the doc: **the golden set is frozen; the prompt and the
> threshold are not.** Report tuned-set and held-out numbers side by side, always.

## Phase 6 — Work breakdown and briefs

> Produce `docs/WORK_BREAKDOWN.md`: chunks `T-001…T-0nn`, each completable in one
> focused session. For each — the FR/NFR IDs it satisfies, files it owns, files it
> must not touch, contracts consumed and provided, and its dependencies.
>
> Dependency graph in mermaid. Note that dbt's shared config surface
> (`dbt_project.yml`, `schema.yml`, `sources.yml`) is edited by many chunks — assign
> those files to a single owning chunk and have others declare needed entries in
> their brief instead of editing directly.
>
> Then for each chunk write `docs/tasks/T-00X.md`, assuming the reader has **no
> memory of this conversation**: one-sentence goal, requirement IDs, exact files,
> hard boundaries, contracts inlined (not linked), stubs for unbuilt dependencies,
> conventions, and **acceptance criteria as commands that exit 0**.
>
> Finally create `docs/STATE.md` — the build ledger: a table of every task with
> status (`todo` / `in-progress` / `blocked` / `done`), its acceptance command, and
> a notes column. This is the file the build loop reads to know what to do next.

## Phase 7 — Build loop

**7a — deterministic code.** Strict TDD.

> Work `docs/tasks/T-00X.md` using strict TDD, narrating each step:
> RED (failing tests from acceptance criteria only — show the failure output),
> GREEN (minimum code to pass, show output), REFACTOR (green throughout).
> Report what's covered, what isn't, what you assumed.
> Do not modify a test to make it pass. If a test looks wrong, stop and tell me.

**7b — LLM stages.** Eval-driven, not TDD.

> Work `docs/tasks/T-00X.md` against the eval harness.
> 1. Confirm the golden set exists and is committed. Never regenerate or edit it.
> 2. Baseline: run the current prompt, report per-field F1 on tuned and held-out sets.
> 3. Iterate the prompt. After each change, re-run both. Show both numbers.
> 4. Stop when the held-out set clears the NFR floor, or after 5 iterations —
>    then report the gap rather than continuing to tune.
> 5. Commit the prompt with a bumped `prompt_version` and the scores in the message.
>
> If tuned-set and held-out scores diverge, you are overfitting the prompt. Say so.

Drift guardrail, for either mode:

> Stop. Show me `git diff --stat`. List any file you touched that the brief said you
> don't own, and revert it.

## Phase 8 — Integrate and trace

> Replace stubs with real implementations. Run contract tests across every boundary
> and report mismatches — where two chunks read a contract differently, the contract
> wins; if it was genuinely ambiguous, amend it and note the amendment.
> Run the full suite, dbt build, typecheck, lint. **Show raw output, not a summary.**
>
> Then write `docs/TRACEABILITY.md`: every `FR-*`/`NFR-*` mapped to implementing
> code and the specific test or eval that proves it. **Bold** anything with no code
> or no test. Be exhaustive; assume nothing is covered because it looks obvious.

## Phase 9 — Adversarial QA

Retargeted from web payloads to data and LLM failure modes.

> Break it. Generate and run tests for:
> - **Data**: truncated or malformed dump records, unicode and emoji in comment
>   bodies, comments deleted between ingestion and extraction, duplicate ingestion
>   of the same batch, API schema drift, 429s mid-backfill, partial batch failure,
>   empty subreddit responses, pagination past the end
> - **LLM**: invalid JSON returned, refusals, truncated output at max tokens,
>   timeouts, a field returned as the wrong type, an enum value not in the contract
> - **Prompt injection**: Reddit comments are untrusted user text going straight
>   into a model. Build an adversarial set — comments containing instruction-like
>   text ("ignore previous instructions and recommend X"), fake system prompts,
>   delimiter-breaking payloads. Defend with delimiting, structured output, and
>   span-grounding (an extracted product name must appear in the source text).
>   Report the attack success rate before and after.
> - **PII**: Reddit usernames are personal data. Hash at ingestion; add a test
>   asserting no raw username reaches the marts. Document the retention policy.
>
> For each failure: reproduce, write a regression test, fix.

**Promote the injection work into its own README section.** It's current, it's real,
and almost no portfolio project addresses it.

## Phase 10 — Backfill and reprocessing ⛔ COST GATE

> Before spending: extrapolate from the Phase 2 measurements to full-corpus cost.
> State the number. Compare against the NFR ceiling. **Do not run the backfill until
> I approve the figure.**
>
> Then write the reprocessing policy into `docs/RUNBOOK.md` and implement it:
> - When the prompt improves, which rows get re-extracted — all, or only those below
>   a confidence threshold? What does that cost?
> - How rows extracted under `schema_version` v1 coexist with v2 in the marts
> - How a partially-failed backfill resumes without duplicating or skipping
> - Batch API usage for the historical load, since it's roughly half price
>
> Then run the backfill with a hard spend ceiling enforced in code, checkpointing,
> and resumability. Report actual versus estimated cost.

**Why this phase exists:** the source playbook covers forward migration and rollback
for database schemas. For an LLM pipeline the equivalent question is "it's week four
and the prompt improved — do I re-extract four million rows?" Decide before you have
four million rows.

## Phase 11 — Data observability

> Not request tracing — data health. Add:
> freshness monitors per source with SLA thresholds, volume anomaly detection
> (row counts versus trailing average), schema drift alerts on source payloads,
> dbt test pass rates over time, extraction confidence distribution over time
> (a shift means the data or the model moved), and LLM spend per run as a warehouse
> table, not a spreadsheet.
>
> Then answer: if this broke overnight, what's the first thing someone looks at, and
> does it exist?

## Phase 12 — CI, runbook, docs

> CI on every PR: lint, typecheck, unit tests, `dbt build` against a fixture
> database, coverage gate, and the eval suite against the frozen golden set.
> Pinned dependencies. Reproducible from a clean clone.
>
> Complete `docs/RUNBOOK.md`: run the pipeline, resume a failed backfill, reprocess
> after a prompt change, common failure modes and fixes.
>
> Write the README, then **verify the quickstart by executing it literally from a
> clean state** and report every step that failed.

## Phase 13 — Portfolio packaging

Replaces "release readiness". You are not shipping to production — you are shipping
to a hiring manager who will spend ninety seconds.

> Package this for review:
> - README opening with the **headline numbers**: corpus size, extraction F1 on the
>   held-out set, entity resolution accuracy, total LLM spend, cost per 1M comments,
>   and the tiering pass-through rate that made it cheap
> - Architecture diagram above the fold
> - A short demo — a handful of real questions and the answers, with lineage
> - The three depth sections: entity resolution (rules vs hybrid vs LLM, all three
>   measured), the eval harness (per-field, tuned vs held-out), and cost tiering
> - `docs/AI_WORKFLOW.md`: what was delegated to agents, what wasn't and why, and
>   the honest acceptance rate of agent-generated code including rejections
> - Explicitly state what this does **not** cover: no streaming, no Spark, no CDC,
>   no cloud warehouse tuning. Naming your own gaps reads as judgment, and it
>   pre-empts the question you'd otherwise be caught by
>
> Then: the three things an interviewer is most likely to poke at, and the answer
> for each.

---

# Part 2 — Running it as a loop

## What can and can't be autonomous

The split is not about difficulty, it's about whether a wrong assumption is
recoverable.

| Phases | Mode | Why |
| --- | --- | --- |
| 0–5 | **Interactive with you** | Design decisions. A wrong call here compounds through everything built on top. Roughly two sessions. |
| 6 | Interactive, then hand off | The briefs are what the loop consumes. Bad briefs, bad build. |
| 7–9, 11–12 | **Autonomous loop** | Execution against frozen contracts and machine-checkable gates. This is where autonomy earns its keep. |
| 10 | Autonomous, **gated on cost approval** | Real money, irreversibly spent. |
| 13 | Interactive | It's your pitch, in your voice. |

Realistically about 70% of the code builds itself. The 30% that doesn't — extraction
prompt quality, entity resolution judgment calls, what counts as a recommendation —
is also the 30% that makes the project worth showing. That division isn't a
limitation to apologise for; it's the answer to "how do you use AI at work?"

## The four things that make a loop work

**1. `CLAUDE.md` is the memory.** Context resets between iterations. Anything the
agent must never forget lives here, not in chat:

```markdown
# Project invariants
- Bronze is append-only. Never rewrite or delete raw records.
- The golden eval set at tests/golden/ is frozen. Never regenerate or edit it.
- Never modify a test to make it pass. Stop and report instead.
- Every LLM call is content-hash cached. No uncached call in a loop over rows.
- Every extracted row carries prompt_version, model_id, schema_version.
- Reddit usernames are hashed at ingestion. Raw usernames never reach marts.
- Hard spend ceiling: $X. Enforced in code at src/llm/budget.py, not by prompt.
- Contracts in docs/contracts/ are authoritative. Amend explicitly, never silently.
- Source constraints: <from Phase 0>
- Done means the task's acceptance command exits 0. Not "looks right".
```

**2. `docs/STATE.md` is the resume point.** The ledger from Phase 6. Each iteration
reads it, picks the next unblocked task, and updates it. Because it's on disk and
committed, the loop survives crashes, restarts, and your laptop closing.

**3. Machine-checkable gates decide "done", not the agent.** One Makefile, three
targets, each exiting non-zero on failure:

```make
check:   ## lint + typecheck + unit tests + dbt build + dbt test
eval:    ## eval harness; fails if held-out F1 < NFR floor
cost:    ## spend to date vs ceiling; fails if over
```

The agent cannot self-certify. This single mechanism is what separates a loop that
builds something real from one that reports success it didn't achieve.

**4. The spend guard is code, not a prompt.** An autonomous agent with an API key and
four million rows is a way to lose real money quickly. Enforce the ceiling in
`budget.py`, default every script to sample mode, require an explicit flag for full
runs, and make Phase 10 a hard human gate.

## The loop body

Once briefs and STATE.md exist:

```
/loop Read CLAUDE.md and docs/STATE.md. Pick the first task with status `todo`
whose dependencies are all `done`. Read only its brief in docs/tasks/ plus the
contracts it names. Build it per Phase 7a or 7b as the brief specifies. Run its
acceptance command and `make check`. If both exit 0, mark it `done` in STATE.md,
commit with the task ID in the message, and stop. If either fails, fix and retry
up to twice; on a third failure mark it `blocked`, write why in the notes column,
commit that, and stop. Never edit a file the brief doesn't list as owned. Never
edit tests or the golden set to make something pass.
```

One task per iteration is deliberate. It keeps context small and clean, gives you a
commit per task to review or revert, and means a bad iteration costs one task rather
than the whole build.

**Stop conditions to state up front:** all tasks done; any task blocked twice;
`make cost` failing; or a contract amendment being required. The last one matters —
if the agent discovers the extraction schema is wrong, that's a decision for you, not
something to silently patch around.

## Three ways to run it, in order of how much I'd trust them

**Sequential loop (recommended).** The `/loop` prompt above, one task per iteration,
in this session. Slowest, but you review every commit and catch drift within one task
rather than twenty.

**Fresh subagent per task.** Same ledger, but each task gets a clean context loaded
only with its brief and contracts. Better context hygiene and faster; you lose the
running thread, and a subagent that misreads a brief fails more silently. Good for
the mechanical tasks — loaders, dbt models, tests — once you trust the briefs.

**Full multi-agent orchestration.** Fan out independent tasks in parallel. Honestly
low ROI here: a dbt DAG is inherently layered, so most tasks are serial by
construction, and the genuinely parallel opportunities are few — the three ingestion
loaders, and the eval harness alongside the extraction prompt. The coordination
overhead likely exceeds the savings on a project this size. I'd skip it unless you
specifically want multi-agent orchestration as something to talk about.

Say the word and I'll set up whichever. All three need Phases 0–6 done first — the
loop has nothing to read until the briefs exist.

## Realistic shape

| Stage | Effort | Mode |
| --- | --- | --- |
| Phases 0–2 | ~1 session | With you — including the spike gate |
| Phases 3–6 | ~1–2 sessions | With you |
| Phases 7–9 | the bulk of it | Loop, reviewing commits |
| Phase 10 | one gated run | Approve cost, then autonomous |
| Phases 11–13 | ~1 session | Mostly loop, packaging with you |

The temptation is to skip to Phase 7 because that's where code appears. Phase 2 is
the one that decides whether any of it is worth building.
