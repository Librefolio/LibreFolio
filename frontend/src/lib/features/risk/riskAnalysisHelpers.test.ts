/**
 * riskAnalysisHelpers — pure unit tests (node env, no jsdom).
 *
 * These are the decisions RiskAnalysisPanel makes *before* it touches ECharts or
 * a store: normalising the shapes the risk API returns (scalars widened to
 * arrays, per-language text, bucket→shock maps), choosing which stress buckets
 * and base analytics to request, and formatting leaf values. The panel itself
 * mounts a canvas and subscribes to stores, so none of this is reachable in
 * jsdom — which is exactly why the branch-dense fallback chains live here.
 *
 * formatCurrencyAmount is asserted with an explicit locale ('en-US') so the
 * expected string is deterministic regardless of the host process locale.
 *
 * Without a locale it writes in the interface language (M-18 CP2): every figure
 * follows the UI language through one source, `uiLocale()`, where until now an
 * absent locale meant the browser's (`Intl.NumberFormat(undefined, …)`). An
 * explicit locale still wins. The browser is pinned to en-US before any import —
 * Node's follows the host's ICU locale — so an English UI is written en-US and an
 * Italian one bare `it` (an en-US browser lends no region to Italian). That block
 * switches the language as LanguageSelector does and puts English back after
 * each case; its Italian amounts come from `Intl.NumberFormat` in this runtime,
 * never typed (Italian puts a no-break space before the €).
 *
 * It is also the one function here that reads a store — the global privacy flag
 * — so this file resets that flag around every test. The reset is not optional:
 * the store is module level and shared with every other suite in the run, and a
 * leftover `true` would turn each `'$1,234.50'` below into a placeholder.
 */
import {afterAll, afterEach, beforeEach, describe, expect, it, vi} from 'vitest';

// The browser, pinned before any import: the interface locale takes its region from it.
vi.hoisted(() => {
    vi.stubGlobal('navigator', {language: 'en-US', languages: ['en-US']});
});

import {waitLocale} from 'svelte-i18n';
import type {RiskDataQualityReport} from '$lib/features/risk/riskTypes';
import type {RiskAnalyticResult} from '$lib/features/risk/riskStore.svelte';
import {currentLanguage} from '$lib/stores/app/language';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {uiLocale} from '$lib/stores/app/uiLocale';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import {
    addDays,
    amountOnValue,
    ASSET_SET_DAILY_VAR_INSTANCE,
    ASSET_SET_MONTHLY_VAR_INSTANCE,
    buildBaseAnalytics,
    DAILY_VAR_INSTANCE,
    formatCurrencyAmount,
    formatRatio,
    localizedScenarioText,
    MONTHLY_VAR_HORIZON_DAYS,
    MONTHLY_VAR_INSTANCE,
    normalizeQualityIssue,
    resultByCode,
    stressImpactDimension,
    type BaseAnalyticsContext,
} from './riskAnalysisHelpers';
import * as helpers from './riskAnalysisHelpers';

type Issue = NonNullable<RiskDataQualityReport['issues']>[number];

beforeEach(() => setPrivacyEnabled(false));
afterEach(() => setPrivacyEnabled(false));
afterAll(() => vi.unstubAllGlobals());

/** A result whose only field the code under test reads is `analytic_code`. */
function result(code: string): RiskAnalyticResult {
    return {analytic_code: code} as unknown as RiskAnalyticResult;
}

describe('localizedScenarioText', () => {
    it('prefers the requested language when present', () => {
        expect(localizedScenarioText({en: 'crash', it: 'crollo', fr: 'krach'}, 'fr')).toBe('krach');
    });

    it('falls back to English when the requested language is absent', () => {
        expect(localizedScenarioText({en: 'crash', it: 'crollo'}, 'es')).toBe('crash');
    });

    it('falls back to Italian when neither requested nor English is present', () => {
        expect(localizedScenarioText({it: 'crollo', de: 'absturz'}, 'es')).toBe('crollo');
    });

    it('falls back to any string value when requested/en/it are all absent', () => {
        expect(localizedScenarioText({de: 'absturz'}, 'es')).toBe('absturz');
    });

    it('returns empty string when the object has no string values', () => {
        expect(localizedScenarioText({en: 42, it: null}, 'en')).toBe('');
    });

    it('returns empty string for a null value', () => {
        expect(localizedScenarioText(null, 'en')).toBe('');
    });

    it('returns empty string for an array (not a translation map)', () => {
        expect(localizedScenarioText(['crash'], 'en')).toBe('');
    });

    it('returns empty string for a scalar value', () => {
        expect(localizedScenarioText('crash', 'en')).toBe('');
    });

    it('treats a non-string requested value as absent and keeps searching', () => {
        // requested (fr) is a number → skip to en
        expect(localizedScenarioText({fr: 7, en: 'crash'}, 'fr')).toBe('crash');
    });
});

describe('stressImpactDimension', () => {
    it('trusts a valid echoed dimension', () => {
        expect(stressImpactDimension('sector', 'asset_class')).toBe('sector');
        expect(stressImpactDimension('geography', 'asset_class')).toBe('geography');
        expect(stressImpactDimension('asset_class', 'sector')).toBe('asset_class');
    });

    it('narrows an array echo to its first element', () => {
        expect(stressImpactDimension(['geography', 'sector'], 'asset_class')).toBe('geography');
    });

    it('falls back for an unknown string', () => {
        expect(stressImpactDimension('currency', 'sector')).toBe('sector');
    });

    it('falls back for null/undefined/non-string', () => {
        expect(stressImpactDimension(null, 'geography')).toBe('geography');
        expect(stressImpactDimension(undefined, 'asset_class')).toBe('asset_class');
        expect(stressImpactDimension(42, 'sector')).toBe('sector');
    });
});

describe('resultByCode', () => {
    it('returns the result whose analytic_code matches', () => {
        const results = [result('correlation'), result('historical_var')];
        expect(resultByCode(results, 'historical_var')).toBe(results[1]);
    });

    it('returns null when no result matches', () => {
        expect(resultByCode([result('correlation')], 'historical_var')).toBeNull();
    });

    it('returns null for an empty batch', () => {
        expect(resultByCode([], 'correlation')).toBeNull();
    });
});

