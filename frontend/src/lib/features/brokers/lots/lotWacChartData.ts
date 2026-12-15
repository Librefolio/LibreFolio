/**
 * The WAC chart's data, out of the three histories and the lot events: one series a broker, the combined one, the
 * market price and the event markers with their height on the price line. Pure: the component's `$derived` calls it.
 *
 * @module brokers/lots/lotWacChartData
 */

import {z} from 'zod';
import {schemas} from '$lib/api';
import {safeDecimal} from '$lib/types';
import type {BrokerLike} from '$lib/utils/broker/brokerColors';
import {scopeBoundaryOf} from './lotChartShared';
import {eventCategory, eventKey, findTransferArriveEvent, findTransferDepartEvent, nullifyZeroWac, resolveMarketPriceAtOrBefore, sortDates, toPercentSeries, type marketPriceLine} from './lotWacPriceChartHelpers';

export type BrokerWACHistoryPoint = z.infer<typeof schemas.BrokerWACHistoryPoint>;
export type CumulativeWACHistoryPoint = z.infer<typeof schemas.CumulativeWACHistoryPoint>;
export type MarketPriceHistoryPoint = z.infer<typeof schemas.MarketPriceHistoryPoint>;
export type LotTimelineEventSchema = z.infer<typeof schemas.LotTimelineEventSchema>;
export type LotSummarySchema = z.infer<typeof schemas.LotSummarySchema>;
export type DisplayMode = 'absolute' | 'percentage';
export type EventMarkerSeriesKind = 'buy' | 'reward' | 'sell' | 'transfer' | 'adjustment' | 'split';

export interface ValuePoint {
    date: string;
    absolute: number | null;
    percent: number | null;
}

export type ValueKey = 'absolute' | 'percent';

export interface BrokerSeries {
    brokerId: number | null;
    name: string;
    isCombined: boolean;
    points: ValuePoint[];
    hasAbsoluteData: boolean;
    hasPercentData: boolean;
}

export interface MarketPriceLookupPoint {
    date: string;
    absolute: number;
    percent: number | null;
}

export interface EventMarkerDatum {
    id: string;
    date: string;
    absolute: number;
    percent: number | null;
    category: EventMarkerSeriesKind;
    event: LotTimelineEventSchema;
    transferDepartDate: string | null;
    transferArriveDate: string | null;
    verticalOffsetPx: number;
}

export interface EventStateSnapshot {
    quantityBefore: number | null;
    quantityAfter: number | null;
    unitPriceBefore: number | null;
    unitPriceAfter: number | null;
}

export interface EventMarkerSeries {
    category: EventMarkerSeriesKind;
    points: EventMarkerDatum[];
}

export interface MarkerSeriesDefinition {
    key: EventMarkerSeriesKind;
    label: string;
    symbol: string;
    symbolSize: number;
    /** Optional rotation in degrees, e.g. 180 to turn the BUY up-triangle into a SELL down-triangle. */
    symbolRotate?: number;
    color: string;
}

const MARKER_VERTICAL_OFFSET_STEP = 12;
const MARKER_CATEGORY_ORDER: Record<EventMarkerSeriesKind, number> = {
    buy: 0,
    sell: 1,
    transfer: 2,
    adjustment: 3,
    split: 4,
    reward: 5,
};

function buildBrokerSeries(brokerId: number | null, name: string, points: Array<{date: string; value: number | null}>): BrokerSeries {
    const valuePoints = toPercentSeries([...points].sort((a, b) => sortDates(a.date, b.date)));
    return {
        brokerId,
        name,
        isCombined: brokerId == null,
        points: valuePoints,
        hasAbsoluteData: valuePoints.some((point) => point.absolute != null),
        hasPercentData: valuePoints.some((point) => point.percent != null),
    };
}

export interface LotWacDataInput {
    brokerWacHistory: BrokerWACHistoryPoint[];
    cumulativeWacHistory: CumulativeWACHistoryPoint[];
    marketLine: ReturnType<typeof marketPriceLine>;
    lotEvents: LotTimelineEventSchema[];
    brokers: ReadonlyArray<BrokerLike>;
    combinedName: string;
    brokerName: (brokerId: number | null) => string;
    scaleUnitPrice: (value: number | null) => number | null;
}

