import {utcMs} from '../../../utils/dateOnly';
import {escapeMarkdownTableCell, normalizeJsonSafeValue, serializeYaml} from '../serialization';

type JsonRecord = Record<string, unknown>;

export interface SnapshotDataTextBlock {
    readonly id: string;
    readonly content: string;
}

export interface RenderedSnapshotDataText {
    readonly content: string;
    readonly blocks: readonly SnapshotDataTextBlock[];
    readonly wrapper: string;
    readonly formatPreamble: string;
    readonly entityDirectory: string;
    readonly signalMetrics: readonly SnapshotSignalMetric[];
    readonly formatDiagnostics: SnapshotFormatDiagnostics;
}

export interface SnapshotFormatDiagnostics {
    readonly numeric_values_compacted: number;
    readonly floating_point_noise_normalized: number;
    readonly bounded_values_snapped: number;
    readonly event_differences_zeroed: number;
    readonly monetary_residuals_zeroed: number;
    readonly normalized_ratio_percent_values: number;
    readonly already_scaled_percent_values: number;
    readonly empty_columns_removed: number;
    readonly empty_parent_columns_removed: number;
    readonly null_columns_declared: number;
    readonly semantic_duplicate_columns_detected: number;
    readonly empty_temporal_rows_detected: number;
    readonly empty_temporal_rows_omitted: number;
    readonly temporal_rows_rendered: number;
    readonly indicator_history_rows_sampled_out: number;
}

export interface SnapshotSignalMetric {
    readonly component_id: string;
    readonly kind: 'indicator' | 'event';
    readonly signal_code: string;
    readonly instance_count: number;
    readonly history_row_count: number;
    readonly source_history_row_count: number;
    readonly sampled_history_row_count: number;
    readonly history_chars: number;
    readonly event_count: number;
    readonly event_chars: number;
    readonly definition_chars: number;
    readonly summary_chars: number;
}

const COMPONENT_SEPARATOR = '\n\n';
/** The key of the line that names, right after a table, the columns left out because they were null in every row (T-B7). */
const OMITTED_NULL_COLUMNS_KEY = 'omitted_null_columns';
const BASE_FORMAT_PREAMBLE_LINES = [
    'SNAPSHOT DATA FORMAT',
    'technical_components=compact_pipe_tables_v2',
    'other_components=generic_pipe_tables_v2',
    'unknown_versions=yaml_fallback_v1',
    'entity_refs=resolve through ENTITY DIRECTORY',
    'user_facing_rule=never use refs or numeric IDs as names; use display names or clear shortened names',
    'numeric_display=remove trailing zeros, round fractional precision to 4 significant digits after leading zeros, and suppress only semantically identified floating-point noise; backend calculations remain full precision',
    'normalized_weights=shown directly as percentages; no user or model conversion required',
    'null=explicitly unavailable',
    `${OMITTED_NULL_COLUMNS_KEY}=a column null in every row is left out of its table and named on the ${OMITTED_NULL_COLUMNS_KEY} line right after that table`,
    'dated_scalar=value@date',
    'range=f:first;l:last;n:min;x:max;c:observation_count',
    'history_date_refs=s:row start;e:row end;+N:N calendar days after row start',
    'table delimiters use | and embedded delimiters are escaped',
] as const;
const MISSING_PRICE_POLICY = 'missing_price_policy=When a price is needed for a date without an observation, use the latest available observation on or before that date. Never use a future price.';
const BOUNDED_DISPLAY_EPSILON = 1e-10;
const EVENT_DIFFERENCE_EPSILON = 1e-10;

interface MutableSnapshotFormatDiagnostics {
    numeric_values_compacted: number;
    floating_point_noise_normalized: number;
    bounded_values_snapped: number;
    event_differences_zeroed: number;
    monetary_residuals_zeroed: number;
    normalized_ratio_percent_values: number;
    already_scaled_percent_values: number;
    empty_columns_removed: number;
    empty_parent_columns_removed: number;
    null_columns_declared: number;
    semantic_duplicate_columns_detected: number;
    empty_temporal_rows_detected: number;
    empty_temporal_rows_omitted: number;
    temporal_rows_rendered: number;
    indicator_history_rows_sampled_out: number;
}

export interface PromptNumberSemantics {
    readonly minimum?: number;
    readonly maximum?: number;
    readonly zeroEpsilon?: number;
    readonly monetaryResidualCurrency?: string;
}

function createFormatDiagnostics(): MutableSnapshotFormatDiagnostics {
    return {
        numeric_values_compacted: 0,
        floating_point_noise_normalized: 0,
        bounded_values_snapped: 0,
        event_differences_zeroed: 0,
        monetary_residuals_zeroed: 0,
        normalized_ratio_percent_values: 0,
        already_scaled_percent_values: 0,
        empty_columns_removed: 0,
        empty_parent_columns_removed: 0,
        null_columns_declared: 0,
        semantic_duplicate_columns_detected: 0,
        empty_temporal_rows_detected: 0,
        empty_temporal_rows_omitted: 0,
        temporal_rows_rendered: 0,
        indicator_history_rows_sampled_out: 0,
    };
}

function formatPreamble(sections: readonly JsonRecord[]): string {
    const appliesMissingPricePolicy = sections.some((section) => {
        const componentId = String(section.component_id ?? '');
        return ['price', 'position', 'performance', 'ohlc', 'rate', 'valuation', 'fifo'].some((token) => componentId.includes(token));
    });
    return [...BASE_FORMAT_PREAMBLE_LINES, ...(appliesMissingPricePolicy ? [MISSING_PRICE_POLICY] : []), ''].join('\n');
}

interface AssetDirectoryEntry {
    readonly assetId: string;
    displayName?: unknown;
    ticker?: unknown;
    isin?: unknown;
    cusip?: unknown;
    sedol?: unknown;
    figi?: unknown;
    other?: unknown;
    currency?: unknown;
    assetType?: unknown;
    quoteBaseQuantity?: unknown;
}

interface BrokerDirectoryEntry {
    readonly brokerId: string;
    name?: unknown;
}

interface EntityDirectory {
    readonly assetRefById: ReadonlyMap<string, string>;
    readonly brokerRefById: ReadonlyMap<string, string>;
    readonly fxRef?: string;
    readonly content: string;
}

interface IndicatorSampling {
    readonly temporalClass?: unknown;
    readonly bucketCount?: unknown;
}

type IndicatorHistoryDetail = 'compact' | 'standard' | 'full';

function isIndicatorHistoryDetail(value: unknown): value is IndicatorHistoryDetail {
    return value === 'compact' || value === 'standard' || value === 'full';
}

function indicatorHistoryLimit(technicalSampling: unknown): number | undefined {
    if (!isRecord(technicalSampling)) return undefined;
    const value = technicalSampling.indicator_history_row_limit;
    if (value === null || value === undefined) return undefined;
    if (!Number.isInteger(value) || Number(value) < 1) {
        throw new TypeError('AI Export indicator history row limit must be a positive integer or null');
    }
    return Number(value);
}

function sampleIndicatorHistoryRows(rows: readonly JsonRecord[], limit: number | undefined): JsonRecord[] {
    if (limit === undefined || rows.length <= limit) return [...rows];
    const indexes = new Set<number>();
    for (let index = 0; index < limit; index += 1) {
        indexes.add(Math.round((index * (rows.length - 1)) / (limit - 1)));
    }
    return [...indexes]
        .sort((left, right) => left - right)
        .map((index) => {
            const row = rows[index];
            if (!row) throw new TypeError('AI Export indicator history sample index is out of range');
            return row;
        });
}

function isRecord(value: unknown): value is JsonRecord {
    return value !== null && typeof value === 'object' && !Array.isArray(value);
}

function records(value: unknown): JsonRecord[] | undefined {
    return Array.isArray(value) && value.every(isRecord) ? value : undefined;
}

function plainDecimal(value: number): string {
    const raw = String(value);
    if (!/[eE]/.test(raw)) return raw;
    const [coefficient, exponentText] = raw.toLowerCase().split('e');
    const exponent = Number(exponentText);
    const negative = coefficient.startsWith('-');
    const unsigned = negative ? coefficient.slice(1) : coefficient;
    const [integer, fraction = ''] = unsigned.split('.');
    const digits = `${integer}${fraction}`;
    const decimalIndex = integer.length + exponent;
    const expanded = decimalIndex <= 0 ? `0.${'0'.repeat(-decimalIndex)}${digits}` : decimalIndex >= digits.length ? `${digits}${'0'.repeat(decimalIndex - digits.length)}` : `${digits.slice(0, decimalIndex)}.${digits.slice(decimalIndex)}`;
    return negative ? `-${expanded}` : expanded;
}

function roundedFraction(integer: string, fraction: string, significantDigits: number): {readonly integer: string; readonly fraction: string} {
    const firstNonZero = fraction.search(/[1-9]/);
    if (firstNonZero < 0) return {integer, fraction: ''};
    const keepLength = firstNonZero + significantDigits;
    if (fraction.length <= keepLength) return {integer, fraction: fraction.replace(/0+$/, '')};
    const kept = fraction.slice(0, keepLength);
    const shouldRound = Number(fraction[keepLength]) >= 5;
    if (!shouldRound) return {integer, fraction: kept.replace(/0+$/, '')};
    const combined = BigInt(`${integer}${kept}` || '0') + 1n;
    const padded = combined.toString().padStart(integer.length + keepLength, '0');
    const integerLength = padded.length - keepLength;
    return {
        integer: padded.slice(0, integerLength) || '0',
        fraction: padded.slice(integerLength).replace(/0+$/, ''),
    };
}

function currencyMinorUnit(currencyCode: string): number {
    try {
        return 10 ** -(new Intl.NumberFormat('en', {style: 'currency', currency: currencyCode}).resolvedOptions().maximumFractionDigits ?? 2);
    } catch {
        return 0.01;
    }
}

function formatPromptNumberWithDiagnostics(value: number | string, semantics: PromptNumberSemantics = {}, diagnostics?: MutableSnapshotFormatDiagnostics): string {
    const raw = typeof value === 'number' ? plainDecimal(value) : value;
    if (!/^-?\d+(?:\.\d+)?$/.test(raw)) return raw;
    const parsed = Number(raw);
    let normalizedRaw = raw;
    let noiseKind: 'bounded' | 'difference' | 'monetary' | undefined;
    if (Number.isFinite(parsed)) {
        const bounds = [
            ['minimum', semantics.minimum],
            ['maximum', semantics.maximum],
        ] as const;
        for (const [, bound] of bounds) {
            if (bound === undefined) continue;
            const epsilon = BOUNDED_DISPLAY_EPSILON * Math.max(1, Math.abs(bound));
            if (parsed !== bound && Math.abs(parsed - bound) <= epsilon) {
                normalizedRaw = plainDecimal(bound);
                noiseKind = 'bounded';
                break;
            }
        }
        if (!noiseKind && parsed !== 0 && semantics.zeroEpsilon !== undefined && Math.abs(parsed) <= semantics.zeroEpsilon) {
            normalizedRaw = '0';
            noiseKind = 'difference';
        }
        if (!noiseKind && parsed !== 0 && semantics.monetaryResidualCurrency && Math.abs(parsed) < currencyMinorUnit(semantics.monetaryResidualCurrency)) {
            normalizedRaw = '0';
            noiseKind = 'monetary';
        }
    }
    const negative = normalizedRaw.startsWith('-');
    const unsigned = negative ? normalizedRaw.slice(1) : normalizedRaw;
    const [integerRaw, fraction = ''] = unsigned.split('.');
    const integer = integerRaw.replace(/^0+(?=\d)/, '') || '0';
    const rounded = roundedFraction(integer, fraction, 4);
    const sign = negative && (rounded.integer !== '0' || rounded.fraction !== '') ? '-' : '';
    const formatted = `${sign}${rounded.integer}${rounded.fraction ? `.${rounded.fraction}` : ''}`;
    if (diagnostics && formatted !== raw) diagnostics.numeric_values_compacted += 1;
    if (diagnostics && noiseKind) {
        diagnostics.floating_point_noise_normalized += 1;
        if (noiseKind === 'bounded') diagnostics.bounded_values_snapped += 1;
        if (noiseKind === 'difference') diagnostics.event_differences_zeroed += 1;
        if (noiseKind === 'monetary') diagnostics.monetary_residuals_zeroed += 1;
    }
    return formatted;
}

