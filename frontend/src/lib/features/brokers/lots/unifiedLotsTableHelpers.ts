/**
 * Pure helpers extracted from UnifiedLotsTable.svelte.
 *
 * The table itself is markup plus a `DataTable` wiring; the parts that are pure
 * functions of their input — deriving a lot's primary/secondary state, formatting
 * a quantity, and the footer's numeric aggregation
 * (sum-ignoring-holes and value-weighted average) — are lifted here so they can be
 * unit tested without a DOM or the `DataTable` component.
 *
 * The cell renderers that emit HTML with Tailwind classes are deliberately left in
 * the component: their output is styling, not logic, and asserting on it would
 * couple the tests to the theme.
 *
 * Three formatters are not pure: `formatLotQuantityMasked`, `lotQuantityHtml` and `formatLotQuantityCellHtml`
 * read the privacy flag (decision D5′), so their output follows the toggle. They are
 * here anyway, because the rule they carry — partial lots keep their open share under
 * privacy — is logic worth a unit test.
 *
 * @financial-math-exception The lots table footer (D-MF6(b)): sums, value-weighted averages and the total and net
 * return over the summed opening value, of the rows the user selects, else of every row the filters keep (on every
 * page). It aggregates what the user chooses, which no backend field can hold; the fixed total of every lot is the
 * backend's (`LotSummarySchema`), and so is the group row of a broker's reward lots (`RewardLotGroupSchema`, its fixed
 * variants). The return of a selection is one rule for the footer and the comparison chart (`selectionReturn`, EX-L1):
 * Σ gains ÷ Σ costs of the lots with a real cost, a free reward's gain apart, unknown with a lot whose cost is not
 * known; the backend's group row follows the same rule (`financial_math/lots/summary.py`, `selection_return`).
 *
 * @module brokers/lots/unifiedLotsTableHelpers
 */

import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {alignedMinFraction, floatDecimalText, formatCompactDecimal, formatExactDecimal} from '$lib/utils/core/formatFixed';
import {formatPercent} from '$lib/utils/core/formatPercent';
import {decimalDigitCounts, NO_DECIMAL_CAP} from '$lib/utils/core/parseDecimalInput';
import {formatCompactQuantityHtml} from '$lib/utils/core/quantityHtml';
import {maskableQuantity, PRIVACY_PLACEHOLDER, shouldMaskAmount} from '$lib/utils/privacy/maskable';
import {uiLocale} from '$lib/stores/app/uiLocale';

/** Every state a FIFO lot can carry. */
export type LotState = 'OPEN' | 'PARTIALLY_CLOSED' | 'CLOSED' | 'DISTRIBUTED' | 'IN_TRANSIT' | 'DEGRADED';

/** The single headline state shown as the row's primary badge. */
export type PrimaryLotState = 'OPEN' | 'PARTIALLY_CLOSED' | 'CLOSED' | 'DEGRADED';

/** Secondary states shown as smaller badges, in display order. */
const SECONDARY_STATE_ORDER: LotState[] = ['DISTRIBUTED', 'IN_TRANSIT', 'DEGRADED'];

/**
 * The headline state: partially-closed wins over open, which wins over closed;
 * a lot carrying none of those three is degraded.
 */
export function primaryState(stateList: readonly string[]): PrimaryLotState {
    if (stateList.includes('PARTIALLY_CLOSED')) return 'PARTIALLY_CLOSED';
    if (stateList.includes('OPEN')) return 'OPEN';
    if (stateList.includes('CLOSED')) return 'CLOSED';
    return 'DEGRADED';
}

/** The secondary states present, in fixed display order. */
export function secondaryStates(stateList: readonly string[]): LotState[] {
    return SECONDARY_STATE_ORDER.filter((state) => stateList.includes(state));
}

/** The distinct filter values a row matches: its primary state plus any secondary states. */
export function filterStates(stateList: readonly string[]): LotState[] {
    const normalized = [primaryState(stateList), ...secondaryStates(stateList)];
    return Array.from(new Set(normalized));
}

/**
 * DF-8h-4: the one formatter of the lots' quantities — the table, the custody modal, the WAC and Gantt charts. `mode` says
 * which form: `'table'`, compact (DF-8: 2 significant digits past the leading zeros, half-up on the text, trailing zeros
 * down to `minFraction`, 0 by default); `'detail'`, every digit. No cap: the ten decimals of C-97a/c are gone.
 */
export type LotQuantityMode = 'table' | 'detail';

export interface LotQuantityOptions {
    /** The interface locale by default (`uiLocale()`, M-18); exposed for deterministic tests. */
    locale?: string;
    /** The fewest decimals: 0 for a quantity (the default). */
    minFraction?: number;
    /**
     * DF-8h-4b: the decimals of the cell's aligned column on its page (`CellContext.fractionDigits`). Given, it decides
     * the fewest decimals of each number (`alignedMinFraction`: the column's for a number of 1 or more, its own below 1).
     */
    alignTo?: number;
}

