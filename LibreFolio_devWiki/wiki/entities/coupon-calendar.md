---
title: "Coupon calendar — a bond's payments, counted from its profile at every read"
category: entity
type: service
updated: 2026-12-24
tags: [bonds, coupons, asset-profile, dashboard, income, financial-math, release-1.5]
related:
  - entities/asset-profile-enrichers
  - decisions/profile-row-rules-one-datum-per-day
  - decisions/financial-math-one-home
  - features/F-116
  - features/F-054
  - sources/release15-profile-timeline-2026-12
---

# Coupon calendar

## Role

Says when a bond pays, how much, and which payments its holder has already collected. It is shown in two places: the Profile
tab of a bond, and a card of the portfolio's Overview (all the bonds of the scope, by bond and by month). **Nothing is
stored**: the calendar is counted at every read from the asset's profile ([[entities/asset-profile-enrichers]]), so a
corrected maturity or rate moves every payment at once.

## Key interfaces

- `coupon_calendar()` in `financial_math/coupon_calendar.py`: a pure function, from a `CouponRule` to payments. The two days
  it needs, today and the last day of the page's period, are passed in; it never reads the clock.
- `POST /assets/coupons/query`: the calendars of a list of assets, with a number of queries that does not grow with the list.
- `include_coupon_calendar` in the portfolio report: the holder's side, from the transactions the report already read, with no
  second engine run.

## Design notes

**Dates**

- They are counted **backwards from the maturity**, each anchored to it, so a chain of month ends does not slide (30 April
  → 31 October → 30 April). A bond that pays on the same day number instead can be up to 3 days off: the profile cannot say so.
- They stop at the interest start date. Without it, the future still needs none; the past stops at the first day held, never
  invented further back.

**Amounts: nothing is guessed**

- A fixed coupon has an amount. A floating, inflation-linked or structured one has it only when a value was recorded inside its
  period; otherwise the row is a date only. The same holds when the profile does not name the type.
- A step-up coupon takes the rate of the step holding the **day before** payment, its last day of accrual.
- A missing voice leaves the amount empty, and the calendar names it.

**The holder's side**

- The quantity is the one held at the **start** of the payment day: on the maturity day the redemption brings it to zero, and
  the last coupon would read as nothing.
- An income finds its payment through the linked event when there is one, else by date, from 3 days before to 15 days after.
- Three states: collected, past with no income found, expected. A past payment not found is said as such, not counted.
- An amount «for you» exists only for a bond quoted per 100; a redemption is a line apart from the coupon.
- An income is converted at the rate of its day, an expected amount at the rate of the period's last day.

The same «quantity at the start of the day» gives the value proposed when an event is created from an income
(income ÷ quantity × quote base), computed in the frontend as a declared exception
([[concepts/backend-only-calculations]]).

Source: [[sources/release15-profile-timeline-2026-12]].

## Source files

| Role | Path |
|------|------|
| The calculation | `backend/app/services/financial_math/coupon_calendar.py` |
| From the profile to the rule | `backend/app/services/assets/coupons.py` |
| The portfolio's section | `backend/app/services/portfolio/coupon_calendar.py`, `backend/app/schemas/portfolio/coupon_calendar.py` |
| Endpoint | `backend/app/api/v1/assets/coupons.py` |
| Shared calendar and portfolio card | `frontend/src/lib/features/coupon-calendar/CouponCalendar.svelte`, `frontend/src/lib/features/coupon-calendar/PortfolioCouponsCard.svelte` |
| In the Profile tab | `frontend/src/lib/features/assets/profile/ProfileCoupons.svelte` |
| Value proposed for an event | `frontend/src/lib/features/transactions/events/eventValue.ts` |
| Tests | `backend/test_scripts/test_services/test_financial_math/test_coupon_calendar.py`, `backend/test_scripts/test_services/test_financial_math/test_coupon_holder.py` |
| User guide of the profile (names the coupon fields; the calendar is not described yet) | `mkdocs_src/docs/user/assets/detail/profile/index.en.md` |