export function formatPromptNumber(value: number | string, semantics: PromptNumberSemantics = {}): string {
    return formatPromptNumberWithDiagnostics(value, semantics);
}

function formattedStructuredValue(value: unknown): unknown {
    if (typeof value === 'number' && Number.isFinite(value)) return formatPromptNumber(value);
    if (Array.isArray(value)) return value.map(formattedStructuredValue);
    if (isRecord(value)) return Object.fromEntries(Object.entries(value).map(([key, nested]) => [key, formattedStructuredValue(nested)]));
    return value;
}

function scalar(value: unknown): string {
    if (value === undefined) return '';
    if (value === null) return 'null';
    if (typeof value === 'string') return value;
    if (typeof value === 'number') return Number.isFinite(value) ? formatPromptNumber(value) : String(value);
    if (typeof value === 'boolean') return String(value);
    return JSON.stringify(normalizeJsonSafeValue(formattedStructuredValue(value)));
}

function tableCell(value: unknown): string {
    return escapeMarkdownTableCell(scalar(value));
}

function pipeRow(values: readonly unknown[]): string {
    return `|${values.map(tableCell).join('|')}|`;
}

function isEmptyPublicValue(value: unknown): boolean {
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
];

/** Where a table sits, for `NULL_MEANS_NONE_COLUMNS`: its printed title and its component. */
interface TableContext {
    readonly table?: string;
    readonly component?: string;
}

function meansNoneWhenNull(column: string, context: TableContext): boolean {
    return NULL_MEANS_NONE_COLUMNS.some((entry) => entry.column === column && (entry.table === undefined || entry.table === context.table) && (entry.component === undefined || entry.component === context.component));
}