export function buildLotWacChartData(input: LotWacDataInput) {
    const {brokerWacHistory, cumulativeWacHistory, marketLine, lotEvents, brokers, combinedName, brokerName, scaleUnitPrice} = input;
    const parseNumber = safeDecimal;
    const groupedBrokerPoints = new Map<number, Array<{date: string; value: number | null}>>();
    for (const point of brokerWacHistory) {
        const brokerPoints = groupedBrokerPoints.get(point.broker_id) ?? [];
        brokerPoints.push({
            date: point.date,
            value: scaleUnitPrice(nullifyZeroWac(parseNumber(point.wac), parseNumber(point.pool_qty))),
        });
        groupedBrokerPoints.set(point.broker_id, brokerPoints);
    }

    const brokerOrder = new Map(brokers.map((broker, index) => [broker.id, index]));
    const realSeries = Array.from(groupedBrokerPoints.entries())
        .map(([brokerId, points]) => buildBrokerSeries(brokerId, brokerName(brokerId), points))
        .sort((a, b) => {
            const aOrder = brokerOrder.get(a.brokerId ?? -1) ?? Number.MAX_SAFE_INTEGER;
            const bOrder = brokerOrder.get(b.brokerId ?? -1) ?? Number.MAX_SAFE_INTEGER;
            return aOrder - bOrder || (a.brokerId ?? 0) - (b.brokerId ?? 0);
        });

    const distinctBrokerIds = new Set(brokerWacHistory.map((point) => point.broker_id));
    const combinedSeries =
        distinctBrokerIds.size >= 2 && cumulativeWacHistory.length > 0
            ? buildBrokerSeries(
                  null,
                  combinedName,
                  cumulativeWacHistory.map((point) => ({
                      date: point.date,
                      value: scaleUnitPrice(nullifyZeroWac(parseNumber(point.wac), parseNumber(point.pool_qty))),
                  })),
              )
            : null;

    const marketPricePoints = toPercentSeries(marketLine.map(({date, value}) => ({date, value})));
    const estimatedByDate = new Map<string, boolean>(marketLine.map((point) => [point.date, point.estimated]));

    const marketPriceLookupPoints: MarketPriceLookupPoint[] = marketPricePoints.flatMap((point) =>
        point.absolute == null
            ? []
            : [
                  {
                      date: point.date,
                      absolute: point.absolute,
                      percent: point.percent,
                  },
              ],
    );

    const transferDepartEvents = lotEvents.filter((event) => event.kind === 'TRANSFER_DEPART');
    const transferArriveEvents = lotEvents.filter((event) => event.kind === 'TRANSFER_ARRIVE');
    const rawMarkerPoints: EventMarkerDatum[] = [];
    for (const event of lotEvents) {
        const category = eventCategory(event.kind, scopeBoundaryOf(event));
        if (category == null) continue;

        const marketPricePoint = resolveMarketPriceAtOrBefore(event.date, marketPriceLookupPoints);
        if (!marketPricePoint) continue;

        const transferDepart = event.kind === 'TRANSFER_ARRIVE' ? findTransferDepartEvent(event, transferDepartEvents) : null;
        const transferArrive = event.kind === 'TRANSFER_DEPART' ? findTransferArriveEvent(event, transferArriveEvents) : null;
        rawMarkerPoints.push({
            id: eventKey(event),
            date: event.date,
            absolute: marketPricePoint.absolute,
            percent: marketPricePoint.percent,
            category,
            event,
            transferDepartDate: transferDepart?.date ?? null,
            transferArriveDate: transferArrive?.date ?? null,
            verticalOffsetPx: 0,
        });
    }

    const markerPointsByDate = new Map<string, EventMarkerDatum[]>();
    for (const point of rawMarkerPoints) {
        const groupedPoints = markerPointsByDate.get(point.date) ?? [];
        groupedPoints.push(point);
        markerPointsByDate.set(point.date, groupedPoints);
    }

    for (const sameDatePoints of markerPointsByDate.values()) {
        sameDatePoints.sort((left, right) => {
            const categoryOrder = MARKER_CATEGORY_ORDER[left.category] - MARKER_CATEGORY_ORDER[right.category];
            if (categoryOrder !== 0) return categoryOrder;
            return left.event.transaction_id - right.event.transaction_id;
        });

        // Same-day events stack on identical X/Y coordinates. Small deterministic Y-offset
        // keeps each marker individually hoverable without hiding sibling events.
        sameDatePoints.forEach((point, index) => {
            point.verticalOffsetPx = (index - (sameDatePoints.length - 1) / 2) * MARKER_VERTICAL_OFFSET_STEP;
        });
    }

    const markerSeriesMap = new Map<EventMarkerSeriesKind, EventMarkerDatum[]>([
        ['buy', []],
        ['reward', []],
        ['sell', []],
        ['transfer', []],
        ['adjustment', []],
        ['split', []],
    ]);
    for (const point of rawMarkerPoints) {
        markerSeriesMap.get(point.category)?.push(point);
    }

    const markerSeries: EventMarkerSeries[] = Array.from(markerSeriesMap.entries()).map(([category, points]) => ({category, points}));

    const allDates = [...brokerWacHistory.map((point) => point.date), ...cumulativeWacHistory.map((point) => point.date), ...marketLine.map((point) => point.date), ...rawMarkerPoints.map((point) => point.date)].sort(sortDates);

    return {
        realSeries,
        combinedSeries,
        marketPricePoints,
        estimatedByDate,
        markerSeries,
        minDate: allDates[0] ?? null,
        maxDate: allDates.at(-1) ?? null,
        hasAbsoluteData: realSeries.some((series) => series.hasAbsoluteData) || (combinedSeries?.hasAbsoluteData ?? false) || marketPricePoints.some((point) => point.absolute != null) || rawMarkerPoints.some((point) => point.absolute != null),
        hasPercentData: realSeries.some((series) => series.hasPercentData) || (combinedSeries?.hasPercentData ?? false) || marketPricePoints.some((point) => point.percent != null) || rawMarkerPoints.some((point) => point.percent != null),
        totalPointCount: brokerWacHistory.length + cumulativeWacHistory.length + marketLine.length + rawMarkerPoints.length,
    };
}

export type LotWacChartData = ReturnType<typeof buildLotWacChartData>;
