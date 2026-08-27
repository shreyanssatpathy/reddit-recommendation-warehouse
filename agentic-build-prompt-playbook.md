# Prompt Playbook: Idea → Spec → Architecture → Parallel Subagents → TDD → Ship

Run these in order. Each phase produces a **file committed to the repo** — that file is the shared ground truth every later prompt and every subagent reads. Don't let the plan live only in chat history.

**Suggested repo layout for artifacts:**

```
/docs
  PRD.md              # phase 2
  RISKS.md            # phase 3
  ARCHITECTURE.md     # phase 4
  /adr/00X-*.md       # architecture decision records
  DATA_MODEL.md       # phase 6
  /contracts/*.yaml   # OpenAPI / schemas / type defs
  WORK_BREAKDOWN.md   # phase 7
  /tasks/T-00X.md     # phase 8, one brief per chunk
  TEST_STRATEGY.md    # phase 9
  TRACEABILITY.md     # phase 14
  RUNBOOK.md          # phase 19
```

---

## Phase 0 — Prime the context

> Read the repo (or, if empty, note that). Then read `<paste idea here or point to file>`.
> Before writing anything: summarize back to me, in your own words, what you believe I'm building, who it's for, and what "done" looks like. Flag anything ambiguous. Do not propose solutions yet.

**Why:** catches misreadings while they cost nothing.

---

## Phase 1 — Interrogate the idea

> Act as a skeptical staff engineer and product lead. Ask me the 10–15 highest-leverage questions you need answered before this can be specced. Prioritize questions where a wrong assumption would force a rewrite later. Cover: users and their actual jobs-to-be-done, scale expectations, latency/uptime needs, data sensitivity, offline/multi-device, auth model, budget and hosting constraints, deadline, team size, what's explicitly out of scope for v1.
> Ask them in one batch, numbered. Wait for my answers.

Then:

> Here are my answers: `<...>`. Which of my answers are internally inconsistent, unrealistic for the timeline, or hiding a big unknown? Push back before we proceed.

---

## Phase 2 — Spec (PRD)

> Write `docs/PRD.md` covering:
> 1. Problem statement and success metrics (measurable)
> 2. Personas and primary user journeys
> 3. Functional requirements as a numbered list `FR-1…FR-n`, each atomic and independently testable
> 4. Non-functional requirements `NFR-1…NFR-n`: performance budgets, availability, security, privacy/compliance, accessibility, i18n, cost ceiling
> 5. Explicit non-goals for v1
> 6. Open questions with owners
>
> Every requirement gets a stable ID — later phases will reference these IDs. Keep it free of implementation detail.

---

## Phase 3 — Risks and spikes

> From the PRD, produce `docs/RISKS.md`: the top 10 risks (technical, product, operational), each with likelihood, impact, and a mitigation.
> Then identify which risks are actually *unknowns* that need a timeboxed spike (a throwaway experiment) before we commit to an architecture. For each spike: the exact question it answers, the smallest experiment that answers it, and the timebox.

**Don't skip this.** Deciding architecture on top of an unvalidated assumption is the most common cause of mid-project rewrites.

---

## Phase 4 — Architecture

> Propose **three** architectures for this PRD: a minimal/boring one, a scalable one, and one you'd pick if constraints changed. For each: component diagram (mermaid), tech stack with versions, data flow, deployment topology, and the specific PRD requirements that drive the choice.
> Compare on: time to first working version, operational burden, cost at 100 / 10k / 1M users, hiring/maintenance, migration cost if we outgrow it.
> Recommend one and state what would change your mind.

Then:

> Write `docs/ARCHITECTURE.md` for the chosen option, and one ADR per significant decision in `docs/adr/`, using the format: Context / Options considered / Decision / Consequences / Reversibility (one-way vs two-way door).

---

## Phase 5 — Red-team the architecture

> You are a hostile reviewer who wants this design rejected. Attack `docs/ARCHITECTURE.md`: single points of failure, hidden coupling, unbounded growth, race conditions, state that can go inconsistent, auth gaps, N+1 patterns, anything that becomes a rewrite at 10x load.
> For each finding: severity, and the smallest change that fixes it. Then tell me which findings are worth fixing now vs. deferring, and why.

Apply the accepted fixes and re-issue the doc.

---

## Phase 6 — Contracts first (this is what makes parallel work possible)

