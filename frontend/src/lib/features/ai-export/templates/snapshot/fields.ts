// Public field names, ratio percentages and generic leaf values.
import {normalizeJsonSafeValue} from '../../serialization';
import {type EntityDirectory, assetRef, brokerRef, eventEntityRef} from './entityDirectory';
import {isMethodPair, methodPairCells} from './methodPairs';
import {decimalTimesOneHundred, formatPromptNumberWithDiagnostics} from './numbers';
import {scalar} from './tables';
import {type JsonRecord, type MutableSnapshotFormatDiagnostics, type PromptNumberSemantics, isRecord} from './types';

export const DIRECTORY_IDENTITY_FIELDS = new Set(['asset_name', 'asset_ticker', 'asset_isin', 'asset_cusip', 'asset_sedol', 'asset_figi', 'asset_other', 'asset_type', 'broker_name', 'opening_broker_name']);
export const ALREADY_SCALED_PERCENT_FIELDS = new Set([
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
export const NORMALIZED_RATIO_FIELDS = new Set([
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
export const SIGNED_NORMALIZED_RATIO_FIELDS = new Set(['current_drawdown_ratio', 'maximum_drawdown_ratio']);
// 78 L8a: a holding's share of risk can pass 100% or go below 0 (it moves against the others); an annualized volatility can
// pass 100%; the worst 30-day window keeps its sign and may be a gain.
// 78 R4: the recent and long volatilities are annualized too.
export const UNBOUNDED_NORMALIZED_RATIO_FIELDS = new Set([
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
export const MONETARY_RESIDUAL_FIELDS = new Set(['period_other_result', 'reconciliation_diff', 'residual']);
/** Leaves whose value names a payload field (`unavailable[].field`, `missing_fields`), not free text. */
export const FIELD_REFERENCE_KEYS: ReadonlySet<string> = new Set(['field', 'missing_fields']);

export const PUBLIC_RATIO_FIELD_NAMES: Readonly<Record<string, string>> = {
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

export function finalPathKey(path: string): string {
    return path.slice(path.lastIndexOf('.') + 1);
}

export function percentageValue(path: string, value: unknown, diagnostics: MutableSnapshotFormatDiagnostics): string | undefined {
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

export function genericFieldName(path: string): string {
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

export function isMonetaryResidualPath(path: string): boolean {
    const segments = path.split('.');
    return segments.some((segment) => MONETARY_RESIDUAL_FIELDS.has(segment));
}

export function genericLeaf(path: string, value: unknown, directory: EntityDirectory, diagnostics: MutableSnapshotFormatDiagnostics, semantics: PromptNumberSemantics = {}): string {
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

export function publicStructuredValue(value: unknown, path: string, directory: EntityDirectory, diagnostics: MutableSnapshotFormatDiagnostics): unknown {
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

/** One side of a FIFO/LIFO pair at `path`, printed as the field itself would print (EX-B1, `methodPairs.ts`). */
export function methodPairSide(path: string, value: unknown, directory: EntityDirectory, diagnostics: MutableSnapshotFormatDiagnostics): string {
    if (Array.isArray(value) || isRecord(value)) return JSON.stringify(normalizeJsonSafeValue(publicStructuredValue(value, path, directory, diagnostics)));
    return genericLeaf(path, value, directory, diagnostics);
}

/** The `[column, cell]` pairs of a FIFO/LIFO pair at `path`: `<field>.code`, `<field>.fifo`, `<field>.lifo`. */
export function genericMethodPairCells(path: string, pair: JsonRecord, directory: EntityDirectory, diagnostics: MutableSnapshotFormatDiagnostics): Array<[string, string]> {
    return methodPairCells(path, pair, (sidePath, value) => methodPairSide(sidePath, value, directory, diagnostics), genericFieldName);
}

export function flattenGenericRow(value: JsonRecord, directory: EntityDirectory, diagnostics: MutableSnapshotFormatDiagnostics): Map<string, string> {
    const flattened = new Map<string, string>();
    const visit = (record: JsonRecord, prefix: string): void => {
        const currencyCode = typeof record.code === 'string' ? record.code : undefined;
        for (const [key, nested] of Object.entries(record)) {
            if (DIRECTORY_IDENTITY_FIELDS.has(key)) continue;
            const path = prefix ? `${prefix}.${key}` : key;
            if (isMethodPair(nested)) for (const [column, cell] of genericMethodPairCells(path, nested, directory, diagnostics)) flattened.set(column, cell);
            else if (isRecord(nested)) visit(nested, path);
            else {
                const semantics = key === 'amount' && currencyCode && isMonetaryResidualPath(prefix) ? {monetaryResidualCurrency: currencyCode} : {};
                flattened.set(genericFieldName(path), Array.isArray(nested) ? JSON.stringify(normalizeJsonSafeValue(publicStructuredValue(nested, path, directory, diagnostics))) : genericLeaf(path, nested, directory, diagnostics, semantics));
            }
        }
    };
    visit(value, '');
    return flattened;
}
