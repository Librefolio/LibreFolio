/**
 * fxConversionHelper — pure unit tests (node env, no jsdom): the implied rate, the spread and the info tooltip of an
 * FX_CONVERSION pair.
 *
 * The first block: the tooltip's data when no market rate is usable, and its market-not-available branch. The last block
 * (C-97c-4): the tooltip's rates and spread keep their significant digits. Its figures are typed, under an English UI on
 * an en-US browser: Node's `navigator.language` follows the host's ICU locale, so the browser is pinned to en-US before
 * any import, as the chart helpers' tests pin it (the interface locale takes its region from it, M-18). The labels come
 * from a `t` that echoes its key, so a line is found by its key, never by a word.
 */
import {afterAll, beforeEach, describe, expect, it, vi} from 'vitest';

// The browser, pinned before any import: the interface locale takes its region from it.
vi.hoisted(() => {
    vi.stubGlobal('navigator', {language: 'en-US', languages: ['en-US']});
});

import {uiLocale} from '$lib/stores/app/uiLocale';
import {buildFxTooltipData, buildFxTooltipHtml, computeFxConversionInfo, computeSpread} from './fxConversionHelper';

const t = (key: string) => key;

afterAll(() => {
    vi.unstubAllGlobals();
});

describe('fxConversionHelper', () => {
    it('builds no-market tooltip data when the FX point has a zero rate', () => {
        const info = computeFxConversionInfo('-100', 'USD', '90', 'EUR');

        if (!info) throw new Error('Expected non-null FX conversion info');
        const data = buildFxTooltipData(info, {
            date: '2024-01-01',
            rate: 0,
            inverseRate: null,
            backwardFillInfo: {actualRateDate: '2023-12-29', daysBack: 3},
        });

        expect(data).toMatchObject({
            impliedRate: '0.9',
            base: 'USD',
            quote: 'EUR',
            marketRate: null,
            marketDate: null,
            staleDays: null,
            spread: null,
        });
    });

    it('builds no-market tooltip data when the FX point has a null rate', () => {
        const info = computeFxConversionInfo('-100', 'USD', '90', 'EUR');

        if (!info) throw new Error('Expected non-null FX conversion info');
        const data = buildFxTooltipData(info, {
            date: '2024-01-01',
            rate: null,
            inverseRate: null,
            backwardFillInfo: {actualRateDate: '2023-12-29', daysBack: 3},
        });

        expect(data).toMatchObject({
            impliedRate: '0.9',
            base: 'USD',
            quote: 'EUR',
            marketRate: null,
            marketDate: null,
            staleDays: null,
            spread: null,
        });
    });

    it('renders the market-not-available branch when market rate is null', () => {
        const html = buildFxTooltipHtml(
            {
                impliedRate: '0.9',
                base: 'USD',
                quote: 'EUR',
                marketRate: null,
                marketDate: null,
                staleDays: null,
                spread: null,
            },
            t,
        );

        expect(html).toContain('transactions.fxInfo.marketNotAvailable');
        expect(html).not.toContain('transactions.fxInfo.marketRate');
    });
});

/**
 * C-97c-4 (decision D-C97c-1 of the coordinator, 17/10): a rate on screen keeps its significant digits; DF-8h-8: every
 * digit, never through a float.
 *
 * The tooltip writes the implied rate, the market rate and the spread between them as decimal text, every digit, in the
 * locale, four decimals at least (`0.9000`); the spread signed, `+` above zero and no sign at zero. 1,000,000 VND
 * converted into 41.20 USD reads 0.0000412 against a market of 0.0000391, a spread of +0.0000021 (with four fixed
 * decimals, before C-97c-4: `0.0000`, `0.0000`, `+0.0000`). The percentage of the spread reads two decimals, rounded on
 * its text.
 *
 * Reading. The tooltip is an HTML string with no handle in it: a line is a `<div>` of it read as text, found by the key
 * its label echoes, and the figure is the first token after the label.
 */
