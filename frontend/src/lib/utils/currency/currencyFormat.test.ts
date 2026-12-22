/**
 * currencyFormat under global privacy — what is replaced, and what survives.
 *
 * The formatter is the channel: every table cell, tooltip and title attribute
 * that shows money goes through it, so the substitution decided here is the one
 * the user sees everywhere. Four properties matter:
 *
 *  1. the currency identity survives — symbol, flag and code are not secrets,
 *     and dropping them would leave a column of bare bullets;
 *  2. the **magnitude** does not, in any form: two amounts four orders of
 *     magnitude apart produce one identical string (clause 2.2.2), and the
 *     placeholder's width never tracks the value;
 *  3. the **sign** does survive, on purpose — decision D8. Masking it was
 *     implemented first, on the argument that `+`/`-` publishes whether the
 *     holder is up or down; the objection was put to the product owner and
 *     rejected in favour of readability. `+•••` / `-•••` is therefore the
 *     contract, not a leak to be quietly fixed here. What it costs is not left
 *     to be rediscovered: the residual disclosure is pinned by "discloses
 *     whether a signed amount is zero" below;
 *  4. `formatCurrencyCodeHtml` has no amount to hide and is untouched.
 *
 * The two currency formatters that let `Intl` place the symbol now follow the
 * same rules: `riskAnalysisHelpers.formatCurrencyAmount`, and the lot
 * comparison axis, which moved from `LotComparisonChart` to
 * `lotComparisonChartHelpers.formatAxisCurrency`. Both used to return a bare
 * `•••`, currency and sign included. The product owner ruled on 2026-09-22 that
 * privacy hides the number, not the currency, so both now keep the currency —
 * through `maskCurrencyParts`, which masks only the digits of the `Intl` parts
 * (the lot axis's fallback, for a code `Intl` rejects, appends the code after
 * `maskFormattedNumber`) — and keep the sign outside the mask, as D8 does here.
 * There is no asymmetry left to preserve.
 *
 * Because the sign is now outside the substitution, an assertion that the
 * prefix is present is no longer evidence that anything was masked —
 * `toContain('+')` is green against a completely unmasked string. Every such
 * assertion below is therefore paired, against the *same* value, with one that
 * the locale-formatted amount is absent.
 *
 * Locale (M-18 CP2): the number is written in the interface locale — the UI
 * language, regionalised by the browser (`uiLocale()`) — unless the caller
 * passes `locale`; it no longer follows the host process. Node's
 * `navigator.language` follows the host's ICU locale, so it is pinned to en-US
 * before any import, as jsdom's always is: under the English UI the interface
 * locale is en-US, and the expected amount is built by Intl for en-US rather
 * than frozen as `1,234.50`. What is pinned in the privacy blocks is the
 * composition (which parts, in which order, with which separators), which is
 * what this module is responsible for; the notation is the last block's
 * subject. The *masked* expectations are exact strings, because a placeholder
 * has no locale.
 *
 * `getCurrencyInfo` reaches a session cache that is empty in a unit run (it
 * would fall back to `symbol === code`, `flag === '🏳️'`, and both are dropped
 * by the formatter), so it is stubbed per test — the same `vi.spyOn` on the
 * module namespace that syncToastHelpers.test.ts uses.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';

vi.hoisted(() => {
    vi.stubGlobal('navigator', {language: 'en-US', languages: ['en-US']});
});

import {waitLocale} from 'svelte-i18n';
import {currentLanguage} from '$lib/stores/app/language';
import {isPrivacyEnabled, setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import * as currencyStore from '$lib/stores/reference/currencyStore';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';

import {
    compactAmountCopyText,
    compactAmountText,
    formatCompactCurrencyAmountHtml,
    formatCompactCurrencyAmountPlain,
    formatExactCurrencyAmountHtml,
    formatExactCurrencyAmountPlain,
    formatCurrencyAmountHtml,
    formatCurrencyAmountNumber,
    formatCurrencyAmountPlain,
    formatCurrencyCodeHtml,
    formatCurrencyPairHtml,
    formatCurrencyPairPlain,
    formatPairSlugHtml,
    formatPairSlugPlain,
    type CurrencyAmountFormatOptions,
} from './currencyFormat';
import {cldrCurrencyDigits} from './currencyDigits';
import * as currencyModule from './currencyFormat';

const AMOUNT = 1234.5;

/** USD carries a real symbol and a real flag: every optional part is present. */
const USD: currencyStore.CurrencyInfo = {code: 'USD', name: 'US Dollar', symbol: '$', flag_emoji: '🇺🇸', country_codes: ['US'], country_names: ['United States']};
/** A code whose symbol *is* the code and whose flag is the placeholder one: both get dropped. */
const XAU: currencyStore.CurrencyInfo = {code: 'XAU', name: 'Gold', symbol: 'XAU', flag_emoji: '🏳️', country_codes: [], country_names: []};
/** The currency of the notation block: a real symbol and a real flag, like USD. */
const EUR: currencyStore.CurrencyInfo = {code: 'EUR', name: 'Euro', symbol: '€', flag_emoji: '🇪🇺', country_codes: [], country_names: []};

const CURRENCIES: Record<string, currencyStore.CurrencyInfo> = {USD, XAU, EUR};

/** The interface locale of every block but the last: the English UI on the en-US browser stubbed above. */
const UI_LOCALE = 'en-US';

/** The amount exactly as the formatter writes it in `locale` — by default the interface locale of these tests. */
function localAmount(value: number, fraction = 2, locale = UI_LOCALE): string {
    return new Intl.NumberFormat(locale, {minimumFractionDigits: fraction, maximumFractionDigits: fraction}).format(Math.abs(value));
}

beforeEach(() => {
    setPrivacyEnabled(false);
    vi.spyOn(currencyStore, 'getCurrencyInfo').mockImplementation((code: string) => CURRENCIES[code] ?? {code, name: code, symbol: code, flag_emoji: '🏳️', country_codes: [], country_names: []});
});

