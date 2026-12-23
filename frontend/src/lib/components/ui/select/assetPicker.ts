/**
 * The pure half of `AssetPickerPanel`: the picker of **portfolio assets** (not of image files, which
 * `ui/media/AssetPickerModal.svelte` picks).
 *
 * The filter, search and "select visible" rules came here from the Asset Global lab
 * (`risk/assetSetSelection.ts`) with the panel, unchanged. The search and order rules of
 * `AssetSelect` live here too, so that a select and a panel listing the same assets cannot disagree
 * on what a query finds or on what comes first. Nothing here imports from `features/risk/`: a
 * verdict is described by its shape, which the risk engine's worded verdicts already have.
 */

import {anchoredPlacement} from '$lib/utils/layout/anchoredPlacement';

/** An asset as the panel reads it. Everything but the identity is optional, so the store's `AssetInfo` and a page's own rows both fit. */
export interface PickerAsset {
    id: number;
    display_name: string;
    currency: string;
    icon_url?: string | null;
    asset_type?: string | null;
    active?: boolean;
    is_benchmark?: boolean;
    /** What the asset list says of who holds it now (`held_by_me`, `held_by_others`): the single mode groups by it, after the benchmarks. A caller that does not know leaves both out. */
    held_by_me?: boolean;
    held_by_others?: boolean;
    identifier_isin?: string | null;
    identifier_ticker?: string | null;
    identifier_other?: readonly string[] | null;
}

/** Whether an asset may be chosen, and why not: the risk engine's worded verdict, by shape. */
export interface PickerVerdict {
    level: 'eligible' | 'warning' | 'ineligible';
    codes: readonly string[];
    texts: readonly string[];
}

/** A titled group of the list. An asset joins the first section whose `match` accepts it. */
export interface PickerSection {
    key: string;
    label: string;
    match: (asset: PickerAsset) => boolean;
}

/** The Assets list's usage panels: yours, other users', watched. */
export type AssetScope = 'own' | 'others' | 'analysis';

// The list page's usage panels, copied: a +page.svelte cannot be imported. `AssetPickerPanel.rows.test.ts`
// keeps this function identical to `assetScope` in `routes/(app)/assets/+page.svelte` (as `assetBrowse.ts` does
// for its own copy). The panels read what is held now (`held_by_me`, `held_by_others`), not who ever traded.
export function assetScope(a: {held_by_me?: boolean; held_by_others?: boolean}): AssetScope {
    if (a.held_by_me) return 'own';
    if (a.held_by_others) return 'others';
    return 'analysis';
}

/** The criteria the filter menus narrow the list by. */
export interface SelectionFilters {
    /** Empty means "every type": an empty filter is not an empty result. */
    types: readonly string[];
    currencies: readonly string[];
}

/**
 * Apply the filter menus.
 *
 * An empty criterion means *unconstrained*, not *matches nothing*: a list that opens with no filter
 * on must show everything, or it opens blank and the user has to guess why.
 */
export function applyFilters<T extends {asset_type?: string | null; currency: string}>(assets: readonly T[], filters: SelectionFilters): T[] {
    return assets.filter((asset) => {
        // `||`, not `??`: an empty-string type is as unclassified as a null one, and under `??` it
        // would match no criterion at all — an asset that disappears the moment any filter is on.
        if (filters.types.length > 0 && !filters.types.includes(asset.asset_type || 'OTHER')) return false;
        if (filters.currencies.length > 0 && !filters.currencies.includes(asset.currency)) return false;
        return true;
    });
}

/** A text as the multi-choice search compares it: lower case, accents removed. "societe" finds "Société". */
export function foldForSearch(text: string): string {
    return text.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
}

/**
 * The rows of the multi-choice list: the candidates not selected yet whose search text holds
 * **every** word of the query, in the order the caller passed them.
 *
 * Words rather than the whole query, so "etf usd" finds an ETF quoted in dollars whichever way its
 * name is written. An empty query lists every candidate.
 */
export function pickerRows<T extends {id: number}>(candidates: readonly T[], selected: readonly number[], query: string, searchText: (asset: T) => string): T[] {
    const taken = new Set(selected);
    const words = foldForSearch(query).split(/\s+/).filter(Boolean);
    return candidates.filter((asset) => {
        if (taken.has(asset.id)) return false;
        if (words.length === 0) return true;
        const haystack = foldForSearch(searchText(asset));
        return words.every((word) => haystack.includes(word));
    });
}

/**
 * The "select visible" switch.
 *
 * It **unchecks** the visible rows when there is nothing left it could check: every visible row is
 * checked already, or the selection has no room left. Otherwise it checks the visible rows in order,
 * up to `room`. Rows checked under an earlier query stay checked either way: a search narrows what is
 * shown, not what was chosen.
 */
export function toggleVisibleRows(checked: readonly number[], visible: readonly number[], room: number): number[] {
    const current = new Set(checked);
    const unchecked = visible.filter((id) => !current.has(id));
    const free = Math.max(0, room - current.size);
    if (unchecked.length === 0 || free === 0) {
        const shown = new Set(visible);
        return checked.filter((id) => !shown.has(id));
    }
    return [...checked, ...unchecked.slice(0, free)];
}

/** Whether the switch above would uncheck, which is what its label must say. */
export function visibleRowsAllChecked(checked: readonly number[], visible: readonly number[], room: number): boolean {
    const current = new Set(checked);
    return visible.length > 0 && (visible.every((id) => current.has(id)) || current.size >= room);
}

