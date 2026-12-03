// @vitest-environment node
/**
 * Danske Bank's two commission messages in the user's language — lot 66 DK-i18n (Vitest, node).
 *
 * Why. The Danske Bank plugin writes its messages in Finnish, the language of the bank's files. Two of them reach every
 * user who imports a Danske set: the info notice `danske_trade_charges_split` (context `{count}`: the trades whose
 * commission was split out as a linked FEE) with the comment under its evidence table, and the field todo
 * `danske_trade_charges_included` (context `{row, name, type, …}`: a trade whose sum includes a commission the file
 * cannot tell). Without a key under `importWizard.brimNotice` / `importWizard.brimEvidence` the wizard shows the
 * Finnish text as written (`resolveBrimNotice.ts`).
 *
 * Contract (behaviour, never the words, which are the translators').
 *   - Through `resolveBrimNoticeMessage`, `resolveBrimEvidenceComment` and `resolveBrimTodoMessage`, with the app's
 *     svelte-i18n and the generated catalogue, in EN/IT/FR/ES: the text is not the plugin's (a sentinel stands for it),
 *     not the raw key, and leaves no ICU placeholder behind — which also pins the placeholders to the context the
 *     backend sends (`count`; `row`, `name`, `type`);
 *   - the split notice at count 3 shows the 3; the todo shows the row and the security's name, and a purchase does not
 *     read like a sale;
 *   - it, fr and es differ from the English rendering of the same values: the catalogue build fills a missing
 *     translation with English, so «not the fallback» alone would pass with the English key only.
 *
 * Control (green today). An existing code, `investimental_fee_from_order_log` (notice and evidence), resolves through
 * the same harness in the four languages, and an invented code falls back to the plugin's text: a broken harness can
 * never pass for a missing key.
 *
 * Harness as `lib/i18n/importWizardAssetsCount.test.ts`: `init`, the language switched in place (`currentLanguage.set`,
 * `waitLocale`), `get(_)` as the translator.
 *
 * Expected. Red today on every case but the control: the three keys do not exist, so each call returns the sentinel.
 *
 * Registered in `scripts/test_runner/_frontend_utility.py`, in the Vitest list of `front_utility_unit` (action
 * `core-unit`), next to `resolveBrimNotice.test.ts`.
 */
import {afterEach, beforeAll, describe, expect, it} from 'vitest';
import {get} from 'svelte/store';
import {init, waitLocale} from 'svelte-i18n';
import type {BrimNotice} from '$lib/types';
import {_, type SupportedLocale} from '$lib/i18n';
import {currentLanguage} from '$lib/stores/app/language';
import {resolveBrimEvidenceComment, resolveBrimNoticeMessage, resolveBrimTodoMessage} from './resolveBrimNotice';

const LANGUAGES: readonly SupportedLocale[] = ['en', 'it', 'fr', 'es'];
const TRANSLATIONS: readonly SupportedLocale[] = ['it', 'fr', 'es'];

const SPLIT = 'danske_trade_charges_split';
const INCLUDED = 'danske_trade_charges_included';
const CONTROL = 'investimental_fee_from_order_log';

/** What the plugin sends, as sentinels: no digit, no security name, the same for a purchase and a sale. */
const RAW_MESSAGE = 'RAW-PLUGIN-MESSAGE';
const RAW_COMMENT = 'RAW-PLUGIN-EVIDENCE-COMMENT';

const notice = (code: string, context: Record<string, unknown>): BrimNotice => ({severity: 'info', code, message: RAW_MESSAGE, evidence: [], context}) as unknown as BrimNotice;

/** The todo's context as the plugin will send it: today's keys plus `name` and `type` (lot 66 DK-i18n). */
const todo = (type: 'BUY' | 'SELL') => ({
    reasonCode: INCLUDED,
    message: RAW_MESSAGE,
    context: {row: 12, name: 'Nokia Oyj', type, cash: '1181.04', currency: 'EUR', compare_nominal: false, split_hint: 'trade_charges', split_suggestions: ['Ehdotus 1.', 'Ehdotus 2.']},
});

const t = (key: string, opts?: {values?: Record<string, any>}): string => get(_)(key, opts);

/** Change the UI language in place, as the language selector does; its catalogue is loaded before the next step. */
async function uiLanguage(lang: SupportedLocale): Promise<void> {
    currentLanguage.set(lang);
    await waitLocale(lang);
}

