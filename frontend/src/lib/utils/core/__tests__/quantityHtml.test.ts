/**
 * DF-8h-0: a quantity of a table, compact (DF-8: `max(2, decimals for 2 significant digits)` half-up, trailing zeros down
 * to `minFraction`, 0 by default), and a quantity of a detail with every digit. Masked where its context masks it — a
 * lot, a position (D5′) — and then without `data-copy-text`: the whole value would give away what the mask hides.
 */
import {afterEach, describe, expect, it} from 'vitest';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import * as quantityModule from '../quantityHtml';

interface QuantityOptions {
    minFraction?: number;
    masked?: boolean;
    showSign?: boolean;
    locale?: string;
}
const mod = quantityModule as unknown as {
    formatCompactQuantityHtml: (text: string, opts?: QuantityOptions) => string;
    formatExactQuantityPlain: (text: string, opts?: QuantityOptions) => string;
};
const EN = {locale: 'en-US'};

afterEach(() => setPrivacyEnabled(false));

describe('formatCompactQuantityHtml — a quantity of a table (DF-8h-0)', () => {
    it('compact, with the whole value in data-copy-text only when digits were dropped', () => {
        expect(mod.formatCompactQuantityHtml('0.12345678', EN)).toBe('<span class="quantity" data-copy-text="0.12345678">0.12</span>');
        expect(mod.formatCompactQuantityHtml('10', EN)).toBe('<span class="quantity">10</span>');
        expect(mod.formatCompactQuantityHtml('1234.5', EN)).toBe('<span class="quantity">1,234.5</span>');
    });

    it('pads to minFraction, the decimals of its aligned column', () => {
        expect(mod.formatCompactQuantityHtml('10', {...EN, minFraction: 1})).toBe('<span class="quantity">10.0</span>');
    });

    it('signs: - below zero, + above it with showSign; the copy keeps the sign', () => {
        expect(mod.formatCompactQuantityHtml('-0.12345678', EN)).toBe('<span class="quantity" data-copy-text="-0.12345678">-0.12</span>');
        expect(mod.formatCompactQuantityHtml('3', {...EN, showSign: true})).toBe('<span class="quantity">+3</span>');
    });

    it('a masked quantity hides its number under privacy, and carries no copy text', () => {
        setPrivacyEnabled(true);
        const html = mod.formatCompactQuantityHtml('0.12345678', {...EN, masked: true});
        expect(html).toContain(PRIVACY_PLACEHOLDER);
        expect(html).not.toContain('data-copy-text');
        expect(html).not.toContain('0.12');
        expect(mod.formatCompactQuantityHtml('0.12345678', EN), 'not masked: privacy does not touch it').toContain('0.12');
    });

    it('a text that is no decimal comes back escaped, never as HTML', () => {
        expect(mod.formatCompactQuantityHtml('<b>', EN)).not.toContain('<b>');
    });
});

describe('formatExactQuantityPlain — a quantity of a detail, every digit (DF-8h-0)', () => {
    it('every digit, in the locale', () => {
        expect(mod.formatExactQuantityPlain('1234.000000000123', EN)).toBe('1,234.000000000123');
        expect(mod.formatExactQuantityPlain('0.000000000000123456789012345', EN)).toBe('0.000000000000123456789012345');
    });

    it('masked under privacy when its context masks it', () => {
        setPrivacyEnabled(true);
        expect(mod.formatExactQuantityPlain('12.5', {...EN, masked: true})).toBe(PRIVACY_PLACEHOLDER);
        expect(mod.formatExactQuantityPlain('-12.5', {...EN, masked: true})).toBe(`-${PRIVACY_PLACEHOLDER}`);
    });
});

describe('formatCompactNumberHtml — a public number of a table (DF-8h-3)', () => {
    afterEach(() => setPrivacyEnabled(false));

    it('2 decimals at least, signed on request, the whole value to copy; never masked', () => {
        const mod = quantityModule as unknown as {formatCompactNumberHtml: (t: string, o?: Record<string, unknown>) => string};
        expect(mod.formatCompactNumberHtml('1.0823', {locale: 'en-US'})).toBe('<span class="number" data-copy-text="1.0823">1.08</span>');
        expect(mod.formatCompactNumberHtml('0.0000021', {showSign: true, locale: 'en-US'})).toBe('<span class="number">+0.0000021</span>');
        expect(mod.formatCompactNumberHtml('0', {showSign: true, locale: 'en-US'})).toBe('<span class="number">0.00</span>');
        setPrivacyEnabled(true);
        expect(mod.formatCompactNumberHtml('1.0823', {locale: 'en-US'})).toBe('<span class="number" data-copy-text="1.0823">1.08</span>');
    });
});
