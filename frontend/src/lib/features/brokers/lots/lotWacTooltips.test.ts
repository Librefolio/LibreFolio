// @vitest-environment jsdom
/**
 * The WAC chart's marker tooltip (`lotWacTooltips.ts`), built from an event and a view with no chart. What the tooltip writes
 * of the prices on the quote scale is pinned through the chart in `LotWacPriceChart.quoteBase.test.ts`.
 *
 * DF-8 (the developer, 15/12): a tooltip is a detail, and a detail writes every digit it has. A split ratio is a decimal the
 * database keeps whole; it was cut at the eighth decimal.
 */
import {beforeAll, describe, expect, it} from 'vitest';
import {setupI18n} from '$test/component';
import {formatExactDecimal} from '$lib/utils/core/formatFixed';
import {NO_DECIMAL_CAP} from '$lib/utils/core/parseDecimalInput';
import type {EventMarkerDatum, LotTimelineEventSchema} from './lotWacChartData';
import type {LotWacLabels} from './lotWacLabels';
import {buildMarkerTooltip, type LotWacTooltipView} from './lotWacTooltips';

/** Every label reads as its own key, so a row is found by what it names. */
const labels = new Proxy({}, {get: (_target, key) => (key === 'eventType' ? new Proxy({}, {get: (_inner, kind) => String(kind)}) : String(key))}) as unknown as LotWacLabels;

function view(): LotWacTooltipView {
    return {
        t: (key) => key,
        labels,
        currency: 'EUR',
        isDark: false,
        displayMode: 'absolute',
        brokerName: (id) => `Broker ${id}`,
        scaleUnitPrice: (value) => value,
        eventStateSnapshots: new Map(),
    };
}

function splitDatum(ratio: string): EventMarkerDatum {
    const event = {lot_id: 1, transaction_id: 2, date: '2026-01-12', kind: 'SPLIT', broker_id: 1, quantity: '20', ratio} as unknown as LotTimelineEventSchema;
    return {id: 'split-1', date: '2026-01-12', absolute: 10, percent: null, category: 'split', event, transferDepartDate: null, transferArriveDate: null, verticalOffsetPx: 0} as unknown as EventMarkerDatum;
}

beforeAll(async () => {
    await setupI18n();
});

describe('buildMarkerTooltip — the split ratio', () => {
    it('writes a ratio of twelve decimals whole, not cut at the eighth', () => {
        const expected = `${formatExactDecimal('1.123456789012', {minFrac: 0, maxFrac: NO_DECIMAL_CAP})}:1`;
        expect(expected.replace(/\D/g, ''), 'control: the expected text keeps the twelve decimals put in').toBe('11234567890121');

        expect(buildMarkerTooltip(splitDatum('1.123456789012'), view())).toContain(expected);
    });

    it('writes a whole ratio without decimals: 2 reads 2:1', () => {
        expect(buildMarkerTooltip(splitDatum('2'), view())).toContain('2:1');
    });
});