function pipeTable(headers: readonly string[], rows: readonly (readonly unknown[])[], diagnostics?: MutableSnapshotFormatDiagnostics, context: TableContext = {}): string {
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

function isExplicitNull(value: unknown): boolean {
    return value === null || value === 'null';
}

/** The columns a table left out because they were null in every row, named as their header cells would have been. */
function omittedNullColumnsLine(columns: readonly string[], diagnostics?: MutableSnapshotFormatDiagnostics): string {
    if (diagnostics) diagnostics.null_columns_declared += columns.length;
    return `${OMITTED_NULL_COLUMNS_KEY}=${columns.map(tableCell).join(',')}`;
}

/** The value of the first of `keys` that `record` carries, `null` included: `??` would read an explicit null as absent. */
function firstPresent(record: JsonRecord, ...keys: readonly string[]): unknown {
    for (const key of keys) if (Object.hasOwn(record, key)) return record[key];
    return undefined;
}

function valueMap(value: unknown, boundsByKey?: JsonRecord, diagnostics?: MutableSnapshotFormatDiagnostics): string {
    if (value === null || value === undefined) return 'null';
    if (!isRecord(value)) return scalar(value);
    return Object.keys(value)
        .sort()
        .map((key) => `${key}=${mapValueEntry(key, value[key], boundsByKey, diagnostics)}`)
        .join(',');
}

function mapValueEntry(key: string, value: unknown, boundsByKey?: JsonRecord, diagnostics?: MutableSnapshotFormatDiagnostics): string {
    const bounds = isRecord(boundsByKey?.[key]) ? boundsByKey[key] : undefined;
    const semantics: PromptNumberSemantics = {
        minimum: typeof bounds?.minimum === 'number' ? bounds.minimum : undefined,
        maximum: typeof bounds?.maximum === 'number' ? bounds.maximum : undefined,
        zeroEpsilon: key === 'difference' ? EVENT_DIFFERENCE_EPSILON : undefined,
    };
    return typeof value === 'number' && Number.isFinite(value) ? formatPromptNumberWithDiagnostics(value, semantics, diagnostics) : typeof value === 'string' && /^-?\d+(?:\.\d+)?$/.test(value) ? formatPromptNumberWithDiagnostics(value, semantics, diagnostics) : scalar(value);
}

function valueList(value: unknown, keys: readonly string[], boundsByKey?: JsonRecord, diagnostics?: MutableSnapshotFormatDiagnostics): string {
    if (value === null || value === undefined) return 'null';
    if (!isRecord(value)) return scalar(value);
    return keys.map((key) => mapValueEntry(key, value[key], boundsByKey, diagnostics)).join(',');
}

interface HistoryDateContext {
    readonly start: string;
    readonly end: string;
}

export function dateOrdinal(value: string): number | undefined {
    const match = /^(\d{4})[/-](\d{2})[/-](\d{2})$/.exec(value);
    if (!match) return undefined;
    const year = Number(match[1]);
    const month = Number(match[2]);
    const day = Number(match[3]);
    const timestamp = utcMs(year, month - 1, day);
    const parsed = new Date(timestamp);
    if (parsed.getUTCFullYear() !== year || parsed.getUTCMonth() !== month - 1 || parsed.getUTCDate() !== day) return undefined;
    return timestamp / 86_400_000;
}

function historyDate(value: unknown, context: HistoryDateContext | undefined): string {
    const rendered = scalar(value);
    if (!context) return rendered;
    if (rendered === context.start) return 's';
    if (rendered === context.end) return 'e';
    const start = dateOrdinal(context.start);
    const current = dateOrdinal(rendered);
    if (start === undefined || current === undefined || current < start) return rendered;
    return `+${current - start}`;
}

function datedValue(value: unknown, semantics: PromptNumberSemantics = {}, diagnostics?: MutableSnapshotFormatDiagnostics, dateContext?: HistoryDateContext): string {
    if (!isRecord(value)) return 'null';
    const renderedValue =
        typeof value.value === 'number' && Number.isFinite(value.value)
            ? formatPromptNumberWithDiagnostics(value.value, semantics, diagnostics)
            : typeof value.value === 'string' && /^-?\d+(?:\.\d+)?$/.test(value.value)
              ? formatPromptNumberWithDiagnostics(value.value, semantics, diagnostics)
              : scalar(value.value);
    return `${renderedValue}@${historyDate(value.date, dateContext)}`;
}

function indicatorCell(value: unknown, semantics: PromptNumberSemantics = {}, diagnostics?: MutableSnapshotFormatDiagnostics, dateContext?: HistoryDateContext): string {
    if (value === null || value === undefined) return 'null';
    if (!isRecord(value)) return scalar(value);
    if (value.kind === 'single') return datedValue(value, semantics, diagnostics, dateContext);
    if (value.kind !== 'range') return scalar(value);
    return [
        `f:${datedValue(value.first, semantics, diagnostics, dateContext)}`,
        `l:${datedValue(value.last, semantics, diagnostics, dateContext)}`,
        `n:${datedValue(value.min, semantics, diagnostics, dateContext)}`,
        `x:${datedValue(value.max, semantics, diagnostics, dateContext)}`,
        `c:${scalar(value.observation_count)}`,
    ].join(';');
}

function mergeAssetEntry(entries: Map<string, AssetDirectoryEntry>, assetIdValue: unknown, values: Partial<AssetDirectoryEntry>): void {
    if (assetIdValue === undefined || assetIdValue === null) return;
    const assetId = scalar(assetIdValue);
    const current = entries.get(assetId) ?? {assetId};
    entries.set(assetId, {
        ...current,
        ...Object.fromEntries(Object.entries(values).filter(([, value]) => value !== undefined && value !== null && value !== '')),
        assetId,
    });
}

function mergeBrokerEntry(entries: Map<string, BrokerDirectoryEntry>, brokerIdValue: unknown, name: unknown): void {
    if (brokerIdValue === undefined || brokerIdValue === null) return;
    const brokerId = scalar(brokerIdValue);
    const current = entries.get(brokerId) ?? {brokerId};
    entries.set(brokerId, {
        ...current,
        ...(name !== undefined && name !== null && name !== '' ? {name} : {}),
        brokerId,
    });
}

function collectDirectories(sections: readonly JsonRecord[], target: unknown, providedDirectory: unknown): EntityDirectory {
    const assets = new Map<string, AssetDirectoryEntry>();
    const brokers = new Map<string, BrokerDirectoryEntry>();
    if (isRecord(providedDirectory)) {
        for (const asset of records(providedDirectory.assets) ?? []) {
            mergeAssetEntry(assets, asset.asset_id, {
                displayName: asset.display_name,
                ticker: asset.ticker,
                isin: asset.isin,
                cusip: asset.cusip,
                sedol: asset.sedol,
                figi: asset.figi,
                other: asset.other_identifiers,
                currency: asset.currency,
                assetType: asset.asset_type,
                quoteBaseQuantity: asset.quote_base_quantity,
            });
        }
        for (const broker of records(providedDirectory.brokers) ?? []) {
            mergeBrokerEntry(brokers, broker.broker_id, broker.display_name);
        }
    }
    for (const section of sections) {
        const componentId = scalar(section.component_id);
        const payload = isRecord(section.payload) ? section.payload : undefined;
        if (!payload) continue;
        if (componentId === 'asset.identity') {
            const identifiers = isRecord(payload.identifiers) ? payload.identifiers : {};
            mergeAssetEntry(assets, payload.asset_id, {
                displayName: payload.display_name,
                ticker: identifiers.ticker,
                isin: identifiers.isin,
                cusip: identifiers.cusip,
                sedol: identifiers.sedol,
                figi: identifiers.figi,
                other: identifiers.other,
                currency: payload.currency,
                assetType: payload.asset_type,
                quoteBaseQuantity: payload.quote_base_quantity,
            });
        }
        const visit = (value: unknown): void => {
            if (Array.isArray(value)) {
                for (const nested of value) visit(nested);
                return;
            }
            if (!isRecord(value)) return;
            if (value.asset_id !== undefined) {
                mergeAssetEntry(assets, value.asset_id, {
                    displayName: value.asset_name ?? value.display_name,
                    ticker: value.asset_ticker,
                    isin: value.asset_isin,
                    cusip: value.asset_cusip,
                    sedol: value.asset_sedol,
                    figi: value.asset_figi,
                    other: value.asset_other,
                    currency: value.asset_currency ?? value.currency,
                    assetType: value.asset_type,
                    quoteBaseQuantity: value.quote_base_quantity,
                });
            }
            if (value.broker_id !== undefined) mergeBrokerEntry(brokers, value.broker_id, value.broker_name ?? value.display_name);
            for (const nested of Object.values(value)) visit(nested);
        };
        visit(payload);
        const positions = records(payload.positions);
        if (positions) {
            for (const position of positions) {
                mergeAssetEntry(assets, position.asset_id, {
                    displayName: position.asset_name,
                    ticker: position.asset_ticker,
                    isin: position.asset_isin,
                    cusip: position.asset_cusip,
                    sedol: position.asset_sedol,
                    figi: position.asset_figi,
                    other: position.asset_other,
                    assetType: position.asset_type,
                });
                mergeBrokerEntry(brokers, position.broker_id, position.broker_name);
            }
        }
        const technicalAssets = records(payload.assets);
        if (technicalAssets) {
            for (const asset of technicalAssets) mergeAssetEntry(assets, asset.asset_id, {});
        }
        mergeAssetEntry(assets, payload.asset_id, {});
    }
    if (isRecord(target) && target.kind === 'asset') mergeAssetEntry(assets, target.asset_id, {});
    if (isRecord(target) && target.kind === 'broker') mergeBrokerEntry(brokers, target.broker_id, undefined);

    const sortedAssets = [...assets.values()].sort((left, right) => left.assetId.localeCompare(right.assetId, undefined, {numeric: true}));
    const sortedBrokers = [...brokers.values()].sort((left, right) => left.brokerId.localeCompare(right.brokerId, undefined, {numeric: true}));
    const assetRefById = new Map(sortedAssets.map((asset, index) => [asset.assetId, `A${index + 1}`]));
    const brokerRefById = new Map(sortedBrokers.map((broker, index) => [broker.brokerId, `B${index + 1}`]));
    const providedFxPairs = isRecord(providedDirectory) ? records(providedDirectory.fx_pairs) : undefined;
    const fxPair = providedFxPairs?.[0] ?? (isRecord(target) && target.kind === 'fx_pair' ? target : undefined);
    const fxRef = fxPair ? 'F1' : undefined;
    const blocks = ['ENTITY DIRECTORY', 'Use refs only to join tables. In user-facing prose use display_name, a clear shortened name, broker name, or FX pair label.'];
    if (sortedAssets.length) {
        const optionalColumns = [
            ['ticker', (asset: AssetDirectoryEntry) => asset.ticker],
            ['isin', (asset: AssetDirectoryEntry) => asset.isin],
            ['cusip', (asset: AssetDirectoryEntry) => asset.cusip],
            ['sedol', (asset: AssetDirectoryEntry) => asset.sedol],
            ['figi', (asset: AssetDirectoryEntry) => asset.figi],
            ['other', (asset: AssetDirectoryEntry) => asset.other],
            ['currency', (asset: AssetDirectoryEntry) => asset.currency],
            ['asset_type', (asset: AssetDirectoryEntry) => asset.assetType],
            ['quote_base_quantity', (asset: AssetDirectoryEntry) => asset.quoteBaseQuantity],
        ] as const;
        const includedColumns = optionalColumns.filter(([, getter]) =>
            sortedAssets.some((asset) => {
                const value = getter(asset);
                return value !== undefined && value !== null && value !== '' && (!Array.isArray(value) || value.length > 0);
            }),
        );
        blocks.push(
            'ASSETS',
            pipeTable(
                ['ref', 'display_name', ...includedColumns.map(([name]) => name)],
                sortedAssets.map((asset) => [assetRefById.get(asset.assetId), asset.displayName ?? 'unavailable', ...includedColumns.map(([, getter]) => getter(asset))]),
            ),
        );
        if (sortedAssets.some((asset) => Number(asset.quoteBaseQuantity) > 1)) {
            blocks.push('PRICE NORMALIZATION', 'Market quotes may be published per N units. Position unit prices are normalized to one unit.');
        }
    }
    if (sortedBrokers.length) {
        blocks.push(
            'BROKERS',
            pipeTable(
                ['ref', 'display_name'],
                sortedBrokers.map((broker) => [brokerRefById.get(broker.brokerId), broker.name ?? 'unavailable']),
            ),
        );
    }
    if (fxRef && fxPair) {
        blocks.push('FX PAIRS', pipeTable(['ref', 'display_name', 'base_currency', 'quote_currency'], [[fxRef, `${scalar(fxPair.base_currency)}/${scalar(fxPair.quote_currency)}`, fxPair.base_currency, fxPair.quote_currency]]));
    }
    blocks.push('');
    return {
        assetRefById,
        brokerRefById,
        fxRef,
        content: blocks.join('\n'),
    };
}

function assetRef(assetId: unknown, directory: EntityDirectory): string {
    if (assetId === undefined) return '';
    if (assetId === null) return 'null';
    const key = scalar(assetId);
    return directory.assetRefById.get(key) ?? `asset_unmapped:${key}`;
}

function brokerRef(brokerId: unknown, directory: EntityDirectory): string {
    if (brokerId === undefined) return '';
    if (brokerId === null) return 'null';
    const key = scalar(brokerId);
    return directory.brokerRefById.get(key) ?? `broker_unmapped:${key}`;
}

function eventEntityRef(entityId: unknown, assetId: unknown, directory: EntityDirectory): string {
    if (assetId !== undefined && assetId !== null) return assetRef(assetId, directory);
    const value = scalar(entityId);
    const assetMatch = /^asset:(.+)$/.exec(value);
    if (assetMatch) return assetRef(assetMatch[1], directory);
    if (value.startsWith('fx:') && directory.fxRef) return directory.fxRef;
    return value;
}

function componentHeader(section: JsonRecord): string {
    return `COMPONENT ${scalar(section.component_id)}`;
}

function targetEntity(target: unknown, directory: EntityDirectory): string {
    if (!isRecord(target)) return 'target';
    if (target.kind === 'asset') return assetRef(target.asset_id, directory);
    if (target.kind === 'fx_pair') return directory.fxRef ?? `${scalar(target.base_currency)}/${scalar(target.quote_currency)}`;
    if (target.kind === 'broker') return brokerRef(target.broker_id, directory);
    return scalar(target.kind) || 'target';
}

function technicalSeries(payload: JsonRecord, directory: EntityDirectory): {readonly entity: string; readonly portfolioWeightRatio: unknown; readonly values: JsonRecord}[] | undefined {
    const assets = records(payload.assets);
    if (assets) {
        return assets.map((asset) => ({
            entity: assetRef(asset.asset_id, directory),
            portfolioWeightRatio: asset.portfolio_weight_ratio,
            values: asset,
        }));
    }
    if (records(payload.buckets)) {
        const entity = payload.asset_id !== undefined ? assetRef(payload.asset_id, directory) : payload.base_currency !== undefined ? (directory.fxRef ?? `${scalar(payload.base_currency)}/${scalar(payload.quote_currency)}`) : 'target';
        return [{entity, portfolioWeightRatio: undefined, values: payload}];
    }
    return undefined;
}

function renderContinuousSeries(payload: JsonRecord, directory: EntityDirectory, diagnostics: MutableSnapshotFormatDiagnostics): string | undefined {
    const series = technicalSeries(payload, directory);
    if (!series) return undefined;
    const gaps = priceSeriesGaps(payload);
    if (!gaps) return undefined;
    const seriesGaps = seriesGapRows(series);
    if (!seriesGaps) return undefined;
    const summaryRows = series.map(({entity, portfolioWeightRatio, values}) => [entity, normalizedRatioPercent(portfolioWeightRatio, diagnostics), firstPresent(values, 'currency', 'quote_currency'), firstPresent(values, 'latest_close', 'latest_rate'), values.latest_date]);
    const bucketRows: unknown[][] = [];
    for (const {entity, values} of series) {
        const buckets = records(values.buckets);
        if (!buckets) return undefined;
        for (const bucket of buckets) {
            if (Number(bucket.observation_count) === 0) {
                diagnostics.empty_temporal_rows_detected += 1;
                diagnostics.empty_temporal_rows_omitted += 1;
                continue;
            }
            diagnostics.temporal_rows_rendered += 1;
            bucketRows.push([
                entity,
                bucket.start_date,
                bucket.end_date,
                bucket.calendar_days,
                bucket.observation_count,
                valueMap(bucket.first, undefined, diagnostics),
                valueMap(bucket.last, undefined, diagnostics),
                valueMap(bucket.minimum, undefined, diagnostics),
                bucket.minimum_date,
                valueMap(bucket.maximum, undefined, diagnostics),
                bucket.maximum_date,
                bucket.return_start_date,
                bucket.simple_return,
                bucket.volatility,
            ]);
        }
    }
    const globalRows = [
        ['price_basis', payload.price_basis],
        ['reason_code', gaps.targetCode],
        ['period_position_leg_count', payload.period_position_leg_count],
        ['period_contributor_asset_count', payload.period_contributor_asset_count],
        ['eligible_asset_count', payload.eligible_asset_count],
        ['covered_asset_count', payload.covered_asset_count],
        ['base_currency', payload.base_currency],
        ['quote_currency', payload.quote_currency],
    ].filter((row) => row[1] !== undefined);
    // E-23: the last price stored before the period, only for no_price_in_period; the columns only when one such row is there
    const withLastPrice = gaps.uncovered.some((asset) => asset.reason_code === 'no_price_in_period');
    const gapRows = gaps.uncovered.map((asset) => [
        assetRef(asset.asset_id, directory),
        normalizedRatioPercent(asset.portfolio_weight_ratio, diagnostics),
        asset.reason_code,
        ...(withLastPrice ? (asset.reason_code === 'no_price_in_period' ? [asset.currency, asset.last_close, asset.last_close_date] : [undefined, undefined, undefined]) : []),
    ]);
    return [
        ...(globalRows.length ? ['SUMMARY', pipeTable(['field', 'value'], globalRows, diagnostics), ...priceSeriesGapMeaningLines(gaps.targetCode ? [gaps.targetCode] : [])] : []),
        'SERIES',
        pipeTable(['entity', 'portfolio_weight_percent', 'currency', 'latest_value', 'latest_date'], summaryRows, diagnostics),
        ...(gapRows.length
            ? [
                  'ASSETS WITHOUT PRICE SERIES',
                  pipeTable(['entity', 'portfolio_weight_percent', 'reason_code', ...(withLastPrice ? ['currency', 'last_price', 'last_price_date'] : [])], gapRows, diagnostics),
                  ...priceSeriesGapMeaningLines(gaps.uncovered.map((asset) => asset.reason_code).filter(isPriceSeriesGapCode)),
              ]
            : []),
        'BUCKETS',
        pipeTable(['entity', 'start', 'end', 'days', 'obs', 'first', 'last', 'min', 'min_date', 'max', 'max_date', 'return_from', 'simple_return', 'volatility'], bucketRows, diagnostics),
        ...(seriesGaps.rows.length ? [seriesGaps.table.title, pipeTable(['entity', 'from', 'to', 'days', seriesGaps.table.lastValue, seriesGaps.table.lastValueDate], seriesGaps.rows, diagnostics), `${seriesGaps.table.key}=${SERIES_GAP_MEANINGS[seriesGaps.table.key]}`] : []),
    ].join('\n');
}

/**
 * Why an eligible asset has no price series in `*.technical_prices` or `asset.ohlc_returns` (E-AI503): the backend's
 * reason codes, each with its local meaning, printed right after the assets it explains. The backend decides the code
 * on the price points it found, never on the asset type; the meanings stay here, as the frontend never takes
 * presentation text from the backend.
 */
export const PRICE_SERIES_GAP_MEANINGS = {
    no_stored_price: 'no price is stored for this asset up to the end of the period, so it has no price series, return or price-based indicator in the technical data; its value in the positions comes from its last trade or its cost (valuation_source); missing data, not a zero',
    mixed_price_currencies:
        'the prices stored for this asset are not all in one currency, so they do not form a price series in the technical data: no return or price-based indicator for it here; its value in the positions still comes from its latest stored price or a later trade, converted (valuation_source); missing data, not a zero',
    no_price_in_period:
        'prices are stored for this asset, but none inside the period: last_price is the last one, on last_price_date; so it has no price series, return or price-based indicator in the technical data; its value in the positions still comes from its latest stored price or a later trade, converted (valuation_source); missing data, not a zero',
} as const satisfies Readonly<Record<string, string>>;

/**
 * The meaning of a gap table (E-23), printed once right after it: `PRICE GAPS` for the prices of assets, `RATE GAPS`
 * for an FX pair. A gap is a run of whole empty buckets with a market-open day, merged by the backend, which also
 * gives the last value stored before it; the meanings stay here, as the frontend never takes presentation text from
 * the backend.
 */
export const SERIES_GAP_MEANINGS = {
    price_gap: 'a span of whole buckets with no stored price while markets were open, merged: last_price is the last price stored before it, on last_price_date (empty when none is stored before it); missing data, not a zero, and not proof that the price stayed the same',
    rate_gap: 'a span of whole buckets with no stored rate while markets were open, merged: last_rate is the last rate stored before it, on last_rate_date (empty when none is stored before it); missing data, not a zero, and not proof that the rate stayed the same',
} as const satisfies Readonly<Record<string, string>>;

type PriceSeriesGapCode = keyof typeof PRICE_SERIES_GAP_MEANINGS;

function isPriceSeriesGapCode(value: unknown): value is PriceSeriesGapCode {
    return typeof value === 'string' && Object.hasOwn(PRICE_SERIES_GAP_MEANINGS, value);
}

/** One `<code>=<meaning>` line per distinct code, sorted by code. */
function priceSeriesGapMeaningLines(codes: readonly PriceSeriesGapCode[]): string[] {
    return [...new Set(codes)].sort().map((code) => `${code}=${PRICE_SERIES_GAP_MEANINGS[code]}`);
}

interface PriceSeriesGaps {
    /** `asset.ohlc_returns` without a series: why; undefined when it has one, and in every other component. */
    readonly targetCode: PriceSeriesGapCode | undefined;
    /** `*.technical_prices`: the eligible assets without a series, in payload order. */
    readonly uncovered: readonly JsonRecord[];
}

/** Which gap table a series' gaps go to, and its last-value columns (E-23). */
const SERIES_GAP_TABLES = {
    price_gaps: {key: 'price_gap', title: 'PRICE GAPS', lastValue: 'last_price', lastValueDate: 'last_price_date'},
    rate_gaps: {key: 'rate_gap', title: 'RATE GAPS', lastValue: 'last_rate', lastValueDate: 'last_rate_date'},
} as const;

type SeriesGapTable = (typeof SERIES_GAP_TABLES)[keyof typeof SERIES_GAP_TABLES];

function isSeriesGapRecord(gap: JsonRecord): boolean {
    return typeof gap.start_date === 'string' && typeof gap.end_date === 'string' && typeof gap.calendar_days === 'number' && (gap.last_value === null || typeof gap.last_value === 'number') && (gap.last_value_date === null || typeof gap.last_value_date === 'string');
}

/**
 * The gap rows of the series (E-23), in series order, or undefined for a gap list this renderer does not know: the
 * section then goes through the generic renderer. A gap without a value stored before it gets empty cells
 * (`undefined`, never `null`): none, rather than unavailable.
 */
function seriesGapRows(series: readonly {readonly entity: string; readonly values: JsonRecord}[]): {readonly table: SeriesGapTable; readonly rows: unknown[][]} | undefined {
    let table: SeriesGapTable = SERIES_GAP_TABLES.price_gaps;
    const rows: unknown[][] = [];
    for (const {entity, values} of series) {
        for (const field of ['price_gaps', 'rate_gaps'] as const) {
            if (values[field] === undefined) continue;
            const gaps = records(values[field]);
            if (!gaps || !gaps.every(isSeriesGapRecord)) return undefined;
            table = SERIES_GAP_TABLES[field];
            for (const gap of gaps) rows.push([entity, gap.start_date, gap.end_date, gap.calendar_days, gap.last_value ?? undefined, gap.last_value_date ?? undefined]);
        }
    }
    return {table, rows};
}

/** A continuous series' gaps, or undefined for a code or a list this renderer does not know: the section then goes through the generic renderer, with no meaning invented. */
function priceSeriesGaps(payload: JsonRecord): PriceSeriesGaps | undefined {
    const uncovered = payload.uncovered_assets === undefined ? [] : records(payload.uncovered_assets);
    if (!uncovered || !uncovered.every((asset) => isPriceSeriesGapCode(asset.reason_code))) return undefined;
    const code = payload.reason_code;
    if (code === undefined || code === null) return {targetCode: undefined, uncovered};
    return isPriceSeriesGapCode(code) ? {targetCode: code, uncovered} : undefined;
}

interface IndicatorEntity {
    readonly entity: string;
    readonly indicators: readonly JsonRecord[];
}

function indicatorEntities(payload: JsonRecord, target: unknown, directory: EntityDirectory): IndicatorEntity[] | undefined {
    const assets = records(payload.assets);
    if (assets) {
        const entities: IndicatorEntity[] = [];
        for (const asset of assets) {
            const indicators = records(asset.indicators);
            if (!indicators) return undefined;
            entities.push({
                entity: assetRef(asset.asset_id, directory),
                indicators,
            });
        }
        return entities;
    }
    const indicators = records(payload.indicators);
    return indicators
        ? [
              {
                  entity: targetEntity(target, directory),
                  indicators,
              },
          ]
        : undefined;
}

function signalDefinition(indicator: JsonRecord): JsonRecord {
    return {
        signal_code: indicator.signal_code,
        semantic_id: indicator.semantic_id,
        semantic_description: indicator.semantic_description,
        category: indicator.category,
    };
}

function indicatorInstanceDefinition(indicator: JsonRecord): unknown {
    const columns = records(indicator.columns);
    if (!columns) return undefined;
    return {
        instance_id: indicator.instance_id,
        temporal_class: indicator.temporal_class,
        columns: columns.map(({latest: _latest, ...column}) => column),
    };
}

function outputNumberSemantics(column: JsonRecord): PromptNumberSemantics {
    return {
        minimum: typeof column.minimum === 'number' ? column.minimum : undefined,
        maximum: typeof column.maximum === 'number' ? column.maximum : undefined,
    };
}

/**
 * 78 L7: the Signal instances a Compact history does not list, as the backend sorted them (the coverage's order), or
 * undefined when there are none — Standard and Full carry null, and then no line is printed.
 */
function compactUnlistedIds(value: unknown): string | undefined {
    if (!Array.isArray(value) || value.length === 0 || !value.every((id) => typeof id === 'string' && id.length > 0)) return undefined;
    return value.join(', ');
}

function renderIndicators(
    componentId: string,
    payload: JsonRecord,
    target: unknown,
    directory: EntityDirectory,
    samplingByInstance: ReadonlyMap<string, IndicatorSampling>,
    historyLimit: number | undefined,
    signalMetrics: SnapshotSignalMetric[],
    diagnostics: MutableSnapshotFormatDiagnostics,
): string | undefined {
    const entities = indicatorEntities(payload, target, directory);
    if (!entities) return undefined;
    const bySignal = new Map<
        string,
        {
            readonly definition: JsonRecord;
            readonly signature: string;
            readonly instances: Map<
                string,
                {
                    readonly definition: JsonRecord;
                    readonly signature: string;
                    readonly entities: {
                        readonly entity: string;
                        readonly portfolioWeightRatio: unknown;
                        readonly technicalNormalizedWeightRatio: unknown;
                        readonly indicator: JsonRecord;
                    }[];
                }
            >;
        }
    >();
    for (const entity of entities) {
        for (const indicator of entity.indicators) {
            const signalCode = scalar(indicator.signal_code);
            const instanceId = scalar(indicator.instance_id);
            const definition = signalDefinition(indicator);
            const signature = JSON.stringify(normalizeJsonSafeValue(definition));
            let signal = bySignal.get(signalCode);
            if (signal && signal.signature !== signature) return undefined;
            if (!signal) {
                signal = {
                    definition,
                    signature,
                    instances: new Map(),
                };
                bySignal.set(signalCode, signal);
            }
            const instanceDefinition = indicatorInstanceDefinition(indicator);
            if (!isRecord(instanceDefinition)) return undefined;
            const instanceSignature = JSON.stringify(normalizeJsonSafeValue(instanceDefinition));
            const existingInstance = signal.instances.get(instanceId);
            if (existingInstance && existingInstance.signature !== instanceSignature) return undefined;
            if (existingInstance)
                existingInstance.entities.push({
                    entity: entity.entity,
                    portfolioWeightRatio: indicator.portfolio_weight_ratio,
                    technicalNormalizedWeightRatio: indicator.technical_normalized_weight_ratio,
                    indicator,
                });
            else {
                signal.instances.set(instanceId, {
                    definition: instanceDefinition,
                    signature: instanceSignature,
                    entities: [
                        {
                            entity: entity.entity,
                            portfolioWeightRatio: indicator.portfolio_weight_ratio,
                            technicalNormalizedWeightRatio: indicator.technical_normalized_weight_ratio,
                            indicator,
                        },
                    ],
                });
            }
        }
    }

    const instanceCount = [...bySignal.values()].reduce((total, signal) => total + signal.instances.size, 0);
    const globalRows = [
        ['period_position_leg_count', payload.period_position_leg_count],
        ['period_contributor_asset_count', payload.period_contributor_asset_count],
        ['eligible_asset_count', payload.eligible_asset_count],
        ['covered_asset_count', payload.covered_asset_count],
        ['eligible_portfolio_weight_percent', normalizedRatioPercent(payload.eligible_portfolio_weight_ratio, diagnostics)],
        ['covered_portfolio_weight_percent', normalizedRatioPercent(payload.covered_portfolio_weight_ratio, diagnostics)],
        ['covered_weight_ratio_percent', normalizedRatioPercent(payload.covered_weight_ratio, diagnostics)],
        ['entity_count', entities.length > 1 ? entities.length : undefined],
        ['signal_count', bySignal.size],
        ['signal_instance_count', instanceCount],
    ].filter((row) => row[1] !== undefined);
    const blocks: string[] = [];
    if (globalRows.length) blocks.push('SUMMARY', pipeTable(['field', 'value'], globalRows, diagnostics));
    blocks.push(
        'HISTORY SEMANTICS',
        historyLimit === undefined
            ? 'indicator_history=all nonempty source buckets; period_summary=full exported period'
            : `indicator_history=uniform sample across nonempty source buckets; rendered_limit_per_entity_instance=${historyLimit}; period_summary=full exported period; use Full for every source bucket`,
        'indicator_entity_status=only non-ok entity-instance results are listed; omitted entity-instance statuses are ok',
    );
    const unlistedInstances = compactUnlistedIds(payload.compact_unlisted_instance_ids);
    if (unlistedInstances) {
        blocks.push(
            `compact_signal_set=reduced at Compact detail; signal instances not listed in this component: ${unlistedInstances}; indicator_entity_status covers the listed instances only; for the instances not listed, read the status in technical_coverage; their events are not listed either; use Standard or Full for all of them`,
        );
    }
    if (payload.covered_asset_count !== undefined) {
        blocks.push('WEIGHT SEMANTICS', "portfolio_weight_percent and *_portfolio_weight_percent use gross absolute open-position market value. technical_normalized_weight_percent sums to 100% across each signal instance's covered technical universe.");
    }

    let signalIndex = 0;
    for (const signal of bySignal.values()) {
        signalIndex += 1;
        const definition = signal.definition;
        const outputDefinitions = new Map<string, {readonly column: JsonRecord; readonly instances: string[]}>();
        for (const [instanceId, instance] of signal.instances) {
            const columns = records(instance.definition.columns);
            if (!columns) return undefined;
            for (const column of columns) {
                const outputSignature = JSON.stringify(normalizeJsonSafeValue(column));
                const existing = outputDefinitions.get(outputSignature);
                if (existing) existing.instances.push(instanceId);
                else outputDefinitions.set(outputSignature, {column, instances: [instanceId]});
            }
        }
        const instanceEntries = [...signal.instances.entries()];
        const includeEntityCount = instanceEntries.some(([, instance]) => instance.entities.length > 1);
        const definitionBlock = [
            `SIGNAL ${signalIndex}`,
            pipeTable(['signal_code', 'category', 'semantic_id', 'semantic_description', 'instance_count'], [[definition.signal_code, definition.category, definition.semantic_id, definition.semantic_description, signal.instances.size]], diagnostics),
            'INSTANCES',
            pipeTable(
                ['instance_id', 'temporal_class', 'bucket_count', 'rendered_history_limit', 'history_selection', ...(includeEntityCount ? ['entity_count'] : [])],
                instanceEntries.map(([instanceId, instance]) => {
                    const sampling = samplingByInstance.get(instanceId);
                    return [instanceId, sampling?.temporalClass ?? instance.definition.temporal_class, sampling?.bucketCount, historyLimit ?? 'all', historyLimit === undefined ? 'all_nonempty_buckets' : 'uniform_across_nonempty_buckets', ...(includeEntityCount ? [instance.entities.length] : [])];
                }),
                diagnostics,
            ),
            'OUTPUT DEFINITIONS',
            (() => {
                const includeBounds = [...outputDefinitions.values()].some(({column}) => column.minimum !== undefined || column.maximum !== undefined);
                return pipeTable(
                    ['instances', 'column_key', 'output_key', 'component', 'unit', 'kind', 'aggregation_profile', ...(includeBounds ? ['minimum', 'maximum'] : []), 'semantic_id', 'semantic_description'],
                    [...outputDefinitions.values()].map(({column, instances}) => [
                        instances.join(','),
                        column.column_key,
                        column.output_key,
                        column.component,
                        column.unit,
                        column.kind,
                        column.aggregation_profile,
                        ...(includeBounds ? [column.minimum, column.maximum] : []),
                        column.semantic_id,
                        column.semantic_description,
                    ]),
                    diagnostics,
                    {table: 'OUTPUT DEFINITIONS', component: componentId},
                );
            })(),
        ].join('\n');
        blocks.push(definitionBlock);
        let summaryChars = 0;
        let historyChars = 0;
        let historyRowCount = 0;
        let sourceHistoryRowCount = 0;
        for (const [instanceId, instance] of signal.instances) {
            const columns = records(instance.definition.columns);
            if (!columns) return undefined;
            const columnKeys = columns.map((column) => scalar(column.column_key));
            const statusRows = instance.entities
                .filter((entity) => entity.indicator.result_status !== undefined && (entity.indicator.result_status !== 'ok' || entity.indicator.partial_reason_code !== null))
                .map((entity) => [entity.entity, entity.indicator.result_status, entity.indicator.partial_reason_code]);
            const summaryRows: unknown[][] = [];
            const historyRows: unknown[][] = [];
            for (const entity of instance.entities) {
                const indicatorColumns = records(entity.indicator.columns);
                const periodSummary = isRecord(entity.indicator.period_summary) ? entity.indicator.period_summary : undefined;
                const rows = records(entity.indicator.rows);
                if (!indicatorColumns || !periodSummary || !rows) return undefined;
                const latestByColumn = new Map(indicatorColumns.map((column) => [scalar(column.column_key), column.latest]));
                const columnByKey = new Map(indicatorColumns.map((column) => [scalar(column.column_key), column]));
                for (const columnKey of columnKeys) {
                    const semantics = outputNumberSemantics(columnByKey.get(columnKey) ?? {});
                    summaryRows.push([
                        entity.entity,
                        normalizedRatioPercent(entity.portfolioWeightRatio, diagnostics),
                        normalizedRatioPercent(entity.technicalNormalizedWeightRatio, diagnostics),
                        columnKey,
                        datedValue(latestByColumn.get(columnKey), semantics, diagnostics),
                        indicatorCell(periodSummary[columnKey], semantics, diagnostics),
                    ]);
                }
                const nonemptyRows: JsonRecord[] = [];
                for (const row of rows) {
                    if (Number(row.observation_count) === 0) {
                        diagnostics.empty_temporal_rows_detected += 1;
                        diagnostics.empty_temporal_rows_omitted += 1;
                        continue;
                    }
                    nonemptyRows.push(row);
                }
                const renderedRows = sampleIndicatorHistoryRows(nonemptyRows, historyLimit);
                const declaredSourceRows = Number(entity.indicator.source_nonempty_row_count);
                const sourceRows = Number.isInteger(declaredSourceRows) && declaredSourceRows >= nonemptyRows.length ? declaredSourceRows : nonemptyRows.length;
                sourceHistoryRowCount += sourceRows;
                diagnostics.indicator_history_rows_sampled_out += sourceRows - renderedRows.length;
                for (const row of renderedRows) {
                    diagnostics.temporal_rows_rendered += 1;
                    const cells = isRecord(row.cells) ? row.cells : undefined;
                    if (!cells) return undefined;
                    const dateContext = {start: scalar(row.start_date), end: scalar(row.end_date)};
                    historyRows.push([entity.entity, row.start_date, row.end_date, row.calendar_days, row.observation_count, ...columnKeys.map((columnKey) => indicatorCell(cells[columnKey], outputNumberSemantics(columnByKey.get(columnKey) ?? {}), diagnostics, dateContext))]);
                }
            }
            const summaryBlock = [
                `INSTANCE ${instanceId}`,
                ...(statusRows.length ? ['ENTITY STATUS', pipeTable(['entity', 'result_status', 'partial_reason_code'], statusRows, diagnostics)] : []),
                'PERIOD SUMMARY',
                pipeTable(['entity', 'portfolio_weight_percent', 'technical_normalized_weight_percent', 'column_key', 'latest', 'period_summary'], summaryRows, diagnostics, {table: 'PERIOD SUMMARY', component: componentId}),
            ].join('\n');
            const historyBlock = ['HISTORY', pipeTable(['entity', 'start', 'end', 'days', 'obs', ...columnKeys], historyRows, diagnostics)].join('\n');
            summaryChars += summaryBlock.length;
            historyChars += historyBlock.length;
            historyRowCount += historyRows.length;
            blocks.push(summaryBlock, historyBlock);
        }
        signalMetrics.push({
            component_id: componentId,
            kind: 'indicator',
            signal_code: scalar(definition.signal_code),
            instance_count: signal.instances.size,
            history_row_count: historyRowCount,
            source_history_row_count: sourceHistoryRowCount,
            sampled_history_row_count: sourceHistoryRowCount - historyRowCount,
            history_chars: historyChars,
            event_count: 0,
            event_chars: 0,
            definition_chars: definitionBlock.length,
            summary_chars: summaryChars,
        });
    }
    return blocks.join('\n');
}

function renderEvents(componentId: string, payload: JsonRecord, directory: EntityDirectory, signalMetrics: SnapshotSignalMetric[], diagnostics: MutableSnapshotFormatDiagnostics): string | undefined {
    const buckets = records(payload.buckets);
    const summaries = records(payload.selection_summaries);
    if (!buckets || !summaries) return undefined;
    const bucketRows: unknown[][] = [];
    const signalGroups = new Map<
        string,
        {
            readonly definitions: Map<string, {readonly id: string; readonly event: JsonRecord; readonly valueKeys: readonly string[]}>;
            readonly definitionByAnnotation: Map<string, string>;
            readonly events: unknown[][];
            readonly annotationKeys: Set<string>;
        }
    >();
    const signalByAnnotation = new Map<string, string>();
    let definitionIndex = 0;
    for (const [bucketIndex, bucket] of buckets.entries()) {
        const events = records(bucket.events);
        if (!events) return undefined;
        const bucketId = bucketIndex + 1;
        if (Number(bucket.event_count) > 0) bucketRows.push([bucketId, bucket.start_date, bucket.end_date, bucket.calendar_days, bucket.event_count]);
        for (const event of events) {
            const signalCode = scalar(event.signal_code);
            const annotationKey = scalar(event.key);
            const valueKeys = isRecord(event.values) ? Object.keys(event.values).sort() : [];
            const definitionSignature = JSON.stringify(
                normalizeJsonSafeValue({
                    annotation_key: event.key,
                    annotation_type: event.annotation_type,
                    semantic_description: event.semantic_description,
                    value_keys: valueKeys,
                }),
            );
            let group = signalGroups.get(signalCode);
            if (!group) {
                group = {definitions: new Map(), definitionByAnnotation: new Map(), events: [], annotationKeys: new Set()};
                signalGroups.set(signalCode, group);
            }
            let definition = group.definitions.get(definitionSignature);
            if (!definition) {
                definitionIndex += 1;
                definition = {id: `E${definitionIndex}`, event, valueKeys};
                group.definitions.set(definitionSignature, definition);
            }
            group.annotationKeys.add(annotationKey);
            group.definitionByAnnotation.set(annotationKey, definition.id);
            signalByAnnotation.set(annotationKey, signalCode);
            group.events.push([bucketId, definition.id, eventEntityRef(event.entity_id, event.asset_id, directory), event.date, event.direction, valueList(event.values, definition.valueKeys, isRecord(event.value_bounds) ? event.value_bounds : undefined, diagnostics)]);
        }
    }
    for (const summary of summaries) {
        const annotationKey = scalar(summary.annotation_key);
        if (!signalByAnnotation.has(annotationKey)) signalByAnnotation.set(annotationKey, 'UNKNOWN');
    }
    const summaryRows = [
        ['detected_event_count', payload.detected_event_count],
        ['exported_event_count', payload.exported_event_count],
        ['bucket_count', buckets.length],
        ['signal_count', signalGroups.size],
    ];
    const blocks = ['SUMMARY', pipeTable(['field', 'value'], summaryRows, diagnostics)];
    const unlistedEventInstances = compactUnlistedIds(payload.compact_unlisted_event_instance_ids);
    if (unlistedEventInstances) {
        // 78 R2: `bozze-AIX.md` §10, the sentence on the counts added (the SUMMARY's event counts cover the listed instances only)
        blocks.push(`compact_signal_set=reduced at Compact detail; events of these signal instances are not listed: ${unlistedEventInstances}; the counts above do not include their events; for them, no event row does not mean that no event happened; use Standard or Full for all of them`);
    }
    blocks.push('BUCKETS', pipeTable(['bucket_id', 'start', 'end', 'days', 'event_count'], bucketRows, diagnostics));
    let signalIndex = 0;
    for (const [signalCode, group] of signalGroups) {
        signalIndex += 1;
        const signalSummaries = summaries.filter((summary) => signalByAnnotation.get(scalar(summary.annotation_key)) === signalCode);
        const definitionBlock = [
            `SIGNAL EVENTS ${signalIndex}`,
            pipeTable(['signal_code'], [[signalCode]], diagnostics),
            'ANNOTATION DEFINITIONS',
            pipeTable(
                ['definition_id', 'annotation_key', 'annotation_type', 'value_fields', 'semantic_description'],
                [...group.definitions.values()].map(({id, event, valueKeys}) => [id, event.key, event.annotation_type, valueKeys.join(','), event.semantic_description]),
                diagnostics,
            ),
        ].join('\n');
        const eventsBlock = ['EVENTS', pipeTable(['bucket_id', 'definition_id', 'entity_ref', 'date', 'direction', 'values_in_definition_order'], group.events, diagnostics)].join('\n');
        const selectionBlock = [
            'SELECTION',
            pipeTable(
                ['entity', 'definition_id', 'detected', 'recent_window', 'exported', 'selection_applied', 'detected_from', 'detected_to', 'exported_from', 'exported_to', 'up', 'down'],
                signalSummaries.map((summary) => [
                    eventEntityRef(summary.entity_id, undefined, directory),
                    group.definitionByAnnotation.get(scalar(summary.annotation_key)) ?? summary.annotation_key,
                    summary.detected_count,
                    summary.recent_window_count,
                    summary.exported_count,
                    summary.selection_applied,
                    summary.oldest_detected_event_date,
                    summary.newest_detected_event_date,
                    summary.oldest_exported_event_date,
                    summary.newest_exported_event_date,
                    summary.upward_count,
                    summary.downward_count,
                ]),
                diagnostics,
            ),
        ].join('\n');
        blocks.push(definitionBlock, eventsBlock, selectionBlock);
        signalMetrics.push({
            component_id: componentId,
            kind: 'event',
            signal_code: signalCode,
            instance_count: 0,
            history_row_count: 0,
            source_history_row_count: 0,
            sampled_history_row_count: 0,
            history_chars: 0,
            event_count: group.events.length,
            event_chars: eventsBlock.length,
            definition_chars: definitionBlock.length,
            summary_chars: selectionBlock.length,
        });
    }
    return blocks.join('\n');
}

function renderBreadth(payload: JsonRecord, diagnostics: MutableSnapshotFormatDiagnostics): string | undefined {
    const states = records(payload.states);
    if (!states) return undefined;
    return [
        'SUMMARY',
        pipeTable(
            ['period_position_leg_count', 'period_contributor_asset_count', 'eligible_asset_count', 'covered_asset_count', 'eligible_portfolio_weight_percent', 'covered_portfolio_weight_percent', 'covered_weight_ratio_percent'],
            [
                [
                    payload.period_position_leg_count,
                    payload.period_contributor_asset_count,
                    payload.eligible_asset_count,
                    payload.covered_asset_count,
                    normalizedRatioPercent(payload.eligible_portfolio_weight_ratio, diagnostics),
                    normalizedRatioPercent(payload.covered_portfolio_weight_ratio, diagnostics),
                    normalizedRatioPercent(payload.covered_weight_ratio, diagnostics),
                ],
            ],
            diagnostics,
        ),
        'WEIGHT SEMANTICS',
        'portfolio_weight_percent and *_portfolio_weight_percent use gross absolute open-position market value. technical_normalized_weight_percent sums to 100% across each covered signal/output universe.',
        'STATES',
        pipeTable(
            ['signal_code', 'output_key', 'state', 'covered_asset_count', 'covered_portfolio_weight_percent', 'unweighted_count', 'unweighted_ratio_percent', 'technical_normalized_weight_percent'],
            states.map((state) => [
                state.signal_code,
                state.output_key,
                state.state,
                state.covered_asset_count,
                normalizedRatioPercent(state.covered_portfolio_weight_ratio, diagnostics),
                state.unweighted_count,
                normalizedRatioPercent(state.unweighted_ratio, diagnostics),
                normalizedRatioPercent(state.technical_normalized_weight_ratio, diagnostics),
            ]),
            diagnostics,
        ),
    ].join('\n');
}

const DIRECTORY_IDENTITY_FIELDS = new Set(['asset_name', 'asset_ticker', 'asset_isin', 'asset_cusip', 'asset_sedol', 'asset_figi', 'asset_other', 'asset_type', 'broker_name', 'opening_broker_name']);
const ALREADY_SCALED_PERCENT_FIELDS = new Set([
    'allocation_percent',
    'nav_weight_percent',
    'largest_position_weight_percent',
    'broker_largest_position_weight_percent',
    'portfolio_largest_position_weight_percent',
    'largest_position_weight_delta_percent',
    'broker_share_of_portfolio_market_value_percent',
    'natr_14_percent',
    'ppo_12_26_9_percent',
    'roc_20_percent',
    'percent',
]);
const NORMALIZED_RATIO_FIELDS = new Set([
    'weight',
    'portfolio_weight_ratio',
    'technical_normalized_weight_ratio',
    'eligible_portfolio_weight_ratio',
    'covered_portfolio_weight_ratio',
    'covered_weight_ratio',
    'eligible_current_scope_weight_ratio',
    'covered_current_scope_weight_ratio',
    'excluded_current_scope_weight_ratio',
    'coverage_ratio',
    'return_1m_ratio',
    'return_3m_ratio',
    'return_30d_ratio',
    'return_91d_ratio',
    'return_period_ratio',
    'daily_return_volatility_ratio',
    'current_drawdown_ratio',
    'maximum_drawdown_ratio',
    'maximum_drawdown_recovered_ratio',
    'remaining_to_peak_ratio',
    'range_position_ratio',
    'distance_to_min_ratio',
    'distance_to_max_ratio',
    'value_ratio',
    // 78 L8a: the risk evidence of today's holdings (portfolio.risk_concentration, portfolio.tail_risk)
    'weight_ratio',
    'risk_share_ratio',
    'portfolio_volatility_ratio',
    'cash_weight_ratio',
    'excluded_weight_ratio',
    'value_at_risk_loss_ratio',
    'expected_shortfall_loss_ratio',
    'worst_window_return_ratio',
    // 78 L8b: the risk share threshold of portfolio.correlated_pairs (a correlation is not a ratio: it stays a number)
    'min_risk_share_ratio',
    // 78 R4: the recent volatility beside the long one (portfolio.recent_volatility), and its reading threshold
    'portfolio_long_volatility_ratio',
    'portfolio_recent_volatility_ratio',
    'long_volatility_ratio',
    'recent_volatility_ratio',
    'noise_reading_threshold_ratio',
]);
const SIGNED_NORMALIZED_RATIO_FIELDS = new Set(['current_drawdown_ratio', 'maximum_drawdown_ratio']);
// 78 L8a: a holding's share of risk can pass 100% or go below 0 (it moves against the others); an annualized volatility can
// pass 100%; the worst 30-day window keeps its sign and may be a gain.
// 78 R4: the recent and long volatilities are annualized too.
const UNBOUNDED_NORMALIZED_RATIO_FIELDS = new Set([
    'remaining_to_peak_ratio',
    'distance_to_min_ratio',
    'distance_to_max_ratio',
    'risk_share_ratio',
    'portfolio_volatility_ratio',
    'worst_window_return_ratio',
    'portfolio_long_volatility_ratio',
    'portfolio_recent_volatility_ratio',
    'long_volatility_ratio',
    'recent_volatility_ratio',
]);
const MONETARY_RESIDUAL_FIELDS = new Set(['period_other_result', 'reconciliation_diff', 'residual']);
/** Leaves whose value names a payload field (`unavailable[].field`, `missing_fields`), not free text. */
const FIELD_REFERENCE_KEYS: ReadonlySet<string> = new Set(['field', 'missing_fields']);

const PUBLIC_RATIO_FIELD_NAMES: Readonly<Record<string, string>> = {
    portfolio_weight_ratio: 'portfolio_weight_percent',
    technical_normalized_weight_ratio: 'technical_normalized_weight_percent',
    eligible_portfolio_weight_ratio: 'eligible_portfolio_weight_percent',
    covered_portfolio_weight_ratio: 'covered_portfolio_weight_percent',
    covered_weight_ratio: 'covered_weight_ratio_percent',
    eligible_current_scope_weight_ratio: 'eligible_current_scope_weight_percent',
    covered_current_scope_weight_ratio: 'covered_current_scope_weight_percent',
    excluded_current_scope_weight_ratio: 'excluded_current_scope_weight_percent',
    coverage_ratio: 'coverage_percent',
    return_1m_ratio: 'return_1m_percent',
    return_3m_ratio: 'return_3m_percent',
    return_30d_ratio: 'return_30d_percent',
    return_91d_ratio: 'return_91d_percent',
    return_period_ratio: 'return_period_percent',
    daily_return_volatility_ratio: 'daily_return_volatility_percent',
    current_drawdown_ratio: 'current_drawdown_percent',
    maximum_drawdown_ratio: 'maximum_drawdown_percent',
    maximum_drawdown_recovered_ratio: 'maximum_drawdown_recovered_percent',
    remaining_to_peak_ratio: 'remaining_to_peak_percent',
    range_position_ratio: 'range_position_percent',
    distance_to_min_ratio: 'distance_to_min_percent',
    distance_to_max_ratio: 'distance_to_max_percent',
    value_ratio: 'value_percent',
    // 78 L8a: «loss» where the number is a loss written as a positive number, «return» where it keeps its sign.
    weight_ratio: 'weight_percent',
    risk_share_ratio: 'risk_share_percent',
    portfolio_volatility_ratio: 'portfolio_volatility_annualized_percent',
    cash_weight_ratio: 'cash_weight_percent',
    excluded_weight_ratio: 'excluded_weight_percent',
    value_at_risk_loss_ratio: 'value_at_risk_loss_percent',
    expected_shortfall_loss_ratio: 'expected_shortfall_loss_percent',
    worst_window_return_ratio: 'worst_window_return_percent',
    min_risk_share_ratio: 'min_risk_share_percent',
    // 78 R4
    portfolio_long_volatility_ratio: 'portfolio_long_volatility_annualized_percent',
    portfolio_recent_volatility_ratio: 'portfolio_recent_volatility_annualized_percent',
    long_volatility_ratio: 'long_volatility_annualized_percent',
    recent_volatility_ratio: 'recent_volatility_annualized_percent',
    noise_reading_threshold_ratio: 'noise_reading_threshold_percent',
};

function finalPathKey(path: string): string {
    return path.slice(path.lastIndexOf('.') + 1);
}

function decimalTimesOneHundred(value: number | string): string {
    const raw = typeof value === 'number' ? plainDecimal(value) : value;
    if (!/^-?\d+(?:\.\d+)?$/.test(raw)) return raw;
    const negative = raw.startsWith('-');
    const unsigned = negative ? raw.slice(1) : raw;
    const [integer, fraction = ''] = unsigned.split('.');
    const digits = `${integer}${fraction}`;
    const decimalIndex = integer.length + 2;
    const expanded = decimalIndex >= digits.length ? `${digits}${'0'.repeat(decimalIndex - digits.length)}` : decimalIndex <= 0 ? `0.${'0'.repeat(-decimalIndex)}${digits}` : `${digits.slice(0, decimalIndex)}.${digits.slice(decimalIndex)}`;
    return `${negative ? '-' : ''}${expanded}`;
}

function normalizedRatioPercent(value: unknown, diagnostics: MutableSnapshotFormatDiagnostics): string | undefined {
    if (value === undefined) return undefined;
    if (value === null) return 'null';
    if (typeof value !== 'number' && (typeof value !== 'string' || !/^-?\d+(?:\.\d+)?$/.test(value))) return scalar(value);
    diagnostics.normalized_ratio_percent_values += 1;
    return `${formatPromptNumberWithDiagnostics(decimalTimesOneHundred(value), {minimum: 0, maximum: 100}, diagnostics)}%`;
}

function percentageValue(path: string, value: unknown, diagnostics: MutableSnapshotFormatDiagnostics): string | undefined {
    const key = finalPathKey(path);
    const normalizedRatio = NORMALIZED_RATIO_FIELDS.has(key);
    if (!normalizedRatio && key !== 'percent' && !key.endsWith('_percent')) return undefined;
    if (value === null || value === undefined) return scalar(value);
    if (typeof value !== 'number' && (typeof value !== 'string' || !/^-?\d+(?:\.\d+)?$/.test(value))) return scalar(value);
    const alreadyScaled = ALREADY_SCALED_PERCENT_FIELDS.has(key);
    if (alreadyScaled) diagnostics.already_scaled_percent_values += 1;
    else diagnostics.normalized_ratio_percent_values += 1;
    const percent = alreadyScaled ? value : decimalTimesOneHundred(value);
    const bounds = !normalizedRatio ? {} : SIGNED_NORMALIZED_RATIO_FIELDS.has(key) ? {minimum: -100, maximum: 0} : UNBOUNDED_NORMALIZED_RATIO_FIELDS.has(key) ? {} : {minimum: 0, maximum: 100};
    return `${formatPromptNumberWithDiagnostics(percent, bounds, diagnostics)}%`;
}

function genericFieldName(path: string): string {
    const key = finalPathKey(path);
    if (key === 'asset_id' || key.endsWith('_asset_id')) return `${path.slice(0, -2)}ref`;
    if (key === 'broker_id' || key.endsWith('_broker_id')) return `${path.slice(0, -2)}ref`;
    if (key === 'asset_ids') return `${path.slice(0, -3)}refs`;
    if (key === 'broker_ids' || key === 'broker_scope') return `${path.slice(0, -key.length)}broker_refs`;
    if (path === 'entity_id' || path.endsWith('.entity_id')) return `${path.slice(0, -2)}ref`;
    if (PUBLIC_RATIO_FIELD_NAMES[key]) return `${path.slice(0, -key.length)}${PUBLIC_RATIO_FIELD_NAMES[key]}`;
    if (key === 'weight') return `${path.slice(0, -key.length)}weight_percent`;
    return path;
}

function isMonetaryResidualPath(path: string): boolean {
    const segments = path.split('.');
    return segments.some((segment) => MONETARY_RESIDUAL_FIELDS.has(segment));
}

function genericLeaf(path: string, value: unknown, directory: EntityDirectory, diagnostics: MutableSnapshotFormatDiagnostics, semantics: PromptNumberSemantics = {}): string {
    const key = finalPathKey(path);
    // A field reference names a column by the same public name the column is printed with.
    if (FIELD_REFERENCE_KEYS.has(key) && typeof value === 'string' && PUBLIC_RATIO_FIELD_NAMES[value]) return PUBLIC_RATIO_FIELD_NAMES[value];
    if (key === 'asset_id' || key.endsWith('_asset_id')) return assetRef(value, directory);
    if (key === 'broker_id' || key.endsWith('_broker_id')) return brokerRef(value, directory);
    if (key === 'asset_ids') return assetRef(value, directory);
    if (key === 'broker_ids' || key === 'broker_scope') return brokerRef(value, directory);
    if (path === 'entity_id' || path.endsWith('.entity_id')) return eventEntityRef(value, undefined, directory);
    const percentage = percentageValue(path, value, diagnostics);
    if (percentage !== undefined) return percentage;
    if (typeof value === 'number' && Number.isFinite(value)) return formatPromptNumberWithDiagnostics(value, semantics, diagnostics);
    if (typeof value === 'string' && /^-?\d+(?:\.\d+)?$/.test(value)) return formatPromptNumberWithDiagnostics(value, semantics, diagnostics);
    return scalar(value);
}

function publicStructuredValue(value: unknown, path: string, directory: EntityDirectory, diagnostics: MutableSnapshotFormatDiagnostics): unknown {
    if (Array.isArray(value)) {
        if (path.endsWith('broker_ids') || path.endsWith('broker_scope')) return value.map((item) => brokerRef(item, directory));
        if (path.endsWith('asset_ids')) return value.map((item) => assetRef(item, directory));
        return value.map((item) => publicStructuredValue(item, path, directory, diagnostics));
    }
    if (isRecord(value)) {
        const currencyCode = typeof value.code === 'string' ? value.code : undefined;
        return Object.fromEntries(
            Object.entries(value).map(([key, nested]) => {
                const nestedPath = path ? `${path}.${key}` : key;
                const semantics = key === 'amount' && currencyCode && isMonetaryResidualPath(path) ? {monetaryResidualCurrency: currencyCode} : {};
                const rendered = Array.isArray(nested) || isRecord(nested) ? publicStructuredValue(nested, nestedPath, directory, diagnostics) : genericLeaf(nestedPath, nested, directory, diagnostics, semantics);
                return [genericFieldName(nestedPath).slice(path ? path.length + 1 : 0), rendered];
            }),
        );
    }
    return genericLeaf(path, value, directory, diagnostics);
}

function flattenGenericRow(value: JsonRecord, directory: EntityDirectory, diagnostics: MutableSnapshotFormatDiagnostics): Map<string, string> {
    const flattened = new Map<string, string>();
    const visit = (record: JsonRecord, prefix: string): void => {
        const currencyCode = typeof record.code === 'string' ? record.code : undefined;
        for (const [key, nested] of Object.entries(record)) {
            if (DIRECTORY_IDENTITY_FIELDS.has(key)) continue;
            const path = prefix ? `${prefix}.${key}` : key;
            if (isRecord(nested)) visit(nested, path);
            else {
                const semantics = key === 'amount' && currencyCode && isMonetaryResidualPath(prefix) ? {monetaryResidualCurrency: currencyCode} : {};
                flattened.set(genericFieldName(path), Array.isArray(nested) ? JSON.stringify(normalizeJsonSafeValue(publicStructuredValue(nested, path, directory, diagnostics))) : genericLeaf(path, nested, directory, diagnostics, semantics));
            }
        }
    };
    visit(value, '');
    return flattened;
}

interface GenericArrayTable {
    readonly path: string;
    readonly values: readonly unknown[];
}

const NOMINAL_TEMPORAL_ROW_FIELDS = new Set(['start_date', 'end_date', 'calendar_days', 'index', 'bucket_id', 'has_data', 'observation_count']);

function isTemporalRow(value: JsonRecord): boolean {
    return Object.hasOwn(value, 'start_date') && Object.hasOwn(value, 'end_date');
}

function hasMeaningfulTemporalValue(key: string, value: unknown): boolean {
    if (NOMINAL_TEMPORAL_ROW_FIELDS.has(key)) return false;
    if (value === undefined || value === null || value === '' || value === 'null') return false;
    if (Array.isArray(value)) return value.length > 0;
    if (isRecord(value)) {
        if (Object.hasOwn(value, 'amount') && Object.keys(value).every((nestedKey) => nestedKey === 'amount' || nestedKey === 'code')) {
            return !isEmptyPublicValue(value.amount);
        }
        return Object.entries(value).some(([nestedKey, nestedValue]) => hasMeaningfulTemporalValue(nestedKey, nestedValue));
    }
    return true;
}

function isCompletelyEmptyTemporalRow(value: JsonRecord): boolean {
    if (!isTemporalRow(value) || value.has_data === true) return false;
    return !Object.entries(value).some(([key, nested]) => hasMeaningfulTemporalValue(key, nested));
}

function isEmptyPublicCell(value: string | undefined): boolean {
    return value === undefined || value === '' || value === 'null';
}

function renderGenericPayload(payload: JsonRecord, directory: EntityDirectory, diagnostics: MutableSnapshotFormatDiagnostics, componentId?: string): string {
    const summaryRows: unknown[][] = [];
    const arrays: GenericArrayTable[] = [];
    const visit = (record: JsonRecord, prefix: string): void => {
        const currencyCode = typeof record.code === 'string' ? record.code : undefined;
        for (const [key, nested] of Object.entries(record)) {
            if (DIRECTORY_IDENTITY_FIELDS.has(key)) continue;
            const path = prefix ? `${prefix}.${key}` : key;
            if (Array.isArray(nested)) {
                if (nested.length > 0) arrays.push({path, values: nested});
            } else if (isRecord(nested)) visit(nested, path);
            else {
                const semantics = key === 'amount' && currencyCode && isMonetaryResidualPath(prefix) ? {monetaryResidualCurrency: currencyCode} : {};
                summaryRows.push([genericFieldName(path), genericLeaf(path, nested, directory, diagnostics, semantics)]);
            }
        }
    };
    visit(payload, '');

    const blocks: string[] = [];
    if (summaryRows.length) blocks.push('SUMMARY', pipeTable(['field', 'value'], summaryRows, diagnostics));
    for (const array of arrays) {
        const rowRecords = records(array.values);
        if (!rowRecords) {
            blocks.push(
                `TABLE ${array.path}`,
                pipeTable(
                    ['row', 'value'],
                    array.values.map((value, index) => [index + 1, Array.isArray(value) || isRecord(value) ? JSON.stringify(normalizeJsonSafeValue(publicStructuredValue(value, array.path, directory, diagnostics))) : genericLeaf(array.path, value, directory, diagnostics)]),
                    diagnostics,
                ),
            );
            continue;
        }
        const publicRowRecords: JsonRecord[] = [];
        for (const row of rowRecords) {
            if (isTemporalRow(row)) {
                if (isCompletelyEmptyTemporalRow(row)) {
                    diagnostics.empty_temporal_rows_detected += 1;
                    diagnostics.empty_temporal_rows_omitted += 1;
                    continue;
                }
                diagnostics.temporal_rows_rendered += 1;
            }
            publicRowRecords.push(row);
        }
        if (publicRowRecords.length === 0) continue;
        const flattenedRows = publicRowRecords.map((row) => flattenGenericRow(row, directory, diagnostics));
        const discoveredColumns: string[] = [];
        const seen = new Set<string>();
        for (const row of flattenedRows) {
            for (const column of row.keys()) {
                if (seen.has(column)) continue;
                seen.add(column);
                discoveredColumns.push(column);
            }
        }
        const columns = discoveredColumns.filter((column) => flattenedRows.some((row) => !isEmptyPublicCell(row.get(column))));
        const removedColumns = discoveredColumns.filter((column) => !columns.includes(column));
        const parentColumns = new Set(removedColumns.filter((column) => discoveredColumns.some((candidate) => candidate.startsWith(`${column}.`))));
        diagnostics.empty_columns_removed += removedColumns.length;
        diagnostics.empty_parent_columns_removed += parentColumns.size;
        // Named when it would have printed null in a row: a parent's values live on in its `parent.child` columns,
        // and a column of empty strings says nothing (T-B7).
        const table: TableContext = {table: `TABLE ${array.path}`, component: componentId};
        const nullColumns = removedColumns.filter((column) => !parentColumns.has(column) && !meansNoneWhenNull(column, table) && flattenedRows.some((row) => isExplicitNull(row.get(column) ?? 'null')));
        blocks.push(
            `TABLE ${array.path}`,
            pipeTable(
                ['row', ...columns],
                flattenedRows.map((row, index) => [index + 1, ...columns.map((column) => row.get(column) ?? 'null')]),
                diagnostics,
            ),
            ...(nullColumns.length ? [omittedNullColumnsLine(nullColumns, diagnostics)] : []),
        );
    }
    return blocks.length ? blocks.join('\n') : 'SUMMARY\n|field|value|\n|payload|{}|';
}

function technicalPayload(
    componentId: string,
    payload: JsonRecord,
    target: unknown,
    directory: EntityDirectory,
    samplingByInstance: ReadonlyMap<string, IndicatorSampling>,
    historyLimit: number | undefined,
    signalMetrics: SnapshotSignalMetric[],
    diagnostics: MutableSnapshotFormatDiagnostics,
): {readonly format: string; readonly content: string} | undefined {
    if (componentId.includes('technical_coverage')) {
        const publicPayload = Object.fromEntries(Object.entries(payload).filter(([, value]) => value !== null));
        return {format: 'technical_coverage_tables_v1', content: renderGenericPayload(publicPayload, directory, diagnostics, componentId)};
    }
    if (componentId.endsWith('.indicators') || componentId.includes('technical_indicators')) {
        const content = renderIndicators(componentId, payload, target, directory, samplingByInstance, historyLimit, signalMetrics, diagnostics);
        return content ? {format: 'signal_tables_v1', content} : undefined;
    }
    if (componentId.includes('technical_events') || componentId.endsWith('.states_events')) {
        const content = renderEvents(componentId, payload, directory, signalMetrics, diagnostics);
        return content ? {format: 'signal_event_tables_v1', content} : undefined;
    }
    if (componentId.includes('technical_breadth')) {
        const content = renderBreadth(payload, diagnostics);
        return content ? {format: 'breadth_tables_v1', content} : undefined;
    }
    if (componentId.includes('technical_prices') || componentId.endsWith('.ohlc_returns') || componentId.endsWith('.rate_ohlc') || componentId.endsWith('.returns_volatility')) {
        const content = renderContinuousSeries(payload, directory, diagnostics);
        return content ? {format: 'time_series_tables_v1', content} : undefined;
    }
    return undefined;
}

// Component versions whose schema-1 payload the compact renderer knows. A version bump that changes
// only semantics text keeps the payload shape, so that version renders exactly like its v1. The lot
// and FIFO bumps (B3b) only make amounts nullable, which the generic renderer already prints as `null`; the
// reconciliation bump (C-53) only changes what `reconciled` means for a rounding-size residual. The drawdown
// bump (MF-D2) only lets a total loss keep its section with `remaining_to_peak_ratio` null. The FIFO lots and
// lot detail bumps (J-12) add the reconstruction status and the FAILED assets (identity and codes only), which
// the generic renderer prints as a scalar and a table. The price series bumps (E-AI503) add the eligible assets
// without a price series and a single asset's null currency, each with its reason code, which the continuous-series
// renderer prints with the local meaning of the code. The gap bumps (E-23: `fx.rate_ohlc`, the price components
// already at 2) add the merged runs of empty buckets, which the continuous-series renderer prints as a gap table.
const COMPACT_COMPONENT_VERSIONS: ReadonlyMap<string, ReadonlySet<number>> = new Map([
    ['portfolio.provenance', new Set([1, 2, 3, 4])],
    ['broker.provenance', new Set([1, 2, 3, 4])],
    ['portfolio.positions', new Set([1, 2])],
    ['broker.positions', new Set([1, 2])],
    ['portfolio.technical_prices', new Set([1, 2])],
    ['broker.technical_prices', new Set([1, 2])],
    ['asset.ohlc_returns', new Set([1, 2])],
    ['fx.rate_ohlc', new Set([1, 2])],
    ['asset.provenance', new Set([1, 2])],
    // Plan 68 D5: the classification left identity for its own component, asset.profile.
    ['asset.identity', new Set([1, 2])],
    ['asset.positions_by_broker', new Set([1, 2])],
    // 78 L10b: `broker_scope_mode` names where the brokers come from, OWNED_BROKERS or REQUESTED_BROKERS.
    ['asset.position_scope', new Set([1, 2])],
    ['asset.lot_detail', new Set([1, 2, 3, 4, 5])],
    ['portfolio.fifo_lots', new Set([1, 2, 3, 4])],
    ['broker.fifo_lots', new Set([1, 2, 3])],
    ['portfolio.fifo_summary', new Set([1, 2, 3, 4])],
    ['broker.fifo_summary', new Set([1, 2, 3])],
    ['portfolio.reconciliation', new Set([1, 2])],
    ['broker.reconciliation', new Set([1, 2])],
    ['portfolio.income_timeline', new Set([1, 2, 3])],
    ['broker.cost_efficiency', new Set([1, 2])],
    ['portfolio.drawdown_summary', new Set([1, 2, 3])],
    ['broker.drawdown_summary', new Set([1, 2])],
    ['asset.drawdown_summary', new Set([1, 2])],
    ['portfolio.asset_drawdown_snapshot', new Set([1, 2])],
    // The allocation bump (MF-C2) only lets a slice percent be null; the concentration bump (T-U9) moves two shares
    // through the one percentage formula and splits the reason code of an unavailable comparison.
    // 78 L6 S7: the cash per broker (v3); S1: the per-asset volatility in the two asset market contexts (v2); the FX summary's
    // volatility on the same definition (v2)
    ['portfolio.allocations_cash', new Set([1, 2, 3])],
    ['portfolio.asset_market_context', new Set([1, 2])],
    ['broker.asset_market_context', new Set([1, 2])],
    ['fx.market_summary', new Set([1, 2])],
    // 78 L6 S2: the asset's position row declares only what it reports (no PPO, ROC or weight) and gains the volatility
    ['asset.position_market_context', new Set([1, 2])],
    // 78 L6 S2b: the timing context's volatility on the same definition as the FX summary's (sample)
    ['fx.timing_context', new Set([1, 2])],
    // 78 L6 S2b: each bucket's volatility on the same definition (sample)
    ['fx.returns_volatility', new Set([1, 2])],
    ['broker.concentration_context', new Set([1, 2])],
    // 78 L10b: the comparison's base is the user's owned brokers, whole; a broker not owned is unavailable.
    ['broker.concentration_comparison', new Set([1, 2, 3])],
    // F-AI (b): a `code` on every effect row and the portfolio's `fx_on_cash_effects`; the shape is otherwise the same.
    ['portfolio.flows_income', new Set([1, 2])],
    ['portfolio.fees_taxes', new Set([1, 2])],
    ['broker.flows_income_costs', new Set([1, 2])],
    // 78 L7: at Compact the history publishes a reduced Signal set and names the instances it does not list (v2)
    ['portfolio.technical_indicators', new Set([1, 2])],
    ['broker.technical_indicators', new Set([1, 2])],
    ['asset.indicators', new Set([1, 2])],
    ['fx.indicators', new Set([1, 2])],
    ['portfolio.technical_events', new Set([1, 2])],
    ['broker.technical_events', new Set([1, 2])],
    ['asset.states_events', new Set([1, 2])],
    ['fx.states_events', new Set([1, 2])],
]);
const DEFAULT_COMPACT_VERSIONS: ReadonlySet<number> = new Set([1]);

function isCompactVersion(componentId: string, section: JsonRecord): boolean {
    if (section.schema_version !== 1 || typeof section.component_version !== 'number') return false;
    return (COMPACT_COMPONENT_VERSIONS.get(componentId) ?? DEFAULT_COMPACT_VERSIONS).has(section.component_version);
}

function renderComponent(section: JsonRecord, target: unknown, directory: EntityDirectory, samplingByInstance: ReadonlyMap<string, IndicatorSampling>, historyLimit: number | undefined, signalMetrics: SnapshotSignalMetric[], diagnostics: MutableSnapshotFormatDiagnostics): string {
    const componentId = scalar(section.component_id);
    const payload = isRecord(section.payload) ? section.payload : undefined;
    const compactVersion = isCompactVersion(componentId, section);
    const technical = compactVersion && payload ? technicalPayload(componentId, payload, target, directory, samplingByInstance, historyLimit, signalMetrics, diagnostics) : undefined;
    if (technical) return `${componentHeader(section)}\n${technical.content}`;
    if (compactVersion && payload) return `${componentHeader(section)}\n${renderGenericPayload(payload, directory, diagnostics, componentId)}`;
    return `${componentHeader(section)}\nPAYLOAD YAML FALLBACK\n${serializeYaml({payload: section.payload})}`;
}

export function renderSnapshotDataText(sectionsValue: unknown, target: unknown, entityDirectory?: unknown, technicalSampling?: unknown): RenderedSnapshotDataText {
    const sections = records(sectionsValue);
    if (!sections) throw new TypeError('AI Export snapshot sections must be an array of objects');
    const directory = collectDirectories(sections, target, entityDirectory);
    const signalMetrics: SnapshotSignalMetric[] = [];
    const formatDiagnostics = createFormatDiagnostics();
    const samplingByInstance = new Map<string, IndicatorSampling>();
    if (isRecord(technicalSampling) && technicalSampling.detail_level !== undefined && !isIndicatorHistoryDetail(technicalSampling.detail_level)) {
        throw new TypeError('AI Export technical sampling detail level is invalid');
    }
    const historyLimit = indicatorHistoryLimit(technicalSampling);
    if (isRecord(technicalSampling)) {
        for (const policy of records(technicalSampling.indicator_policies) ?? []) {
            samplingByInstance.set(scalar(policy.signal_instance_id), {
                temporalClass: policy.temporal_class,
                bucketCount: policy.bucket_count,
            });
        }
    }
    const preamble = formatPreamble(sections);
    const wrapper = `${preamble}${directory.content}`;
    const blocks = sections.map((section, index) => ({
        id: scalar(section.component_id),
        content: `${renderComponent(section, target, directory, samplingByInstance, historyLimit, signalMetrics, formatDiagnostics)}${index < sections.length - 1 ? COMPONENT_SEPARATOR : ''}`,
    }));
    return {
        content: `${wrapper}${blocks.map((block) => block.content).join('')}`,
        blocks,
        wrapper,
        formatPreamble: preamble,
        entityDirectory: directory.content,
        signalMetrics,
        formatDiagnostics,
    };
}