/** Every rendering this file asserts on, in the current language. */
function renderings() {
    return {
        splitOne: resolveBrimNoticeMessage(notice(SPLIT, {count: 1}), t),
        splitThree: resolveBrimNoticeMessage(notice(SPLIT, {count: 3}), t),
        evidence: String(resolveBrimEvidenceComment(notice(SPLIT, {count: 3}), RAW_COMMENT, t)),
        buy: resolveBrimTodoMessage(todo('BUY'), t),
        sell: resolveBrimTodoMessage(todo('SELL'), t),
    };
}

/** A text that the catalogue produced: not the plugin's sentinel, not a raw key, no ICU placeholder left. */
function expectTranslated(text: string, sentinel: string, what: string): void {
    expect(text, `${what}: the plugin's own text is shown (no key)`).not.toBe(sentinel);
    expect(text, `${what}: a raw key is shown`).not.toMatch(/^importWizard\./);
    expect(text.trim().length, `${what}: empty`).toBeGreaterThan(0);
    expect(text, `${what}: a placeholder is left (its name is not in the context the backend sends)`).not.toMatch(/[{}]/);
}

beforeAll(async () => {
    init({fallbackLocale: 'en', initialLocale: 'en'});
    await waitLocale('en');
});

afterEach(async () => {
    // The language is module-level state shared by every test of the file.
    await uiLanguage('en');
});

describe('Control — the harness resolves an existing BRIM code and falls back on an unknown one', () => {
    it.each(LANGUAGES)('%s: investimental_fee_from_order_log resolves (notice and evidence), an invented code keeps the plugin text', async (lang) => {
        await uiLanguage(lang);
        const control = notice(CONTROL, {count: 2});
        expectTranslated(resolveBrimNoticeMessage(control, t), RAW_MESSAGE, `${lang} control notice`);
        expectTranslated(String(resolveBrimEvidenceComment(control, RAW_COMMENT, t)), RAW_COMMENT, `${lang} control evidence`);
        expect(resolveBrimNoticeMessage(notice('no_such_brim_code', {count: 2}), t), 'Control: an unknown code falls back').toBe(RAW_MESSAGE);
        expect(resolveBrimTodoMessage({reasonCode: 'no_such_brim_code', message: RAW_MESSAGE, context: {}}, t), 'Control: an unknown todo code falls back').toBe(RAW_MESSAGE);
    });
});

describe('Danske Bank commissions in the user language (66 DK-i18n)', () => {
    for (const lang of LANGUAGES) {
        describe(lang, () => {
            it(`${SPLIT}: the notice is translated at count 1 and 3, and shows the 3`, async () => {
                await uiLanguage(lang);
                const {splitOne, splitThree} = renderings();
                expectTranslated(splitOne, RAW_MESSAGE, `${lang} ${SPLIT} count=1`);
                expectTranslated(splitThree, RAW_MESSAGE, `${lang} ${SPLIT} count=3`);
                expect(splitThree, `${lang} ${SPLIT}: the count`).toContain('3');
            });

            it(`${SPLIT}: the comment under the evidence table is translated`, async () => {
                await uiLanguage(lang);
                expectTranslated(renderings().evidence, RAW_COMMENT, `${lang} brimEvidence.${SPLIT}`);
            });

            it(`${INCLUDED}: the todo shows the row and the security, and a purchase does not read like a sale`, async () => {
                await uiLanguage(lang);
                const {buy, sell} = renderings();
                for (const [type, text] of [
                    ['BUY', buy],
                    ['SELL', sell],
                ] as const) {
                    expectTranslated(text, RAW_MESSAGE, `${lang} ${INCLUDED} ${type}`);
                    expect(text, `${lang} ${INCLUDED} ${type}: the row`).toContain('12');
                    expect(text, `${lang} ${INCLUDED} ${type}: the security`).toContain('Nokia Oyj');
                }
                expect(buy, `${lang} ${INCLUDED}: BUY and SELL read the same`).not.toBe(sell);
            });
        });
    }

    for (const lang of TRANSLATIONS) {
        it(`${lang}: every rendering differs from the English one (a copy of English is an untranslated key)`, async () => {
            await uiLanguage('en');
            const english = renderings();
            await uiLanguage(lang);
            const translated = renderings();
            for (const what of Object.keys(english) as (keyof typeof english)[]) {
                expect(translated[what], `${lang} ${what} is the English text`).not.toBe(english[what]);
            }
        });
    }
});