afterEach(() => {
    // The store is module level and shared with every other suite in the run:
    // a leftover `true` here would mask the unmasked expectations elsewhere.
    setPrivacyEnabled(false);
    vi.restoreAllMocks();
});

describe('formatCurrencyAmountPlain — the currency survives, the magnitude does not', () => {
    it('keeps symbol, flag and code around the placeholder', () => {
        // Control: the same call with privacy off, which shows the four parts in
        // the order the masked assertion expects and the real amount in place.
        expect(formatCurrencyAmountPlain(AMOUNT, 'USD')).toBe(`${localAmount(AMOUNT)} $ 🇺🇸 USD`);

        setPrivacyEnabled(true);
        expect(formatCurrencyAmountPlain(AMOUNT, 'USD')).toBe(`${PRIVACY_PLACEHOLDER} $ 🇺🇸 USD`);
    });

    it('leaves nothing of the amount in the masked output', () => {
        setPrivacyEnabled(true);
        const masked = formatCurrencyAmountPlain(AMOUNT, 'USD');

        expect(masked).not.toContain(localAmount(AMOUNT));
        expect(masked).not.toMatch(/\d/);

        // The same check, on the same call, with the flag off: it can see the
        // amount when the amount is there. Without this the two lines above
        // would pass just as well against an empty string, or against a stub
        // that returned the suffix only.
        setPrivacyEnabled(false);
        expect(formatCurrencyAmountPlain(AMOUNT, 'USD')).toContain(localAmount(AMOUNT));
    });

    it('drops the parts the currency does not have, masked or not', () => {
        // XAU has no real symbol and only the placeholder flag, so the output is
        // amount + code. Masking must not resurrect the dropped parts.
        expect(formatCurrencyAmountPlain(AMOUNT, 'XAU')).toBe(`${localAmount(AMOUNT)} XAU`);

        setPrivacyEnabled(true);
        expect(formatCurrencyAmountPlain(AMOUNT, 'XAU')).toBe(`${PRIVACY_PLACEHOLDER} XAU`);
    });

    it('gives two very different magnitudes the same masked string', () => {
        // Control: unmasked, these differ — and by length, not just content.
        const smallClear = formatCurrencyAmountPlain(1_000, 'USD');
        const largeClear = formatCurrencyAmountPlain(9_999_999, 'USD');
        expect(smallClear).not.toBe(largeClear);
        expect(smallClear.length).not.toBe(largeClear.length);

        setPrivacyEnabled(true);
        expect(formatCurrencyAmountPlain(1_000, 'USD')).toBe(formatCurrencyAmountPlain(9_999_999, 'USD'));
        expect(formatCurrencyAmountPlain(1_000, 'USD')).toBe(`${PRIVACY_PLACEHOLDER} $ 🇺🇸 USD`);
    });
});

describe('formatCurrencyAmountPlain — the sign survives the mask, the magnitude does not (D8)', () => {
    it('keeps the + and takes the digits out from behind it', () => {
        // Control: `showSign: true` is genuinely in effect on this call — the
        // masked assertion below is worthless if the option was being ignored.
        expect(formatCurrencyAmountPlain(AMOUNT, 'USD', {showSign: true})).toBe(`+${localAmount(AMOUNT)} $ 🇺🇸 USD`);

        setPrivacyEnabled(true);
        const masked = formatCurrencyAmountPlain(AMOUNT, 'USD', {showSign: true});

        expect(masked).toBe(`+${PRIVACY_PLACEHOLDER} $ 🇺🇸 USD`);
        // The prefix assertion on its own is green whether or not masking
        // happened, so it is paired here against the same string: the `+` is
        // present *and* what it used to be attached to is gone.
        expect(masked).toContain('+');
        expect(masked).not.toContain(localAmount(AMOUNT));
        expect(masked).not.toMatch(/\d/);
    });

    it('renders a gain and a loss differently once masked — the direction is disclosed', () => {
        // This is the property D8 reversed: the two sides used to collapse to
        // one string. Pinning the new shape exactly is what makes a silent
        // re-masking of the sign show up here as a red.
        expect(formatCurrencyAmountPlain(AMOUNT, 'USD', {showSign: true})).not.toBe(formatCurrencyAmountPlain(-AMOUNT, 'USD', {showSign: true}));

        setPrivacyEnabled(true);
        const gain = formatCurrencyAmountPlain(AMOUNT, 'USD', {showSign: true});
        const loss = formatCurrencyAmountPlain(-AMOUNT, 'USD', {showSign: true});

        expect(gain).toBe(`+${PRIVACY_PLACEHOLDER} $ 🇺🇸 USD`);
        expect(loss).toBe(`-${PRIVACY_PLACEHOLDER} $ 🇺🇸 USD`);
        expect(gain).not.toBe(loss);

        // Paired on both: the sign is the entire difference, the magnitude is
        // absent from each — not merely absent from their comparison.
        expect(gain).not.toContain(localAmount(AMOUNT));
        expect(loss).not.toContain(localAmount(AMOUNT));
    });

    it('keeps the minus even when no sign was requested', () => {
        // `showSign` only governs the `+`; a negative amount always carries its
        // `-`, so an unsigned call on a negative value is a second, independent
        // path to a prefix — and under D8 it survives on that path too.
        expect(formatCurrencyAmountPlain(-AMOUNT, 'USD')).toBe(`-${localAmount(AMOUNT)} $ 🇺🇸 USD`);

        setPrivacyEnabled(true);
        const masked = formatCurrencyAmountPlain(-AMOUNT, 'USD');

        expect(masked).toBe(`-${PRIVACY_PLACEHOLDER} $ 🇺🇸 USD`);
        expect(masked).toContain('-');
        expect(masked).not.toContain(localAmount(AMOUNT));
        expect(masked).not.toMatch(/\d/);
    });

    it('gives two magnitudes of the same sign the identical masked string', () => {
        // Clause 2.2.2 survives D8: the sign came back out of the substitution,
        // the magnitude did not follow it out. Four orders of magnitude apart,
        // same sign ⇒ one string.
        const smallClear = formatCurrencyAmountPlain(1_000, 'USD', {showSign: true});
        const largeClear = formatCurrencyAmountPlain(9_999_999, 'USD', {showSign: true});
        expect(smallClear).not.toBe(largeClear);
        expect(smallClear.length).not.toBe(largeClear.length);

        setPrivacyEnabled(true);
        const small = formatCurrencyAmountPlain(1_000, 'USD', {showSign: true});
        const large = formatCurrencyAmountPlain(9_999_999, 'USD', {showSign: true});

        expect(small).toBe(large);
        expect(small).toBe(`+${PRIVACY_PLACEHOLDER} $ 🇺🇸 USD`);
        // And on the negative side, where the prefix differs but must still be
        // the only thing that differs.
        expect(formatCurrencyAmountPlain(-1_000, 'USD', {showSign: true})).toBe(formatCurrencyAmountPlain(-9_999_999, 'USD', {showSign: true}));
        expect(formatCurrencyAmountPlain(-1_000, 'USD', {showSign: true})).toBe(`-${PRIVACY_PLACEHOLDER} $ 🇺🇸 USD`);
    });

    it('discloses whether a signed amount is zero — a known, accepted consequence of D8', () => {
        // Deliberate, not an oversight, and pinned so it cannot be reversed in
        // silence. Six call sites pass `showSign: value !== 0` — UnifiedLotsTable,
        // LotCustodyModal, LotGanttChart, OtherPeriodEffectsTable,
        // ContributionTable, ExposureTable — so in those columns the prefix is
        // present exactly when the amount is non-zero. A fully masked column
        // therefore still reveals which rows carry a value: `sign(amount)` has
        // three states, not two.
        //
        // This test exists so that if someone later removes the disclosure, the
        // change is visible rather than silent — a privacy improvement made
        // behind D8's back is still a reversal of a decision with an owner.
        setPrivacyEnabled(true);
        const zero = formatCurrencyAmountPlain(0, 'USD', {showSign: true});
        const gain = formatCurrencyAmountPlain(AMOUNT, 'USD', {showSign: true});
        const loss = formatCurrencyAmountPlain(-AMOUNT, 'USD', {showSign: true});

        expect(zero).toBe(`${PRIVACY_PLACEHOLDER} $ 🇺🇸 USD`);
        expect(gain).toBe(`+${PRIVACY_PLACEHOLDER} $ 🇺🇸 USD`);
        expect(loss).toBe(`-${PRIVACY_PLACEHOLDER} $ 🇺🇸 USD`);

        // Paired, as everywhere above: what the three shapes disclose is the
        // sign, and the magnitude is gone from all of them.
        for (const out of [zero, gain, loss]) expect(out).not.toMatch(/\d/);
    });
});

