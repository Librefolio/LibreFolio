---
title: "Directa: «Rit.provento etf» (a withholding) was imported as a positive dividend — substring type maps depend on their order"
category: problem
status: resolved
date: 2026-11-21
tags: [backend, brim, import, directa, tax, dividend, type-mapping, release-1.4, project-66]
related:
  - decisions/brim-tax-refund-is-interest
  - decisions/linked-charges-child-to-parent
  - concepts/brim-unknown-rows-listed-not-guessed
  - features/F-013
  - sources/release14-broker-imports
---

# Problem: a withholding read as the income it withholds from

## Symptom

In a Directa file, the row «Rit.provento etf» — the withholding tax on an ETF income — was imported as a **DIVIDEND
with a positive amount**. The income was overstated by the
withholding's amount, and the tax was missing. Found while project 66 linked Directa's charges to their parents
(lot P3, 21/11/2026).

## Root Cause

Directa's plugin maps the free-text label to a type by **substring**, trying the keys in their insertion order. The
key `"provento"` (income → DIVIDEND) came before the key `"rit."` (withholding → TAX), so «Rit.provento etf» matched
`provento` first. A comment in the map already said the withholding keys «must be before cedola/provento»; the order
in the code did not follow it, and no test pinned a «Rit.» label with an income word inside it.

## Solution

Plugin 1.2.0 (`ddb9eae59`, 21/11/2026): `"rit."` is tried **before** `"provento"`, so **every «Rit.…» label is a
TAX** with a negative amount, also labels never seen («Rit. dividendi», «Rit. coupon certif.»). A test guards it both
ways: invented «Rit.…» labels are TAX; «Provento etf», «Dividendi», «Coupon certif.» stay positive DIVIDENDs. The same
lot links each «Rit.…» without an order reference to the one DIVIDEND or INTEREST of the same day and ISIN (linking is
the subject of [[decisions/linked-charges-child-to-parent]]).

The developer chose not to add a repair mechanism in the wizard: the CHANGELOG (⚠️ Breaking changes) asks anyone who
imported such rows to delete those dividends once and import the file again; the type changed, so the reimport does
not see them as duplicates.

## Prevention

- A substring type map is **order-dependent**: put the longer or more specific keys first and say why in a comment
  next to the map (XTB's `TYPE_MAPPINGS` does the same: «free funds interests tax» before «interest»).
- Pin the trap with a test: a label that contains the key of another type.
- A sign that contradicts the type is a signal: since 1.4 the newer plugins read the sign and list a mismatch instead
  of forcing it ([[concepts/brim-unknown-rows-listed-not-guessed]]).

## Impact

Directa is one of the importers built on real exports (no label). Any user with ETF income had overstated income and
missing tax until 1.4.

## Source files

| Role | Path |
|------|------|
| Plugin (type map, `_link_charges`) | `backend/app/services/brim_providers/broker_directa/plugin.py` |
| Tests | `backend/test_scripts/test_external/test_brim_directa.py` |
| Journal (not checked) | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/66_feeLinking/plan-phase02FeeLinking.prompt.md` (P3) |
