/**
 * @vitest-environment node
 *
 * Branch-exhaustive unit tests for the pure helpers extracted from
 * UnifiedLotsTable.svelte. State derivation, quantity formatting, broker lookup,
 * and the footer aggregations are all pure functions of their input; the HTML
 * cell renderers stay in the component and are not exercised here.
 *
 * Numbers are formatted with an explicit `'en-US'` locale so assertions are
 * deterministic regardless of the machine running them.
 *
 * Three helpers are not pure: `formatLotQuantityMasked`, `lotQuantityHtml` and
 * `formatLotQuantityCellHtml` read the global privacy flag (decision D5′), so their blocks
 * reset it on both sides of each test — the store is module level, and a flag left on by
 * one test would mask the next one's clear-text controls.
 *
 * `sumCompleteOrNull` is the B3b footer total for columns whose cells can be
 * unknown (`null`: no FX rate). `sumNumeric` skips a hole. `sumCompleteOrNull`
 * answers `null` as soon as one cell is unknown, because a total with an unknown
 * part is itself unknown.
 *
 * `weightedAverageCompleteOrNull` applies the same rule to the two weighted-average
 * footers (opening price, open return). A row that takes part in the average (a
 * finite, non-zero weight) and has an unknown value makes the average unknown. A row
 * whose weight does not take part is still skipped, as in `weightedAverage`.
 *
 * Without a locale, the quantity formatters write in the interface language (M-18 CP2):
 * every figure follows the UI language through one source, `uiLocale()`. That is how
 * `UnifiedLotsTable.svelte`, which passes none, comes to write the reader's notation.
 * An explicit locale still wins. The browser is pinned to en-US before any import —
 * Node's follows the host's ICU locale — so an English UI is written en-US and an
 * Italian one bare `it` (an en-US browser lends no region to Italian). The language is
 * switched as LanguageSelector does and put back to English after each case; Italian
 * digits come from `Intl.NumberFormat` in this runtime, never typed.
 *
 * DF-8 (the developer, 15/12/2026) replaces the ten-decimal cap of C-97c-2. A table cell
 * is compact — `max(2, the decimals that give 2 significant digits)`, half-up on the
 * decimal text, trailing zeros trimmed to `minFraction` (0 for a quantity) — and its HTML
 * carries the whole value in `data-copy-text` when digits were dropped, never under
 * privacy. A detail (modal, tooltip, chart) writes every digit: a double through
 * `floatDecimalText` (≤15 significant digits, no exponent), a backend string whole.
 * Values that pass through a number stay within what a double holds; longer ones are
 * strings.
 */
import {afterAll, afterEach, beforeEach, describe, it, expect, vi} from 'vitest';

// The browser, pinned before any import: the interface locale takes its region from it.
vi.hoisted(() => {
    vi.stubGlobal('navigator', {language: 'en-US', languages: ['en-US']});
});

import {waitLocale} from 'svelte-i18n';
import {currentLanguage} from '$lib/stores/app/language';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {uiLocale} from '$lib/stores/app/uiLocale';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import {primaryState, secondaryStates, filterStates, lotQuantityText, formatLotQuantity, formatLotQuantityMasked, lotQuantityHtml, formatLotQuantityCellHtml, sameIdSet, sumNumeric, sumCompleteOrNull, weightedAverage, weightedAverageCompleteOrNull, ratioOrNull} from './unifiedLotsTableHelpers';

afterAll(() => {
    vi.unstubAllGlobals();
});

describe('primaryState', () => {
    it('prefers PARTIALLY_CLOSED over everything else (first if true)', () => {
        expect(primaryState(['OPEN', 'PARTIALLY_CLOSED', 'CLOSED'])).toBe('PARTIALLY_CLOSED');
    });

    it('returns OPEN when partially-closed is absent (first if false, second true)', () => {
        expect(primaryState(['OPEN', 'CLOSED'])).toBe('OPEN');
    });

    it('returns CLOSED when neither partial nor open is present (third if true)', () => {
        expect(primaryState(['CLOSED', 'DISTRIBUTED'])).toBe('CLOSED');
    });

    it('falls back to DEGRADED when none of the three are present (all ifs false)', () => {
        expect(primaryState(['IN_TRANSIT'])).toBe('DEGRADED');
        expect(primaryState([])).toBe('DEGRADED');
    });
});