describe('formatCurrencyAmountHtml', () => {
    const suffix = '<span class="currency-symbol">$</span> <span class="emoji-flag">🇺🇸</span> <span class="currency-code">USD</span>';

    it('keeps the currency-amount wrapper around the placeholder', () => {
        // Control: the wrapper and suffix as they are without privacy.
        expect(formatCurrencyAmountHtml(AMOUNT, 'USD')).toBe(`<span class="currency-amount">${localAmount(AMOUNT)}</span> ${suffix}`);

        setPrivacyEnabled(true);
        const masked = formatCurrencyAmountHtml(AMOUNT, 'USD');

        expect(masked).toBe(`<span class="currency-amount">${PRIVACY_PLACEHOLDER}</span> ${suffix}`);
        // The wrapper is what the stylesheet and the cell renderer key on, so
        // its survival is asserted on its own and not only via the whole string.
        expect(masked).toContain(`<span class="currency-amount">${PRIVACY_PLACEHOLDER}</span>`);
    });

    it('masks the amount without disturbing the markup around it', () => {
        setPrivacyEnabled(true);
        const masked = formatCurrencyAmountHtml(AMOUNT, 'USD', {showSign: true});

        expect(masked).toContain(suffix);
        expect(masked).not.toContain(localAmount(AMOUNT));
        // D8 puts the prefix *inside* the amount wrapper, glued to the
        // placeholder — not loose between the spans, where the stylesheet that
        // colours the amount green or red would not reach it. Asserting the
        // wrapper's whole content is what distinguishes the two placements;
        // a bare `toContain('+')` would accept either, and would also accept a
        // string that was never masked at all, which is why the magnitude
        // check above is on the same value.
        expect(masked).toContain(`<span class="currency-amount">+${PRIVACY_PLACEHOLDER}</span>`);
        expect(masked).toBe(`<span class="currency-amount">+${PRIVACY_PLACEHOLDER}</span> ${suffix}`);

        // The negative takes the same route through the same wrapper.
        const maskedLoss = formatCurrencyAmountHtml(-AMOUNT, 'USD', {showSign: true});
        expect(maskedLoss).toBe(`<span class="currency-amount">-${PRIVACY_PLACEHOLDER}</span> ${suffix}`);
        expect(maskedLoss).not.toContain(localAmount(AMOUNT));

        setPrivacyEnabled(false);
        const clear = formatCurrencyAmountHtml(AMOUNT, 'USD', {showSign: true});
        expect(clear).toContain(suffix);
        expect(clear).toContain(localAmount(AMOUNT));
        expect(clear).toContain(`<span class="currency-amount">+${localAmount(AMOUNT)}</span>`);
    });
});

/**
 * The amount alone (ANIM, 01/12/2026): the part both formatters above write before the currency — sign, number in the
 * interface locale, masked under privacy (D8) — for a figure that moves on its own (`TweenedValue`) beside the currency
 * written by `formatCurrencyCodeHtml`. The two together are exactly `formatCurrencyAmountHtml`, masked or not.
 */
