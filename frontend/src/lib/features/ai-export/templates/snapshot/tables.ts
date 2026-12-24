// Pipe tables: cells, rows, and the columns left out because they are null in every row.
import {escapeMarkdownTableCell, normalizeJsonSafeValue} from '../../serialization';
import {formatPromptNumber, formattedStructuredValue} from './numbers';
import {type MutableSnapshotFormatDiagnostics} from './types';

/** The key of the line that names, right after a table, the columns left out because they were null in every row (T-B7). */
export const OMITTED_NULL_COLUMNS_KEY = 'omitted_null_columns';

export function scalar(value: unknown): string {
    if (value === undefined) return '';
    if (value === null) return 'null';
    if (typeof value === 'string') return value;
    if (typeof value === 'number') return Number.isFinite(value) ? formatPromptNumber(value) : String(value);
    if (typeof value === 'boolean') return String(value);
    return JSON.stringify(normalizeJsonSafeValue(formattedStructuredValue(value)));
}

export function tableCell(value: unknown): string {
    return escapeMarkdownTableCell(scalar(value));
}

export function pipeRow(values: readonly unknown[]): string {
    return `|${values.map(tableCell).join('|')}|`;
}

export function isEmptyPublicValue(value: unknown): boolean {
    return value === undefined || value === null || value === '' || value === 'null';
}

/** One column whose `null` means "none for this row", not "unavailable" (J-54). */
export interface NullMeansNoneColumn {
    /** The column, as its header reads. */
    readonly column: string;
    /** The table, by the title the prompt prints right before it (`OUTPUT DEFINITIONS`, `TABLE rows`); absent: any table. */
    readonly table?: string;
    /** The component id; absent: any component. */
    readonly component?: string;
    /** What a null in it means. */
    readonly means: string;
}

/**
 * The columns whose `null` means "none for this row" rather than "unavailable" (J-54). The backend writes every `None`
 * as `null` (`model_dump(mode="json")`), also where nothing of that kind exists for the row: a column of these, null in
 * every row, is not applicable, so it is dropped silently and never named on the `omitted_null_columns` line. A name
 * that could carry a real value elsewhere is bound to its table, its component, or both. A cell in a column with values
 * keeps its `null`.
 */
export const NULL_MEANS_NONE_COLUMNS: readonly NullMeansNoneColumn[] = [
    {column: 'closing_date', means: 'an open lot: it has not closed'},
    // EX-B1: a lot's closing date in each matching method
    {column: 'closing_date.fifo', means: 'a lot open in FIFO: it has not closed'},
    {column: 'closing_date.lifo', means: 'a lot open in LIFO: it has not closed'},
    {column: 'reason_code', means: 'a row with nothing to report'},
    {column: 'conversion_reason', means: 'an amount converted at a known rate: no gap to explain'},
    {column: 'component', table: 'OUTPUT DEFINITIONS', means: 'a scalar output, not one component of a band'},
    {column: 'minimum', table: 'OUTPUT DEFINITIONS', means: 'an output with no lower bound'},
    {column: 'maximum', table: 'OUTPUT DEFINITIONS', means: 'an output with no upper bound'},
    {column: 'asset_ref', component: 'portfolio.income_timeline', means: 'income not tied to an asset, such as interest on cash'},
    {column: 'units', component: 'portfolio.income_timeline', means: 'cash income (a dividend or interest): no units received'},
    {column: 'portfolio_weight_percent', table: 'PERIOD SUMMARY', component: 'asset.indicators', means: 'one asset: no portfolio weight'},
    {column: 'portfolio_weight_percent', table: 'PERIOD SUMMARY', component: 'fx.indicators', means: 'one FX pair: no portfolio weight'},
    {column: 'technical_normalized_weight_percent', table: 'PERIOD SUMMARY', component: 'asset.indicators', means: 'one asset: no weight to normalize'},
    {column: 'technical_normalized_weight_percent', table: 'PERIOD SUMMARY', component: 'fx.indicators', means: 'one FX pair: no weight to normalize'},
    // SH-6: the direction of every row, or of none
    {column: 'direction', component: 'portfolio.positions', means: 'a table without a position sold short'},
    {column: 'direction', component: 'broker.positions', means: 'a table without a position sold short'},
    {column: 'direction', component: 'asset.position_scope', means: 'a table without a position sold short'},
    {column: 'direction', component: 'asset.positions_by_broker', means: 'a table without a position sold short'},
    {column: 'direction', component: 'asset.cost_value_pl', means: 'a table without a position sold short'},
    {column: 'direction', component: 'portfolio.performance', means: 'a table without a position sold short'},
    {column: 'direction', component: 'broker.performance', means: 'a table without a position sold short'},
    {column: 'direction', component: 'asset.performance', means: 'a table without a position sold short'},
    {column: 'direction', component: 'portfolio.fifo_summary', means: 'a table without a position sold short'},
    {column: 'direction', component: 'broker.fifo_summary', means: 'a table without a position sold short'},
    {column: 'direction', component: 'asset.lot_detail', means: 'a table without a position sold short'},
];