describe('secondaryStates', () => {
    it('returns all three in fixed display order when present', () => {
        expect(secondaryStates(['DEGRADED', 'IN_TRANSIT', 'DISTRIBUTED'])).toEqual(['DISTRIBUTED', 'IN_TRANSIT', 'DEGRADED']);
    });

    it('returns only the present subset (mixed filter true/false)', () => {
        expect(secondaryStates(['OPEN', 'IN_TRANSIT'])).toEqual(['IN_TRANSIT']);
    });

    it('returns an empty list when none of the secondary states are present', () => {
        expect(secondaryStates(['OPEN', 'CLOSED'])).toEqual([]);
    });
});

describe('filterStates', () => {
    it('combines primary and secondary states without duplicates', () => {
        expect(filterStates(['OPEN', 'IN_TRANSIT'])).toEqual(['OPEN', 'IN_TRANSIT']);
    });

    it('deduplicates when DEGRADED is both the primary fallback and a secondary state', () => {
        // No PARTIALLY_CLOSED/OPEN/CLOSED ⇒ primary is DEGRADED; DEGRADED also secondary ⇒ Set collapses.
        expect(filterStates(['DEGRADED'])).toEqual(['DEGRADED']);
    });

    it('lists primary first, then secondaries in display order', () => {
        expect(filterStates(['PARTIALLY_CLOSED', 'DISTRIBUTED', 'IN_TRANSIT'])).toEqual(['PARTIALLY_CLOSED', 'DISTRIBUTED', 'IN_TRANSIT']);
    });
});

// ---------------------------------------------------------------------------
// DF-8h-1/4 — a lot quantity: compact in a table cell, every digit in a detail
// ---------------------------------------------------------------------------

describe('lotQuantityText — the decimal text a lot quantity stands for', () => {
    it('is null for an absent value', () => {
        expect(lotQuantityText(null)).toBeNull();
        expect(lotQuantityText(undefined)).toBeNull();
    });

    it('keeps a backend string as it is, trimmed: every digit, past what a double holds', () => {
        expect(lotQuantityText('0.123456789012345678')).toBe('0.123456789012345678');
        expect(lotQuantityText('  2.5 ')).toBe('2.5');
    });

    it('is null for a string that is no decimal', () => {
        expect(lotQuantityText('abc')).toBeNull();
    });

    it('writes a double without exponent and without float noise (floatDecimalText)', () => {
        expect(String(0.0000001), 'control: String() writes this double in exponent notation').toBe('1e-7');
        expect(lotQuantityText(0.0000001)).toBe('0.0000001');
        expect(String(0.1 + 0.2), 'control: the double carries noise past its 15th significant digit').not.toBe('0.3');
        expect(lotQuantityText(0.1 + 0.2)).toBe('0.3');
    });

    it('is null for a double that is not finite', () => {
        expect([NaN, Infinity, -Infinity].map((value) => lotQuantityText(value))).toEqual([null, null, null]);
    });
});