describe('formatCurrencyAmountNumber — the amount alone, as the formatters write it', () => {
    const CASES: [number, CurrencyAmountFormatOptions][] = [
        [AMOUNT, {}],
        [-AMOUNT, {}],
        [AMOUNT, {showSign: true}],
        [-AMOUNT, {showSign: true}],
        [0, {showSign: true}],
    ];

    it.each([false, true])('privacy %s: with the currency it is exactly formatCurrencyAmountHtml', (privacy) => {
        setPrivacyEnabled(privacy);
        for (const [amount, options] of CASES) expect(`<span class="currency-amount">${formatCurrencyAmountNumber(amount, options)}</span> ${formatCurrencyCodeHtml('USD')}`, `${amount} ${JSON.stringify(options)}`).toBe(formatCurrencyAmountHtml(amount, 'USD', options));
    });

    it('masks the magnitude and keeps the sign; a public amount stays readable', () => {
        setPrivacyEnabled(true);
        expect(formatCurrencyAmountNumber(-AMOUNT)).toBe(`-${PRIVACY_PLACEHOLDER}`);
        expect(formatCurrencyAmountNumber(AMOUNT, {showSign: true, sensitivity: 'personal'})).toBe(`+${PRIVACY_PLACEHOLDER}`);
        expect(formatCurrencyAmountNumber(AMOUNT, {sensitivity: 'public'})).toBe(localAmount(AMOUNT));
    });
});

describe('sensitivity: public', () => {
    it('renders the real amount with privacy on', () => {
        setPrivacyEnabled(true);
        expect(isPrivacyEnabled()).toBe(true);

        const plain = formatCurrencyAmountPlain(AMOUNT, 'USD', {sensitivity: 'public'});
        const html = formatCurrencyAmountHtml(AMOUNT, 'USD', {sensitivity: 'public'});

        expect(plain).toBe(`${localAmount(AMOUNT)} $ 🇺🇸 USD`);
        expect(html).toContain(`<span class="currency-amount">${localAmount(AMOUNT)}</span>`);

        // Positive control for the flag itself: with privacy in this exact
        // state, an unclassified amount *is* masked. Otherwise "public was not
        // masked" would also hold on a run where the flag never turned on.
        expect(formatCurrencyAmountPlain(AMOUNT, 'USD')).toBe(`${PRIVACY_PLACEHOLDER} $ 🇺🇸 USD`);
    });

    it('keeps the sign of a public amount', () => {
        setPrivacyEnabled(true);

        expect(formatCurrencyAmountPlain(AMOUNT, 'USD', {showSign: true, sensitivity: 'public'})).toBe(`+${localAmount(AMOUNT)} $ 🇺🇸 USD`);
        expect(formatCurrencyAmountPlain(-AMOUNT, 'USD', {sensitivity: 'public'})).toBe(`-${localAmount(AMOUNT)} $ 🇺🇸 USD`);
    });

    it('is the only opt-out: an explicit personal is masked like an omitted one', () => {
        setPrivacyEnabled(true);

        expect(formatCurrencyAmountPlain(AMOUNT, 'USD', {sensitivity: 'personal'})).toBe(`${PRIVACY_PLACEHOLDER} $ 🇺🇸 USD`);
        expect(formatCurrencyAmountPlain(AMOUNT, 'USD', {sensitivity: 'personal'})).toBe(formatCurrencyAmountPlain(AMOUNT, 'USD'));
    });
});

describe('formatCurrencyCodeHtml', () => {
    it('is identical with privacy on and off', () => {
        const usdClear = formatCurrencyCodeHtml('USD');
        const xauClear = formatCurrencyCodeHtml('XAU');

        setPrivacyEnabled(true);
        expect(formatCurrencyCodeHtml('USD')).toBe(usdClear);
        expect(formatCurrencyCodeHtml('XAU')).toBe(xauClear);
    });

    it('still renders the parts it always rendered', () => {
        // Without this the equality above would hold just as well between two
        // empty strings: the point is that there is something to be unaffected.
        setPrivacyEnabled(true);
        const html = formatCurrencyCodeHtml('USD');

        expect(html).toBe('<span class="currency-symbol">$</span> <span class="emoji-flag">🇺🇸</span> <span class="currency-code">USD</span>');
        expect(html).not.toContain(PRIVACY_PLACEHOLDER);
    });
});

/**
 * M-18 CP2 — the amount in the interface language.
 *
 * Numbers follow the UI language (the developer's rule of 2026-10-12). Both formatters wrote the
 * number with `toLocaleString(undefined, …)` — the browser's locale — so an Italian UI on an English
 * browser read `14,788.01` beside percentages CP1 already writes the Italian way. The cure:
 *
 *     CurrencyAmountFormatOptions.locale?: string        // defaults to uiLocale()
 *
 * the number is written in the interface locale unless the caller passes `locale`; the sign, the
 * symbol, the flag, the code and the mask do not move, and zero still carries no sign.
 *
 * Expectations. Localized digits come from `Intl.NumberFormat` in this runtime, never typed: French
 * puts U+202F between thousands, and which space ICU uses has changed between releases. English is
 * typed where it is today's exact text — the browser is en-US, so the English UI keeps en-US notation.
 * Each locale case also checks that its notation differs from English, or it would prove nothing.
 *
 * `locale` is passed through `WithLocale`, the options plus the field the cure adds, so the file
 * type-checks before and after it.
 *
 * Language. `currentLanguage.set`, as LanguageSelector does, and back to English after each test.
 */