/**
 * The decimal text a lot quantity stands for: a backend string as it is (every digit it has), a double through
 * `floatDecimalText` (no exponent, no float noise past its 15th significant digit). Null when absent or not a number.
 */
export function lotQuantityText(value: number | string | null | undefined): string | null {
    if (value == null) return null;
    if (typeof value === 'number') return floatDecimalText(value);
    const text = value.trim();
    return decimalDigitCounts(text) === null ? null : text;
}

/** A lot quantity in `mode`'s form, or an em dash when absent. */
export function formatLotQuantity(value: number | string | null | undefined, mode: LotQuantityMode, {locale = uiLocale(), minFraction = 0}: LotQuantityOptions = {}): string {
    const text = lotQuantityText(value);
    if (text === null) return '—';
    return mode === 'table' ? formatCompactDecimal(text, {minFraction, locale}) : formatExactDecimal(text, {minFrac: minFraction, maxFrac: NO_DECIMAL_CAP, locale});
}

/**
 * A lot quantity masked under privacy (decision D5′ — a quantity next to a price is what the user owns), and still an em
 * dash when absent, because masking an absence would claim a quantity the lot does not have.
 */
export function formatLotQuantityMasked(value: number | string | null | undefined, mode: LotQuantityMode, opts: LotQuantityOptions = {}): string {
    const text = formatLotQuantity(value, mode, opts);
    return text === '—' ? text : maskableQuantity(text);
}

/**
 * A lot quantity as a table cell's HTML: compact, masked under privacy (D5′), the whole value in `data-copy-text` when
 * digits were dropped and privacy does not hide it (DF-8h-0). An em dash when absent.
 */
export function lotQuantityHtml(value: number | string | null | undefined, {locale = uiLocale(), minFraction = 0, alignTo}: LotQuantityOptions = {}): string {
    const text = lotQuantityText(value);
    if (text === null) return '—';
    return formatCompactQuantityHtml(text, {masked: true, minFraction: alignTo === undefined ? minFraction : alignedMinFraction(text, alignTo), locale});
}

/**
 * DF-8h-4b: the decimal texts a lot quantity cell lines up with its column — none while privacy masks it, since a masked
 * number does not count. `values` are the numbers the cell shows.
 */
export function lotQuantityAlignTexts(...values: Array<number | string | null | undefined>): string[] | null {
    if (shouldMaskAmount()) return null;
    const texts = values.map(lotQuantityText).filter((text): text is string => text !== null);
    return texts.length > 0 ? texts : null;
}

/**
 * The quantity cell of a lot row, as HTML: the open quantity, or `open / original` for a partially closed lot — each
 * number in its own span, each with its own copy text.
 *
 * Under privacy a partially closed lot keeps its reading key as the open share — `••• (60%)`
 * (decision Q8). Telling a partial lot from a whole one was the reason D5 kept quantities
 * visible; the share discloses no quantity, and percentages stay visible by D6. Without an
 * original to divide by, the cell is the placeholder alone.
 */
export function formatLotQuantityCellHtml(open: number | null, original: number | null, partial: boolean, opts: LotQuantityOptions = {}): string {
    if (!partial) return lotQuantityHtml(open, opts);
    if (!shouldMaskAmount()) return `${lotQuantityHtml(open, opts)} / ${lotQuantityHtml(original, opts)}`;
    const share = ratioOrNull(open, original);
    return escapeHtml(share == null ? PRIVACY_PLACEHOLDER : `${PRIVACY_PLACEHOLDER} (${formatPercent(share, {scale: 100, signed: false, digits: 0})})`);
}

/** Whether two id lists hold the same set (order-independent, no duplicates assumed). */
export function sameIdSet(left: readonly string[], right: readonly string[]): boolean {
    if (left.length !== right.length) return false;
    const rightSet = new Set(right);
    return left.every((value) => rightSet.has(value));
}

/**
 * Sum a numeric column across rows, skipping missing/non-finite cells. Returns
 * `null` when no row contributed a value (so the footer shows a dash rather than a
 * misleading zero).
 */
export function sumNumeric<T>(footerRows: readonly T[], getValue: (row: T) => number | null): number | null {
    let total = 0;
    let count = 0;
    for (const row of footerRows) {
        const value = getValue(row);
        if (value == null || !Number.isFinite(value)) continue;
        total += value;
        count += 1;
    }
    return count > 0 ? total : null;
}

