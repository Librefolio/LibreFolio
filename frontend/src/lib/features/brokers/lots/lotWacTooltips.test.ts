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

/** A row as the backend sends it: the state of the lot around it is its own (K7a L8), the tooltip replays nothing. */
function rowDatum(kind: string, extra: Record<string, unknown>): EventMarkerDatum {
    const event = {lot_id: 1, transaction_id: 2, date: '2026-01-12', kind, broker_id: 1, quantity: '3', ...extra} as unknown as LotTimelineEventSchema;
    return {id: `${kind}-1`, date: '2026-01-12', absolute: 10, percent: null, category: kind === 'SELL' ? 'sell' : 'split', event, transferDepartDate: null, transferArriveDate: null, verticalOffsetPx: 0} as unknown as EventMarkerDatum;
}

describe('buildMarkerTooltip — the lot state is the row’s own', () => {
    it('a sale that leaves units open is partial and writes the residual the row says', () => {
        const html = buildMarkerTooltip(rowDatum('SELL', {lot_quantity_before: '10', lot_quantity_after: '7'}), view());
        expect(html).toContain('partialSale');
        expect(html).toContain('residualQuantity');
        expect(html).toContain('7');
    });

    it('a sale that closes the lot is complete and writes no residual', () => {
        const html = buildMarkerTooltip(rowDatum('SELL', {lot_quantity_before: '3', lot_quantity_after: '0'}), view());
        expect(html).toContain('completeSale');
        expect(html).not.toContain('residualQuantity');
    });

    it('a row with no state is a plain sale: no guess at the residual', () => {
        const html = buildMarkerTooltip(rowDatum('SELL', {}), view());
        expect(html).not.toContain('partialSale');
        expect(html).not.toContain('completeSale');
        expect(html).not.toContain('residualQuantity');
    });

    it('a split writes the quantities and unit costs before and after as the row says, and works none out from the ratio', () => {
        // Deliberately not ratio-consistent (ratio 2 would halve the price): the tooltip must show what it is given.
        const html = buildMarkerTooltip(rowDatum('SPLIT', {ratio: '2', lot_quantity_before: '10', lot_quantity_after: '20', lot_unit_cost_before: '8', lot_unit_cost_after: '3'}), view());
        const text = html.replace(/<[^>]+>/g, ' ');
        expect(text).toMatch(/10/);
        expect(text).toMatch(/20/);
        expect(text).toMatch(/8/);
        expect(text).toMatch(/3/);
        expect(text).not.toMatch(/\b4\b/);
    });

    it('a split row with no state writes dashes, not numbers worked out from the ratio and the quantity', () => {
        const html = buildMarkerTooltip(rowDatum('SPLIT', {ratio: '2', quantity: '20'}), view());
        const text = html.replace(/<[^>]+>/g, ' ');
        expect(text).not.toMatch(/\b10\b/);
        expect(text).toContain('—');
    });

    it('an adjustment writes the quantity effect from the row’s before and after', () => {
        const html = buildMarkerTooltip(rowDatum('ADJUSTMENT_OUT', {quantity: '-3', lot_quantity_before: '10', lot_quantity_after: '7'}), view());
        expect(html).toMatch(/10[^0-9]+7/);
    });
});