describe('currencyFormat — the number in the interface language (M-18 CP2)', () => {
    type UiLanguage = 'en' | 'it' | 'fr';
    type WithLocale = CurrencyAmountFormatOptions & {locale?: string};

    /** Thousands and decimals: every separator of a notation shows. */
    const VALUE = 14788.01;
    /** Today's English text of VALUE. */
    const ENGLISH = '14,788.01';

    const EUR_SUFFIX = '€ 🇪🇺 EUR';
    const EUR_HTML_SUFFIX = '<span class="currency-symbol">€</span> <span class="emoji-flag">🇪🇺</span> <span class="currency-code">EUR</span>';

    /** Change the UI language as LanguageSelector does; svelte-i18n settles before the next step. */
    async function uiLanguage(lang: UiLanguage): Promise<void> {
        currentLanguage.set(lang);
        await waitLocale(lang);
    }

    /** `text` with its no-break spaces spelled out, so a message tells U+00A0 and U+202F from a space. */
    function spelled(text: string): string {
        return text.replace(/[\u00a0\u202f]/g, (space) => `\\u${space.charCodeAt(0).toString(16).padStart(4, '0')}`);
    }

    afterEach(async () => {
        // The language is module-level state shared by every test of the file.
        await uiLanguage('en');
    });

    it('English UI on an en-US browser (control): today’s exact text, 14,788.01', async () => {
        await uiLanguage('en');

        expect(localAmount(VALUE), 'control: Intl writes today’s English').toBe(ENGLISH);
        expect(formatCurrencyAmountPlain(VALUE, 'EUR')).toBe(`${ENGLISH} ${EUR_SUFFIX}`);
        expect(formatCurrencyAmountHtml(VALUE, 'EUR')).toBe(`<span class="currency-amount">${ENGLISH}</span> ${EUR_HTML_SUFFIX}`);
    });

    it.each(['it', 'fr'] as const)('%s UI: the number in that language’s notation, without passing a locale — plain and HTML', async (lang) => {
        await uiLanguage(lang);
        const expected = localAmount(VALUE, 2, lang);
        expect(expected, `control: ${lang} notation differs from English`).not.toBe(ENGLISH);

        const plain = formatCurrencyAmountPlain(VALUE, 'EUR');
        const html = formatCurrencyAmountHtml(VALUE, 'EUR');

        expect(plain, `plain: ${spelled(expected)}`).toContain(expected);
        expect(plain).toBe(`${expected} ${EUR_SUFFIX}`);
        expect(html, `HTML, inside the currency-amount span: ${spelled(expected)}`).toContain(`<span class="currency-amount">${expected}</span>`);
        expect(html).toBe(`<span class="currency-amount">${expected}</span> ${EUR_HTML_SUFFIX}`);
    });

    it('Italian UI: the sign and the fraction options keep their meaning, only the notation moves', async () => {
        await uiLanguage('it');
        const italian = localAmount(VALUE, 2, 'it');
        const fourDigits = new Intl.NumberFormat('it', {minimumFractionDigits: 0, maximumFractionDigits: 4}).format(12345.6789);

        expect(formatCurrencyAmountPlain(VALUE, 'EUR', {showSign: true}), 'a gain').toBe(`+${italian} ${EUR_SUFFIX}`);
        expect(formatCurrencyAmountPlain(-VALUE, 'EUR', {showSign: true}), 'a loss').toBe(`-${italian} ${EUR_SUFFIX}`);
        expect(formatCurrencyAmountHtml(-VALUE, 'EUR', {showSign: true}), 'a loss, HTML').toBe(`<span class="currency-amount">-${italian}</span> ${EUR_HTML_SUFFIX}`);
        // Zero carries no sign (CP1), in Italian notation.
        expect(formatCurrencyAmountPlain(0, 'EUR', {showSign: true}), 'zero, unsigned').toBe(`${localAmount(0, 2, 'it')} ${EUR_SUFFIX}`);
        expect(formatCurrencyAmountPlain(12345.6789, 'EUR', {minFraction: 0, maxFraction: 4}), 'up to four decimals').toBe(`${fourDigits} ${EUR_SUFFIX}`);
    });

    it('an explicit locale wins over the UI language: {locale: "fr"} writes French digits in an Italian UI', async () => {
        await uiLanguage('it');
        const french = localAmount(VALUE, 2, 'fr');
        expect(french, 'control: French differs from Italian').not.toBe(localAmount(VALUE, 2, 'it'));
        const FR: WithLocale = {locale: 'fr'};
        const EN_US: WithLocale = {locale: 'en-US'};

        expect(formatCurrencyAmountPlain(VALUE, 'EUR', FR), spelled(french)).toBe(`${french} ${EUR_SUFFIX}`);
        expect(formatCurrencyAmountHtml(VALUE, 'EUR', FR), spelled(french)).toBe(`<span class="currency-amount">${french}</span> ${EUR_HTML_SUFFIX}`);
        expect(formatCurrencyAmountPlain(VALUE, 'EUR', EN_US), 'and today’s English, on demand').toBe(`${ENGLISH} ${EUR_SUFFIX}`);
    });

    it('follows the UI language from one call to the next: it → fr → en', async () => {
        const written: Record<string, string> = {};
        for (const lang of ['it', 'fr', 'en'] as const) {
            await uiLanguage(lang);
            written[lang] = formatCurrencyAmountPlain(VALUE, 'EUR');
        }

        expect(written).toEqual({
            it: `${localAmount(VALUE, 2, 'it')} ${EUR_SUFFIX}`,
            fr: `${localAmount(VALUE, 2, 'fr')} ${EUR_SUFFIX}`,
            en: `${ENGLISH} ${EUR_SUFFIX}`,
        });
    });

    it('privacy hides the number in any notation: the Italian mask is the English one (control)', async () => {
        await uiLanguage('it');
        setPrivacyEnabled(true);

        expect(formatCurrencyAmountPlain(VALUE, 'EUR')).toBe(`${PRIVACY_PLACEHOLDER} ${EUR_SUFFIX}`);
        expect(formatCurrencyAmountPlain(-VALUE, 'EUR', {showSign: true})).toBe(`-${PRIVACY_PLACEHOLDER} ${EUR_SUFFIX}`);
        expect(formatCurrencyAmountHtml(VALUE, 'EUR')).toBe(`<span class="currency-amount">${PRIVACY_PLACEHOLDER}</span> ${EUR_HTML_SUFFIX}`);
    });
});

