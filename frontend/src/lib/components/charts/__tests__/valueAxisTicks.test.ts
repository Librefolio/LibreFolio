/**
 * valueAxisTicks.test.ts — the one way a value axis writes its ticks (D18: exact digits, compact form of the language),
 * the two privacy classes of a tick, and the edges a chart computes from its data (D25), checked on the labels a real
 * ECharts instance draws.
 */
import * as echarts from 'echarts';
import {afterEach, beforeEach, describe, expect, it} from 'vitest';
import {waitLocale} from 'svelte-i18n';
import '$lib/i18n';
import {currentLanguage} from '$lib/stores/app/language';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {uiLocale} from '$lib/stores/app/uiLocale';
import {formatAxisAmount, formatAxisNumber, formatPriceAxisTick, hideRawEdgeLabels, type AxisBound} from '../valueAxisTicks';

/** The compact suffixes and separators come from ICU: the oracle is the same `Intl` call the rule names. */
const exactCompact = (value: number, locale: string | string[]) => new Intl.NumberFormat(locale, {notation: 'compact', maximumSignificantDigits: 15}).format(value);

beforeEach(() => setPrivacyEnabled(false));
afterEach(() => setPrivacyEnabled(false));

describe('formatAxisNumber', () => {
    it.each([
        [1250, '1.25K'],
        [12345, '12.345K'],
        [2_500_000, '2.5M'],
        [-1250, '-1.25K'],
        [2000, '2K'],
        [999, '999'],
        [0.0012, '0.0012'],
        [0.1 + 0.2, '0.3'],
        [0, '0'],
        [-0, '0'],
    ])('writes %s as %s', (value, text) => {
        expect(formatAxisNumber(value, 'en-US')).toBe(text);
    });

    it('gives two ticks that differ by little two different labels', () => {
        const labels = [1000, 1020, 1040, 0.001, 0.002].map((value) => formatAxisNumber(value, 'en-US'));
        expect(new Set(labels).size).toBe(labels.length);
    });

    it.each(['en', 'it', 'fr', 'es'])('writes the short form of %s', (locale) => {
        for (const value of [1250, 55588, 2_500_000, -1250]) expect(formatAxisNumber(value, locale)).toBe(exactCompact(value, locale));
    });
});

describe('formatPriceAxisTick — a price or exchange-rate axis', () => {
    async function uiLanguage(lang: 'en' | 'it'): Promise<void> {
        currentLanguage.set(lang);
        await waitLocale(lang);
    }

    afterEach(async () => uiLanguage('en'));

    it('writes a thousand and above as the language writes it compact, not with a hand-written k', async () => {
        await uiLanguage('it');
        for (const value of [1000, 2500, -12_345, 2_500_000]) expect(formatPriceAxisTick(value)).toBe(exactCompact(value, uiLocale()));
        expect(formatPriceAxisTick(2_500_000)).not.toContain('k');
    });

    it('keeps two decimals from one, and up to four under it', async () => {
        await uiLanguage('en');
        expect([999.999, 12.5, -1, 0.5, 0.12345, 0].map(formatPriceAxisTick)).toEqual(['1,000.00', '12.50', '-1.00', '0.5', '0.1235', '0']);
    });

    it('is not told apart by the index ECharts passes as a second argument', async () => {
        await uiLanguage('en');
        const asEcharts = formatPriceAxisTick as (value: number, index: number) => string;
        expect(asEcharts(2500, 3)).toBe(exactCompact(2500, uiLocale()));
    });
});

describe('formatAxisNumber — without a locale, the interface language (M-18)', () => {
    async function uiLanguage(lang: 'en' | 'it'): Promise<void> {
        currentLanguage.set(lang);
        await waitLocale(lang);
    }

    afterEach(async () => uiLanguage('en'));

    it('writes what it writes when handed the interface locale', async () => {
        await uiLanguage('it');
        const ticks = [1250, 2_500_000, 3.14159, -7];
        expect(ticks.map((value) => formatAxisNumber(value))).toEqual(ticks.map((value) => formatAxisNumber(value, uiLocale())));
        // Control: Italian really writes them differently from English.
        expect(ticks.map((value) => formatAxisNumber(value))).not.toEqual(ticks.map((value) => formatAxisNumber(value, 'en-US')));
    });
});

describe('formatAxisAmount', () => {
    it('is the plain tick while privacy is off', () => {
        for (const value of [1250, -1250, 0]) expect(formatAxisAmount(value, 'en-US')).toBe(formatAxisNumber(value, 'en-US'));
    });

    it('keeps the sign outside the mask and the suffix inside it', () => {
        setPrivacyEnabled(true);
        expect([1250, -1250, 0].map((value) => formatAxisAmount(value, 'en-US'))).toEqual(['•••', '-•••', '•••']);
    });

    it('keeps the minus the locale writes', () => {
        const locale = 'sv-SE';
        // Precondition: sv-SE writes U+2212, so this can tell it from a hyphen.
        expect(formatAxisNumber(-5, locale).startsWith('−')).toBe(true);
        setPrivacyEnabled(true);
        expect(formatAxisAmount(-5, locale)).toBe('−•••');
    });
});

describe('hideRawEdgeLabels', () => {
    const format = (value: number) => `v${value}`;

    it('blanks the label on a given bound and keeps the others', () => {
        const ticks = hideRawEdgeLabels({min: 101.234, max: 118.987}, format);
        expect([101.234, 105, 118.987].map(ticks.formatter)).toEqual(['', 'v105', '']);
    });

    it('keeps the label of a bound of 0', () => {
        const ticks = hideRawEdgeLabels({min: 0, max: null}, format);
        expect([0, 50].map(ticks.formatter)).toEqual(['v0', 'v50']);
    });

    it('returns no min or max the axis did not set', () => {
        expect(Object.keys(hideRawEdgeLabels<{scale: boolean; min?: AxisBound; max?: AxisBound}>({scale: true}, format).bounds)).toEqual(['scale']);
    });

    /** The numeric labels ECharts draws on the value axis of a line, with the given bounds. */
    function drawn(bounds: {min?: AxisBound; max?: AxisBound; scale?: boolean}, data: number[]): string[] {
        const ticks = hideRawEdgeLabels(bounds, (value) => `v${value}`);
        const chart = echarts.init(null, null, {renderer: 'svg', ssr: true, width: 800, height: 320});
        chart.setOption({
            animation: false,
            xAxis: {type: 'category', data: data.map((_, index) => `c${index}`)},
            yAxis: {type: 'value', ...(ticks.bounds as object), axisLabel: {formatter: ticks.formatter}},
            series: [{type: 'line', data}],
        });
        const svg = chart.renderToSVGString();
        chart.dispose();
        return [...svg.matchAll(/<text[^>]*>(v[^<]*)<\/text>/g)].map((match) => match[1]);
    }

    it.each([
        ['numbers', {scale: true, min: 9752.3456, max: 12345.6789}, [10000, 11000, 12000], [9752.3456, 12345.6789]],
        ['callbacks', {scale: true, min: (extent: {min: number}) => Math.min(extent.min, 0), max: (extent: {max: number}) => Math.max(extent.max, 0)}, [-3.456789, 2, 8.123456789], [-3.456789, 8.123456789]],
    ])('on a drawn axis bounded by %s, labels the round ticks and no raw edge', (_kind, bounds, data, edges) => {
        const labels = drawn(bounds, data);
        expect(labels.length).toBeGreaterThan(2);
        for (const edge of edges) expect(labels).not.toContain(`v${edge}`);
    });
});