> Define every boundary in the system **before** any implementation:
> - `docs/DATA_MODEL.md`: entities, fields with types, relationships, constraints, indexes, and the migration strategy
> - `docs/contracts/`: API schemas (OpenAPI/GraphQL SDL), event/message payload schemas, and shared type definitions
> - Error taxonomy: the canonical error codes/shapes every component returns
> - For each endpoint: auth requirements, idempotency semantics, pagination, rate limits, and example request/response pairs
>
> These are frozen interfaces. Any change to them later requires an explicit amendment note, because parallel work will be built against them.

---

## Phase 7 — Decompose into independent chunks

> Using the PRD, architecture, and frozen contracts, produce `docs/WORK_BREAKDOWN.md`:
> - Split the work into chunks `T-001…T-0nn`, each sized to be completable in one focused session by a single agent with no back-and-forth
> - For each chunk: the PRD requirement IDs it satisfies, files it owns, files it must NOT touch, contracts it consumes, contracts it provides
> - A dependency graph in mermaid, plus explicit **wave** grouping: which chunks can run fully in parallel, and what must land before each wave
> - Flag any two chunks that would edit the same file — either merge them or refactor the boundary so they don't
>
> Optimize for zero file-level overlap within a wave. Tell me where that wasn't achievable and why.

---

## Phase 8 — Write self-contained subagent briefs