describe('formatCurrencyPair*: a pair in the direction of the conversion (CP-11b)', () => {
    const FLAG = (flag: string) => `<span class="emoji-flag">${flag}</span>`;
    const CODE = (code: string) => `<span class="currency-code">${code}</span>`;
    const SYMBOL = (symbol: string) => `<span class="currency-symbol">${symbol}</span>`;

    it('writes the start as formatCurrencyCodeHtml does and the arrival as its mirror, USD to EUR', () => {
        expect(formatCurrencyPairHtml('USD', 'EUR')).toBe(`${SYMBOL('$')} ${FLAG('🇺🇸')} ${CODE('USD')} / ${CODE('EUR')} ${FLAG('🇪🇺')} ${SYMBOL('€')}`);
        expect(formatCurrencyPairPlain('USD', 'EUR')).toBe('$ 🇺🇸 USD / EUR 🇪🇺 €');
    });

    it('follows the direction: EUR to USD is the mirror image, never alphabetical', () => {
        expect(formatCurrencyPairHtml('EUR', 'USD')).toBe(`${SYMBOL('€')} ${FLAG('🇪🇺')} ${CODE('EUR')} / ${CODE('USD')} ${FLAG('🇺🇸')} ${SYMBOL('$')}`);
        expect(formatCurrencyPairPlain('EUR', 'USD')).toBe('€ 🇪🇺 EUR / USD 🇺🇸 $');
    });

    it('leaves the symbol and the flag out on the side of a currency that has none (symbol equal to its code, white flag)', () => {
        expect(formatCurrencyPairHtml('XAU', 'EUR')).toBe(`${CODE('XAU')} / ${CODE('EUR')} ${FLAG('🇪🇺')} ${SYMBOL('€')}`);
        expect(formatCurrencyPairPlain('XAU', 'EUR')).toBe('XAU / EUR 🇪🇺 €');
        expect(formatCurrencyPairPlain('USD', 'XAU')).toBe('$ 🇺🇸 USD / XAU');
    });

    it('writes a conversion with an arrow instead of the slash, everything else the same', () => {
        expect(formatCurrencyPairHtml('USD', 'EUR', 'conversion')).toBe(`${SYMBOL('$')} ${FLAG('🇺🇸')} ${CODE('USD')} → ${CODE('EUR')} ${FLAG('🇪🇺')} ${SYMBOL('€')}`);
        expect(formatCurrencyPairPlain('USD', 'EUR', 'conversion')).toBe('$ 🇺🇸 USD → EUR 🇪🇺 €');
        expect(formatCurrencyPairPlain('EUR', 'USD', 'conversion')).toBe('€ 🇪🇺 EUR → USD 🇺🇸 $');
        expect(formatCurrencyPairPlain('XAU', 'EUR', 'conversion')).toBe('XAU → EUR 🇪🇺 €');
        expect(formatPairSlugPlain('USD/EUR', 'conversion')).toBe('$ 🇺🇸 USD → EUR 🇪🇺 €');
        expect(formatPairSlugHtml('USD/EUR', 'conversion')).toBe(formatCurrencyPairHtml('USD', 'EUR', 'conversion'));
        expect(formatPairSlugPlain('nonsense', 'conversion')).toBe('nonsense');
    });

    it('reads a FROM/TO slug in its order, and gives back what is no pair', () => {
        expect(formatPairSlugPlain('USD/EUR')).toBe('$ 🇺🇸 USD / EUR 🇪🇺 €');
        expect(formatPairSlugPlain('eur-usd')).toBe('€ 🇪🇺 EUR / USD 🇺🇸 $');
        expect(formatPairSlugHtml('USD/EUR')).toBe(formatCurrencyPairHtml('USD', 'EUR'));
        expect(formatPairSlugPlain('nonsense')).toBe('nonsense');
        expect(formatPairSlugHtml('<b>')).toBe('&lt;b&gt;');
    });
});

/**
 * DF-8, Q2 (the developer's decision of 15/12/2026): an amount of the transactions' tables shows max(2, as many decimals as
 * its first 2 significant digits need), rounded half-up on its text (as Intl rounds every other amount shown: the
 * coordinator's decision, 15/12), then trailing zeros dropped down to 2. Display only:
 * «Copy cell» and «Copy row» copy the whole value (`data-copy-text`), never while privacy masks the amount. The form and a
 * chooser show every digit (`formatExact…`).
 */
