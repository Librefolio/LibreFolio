/**
 * The income markers the WAC chart and the comparison chart share: the tooltip's rows and the options each chart gives
 * it, the datum, the scatter series, the labels with their English fallbacks.
 */
import {describe, expect, it} from 'vitest';
import {buildIncomeEventTooltip, buildIncomeMarkerLabels, buildIncomeMarkerScatter, incomeMarkerDatum, LOT_INCOME_MARKER_SERIES_ID, type IncomeTooltipView, type LotIncomeEvent} from './lotIncomeMarkers';

const words: Record<string, string> = {
    'brokers.lots.incomeMarkerDividend': 'Div-W',
    'brokers.lots.incomeMarkerInterest': 'Int-W',
    'brokers.lots.incomeMarkerReward': 'Rew-W',
    'brokers.lots.incomeMarkerType': 'Type-W',
    'brokers.lots.incomeMarkerDate': 'Date-W',
    'brokers.lots.incomeMarkerBroker': 'Broker-W',
    'brokers.lots.incomeMarkerAmount': 'Amount-W',
    'brokers.lots.incomeMarkerLotCount': 'Lots-W',
};
const translate = (key: string): string => words[key] ?? key;

function event(overrides: Partial<LotIncomeEvent> = {}): LotIncomeEvent {
    return {type: 'DIVIDEND', date: '2024-03-15', broker_id: 7, amount: '12.50', lot_ids: [1, 2], ...overrides};
}

function view(overrides: Partial<IncomeTooltipView> = {}): IncomeTooltipView {
    return {
        labels: buildIncomeMarkerLabels(translate),
        isDark: false,
        currency: 'EUR',
        brokerName: (id) => (id == null ? 'No broker' : `Broker ${id}`),
        colorOf: () => '#123456',
        dateWithYear: false,
        signedAmount: false,
        ...overrides,
    };
}

/** The value written in the row whose label is `label`. */
function rowValue(html: string, label: string): string {
    const match = new RegExp(`${label}</span><b>([^<]*)</b>`).exec(html);
    expect(match, `row ${label}`).not.toBeNull();
    return match![1];
}

describe('buildIncomeMarkerLabels', () => {
    it('uses the translation of each key', () => {
        const labels = buildIncomeMarkerLabels(translate);
        expect([labels.dividend, labels.interest, labels.reward, labels.type, labels.date, labels.broker, labels.amount, labels.lotCount]).toEqual(['Div-W', 'Int-W', 'Rew-W', 'Type-W', 'Date-W', 'Broker-W', 'Amount-W', 'Lots-W']);
    });

    it('falls back to the English word, never to the key', () => {
        const labels = buildIncomeMarkerLabels((key) => key);
        expect(labels).toEqual({
            dividend: 'Dividend',
            interest: 'Interest',
            reward: 'Reward',
            type: 'Type',
            date: 'Transaction date',
            broker: 'Broker',
            amount: 'Amount',
            lotCount: 'Lots involved',
        });
    });
});