describe('buildFxTooltipHtml — the rates and the spread keep every digit (C-97c-4, DF-8h-8)', () => {
    const IMPLIED = 'transactions.fxInfo.impliedRate';
    const MARKET = 'transactions.fxInfo.marketRate';
    const SPREAD = 'transactions.fxInfo.spread';

    /** The tooltip's lines as text: each `<div>` of it, its tags dropped and its whitespace runs collapsed. */
    function linesOf(html: string): string[] {
        return html
            .split(/<\/?div\b[^>]*>/)
            .map((chunk) =>
                chunk
                    .replace(/<[^>]*>/g, '')
                    .replace(/\s+/g, ' ')
                    .trim(),
            )
            .filter((line) => line !== '');
    }

    /** The line labelled `key`, after its label. */
    function lineOf(html: string, key: string): string {
        const line = linesOf(html).find((text) => text.startsWith(`${key}:`));
        if (line === undefined) throw new Error(`no line labelled ${key} in the tooltip: ${html}`);
        return line.slice(key.length + 1).trim();
    }

    /** The figure the line labelled `key` writes: the first token after its label. */
    function figureOf(html: string, key: string): string {
        return lineOf(html, key).split(' ')[0];
    }

    /** The three figures of a tooltip with a market rate: the implied rate, the market rate and the spread. */
    function figuresOf(html: string): {implied: string; market: string; spread: string} {
        return {implied: figureOf(html, IMPLIED), market: figureOf(html, MARKET), spread: figureOf(html, SPREAD)};
    }

    beforeEach(() => {
        // The expected digits are typed: the premise that the tooltip is written en-US, checked.
        expect(uiLocale(), 'control: an English UI on the en-US browser this file pins is written en-US').toBe('en-US');
    });

    it('1,000,000 VND into 41.20 USD: implied rate 0.0000412, market rate 0.0000391, spread +0.0000021', () => {
        const info = computeFxConversionInfo('-1000000', 'VND', '41.2', 'USD');
        if (!info) throw new Error('Expected non-null FX conversion info');
        const data = buildFxTooltipData(info, {date: '2026-10-16', rate: 0.0000391, inverseRate: 25575.4475703325, backwardFillInfo: null});

        expect(figuresOf(buildFxTooltipHtml(data, t))).toEqual({implied: '0.0000412', market: '0.0000391', spread: '+0.0000021'});
    });

    it('a spread below the market reads -0.0000021', () => {
        const html = buildFxTooltipHtml({impliedRate: '0.0000391', base: 'VND', quote: 'USD', marketRate: '0.0000412', marketDate: null, staleDays: null, spread: {absolute: '-0.0000021', percent: '-5.09708737864078'}}, t);

        expect(figureOf(html, SPREAD)).toBe('-0.0000021');
    });

    it('EUR→USD at 1.0823 against 1.0801 reads 1.0823, 1.0801, +0.0022 (+0.20%), and a zero spread 0.0000 (0.00%) with no sign', () => {
        const wide = buildFxTooltipHtml({impliedRate: '1.0823', base: 'EUR', quote: 'USD', marketRate: '1.0801', marketDate: null, staleDays: null, spread: {absolute: '0.0022', percent: '0.203684844'}}, t);
        const flat = buildFxTooltipHtml({impliedRate: '1.0801', base: 'EUR', quote: 'USD', marketRate: '1.0801', marketDate: null, staleDays: null, spread: {absolute: '0', percent: '0'}}, t);

        expect({wide: figuresOf(wide), flat: figuresOf(flat)}).toEqual({
            wide: {implied: '1.0823', market: '1.0801', spread: '+0.0022'},
            flat: {implied: '1.0801', market: '1.0801', spread: '0.0000'},
        });
        expect(lineOf(wide, SPREAD)).toBe('+0.0022 (+0.20%)');
        expect(lineOf(flat, SPREAD)).toBe('0.0000 (0.00%)');
    });

    it('a negative spread reads its percentage signed: -0.0022 (-0.20%)', () => {
        const html = buildFxTooltipHtml({impliedRate: '1.0801', base: 'EUR', quote: 'USD', marketRate: '1.0823', marketDate: null, staleDays: null, spread: computeSpread('1.0801', '1.0823')}, t);

        expect(lineOf(html, SPREAD)).toBe('-0.0022 (-0.20%)');
    });

    it('a spread whose percentage rounds to zero reads 0.00%, never -0.00% or +0.00%', () => {
        const below = buildFxTooltipHtml({impliedRate: '0.99999', base: 'EUR', quote: 'USD', marketRate: '1', marketDate: null, staleDays: null, spread: computeSpread('0.99999', '1')}, t);
        const above = buildFxTooltipHtml({impliedRate: '1.00001', base: 'EUR', quote: 'USD', marketRate: '1', marketDate: null, staleDays: null, spread: computeSpread('1.00001', '1')}, t);

        expect(lineOf(below, SPREAD)).toBe('-0.00001 (0.00%)');
        expect(lineOf(above, SPREAD)).toBe('+0.00001 (0.00%)');
    });

    it('the implied rate keeps its 15 significant digits: 3 into 1 reads 0.333333333333333', () => {
        const info = computeFxConversionInfo('3', 'USD', '1', 'EUR');
        if (!info) throw new Error('Expected non-null FX conversion info');

        expect(figureOf(buildFxTooltipHtml(buildFxTooltipData(info, null), t), IMPLIED)).toBe('0.333333333333333');
    });
});