describe('compact amounts (DF-8, Q2)', () => {
    it.each([
        ['12.345', '12.35'],
        ['12.344', '12.34'],
        ['0.0995', '0.10'],
        ['-12.345', '-12.35'],
        ['12.355', '12.36'],
        ['0.015', '0.015'],
        ['0.0099', '0.0099'],
        ['0.02600996', '0.026'],
        ['0.00000000354', '0.0000000035'],
        ['0.0996', '0.10'],
        ['0.995', '1.00'],
        ['0.020000', '0.02'],
        ['-0.0996', '-0.10'],
        ['-1234.5', '-1234.50'],
        ['0', '0.00'],
        ['0.000000', '0.00'],
    ])('compactAmountText(%s) → %s', (text, expected) => {
        expect(compactAmountText(text)).toBe(expected);
    });

    it('compactAmountText: null for a text that is no decimal', () => {
        expect(compactAmountText('abc')).toBeNull();
        expect(compactAmountText('1e-7')).toBeNull();
    });

    it('Html: the compact number, the whole value in data-copy-text when digits are dropped', () => {
        const html = formatCompactCurrencyAmountHtml('-0.02600996', 'USD', {showSign: true});
        expect(html).toContain(`<span class="currency-amount" data-copy-text="-${localAmount(0.02600996, 8)}">-${localAmount(0.026, 3)}</span>`);
        expect(html).toContain('USD');
    });

    it('Html: no data-copy-text when the compact number is the whole value', () => {
        expect(formatCompactCurrencyAmountHtml('1234.50', 'USD', {showSign: true})).toContain(`<span class="currency-amount">+${localAmount(1234.5)}</span>`);
        expect(formatCompactCurrencyAmountHtml('0.020000', 'USD')).toContain(`<span class="currency-amount">${localAmount(0.02)}</span>`);
    });

    it('privacy on: the number is masked and the whole value is never written in the HTML', () => {
        setPrivacyEnabled(true);
        const html = formatCompactCurrencyAmountHtml('-0.02600996', 'USD', {showSign: true});
        expect(html).toContain(`<span class="currency-amount">-${PRIVACY_PLACEHOLDER}</span>`);
        expect(html).not.toContain('data-copy-text');
        expect(html).not.toContain('026');
        expect(formatCompactCurrencyAmountPlain('0.02600996', 'USD')).toBe(`${PRIVACY_PLACEHOLDER} $ 🇺🇸 USD`);
    });

    it('Plain: the compact number and its currency', () => {
        expect(formatCompactCurrencyAmountPlain('0.00000000354', 'USD', {showSign: true})).toBe(`+${localAmount(0.0000000035, 10)} $ 🇺🇸 USD`);
    });

    it('a text that is no decimal falls back to the number formatter', () => {
        expect(formatCompactCurrencyAmountHtml('1e-7', 'USD')).toBe(formatCurrencyAmountHtml(1e-7, 'USD'));
    });

    it('exact: every digit, at least 2 decimals, masked under privacy', () => {
        expect(formatExactCurrencyAmountPlain('100.0000001', 'USD')).toBe(`${localAmount(100.0000001, 7)} $ 🇺🇸 USD`);
        expect(formatExactCurrencyAmountPlain('1.5', 'USD')).toBe(`${localAmount(1.5)} $ 🇺🇸 USD`);
        expect(formatExactCurrencyAmountHtml('0.1234567', 'USD', {sensitivity: 'public'})).toContain(`<span class="currency-amount">${localAmount(0.1234567, 7)}</span>`);
        setPrivacyEnabled(true);
        expect(formatExactCurrencyAmountPlain('100.0000001', 'USD')).toBe(`${PRIVACY_PLACEHOLDER} $ 🇺🇸 USD`);
        expect(formatExactCurrencyAmountHtml('-100.0000001', 'USD')).toContain(`<span class="currency-amount">-${PRIVACY_PLACEHOLDER}</span>`);
    });
});

/**
 * DF-8h-0 / DF-8h-4b: a compact amount takes its minimum decimals from `minFraction` (2 when absent, as before), so a
 * large amount of a profile can drop to the decimals of its column; and `exactAmountCopyText` gives the whole value an
 * animated cell (`TweenedCell`) puts in `data-copy-text` — null while privacy masks it.
 */
describe('compact amounts — minFraction, and the whole value to copy (DF-8h-0)', () => {
    const copyText = (text: string, opts?: CurrencyAmountFormatOptions): string | null => (currencyModule as unknown as {exactAmountCopyText: (t: string, o?: CurrencyAmountFormatOptions) => string | null}).exactAmountCopyText(text, opts);

    it('a compact amount pads to minFraction, 2 when absent', () => {
        expect(formatCompactCurrencyAmountHtml('1234567890', 'USD')).toContain(`<span class="currency-amount">1,234,567,890.00</span>`);
        expect(formatCompactCurrencyAmountHtml('1234567890', 'USD', {minFraction: 0})).toContain(`<span class="currency-amount">1,234,567,890</span>`);
        expect(formatCompactCurrencyAmountHtml('1234567890', 'USD', {minFraction: 1})).toContain(`<span class="currency-amount">1,234,567,890.0</span>`);
        expect(formatCompactCurrencyAmountPlain('12.5', 'USD', {minFraction: 0})).toBe(`12.5 $ 🇺🇸 USD`);
    });

    it('the whole value to copy: every digit, signed, in the interface locale', () => {
        expect(copyText('-0.02600996')).toBe('-0.02600996');
        expect(copyText('1234.5', {showSign: true})).toBe('+1,234.50');
    });

    it('no copy text while privacy masks the amount; a public one keeps it', () => {
        setPrivacyEnabled(true);
        expect(copyText('1234.5')).toBeNull();
        expect(copyText('1234.5', {sensitivity: 'public'})).toBe('1,234.50');
    });
});

describe('the currency after a number: one space between its parts, none doubled (DF-8h-5)', () => {
    it('a code with no flag nor symbol of its own: no leading space, no doubled one', () => {
        const code = formatCurrencyCodeHtml('XYZ');
        expect(code.startsWith(' ')).toBe(false);
        expect(code).not.toContain('  ');
        const amount = formatCompactCurrencyAmountHtml('12.5', 'XYZ');
        expect(amount.replace(/<[^>]+>/g, '')).toBe('12.50 XYZ');
    });
});

describe('formatExactCurrencyAmountPlainOf — a double written with every digit it holds (DF-8h-5)', () => {
    const of = (currencyModule as unknown as {formatExactCurrencyAmountPlainOf: (v: number, c: string, o?: Record<string, unknown>) => string}).formatExactCurrencyAmountPlainOf;

    it('the double’s shortest decimal text, at least 2 decimals, never an exponent nor a float’s noise', () => {
        expect(of(0.0034567, 'XYZ')).toBe('0.0034567 XYZ');
        expect(of(0.1 + 0.2, 'XYZ')).toBe('0.30 XYZ');
        expect(of(1e-7, 'XYZ')).toBe('0.0000001 XYZ');
        expect(of(1234.5, 'XYZ', {showSign: true})).toBe('+1,234.50 XYZ');
    });

    it('masked under privacy when personal', () => {
        setPrivacyEnabled(true);
        try {
            expect(of(0.0034567, 'XYZ')).not.toMatch(/\d/);
            expect(of(0.0034567, 'XYZ', {sensitivity: 'public'})).toBe('0.0034567 XYZ');
        } finally {
            setPrivacyEnabled(false);
        }
    });
});

