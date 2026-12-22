/**
 * The FX rate editor's rows (DF-8h-7). Each row holds a rate and the direction it is written in (`values.direction`,
 * shown as a label beside the rate), and nothing here divides:
 * - a stored point is shown in the direction the page shows, its `rate` or the backend's `inverseRate`;
 * - a CSV row written the other way stays as the file writes it, with the file's direction;
 * - a save sends every row with its own pair, the rate as decimal text: the backend orients each one (`upsert_rates_bulk`
 *   stores the pair alphabetically, inverting the rate at 15 significant digits, row by row);
 * - the chart previews only the pending rows written in the direction it shows: drawing the others would mean dividing,
 *   so they appear once saved.
 */
import type {DataRow} from '$lib/components/ui/data-editor/DataEditorTypes';
import type {ParsedRow} from '$lib/components/ui/data-editor/CsvEditor.svelte';
import type {LineDataPoint} from '$lib/components/charts/LineChart.svelte';
import {floatDecimalText} from '$lib/utils/core/formatFixed';
import {exponentNotReadable, normalizeDecimalInput} from '$lib/utils/core/parseDecimalInput';
import {displayFxRate, type FxDataPoint} from './fxStoreRegistry';

/** The direction label of a row, `USD → EUR`: what the grid shows beside the rate, and what a save reads the pair from. */
export function fxDirectionLabel(from: string, to: string): string {
    return `${from} → ${to}`;
}

/** The pair a direction label names, or null for any other text. */
function pairOfLabel(label: unknown): {base: string; quote: string} | null {
    const match = /^([A-Z]{3}) → ([A-Z]{3})$/.exec(String(label ?? ''));
    return match ? {base: match[1], quote: match[2]} : null;
}

/** A number above 0 in scientific notation: digits, then an exponent. */
const SCIENTIFIC_ABOVE_ZERO = /^(?=[^eE]*[1-9])\d+(\.\d+)?[eE][+-]?\d+$/;

/**
 * A row's rate as a canonical decimal text above 0, or null: a number through its shortest text, a typed text normalized.
 * A rate above 0 whose exponent is past the bound the editor expands (`MAX_DECIMAL_EXPONENT`), such as 1E-101, is sent
 * as it is written: the server refuses a rate it cannot store and names the day (X-R46), where leaving it out here
 * would tell nothing.
 */
function rateText(value: unknown): string | null {
    const text = typeof value === 'number' ? floatDecimalText(value) : typeof value === 'string' ? normalizeDecimalInput(value) : null;
    if (text !== null && /^\d+(\.\d+)?$/.test(text) && /[1-9]/.test(text)) return text;
    const written = typeof value === 'number' && Number.isFinite(value) ? String(value) : typeof value === 'string' ? value.trim() : '';
    return SCIENTIFIC_ABOVE_ZERO.test(written) && exponentNotReadable(written) ? written : null;
}

/** The stored points as rows in the direction the page shows, `base → quote`: the rate, or the backend's inverse. */
export function fxRowsFromPoints(points: readonly FxDataPoint[], base: string, quote: string): DataRow[] {
    // The store keeps a pair alphabetically: the page shows it inverted when its base comes after its quote
    const inverted = base > quote;
    const direction = fxDirectionLabel(base, quote);
    return points.map((point) => {
        const values = {rate: displayFxRate(point, inverted), direction};
        return {
            rowId: point.date,
            date: point.date,
            status: 'original' as const,
            originalStatus: 'original' as const,
            values,
            selected: false,
            _originalValues: {...values},
            staleDays: point.backwardFillInfo?.daysBack ?? 0,
        };
    });
}

/** The CSV's rows as the file writes them, `from → to`: its rate untouched, its direction on every row. */
export function importedFxRows(rows: readonly ParsedRow[], from: string, to: string): ParsedRow[] {
    const direction = fxDirectionLabel(from, to);
    return rows.map((parsed) => ({...parsed, values: {...parsed.values, direction}}));
}

/**
 * The pairs a file of the pair's own export names (`GET /backup/fx/{base}/{quote}/rates`): its header has `base`,
 * `quote` and `rate`, and each line says its pair, 1 base = rate quote — what a `base>quote` header says. The distinct
 * pairs, as `EUR>USD`, or null when the text is not such a file.
 */
export function exportedFxPairs(text: string): string[] | null {
    const [header, ...lines] = text
        .split('\n')
        .map((line) => line.trim())
        .filter(Boolean);
    const separator = header?.match(/[;,]/)?.[0];
    if (!header || !separator) return null;
    const cells = (line: string) => line.split(separator).map((cell) => cell.trim().replace(/^"(.*)"$/, '$1'));
    const names = cells(header).map((name) => name.toLowerCase());
    const base = names.indexOf('base');
    const quote = names.indexOf('quote');
    if (base < 0 || quote < 0 || !names.includes('rate')) return null;
    return [...new Set(lines.map(cells).map((row) => `${row[base] ?? ''}>${row[quote] ?? ''}`.toUpperCase()))];
}

/** One rate to save: the row's own pair and its rate as decimal text. */
export interface FxUpsertItem {
    base: string;
    quote: string;
    date: string;
    rate: string;
}

/** The edited and appended rows to save, each with its own pair; `invalid` counts those with no rate above 0. */
export function fxUpsertItems(rows: readonly DataRow[]): {items: FxUpsertItem[]; invalid: number} {
    const items: FxUpsertItem[] = [];
    let invalid = 0;
    for (const row of rows) {
        if (row.status !== 'edited' && row.status !== 'appended') continue;
        const rate = rateText(row.values.rate);
        const pair = pairOfLabel(row.values.direction);
        if (rate === null || pair === null) invalid += 1;
        else items.push({...pair, date: row.date, rate});
    }
    return {items, invalid};
}

/** The pending rows the chart can draw, by date: those written `base → quote`, with a rate above 0. */
export function fxPreviewPoints(rows: readonly DataRow[], base: string, quote: string): LineDataPoint[] {
    const direction = fxDirectionLabel(base, quote);
    return rows
        .filter((row) => (row.status === 'edited' || row.status === 'appended') && row.values.direction === direction)
        .flatMap((row) => {
            const rate = rateText(row.values.rate);
            return rate === null ? [] : [{date: row.date, value: Number(rate)}];
        })
        .sort((a, b) => a.date.localeCompare(b.date));
}
