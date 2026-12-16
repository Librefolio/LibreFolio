// Indicator tables, grouped by signal and instance, with the history sampling.
import {normalizeJsonSafeValue} from '../../serialization';
import {datedValue, indicatorCell, normalizedRatioPercent} from './cells';
import {type EntityDirectory, assetRef, targetEntity} from './entityDirectory';
import {pipeTable, scalar} from './tables';
import {type JsonRecord, type MutableSnapshotFormatDiagnostics, type PromptNumberSemantics, type SnapshotSignalMetric, isRecord, records} from './types';

export interface IndicatorSampling {
    readonly temporalClass?: unknown;
    readonly bucketCount?: unknown;
}

export type IndicatorHistoryDetail = 'compact' | 'standard' | 'full';

export function isIndicatorHistoryDetail(value: unknown): value is IndicatorHistoryDetail {
    return value === 'compact' || value === 'standard' || value === 'full';
}

export function indicatorHistoryLimit(technicalSampling: unknown): number | undefined {
    if (!isRecord(technicalSampling)) return undefined;
    const value = technicalSampling.indicator_history_row_limit;
    if (value === null || value === undefined) return undefined;
    if (!Number.isInteger(value) || Number(value) < 1) {
        throw new TypeError('AI Export indicator history row limit must be a positive integer or null');
    }
    return Number(value);
}

export function sampleIndicatorHistoryRows(rows: readonly JsonRecord[], limit: number | undefined): JsonRecord[] {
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

export interface IndicatorEntity {
    readonly entity: string;
    readonly indicators: readonly JsonRecord[];
}

export function indicatorEntities(payload: JsonRecord, target: unknown, directory: EntityDirectory): IndicatorEntity[] | undefined {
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

export function signalDefinition(indicator: JsonRecord): JsonRecord {
    return {
        signal_code: indicator.signal_code,
        semantic_id: indicator.semantic_id,
        semantic_description: indicator.semantic_description,
        category: indicator.category,
    };
}

export function indicatorInstanceDefinition(indicator: JsonRecord): unknown {
    const columns = records(indicator.columns);
    if (!columns) return undefined;
    return {
        instance_id: indicator.instance_id,
        temporal_class: indicator.temporal_class,
        columns: columns.map(({latest: _latest, ...column}) => column),
    };
}

export function outputNumberSemantics(column: JsonRecord): PromptNumberSemantics {
    return {
        minimum: typeof column.minimum === 'number' ? column.minimum : undefined,
        maximum: typeof column.maximum === 'number' ? column.maximum : undefined,
    };
}

/**
 * 78 L7: the Signal instances a Compact history does not list, as the backend sorted them (the coverage's order), or
 * undefined when there are none — Standard and Full carry null, and then no line is printed.
 */
export function compactUnlistedIds(value: unknown): string | undefined {
    if (!Array.isArray(value) || value.length === 0 || !value.every((id) => typeof id === 'string' && id.length > 0)) return undefined;
    return value.join(', ');
}

export function renderIndicators(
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
        // EX-S1, follow-up of S3: a portfolio's or a broker's coverage has one row per asset, not each instance's status
        const coverageHint = componentId === 'portfolio.technical_indicators' || componentId === 'broker.technical_indicators' ? "technical_coverage gives each asset's coverage over all the requested instances, not instance by instance" : 'read the status in technical_coverage';
        blocks.push(
            `compact_signal_set=reduced at Compact detail; signal instances not listed in this component: ${unlistedInstances}; indicator_entity_status covers the listed instances only; for the instances not listed, ${coverageHint}; their events are not listed either; use Standard or Full for all of them`,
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
