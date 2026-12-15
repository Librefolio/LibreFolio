// @vitest-environment node
/**
 * The two K3c notices that carry money are safe under privacy (L10b).
 *
 * Without a key the wizard shows the plugin's English fallback, figure in clear. With the key:
 *   - `reward_without_units` rides its money as `amount` + `currency` in the context, so `brimNoticeValues` formats it as
 *     money and the wizard hides it under privacy; the currency stays. The amount's digits are in the text with privacy off
 *     and gone with it on, the placeholder is there;
 *   - `crypto_fee_as_adjustment` names no amount: its currency is a crypto ticker, and the money figure takes a three-letter
 *     ticker for an ISO code and writes two decimals (0.0001234 BTC would read «0.00 BTC»). The wording keeps the row and the
 *     ticker; the figure is on the row it names.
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
import {resolveBrimNoticeMessage} from './resolveBrimNotice';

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

describe.each([{code: 'reward_without_units', context: {row: 5, name: 'Probe reward', date: '2026-01-02', amount: '1234.56', currency: 'EUR'}, digits: '1,234.56', ticker: 'EUR'}])('$code', ({code, context, digits, ticker}) => {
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

    it.each([false, true])('writes no figure of the fee, privacy %s, and keeps the ticker', (privacy) => {
        setPrivacyEnabled(privacy);
        const shown = resolveBrimNoticeMessage(notice('crypto_fee_as_adjustment', context), t);
        expect(shown).not.toContain('0.0001234');
        expect(shown).not.toContain('0.00 ');
        expect(shown).toContain('BTC');
    });
});
