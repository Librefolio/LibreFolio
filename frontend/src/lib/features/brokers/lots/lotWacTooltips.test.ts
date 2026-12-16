// @vitest-environment jsdom
/**
 * The WAC chart's marker tooltip (`lotWacTooltips.ts`), built from an event and a view with no chart. What the tooltip writes
 * of the prices on the quote scale is pinned through the chart in `LotWacPriceChart.quoteBase.test.ts`.
 *
 * DF-8 (the developer, 15/12): a tooltip is a detail, and a detail writes every digit it has. A split ratio is a decimal the
 * database keeps whole; it was cut at the eighth decimal. The same holds for the figures of a marker (DF-8h-3/4/5): a
 * quantity every digit (masked under privacy, D5′), a price per unit exact and public, an amount exact and personal —
 * `formatExactCurrencyAmountPlain` on the value's decimal text, where a price kept 4 significant digits and an amount 2
 * decimals. Each value here passes through a double (`safeDecimal`), so each stays within 15 significant digits.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it} from 'vitest';
import {setupI18n} from '$test/component';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {uiLocale} from '$lib/stores/app/uiLocale';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {formatExactDecimal, priceFractionDigits} from '$lib/utils/core/formatFixed';
import {NO_DECIMAL_CAP} from '$lib/utils/core/parseDecimalInput';
import {formatCurrencyAmountPlain, formatExactCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import type {EventMarkerDatum, LotTimelineEventSchema} from './lotWacChartData';
import type {LotWacLabels} from './lotWacLabels';
import {buildAxisTooltip, buildMarkerTooltip, type LotWacTooltipView} from './lotWacTooltips';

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

/** A marker event, as `LotTimelineEventSchema` carries it. */
function markerDatum(event: Record<string, unknown>): EventMarkerDatum {
    const full = {lot_id: 1, transaction_id: 2, date: '2026-01-12', broker_id: 1, ...event} as unknown as LotTimelineEventSchema;
    return {id: `marker-${String(event.kind)}`, date: '2026-01-12', absolute: 10, percent: null, category: 'event', event: full, transferDepartDate: null, transferArriveDate: null, verticalOffsetPx: 0} as unknown as EventMarkerDatum;
}

/** The value of the tooltip row named `label` (the labels read as their own keys), as the HTML holds it. */
function rowValue(html: string, label: string): string | null {
    return new RegExp(`<span>${label}</span><b>(.*?)</b>`).exec(html)?.[1] ?? null;
}

