/**
 * dropdownPosition.ts — the "fixed dropdown" of the toolbars: a panel `position:fixed` under its trigger, out of any
 * `overflow-hidden` card.
 *
 * PageToolbar's own card wrapper has `overflow-hidden` (rounded-corner clipping) — any hand-rolled dropdown panel
 * positioned `absolute` inside it gets visually clipped the moment it would overflow the card's bounds (Round 14 bug
 * report: assetsList's "Tutti i tipi" panel). So these panels are `fixed`, placed from the trigger's box.
 *
 * The placement itself is the engine's (`anchoredPlacement.ts`, FS-B12): `FIXED_DROPDOWN` is this dropdown's set of
 * parameters — 4 px under the trigger, 8 px from the viewport's edges, above when it does not fit below, and inside the
 * viewport on both axes. A component places its panel with
 * `placeAgainst(trigger, panel, FIXED_DROPDOWN, UNMEASURED_PANEL)` and follows the page with `followViewport`
 * (`anchoredPanel.ts`), on a `class="fixed z-50 ..."` panel (not `absolute`).
 */
import type {PlacementOptions, Size} from './anchoredPlacement';
import {placeAgainst} from './anchoredPanel';

export interface DropdownPosition {
    left: number;
    top: number;
}

/** Minimum gap kept between the dropdown panel and the viewport edges. */
export const DROPDOWN_VIEWPORT_MARGIN = 8;
/** Gap between the trigger and the panel (below it, or above when flipped). */
export const DROPDOWN_TRIGGER_GAP = 4;

/** The fixed toolbar dropdown's parameters for the placement engine. */
export const FIXED_DROPDOWN: PlacementOptions = {side: 'bottom', flip: 'fit', gap: DROPDOWN_TRIGGER_GAP, margin: DROPDOWN_VIEWPORT_MARGIN, clampMain: true};

/** The size assumed before the panel is rendered: 224 px wide (`w-56`), no height, so it never flips yet. */
export const UNMEASURED_PANEL: Size = {width: 224, height: 0};

export function clamp(value: number, min: number, max: number): number {
    return Math.min(Math.max(value, min), max);
}

/**
 * The fixed dropdown's `{left, top}` under (or over) `triggerEl`. Kept as a wrapper of the engine for the Asset list's
 * type filter (`routes/(app)/assets/+page.svelte`) until that page moves to `CheckMenu` (FS-D4).
 *
 * @param horizontalAlign 'start' aligns the panel's left edge with the trigger's left edge;
 *   'end' aligns the panel's right edge with the trigger's right edge.
 */
export function getFixedDropdownPosition(triggerEl: HTMLElement | null, panelEl: HTMLElement | null, horizontalAlign: 'start' | 'end'): DropdownPosition {
    if (!triggerEl) return {left: DROPDOWN_VIEWPORT_MARGIN, top: DROPDOWN_VIEWPORT_MARGIN};
    const {left, top} = placeAgainst(triggerEl, panelEl, {...FIXED_DROPDOWN, align: horizontalAlign}, UNMEASURED_PANEL);
    return {left, top};
}
