/**
 * The income marker reads the same in the WAC chart and in the comparison chart (K7a L3h, developer's decision of 15/12/2026):
 * one colour per type (the one the growth chart gives it), the date with its year, the amount with its sign. Each chart still
 * decides where its markers sit.
 */
import {describe, expect, it} from 'vitest';
import {buildLotComparisonLabels} from './lotComparisonLabels';
import {incomeEventColor, type LotIncomeKind} from './lotComparisonChartHelpers';
import {buildIncomeEventTooltip as comparisonTooltip} from './lotComparisonTooltips';
import {attachIncomeMarkers, type LotIncomeEvent} from './lotIncomeMarkers';
import {buildIncomeMarkerSeries} from './lotWacSeries';
import {buildIncomeEventTooltip as wacTooltip} from './lotWacTooltips';

// «Broker» and «Amount» are the shared words of `common` since K7a L6 (they were duplicates in four languages).
const words: Record<string, string> = {
    ...Object.fromEntries(['Dividend', 'Interest', 'Reward', 'Type', 'Date', 'LotCount'].map((name) => [`brokers.lots.incomeMarker${name}`, `T-${name}`])),
    'common.broker': 'T-Broker',
    'common.amount': 'T-Amount',
};
const t = (key: string): string => words[key] ?? key;
const brokerName = (id: number | null): string => `Broker ${id}`;

const KINDS: LotIncomeKind[] = ['DIVIDEND', 'INTEREST', 'REWARD'];
const event = (type: LotIncomeKind, amount: string | null = '12.50'): LotIncomeEvent => ({type, date: '2024-03-15', broker_id: 7, amount, lot_ids: [1, 2]});

function tooltips(e: LotIncomeEvent, isDark: boolean): {wac: string; comparison: string} {
    const wacView = {t, labels: {}, currency: 'EUR', isDark, displayMode: 'absolute', brokerName} as unknown as Parameters<typeof wacTooltip>[1];
    const comparisonView = {labels: buildLotComparisonLabels(t, 'FIFO'), isDark, currency: 'EUR', brokerName} as unknown as Parameters<typeof comparisonTooltip>[1];
    return {wac: wacTooltip(e, wacView), comparison: comparisonTooltip(e, comparisonView)};
}

/** The value written in the row whose label is `label`. */
function rowValue(html: string, label: string): string {
    const match = new RegExp(`${label}</span><b>([^<]*)</b>`).exec(html);
    expect(match, `row ${label}`).not.toBeNull();
    return match![1];
}

function wacMarkers(events: LotIncomeEvent[], isDark: boolean): any {
    const view = {
        displayMode: 'absolute',
        labels: {markerLegend: {income: 'Income'}},
        isDark,
        incomeMarkerEvents: events,
        priceLookupPoints: [{date: '2024-03-10', absolute: 101.5}],
        openingUnitPriceByLot: new Map<number, number>(),
        incomeTooltip: () => '',
    } as unknown as Parameters<typeof buildIncomeMarkerSeries>[0];
    return attachIncomeMarkers([], buildIncomeMarkerSeries(view))[0];
}

describe('the income marker tooltip, WAC and comparison', () => {
    it.each([false, true])('writes the same text in both charts (dark: %s)', (isDark) => {
        for (const kind of KINDS) {
            const {wac, comparison} = tooltips(event(kind), isDark);
            expect(wac).toBe(comparison);
        }
    });

    it('writes the date with its year in both', () => {
        const {wac, comparison} = tooltips(event('DIVIDEND'), false);
        expect(rowValue(wac, 'T-Date')).toContain('2024');
        expect(rowValue(comparison, 'T-Date')).toContain('2024');
    });

    it('writes the amount with its sign in both, a negative one too, and a dash without a rate', () => {
        for (const view of ['wac', 'comparison'] as const) {
            expect(rowValue(tooltips(event('DIVIDEND'), false)[view], 'T-Amount')).toBe('+12.50 EUR');
            expect(rowValue(tooltips(event('DIVIDEND', '-3.00'), false)[view], 'T-Amount')).toBe('-3.00 EUR');
            expect(rowValue(tooltips(event('DIVIDEND', null), false)[view], 'T-Amount')).toBe('—');
        }
    });

    it.each(KINDS)('paints the swatch of a %s with its own colour in both', (kind) => {
        for (const isDark of [false, true]) {
            const {wac, comparison} = tooltips(event(kind), isDark);
            expect(wac).toContain(`background:${incomeEventColor(kind, isDark)}`);
            expect(comparison).toContain(`background:${incomeEventColor(kind, isDark)}`);
        }
    });
});

describe('the WAC chart paints each income marker with the colour of its type', () => {
    it('gives each marker the colour of its type, in both themes', () => {
        for (const isDark of [false, true]) {
            const series = wacMarkers(
                KINDS.map((kind) => event(kind)),
                isDark,
            );
            expect(series.data.map((datum: any) => datum.itemStyle.color)).toEqual(KINDS.map((kind) => incomeEventColor(kind, isDark)));
        }
    });

    it('gives the series, which the legend draws, the dividend colour', () => {
        expect(wacMarkers([event('INTEREST')], false).itemStyle.color).toBe(incomeEventColor('DIVIDEND', false));
    });
});