describe('formatLotQuantity — table (compact) and detail (every digit)', () => {
    /** The old form, a ten-decimal cap through Intl on the double: the controls below prove each case tells it apart. */
    const oldTenDecimals = (value: number) => new Intl.NumberFormat('en-US', {minimumFractionDigits: 0, maximumFractionDigits: 10}).format(value);

    it('renders an em dash for an absent value, in both modes', () => {
        expect(formatLotQuantity(null, 'table', {locale: 'en-US'})).toBe('—');
        expect(formatLotQuantity(null, 'detail', {locale: 'en-US'})).toBe('—');
        expect(formatLotQuantity(undefined, 'table', {locale: 'en-US'})).toBe('—');
    });

    it('1000.5 reads 1,000.5 in both modes: the compact form keeps 2 decimals for a number of 1 or more, trimmed to 0', () => {
        expect(formatLotQuantity(1000.5, 'table', {locale: 'en-US'})).toBe('1,000.5');
        expect(formatLotQuantity(1000.5, 'detail', {locale: 'en-US'})).toBe('1,000.5');
    });

    it('0.12345678912 reads 0.12 in a table and every digit in a detail, past the old tenth decimal', () => {
        expect(oldTenDecimals(0.12345678912), 'control: the old cap cut the eleventh decimal').toBe('0.1234567891');

        expect(formatLotQuantity(0.12345678912, 'table', {locale: 'en-US'})).toBe('0.12');
        expect(formatLotQuantity(0.12345678912, 'detail', {locale: 'en-US'})).toBe('0.12345678912');
    });

    it('0.0000001, a lot of 10 satoshis, reads 0.0000001 in both modes, never 1e-7', () => {
        expect(formatLotQuantity(0.0000001, 'table', {locale: 'en-US'})).toBe('0.0000001');
        expect(formatLotQuantity(0.0000001, 'detail', {locale: 'en-US'})).toBe('0.0000001');
    });

    it('the compact form rounds half-up on the decimal text, never through the double', () => {
        expect((1.005).toFixed(2), 'control: the double 1.005 rounds down through toFixed').toBe('1.00');
        expect(formatLotQuantity(1.005, 'table', {locale: 'en-US'})).toBe('1.01');
        expect(formatLotQuantity(1.005, 'detail', {locale: 'en-US'})).toBe('1.005');
    });

    it('the compact form of a number under 1 keeps 2 significant digits, its trailing zeros trimmed to 0', () => {
        expect(formatLotQuantity(0.0995, 'table', {locale: 'en-US'})).toBe('0.1');
        expect(formatLotQuantity(0.02600996, 'table', {locale: 'en-US'})).toBe('0.026');
    });

    it('minFraction pads the compact form: 10 reads 10.00 with minFraction 2', () => {
        expect(formatLotQuantity(10, 'table', {locale: 'en-US'})).toBe('10');
        expect(formatLotQuantity(10, 'table', {locale: 'en-US', minFraction: 2})).toBe('10.00');
    });

    it('a negative quantity keeps its sign: -2.5 reads -2.5', () => {
        expect(formatLotQuantity(-2.5, 'table', {locale: 'en-US'})).toBe('-2.5');
        expect(formatLotQuantity(-2.5, 'detail', {locale: 'en-US'})).toBe('-2.5');
    });

    it('a decimal string from the API keeps every digit in a detail, past what a double holds', () => {
        expect(String(Number('0.123456789012345678')), 'control: a double would lose its last digits').not.toBe('0.123456789012345678');

        expect(formatLotQuantity('0.123456789012345678', 'detail', {locale: 'en-US'})).toBe('0.123456789012345678');
        expect(formatLotQuantity('0.123456789012345678', 'table', {locale: 'en-US'})).toBe('0.12');
    });

    it('an explicit it locale writes 12345.123456 in Italian notation: 12.345,12 compact, 12.345,123456 in a detail', () => {
        expect(formatLotQuantity(12345.123456, 'table', {locale: 'it'})).toBe('12.345,12');
        expect(formatLotQuantity(12345.123456, 'detail', {locale: 'it'})).toBe('12.345,123456');
    });
});

describe('formatLotQuantityMasked', () => {
    // A lot quantity sits next to a price, and quantity × price rebuilds what the user owns: masked under privacy (D5′).
    beforeEach(() => setPrivacyEnabled(false));
    afterEach(() => setPrivacyEnabled(false));

    it('formats exactly like formatLotQuantity while privacy is off, in both modes', () => {
        for (const mode of ['table', 'detail'] as const) {
            expect(formatLotQuantityMasked(0.12345678912, mode, {locale: 'en-US'}), mode).toBe(formatLotQuantity(0.12345678912, mode, {locale: 'en-US'}));
            expect(formatLotQuantityMasked(-2.5, mode, {locale: 'en-US'}), mode).toBe('-2.5');
        }
    });

    it('masks a present quantity under privacy, keeping the sign of a short one', () => {
        setPrivacyEnabled(true);

        expect(formatLotQuantityMasked(1000.5, 'table', {locale: 'en-US'})).toBe('•••');
        expect(formatLotQuantityMasked(-2.5, 'table', {locale: 'en-US'})).toBe('-•••');
        expect(formatLotQuantityMasked('0.123456789012345678', 'detail', {locale: 'en-US'}), 'a detail hides every digit too').toBe('•••');
    });

    it('keeps the em dash for an absent quantity in both states', () => {
        expect(formatLotQuantityMasked(null, 'detail', {locale: 'en-US'})).toBe('—');

        setPrivacyEnabled(true);
        // Masking an absence would claim a quantity the lot does not have.
        expect(formatLotQuantityMasked(null, 'detail', {locale: 'en-US'})).toBe('—');
        // Positive control: in this exact state a present quantity is masked, so
        // the em dash above is the absence check and not a flag that stayed off.
        expect(formatLotQuantityMasked(6, 'detail', {locale: 'en-US'})).toBe('•••');
    });
});

