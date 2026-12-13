---
title: "D-UTC: timestamp columns are `UtcDateTime` — aware UTC in Python, the same offset-less text on disk, a naive datetime refused on write"
category: decision
status: resolved
date: 2026-11-10
tags: [backend, db, sqlite, sqlmodel, datetime, utc, timezone, release-1.4, lane-58]
related:
  - problems/equal-closes-read-back-alike-through-realdecimal
  - problems/utc-today-vs-user-calendar
  - decisions/scheduler-converts-at-decision
  - entities/db-models
  - sources/project70-80-risk-allocation-mechanical-1-4
---

# Decision: `UtcDateTime` columns, naive datetimes refused

## Context

In 1.3 the timestamp fields of `backend/app/db/models.py` declared `sa_type=DateTime`, a plain column. The code wrote
aware values (`utcnow()` = `datetime.now(UTC)`); SQLite stored them as text without an offset (the UTC clock) and read
them back **naive**. Every reader that compared a stored timestamp with `utcnow()` had to remember `ensure_utc()`: 17
call sites in 10 files (tokens, admin bootstrap, email, the donation popup, links), plus one `replace(tzinfo=None)` in
the instance backup. A forgotten call raises `TypeError` (naive vs aware) only at run time, only on the path that runs
it. SQL comparisons such as `AccountToken.expires_at > now` worked because the bind dropped the offset. A comment in
`models.py` deferred the fix to 1.4 as «D-UTC».

## Options Considered

1. **A — a column type of our own** (`TypeDecorator`, like `RealDecimal`): accepts only aware values, converts them to
   UTC and stores the same text as today; reads back aware UTC. No data migration.
2. **B — do nothing**, drop the «D-UTC» note; `ensure_utc` stays the contract.
3. **C — SQLModel's own `UTCDateTime`** (SQLModel ≥ 0.0.48 maps a bare `datetime` to it): refuses naive and reads aware,
   but **stores the offset** — the on-disk format changes, so every database, backup and restore needs a migration.
   Rejected.

A sub-choice of A: a naive value on write — assume UTC, or refuse?

## Decision

A, refusing naive values (developer, 10/11/2026; lane 58, lot 11, `838774000`):

- `UtcDateTime` (`backend/app/db/utc_datetime.py`): `process_bind_param` raises `ValueError` on a naive datetime («its
  zone is unknown»), `TypeError` on a non-datetime, and stores `value.astimezone(UTC).replace(tzinfo=None)`;
  `process_result_value` returns the stored clock with `tzinfo=UTC` (and converts a value another dialect returns aware).
- Refuse rather than assume: a naive datetime has no zone, so it is not known to be UTC; the writer must say what it
  meant (`utcnow()`, or `.replace(tzinfo=UTC)` when it knows). Assuming UTC would hide the very defect D-UTC closes.
- **No migration**: the text on disk is byte-for-byte the plain column's, so old databases, backups and restores read
  as they are. The release's migration file is untouched.
- A model field declares `sa_type=UtcDateTime` explicitly, so SQLModel's own type is not picked up.
- A guard test fails when a timestamp field of the models is not `UtcDateTime`.

## Consequences

- 42 fields of `models.py` declare `sa_type=UtcDateTime` today (39 when the lot was cut; later lots added more).
- Test fixtures that wrote naive datetimes were made aware (11 files, `176dd98af`).
- `ensure_utc()` is still called in the app (it is idempotent, so harmless): the lot did not remove the calls. A
  reader of a model field no longer needs it; a datetime from elsewhere (a request, a file) still may.
- Raw SQL that writes text by hand (post-migration scripts) does not pass through the type and stays as it was.
- The backend database rules and the developer's Database Schema page carry the «Timestamps» rule.

## Links
- [[problems/equal-closes-read-back-alike-through-realdecimal]] — `RealDecimal`, the other `TypeDecorator` of the models (`backend/app/db/real_decimal.py`), the same pattern.
- [[problems/utc-today-vs-user-calendar]] — a different UTC trap (the calendar day), not this one.
- Commits: `838774000` (type), `40c46d6cc` (storage, refusal and field guard tests), `176dd98af` (fixtures); merged with
  `f28f63864`.
- Source: `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/58_backendFixes/notes/ANALISI-D-UTC-FB-24.md`,
  `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/58_backendFixes/plan-phase02BackendFixes.prompt.md` (lot 11).

## Source files

| Role | Path |
|------|------|
| The column type | `backend/app/db/utc_datetime.py` |
| The fields | `backend/app/db/models.py` |
| `ensure_utc` and the datetime helpers | `backend/app/utils/datetime_utils.py` |
| The type's tests | `backend/test_scripts/test_utilities/test_datetime_utils.py` |