describe('buildMarkerTooltip — every figure is a detail: every digit (DF-8h-3/4/5)', () => {
    const BUY = {kind: 'BUY', quantity: '0.12345678912', unit_price: '0.000003457312', opening_value: '1234.56789'};
    const SELL = {kind: 'SELL', quantity: '2.5', close_unit_price: '98.712345', unit_price: '98.712345', proceeds: '246.7808625', realized_pnl: '-12.3456789'};

    beforeEach(() => {
        setPrivacyEnabled(false);
        // The expected quantity digits are typed: the premise that the tooltip writes en-US, checked.
        expect(uiLocale(), 'control: an English UI on jsdom’s en-US browser').toBe('en-US');
    });
    afterEach(() => setPrivacyEnabled(false));

    it('a bought quantity of 0.12345678912 reads whole, past the old tenth decimal', () => {
        expect(new Intl.NumberFormat('en-US', {maximumFractionDigits: 10}).format(0.12345678912), 'control: the old ten-decimal cap').toBe('0.1234567891');

        expect(rowValue(buildMarkerTooltip(markerDatum(BUY), view()), 'quantity')).toBe('0.12345678912');
    });

    it('a purchase price of 0.000003457312 reads every digit, public, where 4 significant digits were kept', () => {
        const {min, max} = priceFractionDigits(0.000003457312);
        const old = formatCurrencyAmountPlain(0.000003457312, 'EUR', {minFraction: min, maxFraction: max, sensitivity: 'public'});
        const expected = formatExactCurrencyAmountPlain('0.000003457312', 'EUR', {sensitivity: 'public'});
        expect(expected, 'control: the exact form tells the old one apart').not.toBe(old);

        expect(rowValue(buildMarkerTooltip(markerDatum(BUY), view()), 'unitPrice')).toBe(escapeHtml(expected));
    });

    it('an opening value of 1234.56789 reads every digit, where 2 decimals were kept', () => {
        const expected = formatExactCurrencyAmountPlain('1234.56789', 'EUR');
        expect(expected, 'control: the exact form tells the 2-decimal one apart').not.toBe(formatCurrencyAmountPlain(1234.56789, 'EUR'));

        expect(rowValue(buildMarkerTooltip(markerDatum(BUY), view()), 'openingValue')).toBe(escapeHtml(expected));
    });

    it('a sale reads its price, proceeds and realized P&L every digit', () => {
        const html = buildMarkerTooltip(markerDatum(SELL), view());

        expect(rowValue(html, 'salePrice')).toBe(escapeHtml(formatExactCurrencyAmountPlain('98.712345', 'EUR', {sensitivity: 'public'})));
        expect(rowValue(html, 'proceeds')).toBe(escapeHtml(formatExactCurrencyAmountPlain('246.7808625', 'EUR')));
        expect(rowValue(html, 'realizedPnl')).toBe(escapeHtml(formatExactCurrencyAmountPlain('-12.3456789', 'EUR')));
    });

    it('under privacy the quantity and the amounts are masked, the price per unit stays in the clear', () => {
        setPrivacyEnabled(true);
        const html = buildMarkerTooltip(markerDatum(BUY), view());

        expect(rowValue(html, 'quantity')).toBe(PRIVACY_PLACEHOLDER);
        expect(rowValue(html, 'openingValue')).toContain(PRIVACY_PLACEHOLDER);
        expect(html, 'no digit of the opening value').not.toMatch(/1[,.]?234/);
        expect(rowValue(html, 'unitPrice'), 'a price per unit is public').toBe(escapeHtml(formatExactCurrencyAmountPlain('0.000003457312', 'EUR', {sensitivity: 'public'})));
    });
});

describe('buildAxisTooltip — the pointed day’s prices, every digit (DF-8h-3)', () => {
    it('writes a WAC of 98.712345 whole, public', () => {
        const expected = formatExactCurrencyAmountPlain('98.712345', 'EUR', {sensitivity: 'public'});
        expect(expected, 'control: the exact form tells the 2-decimal one apart').not.toBe(formatCurrencyAmountPlain(98.712345, 'EUR', {sensitivity: 'public'}));

        const html = buildAxisTooltip([{seriesType: 'line', seriesName: 'WAC', value: ['2026-01-12', 98.712345], color: '#000000', axisValue: '2026-01-12'}], view());
        expect(html).toContain(escapeHtml(expected));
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

    it('subtracts the quantities as decimals, not as doubles: 0.3 after 0.1 is a change of 0.2', () => {
        expect(0.3 - 0.1, 'control: the doubles do not give 0.2').not.toBe(0.2);
        const datum = rowDatum('ADJUSTMENT_IN', {quantity: '0.2', lot_quantity_before: '0.1', lot_quantity_after: '0.3'});

        setPrivacyEnabled(false);
        expect(rowValue(buildMarkerTooltip(datum, view()), 'quantityEffect')).toBe('+0.2 (0.1 → 0.3)');

        setPrivacyEnabled(true);
        const masked = rowValue(buildMarkerTooltip(datum, view()), 'quantityEffect') ?? '';
        expect(masked).toContain(PRIVACY_PLACEHOLDER);
        expect(masked, 'no digit of a held quantity under privacy').not.toMatch(/\d/);
        setPrivacyEnabled(false);
    });
});