describe('lotQuantityHtml — a table cell’s quantity: compact, the whole value to copy', () => {
    beforeEach(() => setPrivacyEnabled(false));
    afterEach(() => setPrivacyEnabled(false));

    it('carries the whole value in data-copy-text when the compact form drops digits', () => {
        expect(lotQuantityHtml(0.12345678912, {locale: 'en-US'})).toBe('<span class="quantity" data-copy-text="0.12345678912">0.12</span>');
    });

    it('carries no copy text when the compact form is the whole value', () => {
        expect(lotQuantityHtml(10, {locale: 'en-US'})).toBe('<span class="quantity">10</span>');
        expect(lotQuantityHtml(2.5, {locale: 'en-US'})).toBe('<span class="quantity">2.5</span>');
    });

    it('keeps every digit of a backend string in the copy text', () => {
        expect(lotQuantityHtml('0.123456789012345678', {locale: 'en-US'})).toBe('<span class="quantity" data-copy-text="0.123456789012345678">0.12</span>');
    });

    it('keeps the sign of a short quantity, shown and copied', () => {
        expect(lotQuantityHtml(-0.12345678912, {locale: 'en-US'})).toBe('<span class="quantity" data-copy-text="-0.12345678912">-0.12</span>');
    });

    it('pads to minFraction', () => {
        expect(lotQuantityHtml(10, {locale: 'en-US', minFraction: 1})).toBe('<span class="quantity">10.0</span>');
    });

    it('is an em dash for an absent quantity', () => {
        expect(lotQuantityHtml(null, {locale: 'en-US'})).toBe('—');
    });

    it('under privacy shows the placeholder in the span and never carries the copy text, which would give the number away', () => {
        setPrivacyEnabled(true);

        const masked = lotQuantityHtml(0.12345678912, {locale: 'en-US'});
        expect(masked).toBe(`<span class="quantity">${PRIVACY_PLACEHOLDER}</span>`);
        expect(masked).not.toContain('data-copy-text');
        expect(/\d/.test(masked), 'no digit of the quantity').toBe(false);
        expect(lotQuantityHtml(-2.5, {locale: 'en-US'})).toBe(`<span class="quantity">-${PRIVACY_PLACEHOLDER}</span>`);
        expect(lotQuantityHtml(null, {locale: 'en-US'}), 'an absence is not masked').toBe('—');
    });
});