/**
 * DF-8h-8: the implied rate of the form and of the bulk editor, on the amounts' decimal text, never through a float.
 * `|to| / |from|` at 15 significant digits, half-even, as the backend's `fx_rates.implied_rate` the import reads.
 */
describe('computeFxConversionInfo — exact, on decimal text (DF-8h-8)', () => {
    it('100 paid, 108.5 received: 1.085 exactly, whatever the signs', () => {
        expect(computeFxConversionInfo('-100', 'EUR', '108.5', 'USD')).toEqual({impliedRate: '1.085', base: 'EUR', quote: 'USD'});
        expect(computeFxConversionInfo('100', 'EUR', '-108.5', 'USD')?.impliedRate).toBe('1.085');
    });

    it('a periodic ratio stops at 15 significant digits, half-even', () => {
        expect(computeFxConversionInfo('3', 'USD', '2', 'EUR')?.impliedRate).toBe('0.666666666666667');
        // 0.1 + 0.2 is no float here: 0.3 / 0.1 is 3.
        expect(computeFxConversionInfo('0.1', 'USD', '0.3', 'EUR')?.impliedRate).toBe('3');
    });

    it('accepts the amounts as the form holds them: grouped or with a comma is not decimal text, so no rate', () => {
        expect(computeFxConversionInfo('1,000', 'USD', '900', 'EUR')).toBeNull();
    });

    it.each([
        ['a zero paid amount', '0', 'USD', '90', 'EUR'],
        ['a zero received amount', '-100', 'USD', '0', 'EUR'],
        ['one currency', '-100', 'EUR', '90', 'EUR'],
        ['an empty amount', '', 'USD', '90', 'EUR'],
        ['an amount that is no number', 'abc', 'USD', '90', 'EUR'],
    ])('no rate for %s', (_label, from, fromCode, to, toCode) => {
        expect(computeFxConversionInfo(from, fromCode, to, toCode)).toBeNull();
    });
});

/**
 * DF-6 (DEC-4): a spread needs a market rate to measure against. With a market rate of 0, missing or not a number there
 * is no spread: `computeSpread` answers null and the tooltip writes «—», never a spread of 0 % that reads as «the
 * conversion was at the market rate». DF-8h-8: the spread is exact decimal text too.
 */