/**
 * FMT-1: the decimals of a currency are CLDR's, asked to the browser's `Intl` (`cldrCurrencyDigits`), for every
 * amount: two only where CLDR says two, or for a code `Intl` does not take. Only JPY (0) and KWD (3) are typed here:
 * the digits of other currencies follow the ICU version of whoever runs the test.
 */
describe('the currency’s own decimals (FMT-1)', () => {
    it('a fixed amount: none for JPY, three for KWD, two for EUR', () => {
        expect(formatCurrencyAmountPlain(1234.56, 'JPY')).toBe(`${localAmount(1235, 0)} JPY`);
        expect(formatCurrencyAmountPlain(-12.3, 'KWD')).toBe(`-${localAmount(12.3, 3)} KWD`);
        expect(formatCurrencyAmountPlain(AMOUNT, 'EUR')).toBe(`${localAmount(AMOUNT)} € 🇪🇺 EUR`);
    });

    it('two for a code Intl does not take', () => {
        expect(formatCurrencyAmountPlain(AMOUNT, 'USDT')).toBe(`${localAmount(AMOUNT)} USDT`);
        expect(formatCurrencyAmountPlain(AMOUNT, '978')).toBe(`${localAmount(AMOUNT)} 978`);
    });

    it.each([false, true])('privacy %s: the number alone, with its currency, is exactly the HTML form', (privacy) => {
        setPrivacyEnabled(privacy);
        for (const code of ['JPY', 'KWD']) {
            expect(`<span class="currency-amount">${formatCurrencyAmountNumber(AMOUNT, {currency: code})}</span> ${formatCurrencyCodeHtml(code)}`, code).toBe(formatCurrencyAmountHtml(AMOUNT, code));
        }
    });

    it('a caller’s own bound holds: the other one follows it, never a RangeError', () => {
        expect(formatCurrencyAmountPlain(1.5, 'KWD', {maxFraction: 2})).toBe(`${localAmount(1.5)} KWD`);
        expect(formatCurrencyAmountPlain(1.5, 'JPY', {minFraction: 2})).toBe(`${localAmount(1.5)} JPY`);
        expect(formatCurrencyAmountPlain(1.5, 'EUR', {minFraction: 0, maxFraction: 0})).toContain(localAmount(2, 0));
    });

    it('exact: every digit, padded to the currency’s decimals', () => {
        expect(formatExactCurrencyAmountPlain('1000', 'JPY')).toBe(`${localAmount(1000, 0)} JPY`);
        expect(formatExactCurrencyAmountPlain('1000.25', 'JPY')).toBe(`${localAmount(1000.25)} JPY`);
        expect(formatExactCurrencyAmountPlain('1.5', 'KWD')).toBe(`${localAmount(1.5, 3)} KWD`);
    });

    it('compact: from one unit up it rounds to the currency’s decimals', () => {
        expect(formatCompactCurrencyAmountPlain('1000', 'JPY')).toBe(`${localAmount(1000, 0)} JPY`);
        expect(formatCompactCurrencyAmountPlain('1234.56', 'JPY')).toBe(`${localAmount(1235, 0)} JPY`);
        expect(formatCompactCurrencyAmountPlain('-2345.5', 'JPY')).toBe(`-${localAmount(2346, 0)} JPY`);
        // Three decimals are never rounded at two and padded back: 12.345 is not 12.350.
        expect(formatCompactCurrencyAmountPlain('12.3456', 'KWD')).toBe(`${localAmount(12.346, 3)} KWD`);
        expect(formatCompactCurrencyAmountPlain('12.5', 'KWD')).toBe(`${localAmount(12.5, 3)} KWD`);
        expect(formatCompactCurrencyAmountPlain('12.345', 'EUR')).toContain(localAmount(12.35));
    });

    it('compact: under one unit a small amount still shows its first two significant digits (DF-8 Q2)', () => {
        expect(formatCompactCurrencyAmountPlain('0.45', 'JPY')).toBe(`${localAmount(0.45)} JPY`);
        expect(formatCompactCurrencyAmountPlain('0.02600996', 'JPY')).toBe(`${localAmount(0.026, 3)} JPY`);
        expect(formatCompactCurrencyAmountPlain('0.0995', 'KWD')).toBe(`${localAmount(0.1, 3)} KWD`);
    });

    // A column that lines up its numbers asks for a minimum: it never brings back a digit the rounding dropped.
    it('compact: a minimum above the currency’s decimals pads nothing', () => {
        expect(formatCompactCurrencyAmountPlain('1234.56', 'JPY', {minFraction: 2})).toBe(`${localAmount(1235, 0)} JPY`);
    });

    // Display only: what «Copy» takes and the exact form keep the stored digits, never the rounded text.
    it.each(['JPY', 'HUF'])('%s: the copy and the exact form keep the decimals the compact one rounds away', (code) => {
        const digits = cldrCurrencyDigits(code);
        const html = formatCompactCurrencyAmountHtml('1234.56', code);
        expect(html).toContain(`>${localAmount(Number((1234.56).toFixed(digits)), digits)}</span>`);
        expect(html).toContain(`data-copy-text="${localAmount(1234.56)}"`);
        expect(compactAmountCopyText('1234.56', {currency: code})).toBe(localAmount(1234.56));
        expect(formatExactCurrencyAmountPlain('1234.56', code)).toContain(localAmount(1234.56));
    });

    it('compact: a dropped digit rides in the copy, never while privacy masks', () => {
        expect(formatCompactCurrencyAmountHtml('1234.5678', 'JPY')).toContain(`data-copy-text="${localAmount(1234.5678, 4)}"`);
        expect(formatCompactCurrencyAmountHtml('1000', 'JPY')).not.toContain('data-copy-text');
        setPrivacyEnabled(true);
        expect(formatCompactCurrencyAmountHtml('1234.5678', 'JPY')).not.toContain('data-copy-text');
    });
});
