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