describe('fxConversionHelper — no market rate, no spread (DF-6)', () => {
    it.each([
        ['zero', '0'],
        ['not a number', 'abc'],
        ['negative', '-1.08'],
    ])('computeSpread against a market rate that is %s: null', (_label, market) => {
        expect(computeSpread('1.1', market)).toBeNull();
    });

    it('computeSpread against a usable market rate: exact difference and percentage', () => {
        expect(computeSpread('1.1', '1')).toEqual({absolute: '0.1', percent: '10'});
        expect(computeSpread('0.0000391', '0.0000412')).toEqual({absolute: '-0.0000021', percent: '-5.09708737864078'});
    });

    it.each([
        ['NaN', Number.NaN],
        ['negative', -1.08],
        ['infinite', Number.POSITIVE_INFINITY],
    ])('a market rate that is %s in the FX point is no market rate', (_label, rate) => {
        const info = computeFxConversionInfo('-100', 'USD', '90', 'EUR');
        if (!info) throw new Error('Expected non-null FX conversion info');

        const data = buildFxTooltipData(info, {date: '2024-01-01', rate, inverseRate: null, backwardFillInfo: null});

        expect(data).toMatchObject({marketRate: null, spread: null});
    });

    it('the market rate of the FX point becomes its decimal text, and the spread is measured on it', () => {
        const info = computeFxConversionInfo('-100', 'EUR', '108.5', 'USD');
        if (!info) throw new Error('Expected non-null FX conversion info');

        const data = buildFxTooltipData(info, {date: '2024-01-01', rate: 1.0801, inverseRate: 0.925840199981483, backwardFillInfo: {actualRateDate: '2023-12-29', daysBack: 3}});

        expect(data).toEqual({
            impliedRate: '1.085',
            base: 'EUR',
            quote: 'USD',
            marketRate: '1.0801',
            marketDate: '2023-12-29',
            staleDays: 3,
            spread: {absolute: '0.0049', percent: '0.453661697990927'},
        });
    });

    it('a tooltip with a market rate and no spread writes «—» on the spread line', () => {
        const html = buildFxTooltipHtml({impliedRate: '1.0823', base: 'EUR', quote: 'USD', marketRate: '1.0801', marketDate: null, staleDays: null, spread: null}, t);
        const spreadLine = html
            .split(/<\/?div\b[^>]*>/)
            .map((chunk) =>
                chunk
                    .replace(/<[^>]*>/g, '')
                    .replace(/\s+/g, ' ')
                    .trim(),
            )
            .find((line) => line.startsWith('transactions.fxInfo.spread'));

        expect(spreadLine, 'the spread line is there').toBeDefined();
        expect(spreadLine).toContain('—');
        expect(spreadLine).not.toMatch(/\d/);
    });
});

/**
 * H2-4: the import's preview asks the market rate only when the tooltip opens. Until it arrives the caller says so
 * (`loading`), and the tooltip says it is loading instead of «not available».
 */
describe('buildFxTooltipHtml — a market rate still on its way (H2-4)', () => {
    const DATA = {impliedRate: '0.9', base: 'USD', quote: 'EUR', marketRate: null, marketDate: null, staleDays: null, spread: null};

    it('loading: the tooltip says it is loading, not that there is no market rate', () => {
        const html = buildFxTooltipHtml(DATA, t, true);

        expect(html).toContain('transactions.fxInfo.loading');
        expect(html).not.toContain('transactions.fxInfo.marketNotAvailable');
    });

    it('not loading: the tooltip says the market rate is not available', () => {
        expect(buildFxTooltipHtml(DATA, t)).toContain('transactions.fxInfo.marketNotAvailable');
    });

    it('an FX point not there yet and one that does not exist build the same data: the caller tells them apart', () => {
        const info = computeFxConversionInfo('-100', 'USD', '90', 'EUR');
        if (!info) throw new Error('Expected non-null FX conversion info');

        expect(buildFxTooltipData(info, undefined)).toEqual(buildFxTooltipData(info, null));
    });
});
