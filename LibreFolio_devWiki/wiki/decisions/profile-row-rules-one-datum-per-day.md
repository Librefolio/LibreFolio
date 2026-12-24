---
title: "Profile history: a row only for a change, one datum per day per source, freshness from the last confirmation"
category: decision
status: resolved
date: 2026-12-02
tags: [assets, profile, enrichers, history, store, freshness, release-1.4]
related:
  - entities/asset-profile-enrichers
  - decisions/profile-replaces-classification-params
  - decisions/enricher-reads-realign-sync-and-join
  - sources/projects-68-82-87-62-65-asset-profile-2026-12
---

# Decision: what makes a row in the profile history

## Summary

`asset_profile_updates` is a history: a row is inserted, overwritten only by its own source on the same day (rule 2),
and deleted only to «Forget» it. Three rules decide when a read writes a row, and a fourth tells whether «now» is still fresh:

1. **Only a change makes a row** (plan 68, round 22). A value is written only when its stored form differs from the
   voice's value now, whoever wrote either. A hand correction therefore holds until the next read that gives a
   different value, as for prices.
2. **One datum per day for a source** (project 87, B8, developer, 02/12/2026, `89ccc79e7`). If the voice's last row
   was written by the same source on the same day, the new value **overwrites that row** (value, `source_date`, a new
   `created_at`; `read_on` stays) instead of adding one.
3. **A hand row is never overwritten.** `user` and `legacy` are not sources (`_NOT_A_SOURCE`): two edits by hand stay
   two rows, and another source always adds its own row.
4. **Freshness comes from the last confirmation, not from the row** (68 D1d, developer, 18/11/2026, `0d3dd84b6`).
   A volatile voice (fund size, market cap, gross and net yield, modified duration, accrued interest) is
   «Confirmed on …, not up to date» when no source confirmed it for more than **30 days**.

*2026-12-24 (release 1.5) — two rules for a row by hand:*

- **«True from»** (`since`, never in the future). A value typed by hand can say since when it is true. It is compared with the
  value in force **on that day**, not with «now», and a past day puts the row inside the history without moving «now». No
  schema change: `read_on` already meant this.
- **«Correct»** (`PATCH /assets/profile`). A hand-written row is corrected in place; a row of a source never is: the correction
  is a row by hand beside it. The page sends back the read it showed, and gets a 409 if the row changed since.

A row by hand and a row of a source weigh the same: on the same day the last written holds, on different days both stay.

## Context

- Rule 1 alone made the history quiet, but **hid confirmations**: a weekly read that gives the same value writes no
  row, so the row's day says when the value changed, not when it was last seen. A fund size read in March and
  confirmed every week since would look four months old.
- Two reads on the same day (Realign twice, a sync soon after a save) with a slightly different value made two
  versions of one day. The Classification «data as of» chooser then listed the same source date twice.

## Options considered

- **Freshness from the row's `read_on`.** Rejected: wrong by construction under rule 1.
- **Write a row on every read to record the confirmation.** Rejected: it breaks rule 1 and fills the history with
  copies.
- **Keep the confirmation in the enrichers' `state`** (chosen). `state[source]["confirmed"][voice]` is the moment of
  the last read of that source that gave the voice, kept across failed and partial reads (`bindings.update_state`).
  `freshness.py` reads it for the source that wrote «now», never earlier than the row's own `read_on`. A value by
  hand, or a state written before D1d, falls back to `read_on`.
- **For the same day:** «day» is the **source's date** when both the row and the write have one («data as of»),
  otherwise the day of the read (`_same_day` in `store.py`). Only the last row can be overwritten.
- **The window:** the developer asked for «1 or 2 months, they are slow data»; `STALE_AFTER_DAYS = 30`.

## Decision

- The store compares and writes under SQLite's write lock (`begin_writes`): two equal reads arriving together make
  one row, and «now» is read again under the lock.
- «Use the source's value» (`{"from": code}` in a profile write, `force_source`) writes a row in the source's name
  even with the same value, unless «now» is already that value from that source.
- Nothing is written by the freshness check. The profile read (`confirmed_on`, `stale` on the step holding «now»),
  the Risk tab's rates scenario (`duration_confirmed_on`, `duration_stale`) and AI Export's `asset.profile`
  (`freshness` table) receive the signal and decide what to show.
- No data fix for the duplicate days written before B8: they stay (the developer, 02/12).

## Consequences

- The history reads as «what changed and when», and the UI can still say how old a figure is.
- The «Latest changes» panel leaves out the source rows of volatile voices, except those that replace a hand value
  (`_shown_in_panel`): a fund size moving every week is not a «change» to look at.
- The overwrite of rule 2 must set a new `created_at`: the portfolio report and engine key their caches on
  `rows_fingerprint` (count, sum of ids, latest `created_at` of the country and sector rows), and an overwrite changes
  neither the count nor the ids.
- ~~Showing every version on a time axis (a Gantt of the profile) is in `TODO_FUTURI.md` for 1.5.~~ *Built in 1.5:* «Versions
  over time» in the Classification card, on a generic lanes chart ([[entities/asset-profile-enrichers]]).

## Source files

| Role | Path |
|------|------|
| The store and its rules (`write_values`, `_same_day`) | `backend/app/services/assets/profile/store.py` |
| Freshness (`STALE_AFTER_DAYS`, `VOLATILE_VOICES`) | `backend/app/services/assets/profile/freshness.py` |
| Volatile voices | `backend/app/services/assets/profile/catalogue.py` |
| The `confirmed` field of `state` | `backend/app/services/enrichers/bindings.py` |
| The portfolio cache key on profile rows | `backend/app/services/portfolio/report.py` |
| The «data as of» chooser (`compositionDays`) | `frontend/src/lib/features/assets/profile/profileTabState.ts` |
| Project 87 plan (B8) | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/87_assetProfileUx/plan-phase02AssetProfileUx.prompt.md` |
| «True from» and «Correct» (1.5) | `frontend/src/lib/features/assets/profile/ProfileCorrectModal.svelte`, `backend/test_scripts/test_services/test_asset_profile_since.py` |
