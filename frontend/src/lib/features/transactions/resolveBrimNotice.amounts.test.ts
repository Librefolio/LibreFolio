/**
 * The figures inside a BRIM notice or todo, written like the rest of the app (lot 66 IMP-AMT).
 *
 * A plugin sends its figures as plain decimals in `context` (`"15114.05"`, `"1300.00"`): until this lot the
 * translated wording interpolated them as sent, so the import wizard showed «15114.05 EUR». The contract pinned here:
 * every notice wording goes through `brimNoticeValues(context)` (exported by `resolveBrimNotice.ts`), whose params are
 * classified by NAME, never by the string's look:
 *   - money (`amount`, `cash`, `charges`, `nominale`, `delta`, `delta_abs`) with the context's `currency` → the shared
 *     `formatCurrencyAmountPlain` with its default digits (two, as the app writes money), `personal` (masked under privacy);
 *   - a unit price (`price`) with `currency` → the same formatter, the price digits, `public` (never masked);
 *   - a quantity (`quantity`, `added_quantity`) → the locale number without trailing zeros, never masked
 *     (transactions are visible under privacy);
 *   - a money param whose currency is not an ISO code → the locale number then the currency as sent; without any
 *     currency → the number only; a value that is not a plain decimal → as sent, then its currency (masked under
 *     privacy in every case, so a figure never loses its currency nor leaks); any other param → as sent.
 * The three resolvers (`resolveBrimNoticeMessage`, `resolveBrimEvidenceComment`, `resolveBrimTodoMessage`) all use it.
 *
 * Locale and currencies are pinned as `currencyFormat.test.ts` does: the browser is en-US, `getCurrencyInfo` stubbed.
 * The expected figures are built by Intl for en-US, never frozen. The fake `$t` interpolates `{token}`s, so no test
 * reads a catalogue wording.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';

vi.hoisted(() => {
    vi.stubGlobal('navigator', {language: 'en-US', languages: ['en-US']});
});

import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import * as currencyStore from '$lib/stores/reference/currencyStore';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import type {BrimNotice} from '$lib/types';
import * as resolver from './resolveBrimNotice';

const EUR: currencyStore.CurrencyInfo = {code: 'EUR', name: 'Euro', symbol: '€', flag_emoji: '🇪🇺', country_codes: [], country_names: []};
const JPY: currencyStore.CurrencyInfo = {code: 'JPY', name: 'Yen', symbol: '¥', flag_emoji: '🇯🇵', country_codes: ['JP'], country_names: ['Japan']};
const CURRENCIES: Record<string, currencyStore.CurrencyInfo> = {EUR, JPY};

/** A number as Intl writes it in en-US with exactly `min`…`max` fraction digits. */
function en(value: number, min = 2, max = min): string {
    return new Intl.NumberFormat('en-US', {minimumFractionDigits: min, maximumFractionDigits: max}).format(value);
}

/** Fake `$t`: a known key interpolates its `{token}`s from the values; an unknown key echoes itself. */
function makeT(known: Record<string, string>) {
    return (key: string, opts?: {values?: Record<string, unknown>}): string => {
        const template = known[key];
        if (template === undefined) return key;
        const values = opts?.values ?? {};
        return template.replace(/\{(\w+)\}/g, (_m, name) => (values[name] !== undefined ? String(values[name]) : `{${name}}`));
    };
}

const notice = (partial: Partial<BrimNotice>): BrimNotice => ({severity: 'warning', code: null, message: 'plugin text', evidence: [], context: null, ...partial}) as unknown as BrimNotice;

/** The shared helper, read through the module so that its absence is a failed expectation, not a failed import. */
function values(context: Record<string, unknown> | null | undefined): Record<string, unknown> {
    const helper = (resolver as Record<string, unknown>).brimNoticeValues;
    expect(typeof helper, 'resolveBrimNotice.ts exports brimNoticeValues').toBe('function');
    return (helper as (c: typeof context) => Record<string, unknown>)(context);
}

beforeEach(() => {
    setPrivacyEnabled(false);
    vi.spyOn(currencyStore, 'getCurrencyInfo').mockImplementation((code: string) => CURRENCIES[code] ?? {code, name: code, symbol: code, flag_emoji: '🏳️', country_codes: [], country_names: []});
});