describe('normalizeQualityIssue', () => {
    it('passes list fields through and keeps scalar fields', () => {
        const issue: Issue = {
            domain: 'asset',
            code: 'MISSING_PRICE',
            severity: 'warning',
            message_i18n_key: 'risk.dq.missing_prices',
            message_params: {count: 3},
            count: 3,
            affected_asset_ids: [1, 2],
            affected_asset_names: ['A', 'B'],
            affected_fx_pairs: ['EURUSD'],
            cta_action: 'open',
            cta_target: 'asset:1',
            group_key: 'g1',
        };
        expect(normalizeQualityIssue(issue)).toEqual({
            domain: 'asset',
            code: 'MISSING_PRICE',
            severity: 'warning',
            message_i18n_key: 'risk.dq.missing_prices',
            message_params: {count: 3},
            count: 3,
            affected_asset_ids: [1, 2],
            affected_asset_names: ['A', 'B'],
            affected_fx_pairs: ['EURUSD'],
            cta_action: 'open',
            cta_target: 'asset:1',
            group_key: 'g1',
        });
    });

    it('narrows scalar fields that arrived widened to arrays', () => {
        // The API may widen scalars to arrays; normalizeQualityIssue narrows them.
        const issue = {
            domain: 'asset',
            code: 'MISSING_PRICE',
            severity: 'warning',
            message_i18n_key: 'risk.dq.missing_prices',
            count: [3, 4],
            cta_action: ['open', 'ignore'],
            cta_target: ['asset:1'],
            group_key: ['g1', 'g2'],
        } as unknown as Issue;
        const normalized = normalizeQualityIssue(issue);
        expect(normalized.count).toBe(3);
        expect(normalized.cta_action).toBe('open');
        expect(normalized.cta_target).toBe('asset:1');
        expect(normalized.group_key).toBe('g1');
    });

    it('maps absent optional scalars to null', () => {
        const issue: Issue = {
            domain: 'asset',
            code: 'MISSING_PRICE',
            severity: 'info',
            message_i18n_key: 'risk.dq.missing_prices',
        };
        const normalized = normalizeQualityIssue(issue);
        expect(normalized.count).toBeNull();
        expect(normalized.cta_action).toBeNull();
        expect(normalized.cta_target).toBeNull();
        expect(normalized.group_key).toBeNull();
    });
});

describe('formatRatio', () => {
    it('em-dash for null/undefined', () => {
        expect(formatRatio(null)).toBe('—');
        expect(formatRatio(undefined)).toBe('—');
    });

    it('two decimals for a number', () => {
        expect(formatRatio(1.2)).toBe('1.20');
        expect(formatRatio(-0.5)).toBe('-0.50');
    });

    it('formats zero (not treated as absent)', () => {
        expect(formatRatio(0)).toBe('0.00');
    });
});