describe('formatLotQuantityCellHtml — the open-quantity cell', () => {
    // A partially closed lot keeps its reading key under privacy as the open share (Q8); percentages stay visible (D6).
    beforeEach(() => setPrivacyEnabled(false));
    afterEach(() => setPrivacyEnabled(false));

    it('a whole lot is its open quantity, through lotQuantityHtml', () => {
        expect(formatLotQuantityCellHtml(6, 10, false, {locale: 'en-US'})).toBe('<span class="quantity">6</span>');
        expect(formatLotQuantityCellHtml(0.12345678912, 10, false, {locale: 'en-US'})).toBe(lotQuantityHtml(0.12345678912, {locale: 'en-US'}));
        expect(formatLotQuantityCellHtml(null, 10, false, {locale: 'en-US'})).toBe('—');
    });

    it('a partially closed lot shows open / original, each number in its own span with its own copy text', () => {
        expect(formatLotQuantityCellHtml(6, 10, true, {locale: 'en-US'})).toBe('<span class="quantity">6</span> / <span class="quantity">10</span>');
        expect(formatLotQuantityCellHtml(0.12345678912, 0.98765432198, true, {locale: 'en-US'})).toBe('<span class="quantity" data-copy-text="0.12345678912">0.12</span> / <span class="quantity" data-copy-text="0.98765432198">0.99</span>');
    });

    it('passes minFraction to both numbers', () => {
        expect(formatLotQuantityCellHtml(12.5, 20, true, {locale: 'en-US', minFraction: 1})).toBe('<span class="quantity">12.5</span> / <span class="quantity">20.0</span>');
    });

    it('under privacy a partially closed lot shows the open share instead of the two quantities', () => {
        setPrivacyEnabled(true);

        expect(formatLotQuantityCellHtml(6, 10, true, {locale: 'en-US'})).toBe('••• (60%)');
    });

    it('under privacy falls back to the placeholder alone when there is no share to compute', () => {
        setPrivacyEnabled(true);

        expect(formatLotQuantityCellHtml(6, 0, true, {locale: 'en-US'})).toBe('•••');
        expect(formatLotQuantityCellHtml(6, null, true, {locale: 'en-US'})).toBe('•••');
        expect(formatLotQuantityCellHtml(null, 10, true, {locale: 'en-US'})).toBe('•••');
        // Positive control: same flag, and a lot with an original to divide by shows its share.
        expect(formatLotQuantityCellHtml(6, 10, true, {locale: 'en-US'})).toBe('••• (60%)');
    });

    it('under privacy a whole lot is the masked span, and an absent one the em dash', () => {
        setPrivacyEnabled(true);

        expect(formatLotQuantityCellHtml(6, 10, false, {locale: 'en-US'})).toBe(`<span class="quantity">${PRIVACY_PLACEHOLDER}</span>`);
        expect(formatLotQuantityCellHtml(-2.5, 10, false, {locale: 'en-US'})).toBe(`<span class="quantity">-${PRIVACY_PLACEHOLDER}</span>`);
        expect(formatLotQuantityCellHtml(null, 10, false, {locale: 'en-US'})).toBe('—');
    });

    it('never shows a quantity through the share: the only digits left are the percentage, and no copy text', () => {
        // Control: in the clear the partial cell carries both quantities and the copy text, so the absence checks below can see them.
        const clear = formatLotQuantityCellHtml(1234.5678, 5000, true, {locale: 'en-US'});
        expect(clear).toContain('1,234.57');
        expect(clear).toContain('data-copy-text="1,234.5678"');

        setPrivacyEnabled(true);
        const masked = formatLotQuantityCellHtml(1234.5678, 5000, true, {locale: 'en-US'});
        expect(masked).toBe('••• (25%)');
        // Exactly one digit group, and it is the share (24.69%, rounded), not a quantity.
        expect(masked.match(/\d+/g)).toEqual([String(Math.round((1234.5678 / 5000) * 100))]);
        expect(masked).not.toContain('data-copy-text');

        const third = formatLotQuantityCellHtml(1, 3, true, {locale: 'en-US'});
        expect(third).toBe('••• (33%)');
        expect(third.match(/\d+/g)).toEqual(['33']);
    });
});

