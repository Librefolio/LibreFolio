/**
 * Small pure helpers shared verbatim by the three lot charts.
 *
 * Each of these existed as an identical private copy in two or three of
 * `LotWacPriceChart`, `LotComparisonChart` and `LotGanttChart`. They are the
 * arithmetic and string plumbing the charts hand to ECharts — no canvas, no
 * component state — so they live here and are unit-tested in a plain node
 * environment, exactly where an off-by-one, a bad clamp or a swallowed `-0`
 * would otherwise hide behind a chart nobody can inspect in jsdom.
 *
 * The grid that decided what lands here (same one the Phase-1 dedup used):
 *
 * - `normalizeZero`, `clamp`, `withAlpha` were byte-identical copies → merged.
 *   `withAlpha` has since moved to `$lib/theme/colorAlpha`, the one home of the
 *   charts' alpha helpers (colour workstream R, R-4).
 * - `formatAxisNumber` was byte-identical in the WAC and Comparison charts →
 *   merged, with the machine locale made an explicit (defaulted) parameter so a
 *   test can pin the output; the charts still call it with no locale, so their
 *   behaviour is unchanged.
 * - `resolveBrokerName` had three copies that diverged only in the string shown
 *   for a broker that is present by id but has no name — a caller's choice, so
 *   it became a parameter rather than a reason for three functions.
 *
 * `clamp` itself lives in `$lib/utils/layout/dropdownPosition.ts`.
 *
 * `LOT_QUANTITY_FRACTION_DIGITS` is not a chart helper: it is the one number of
 * decimals every lot view writes a quantity with (C-97c), the table's
 * `formatLotQuantity` and the Gantt's `formatQuantity` alike, kept here because
 * both modules already read this light one.
 *
 * @module brokers/lots/lotChartShared
 */

import type {BrokerLike} from '$lib/utils/broker/brokerColors';
import {clamp} from '$lib/utils/layout/dropdownPosition';
import {uiLocale} from '$lib/stores/app/uiLocale';
import {parseDisplayDate} from '$lib/utils/core/formatAxisDate';
import {expandScientificNotation, roundToSignificantDigits} from '$lib/utils/core/parseDecimalInput';

/**
 * The fraction digits a lot quantity shows: the 10 decimals its column keeps (C-97a), so no lot view drops a digit
 * the database holds (C-97c). The Gantt's plural count reads the same digits, so a tooltip's noun follows its figure.
 */
export const LOT_QUANTITY_FRACTION_DIGITS = 10;

/**
 * A double as the plain decimal text it stands for: no exponent (`1e-7` → `0.0000001`) and none of the noise a double
 * carries past its 15th significant digit (`0.1 + 0.2` → `0.3`, `0.987 * 100` → `98.7`). The lot charts hold prices and
 * quantities as doubles (`safeDecimal`); this is the text the decimal helpers of `formatFixed` read them from. Null for a
 * value that is not finite.
 */
export function floatDecimalText(value: number): string | null {
    if (!Number.isFinite(value)) return null;
    if (value === 0) return '0';
    const text = String(value);
    return roundToSignificantDigits(expandScientificNotation(text) ?? text)?.value ?? null;
}

/**
 * `-0` survives arithmetic and prints as "-0.00" / "-0%", which reads as a loss
 * that is not there. Collapse it to a plain `0`; every other value passes
 * through untouched (including `NaN`, which a caller may still want to detect).
 */
export function normalizeZero(value: number): number {
    return Object.is(value, -0) ? 0 : value;
}

/** The app's one `clamp`, re-exported for the lot charts. */
export {clamp};

/**
 * Whether a lot amount row must be shown: an unknown amount (`null`, an FX rate is
 * missing, shown as «—») or a non-zero one. Only a known zero is hidden; hiding an
 * unknown would read as zero. Used by the lot charts, the lots table and the custody modal.
 */
export function isUnknownOrNonZero(value: number | null | undefined): boolean {
    return value == null || value !== 0;
}

/** The sum of two lot amounts, or `null` (unknown) when either is. A known zero is a value. */
export function addOrNull(left: number | null, right: number | null): number | null {
    return left == null || right == null ? null : left + right;
}

/**
 * A compact numeric axis label. Magnitudes at or above 1000 use compact
 * notation ("1.2K"); smaller ones print with up to two decimals, and add a
 * second decimal only for the sub-10 fractional values where a single decimal
 * would read as a rounded-away difference. `-0` is normalized first so a tick
 * at zero never renders as "-0".
 *
 * `locale` defaults to the interface locale (`uiLocale()`, M-18): the figures
 * follow the interface language like the words around them, never the
 * browser's locale. Tests pass an explicit locale to stay deterministic.
 */
