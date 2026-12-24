---
title: "Release 1.5: response fields without a reader, and the defects round"
category: source
source_type: plan
date_ingested: 2026-12-24
original_path: LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/11_contractFields/plan-phase1.5ContractFields.prompt.md
tags: [api, contract, defects, decimal, duplication, release-1.5]
related:
  - sources/release15-imports-and-transactions
  - decisions/unread-contract-fields-leave-the-response
  - decisions/numbers-limited-by-significant-digits
---

# Release 1.5 — contract fields and defects

Two plan folders of the release in preparation. The first went through every field of the API's answers looking for
its reader; the second collected defects found while the code was being split, many of them born from a **second copy**
of a rule.

## What came out

- [[decisions/unread-contract-fields-leave-the-response]], with the trap
  [[problems/excluded-required-field-model-cannot-reread-itself]].
- [[decisions/numbers-limited-by-significant-digits]] and [[concepts/compact-numbers-in-tables-full-in-copy]], both from
  one refused fee of a crypto exchange.

## Defects born from a copy

| What went wrong | The copy | Its one home today |
|---|---|---|
| A crafted `returnTo` could leave the site: `/`, a tab, `/host` passed the check, and the browser drops the tab | two hand-written checks beside the good one | `safeInternalPath()` |
| «n days later» lost a day where the clock changes | local date arithmetic with milliseconds | `addDays()` on calendar dates |
| An annual rate with more than two decimals was rounded at every save | the percent conversion of the schedule form | `percentToFraction()` |
| A switch set to `on` was off for some variables and on for others | one reading per variable | `switch_on()`: `1`, `true`, `on`, `yes` |
| The browser offered event types that nothing else accepted | a table of its own | the server's `EVENT_TYPE_METADATA` |

`switch_on` is a breaking change: `LIBREFOLIO_TEST_MODE=on` used to mean *off*.

## Source files

| Role | Path |
|------|------|
| Internal paths | `frontend/src/lib/utils/internalPath.ts` |
| Calendar dates | `frontend/src/lib/utils/dateOnly.ts` |
| Switches | `backend/app/utils/switch.py` |
| Event types | `backend/app/schemas/transactions/type_metadata.py` |
| Journal: contract fields | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/11_contractFields/plan-phase1.5ContractFields.prompt.md` |
| Journal: defects | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/27_defects/DF-analisi.md` |
| Journal: duplicated rules | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/27_defects/DF-elenco-doppioni.md` |
| Journal: decimals | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/27_defects/DF-decimali-analisi.md` |
| Journal: numbers in tables | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/27_defects/plan-phase1.5DF8h-tableNumbers.prompt.md` |
