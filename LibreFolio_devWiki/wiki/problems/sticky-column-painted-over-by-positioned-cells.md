---
title: "A sticky first column painted over by the cells that scroll under it: later `position: relative` cells win without a z-index; a focused cell hides under the strip"
category: problem
status: resolved
date: 2026-12-04
tags: [frontend, css, sticky, z-index, stacking, table, matrix, allocation, keyboard, release-1.4]
related:
  - decisions/allocation-tab-layout-and-pointing
  - problems/bulk-modal-sticky-z-index
  - sources/project70-80-risk-allocation-mechanical-1-4
---

# Problem: the matrix's sticky class column showed the cells through it

## Symptom

In the Allocation tab's Class × Area and Class × Sector matrix, scrolled sideways, the class column did not stay whole:
the cells scrolling under it showed through (a share such as «16.9% ·» printed over «Stocks»). It looked like a matter
of the gaps of `border-spacing-1`; measured in the browser, hundreds of sampled points inside the column belonged to
other cells, at rest and much more when scrolled.

## Root Cause

Two causes, the second the larger one:

1. `border-spacing` leaves gaps between cells, and the sticky cell does not cover them.
2. The cells' buttons are `position: relative`. Positioned elements with `z-index: auto` paint in document order, after
   the non-positioned content; a cell that comes **later** in the document is painted **over** the sticky cell of an
   earlier column unless the sticky cell has a z-index of its own. `sticky` alone does not lift an element above its
   positioned siblings.

A follow-up (05/12) found a keyboard trap: a cell reached with Tab scrolled into view **under** the strip, because the
browser's scroll-into-view knew nothing of the sticky column.

## Solution

- `border-spacing-0` with padding inside the cells (the first column moves by 1–6 px at rest); the class column `z-1`
  and opaque (`bg-lf-card`); its right border visible only while the matrix is scrolled (the scroller publishes
  `data-scrolled`) — `7ef963b8f`.
- The scroller sets `scroll-padding-left` to the measured width of the class column (`bind:offsetWidth` on its header),
  so a focused cell stops beside the strip, not under it — `f6ebda13e`.
- Component tests on the scrolled state and the return to rest; a test that the scroll padding follows the column's
  width.

## Prevention

- A sticky column or header over cells that contain positioned elements needs an explicit `z-index` and an opaque
  background; check it with a wide table actually scrolled, not with seed data that fit (the mock data had two columns and
  never scrolled — the lane widened the answer in the browser to see it).
- A sticky edge also needs `scroll-padding` on its scroller, or keyboard focus lands under it.

## Impact

Visual only; caught in the developer's testlist of 04/12/2026 (project 86 follow-up, ALLOC-1).

## Source files

| Role | Path |
|------|------|
| The matrix | `frontend/src/lib/features/allocation/AllocationMatrix.svelte` |
| Its tests | `frontend/src/lib/features/allocation/AllocationMatrix.test.ts` |
