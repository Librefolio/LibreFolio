// The generic table renderer for a payload without a dedicated format.
import {normalizeJsonSafeValue} from '../../serialization';
import {type EntityDirectory} from './entityDirectory';
import {DIRECTORY_IDENTITY_FIELDS, flattenGenericRow, genericFieldName, genericLeaf, genericMethodPairCells, isMonetaryResidualPath, publicStructuredValue} from './fields';
import {isMethodPair} from './methodPairs';
import {type TableContext, fieldMeansNoneWhenNull, isEmptyPublicValue, isExplicitNull, meansNoneWhenNull, omittedNullColumnsLine, pipeTable} from './tables';
import {type JsonRecord, type MutableSnapshotFormatDiagnostics, isRecord, records} from './types';

export interface GenericArrayTable {
    readonly path: string;
    readonly values: readonly unknown[];
}

export const NOMINAL_TEMPORAL_ROW_FIELDS = new Set(['start_date', 'end_date', 'calendar_days', 'index', 'bucket_id', 'has_data', 'observation_count']);

export function isTemporalRow(value: JsonRecord): boolean {
    return Object.hasOwn(value, 'start_date') && Object.hasOwn(value, 'end_date');
}

export function hasMeaningfulTemporalValue(key: string, value: unknown): boolean {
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

export function isCompletelyEmptyTemporalRow(value: JsonRecord): boolean {
    if (!isTemporalRow(value) || value.has_data === true) return false;
    return !Object.entries(value).some(([key, nested]) => hasMeaningfulTemporalValue(key, nested));
}

export function isEmptyPublicCell(value: string | undefined): boolean {
    return value === undefined || value === '' || value === 'null';
}

export function renderGenericPayload(payload: JsonRecord, directory: EntityDirectory, diagnostics: MutableSnapshotFormatDiagnostics, componentId?: string): string {
    const summaryRows: unknown[][] = [];
    const arrays: GenericArrayTable[] = [];
    const visit = (record: JsonRecord, prefix: string): void => {
        const currencyCode = typeof record.code === 'string' ? record.code : undefined;
        for (const [key, nested] of Object.entries(record)) {
            if (DIRECTORY_IDENTITY_FIELDS.has(key)) continue;
            const path = prefix ? `${prefix}.${key}` : key;
            if (nested === null && fieldMeansNoneWhenNull(path, componentId)) continue;
            if (Array.isArray(nested)) {
                if (nested.length > 0) arrays.push({path, values: nested});
            } else if (isMethodPair(nested)) summaryRows.push(...genericMethodPairCells(path, nested, directory, diagnostics));
            else if (isRecord(nested)) visit(nested, path);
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
