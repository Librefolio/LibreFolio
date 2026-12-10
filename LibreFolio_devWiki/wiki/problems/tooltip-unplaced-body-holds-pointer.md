---
title: "A tooltip not yet placed sat at (0, 0) and a pointer there held it open"
category: problem
status: resolved
date: 2026-12-04
tags: [frontend, tooltip, e2e, flaky, playwright, raf, release-1.4, project-85]
related: [problems/tooltip-click-pins-over-modal, decisions/standard-button-tap-acts-long-press-names, problems/playwright-probes-ignore-timeout, sources/project85-77-ui-standards-2026-12]
---

# Problem: an unplaced tooltip caught the pointer in the top-left corner

## Symptom

`front-utility tooltip` went red intermittently in train 16 (`tooltip-component.spec.ts:90`): a tooltip opened by a
click stayed open after its 30 s grace, only under load (three workers, hundreds of tests), never alone. Users could
see, on a slow phone or computer, a tooltip flash in the top-left corner before taking its place.

## Root cause

The tooltip body is `position: fixed`, with `top` / `left` from `fixedTop` / `fixedLeft`, which stay `0` until the
first `requestAnimationFrame` (`schedulePositionUpdate`) places it. Until then the body is **visible at (0, 0)**
(320×56 px in the probe). The test waited only for `toBeVisible`, then moved the mouse to (10, 10) to leave: that point
was **inside** the unplaced body. Its `mouseenter` ran `handlePointerEnter` → `clearPendingHide`, cancelling the
30 s timer; when the frame came and moved the body away, the mouse no longer moved, so nothing re-armed the hide.
Under load the frame arrives late, hence the intermittence. A deterministic probe with a frozen clock reproduced it:
unplaced body at (0, 0) → still visible after 31 s; placed first → hidden after 31 s.

An A/B with and without the lot then in review (85 FIX-1c) gave 9/9 both ways: not a regression of the lot, a test
assumption plus a small product defect that predated it.

## Fix (85 FIX-1d, `2ec85632a`)

`Tooltip.svelte` keeps a `placed` state, true at the end of `calculateFixedPosition` (anchored and normal branch), reset
when the tooltip closes by an `$effect` on `visible` — so it holds in the external-target mode used by `pressable` too.
It is published as **`data-placed`**; the component's CSS keeps an unplaced body `visibility: hidden`: still
measurable for the placement, never hit by the pointer. Playwright's `toBeVisible` now waits for the placement by
itself, so no spec changed. Reds first: 4 Vitest cases (click, hover, anchor, external mode) and an E2E describe with a
frozen clock («an unplaced body is out of the pointer's reach»).

## Prevention

- A floating element that is positioned after a frame must be **invisible and unhittable** until positioned, not
  just «visible somewhere».
- A test that «moves the mouse away» to a fixed corner point assumes nothing is there: move it relative to the
  trigger, or wait for the element's own placed signal.
- Residual risk accepted: in a background tab, where no frame comes, the tooltip stays hidden until one does.

## Source files

| Role | Path |
|------|------|
| Tooltip (`placed`, `data-placed`) | `frontend/src/lib/components/ui/feedback/Tooltip.svelte` |
| Vitest | `frontend/src/lib/components/ui/feedback/Tooltip.test.ts` |
| E2E | `frontend/e2e/tooltip-component.spec.ts` |
| Developer manual | `mkdocs_src/docs/developer/frontend/components/core-ui/feedback.md` |