describe('formatCurrencyAmount', () => {
    it('formats a finite scalar with the pinned locale', () => {
        expect(formatCurrencyAmount('1234.5', 'USD', 'en-US')).toBe('$1,234.50');
    });

    it('narrows an array to its first string before formatting', () => {
        expect(formatCurrencyAmount(['1234.5', '99'], 'USD', 'en-US')).toBe('$1,234.50');
    });

    it('em-dash when the value is null/undefined', () => {
        expect(formatCurrencyAmount(null, 'USD', 'en-US')).toBe('—');
        expect(formatCurrencyAmount(undefined, 'USD', 'en-US')).toBe('—');
    });

    it('em-dash when the array has no usable scalar', () => {
        expect(formatCurrencyAmount([null], 'USD', 'en-US')).toBe('—');
    });

    it('em-dash when the scalar is not a finite number', () => {
        expect(formatCurrencyAmount('not-a-number', 'USD', 'en-US')).toBe('—');
    });

    it('respects the currency argument', () => {
        expect(formatCurrencyAmount('1000', 'EUR', 'en-US')).toBe('€1,000.00');
    });

    describe('with global privacy on', () => {
        it('masks the digits of a formattable amount and keeps its currency', () => {
            // Control: the same call, one line earlier in time, with the flag
            // off. It is what makes the next assertion a substitution rather
            // than a function that has always returned `$•••`.
            expect(formatCurrencyAmount('1234.5', 'USD', 'en-US')).toBe('$1,234.50');

            setPrivacyEnabled(true);
            expect(formatCurrencyAmount('1234.5', 'USD', 'en-US')).toBe('$•••');
            expect(formatCurrencyAmount(['1234.5', '99'], 'USD', 'en-US')).toBe('$•••');
        });

        it('still says em-dash for an absent value', () => {
            setPrivacyEnabled(true);

            // Masking an absence would promote "there is no figure here" into
            // "there is a figure here and you may not see it" — a number the
            // portfolio does not have.
            expect(formatCurrencyAmount(null, 'USD', 'en-US')).toBe('—');
            expect(formatCurrencyAmount(undefined, 'USD', 'en-US')).toBe('—');
            expect(formatCurrencyAmount([null], 'USD', 'en-US')).toBe('—');
            expect(formatCurrencyAmount([], 'USD', 'en-US')).toBe('—');

            // Positive control for the flag: in this exact state a *present*
            // value comes back masked. Without it every line above would also
            // hold on a run where privacy never turned on, which is the one way
            // this test could pass while testing nothing.
            expect(formatCurrencyAmount('0', 'USD', 'en-US')).toBe('$•••');
        });

        it('still says em-dash for a value that is not a finite number', () => {
            setPrivacyEnabled(true);

            expect(formatCurrencyAmount('not-a-number', 'USD', 'en-US')).toBe('—');
            expect(formatCurrencyAmount('Infinity', 'USD', 'en-US')).toBe('—');
            // Control: a parseable neighbour of the same shape is masked, so the
            // two em-dashes above are the absence check and not a masked branch
            // that happens to look like one.
            expect(formatCurrencyAmount('12', 'USD', 'en-US')).toBe('$•••');
        });

        it('gives two very different magnitudes the identical placeholder', () => {
            // Control: unmasked they differ, and by length, and the digit check
            // below is able to see a digit when there is one.
            const small = formatCurrencyAmount('1000', 'USD', 'en-US');
            const large = formatCurrencyAmount('9999999', 'USD', 'en-US');
            expect(small).not.toBe(large);
            expect(small.length).not.toBe(large.length);
            expect(large).toMatch(/\d/);

            setPrivacyEnabled(true);
            const maskedSmall = formatCurrencyAmount('1000', 'USD', 'en-US');
            const maskedLarge = formatCurrencyAmount('9999999', 'USD', 'en-US');

            expect(maskedSmall).toBe(maskedLarge);
            expect(maskedSmall).toBe('$•••');
            expect(maskedSmall).not.toMatch(/\d/);
            // Width is the leak that survives an equality check on content in a
            // padded formatter, so it is asserted in its own right.
            expect(maskedSmall.length).toBe(maskedLarge.length);
        });

        it('keeps the sign of a loss, as the shared formatters do (D8)', () => {
            expect(formatCurrencyAmount('-1234.5', 'USD', 'en-US')).toBe('-$1,234.50');

            setPrivacyEnabled(true);
            // The sign stays outside the mask by decision D8 of the product
            // owner, as the shared currency formatters keep it (see
            // `maskable`). This formatter used to hide it, with no recorded
            // reason for departing from D8.
            expect(formatCurrencyAmount('-1234.5', 'USD', 'en-US')).toBe('-$•••');
            expect(formatCurrencyAmount('1234.5', 'USD', 'en-US')).toBe('$•••');
            expect(formatCurrencyAmount('-1234.5', 'USD', 'en-US')).not.toBe(formatCurrencyAmount('1234.5', 'USD', 'en-US'));
        });

        it('keeps the currency marker, like the shared currency formatter', () => {
            // Control: the currency is visible in the clear.
            expect(formatCurrencyAmount('1000', 'USD', 'en-US')).toContain('$');
            expect(formatCurrencyAmount('1000', 'EUR', 'en-US')).toContain('€');
            expect(formatCurrencyAmount('1000', 'USD', 'en-US')).toMatch(/\d/);

            setPrivacyEnabled(true);
            // Product owner, 2026-09-22: privacy hides the number, not the
            // currency. This formatter used to return the bare placeholder, on
            // the argument that the currency labels the column rather than the
            // cell; that argument was overruled, and it now keeps its currency
            // as formatCurrencyAmountPlain keeps `••• $ 🇺🇸 USD`. A marker that
            // is present proves nothing on its own — an unmasked string has it
            // too — so each is paired with the absence of the digits.
            const maskedUsd = formatCurrencyAmount('1000', 'USD', 'en-US');
            const maskedEur = formatCurrencyAmount('1000', 'EUR', 'en-US');
            expect(maskedUsd).not.toBe(maskedEur);
            expect(maskedUsd).toContain('$');
            expect(maskedEur).toContain('€');
            expect(maskedUsd).not.toMatch(/\d/);
            expect(maskedEur).not.toMatch(/\d/);
            expect(maskedEur).toBe('€•••');
        });

        it('comes back unmasked as soon as the flag goes off', () => {
            setPrivacyEnabled(true);
            expect(formatCurrencyAmount('1234.5', 'USD', 'en-US')).toBe('$•••');

            setPrivacyEnabled(false);
            // The formatter reads the flag per call: nothing is memoised, so a
            // toggle is visible on the next render without an invalidation.
            expect(formatCurrencyAmount('1234.5', 'USD', 'en-US')).toBe('$1,234.50');
        });
    });

    /**
     * A code Intl rejects, stored before E-18 (MF-SEC9b). `Currency.validate_code`
     * used to accept a name or a numeric code and save it; E-18 made the write
     * schemas strict, but reads stay tolerant, so an install from before 1.3 can
     * still hand this formatter `978`, `EURO` or `US DOLLAR`. `Intl.NumberFormat`
     * throws a RangeError for any code that is not three ASCII letters, and this
     * is the only currency-style `Intl` site without a fallback — the AI Export
     * renderer, the PAC planner and the lot comparison axis all catch it — so one
     * stored code takes the whole risk view down.
     *
     * The fallback pinned here: the amount written in the locale with exactly two
     * fraction digits, one space, then the code exactly as given. Under privacy
     * the number goes through `maskFormattedNumber`: the digits become the
     * placeholder and the sign stays outside it (D8). Absence keeps its em-dash.
     */
    describe('with a code Intl rejects (stored before E-18)', () => {
        /** Codes a pre-E-18 install may hold: a numeric code, a name, a name with a space. */
        const LEGACY_CODES = ['978', 'EURO', 'US DOLLAR'] as const;

        /**
         * Spellings no legacy write stored — `validate_code` has upper-cased and
         * stripped since before E-18 — here only to pin "as given": every legacy
         * code above is already upper-case and trimmed, so a fallback that
         * normalised the code would pass them all.
         */
        const UNNORMALISED_CODES = ['euro', ' EURO '] as const;

        it('precondition: this runtime rejects every one of these codes', () => {
            // Verified rather than assumed. If a future ICU accepted one of them,
            // the cases below would run the Intl path instead of the fallback;
            // this is the line that says so.
            for (const currency of [...LEGACY_CODES, ...UNNORMALISED_CODES]) {
                expect(() => new Intl.NumberFormat('en-US', {style: 'currency', currency}), `precondition: Intl rejects ${JSON.stringify(currency)}, so the fallback is the exit under test`).toThrow(RangeError);
            }
        });

        it('falls back to the amount in the locale with two decimals, one space, then the code', () => {
            expect(formatCurrencyAmount('1234.5', '978', 'en-US')).toBe('1,234.50 978');
        });

        it('keeps the sign of a loss with the amount, before the code', () => {
            expect(formatCurrencyAmount('-0.5', 'EURO', 'en-US')).toBe('-0.50 EURO');
        });

        it('narrows an array to its first string, as on the Intl path', () => {
            expect(formatCurrencyAmount(['1234.5', '99'], 'US DOLLAR', 'en-US')).toBe('1,234.50 US DOLLAR');
        });

        it('writes the amount in the locale it is given', () => {
            // Control: this runtime has the de-DE separators, so the line below
            // is about the formatter and not about missing locale data.
            expect((1234.5).toLocaleString('de-DE', {minimumFractionDigits: 2, maximumFractionDigits: 2}), 'control: de-DE groups with a dot and decimals with a comma').toBe('1.234,50');

            expect(formatCurrencyAmount('1234.5', '978', 'de-DE')).toBe('1.234,50 978');
        });

        it('writes the code exactly as given: neither upper-cased nor trimmed', () => {
            const [lower, padded] = UNNORMALISED_CODES;
            expect(formatCurrencyAmount('1234.5', lower, 'en-US')).toBe(`1,234.50 ${lower}`);
            expect(formatCurrencyAmount('1234.5', padded, 'en-US')).toBe(`1,234.50 ${padded}`);
        });

        it('em-dash for an absent or non-finite value, without throwing', () => {
            // Green before the fix: absence returns before Intl is reached. Pinned
            // so the fallback cannot change that — formatting before these checks
            // would print a figure the portfolio does not have (`NaN 978`, or
            // `0.00 978` for a null).
            expect(formatCurrencyAmount(null, '978', 'en-US')).toBe('—');
            expect(formatCurrencyAmount(undefined, '978', 'en-US')).toBe('—');
            expect(formatCurrencyAmount([null], '978', 'en-US')).toBe('—');
            expect(formatCurrencyAmount('not-a-number', '978', 'en-US')).toBe('—');
        });

        it('control: a well-formed but unassigned code (XYZ) still goes through Intl', () => {
            // Three ASCII letters are well-formed whether or not ISO assigns them,
            // so Intl accepts XYZ and keeps writing it: the fallback is for codes
            // Intl rejects, not for codes it does not know. The expected string is
            // Intl's own, computed here, so its spacing is ICU's and never typed.
            const intl = new Intl.NumberFormat('en-US', {style: 'currency', currency: 'XYZ', maximumFractionDigits: 2}).format(1234.5);
            expect(intl, 'control: Intl writes XYZ otherwise than the fallback would').not.toBe('1,234.50 XYZ');

            expect(formatCurrencyAmount('1234.5', 'XYZ', 'en-US')).toBe(intl);
        });

        describe('with global privacy on', () => {
            it('masks the number and keeps the code', () => {
                // Control: the same call with the flag off, so the masked line is
                // a substitution rather than a function that has always returned
                // the placeholder.
                expect(formatCurrencyAmount('1234.5', '978', 'en-US')).toBe('1,234.50 978');

                setPrivacyEnabled(true);
                expect(formatCurrencyAmount('1234.5', '978', 'en-US')).toBe(`${PRIVACY_PLACEHOLDER} 978`);
                // This code is digits, so the usual "no digit left" check cannot
                // apply; the magnitude is checked instead — a far larger amount
                // gives the identical string.
                expect(formatCurrencyAmount('9999999', '978', 'en-US')).toBe(`${PRIVACY_PLACEHOLDER} 978`);
            });

            it('keeps the sign of a loss outside the mask (D8)', () => {
                // Control: the loss in the clear.
                expect(formatCurrencyAmount('-1234.5', 'EURO', 'en-US')).toBe('-1,234.50 EURO');

                setPrivacyEnabled(true);
                expect(formatCurrencyAmount('-1234.5', 'EURO', 'en-US')).toBe(`-${PRIVACY_PLACEHOLDER} EURO`);
            });

            it('still says em-dash for an absent value', () => {
                setPrivacyEnabled(true);

                expect(formatCurrencyAmount(null, '978', 'en-US')).toBe('—');
                expect(formatCurrencyAmount(undefined, '978', 'en-US')).toBe('—');
                expect(formatCurrencyAmount([null], '978', 'en-US')).toBe('—');
                expect(formatCurrencyAmount('not-a-number', '978', 'en-US')).toBe('—');

                // Positive control for the flag, through a code Intl accepts so it
                // holds before the fix: in this exact state a present value is masked.
                expect(formatCurrencyAmount('0', 'USD', 'en-US')).toBe(`$${PRIVACY_PLACEHOLDER}`);
            });
        });
    });
});

