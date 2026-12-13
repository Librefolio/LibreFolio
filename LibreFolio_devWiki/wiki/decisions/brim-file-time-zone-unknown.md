---
title: "BRIM dates: the day the broker writes; a time zone the file does not name is never guessed"
category: decision
status: resolved
date: 2026-12-01
tags: [backend, brim, import, dates, time-zone, operation-date, revolut, deblock, trade-republic, xtb, release-1.4]
related:
  - concepts/brim-unknown-rows-listed-not-guessed
  - decisions/broker-new-export-same-plugin
  - features/F-013
  - sources/release14-broker-imports
---

# Decision: the day as written, and the zone never guessed

## Context

Rule 9 of the `brim-plugin` skill records every transaction on its **operation date**. A date with a time raises a
second question: in which time zone is that day? An evening trade in UTC falls on the next day in Italy, a night
trade in local time on the previous day in UTC. Four importers of release 1.4 met the question in four shapes:

| Importer | What the file gives | Choice |
|---|---|---|
| Trade Republic «Transaction export» (lane 73, D1, 11/11/2026) | `datetime` in UTC (`…Z`) and `date`, the platform's local day | `date`: it is the operation day the broker states. Portfolio Performance uses the UTC instant, openfolio the `date` column; an evening booking would move to the next day with the UTC instant |
| XTB History report (lane 83, 24/11/2026) | `Time` in UTC, with milliseconds | The day as written: «it is the broker's data, and we transcribe it», even when a late evening in Poland falls on the previous UTC day |
| Revolut X (lane 82 RX, 01/12/2026, #90) | `22 Nov 2026, 01:12:50`, in the user's local zone, **zone not named** (the REST API uses UTC, the CSV local time) | The day written, never converted; rows within **two hours of midnight** listed in an `info` note (`revolut_local_time`) |
| Deblock (lane 82 DB, 01/12/2026) | a UTC timestamp and a `Timezone` column naming the zone of the export | The timestamp's day **in that zone**; a blank or unknown zone makes the row `unreadable` |

## Options Considered (Revolut X, the hard case)

1. **Assume a zone** (UTC, or the server's, or the user's settings). A wrong guess silently moves rows to another day
   and nobody sees it.
2. **Ask the user for the zone** in the wizard. No plugin setting existed for it, and the answer is only needed for a
   handful of rows.
3. **Keep the day written and list the rows a zone could move** — chosen.

## Decision

- **The day the file writes is the day recorded.** No plugin converts a date between zones on its own initiative.
- **A zone the file names is applied** (Deblock's `Timezone`, a real IANA name, via `zoneinfo`). A zone the file
  should name but does not, or names in a way the plugin cannot read, makes the row unreadable — never UTC by default
  (a test-found defect: «a blank zone read as UTC», fixed before delivery).
- **A zone the file does not name is not guessed.** The rows whose day another zone could change are shown to the
  user: Revolut X lists rows with an hour `< 2` or `>= 22` (`_NEAR_MIDNIGHT_HOURS = 2`, which covers UTC±2, France and
  Italy also in summer). The width is the lane's choice, open to review.
- A row dated after the server's today is not booked yet (rule 9): Trade Republic leaves it out with an info note,
  Deblock (monthly export, no status column) lists it as unreadable.

## Consequences

- The notes are `info`, not warnings: nothing is wrong, the user only checks a few rows. They are in four languages
  (`importWizard.brimNotice.revolut_local_time`).
- A future importer with a naive local time copies the Revolut X pattern; one with a zone column copies Deblock's.
- Related but separate: the backend's own UTC storage of timestamps (D-UTC, lane 58) does not touch BRIM dates, which
  are calendar days.

## Source files

| Role | Path |
|------|------|
| Revolut (`_NEAR_MIDNIGHT_HOURS`, day-first parser) | `backend/app/services/brim_providers/broker_revolut/plugin.py` |
| Deblock (zone column) | `backend/app/services/brim_providers/broker_deblock/plugin.py` |
| Trade Republic (`date` column) | `backend/app/services/brim_providers/broker_traderepublic/_transactions_export.py` |
| XTB workbook reader (`Time`) | `backend/app/services/brim_providers/broker_xtb/_workbook.py` |
| Tests | `backend/test_scripts/test_external/test_brim_revolut.py`, `backend/test_scripts/test_external/test_brim_deblock.py` |
| Revolut X synthetic sample | `backend/app/services/brim_providers/broker_revolut/sample_reports/revolut-x-account-statement.csv` |
| Journal (not checked) | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/73_tradeRepublic/analisi-TR.md` («D1 Data») |
