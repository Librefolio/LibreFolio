// @vitest-environment jsdom
/**
 * BrimNoticeList — the figures of a notice, written like the rest of the app and masked in place (lot 66 IMP-AMT).
 * Component test (Vitest + jsdom).
 *
 * The notice is Investimental's `investimental_order_start_missing`, as the plugin sends it: plain decimals in
 * `context` (`price`, `quantity`, `amount`) and the order's `currency`. The contract:
 *   - the amount is written by the shared money formatter (en-US digits, symbol, flag, code), never as sent;
 *   - the currency is said once: the amount carries it, the wording does not repeat it;
 *   - the quantity loses its trailing zeros; the price is a market price, public;
 *   - privacy turned on in place masks the amount's number (the currency stays) and leaves the price and the
 *     quantity; turned off, the amount comes back. Both ways, with no re-render of the list.
 *
 * Nothing compares a wording: the assertions look for the formatted figures (built by Intl for en-US) and for the
 * raw ones, inside the one message the list rendered. The catalogue is the app's, booted by `setupI18n`.
 * `getCurrencyInfo` is stubbed as in `currencyFormat.test.ts`: a unit run has no currency cache.
 *
 * Registered in `scripts/test_runner/_frontend_transaction.py`, Vitest list of `front_tx_unit`, next to
 * `BrimNoticeList.test.ts`.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {flushSync} from 'svelte';
import {render, screen, setupI18n} from '$test/component';
// Registers the app's catalogue: `setupI18n` only boots the locale, and BrimNoticeList reads svelte-i18n directly.
import '$lib/i18n';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import * as currencyStore from '$lib/stores/reference/currencyStore';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import type {BrimNotice} from '$lib/types';
import BrimNoticeList from './BrimNoticeList.svelte';

const EUR: currencyStore.CurrencyInfo = {code: 'EUR', name: 'Euro', symbol: '€', flag_emoji: '🇪🇺', country_codes: [], country_names: []};

/** A number as Intl writes it in en-US (the interface locale of an English UI on jsdom). */
function en(value: number, min = 2, max = min): string {
    return new Intl.NumberFormat('en-US', {minimumFractionDigits: min, maximumFractionDigits: max}).format(value);
}

/** Sample figures only: an invented order. */
const NOTICE: BrimNotice = {
    severity: 'warning',
    code: 'investimental_order_start_missing',
    message: 'plugin text',
    evidence: [],
    context: {order: '900001', date: '2025-03-14', side: 'buy', symbol: 'PROBE', price: '151.140500', quantity: '100.000000', amount: '15114.050000', currency: 'EUR', visible: 'yes'},
} as unknown as BrimNotice;

const AMOUNT = `${en(15114.05)} € 🇪🇺 EUR`;
const MASKED_AMOUNT = `${PRIVACY_PLACEHOLDER} € 🇪🇺 EUR`;
// DF-8h-5b: a message is a detail — the price with every digit it has (151.1405), not cut to 4 significant digits.
const PRICE = `${en(151.1405, 2, 4)} € 🇪🇺 EUR`;

function message(): string {
    const items = screen.getAllByTestId('brim-notice-message');
    expect(items, 'presence barrier: the one notice rendered').toHaveLength(1);
    return (items[0].textContent ?? '').replace(/\s+/g, ' ');
}

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    setPrivacyEnabled(false);
    vi.spyOn(currencyStore, 'getCurrencyInfo').mockImplementation((code: string) => (code === 'EUR' ? EUR : {code, name: code, symbol: code, flag_emoji: '🏳️', country_codes: [], country_names: []}));
});

afterEach(() => {
    setPrivacyEnabled(false);
    vi.restoreAllMocks();
});

describe('BrimNoticeList — the figures of a notice (66 IMP-AMT)', () => {
    it('control: the notice is translated by the catalogue, not shown as the plugin wrote it', () => {
        render(BrimNoticeList, {notices: [NOTICE]});
        expect(message()).not.toContain('plugin text');
    });

    it('writes the amount through the money formatter, never as sent, and names its currency once', () => {
        render(BrimNoticeList, {notices: [NOTICE]});
        const text = message();
        expect(text).toContain(AMOUNT);
        expect(text).not.toContain('15114.050000');
        expect(text).not.toMatch(/EUR\s*\)?\s*EUR/);
    });

    it('writes the quantity without trailing zeros and the price as a price', () => {
        render(BrimNoticeList, {notices: [NOTICE]});
        const text = message();
        expect(text).not.toContain('100.000000');
        expect(text).toContain(` ${en(100, 0)} `);
        expect(text).toContain(PRICE);
    });

    it('privacy turned on in place masks the amount, keeps its currency, the price and the quantity; off brings it back', () => {
        render(BrimNoticeList, {notices: [NOTICE]});
        expect(message()).toContain(AMOUNT);

        setPrivacyEnabled(true);
        flushSync();
        const masked = message();
        expect(masked).toContain(MASKED_AMOUNT);
        expect(masked).not.toContain(en(15114.05));
        expect(masked).toContain(PRICE);
        expect(masked).toContain(` ${en(100, 0)} `);

        setPrivacyEnabled(false);
        flushSync();
        expect(message()).toContain(AMOUNT);
    });
});