describe('formatCurrencyAmount — without a locale, the interface language (M-18)', () => {
    /** A gain above a thousand and a loss: the grouping, the decimal separator and the place of the sign. */
    const AMOUNTS = ['12345.5', '-1234.5'] as const;

    /** Each amount as Intl writes it in `locale`, with the formatter's options. */
    function intlAmounts(locale: string, currency: string): string[] {
        const format = new Intl.NumberFormat(locale, {style: 'currency', currency, maximumFractionDigits: 2});
        return AMOUNTS.map((value) => format.format(Number(value)));
    }

    /** `value` as JSON with its no-break spaces spelled out, so a message tells U+00A0 and U+202F from a space. */
    function spelled(value: unknown): string {
        return JSON.stringify(value).replace(/[\u00a0\u202f]/g, (space) => `\\u${space.charCodeAt(0).toString(16).padStart(4, '0')}`);
    }

    /** Change the UI language as LanguageSelector does; svelte-i18n settles before the next step. */
    async function uiLanguage(lang: 'en' | 'it'): Promise<void> {
        currentLanguage.set(lang);
        await waitLocale(lang);
    }

    /** The UI in Italian on the pinned en-US browser: the interface locale is bare `it`. */
    async function italianUi(): Promise<void> {
        await uiLanguage('it');
        expect(uiLocale(), 'control: an Italian UI on an en-US browser is written bare it').toBe('it');
    }

    /** The two notations, and the premise that they differ amount by amount. */
    function notations(currency: string): {italian: string[]; american: string[]} {
        const italian = intlAmounts('it', currency);
        const american = intlAmounts('en-US', currency);
        italian.forEach((text, index) => expect(text, `control: Italian writes ${AMOUNTS[index]} ${currency} otherwise than en-US`).not.toBe(american[index]));
        return {italian, american};
    }

    afterEach(async () => {
        // The language is module-level state shared by every test of the file.
        await uiLanguage('en');
    });

    it('formatCurrencyAmount: an Italian UI reads Italian amounts without passing a locale; an explicit locale still wins', async () => {
        const {italian, american} = notations('EUR');
        expect(
            AMOUNTS.map((value) => formatCurrencyAmount(value, 'EUR')),
            'control: an English UI on an en-US browser writes en-US',
        ).toEqual(american);

        await italianUi();
        expect(
            AMOUNTS.map((value) => formatCurrencyAmount(value, 'EUR', 'en-US')),
            'an explicit locale still wins',
        ).toEqual(american);

        expect(
            AMOUNTS.map((value) => formatCurrencyAmount(value, 'EUR')),
            `without a locale, an Italian UI must read Italian amounts: ${spelled(italian)}`,
        ).toEqual(italian);
    });
});

describe('addDays', () => {
    it('shifts a valid ISO date forward', () => {
        expect(addDays('2024-01-01', 5)).toBe('2024-01-06');
    });

    it('shifts backward with negative days', () => {
        expect(addDays('2024-01-06', -5)).toBe('2024-01-01');
    });

    it('crosses a month boundary', () => {
        expect(addDays('2024-01-31', 1)).toBe('2024-02-01');
    });

    it('crosses a year boundary', () => {
        expect(addDays('2023-12-31', 1)).toBe('2024-01-01');
    });

    it('respects the UTC leap day', () => {
        expect(addDays('2024-02-28', 1)).toBe('2024-02-29');
    });

    it('degrades to a stable day-N label for an unparseable base date', () => {
        expect(addDays('not-a-date', 4)).toBe('day-4');
    });
});