afterEach(() => {
    setPrivacyEnabled(false);
    vi.restoreAllMocks();
});

describe('brimNoticeValues — money params', () => {
    it('writes an amount sent with six decimals at the app’s two, with symbol, flag and code', () => {
        expect(values({amount: '5.000000', currency: 'EUR'}).amount).toBe(`${en(5)} € 🇪🇺 EUR`);
    });

    it('groups the thousands in the interface locale and keeps the sign', () => {
        expect(values({amount: '-15114.05', currency: 'EUR'}).amount).toBe(`-${en(15114.05)} € 🇪🇺 EUR`);
    });

    it('writes each currency at its own decimals, the yen with none (FMT-1: as the rest of the app writes it)', () => {
        expect(values({cash: '1500.000000', currency: 'JPY'}).cash).toBe(`${en(1500, 0)} ¥ 🇯🇵 JPY`);
    });

    it('formats every money name of the contract', () => {
        const out = values({amount: '1', cash: '2', charges: '3', nominale: '4', delta: '5', delta_abs: '6', currency: 'EUR'});
        for (const [name, n] of [
            ['amount', 1],
            ['cash', 2],
            ['charges', 3],
            ['nominale', 4],
            ['delta', 5],
            ['delta_abs', 6],
        ] as const)
            expect(out[name], name).toBe(`${en(n)} € 🇪🇺 EUR`);
    });

    it('accepts a number as well as a decimal string', () => {
        expect(values({amount: 12.5, currency: 'EUR'}).amount).toBe(`${en(12.5)} € 🇪🇺 EUR`);
    });

    it('masks the number, never the currency, under privacy', () => {
        setPrivacyEnabled(true);
        expect(values({amount: '5.000000', currency: 'EUR'}).amount).toBe(`${PRIVACY_PLACEHOLDER} € 🇪🇺 EUR`);
    });

    it('writes a money param without a currency as a number only: no currency is guessed', () => {
        expect(values({amount: '700.000000'}).amount).toBe(en(700));
        setPrivacyEnabled(true);
        expect(values({amount: '700.000000'}).amount).toBe(PRIVACY_PLACEHOLDER);
    });

    it('keeps a currency that is not an ISO code after the number, and masks the number under privacy', () => {
        expect(values({amount: '0.12500000', currency: 'USDT'}).amount).toBe(`${en(0.125, 2, 10)} USDT`);
        setPrivacyEnabled(true);
        expect(values({amount: '0.12500000', currency: 'USDT'}).amount).toBe(`${PRIVACY_PLACEHOLDER} USDT`);
    });

    it('leaves a value that is not a plain decimal as sent, followed by its currency', () => {
        expect(values({amount: 'n/a', currency: 'EUR'}).amount).toBe('n/a EUR');
        expect(values({amount: '1e3', currency: 'EUR'}).amount).toBe('1e3 EUR');
        setPrivacyEnabled(true);
        expect(values({amount: '1e3', currency: 'EUR'}).amount).toBe(`${PRIVACY_PLACEHOLDER} EUR`);
    });
});

describe('brimNoticeValues — prices and quantities', () => {
    it('writes a unit price with every digit (DF-8h-5b) and leaves it visible under privacy (public)', () => {
        setPrivacyEnabled(true);
        const out = values({price: '0.0034573', currency: 'EUR'});
        expect(out.price).toBe(`${en(0.0034573, 2, 7)} € 🇪🇺 EUR`);
        expect(out.price).not.toContain(PRIVACY_PLACEHOLDER);
    });

    it('writes a quantity without its trailing zeros, in the interface locale, never masked', () => {
        setPrivacyEnabled(true);
        expect(values({quantity: '10.000000'}).quantity).toBe('10');
        expect(values({added_quantity: '1234.5'}).added_quantity).toBe(en(1234.5, 1));
    });
});

