// Signal event tables.
import {normalizeJsonSafeValue} from '../../serialization';
import {valueList} from './cells';
import {type EntityDirectory, eventEntityRef} from './entityDirectory';
import {compactUnlistedIds} from './indicators';
import {pipeTable, scalar} from './tables';
import {type JsonRecord, type MutableSnapshotFormatDiagnostics, type SnapshotSignalMetric, isRecord, records} from './types';

export function renderEvents(componentId: string, payload: JsonRecord, directory: EntityDirectory, signalMetrics: SnapshotSignalMetric[], diagnostics: MutableSnapshotFormatDiagnostics): string | undefined {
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
