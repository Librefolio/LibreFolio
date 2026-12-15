// @vitest-environment node
/**
 * The notices that carry money are safe under privacy (L10b; L10c adds `opening_balance_computed` of Crédit Agricole).
 *
 * Without a key the wizard shows the plugin's English fallback, figure in clear. With the key:
 *   - `reward_without_units` rides its money as `amount` + `currency` in the context, so `brimNoticeValues` formats it as
 *     money and the wizard hides it under privacy; the currency stays. The amount's digits are in the text with privacy off
 *     and gone with it on, the placeholder is there;
 *   - `crypto_fee_as_adjustment` names its fee (DF-8h-5b): every digit, in the crypto ticker it was paid in, masked under
 *     privacy with the ticker kept.
 * Proved on the real wordings of the catalogue source (never frozen here).
 *
 * Registered in `scripts/test_runner/_frontend_utility.py`, in the Vitest list of `front_utility_unit` (action `core-unit`).
 */
import {readFileSync} from 'node:fs';
import {getMessageFormatter} from 'svelte-i18n';
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';

vi.hoisted(() => {
    vi.stubGlobal('navigator', {language: 'en-US', languages: ['en-US']});
});

import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import type {BrimNotice} from '$lib/types';
import {resolveBrimNoticeMessage, resolveBrimTodoMessage} from './resolveBrimNotice';

/** The wording of `importWizard.brimNotice.<code>` in the English source, read from disk. */
function wording(code: string): string | undefined {
    const source = JSON.parse(readFileSync(new URL('./import/i18n/en.json', import.meta.url), 'utf8'));
    const text = source?.importWizard?.brimNotice?.[code];
    return typeof text === 'string' ? text : undefined;
}

/** A translator that knows only the catalogue's English wordings, formatted the way the runtime formats them. */
function t(key: string, options?: {values?: Record<string, unknown>}): string {
    const code = key.replace('importWizard.brimNotice.', '');
    const text = wording(code);
    if (text === undefined) return key;
    return String(getMessageFormatter(text, 'en').format((options?.values ?? {}) as Record<string, string | number>));
}

const notice = (code: string, context: Record<string, unknown>): BrimNotice => ({severity: 'warning', code, message: 'plugin fallback text', evidence: [], context}) as unknown as BrimNotice;

beforeEach(() => setPrivacyEnabled(false));
afterEach(() => setPrivacyEnabled(false));

describe.each([
    {code: 'opening_balance_computed', context: {date: '2026-01-02', amount: '1234.56', currency: 'EUR', statement_date: '2026-01-03', uncovered_from: '', uncovered_to: '', uncovered_days: 0}, digits: '1,234.56', ticker: 'EUR'},
    {code: 'reward_without_units', context: {row: 5, name: 'Probe reward', date: '2026-01-02', amount: '1234.56', currency: 'EUR'}, digits: '1,234.56', ticker: 'EUR'},
])('$code', ({code, context, digits, ticker}) => {
    it('has a wording, so the plugin fallback is not shown', () => {
        expect(wording(code), `importWizard.brimNotice.${code} in en.json`).toBeDefined();
        expect(resolveBrimNoticeMessage(notice(code, context), t)).not.toBe('plugin fallback text');
    });

    it('shows the amount with privacy off', () => {
        expect(resolveBrimNoticeMessage(notice(code, context), t)).toContain(digits);
    });

    it('hides the amount with privacy on and keeps its currency', () => {
        setPrivacyEnabled(true);
        const shown = resolveBrimNoticeMessage(notice(code, context), t);
        expect(shown).not.toContain(digits);
        expect(shown).toContain(PRIVACY_PLACEHOLDER);
        expect(shown).toContain(ticker);
    });
});

describe('crypto_fee_as_adjustment', () => {
    const context = {row: 3, amount: '0.0001234', currency: 'BTC'};

    it('has a wording, so the plugin fallback is not shown', () => {
        expect(wording('crypto_fee_as_adjustment'), 'importWizard.brimNotice.crypto_fee_as_adjustment in en.json').toBeDefined();
        expect(resolveBrimNoticeMessage(notice('crypto_fee_as_adjustment', context), t)).not.toBe('plugin fallback text');
    });

    it('shows the fee, every digit, with its ticker (DF-8h-5b)', () => {
        const shown = resolveBrimNoticeMessage(notice('crypto_fee_as_adjustment', context), t);
        expect(shown).toContain('0.0001234');
        expect(shown).not.toContain('0.00 ');
        expect(shown).toContain('BTC');
    });

    it.each(['en', 'it', 'fr', 'es'])('the %s wording names the fee as {amount}, and no {currency} after it', (lang) => {
        const source = JSON.parse(readFileSync(new URL(`./import/i18n/${lang}.json`, import.meta.url), 'utf8'));
        const text = String(source?.importWizard?.brimNotice?.crypto_fee_as_adjustment ?? '');
        expect(text).toContain('{amount}');
        expect(text).not.toContain('{currency}');
    });

    it('hides the fee under privacy and keeps its ticker', () => {
        setPrivacyEnabled(true);
        const shown = resolveBrimNoticeMessage(notice('crypto_fee_as_adjustment', context), t);
        expect(shown).not.toContain('0.0001234');
        expect(shown).toContain(PRIVACY_PLACEHOLDER);
        expect(shown).toContain('BTC');
    });
});

describe('opening_balance_computed: the days no account file covers', () => {
    const base = {date: '2026-01-02', amount: '1234.56', currency: 'EUR', statement_date: '2026-01-09'};

    it('names the first and the last uncovered day when there are some', () => {
        const shown = resolveBrimNoticeMessage(notice('opening_balance_computed', {...base, uncovered_from: '2026-01-05', uncovered_to: '2026-01-06', uncovered_days: 2}), t);
        expect(shown).toContain('2026-01-05');
        expect(shown).toContain('2026-01-06');
    });

    it('says nothing about them when there are none', () => {
        const withNone = resolveBrimNoticeMessage(notice('opening_balance_computed', {...base, uncovered_from: '', uncovered_to: '', uncovered_days: 0}), t);
        const withSome = resolveBrimNoticeMessage(notice('opening_balance_computed', {...base, uncovered_from: '2026-01-05', uncovered_to: '2026-01-06', uncovered_days: 2}), t);
        expect(withNone).not.toContain('2026-01-05');
        expect(withSome.length, 'the uncovered-days sentence is the part that is added').toBeGreaterThan(withNone.length);
    });
});

describe('ca_account_trade_sell_quantity_presumed (a field todo): the nominal value follows privacy', () => {
    const todo = {reasonCode: 'ca_account_trade_sell_quantity_presumed', message: 'plugin fallback text', context: {causale: 'PROBE', row: 3, isin: 'IT0000000000', nominale: '12345.5'}};

    it('shows it with privacy off', () => {
        expect(resolveBrimTodoMessage(todo, t)).toContain('12,345.5');
    });

    it('hides it with privacy on, and keeps the ISIN', () => {
        setPrivacyEnabled(true);
        const shown = resolveBrimTodoMessage(todo, t);
        expect(shown).not.toContain('12,345.5');
        expect(shown).toContain(PRIVACY_PLACEHOLDER);
        expect(shown).toContain('IT0000000000');
    });
});
