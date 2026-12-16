/**
 * The event markers of the custody Gantt, from the lot events of the response: their kind, ratio and quantities are
 * the backend's. A response with no lot events draws no marker; nothing is deduced from the segments.
 *
 * @module brokers/lots/lotGanttMarkers
 */

import {safeString} from '$lib/types';
import {translateOr} from '$lib/utils/core/translateOr';
import {eventMarkerLabelKey, ganttMarkerEvent, groupMarkerEvents, laneKeyForFragmentId, parseDateToUtcMs, type EventMarkerKind, type GanttMarkerEvent} from './lotGanttChartHelpers';
import type {EventMarkerDatum, EventMarkerEntry, LotTimelineEventSchema, RenderedLane, RenderedSegment} from './lotGanttData';
import type {LotTranslate} from './lotChartShared';

function eventMarkerLabel(kind: EventMarkerKind, labelKind: string | null, t: LotTranslate): string {
    const fallback =
        labelKind === 'TRANSFER_IN'
            ? 'Transfer In'
            : labelKind === 'TRANSFER_OUT'
              ? 'Transfer Out'
              : kind === 'REWARD'
                ? 'Reward'
                : kind === 'ADJUSTMENT_IN'
                  ? 'Adjustment In'
                  : kind === 'ADJUSTMENT_OUT'
                    ? 'Adjustment Out'
                    : kind === 'TRANSFER'
                      ? 'Transfer'
                      : kind === 'SELL'
                        ? 'Sale'
                        : kind === 'SPLIT'
                          ? 'Split'
                          : 'Buy';
    return translateOr(t, eventMarkerLabelKey(kind, labelKind), fallback);
}

function pushEventMarker(target: EventMarkerEntry[], kind: EventMarkerKind, segment: RenderedSegment, dateMs: number, date: string, quantity: number | null, event: GanttMarkerEvent) {
    target.push({kind, laneIndex: segment.laneIndex, dateMs, event, segment, date, quantity, labelKind: event.labelKind});
}

/** An event the response does not tie to a broker reads the broker its segment sits at. */
function withSegmentBroker(event: GanttMarkerEvent, segment: RenderedSegment): GanttMarkerEvent {
    if (event.brokerId != null || event.sourceBrokerId != null || event.destinationBrokerId != null) return event;
    return {...event, brokerId: segment.brokerId};
}

/** The markers to draw (one per kind, lane and day, the glyphs as before), each with every event of its point. */
function toMarkerData(entries: EventMarkerEntry[], t: LotTranslate): EventMarkerDatum[] {
    return groupMarkerEvents(entries)
        .map(({first, events}) => {
            const key = `${first.kind}:${first.segment.lotId}:${first.laneIndex}:${first.dateMs}`;
            return {
                name: key,
                value: [first.dateMs, first.laneIndex] as [number, number],
                meta: {
                    kind: first.kind,
                    lotId: first.segment.lotId,
                    laneIndex: first.laneIndex,
                    dateMs: first.dateMs,
                    date: first.date,
                    quantity: first.quantity,
                    label: eventMarkerLabel(first.kind, first.labelKind, t),
                    events,
                },
            };
        })
        .sort((a, b) => a.value[0] - b.value[0] || a.value[1] - b.value[1] || a.name.localeCompare(b.name));
}

export function buildExplicitEventMarkers(renderedLanes: RenderedLane[], events: ReadonlyArray<LotTimelineEventSchema>, t: LotTranslate): EventMarkerDatum[] {
    const byLaneKey = new Map(renderedLanes.map((lane) => [lane.laneKey, lane]));
    const firstByLot = new Map<number, RenderedLane>();
    for (const lane of renderedLanes) {
        if (!firstByLot.has(lane.lotId)) firstByLot.set(lane.lotId, lane);
    }

    const out: EventMarkerEntry[] = [];
    for (const event of events) {
        const date = safeString(event.date) ?? '';
        const dateMs = date ? parseDateToUtcMs(date) : null;
        if (dateMs == null) continue;
        const fragmentId = safeString(event.fragment_id);
        const lane = (fragmentId != null ? byLaneKey.get(laneKeyForFragmentId(event.lot_id, fragmentId)) : null) ?? firstByLot.get(event.lot_id);
        const segment = lane?.segments.find((entry) => entry.startMs <= dateMs && entry.endMs >= dateMs) ?? lane?.segments[0];
        if (!segment) continue;
        // A transfer leg read at the scope's edge is a transfer marker, labelled by its direction (J-48); an internal
        // leg by its own side, the arrival included (Q-G29-1).
        const markerEvent = withSegmentBroker(ganttMarkerEvent(event), segment);
        pushEventMarker(out, markerEvent.kind, segment, dateMs, date, markerEvent.quantity, markerEvent);
    }
    return toMarkerData(out, t);
}