describe('buildBaseAnalytics', () => {
    /** A context whose capability predicate allows exactly `allowed`. */
    function ctx(allowed: string[], appliedRiskFreePercent = 2): BaseAnalyticsContext {
        const set = new Set(allowed);
        return {appliedRiskFreePercent, hasCapability: (code) => set.has(code)};
    }

    it('historical: requests KPI, correlation and VaR when all are advertised', () => {
        const analytics = buildBaseAnalytics('historical', ctx(['historical_kpi', 'correlation', 'historical_var']));
        expect(analytics.map((a) => a.analytic_code)).toEqual(['historical_kpi', 'correlation', 'historical_var']);
        expect(analytics.map((a) => a.instance_id)).toEqual(['base-historical-historical_kpi', 'base-historical-correlation', 'base-historical-historical_var']);
    });

    it('historical: omits the drawdown summary unless the call site opts in, even when advertised', () => {
        // The guard that keeps the parked Asset Detail surface off the wire.
        // If this ever defaults to on, Asset Detail starts requesting an analytic
        // nobody added to Asset Detail.
        const advertised = ['historical_kpi', 'correlation', 'historical_var', 'drawdown_summary'];
        expect(buildBaseAnalytics('historical', ctx(advertised)).map((a) => a.analytic_code)).not.toContain('drawdown_summary');
    });

    it('historical: appends the drawdown summary when the call site opts in', () => {
        const advertised = ['historical_kpi', 'correlation', 'historical_var', 'drawdown_summary'];
        const analytics = buildBaseAnalytics('historical', {...ctx(advertised), includeDrawdownSummary: true});
        expect(analytics.map((a) => a.analytic_code)).toEqual(['historical_kpi', 'correlation', 'historical_var', 'drawdown_summary']);
    });

    it('historical: opting in cannot conjure a capability the catalog withholds', () => {
        // `drawdown_summary` does not accept an asset set; an opt-in must not
        // turn that into a request the backend will reject.
        const analytics = buildBaseAnalytics('historical', {...ctx(['historical_kpi']), includeDrawdownSummary: true});
        expect(analytics.map((a) => a.analytic_code)).toEqual(['historical_kpi']);
    });

    it('historical: seeds KPI with the applied risk-free rate as a fraction, and the same threshold (RN-21, Q9 bis)', () => {
        const analytics = buildBaseAnalytics('historical', ctx(['historical_kpi'], 2));
        expect(analytics[0].parameters).toEqual({risk_free_annual_rate: 0.02, target_annual_return: 0.02});
    });

    it('historical: VaR carries a 1-day 95% window', () => {
        const analytics = buildBaseAnalytics('historical', ctx(['historical_var']));
        expect(analytics[0].parameters).toEqual({confidence_level: 0.95, horizon_days: 1});
    });

    // The bad month is a calendar month: the backend turns calendar days into the observations the
    // series holds (21 for a weekday series, 30 for one quoted every day — developer's decision of
    // 30/09/2026), so the request says 30, not the 21 trading days it used to assume.
    it('historical: the monthly VaR asks for a calendar month, 30 days, beside the 1-day one', () => {
        const analytics = buildBaseAnalytics('historical', {...ctx(['historical_var']), includeMonthlyVar: true});
        expect(MONTHLY_VAR_HORIZON_DAYS).toBe(30);
        expect(analytics.map((a) => [a.instance_id, a.parameters])).toEqual([
            [DAILY_VAR_INSTANCE, {confidence_level: 0.95, horizon_days: 1}],
            [MONTHLY_VAR_INSTANCE, {confidence_level: 0.95, horizon_days: 30}],
        ]);
    });

    it('asset set: the monthly per-asset VaR asks for the same calendar month', () => {
        const analytics = buildBaseAnalytics('historical', {...ctx(['asset_set_var']), includeAssetSetLevels: true});
        expect(analytics.map((a) => [a.instance_id, a.parameters])).toEqual([
            [ASSET_SET_DAILY_VAR_INSTANCE, {confidence_level: 0.95, horizon_days: 1}],
            [ASSET_SET_MONTHLY_VAR_INSTANCE, {confidence_level: 0.95, horizon_days: 30}],
        ]);
    });

    it('historical: omits any capability the catalog does not advertise', () => {
        const analytics = buildBaseAnalytics('historical', ctx(['correlation']));
        expect(analytics.map((a) => a.analytic_code)).toEqual(['correlation']);
    });

    it('historical: empty when nothing is advertised', () => {
        expect(buildBaseAnalytics('historical', ctx([]))).toEqual([]);
    });

    it('current_composition: requests risk_contribution when advertised', () => {
        const analytics = buildBaseAnalytics('current_composition', ctx(['risk_contribution']));
        expect(analytics.map((a) => a.analytic_code)).toEqual(['risk_contribution']);
        expect(analytics[0].instance_id).toBe('base-current_composition-risk_contribution');
    });

    it('current_composition: never requests the historical analytics', () => {
        // even if the historical capabilities are advertised, this mode ignores them
        const analytics = buildBaseAnalytics('current_composition', ctx(['historical_kpi', 'correlation', 'historical_var']));
        expect(analytics).toEqual([]);
    });

    it('current_composition: empty when risk_contribution is not advertised', () => {
        expect(buildBaseAnalytics('current_composition', ctx([]))).toEqual([]);
    });

    // k6 (06/10): each risk/return point publishes its own Sharpe and Sortino, so the scatter is charged
    // exactly what the KPI beside it is charged — the same perimeter, the same rate, the same target.
    // RN-25: the asset's rates scenario rides in the current-composition wave, every step at once, so the page knows
    // from one answer whether to offer the tool and switches between the steps without asking again.
    it('current_composition: the rates scenario asks its six steps, up and down, only when opted in and advertised', () => {
        const asked = buildBaseAnalytics('current_composition', {...ctx(['risk_contribution', 'rate_shock']), includeRateShock: true});
        const rates = asked.find((analytic) => analytic.analytic_code === 'rate_shock');
        expect(rates?.parameters).toEqual({yield_changes: [0.005, 0.01, 0.02, -0.005, -0.01, -0.02]});
        expect(rates?.instance_id).toBe('base-current_composition-rate_shock');

        expect(
            buildBaseAnalytics('current_composition', ctx(['risk_contribution', 'rate_shock'])).some((analytic) => analytic.analytic_code === 'rate_shock'),
            'not opted in',
        ).toBe(false);
        expect(
            buildBaseAnalytics('current_composition', {...ctx(['risk_contribution']), includeRateShock: true}).some((analytic) => analytic.analytic_code === 'rate_shock'),
            'not advertised for the scope',
        ).toBe(false);
        expect(
            buildBaseAnalytics('historical', {...ctx(['historical_kpi', 'rate_shock']), includeRateShock: true}).some((analytic) => analytic.analytic_code === 'rate_shock'),
            'never in the historical wave',
        ).toBe(false);
    });

    it('asks the risk/return pair in both waves, charged what the historical KPI is, and the KPI in the historical one only', () => {
        // Today's holdings are read from the current composition, the portfolio's own dot and row from its real series
        // (release 1.5, Trajectory). Its Sortino and Sharpe are the historical KPI's, and the rate and the target stay one
        // reader's setting across the three answers.
        const context = {...ctx(['risk_contribution', 'historical_kpi', 'asset_risk_return'], 3.5), includeRiskReturn: true};
        const current = buildBaseAnalytics('current_composition', context);
        const historical = buildBaseAnalytics('historical', context);
        expect(current.map((a) => a.analytic_code)).toEqual(['risk_contribution', 'asset_risk_return']);
        const kpi = historical.find((a) => a.analytic_code === 'historical_kpi');
        expect(kpi?.parameters, 'premise: the KPI is charged 3.5% as a fraction').toEqual({risk_free_annual_rate: 0.035, target_annual_return: 0.035});
        const pairs = [current, historical].map((wave) => wave.find((a) => a.analytic_code === 'asset_risk_return'));
        expect(pairs.map((pair) => pair?.instance_id)).toEqual(['base-current_composition-asset_risk_return', 'base-historical-asset_risk_return']);
        for (const pair of pairs) expect(JSON.stringify(pair?.parameters), 'the pair carries other parameters than the KPI').toBe(JSON.stringify(kpi?.parameters));
    });

    it('asks no risk/return pair when the surface draws none', () => {
        const context = ctx(['risk_contribution', 'historical_kpi', 'asset_risk_return']);
        for (const mode of ['current_composition', 'historical'] as const) expect(buildBaseAnalytics(mode, context).map((a) => a.analytic_code)).not.toContain('asset_risk_return');
    });

    it('passes the mode through to the capability predicate', () => {
        const seen: Array<[string, string]> = [];
        buildBaseAnalytics('historical', {
            appliedRiskFreePercent: 0,
            hasCapability: (code, mode) => {
                seen.push([code, mode]);
                return false;
            },
        });
        expect(seen).toEqual([
            ['historical_kpi', 'historical'],
            ['correlation', 'historical'],
            ['historical_var', 'historical'],
        ]);
    });

    // ------------------------------------------------------------------
    // The asset-set wave, split per level (the developer's decision, 2026-10-02).
    //
    // L1° — «How much did each of these hurt?» — is measured WITHOUT the benchmark; only L3° —
    // «What did each of these pay for its risk?» — asks with it. The backend prepares one joint
    // window per request, with the benchmark inside whenever the request asks for it, so a
    // benchmark sharing L1°'s request decided L1°'s window: one with stale prices turned L1°
    // «Partial» for a reason L1° never asks about. Hence two additive flags, one request each:
    //   - `includeAssetSetLossLevels`: the per-asset VaR over a day and over a calendar month, then
    //     the drawdown — never the comparison, whatever benchmark is set;
    //   - `includeAssetSetPaidLevels`: the per-asset KPI and risk/return, then the comparison
    //     against the benchmark when there is one.
    // `includeAssetSetLevels` stays their union, byte for byte what it returns today.
    //
    // Written red first: today neither flag does anything, so every case that needs one to ask
    // goes red on the analytics it misses. The pins of the union are green today and must stay so.
    // ------------------------------------------------------------------
    describe('the asset-set wave, split per level', () => {
        /** The whole per-asset family is advertised, so every absence below is the flags' doing, never the catalogue's. */
        const ASSET_SET_CODES = ['asset_set_kpi', 'asset_set_var', 'asset_set_drawdown', 'asset_set_risk_return', 'asset_set_comparison'];
        /** Invented, and unlike any other number an analytic carries — a horizon, a confidence, a rate. */
        const BENCHMARK = 47;

        /** Each analytic as the wire carries it: instance, code, parameters. */
        function wire(analytics: ReturnType<typeof buildBaseAnalytics>): unknown[] {
            return analytics.map((analytic) => [analytic.instance_id, analytic.analytic_code, analytic.parameters]);
        }

        // Written out, never derived from the constants that build them. The context charges a 2%
        // risk-free rate, so the KPI carries 0.02 — and so, since k6 (06/10), does the comparison: the
        // reference's own Sharpe and Sortino are charged the reader's rate and a zero target, as the KPI is.
        const KPI = ['base-historical-asset_set_kpi', 'asset_set_kpi', {risk_free_annual_rate: 0.02, target_annual_return: 0.02}];
        const BAD_DAY = ['base-historical-asset_set_var', 'asset_set_var', {confidence_level: 0.95, horizon_days: 1}];
        const BAD_MONTH = ['base-historical-asset_set_var-monthly', 'asset_set_var', {confidence_level: 0.95, horizon_days: 30}];
        const DRAWDOWN = ['base-historical-asset_set_drawdown', 'asset_set_drawdown', {}];
        /** RN-19: the KPI the «How did each one move?» table reads, on L1°'s calendar — its own instance, as the two VaRs are. */
        const MOVE_KPI = ['base-historical-asset_set_kpi-move', 'asset_set_kpi', {risk_free_annual_rate: 0.02, target_annual_return: 0.02}];
        // F-6: the risk/return takes the rate for its line, and the rate alone — a target is refused there (422).
        const RISK_RETURN = ['base-historical-asset_set_risk_return', 'asset_set_risk_return', {risk_free_annual_rate: 0.02}];
        const COMPARISON = ['base-historical-asset_set_comparison', 'asset_set_comparison', {comparison_asset_id: BENCHMARK, risk_free_annual_rate: 0.02, target_annual_return: 0.02}];

        /**
         * What the union returns with a benchmark of 47, copied from a run before the split and kept literal: the pin.
         * k6 (06/10) is its one deliberate change: the comparison also carries the rate and the target.
         */
        const UNION_TODAY = [
            ['base-historical-asset_set_kpi', 'asset_set_kpi', {risk_free_annual_rate: 0.02, target_annual_return: 0.02}],
            ['base-historical-asset_set_var', 'asset_set_var', {confidence_level: 0.95, horizon_days: 1}],
            ['base-historical-asset_set_var-monthly', 'asset_set_var', {confidence_level: 0.95, horizon_days: 30}],
            ['base-historical-asset_set_drawdown', 'asset_set_drawdown', {}],
            ['base-historical-asset_set_risk_return', 'asset_set_risk_return', {risk_free_annual_rate: 0.02}],
            ['base-historical-asset_set_comparison', 'asset_set_comparison', {comparison_asset_id: 47, risk_free_annual_rate: 0.02, target_annual_return: 0.02}],
        ];

        it.each<[string, number | null]>([
            ['without a benchmark', null],
            ['with a benchmark set', BENCHMARK],
        ])("L1° alone, %s: the bad day, the bad month, the drawdown and the move table's KPI — never the comparison", (_when, benchmark) => {
            const analytics = buildBaseAnalytics('historical', {...ctx(ASSET_SET_CODES), includeAssetSetLossLevels: true, assetSetBenchmarkId: benchmark});
            // RN-19: the KPI rides here too, under its own instance, so the move table reads one calendar — L1°'s — and a
            // benchmark chosen for L3° never moves it.
            expect(wire(analytics), "L1°'s request is not the loss family and the move table's KPI — the VaR over a day and over a calendar month, the drawdown, the KPI, and nothing of the benchmark").toEqual([BAD_DAY, BAD_MONTH, DRAWDOWN, MOVE_KPI]);
        });

        it('L3° alone, without a benchmark: the KPI and the risk/return, and no comparison', () => {
            const analytics = buildBaseAnalytics('historical', {...ctx(ASSET_SET_CODES), includeAssetSetPaidLevels: true});
            expect(wire(analytics), "L3°'s request without a benchmark is not the KPI and the risk/return alone").toEqual([KPI, RISK_RETURN]);
        });

        it('L3° alone, with a benchmark: the comparison against it closes the request', () => {
            const analytics = buildBaseAnalytics('historical', {...ctx(ASSET_SET_CODES), includeAssetSetPaidLevels: true, assetSetBenchmarkId: BENCHMARK});
            expect(wire(analytics), "L3°'s request does not end on the comparison against the benchmark, after its KPI and risk/return").toEqual([KPI, RISK_RETURN, COMPARISON]);
        });

        // k6 (06/10): the comparison publishes the reference's own Sharpe and Sortino, so it is charged what
        // the KPI beside it is charged — the reader's risk-free rate as a fraction, and a zero target.
        it('L3° with a benchmark: the comparison carries the benchmark, then the rate and the target of the KPI beside it', () => {
            const analytics = buildBaseAnalytics('historical', {...ctx(ASSET_SET_CODES, 3.5), includeAssetSetPaidLevels: true, assetSetBenchmarkId: BENCHMARK});
            const kpi = analytics.find((analytic) => analytic.analytic_code === 'asset_set_kpi');
            const comparison = analytics.find((analytic) => analytic.analytic_code === 'asset_set_comparison');
            expect(kpi?.parameters, 'premise: the KPI beside it is charged 3.5% as a fraction').toEqual({risk_free_annual_rate: 0.035, target_annual_return: 0.035});
            const expected = {comparison_asset_id: BENCHMARK, risk_free_annual_rate: 0.035, target_annual_return: 0.035};
            expect(comparison?.parameters, "the comparison is not charged the KPI's rate and target").toEqual(expected);
            expect(JSON.stringify(comparison?.parameters), 'the comparison carries the right parameters in other bytes: the benchmark first, then the two rates').toBe(JSON.stringify(expected));
        });

        it.each<[string, number | null]>([
            ['with a benchmark', BENCHMARK],
            ['without a benchmark', null],
        ])('the union, %s, is still what it is today — byte for byte', (_when, benchmark) => {
            const today = benchmark === null ? UNION_TODAY.filter(([, code]) => code !== 'asset_set_comparison') : UNION_TODAY;
            const analytics = buildBaseAnalytics('historical', {...ctx(ASSET_SET_CODES), includeAssetSetLevels: true, assetSetBenchmarkId: benchmark});
            expect(wire(analytics), 'the union moved: every caller of includeAssetSetLevels now sends a different request').toEqual(today);
            expect(JSON.stringify(wire(analytics)), 'the union asks the same analytics in different bytes: a parameter changed its key order, or gained a key').toBe(JSON.stringify(today));
        });

        it.each<[string, number | null]>([
            ['with a benchmark', BENCHMARK],
            ['without a benchmark', null],
        ])('both split flags, %s, ask exactly the union: the same analytics, in the same order, byte for byte', (_when, benchmark) => {
            const context = {...ctx(ASSET_SET_CODES), assetSetBenchmarkId: benchmark};
            const union = buildBaseAnalytics('historical', {...context, includeAssetSetLevels: true});
            const split = buildBaseAnalytics('historical', {...context, includeAssetSetLossLevels: true, includeAssetSetPaidLevels: true});
            expect(union.length, 'premise: the union asks the per-asset family').toBeGreaterThan(0);
            expect(wire(split), 'L1° and L3° together ask something other than the union: splitting the request would change what is measured').toEqual(wire(union));
            expect(JSON.stringify(split), 'L1° and L3° together ask the union in different bytes').toBe(JSON.stringify(union));
        });

        it('the union beside a split flag still asks each analytic once', () => {
            const context = {...ctx(ASSET_SET_CODES), includeAssetSetLevels: true, assetSetBenchmarkId: BENCHMARK};
            expect(wire(buildBaseAnalytics('historical', {...context, includeAssetSetLossLevels: true})), 'the union beside the loss flag asks an analytic twice, or drops one').toEqual(UNION_TODAY);
            expect(wire(buildBaseAnalytics('historical', {...context, includeAssetSetPaidLevels: true})), 'the union beside the paid flag asks an analytic twice, or drops one').toEqual(UNION_TODAY);
        });

        it('the split flags still go through the catalogue: a code it withholds is never requested', () => {
            // Only the VaR is advertised: no drawdown for L1°, whatever the flag asks.
            expect(wire(buildBaseAnalytics('historical', {...ctx(['asset_set_var']), includeAssetSetLossLevels: true})), 'the loss flag requested a code the catalogue withholds, or dropped one it offers').toEqual([BAD_DAY, BAD_MONTH]);
            // No comparison advertised: none for L3°, even with a benchmark set.
            const paid = buildBaseAnalytics('historical', {...ctx(['asset_set_kpi', 'asset_set_risk_return']), includeAssetSetPaidLevels: true, assetSetBenchmarkId: BENCHMARK});
            expect(wire(paid), 'the paid flag requested a code the catalogue withholds, or dropped one it offers').toEqual([KPI, RISK_RETURN]);
        });

        it('the split flags ask the capability predicate about every code they add, in historical mode', () => {
            const seen: Array<[string, string]> = [];
            const analytics = buildBaseAnalytics('historical', {
                appliedRiskFreePercent: 2,
                hasCapability: (code, mode) => {
                    seen.push([code, mode]);
                    return false;
                },
                includeAssetSetLossLevels: true,
                includeAssetSetPaidLevels: true,
                assetSetBenchmarkId: BENCHMARK,
            });
            expect(analytics, 'a code the catalogue refused was requested anyway').toEqual([]);
            // In any order: what matters is that none of them skips the predicate.
            expect(seen.filter(([code]) => code.startsWith('asset_set_')).sort(), 'a code of the split skipped the capability predicate, or was asked about in the wrong mode').toEqual([
                ['asset_set_comparison', 'historical'],
                ['asset_set_drawdown', 'historical'],
                ['asset_set_kpi', 'historical'],
                ['asset_set_risk_return', 'historical'],
                ['asset_set_var', 'historical'],
                ['asset_set_var', 'historical'],
            ]);
        });

        it('the split flags ask nothing in current_composition mode, like the union', () => {
            // Advertised in every mode, so only the mode branch can keep the family out.
            const context = {...ctx([...ASSET_SET_CODES, 'risk_contribution']), includeAssetSetLossLevels: true, includeAssetSetPaidLevels: true, assetSetBenchmarkId: BENCHMARK};
            expect(buildBaseAnalytics('historical', context), 'premise: in historical mode the same context asks the whole per-asset family').toHaveLength(6);
            expect(wire(buildBaseAnalytics('current_composition', context)), 'the per-asset family leaked into the current-composition wave').toEqual([['base-current_composition-risk_contribution', 'risk_contribution', {}]]);
        });
    });
});