> For each chunk, write `docs/tasks/T-00X.md` assuming the agent reading it has **no memory of this conversation**. Include:
> - Goal in one sentence, and the requirement IDs it satisfies
> - Exact files to create/modify, and the hard boundary of files it must not touch
> - The contracts it must conform to (inline them, don't just link)
> - Stubs/mocks it should use for not-yet-built dependencies
> - Acceptance criteria as machine-checkable commands (e.g. `pytest tests/T-003/ -q`, `npm run typecheck`, coverage threshold)
> - Coding conventions, error handling, and logging expectations
> - Definition of done, including "tests written before implementation"
>
> An agent given only this file and the repo should be able to finish without asking me anything.

---

## Phase 9 — Test strategy

> Write `docs/TEST_STRATEGY.md`:
> - Test pyramid for this project: what's unit, what's integration, what's contract, what's end-to-end, and the target ratio
> - Contract tests at every boundary from Phase 6, so parallel chunks can't silently diverge
> - Fixture and test-data strategy, plus seed data
> - What gets mocked and what never gets mocked
> - Coverage gates and the CI commands that enforce them
> - How flaky tests are handled (they're bugs, not noise)

---

## Phase 10 — TDD loop (per chunk)

> Work on `docs/tasks/T-00X.md` using strict TDD. Follow this loop and narrate which step you're on:
> 1. **RED** — write the failing tests first, derived only from the acceptance criteria. Run them and show me the failure output. Do not write implementation code in this step.
> 2. Stop and let me review the tests. Tests that pass against an empty implementation are wrong.
> 3. **GREEN** — write the minimum code to pass. Run the suite, show output.
> 4. **REFACTOR** — improve structure with tests staying green. Run again.
> 5. Report: what's covered, what isn't, what you had to assume.
>
> Do not modify a test to make it pass. If a test looks wrong, stop and tell me.

Guardrail prompt when an agent starts drifting:

> Stop. Show me `git diff --stat`. List any file you touched that T-00X said you don't own, and revert those changes.

---

## Phase 11 — Integrate

> All chunks in wave N are complete. Integrate them:
> - Replace stubs/mocks with real implementations
> - Run the contract tests across every boundary and report mismatches
> - Reconcile any place where two chunks interpreted a contract differently — the contract doc wins; if the contract was genuinely ambiguous, amend it and note the amendment
> - Run the full suite, typecheck, and linter. Show me the raw output, not a summary.

---

## Phase 12 — Traceability check

> Produce `docs/TRACEABILITY.md`: a table mapping every `FR-*` and `NFR-*` from the PRD to the chunk(s) that implement it and the specific test(s) that prove it.
> Highlight in bold any requirement with **no implementing code** or **no test**. Be exhaustive; do not assume something is covered because it seems obvious.

This is the honest answer to "is every functionality actually working."

---

## Phase 13 — Adversarial QA

> Try to break the system. Generate and execute tests for: empty/null/max-length inputs, unicode and emoji, concurrent writes to the same record, duplicate submissions, expired and malformed tokens, network timeouts mid-transaction, partial failures, clock skew, pagination past the end, and injection payloads in every free-text field.
> For each failure: reproduce it, write a regression test, then fix it.

---

## Phase 14 — Security and privacy review

> Threat-model the system (STRIDE is fine). Then audit: authn/authz on every endpoint including object-level access, secrets handling, dependency vulnerabilities (`npm audit` / `pip-audit` — run them), input validation and output encoding, PII inventory and retention, encryption in transit and at rest, logging that might leak sensitive data, and CORS/CSP/security headers.
> Report findings by severity with concrete fixes.

---

## Phase 15 — Performance

> Check the code against the NFR performance budgets. Write and run a load test at expected peak and 10x. Profile the slow paths. Report p50/p95/p99, identify N+1 queries and missing indexes, and fix what breaches budget. Show before/after numbers.

---

## Phase 16 — Observability

> Add structured logging with correlation IDs, metrics for the key business and system events, tracing across service boundaries, health/readiness endpoints, and alerts tied to the NFR thresholds.
> Then answer: if this broke at 3am, what's the first dashboard someone looks at, and does it exist?

---

## Phase 17 — CI/CD and operations

> Set up: CI running typecheck, lint, full test suite, coverage gate, and security scan on every PR. Reproducible builds with pinned dependencies. Staging environment. Database migration and, critically, **rollback** procedure. Feature flags for risky paths. Backup and restore, with a tested restore.
> Then write `docs/RUNBOOK.md`: deploy, roll back, common failure modes and their fixes, on-call escalation.

---

## Phase 18 — Documentation

> Write: README (what it is, quickstart that a new dev can follow from zero, architecture summary), API docs generated from the contracts, and a CONTRIBUTING guide.
> Then verify the quickstart by executing it literally, step by step, in a clean state. Report every place it failed.

---

## Phase 19 — Release readiness

> Give me a go/no-go checklist covering: all `FR-*`/`NFR-*` traced and green, security findings resolved or accepted, performance budgets met, rollback tested, monitoring live, runbook written, legal/licensing/ToS if applicable, and cost estimate at launch volume.
> Then tell me the three things most likely to break in the first week, and what we'd do about each.

---

## Steps people commonly miss

Things not obvious from a "plan → code → test" mental model, worth adding to the prompts above:

| Gap | Why it bites |
|---|---|
| **Spikes before architecture** (Ph. 3) | Committing to a design on an unvalidated assumption is the #1 cause of rewrites. |
| **Contracts frozen before parallel work** (Ph. 6) | Without this, parallel agents produce components that don't fit, and integration eats all the time parallelism saved. |
| **File-ownership boundaries per chunk** (Ph. 7–8) | Agents working in parallel on overlapping files create merge conflicts you'll resolve by hand. |
| **Self-contained briefs** (Ph. 8) | A subagent has none of your conversation context. A brief that says "as we discussed" is a broken brief. |
| **Machine-checkable done criteria** | "It works" is unverifiable. A command that exits 0 is. |
| **Traceability matrix** (Ph. 12) | The only rigorous answer to "is everything implemented." Vibes-based review misses whole requirements. |
| **Error taxonomy** | Defined late, error handling ends up inconsistent across every component. |
| **Idempotency** | Retries are inevitable. Decide semantics before, not after, the duplicate-charge bug. |
| **Migration *and* rollback** | Everyone writes the forward migration. The rollback is what you need at 3am. |
| **Rollback/kill switch for the release itself** | Feature flags let you ship risky things reversibly. |
| **Seed and fixture data** | Blocks every agent that needs to run tests; define once, centrally. |
| **Dependency pinning + SBOM/licence check** | Unpinned deps break reproducibility; licences can be a legal problem at launch. |
| **Accessibility and i18n** | Retrofitting either is dramatically more expensive than building it in. |
| **Cost ceiling as an NFR** | Architectures that are technically fine can be economically impossible. |
| **Reversibility labelling on ADRs** | One-way doors deserve far more deliberation than two-way doors. |
| **Context hygiene for long agent sessions** | Quality degrades as context fills. Start a fresh session per chunk, feeding it only the brief + contracts. |

---

## Operating tips

- **One chunk = one branch or git worktree.** Parallel agents on one working directory will overwrite each other.
- **Ask for raw output, not summaries.** "Show me the test output" catches the case where an agent reports success it didn't achieve.
- **After each phase, ask:** "What did you assume that I didn't tell you?" This surfaces silent decisions early.
- **Never let an agent edit a test to make it pass.** Put it in every brief.
- **Amendments to frozen contracts get their own note**, so in-flight chunks can be told to re-sync.
- **Re-run the full suite after every integration**, not just the affected tests.
