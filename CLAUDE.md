# Project invariants

Read this first, every session. Anything here must survive a context reset.

## Non-negotiables

- Bronze is append-only. Never rewrite or delete raw records.
- The golden eval set is frozen. Never regenerate, edit, or extend it to make a
  score improve. Report the gap instead.
- Never modify a test to make it pass. Stop and report.
- Every LLM call is content-hash cached. No uncached call inside a row loop.
- Every extracted row carries `prompt_version`, `model_id`, `schema_version`.
- Author usernames are hashed at ingestion. Raw usernames never reach the marts.
- Hard LLM spend ceiling enforced in code (`src/llm/budget.py`), not by prompt.
  Every script defaults to sample mode; full runs require an explicit flag.
- Contracts in `docs/contracts/` are authoritative. Amend explicitly with a dated
  note; never diverge silently.
- Done means the task's acceptance command exits 0. Not "looks right".
- One commit per task, task ID in the message.

## Source constraints

### Reddit — RULED OUT at Phase 0 (2026-08-26)

Recorded so the decision isn't relitigated later.

- **Responsible Builder Policy** (Nov 2025) ended self-service OAuth registration.
  Every new client goes through manual review; denial needs no reason and has no
  appeal. The policy's stated purpose includes blocking "unlicensed ML training on
  Reddit content" — an LLM extraction pipeline is what the reviewer screens for.
- **Data API Terms §2.4** lists machine learning as unapproved usage without
  per-user permission. Reddit licenses this commercially (Google, OpenAI), so it is
  actively enforced. Whether *inference* differs from *training* under the clause is
  genuinely unresolved — and unresolved is not good enough for a public repo.
- **Bulk dumps** (Arctic Shift / Academic Torrents, 2005–2023) are the Pushshift
  successor, but Reddit killed Pushshift in 2024 citing the CFAA. Contested
  provenance, and the 2023 cutoff removes the recent-trend story.
- Caveat: `redditinc.com` and `web.archive.org` were unreachable from this
  environment; findings come from secondary sources. Verify before relying on them.

### Chosen source

<!-- Fill after the Phase 0 decision. Record for each source: terms URL, licence,
     rate limits, attribution requirement, deletion/retention obligation, and
     whether LLM processing is permitted. -->

## Source-selection rule

This repo is public and shown to interviewers. Any source used must have terms that
clearly permit LLM processing of its content, and the permission must be citable in
the README. "Probably fine" does not qualify — the licensing note is part of what the
project is demonstrating.