/**
 * Sum a column only when every row has a finite value; `null` (shown as «—") as soon
 * as one is unknown, or for no rows. A footer total that skipped an unknown lot (a
 * missing FX rate) would read as complete.
 */
export function sumCompleteOrNull<T>(footerRows: readonly T[], getValue: (row: T) => number | null): number | null {
    if (footerRows.length === 0) return null;
    let total = 0;
    for (const row of footerRows) {
        const value = getValue(row);
        if (value == null || !Number.isFinite(value)) return null;
        total += value;
    }
    return total;
}

/**
 * Value-weighted average of a column, weighting by the absolute value of a second
 * column. Rows with a missing/non-finite value or weight, or a zero weight, are
 * skipped. Returns `null` when the total weight is zero.
 */
export function weightedAverage<T>(footerRows: readonly T[], getValue: (row: T) => number | null, getWeight: (row: T) => number | null): number | null {
    let numerator = 0;
    let denominator = 0;
    for (const row of footerRows) {
        const value = getValue(row);
        const weight = getWeight(row);
        if (value == null || weight == null || !Number.isFinite(value) || !Number.isFinite(weight) || weight === 0) continue;
        const absWeight = Math.abs(weight);
        numerator += value * absWeight;
        denominator += absWeight;
    }
    return denominator > 0 ? numerator / denominator : null;
}

/**
 * {@link weightedAverage}, but `null` (shown as «—») as soon as a row that takes part in
 * the average — a finite, non-zero weight — has an unknown or non-finite value. An
 * average that silently dropped a weighted lot (a missing FX rate) would read as complete.
 */
export function weightedAverageCompleteOrNull<T>(footerRows: readonly T[], getValue: (row: T) => number | null, getWeight: (row: T) => number | null): number | null {
    let numerator = 0;
    let denominator = 0;
    for (const row of footerRows) {
        const weight = getWeight(row);
        if (weight == null || !Number.isFinite(weight) || weight === 0) continue;
        const value = getValue(row);
        if (value == null || !Number.isFinite(value)) return null;
        const absWeight = Math.abs(weight);
        numerator += value * absWeight;
        denominator += absWeight;
    }
    return denominator > 0 ? numerator / denominator : null;
}

/**
 * The footer's return ratio: `numerator / denominator`, but only when both are
 * present and the denominator is non-zero; otherwise `null`. Used for total-return
 * and net-total-return over the summed opening value.
 */
export function ratioOrNull(numerator: number | null, denominator: number | null): number | null {
    return numerator != null && denominator != null && denominator !== 0 ? numerator / denominator : null;
}

/** What a lot's cost is, as the backend classifies it (`LotSummarySchema.cost_basis`, EX-L1). */
export type LotCostBasisKind = 'KNOWN' | 'FREE_REWARD' | 'UNKNOWN';

/** The backend's `cost_basis` as a kind; anything else, absent included, is a known cost. */
export function parseLotCostBasis(value: unknown): LotCostBasisKind {
    return value === 'FREE_REWARD' || value === 'UNKNOWN' ? value : 'KNOWN';
}

/** One lot of a selection: its gain and its cost in the view the user chose, and what that cost is. */
export interface SelectionReturnLot {
    gain: number | null;
    cost: number | null;
    /** Absent: a known cost. */
    costBasis: LotCostBasisKind | null | undefined;
}

export interface SelectionReturn {
    /** Σ gains ÷ Σ costs of the lots with a real cost; null with a lot whose cost is not known, or with none. */
    ratio: number | null;
    /** The gain of the free rewards (airdrops) of the selection, given apart; null without one, or when one is unknown. */
    freeRewardGain: number | null;
}

/**
 * The return of a selection of lots, the one rule of the table and the chart (EX-L1, DEC-2 of release 1.5).
 *
 * A free reward cost nothing: its gain is real, a return on it means nothing, so it stays out of the ratio and its gain
 * comes apart. A lot whose cost is not known has no gain either: the selection has no ratio. A known zero cost is a
 * cost: its gain joins the ratio.
 */
export function selectionReturn(lots: readonly SelectionReturnLot[]): SelectionReturn {
    const paid = lots.filter((lot) => lot.costBasis !== 'FREE_REWARD' && lot.costBasis !== 'UNKNOWN');
    const free = lots.filter((lot) => lot.costBasis === 'FREE_REWARD');
    const unknown = lots.some((lot) => lot.costBasis === 'UNKNOWN');
    const ratio =
        unknown || paid.length === 0
            ? null
            : ratioOrNull(
                  sumCompleteOrNull(paid, (lot) => lot.gain),
                  sumCompleteOrNull(paid, (lot) => lot.cost),
              );
    const freeRewardGain = free.length === 0 ? null : sumCompleteOrNull(free, (lot) => lot.gain);
    return {ratio, freeRewardGain};
}
