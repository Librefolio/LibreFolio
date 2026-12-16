// @vitest-environment node
/**
 * DF-8h-5b: the figures of a backend message are a detail — every digit, in every currency (DF-8 rule). A three-letter
 * ticker (BTC) is written like an ISO currency, with its symbol when the catalogue has one: 0.0001234 BTC never reads
 * «0.00 BTC». A code that is no currency falls back to its number, every digit, then the code as sent. The shape check of
 * a currency code is one helper, `isCurrencyCode` (three capital letters, the contract's shape).
 */
import {afterEach, describe, expect, it, vi} from 'vitest';

vi.hoisted(() => {
    vi.stubGlobal('navigator', {language: 'en-US', languages: ['en-US']});
});

import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import {formatMessageFigures, formatMoneyFigure, formatMoneyFigureAnyCurrency} from './messageFigures';
import * as currencyCodeModule from './currencyCode';

afterEach(() => setPrivacyEnabled(false));

const FIGURES = {amount: {kind: 'money', currency: 'currency'}, price: {kind: 'price', currency: 'currency'}, units: {kind: 'quantity'}} as const;

describe('messageFigures — every digit (DF-8h-5b)', () => {
    it('0.0001234 BTC reads 0.0001234 with BTC, masked under privacy with BTC kept', () => {
        const shown = formatMoneyFigure('0.0001234', 'BTC');
        expect(shown).toContain('0.0001234');
        expect(shown).toContain('BTC');
        setPrivacyEnabled(true);
        const masked = formatMoneyFigure('0.0001234', 'BTC') ?? '';
        expect(masked).not.toContain('0.0001234');
        expect(masked).toContain(PRIVACY_PLACEHOLDER);
        expect(masked).toContain('BTC');
    });

    it('1234.56789 EUR reads every digit, not 1,234.57', () => {
        expect(formatMoneyFigure('1234.56789', 'EUR')).toContain('1,234.56789');
    });

    it('a price in USD reads every digit and stays public under privacy', () => {
        setPrivacyEnabled(true);
        expect(formatMessageFigures({price: '0.000003457312', currency: 'USD'}, FIGURES).price).toContain('0.000003457312');
    });

    it('a code that is no currency falls back to the number, every digit, no cut at 10 decimals, then the code as sent', () => {
        expect(formatMoneyFigureAnyCurrency('0.123456789012345', 'euro')).toBe('0.123456789012345 euro');
        expect(formatMessageFigures({units: '0.123456789012345'}, FIGURES).units).toBe('0.123456789012345');
    });
});

describe('isCurrencyCode — the shape of a currency code (DF-8h-5b)', () => {
    const isCurrencyCode = (currencyCodeModule as unknown as {isCurrencyCode: (code: unknown) => boolean}).isCurrencyCode;

    it.each(['BTC', 'EUR', 'USD'])('%s is one', (code) => expect(isCurrencyCode(code)).toBe(true));
    it.each(['eur', 'EURO', '', 'EU', null, undefined, 978])('%j is not', (code) => expect(isCurrencyCode(code)).toBe(false));
});