describe('buildIncomeEventTooltip', () => {
    it('is empty without an event', () => {
        expect(buildIncomeEventTooltip(null, view())).toBe('');
    });

    it('writes the five rows, the type as the header, and the swatch the chart chose', () => {
        const html = buildIncomeEventTooltip(event(), view());
        expect(rowValue(html, 'Type-W')).toBe('Div-W');
        expect(rowValue(html, 'Broker-W')).toBe('Broker 7');
        expect(rowValue(html, 'Lots-W')).toBe('2');
        expect(html).toContain('background:#123456');
        expect(html.indexOf('Div-W')).toBeLessThan(html.indexOf('Type-W'));
    });

    it.each([
        ['DIVIDEND', 'Div-W'],
        ['INTEREST', 'Int-W'],
        ['REWARD', 'Rew-W'],
    ] as const)('names a %s distribution', (type, word) => {
        expect(rowValue(buildIncomeEventTooltip(event({type}), view()), 'Type-W')).toBe(word);
    });

    it('asks the chart for the colour of the event type', () => {
        const colors = {DIVIDEND: '#aa0000', INTEREST: '#00aa00', REWARD: '#0000aa'};
        const html = buildIncomeEventTooltip(event({type: 'REWARD'}), view({colorOf: (type) => colors[type]}));
        expect(html).toContain('background:#0000aa');
        expect(html).not.toContain('#aa0000');
    });

    it('writes the date without its year or with it, as the chart asked', () => {
        const without = rowValue(buildIncomeEventTooltip(event(), view({dateWithYear: false})), 'Date-W');
        const withYear = rowValue(buildIncomeEventTooltip(event(), view({dateWithYear: true})), 'Date-W');
        expect(without).not.toContain('2024');
        expect(withYear).toContain('2024');
    });

    it('writes the amount with its sign only when the chart asked', () => {
        expect(rowValue(buildIncomeEventTooltip(event(), view({signedAmount: false})), 'Amount-W')).toBe('12.50 EUR');
        expect(rowValue(buildIncomeEventTooltip(event(), view({signedAmount: true})), 'Amount-W')).toBe('+12.50 EUR');
        expect(rowValue(buildIncomeEventTooltip(event({amount: '-3.00'}), view({signedAmount: true})), 'Amount-W')).toBe('-3.00 EUR');
    });

    it('writes a dash for an amount with no rate to the target currency', () => {
        expect(rowValue(buildIncomeEventTooltip(event({amount: null}), view()), 'Amount-W')).toBe('—');
    });

    it('counts no lots when the event carries none', () => {
        expect(rowValue(buildIncomeEventTooltip(event({lot_ids: []}), view()), 'Lots-W')).toBe('0');
    });

    it('escapes what the user can name', () => {
        const html = buildIncomeEventTooltip(event(), view({brokerName: () => '<b>x</b>'}));
        expect(html).toContain('&lt;b&gt;x&lt;/b&gt;');
    });
});

describe('incomeMarkerDatum', () => {
    it('puts the marker on the event day at the given height, with the event in tow', () => {
        const e = event();
        expect(incomeMarkerDatum(e, 101.5, '#abcdef')).toEqual({value: ['2024-03-15', 101.5], incomeEvent: e, itemStyle: {color: '#abcdef', opacity: 0.95}});
    });
});

describe('buildIncomeMarkerScatter', () => {
    const e = event();
    const data = [incomeMarkerDatum(e, 1, '#111111')];
    const incomeTooltip = (ev: LotIncomeEvent | null): string => `tip:${ev?.type ?? 'none'}`;

    it('draws 2×16 px rects under the shared series id', () => {
        const series = buildIncomeMarkerScatter({name: 'n', data, incomeTooltip, z: 5}) as any;
        expect(series).toMatchObject({id: LOT_INCOME_MARKER_SERIES_ID, name: 'n', type: 'scatter', symbol: 'rect', symbolSize: [2, 16], clip: true, z: 5, emphasis: {scale: 1.4}});
        expect(series.data).toBe(data);
    });

    it('gives the series its own colour only when the chart asked, and a layer only when asked', () => {
        const plain = buildIncomeMarkerScatter({name: 'n', data, incomeTooltip, z: 8}) as any;
        expect('itemStyle' in plain).toBe(false);
        expect('zlevel' in plain).toBe(false);
        const full = buildIncomeMarkerScatter({name: 'n', data, incomeTooltip, z: 8, seriesColor: '#222222', zlevel: 0}) as any;
        expect(full.itemStyle).toEqual({color: '#222222', opacity: 0.95});
        expect(full.zlevel).toBe(0);
    });

    it('reads the event of the pointed marker for the tooltip', () => {
        const series = buildIncomeMarkerScatter({name: 'n', data, incomeTooltip, z: 5}) as any;
        expect(series.tooltip.trigger).toBe('item');
        expect(series.tooltip.formatter({data: {incomeEvent: e}})).toBe('tip:DIVIDEND');
        expect(series.tooltip.formatter({})).toBe('tip:none');
    });
});