export function formatAxisNumber(value: number, locale: string | string[] = uiLocale()): string {
    const normalized = normalizeZero(value);
    const abs = Math.abs(normalized);
    if (abs >= 1000) {
        return new Intl.NumberFormat(locale, {notation: 'compact', maximumFractionDigits: 1}).format(normalized);
    }
    return normalized.toLocaleString(locale, {minimumFractionDigits: abs < 10 && abs % 1 !== 0 ? 2 : 0, maximumFractionDigits: 2});
}

/** How to render a broker id that has no usable name. */
export interface BrokerNameFallbacks {
    /** Shown when `brokerId` is `null` (no broker at all). Defaults to an em dash. */
    missing?: string;
    /** Shown when the id is present but not found, or found without a name.
     *  Defaults to `#<id>`; the WAC chart passes `Broker <id>`. */
    unknown?: (brokerId: number) => string;
}

/**
 * Resolve a broker id to a display name against the broker list, with explicit
 * fallbacks for the two "no name" cases. Pure: the broker list is passed in, so
 * this is testable without the component.
 */
export function resolveBrokerName(brokerId: number | null, brokers: ReadonlyArray<BrokerLike>, fallbacks: BrokerNameFallbacks = {}): string {
    const {missing = '—', unknown = (id: number) => `#${id}`} = fallbacks;
    if (brokerId == null) return missing;
    return brokers.find((broker) => broker.id === brokerId)?.name ?? unknown(brokerId);
}

/** The side of the lots' broker scope a transfer leg crossed (J-48): `IN` brought units in, `OUT` took them out. */
export type ScopeBoundary = 'IN' | 'OUT';

/**
 * An event's `scope_boundary`, or `null` (J-48). The backend sets it on a row of a transfer leg whose partner sits at a
 * broker outside the analysis scope; the generated client types it scalar-or-array, like the other optional fields.
 */
export function scopeBoundaryOf(event: {scope_boundary?: unknown}): ScopeBoundary | null {
    const value = Array.isArray(event.scope_boundary) ? event.scope_boundary[0] : event.scope_boundary;
    return value === 'IN' || value === 'OUT' ? value : null;
}

/**
 * The kind a lot view labels an event with (J-48). A transfer leg read at the scope's edge arrives as an adjustment,
 * whose `kind` carries the economics; its label is `TRANSFER_IN` or `TRANSFER_OUT`. Every other event keeps its kind.
 * Labels only: no figure reads this.
 */
export function eventLabelKind<K extends string>(event: {kind: K; scope_boundary?: unknown}): K | 'TRANSFER_IN' | 'TRANSFER_OUT' {
    const boundary = scopeBoundaryOf(event);
    if (boundary === 'IN') return 'TRANSFER_IN';
    if (boundary === 'OUT') return 'TRANSFER_OUT';
    return event.kind;
}

/** The translator the lot charts take: a key and, for a message with a placeholder, its values. */
export type LotTranslate = (key: string, options?: {values?: Record<string, string | number>}) => string;

// `parseDisplayDate` rather than `new Date`: the values are bare `YYYY-MM-DD` days from the API, and
// `new Date('2024-03-15')` is midnight UTC, which renders as 14 March for every user west of Greenwich.
/** A lot's opening day as the lot's name writes it: day, month and the two-digit year. */
export function formatLotNameDate(value: string): string {
    const date = parseDisplayDate(value);
    if (!date) return value;
    return date.toLocaleDateString(uiLocale(), {day: '2-digit', month: '2-digit', year: '2-digit'});
}

/**
 * A lot's name in every lot chart: «Lot 15/03/24», or «Short 15/03/24» for a short lot, from the translation of
 * `brokers.lots.lotLabel` / `shortLotLabel`, or the English word when the key has no message.
 */
export function lotNameLabel(openingDate: string, direction: 'LONG' | 'SHORT', t: LotTranslate): string {
    const short = direction === 'SHORT';
    const dateLabel = formatLotNameDate(openingDate);
    const key = short ? 'brokers.lots.shortLotLabel' : 'brokers.lots.lotLabel';
    const translated = t(key, {values: {date: dateLabel}});
    return !translated || translated === key ? `${short ? 'Short' : 'Lot'} ${dateLabel}` : translated;
}
