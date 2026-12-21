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
import {resolveBrimNoticeMessage, resolveBrimTodoEvidence, resolveBrimTodoMessage} from './resolveBrimNotice';

/** The wording of `importWizard.brimNotice.<code>` or `importWizard.brimEvidence.<code>` in the English source, read from disk. */
function wording(namespace: string, code: string): string | undefined {
    const source = JSON.parse(readFileSync(new URL('./import/i18n/en.json', import.meta.url), 'utf8'));
    const text = source?.importWizard?.[namespace]?.[code];
    return typeof text === 'string' ? text : undefined;
}

/** A translator that knows only the catalogue's English wordings, formatted the way the runtime formats them. */
function t(key: string, options?: {values?: Record<string, unknown>}): string {
    const [, namespace, code] = /^importWizard\.(brimNotice|brimEvidence)\.(.+)$/.exec(key) ?? [];
    const text = namespace ? wording(namespace, code) : undefined;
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
        expect(wording('brimNotice', code), `importWizard.brimNotice.${code} in en.json`).toBeDefined();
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
        expect(wording('brimNotice', 'crypto_fee_as_adjustment'), 'importWizard.brimNotice.crypto_fee_as_adjustment in en.json').toBeDefined();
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
    const todo = {reasonCode: 'ca_account_trade_sell_quantity_presumed', message: 'plugin fallback text', context: {causale: 'PROBE', row: 3, name: 'Probe Bond 2031', isin: 'IT0000000000', nominale: '12345.5'}};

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

describe.each([
    {code: 'ca_account_maturity_unlinked', context: {causale: 'PROBE', row: 3, name: 'Probe Bond 2031'}},
    {code: 'ca_account_trade_sell_quantity_presumed', context: {causale: 'PROBE', row: 3, name: 'Probe Bond 2031', isin: 'IT0000000000', nominale: '1000'}},
    {code: 'ca_account_trade_bundled_amount', context: {causale: 'PROBE', row: 3, name: 'Probe Bond 2031', isin: 'IT0000000000', cash: '100.00', nominale: '100.00', delta: '0', currency: 'EUR'}},
    {code: 'derived_quantity', context: {causale: 'PROBE', name: 'Probe Bond 2031', ctv: '1000.00', price: '100'}},
])('$code names the security', ({code, context}) => {
    it('shows the name the plugin sent', () => {
        const shown = resolveBrimTodoMessage({reasonCode: code, message: 'plugin fallback text', context}, t);
        expect(shown).toContain('Probe Bond 2031');
    });
});

describe('ca_account_trade_unresolved names the security and its candidates where the reason has them', () => {
    const base = {causale: 'PROBE', row: 3, name: 'Probe Bond 2031', candidates: 'Probe Bond A, Probe Bond B', cash: '100.00', currency: 'EUR'};
    const shownFor = (reason: string) => resolveBrimTodoMessage({reasonCode: 'ca_account_trade_unresolved', message: 'plugin fallback text', context: {...base, reason}}, t);

    it.each(['ambiguous_name', 'ambiguous_nominal', 'no_quantity', 'fund_redemption'])('%s: the name', (reason) => {
        expect(shownFor(reason)).toContain('Probe Bond 2031');
    });

    it('ambiguous_name: the candidates too', () => {
        expect(shownFor('ambiguous_name')).toContain('Probe Bond A, Probe Bond B');
    });

    it.each(['sign_mismatch', 'no_name', 'no_keyword'])('%s: no name, the row stands for it', (reason) => {
        expect(shownFor(reason)).not.toContain('Probe Bond 2031');
    });
});

describe('the bundled-amount comments (picked by comment_code) follow privacy', () => {
    const todo = {
        reasonCode: 'ca_account_trade_bundled_amount',
        context: {causale: 'PROBE', row: 3, name: 'Probe Bond', isin: 'IT0000000000', cash: '1234.56', nominale: '1000', delta: '-234.56', delta_abs: '234.56', currency: 'EUR', nominale_row: 7},
        evidence: [{title: 'Riga di acquisto', headers: [], rows: [], comment: 'plugin text', comment_code: 'bundled_buy_difference'}],
    } as unknown as Parameters<typeof resolveBrimTodoEvidence>[0];

    it('shows the figures with privacy off', () => {
        const comment = String(resolveBrimTodoEvidence(todo, t)[0].comment);
        expect(comment).toContain('1,234.56');
        expect(comment).toContain('row 7');
    });

    it('writes the difference without a sign, as money', () => {
        const comment = String(resolveBrimTodoEvidence(todo, t)[0].comment);
        expect(comment).toContain('234.56');
        expect(comment).not.toContain('-234.56');
        expect(comment).not.toContain('delta_abs');
    });

    it('hides them with privacy on, and keeps the row number', () => {
        setPrivacyEnabled(true);
        const comment = String(resolveBrimTodoEvidence(todo, t)[0].comment);
        expect(comment).not.toContain('1,234.56');
        expect(comment).not.toContain('234.56');
        expect(comment).toContain('row 7');
    });
});
