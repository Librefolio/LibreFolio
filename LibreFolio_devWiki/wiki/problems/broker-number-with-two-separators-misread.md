---
title: "1,234.56 read as 1.23456: every importer had its own number reader"
category: problem
status: resolved
date: 2026-12-15
tags: [backend, brim, import, parsing, decimal, duplication, release-1.5]
related:
  - concepts/brim-unknown-rows-listed-not-guessed
  - concepts/safe-decimal-pattern
  - features/F-013
  - sources/release15-imports-and-transactions
---

# Problem: a number with both a comma and a dot

## Symptom

In some Trade Republic and Revolut files an amount of a thousand and more was imported a thousand times smaller:
`1,234.56`, or `1.234,56`, became `1.23456`. No warning, because the result is a perfectly good number.

## Root cause

Each plugin had been written with its own small reader, usually «replace the comma with a dot, then drop what is left
over», tried on the few rows of its sample. The one of Trade Republic and the one of Revolut misread one of the two
forms (`e92968afc`, `7db3a201f`); most of the others were private copies, each with a rule of its own. The samples were
short and their amounts small, so no test had a number with both marks.

## Solution

One reader for the importers, `read_decimal()` in `_brim_io.py` (`22fa8ff18`). It separates what is general from what is the
broker's own:

- **With both marks there is no doubt**, whatever the broker: the last one is the decimal mark, the other groups
  thousands.
- **A lone comma is a matter of habit**, so each plugin must say it: `decimal`, `groups`, `unreadable`,
  `decimal_up_to_two` or `groups_before_three`. The argument has no default. `unreadable` is for a format never seen
  with a comma: the row is listed instead of guessed ([[concepts/brim-unknown-rows-listed-not-guessed]]).
- A lone dot groups thousands only for the plugins that say so (`dot_groups`).

The same was done for dates (`read_date`, `read_datetime`, `read_iso_date`), for the sign of a cash row
(`cash_sign_fits`) and for a charge already inside an amount (`cash_without_charge`).

## Prevention

- A new plugin never parses a number with `Decimal(text.replace(…))`.
- Test every importer with an amount above a thousand, in the broker's own notation.

## Source files

| Role | Path |
|------|------|
| Shared readers | `backend/app/services/brim_providers/_brim_io.py` |
| Rules for plugin authors | `.claude/skills/brim-plugin/SKILL.md` |
| Trade Republic | `backend/app/services/brim_providers/broker_traderepublic/plugin.py` |
| Revolut | `backend/app/services/brim_providers/broker_revolut/plugin.py` |
