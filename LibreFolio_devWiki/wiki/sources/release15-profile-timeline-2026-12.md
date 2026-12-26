---
title: "Release 1.5 — the asset profile over time and the coupon calendar"
category: source
source_type: plan
date_ingested: 2026-12-24
original_path: LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/04_profileTimeline/
tags: [assets, profile, history, timeline, coupons, bonds, release-1.5]
related:
  - entities/asset-profile-enrichers
  - entities/coupon-calendar
  - decisions/profile-row-rules-one-datum-per-day
---

# Source: profile timeline and coupons (release 1.5, folder 04)

## Summary

- **«True from» and «Correct»**: a value typed by hand can say since when it is true, and a hand-written row can be corrected in
  place. No schema change: the day was already stored.
- **Versions over time**: a lane per voice on a time axis, in the Classification card; a generic chart component.
- **The coupon calendar** of a bond and of the portfolio, counted at every read.
- **The value of an event created from an income**, proposed as income ÷ quantity at the start of the day × quote base.

## What the code says differently from the plan

The plan keeps the «data as of» list beside the new timeline; the code replaced it with a previous/next switcher.

## Source files

| Role | Path |
|------|------|
| The plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/04_profileTimeline/plan-phase1.5ProfileTimeline.prompt.md` |
| Result | `backend/app/services/assets/profile/store.py`, `backend/app/services/financial_math/coupon_calendar.py` |
| Timeline component | `frontend/src/lib/components/charts/TimelineLanesChart.svelte` |