describe('brimNoticeValues — what it does not touch', () => {
    it('passes every other param through, the currency code included', () => {
        const out = values({count: 3, date: '2025-07-01', currency: 'EUR', symbol: 'ABC', report_issue: true});
        expect(out).toEqual({count: 3, date: '2025-07-01', currency: 'EUR', symbol: 'ABC', report_issue: true});
    });

    it('does not change the context it reads', () => {
        const context = {amount: '5.000000', currency: 'EUR'};
        values(context);
        expect(context).toEqual({amount: '5.000000', currency: 'EUR'});
    });

    it('gives an empty object for no context', () => {
        expect(values(null)).toEqual({});
        expect(values(undefined)).toEqual({});
    });
});

describe('the three resolvers write the figures through it', () => {
    const KEY = 'probe_amounts';

    it('resolveBrimNoticeMessage', () => {
        const t = makeT({[`importWizard.brimNotice.${KEY}`]: 'shows {quantity} for {amount} at {price}'});
        const message = resolver.resolveBrimNoticeMessage(notice({code: KEY, context: {quantity: '10.000000', amount: '5.000000', price: '0.500000', currency: 'EUR'}}), t);
        expect(message).toBe(`shows 10 for ${en(5)} € 🇪🇺 EUR at ${en(0.5, 2)} € 🇪🇺 EUR`);
        expect(message).not.toContain('5.000000');
    });

    it('resolveBrimNoticeMessage keeps the {n} alias of row_count', () => {
        const t = makeT({[`importWizard.brimNotice.${KEY}`]: '{n} rows, {amount}'});
        expect(resolver.resolveBrimNoticeMessage(notice({code: KEY, context: {row_count: 2, amount: '1', currency: 'EUR'}}), t)).toBe(`2 rows, ${en(1)} € 🇪🇺 EUR`);
    });

    it('resolveBrimEvidenceComment', () => {
        const t = makeT({[`importWizard.brimEvidence.${KEY}`]: 'differ by {amount}'});
        expect(resolver.resolveBrimEvidenceComment(notice({code: KEY, context: {amount: '700.000000', currency: 'EUR'}}), 'plugin comment', t)).toBe(`differ by ${en(700)} € 🇪🇺 EUR`);
    });

    it('resolveBrimTodoMessage', () => {
        const t = makeT({[`importWizard.brimNotice.${KEY}`]: 'amount {cash}, {added_quantity} new shares'});
        expect(resolver.resolveBrimTodoMessage({reasonCode: KEY, message: 'plugin text', context: {cash: '5.000000', currency: 'EUR', added_quantity: '3.000000'}}, t)).toBe(`amount ${en(5)} € 🇪🇺 EUR, 3 new shares`);
    });

    it('a wording without a key still falls back to the plugin text, as written', () => {
        expect(resolver.resolveBrimNoticeMessage(notice({code: 'probe_unknown', message: 'raw 5.000000 EUR', context: {amount: '5.000000', currency: 'EUR'}}), makeT({}))).toBe('raw 5.000000 EUR');
    });
});

describe('formatBrimMoney — a money fact of a todo, shown on its own', () => {
    it('writes an ISO amount as the app writes money, masked under privacy', () => {
        expect(resolver.formatBrimMoney('5.000000', 'EUR')).toBe(`${en(5)} € 🇪🇺 EUR`);
        setPrivacyEnabled(true);
        expect(resolver.formatBrimMoney('5.000000', 'EUR')).toBe(`${PRIVACY_PLACEHOLDER} € 🇪🇺 EUR`);
    });

    it('keeps a currency that is not an ISO code after the number, as the todo showed it before', () => {
        expect(resolver.formatBrimMoney('12.5', 'USDT')).toBe(`${en(12.5, 2, 10)} USDT`);
        setPrivacyEnabled(true);
        expect(resolver.formatBrimMoney('12.5', 'USDT')).toBe(`${PRIVACY_PLACEHOLDER} USDT`);
    });

    it('gives null without a plain decimal or a currency, so the fact is left out', () => {
        expect(resolver.formatBrimMoney(undefined, 'EUR')).toBeNull();
        expect(resolver.formatBrimMoney('n/a', 'EUR')).toBeNull();
        expect(resolver.formatBrimMoney('5', '')).toBeNull();
        expect(resolver.formatBrimMoney('5', undefined)).toBeNull();
    });
});
