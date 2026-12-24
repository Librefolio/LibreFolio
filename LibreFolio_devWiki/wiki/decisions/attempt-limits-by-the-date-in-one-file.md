---
title: "Attempt limits count by the date, in one file every process shares"
category: decision
status: resolved
date: 2026-12-23
tags: [security, auth, email, rate-limit, sqlite, multi-worker, release-1.5]
related:
  - domains/auth
  - domains/email
  - entities/instance-key
  - problems/ttl-stopped-while-the-machine-slept
---

# Decision: attempt limits by the date, in one file

## Context

The limits on failed sign-ins and on emails were sliding windows in the memory of each process
(`utils/runtime/rate_window.py`), on the monotonic clock. Three things followed:

- with several uvicorn workers, each had its own count, so the real limit was multiplied;
- a restart forgot everything, so an attacker only had to wait for one, or cause one;
- the monotonic clock stops while a machine is suspended, so a fifteen-minute wait lasted as long as the machine was awake.

## Decision

The developer's rule: a wait is **real time**. Nobody tries again before the clock says it is over, also when the server
was off meanwhile.

- **One small SQLite file**, `attempt_limits.sqlite3`, in the data directory. Not a table of the release's schema: it is in
  no backup, a restore does not touch it, and nothing is lost by deleting it.
- **`StoredWindowLimiter` is a `SlidingWindowLimiter`** whose hits live there. The rule (when a hit leaves the window, how
  long a refused key waits) stays in `rate_window.py`, never repeated.
- **No email or address in clear.** The key of a row is an HMAC under a key derived from the instance key
  ([[entities/instance-key]]). A plain hash would not do: every IPv4 address can be tried.
- **One decision, one transaction** (`one_decision`): a look at several limits and the count that follows are atomic across
  threads and processes.
- **A file that cannot be used locks nobody out.** Counting goes on in memory, with one warning, and the file is tried
  again every 60 seconds. A damaged file is replaced.
- **A clock set back does not lock anybody out for a day.** A hit dated in the future takes the date of the first call that
  finds it, and the correction is written on a refusal too, because a refused key gets nothing but refusals.

### The attempt counts before the password is checked

The sign-in limit used to look, check the password, then count the failure. bcrypt takes long enough that many requests
sent together all looked before any had counted, so all were checked. Now the attempt takes its place first and gives it
back when the password is right (`check_password`, `take_back`): of any number sent together, no more than the limit are
checked. A refused attempt is not counted, so knocking does not push the unlock away.

The general form: **a limit that counts after the work it protects does not limit parallel requests.**

| Limit | Where the count lives |
|---|---|
| Failed sign-ins: 10 in 15 minutes per identifier from one address, 50 per address | the file |
| Emails: the instance's hourly budget, per address, per identifier, per mailbox | the file |
| Refused credentials of the hosting panel (20 in 10 minutes per address), provider probes, the personal data export | process memory |

## Options rejected

- **Writing only the lock-out**: nine failures and a restart would give ten more tries, and it saves almost nothing. Counting an
  attempt costs a fraction of a millisecond, against more than 200 ms of the password check (measured on a prototype).
- **Waiting for the disk at each attempt**: a power cut may lose the last hits, and that is accepted.
- **Keeping the monotonic clock**: right for pacing calls to a source, which still use it (`utils/runtime/pacing.py`), wrong
  for a wait promised to a person.

## Consequences

- Restarting LibreFolio no longer unlocks an account: the wait is over when its time is.
- The commands of `dev.py` that send email now share the hourly count with the server.
- Several processes that turn a new file to WAL together get «database is locked» at once, whatever the timeout: the file is
  opened behind a lock file of its own, one process at a time.

## Links

- Source: [[sources/instance-space-backup-and-panel-1-5]]
- Commits: `36214597f`, `b0633b539`, `fb9235e97`, `191d02552`, `3823d0838`

## Source files

| Role | Path |
|------|------|
| The file and the stored limiter | `backend/app/services/platform/attempt_store.py` |
| The rule of the window | `backend/app/utils/runtime/rate_window.py` |
| Sign-in limit | `backend/app/services/accounts/login_throttle.py`, `backend/app/api/v1/auth.py` |
| Email limits | `backend/app/services/email/delivery.py`, `backend/app/services/email/flows.py`, `backend/app/services/email/verification.py`, `backend/app/services/accounts/email_change.py` |
| Tests | `backend/test_scripts/test_services/test_attempt_store.py`, `backend/test_scripts/test_services/test_login_throttle.py`, `backend/test_scripts/test_api/test_login_throttle_api.py` |
| Developer guide | `mkdocs_src/docs/developer/architecture/security/passwords.md`, `mkdocs_src/docs/developer/backend/email/limits.md` |