/**
 * What a query may find an asset by, besides its name: its codes (P3/A6).
 *
 * `identifier_other` holds alternate codes, such as the non-tradeable "CUM" ISIN of an Italian BTP.
 * Currency and type are deliberately left out: shared by hundreds of rows, any query that is a
 * prefix of one (`eur`, `bon`, `etf`) matched the whole list, and the search looked as if it only
 * began working from the fourth letter. An identifier names an instrument; a currency describes it.
 */
export function assetSearchText(asset: Pick<PickerAsset, 'identifier_isin' | 'identifier_ticker' | 'identifier_other'>): string {
    return [asset.identifier_isin, asset.identifier_ticker, ...(asset.identifier_other ?? [])].filter(Boolean).join(' ');
}

/** `AssetSelect`'s order: active assets first, then by name, with the runtime's own collation. A new array. */
export function assetSelectOrder<T extends {active?: boolean; display_name: string}>(assets: readonly T[]): T[] {
    return [...assets].sort((a, b) => {
        if (a.active !== b.active) return a.active ? -1 : 1;
        return a.display_name.localeCompare(b.display_name);
    });
}

/** Where a dropdown goes, in viewport pixels. */
export interface DropdownPlacement {
    side: 'top' | 'bottom';
    left: number;
    width: number;
    maxHeight: number;
    /** The panel's top edge when it opens below: 4 px under the trigger. */
    top: number;
    /** From the viewport's bottom edge to the panel's when it opens above: 4 px over the trigger, whatever its height. */
    bottom: number;
}

/** Room a panel with a search, two filters and a handful of rows is comfortable in: below the trigger whenever this much is left. */
const ENOUGH_ROOM = 420;
/** Kept between the dropdown and the viewport's edges; also what the height leaves free under (or over) the panel. */
const GAP = 8;
/** Between the trigger and the dropdown. */
const TRIGGER_GAP = 4;
/**
 * The width an asset list reads at (32rem): the row's fixed parts (tick, icon, type badge, flag and currency, about
 * 210 px) leave the name about 300 px, some 45 characters. A trigger in a narrow column on a wide screen gave the
 * name 4 letters (testlist 03/12).
 */
export const READABLE_PANEL_WIDTH = 512;
/** From this viewport width (Tailwind's `sm`) a panel may grow past its trigger to `readableWidth`; below, nothing changes. */
const WIDE_VIEWPORT = 640;

/**
 * The horizontal edge of a panel that hangs under its trigger (`SelectPopover` without a `placement`): the trigger's
 * left edge (`'start'`), else its right edge (`'end'`). Where neither side fits, as on a phone, the panel slides to stay
 * 8 px inside the viewport: the number is its left edge, counted from the trigger's.
 */
export function hangingPanelPlace(trigger: {left: number; right: number}, width: number, viewportWidth: number): 'start' | 'end' | number {
    if (trigger.left + width <= viewportWidth - GAP) return 'start';
    if (trigger.right - width >= GAP) return 'end';
    return Math.max(GAP, viewportWidth - GAP - width) - trigger.left;
}

/** How a dropdown is placed: see `dropdownPlacement`. */
export interface DropdownPlacementOptions {
    position: 'top' | 'bottom' | 'auto';
    minWidth: number;
    readableWidth?: number;
    /** Room below that keeps the panel there with `auto` (default 420 px). */
    enoughRoom?: number;
    /** Kept from every edge of the viewport (default 8 px). */
    margin?: number;
    /** The panel's height as the room clamped between these two bounds (default: the room less the margin, at least twice it). */
    heightRange?: [number, number];
}

/**
 * Where to open a dropdown under (or over) its trigger, inside the viewport.
 *
 * - `auto` opens below when the room there is enough, or at least as large as above; above otherwise.
 * - As wide as the trigger, never narrower than `minWidth`, never wider than the viewport less 16 px.
 * - From 640 px of viewport, never narrower than `readableWidth` either, when given: the list's names stay readable
 *   under a narrow trigger. A phone keeps the rule above.
 * - Starts at the trigger's left edge, slid back so it keeps 8 px from both edges: on a phone a narrow
 *   trigger near the right edge still opens a full-width-enough list.
 * - A panel of another size says so (the event picker, FS-P2): `enoughRoom` instead of 420 px, `margin` instead of the
 *   8 px kept from every edge, and `heightRange`, the height as the room clamped between two bounds instead of the
 *   room less 8 px.
 */
export function dropdownPlacement(trigger: {top: number; bottom: number; left: number; width: number}, viewport: {width: number; height: number}, options: DropdownPlacementOptions): DropdownPlacement {
    const floor = viewport.width >= WIDE_VIEWPORT ? Math.max(options.minWidth, options.readableWidth ?? 0) : options.minWidth;
    const margin = options.margin ?? GAP;
    const width = Math.min(Math.max(trigger.width, floor), viewport.width - 2 * margin);
    const anchor = {top: trigger.top, bottom: trigger.bottom, left: trigger.left, right: trigger.left + trigger.width};
    // The height is not known before the list renders: the side follows the room, and the panel's height follows it.
    const placed = anchoredPlacement(anchor, {width, height: 0}, viewport, {
        side: options.position === 'top' ? 'top' : 'bottom',
        flip: options.position === 'auto' ? 'room' : 'none',
        enoughRoom: options.enoughRoom ?? ENOUGH_ROOM,
        gap: TRIGGER_GAP,
        margin,
    });
    const side = placed.side === 'top' ? 'top' : 'bottom';
    const [minHeight, maxHeight] = options.heightRange ?? [2 * margin, Infinity];
    const height = options.heightRange ? placed.room : placed.room - margin;
    return {side, left: placed.left, width, maxHeight: Math.max(minHeight, Math.min(maxHeight, height)), top: placed.top, bottom: placed.bottom};
}