// RN-17 (Q17 A1): the one place a risk level turns a fraction into money — on your position, or on the scope's worth.
describe('amountOnValue', () => {
    it('is the fraction times the value', () => {
        expect(amountOnValue(-0.125, 8000)).toBe(-1000);
        expect(amountOnValue(0, 8000)).toBe(0);
    });

    it('is no amount without a usable value or fraction: never a guess, never a zero', () => {
        for (const value of [null, undefined, 0, -100, Number.NaN, Number.POSITIVE_INFINITY]) expect(amountOnValue(-0.1, value), `value ${value}`).toBeNull();
        for (const fraction of [null, undefined, Number.NaN]) expect(amountOnValue(fraction, 8000), `fraction ${fraction}`).toBeNull();
    });
});

describe('formatCompactCurrencyAmount / compactCurrencyAmountCopy — an amount of a table (DF-8h-5)', () => {
    const mod = helpers as unknown as {
        formatCompactCurrencyAmount: (v: string | null | undefined, c: string, l?: string) => string;
        compactCurrencyAmountCopy: (v: string | null | undefined, c: string, l?: string) => string | null;
    };
    afterEach(() => setPrivacyEnabled(false));

    it('2 decimals, or the first 2 significant digits under a cent; the whole value to copy when digits were dropped', () => {
        expect(mod.formatCompactCurrencyAmount('-1600', 'EUR', 'en-US')).toBe('-€1,600.00');
        expect(mod.compactCurrencyAmountCopy('-1600', 'EUR', 'en-US')).toBeNull();
        expect(mod.formatCompactCurrencyAmount('0.0034567', 'EUR', 'en-US')).toBe('€0.0035');
        expect(mod.compactCurrencyAmountCopy('0.0034567', 'EUR', 'en-US')).toBe('€0.0034567');
        expect(mod.formatCompactCurrencyAmount('1234.5678', 'EUR', 'en-US')).toBe('€1,234.57');
        expect(mod.compactCurrencyAmountCopy('1234.5678', 'EUR', 'en-US')).toBe('€1,234.5678');
    });

    it('the currency’s own decimals: none for JPY, three for KWD, in both forms (FMT-1)', () => {
        const amount = (value: number, currency: string, digits: number) => new Intl.NumberFormat('en-US', {style: 'currency', currency, minimumFractionDigits: digits, maximumFractionDigits: digits}).format(value);
        expect(formatCurrencyAmount('1234.56', 'JPY', 'en-US')).toBe(amount(1235, 'JPY', 0));
        expect(formatCurrencyAmount('12.5', 'KWD', 'en-US')).toBe(amount(12.5, 'KWD', 3));
        expect(mod.formatCompactCurrencyAmount('1000', 'JPY', 'en-US')).toBe(amount(1000, 'JPY', 0));
        expect(mod.formatCompactCurrencyAmount('12.3456', 'KWD', 'en-US')).toBe(amount(12.346, 'KWD', 3));
        expect(mod.compactCurrencyAmountCopy('12.3456', 'KWD', 'en-US')).toBe(amount(12.3456, 'KWD', 4));
        expect(mod.formatCompactCurrencyAmount('1234.56', 'JPY', 'en-US')).toBe(amount(1235, 'JPY', 0));
        expect(mod.compactCurrencyAmountCopy('1234.56', 'JPY', 'en-US')).toBe(amount(1234.56, 'JPY', 2));
    });

    it('an absent value is «—» with no copy; under privacy the number is masked and nothing is copied', () => {
        expect(mod.formatCompactCurrencyAmount(null, 'EUR', 'en-US')).toBe('—');
        expect(mod.compactCurrencyAmountCopy(null, 'EUR', 'en-US')).toBeNull();
        setPrivacyEnabled(true);
        expect(mod.formatCompactCurrencyAmount('1234.5678', 'EUR', 'en-US')).not.toMatch(/\d/);
        expect(mod.compactCurrencyAmountCopy('1234.5678', 'EUR', 'en-US')).toBeNull();
    });
});
