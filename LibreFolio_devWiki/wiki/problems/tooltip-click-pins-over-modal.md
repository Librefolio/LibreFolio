---
title: "A button inside Tooltip pins its hint for 30 s over the modal it opens"
category: problem
status: resolved
date: 2026-09-24
tags: [frontend, tooltip, modal, ux]
related: [decisions/datatable-tooltip-custom-cell, problems/popover-pointerdown-swallows-click, problems/svelte5-teardown-reads-stale-state-timers]
---

# Problem: A button inside Tooltip pins its hint for 30 s over the modal it opens

## Symptom
The toolbar's "Sync selection" button of the Asset Global lab, wrapped in `Tooltip.svelte` (`interactiveChild`),
opens the sync modal. A click on it would have left its hint floating over the modal.

## Root Cause
`Tooltip.svelte` treats a click on its trigger wrapper as a *pin*: a pinned tooltip stays open while the pointer is
over the trigger or the tooltip, then for `PINNED_LEAVE_GRACE_MS` (30 s). The wrapper listens to `click`, so the
child button's click bubbles up to it and pins the hint.

## Solution
The wrapped buttons stop the click before the wrapper: `onclick={(event) => { event.stopPropagation(); … }}`. The hint
still shows on hover. Applied to the lab's sync, reload and "+" buttons.

A chip's remove button (×) inside a chip-wide tooltip does the same, so removing an asset does not pin the reason.

## Prevention
When wrapping an **action** in `Tooltip`, decide whether a click should pin the hint. For a button that opens a modal
or a menu, it should not: stop propagation in its handler.

Since 85 BTN-0 (1.4) an action button is the standard `Button`, whose name and help come from `pressable` and the
Tooltip's external-target mode: there is no wrapper to pin, and a click closes the name. The `stopPropagation` trick is
needed only for a `Tooltip interactiveChild` wrapper that is still around an action. See
[[decisions/standard-button-tap-acts-long-press-names]].

## Impact
Found while writing the feature (F-3b V1), before any review. No user impact.

## Source files
| Role | Path |
|------|------|
| Tooltip (pin on click) | `frontend/src/lib/components/ui/feedback/Tooltip.svelte` |
| Toolbar buttons | `frontend/src/routes/(app)/assets/+page.svelte` |
| "+" trigger | `frontend/src/lib/features/risk/LabAssetPicker.svelte` |
| Chip remove button | `frontend/src/lib/features/risk/AssetSetRiskPanel.svelte` |