/** A single value whose `null` means "none here". */
interface NullMeansNoneField {
    /** The path of the value inside the payload. */
    readonly field: string;
    readonly component: string;
    /** What a null in it means. */
    readonly means: string;
}

/**
 * The single values whose `null` means "none" rather than "unavailable": they are left out, as the columns above. A
 * value inside them keeps its `null`: with a short nobody can value, `short_positions.total` is unavailable and says so.
 */
const NULL_MEANS_NONE_FIELDS: readonly NullMeansNoneField[] = [
    {field: 'short_positions', component: 'portfolio.allocations_cash', means: 'nothing sold short'},
    {field: 'short_positions_semantics', component: 'portfolio.allocations_cash', means: 'nothing sold short'},
    {field: 'currency_coverage.short_position_count', component: 'portfolio.allocations_cash', means: 'nothing sold short'},
    {field: 'short_positions', component: 'broker.concentration_context', means: 'nothing sold short'},
    {field: 'short_positions_semantics', component: 'broker.concentration_context', means: 'nothing sold short'},
    {field: 'currency_coverage.short_position_count', component: 'broker.concentration_context', means: 'nothing sold short'},
    {field: 'short_positions_semantics', component: 'asset.position_scope', means: 'nothing sold short'},
    {field: 'short_lots_semantics', component: 'portfolio.fifo_summary', means: 'no lot sold short'},
    {field: 'short_lots_semantics', component: 'broker.fifo_summary', means: 'no lot sold short'},
    {field: 'short_lots_semantics', component: 'asset.lot_detail', means: 'no lot sold short'},
    // EX-F1: the linked positions whose value is not known
    {field: 'unvalued_positions_semantics', component: 'fx.exposure_base_quote', means: 'every linked position has a value'},
    {field: 'summary.base.unvalued_position_count', component: 'fx.exposure_base_quote', means: 'every position linked to the base currency has a value'},
    {field: 'summary.quote.unvalued_position_count', component: 'fx.exposure_base_quote', means: 'every position linked to the quote currency has a value'},
    // EX-F2: the amounts with no rate towards the currency of the export
    {field: 'missing_rate_semantics', component: 'fx.exposure_base_quote', means: 'no amount misses a rate'},
    {field: 'summary.base.unconverted_cash_count', component: 'fx.exposure_base_quote', means: 'the cash in the base currency has a rate, or there is none'},
    {field: 'summary.quote.unconverted_cash_count', component: 'fx.exposure_base_quote', means: 'the cash in the quote currency has a rate, or there is none'},
];

export function fieldMeansNoneWhenNull(field: string, component: string | undefined): boolean {
    return NULL_MEANS_NONE_FIELDS.some((entry) => entry.field === field && entry.component === component);
}

/** Where a table sits, for `NULL_MEANS_NONE_COLUMNS`: its printed title and its component. */
export interface TableContext {
    readonly table?: string;
    readonly component?: string;
}

export function meansNoneWhenNull(column: string, context: TableContext): boolean {
    return NULL_MEANS_NONE_COLUMNS.some((entry) => entry.column === column && (entry.table === undefined || entry.table === context.table) && (entry.component === undefined || entry.component === context.component));
}

export function pipeTable(headers: readonly string[], rows: readonly (readonly unknown[])[], diagnostics?: MutableSnapshotFormatDiagnostics, context: TableContext = {}): string {
    if (rows.some((row) => row.length !== headers.length)) {
        throw new TypeError('AI Export compact table row width must match its header');
    }
    const includedIndexes = rows.length === 0 ? headers.map((_header, index) => index) : headers.map((_header, index) => index).filter((index) => rows.some((row) => !isEmptyPublicValue(row[index])));
    if (diagnostics) diagnostics.empty_columns_removed += headers.length - includedIndexes.length;
    const includedHeaders = includedIndexes.map((index) => headers[index]);
    const includedRows = rows.map((row) => includedIndexes.map((index) => row[index]));
    const table = [pipeRow(includedHeaders), ...includedRows.map(pipeRow)].join('\n');
    // Named only when a cell said null, the backend's "unavailable". A column of undefined or '' cells is one the
    // renderer has nothing for in this scope ("not applicable"): it goes silently, as before (T-B7); so does a column
    // whose null means "none" (J-54).
    const included = new Set(includedIndexes);
    const nullColumns = headers.filter((header, index) => !included.has(index) && !meansNoneWhenNull(header, context) && rows.some((row) => isExplicitNull(row[index])));
    return nullColumns.length ? `${table}\n${omittedNullColumnsLine(nullColumns, diagnostics)}` : table;
}

export function isExplicitNull(value: unknown): boolean {
    return value === null || value === 'null';
}

/** The columns a table left out because they were null in every row, named as their header cells would have been. */
export function omittedNullColumnsLine(columns: readonly string[], diagnostics?: MutableSnapshotFormatDiagnostics): string {
    if (diagnostics) diagnostics.null_columns_declared += columns.length;
    return `${OMITTED_NULL_COLUMNS_KEY}=${columns.map(tableCell).join(',')}`;
}