describe('formatLotQuantity / formatLotQuantityMasked / formatLotQuantityCellHtml — without a locale, the interface language (M-18)', () => {
    /** A plain decimal text as Intl writes it in `locale`, with exactly its own fraction digits, handed over as a string. */
    function intlText(locale: string, text: string): string {
        const digits = (text.split('.')[1] ?? '').length;
        return new Intl.NumberFormat(locale, {minimumFractionDigits: digits, maximumFractionDigits: digits}).format(text as Intl.StringNumericLiteral);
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

    // The quantity is masked under privacy: every case here reads it in the clear.
    beforeEach(() => setPrivacyEnabled(false));
    afterEach(async () => {
        setPrivacyEnabled(false);
        // The language is module-level state shared by every test of the file.
        await uiLanguage('en');
    });

    // 1234.5 is grouped in en-US only (Italian groups from five digits), 12345.678 in both, and 0.123456 has a fraction.
    const quantities = [1234.5, 12345.678, 0.123456];
    const compactTexts = ['1234.5', '12345.68', '0.12'];
    const detailTexts = ['1234.5', '12345.678', '0.123456'];

    it('formatLotQuantity: an Italian UI reads Italian digits in both modes without passing a locale; an explicit locale still wins', async () => {
        compactTexts.forEach((text) => expect(intlText('it', text), `control: Italian writes ${text} otherwise than en-US`).not.toBe(intlText('en-US', text)));

        await italianUi();
        expect(
            quantities.map((value) => formatLotQuantity(value, 'table', {locale: 'en-US'})),
            'an explicit locale still wins',
        ).toEqual(compactTexts.map((text) => intlText('en-US', text)));

        expect(
            quantities.map((value) => formatLotQuantity(value, 'table')),
            'without a locale, an Italian UI must read Italian quantities (table)',
        ).toEqual(compactTexts.map((text) => intlText('it', text)));
        expect(
            quantities.map((value) => formatLotQuantity(value, 'detail')),
            'without a locale, an Italian UI must read Italian quantities (detail)',
        ).toEqual(detailTexts.map((text) => intlText('it', text)));
    });

    it('formatLotQuantityMasked: in the clear, the same Italian digits, the sign of a short quantity kept', async () => {
        await italianUi();
        expect(
            [1234.5, -2.5].map((value) => formatLotQuantityMasked(value, 'detail', {locale: 'en-US'})),
            'an explicit locale still wins',
        ).toEqual(['1,234.5', '-2.5']);

        expect(
            [1234.5, -2.5].map((value) => formatLotQuantityMasked(value, 'detail')),
            'without a locale, an Italian UI must read Italian quantities',
        ).toEqual([intlText('it', '1234.5'), `-${intlText('it', '2.5')}`]);
    });

    it('formatLotQuantityCellHtml: open / original for a partially closed lot, the open quantity for a whole one — in Italian digits', async () => {
        const span = (text: string) => `<span class="quantity">${text}</span>`;
        const cells = (opts?: {locale: string}) => ({partial: formatLotQuantityCellHtml(1234.5, 5000, true, opts), whole: formatLotQuantityCellHtml(1234.5, 5000, false, opts)});

        await italianUi();
        expect(cells({locale: 'en-US'}), 'an explicit locale still wins').toEqual({partial: `${span('1,234.5')} / ${span('5,000')}`, whole: span('1,234.5')});

        expect(cells(), 'without a locale, an Italian UI must read Italian quantities').toEqual({
            partial: `${span(intlText('it', '1234.5'))} / ${span(intlText('it', '5000'))}`,
            whole: span(intlText('it', '1234.5')),
        });
    });
});

describe('sameIdSet', () => {
    it('returns false when the lengths differ (length guard)', () => {
        expect(sameIdSet(['a', 'b'], ['a'])).toBe(false);
    });

    it('returns true for equal sets regardless of order (every true)', () => {
        expect(sameIdSet(['a', 'b', 'c'], ['c', 'a', 'b'])).toBe(true);
    });

    it('returns false for same length but differing members (every false)', () => {
        expect(sameIdSet(['a', 'b'], ['a', 'x'])).toBe(false);
    });

    it('treats two empty lists as equal', () => {
        expect(sameIdSet([], [])).toBe(true);
    });
});

interface Row {
    v: number | null;
    w: number | null;
}

describe('sumNumeric', () => {
    it('returns null for no rows (count 0 branch)', () => {
        expect(sumNumeric<Row>([], (r) => r.v)).toBeNull();
    });

    it('sums all finite values (count > 0 branch)', () => {
        expect(
            sumNumeric<Row>(
                [
                    {v: 1, w: 0},
                    {v: 2, w: 0},
                    {v: 3, w: 0},
                ],
                (r) => r.v,
            ),
        ).toBe(6);
    });

    it('skips null cells (value == null branch)', () => {
        expect(
            sumNumeric<Row>(
                [
                    {v: 5, w: 0},
                    {v: null, w: 0},
                    {v: 5, w: 0},
                ],
                (r) => r.v,
            ),
        ).toBe(10);
    });

    it('skips non-finite cells (NaN / Infinity → !isFinite branch)', () => {
        expect(
            sumNumeric<Row>(
                [
                    {v: NaN, w: 0},
                    {v: Infinity, w: 0},
                    {v: 7, w: 0},
                ],
                (r) => r.v,
            ),
        ).toBe(7);
    });

    it('returns null when every cell is skipped', () => {
        expect(
            sumNumeric<Row>(
                [
                    {v: null, w: 0},
                    {v: NaN, w: 0},
                ],
                (r) => r.v,
            ),
        ).toBeNull();
    });
});

describe('sumCompleteOrNull', () => {
    // A footer total over cells that can be unknown (no FX rate): with an unknown part the total is unknown, shown as «—».
    const column = (...values: Array<number | null>): Row[] => values.map((v) => ({v, w: 0}));

    it('sums the column when every value is known', () => {
        expect(sumCompleteOrNull(column(1, 2, 3), (r) => r.v)).toBe(6);
        expect(sumCompleteOrNull(column(5, -2.5), (r) => r.v)).toBe(2.5);
    });

    it('treats zero as a known value', () => {
        expect(sumCompleteOrNull(column(0, 0), (r) => r.v)).toBe(0);
        expect(sumCompleteOrNull(column(-0, 4), (r) => r.v)).toBe(4);
    });

    it('is null as soon as one value is unknown, wherever it sits', () => {
        // Control: the same column without the hole has a total.
        expect(sumCompleteOrNull(column(5, 5), (r) => r.v)).toBe(10);

        expect(sumCompleteOrNull(column(null, 5, 5), (r) => r.v)).toBeNull();
        expect(sumCompleteOrNull(column(5, null, 5), (r) => r.v)).toBeNull();
        expect(sumCompleteOrNull(column(5, 5, null), (r) => r.v)).toBeNull();
        expect(sumCompleteOrNull(column(null, null), (r) => r.v)).toBeNull();
    });

    it('is null when a value is not finite (NaN / ±Infinity)', () => {
        // Control: a finite column.
        expect(sumCompleteOrNull(column(7, 1), (r) => r.v)).toBe(8);

        expect(sumCompleteOrNull(column(7, NaN), (r) => r.v)).toBeNull();
        expect(sumCompleteOrNull(column(Infinity, 7), (r) => r.v)).toBeNull();
        expect(sumCompleteOrNull(column(7, -Infinity), (r) => r.v)).toBeNull();
    });

    it('is null for no rows: there is no total to show', () => {
        expect(sumCompleteOrNull<Row>([], (r) => r.v)).toBeNull();
    });

    it('answers null on the column where sumNumeric would show the known part as the total', () => {
        const rows = column(5, null, 5);
        expect(sumNumeric(rows, (r) => r.v)).toBe(10);
        expect(sumCompleteOrNull(rows, (r) => r.v)).toBeNull();
    });
});

describe('weightedAverage', () => {
    it('weights values by the second column', () => {
        // (10*1 + 20*3) / (1+3) = 70/4 = 17.5
        expect(
            weightedAverage<Row>(
                [
                    {v: 10, w: 1},
                    {v: 20, w: 3},
                ],
                (r) => r.v,
                (r) => r.w,
            ),
        ).toBe(17.5);
    });

    it('skips a row whose value is null', () => {
        expect(
            weightedAverage<Row>(
                [
                    {v: null, w: 5},
                    {v: 8, w: 2},
                ],
                (r) => r.v,
                (r) => r.w,
            ),
        ).toBe(8);
    });

    it('skips a row whose weight is null', () => {
        expect(
            weightedAverage<Row>(
                [
                    {v: 8, w: null},
                    {v: 4, w: 2},
                ],
                (r) => r.v,
                (r) => r.w,
            ),
        ).toBe(4);
    });

    it('skips a row whose value is non-finite', () => {
        expect(
            weightedAverage<Row>(
                [
                    {v: Infinity, w: 5},
                    {v: 6, w: 2},
                ],
                (r) => r.v,
                (r) => r.w,
            ),
        ).toBe(6);
    });

    it('skips a row whose weight is non-finite', () => {
        expect(
            weightedAverage<Row>(
                [
                    {v: 6, w: NaN},
                    {v: 9, w: 2},
                ],
                (r) => r.v,
                (r) => r.w,
            ),
        ).toBe(9);
    });

    it('skips a row whose weight is exactly zero (weight === 0 branch)', () => {
        expect(
            weightedAverage<Row>(
                [
                    {v: 100, w: 0},
                    {v: 9, w: 2},
                ],
                (r) => r.v,
                (r) => r.w,
            ),
        ).toBe(9);
    });

    it('uses the absolute value of a negative weight', () => {
        // (10*|−2| + 20*|−2|)/(2+2) = 60/4 = 15
        expect(
            weightedAverage<Row>(
                [
                    {v: 10, w: -2},
                    {v: 20, w: -2},
                ],
                (r) => r.v,
                (r) => r.w,
            ),
        ).toBe(15);
    });

    it('returns null when the total weight is zero (denominator > 0 false branch)', () => {
        expect(
            weightedAverage<Row>(
                [{v: 100, w: 0}],
                (r) => r.v,
                (r) => r.w,
            ),
        ).toBeNull();
        expect(
            weightedAverage<Row>(
                [],
                (r) => r.v,
                (r) => r.w,
            ),
        ).toBeNull();
    });
});

describe('weightedAverageCompleteOrNull', () => {
    // The opening-price and open-return footers: an average that silently drops a weighted row would read as complete.
    const weighted = (...cells: Array<[number | null, number | null]>): Row[] => cells.map(([v, w]) => ({v, w}));
    const average = (rows: readonly Row[]): number | null =>
        weightedAverageCompleteOrNull(
            rows,
            (r) => r.v,
            (r) => r.w,
        );
    const today = (rows: readonly Row[]): number | null =>
        weightedAverage(
            rows,
            (r) => r.v,
            (r) => r.w,
        );

    it('averages by absolute weight like weightedAverage, a negative weight included', () => {
        // Control: today's helper on the mixed-sign column. Signed weights would give (−10 + 90) / 2 = 40.
        expect(today(weighted([10, -1], [30, 3]))).toBe(25);

        expect(average(weighted([10, 1], [20, 3]))).toBe(17.5); // (10·1 + 20·3) / 4
        expect(average(weighted([10, -2], [20, -2]))).toBe(15); // (10·2 + 20·2) / 4
        expect(average(weighted([10, -1], [30, 3]))).toBe(25); // (10·1 + 30·3) / 4
    });

    it('skips a known row whose weight does not take part (zero, null, non-finite), like weightedAverage', () => {
        const column = weighted([10, 1], [100, 0], [50, null], [70, NaN], [90, Infinity], [20, 3]);
        // Control: today's helper averages the two weighted rows only.
        expect(today(column)).toBe(17.5);

        expect(average(column)).toBe(17.5);
    });

    it('is null as soon as a row with a usable weight has an unknown value, wherever it sits', () => {
        // Control: today's helper drops the weighted row and answers with the other one, as if complete.
        expect(today(weighted([null, 5], [8, 2]))).toBe(8);

        expect(average(weighted([null, 5], [8, 2]))).toBeNull();
        expect(average(weighted([8, 2], [null, 5]))).toBeNull();
        expect(average(weighted([8, 2], [null, 5], [4, 2]))).toBeNull();
        // A negative weight is a usable weight too: it counts by its absolute value.
        expect(average(weighted([null, -5], [8, 2]))).toBeNull();
    });

    it('still skips an unknown value on a row whose weight does not take part, so the result stays known', () => {
        expect(average(weighted([null, 0], [9, 2]))).toBe(9);
        expect(average(weighted([null, -0], [9, 2]))).toBe(9);
        expect(average(weighted([null, null], [9, 2]))).toBe(9);
        expect(average(weighted([null, NaN], [9, 2]))).toBe(9);
        expect(average(weighted([null, Infinity], [9, 2]))).toBe(9);
        expect(average(weighted([NaN, 0], [9, 2]))).toBe(9);
        // Between weighted rows the skipped ones move nothing: same 17.5 as the two weighted rows alone.
        expect(average(weighted([10, 1], [null, 0], [null, null], [NaN, NaN], [20, 3]))).toBe(17.5);
    });

    it('is null when a row with a usable weight has a non-finite value (NaN / ±Infinity)', () => {
        // Control: today's helper drops the row and answers with the other one.
        expect(today(weighted([Infinity, 5], [6, 2]))).toBe(6);

        expect(average(weighted([Infinity, 5], [6, 2]))).toBeNull();
        expect(average(weighted([NaN, 1], [6, 2]))).toBeNull();
        expect(average(weighted([6, 2], [-Infinity, 1]))).toBeNull();
    });

    it('is null when no row has a usable weight, as weightedAverage is', () => {
        // Control: today's helper agrees.
        expect(today(weighted([100, 0]))).toBeNull();

        expect(average(weighted([100, 0]))).toBeNull();
        expect(average(weighted([100, null], [50, NaN]))).toBeNull();
        expect(average(weighted([null, 0]))).toBeNull();
    });

    it('is null for no rows', () => {
        expect(average([])).toBeNull();
    });
});

describe('ratioOrNull', () => {
    it('divides when both are present and the denominator is non-zero', () => {
        expect(ratioOrNull(30, 120)).toBe(0.25);
    });

    it('returns null when the numerator is null', () => {
        expect(ratioOrNull(null, 120)).toBeNull();
    });

    it('returns null when the denominator is null', () => {
        expect(ratioOrNull(30, null)).toBeNull();
    });

    it('returns null when the denominator is zero (division guard)', () => {
        expect(ratioOrNull(30, 0)).toBeNull();
    });

    it('accepts a zero numerator as a real ratio', () => {
        expect(ratioOrNull(0, 120)).toBe(0);
    });
});
