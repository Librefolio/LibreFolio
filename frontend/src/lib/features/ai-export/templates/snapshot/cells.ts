// Composite cells: value maps, dated values, indicator ranges and weight percentages.
import {utcMs} from '../../../../utils/dateOnly';
import {EVENT_DIFFERENCE_EPSILON, decimalTimesOneHundred, formatPromptNumberWithDiagnostics} from './numbers';
import {scalar} from './tables';
import {type JsonRecord, type MutableSnapshotFormatDiagnostics, type PromptNumberSemantics, isRecord} from './types';

export function valueMap(value: unknown, boundsByKey?: JsonRecord, diagnostics?: MutableSnapshotFormatDiagnostics): string {
    if (value === null || value === undefined) return 'null';
    if (!isRecord(value)) return scalar(value);
    return Object.keys(value)
        .sort()
        .map((key) => `${key}=${mapValueEntry(key, value[key], boundsByKey, diagnostics)}`)
        .join(',');
}

export function mapValueEntry(key: string, value: unknown, boundsByKey?: JsonRecord, diagnostics?: MutableSnapshotFormatDiagnostics): string {
    const bounds = isRecord(boundsByKey?.[key]) ? boundsByKey[key] : undefined;
    const semantics: PromptNumberSemantics = {
        minimum: typeof bounds?.minimum === 'number' ? bounds.minimum : undefined,
        maximum: typeof bounds?.maximum === 'number' ? bounds.maximum : undefined,
        zeroEpsilon: key === 'difference' ? EVENT_DIFFERENCE_EPSILON : undefined,
    };
    return typeof value === 'number' && Number.isFinite(value) ? formatPromptNumberWithDiagnostics(value, semantics, diagnostics) : typeof value === 'string' && /^-?\d+(?:\.\d+)?$/.test(value) ? formatPromptNumberWithDiagnostics(value, semantics, diagnostics) : scalar(value);
}

export function valueList(value: unknown, keys: readonly string[], boundsByKey?: JsonRecord, diagnostics?: MutableSnapshotFormatDiagnostics): string {
    if (value === null || value === undefined) return 'null';
    if (!isRecord(value)) return scalar(value);
    return keys.map((key) => mapValueEntry(key, value[key], boundsByKey, diagnostics)).join(',');
}

export interface HistoryDateContext {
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

export function historyDate(value: unknown, context: HistoryDateContext | undefined): string {
    const rendered = scalar(value);
    if (!context) return rendered;
    if (rendered === context.start) return 's';
    if (rendered === context.end) return 'e';
    const start = dateOrdinal(context.start);
    const current = dateOrdinal(rendered);
    if (start === undefined || current === undefined || current < start) return rendered;
    return `+${current - start}`;
}

export function datedValue(value: unknown, semantics: PromptNumberSemantics = {}, diagnostics?: MutableSnapshotFormatDiagnostics, dateContext?: HistoryDateContext): string {
    if (!isRecord(value)) return 'null';
    const renderedValue =
        typeof value.value === 'number' && Number.isFinite(value.value)
            ? formatPromptNumberWithDiagnostics(value.value, semantics, diagnostics)
            : typeof value.value === 'string' && /^-?\d+(?:\.\d+)?$/.test(value.value)
              ? formatPromptNumberWithDiagnostics(value.value, semantics, diagnostics)
              : scalar(value.value);
    return `${renderedValue}@${historyDate(value.date, dateContext)}`;
}

export function indicatorCell(value: unknown, semantics: PromptNumberSemantics = {}, diagnostics?: MutableSnapshotFormatDiagnostics, dateContext?: HistoryDateContext): string {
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

export function normalizedRatioPercent(value: unknown, diagnostics: MutableSnapshotFormatDiagnostics): string | undefined {
    if (value === undefined) return undefined;
    if (value === null) return 'null';
    if (typeof value !== 'number' && (typeof value !== 'string' || !/^-?\d+(?:\.\d+)?$/.test(value))) return scalar(value);
    diagnostics.normalized_ratio_percent_values += 1;
    return `${formatPromptNumberWithDiagnostics(decimalTimesOneHundred(value), {minimum: 0, maximum: 100}, diagnostics)}%`;
}
