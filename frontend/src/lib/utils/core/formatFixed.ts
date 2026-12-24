/**
 * The localized `toFixed`: a number with a fixed count of decimals, written the way the interface
 * language writes numbers — its decimal mark and its grouping — instead of always with a dot.
 *
 * `toFixed` goes through no locale, so in Italian, French or Spanish it printed `9.2` next to
 * amounts written `4788,01` (M-18). This is the one place a bare figure gets its digits; the
 * percentages build on it through `formatPercent`.
 *
 * - `digits` is exact, as with `toFixed`; with `trim` it becomes a maximum and trailing zeros go,
 *   which is what `toFixed(n).replace(/\.?0+$/, '')` did.
 * - The digits are `toFixed`'s, rounding included; Intl only writes them. `-0` prints as `0`.
 * - `signed` writes `+` before a positive value; zero and negatives carry no added sign.
 * - `locale` defaults to the interface locale (`uiLocale()`); a legacy component passes
 *   `$uiLocaleStore` read in its template.
 *
 * `formatExactDecimal` is its sibling for an exact decimal — a backend decimal string, a
 * quantity, a rate, a split ratio — which must never go through a float.
 */
import {uiLocale} from '$lib/stores/app/uiLocale';
import {maskFormattedNumber} from '$lib/utils/privacy/maskable';
import {formatDecimalForDisplay} from './formatDecimal';
import {decimalDigitCounts, expandScientificNotation, roundToDecimalPlaces, roundToSignificantDigits} from './parseDecimalInput';

export interface FormatFixedOptions {
    /** Prefix positive values with `+`. */
    signed?: boolean;
    /** Drop trailing zeros: `digits` becomes the maximum. */
    trim?: boolean;
    /** Locale to write in; defaults to the interface locale. */
    locale?: string;
}

export function formatFixed(value: number, digits: number, {signed = false, trim = false, locale = uiLocale()}: FormatFixedOptions = {}): string {
    const normalized = Object.is(value, -0) ? 0 : value;
    // Rounded by `toFixed` first: Intl rounds the shortest decimal that reads back as the value
    // (`1.45` → `1.5`), `toFixed` the value itself (`1.4499…` → `1.4`), and the digits must stay
    // the ones the app printed before. A tiny negative keeps its minus (`-0.00`), as with `toFixed`.
    const rounded = Number(normalized.toFixed(digits));
    const text = rounded.toLocaleString(locale, {minimumFractionDigits: trim ? 0 : digits, maximumFractionDigits: digits});
    return signed && normalized > 0 ? `+${text}` : text;
}

export interface FormatExactDecimalOptions {
    /** Pad the fraction to at least this many digits (default 0). */
    minFrac?: number;
    /** Cut the fraction after this many digits — truncated, never rounded (default 8). */
    maxFrac?: number;
    /** Locale to write in; defaults to the interface locale. */
    locale?: string;
}

/**
 * An exact decimal written in the interface locale (M-18): the digits are those of
 * `formatDecimalForDisplay` — cut at `maxFrac`, trailing zeros dropped, padded to `minFrac`,
 * `-0` read as `0` — and Intl only writes them, with the locale's decimal mark, grouping and
 * minus. Intl is handed the decimal as a STRING, so no digit is lost beyond float precision.
 *
 * Empty input gives `''`, and anything that is not a plain decimal comes back as
 * `formatDecimalForDisplay` returns it. For display only: a value an input must read back stays
 * with `formatDecimalForDisplay`, which round-trips through `normalizeDecimalInput`.
 */
export function formatExactDecimal(value: string | number | null | undefined, {minFrac = 0, maxFrac = 8, locale = uiLocale()}: FormatExactDecimalOptions = {}): string {
    const plain = formatDecimalForDisplay(value, {minFrac, maxFrac});
    if (!/^-?\d+(\.\d+)?$/.test(plain)) return plain;
    return intlExactText(plain, locale);
}

/** The most fraction digits Intl writes. */
const INTL_MAX_FRACTION = 100;

/**
 * A plain decimal (`-?\d+(\.\d+)?`) written in `locale` with exactly its own fraction digits, handed to Intl as a
 * string so no digit is lost to a float. Past the 100 fraction digits Intl writes (a value near `1E-100`), the integer
 * part goes through Intl and the fraction follows the locale's decimal separator as it is: every digit, never a
 * `RangeError`.
 */
function intlExactText(plain: string, locale: string): string {
    const [integer, fraction = ''] = plain.split('.');
    if (fraction.length <= INTL_MAX_FRACTION) {
        return new Intl.NumberFormat(locale, {minimumFractionDigits: fraction.length, maximumFractionDigits: fraction.length}).format(plain as Intl.StringNumericLiteral);
    }
    const separator = new Intl.NumberFormat(locale).formatToParts(1.5).find((part) => part.type === 'decimal')?.value ?? '.';
    return `${new Intl.NumberFormat(locale, {maximumFractionDigits: 0}).format(integer as Intl.StringNumericLiteral)}${separator}${fraction}`;
}

/** The most decimals `formatPrice` shows (C-97a; a price itself keeps every decimal within 15 significant digits). */
const PRICE_MAX_DECIMALS = 12;
/** The significant digits a price shows at least, so one under a cent never reads `0,00` (D-C97c-1). */
const PRICE_SIGNIFICANT_DIGITS = 4;

export interface PriceDecimalsOptions {
    /** Decimals always shown, padded with zeros (default 2). */
    minDecimals?: number;
    /** Decimals a value may show before its trailing zeros drop, whatever its size, so a site keeps the range it showed
     *  (the data editor 0–4, the running average 2–4). Defaults to `minDecimals`. */
    floorDecimals?: number;
}

export interface FormatPriceOptions extends PriceDecimalsOptions {
    /** Prefix positive values with `+`; zero and negatives carry no added sign. */
    signed?: boolean;
    /** Locale to write in; defaults to the interface locale. */
    locale?: string;
}

/**
 * The fraction digits a price shows (C-97c, decision D-C97c-1): as many as 4 significant digits need, never fewer than
 * `floorDecimals`, never more than 12; `min` is `minDecimals`, the digits always shown. `0.0000034573` → 2…9, `123.45`
 * → 2…2, `0.5` → 2…4. For a formatter that writes the amount itself, such as `formatCurrencyAmountPlain`.
 */
export function priceFractionDigits(value: number | string, {minDecimals = 2, floorDecimals = minDecimals}: PriceDecimalsOptions = {}): {min: number; max: number} {
    const magnitude = Math.abs(Number(value));
    const significant = magnitude > 0 && Number.isFinite(magnitude) ? PRICE_SIGNIFICANT_DIGITS - 1 - Math.floor(Math.log10(magnitude)) : 0;
    const max = Math.min(PRICE_MAX_DECIMALS, Math.max(minDecimals, floorDecimals, significant));
    return {min: Math.min(minDecimals, max), max};
}

/**
 * A price written in the interface locale with the digits of `priceFractionDigits` (C-97c): `0.0000034573` →
 * `0,000003457`, `1.23456` → `1,235`, `65000.123` → `65.000,12`, `0.5` → `0,50`; an exchange rate passes
 * `minDecimals: 4`. A string is written exactly (Intl is handed it as a string literal), a number as the number it is;
 * `-0` prints as `0`. `''` for a value that is empty, not a number or not finite: it never echoes its input, so all it
 * writes is digits and the locale's marks.
 */
export function formatPrice(value: number | string | null | undefined, {signed = false, locale = uiLocale(), ...digits}: FormatPriceOptions = {}): string {
    if (value === null || value === undefined || value === '') return '';
    const number = typeof value === 'number' ? value : Number(value);
    if (!Number.isFinite(number)) return '';
    const {min, max} = priceFractionDigits(number, digits);
    const literal = number === 0 ? 0 : typeof value === 'string' ? (value.trim() as Intl.StringNumericLiteral) : number;
    return new Intl.NumberFormat(locale, {minimumFractionDigits: min, maximumFractionDigits: max, signDisplay: signed ? 'exceptZero' : 'auto'}).format(literal);
}

/**
 * The number `formatPrice` writes for `value` with the same decimals: what an arrow, a colour or a word of direction
 * beside the price reads, so none of them contradicts it. A price keeps four significant digits, so only a value under
 * its twelfth decimal is `0` here.
 */
export function roundPrice(value: number, digits: PriceDecimalsOptions = {}): number {
    const {max} = priceFractionDigits(value, digits);
    // Intl's own rounding, as in `formatPrice`: `toFixed` would part from it on a tie. `+ 0` turns `-0` into `0` and
    // leaves a value that is no number as it is.
    return Number(new Intl.NumberFormat('en', {useGrouping: false, maximumFractionDigits: max}).format(value)) + 0;
}

// ─── the compact form of the language (FS-B9) ────────────────────────────────────────────────────────────────────────

/** How `formatCompactNumber` writes a number. */
export interface CompactNumberOptions {
    /** At most this many decimals. Omitted: exact digits (D18), so two ticks of an axis never share a label. */
    fractionDigits?: number;
    /** A `+` before a positive value, never before zero. */
    signed?: boolean;
    /**
     * Under privacy, the number hidden: the sign stays outside the mask, the compact suffix inside it (D8). Only for a
     * number with no currency beside it: a line that writes a currency masks through `maskFormattedNumber` by name,
     * which is what the gate `utils/privacy/moneyRenderSites.test.ts` recognises.
     */
    masked?: boolean;
    /** The locale to write in. Defaults to the interface locale (`uiLocale()`). */
    locale?: string | string[];
}

/**
 * A number in the compact form of the interface language: «1.25K» in English, «2,5 Mln» in Italian, «1,5 k» in French.
 * The one writer of a compact number (FS-B9): the chart axes (`valueAxisTicks.ts`), the volume of a candle, the labels
 * of a bar, the slider of a range filter. The suffixes are the browser's (`Intl`, `notation: 'compact'`), so a language
 * that does not abbreviate the thousands does not. A negative zero prints `0`.
 */
export function formatCompactNumber(value: number, {fractionDigits, signed = false, masked = false, locale = uiLocale()}: CompactNumberOptions = {}): string {
    const digits: Intl.NumberFormatOptions = fractionDigits === undefined ? {maximumSignificantDigits: 15} : {maximumFractionDigits: fractionDigits};
    const text = new Intl.NumberFormat(locale, {notation: 'compact', ...digits, signDisplay: signed ? 'exceptZero' : 'auto'}).format(value === 0 ? 0 : value);
    return masked ? maskFormattedNumber(text) : text;
}

// ─── compact numbers of a table (DF-8, Q2) ───────────────────────────────────────────────────────────────────────────

/**
 * The text a number of a table shows (DF-8, Q2: the developer's decision of 15/12/2026, for every number a table shows;
 * the detail and the copies keep the whole value): decimals = `unitPlaces` (2, or the currency's own for an amount,
 * FMT-1) when the integer part is not zero, else as many as the first 2 significant digits need, never fewer than
 * `unitPlaces`; rounded half-up on the text (`halfExpand`, as Intl rounds every other number shown — the stored value is
 * half-even at its 15th digit, the backend's); then trailing zeros dropped down to `minFraction` (the currency's own for
 * an amount, 2 for a number without a currency, 0 for a quantity). `12.345` → `12.35`, `0.02600996` → `0.026`,
 * `0.0995` → `0.10`, `0.995` → `1.00`, `0.020000` → `0.02`; with `minFraction` 0, `10` → `10` and `1.5` → `1.5`.
 * With `unitPlaces` of a currency, `1234.56` → `1235` in JPY (`0.45` stays `0.45`) and `12.3456` → `12.346` in KWD.
 * Null for a text that is no canonical decimal.
 */
export function compactDecimalText(text: string, minFraction = 2, unitPlaces = 2): string | null {
    const counts = decimalDigitCounts(text.trim());
    if (counts === null) return null;
    const fraction = counts.stripped.split('.')[1] ?? '';
    const leadingZeros = fraction.length - fraction.replace(/^0+/, '').length;
    const places = counts.integerDigits > 0 || fraction === '' ? unitPlaces : Math.max(unitPlaces, leadingZeros + 2);
    const rounded = roundToDecimalPlaces(counts.stripped, places, 'halfExpand');
    if (rounded === null) return null;
    return padDecimalFraction(decimalDigitCounts(rounded)?.stripped ?? rounded, minFraction);
}

/** A canonical decimal with at least `min` fraction digits, padded with zeros. */
export function padDecimalFraction(text: string, min: number): string {
    const [integer, fraction = ''] = text.split('.');
    const padded = fraction.padEnd(min, '0');
    return padded === '' ? integer : `${integer}.${padded}`;
}

/** A canonical decimal without its sign, written in `locale` with exactly its own fraction digits, handed to Intl as a
 *  string so no digit is lost to a float. */
export function localeDecimalText(text: string, locale = uiLocale()): string {
    return intlExactText(text, locale);
}

/** A number of a table, compact: its sign, the compact magnitude and, when that drops digits, the whole magnitude (what
 *  «Copy cell» and «Copy row» copy), both written in `locale`. Null for a text that is no canonical decimal. */
export interface CompactDecimalParts {
    negative: boolean;
    shown: string;
    whole: string | null;
}

export function compactDecimalParts(text: string, {minFraction = 2, unitPlaces = 2, locale = uiLocale()}: {minFraction?: number; unitPlaces?: number; locale?: string} = {}): CompactDecimalParts | null {
    const compact = compactDecimalText(text, minFraction, unitPlaces);
    const counts = decimalDigitCounts(text.trim());
    if (compact === null || counts === null) return null;
    const negative = compact.startsWith('-');
    const shownText = negative ? compact.slice(1) : compact;
    const wholeText = padDecimalFraction(counts.stripped.replace(/^-/, ''), minFraction);
    return {negative, shown: localeDecimalText(shownText, locale), whole: wholeText === shownText ? null : localeDecimalText(wholeText, locale)};
}

/** A number of a table as plain text, compact (`compactDecimalText`), signed `-` below zero; a text that is no decimal
 *  comes back as `formatExactDecimal` writes it. For a quantity (`minFraction` 0) or a number without a currency. */
export function formatCompactDecimal(text: string, {minFraction = 2, locale = uiLocale()}: {minFraction?: number; locale?: string} = {}): string {
    const parts = compactDecimalParts(text, {minFraction, locale});
    if (parts === null) return formatExactDecimal(text, {minFrac: minFraction, locale});
    return `${parts.negative ? '-' : ''}${parts.shown}`;
}

/**
 * A double as the plain decimal text it stands for: no exponent (`1e-7` → `0.0000001`) and none of the noise a double
 * carries past its 15th significant digit (`0.1 + 0.2` → `0.3`, `0.987 * 100` → `98.7`). The text the decimal helpers of
 * this module read a value from when it is already a double (`safeDecimal`, a sum made in the frontend, a chart's
 * quantity). Null for a value that is not finite.
 */
export function floatDecimalText(value: number): string | null {
    if (!Number.isFinite(value)) return null;
    if (value === 0) return '0';
    const text = String(value);
    return roundToSignificantDigits(expandScientificNotation(text) ?? text)?.value ?? null;
}

/** The compact form of `text` with no padding (`compactDecimalText(text, 0)`), or null for a text that is no decimal. */
function bareCompact(text: string | null | undefined): string | null {
    return typeof text === 'string' && text.trim() !== '' ? compactDecimalText(text, 0) : null;
}

/** Whether a compact form reads 1 or more, either sign. */
function compactAtLeastOne(compact: string): boolean {
    return (decimalDigitCounts(compact)?.integerDigits ?? 0) > 0;
}

/**
 * The decimals the numbers of one column show on the visible page of a table (DF-8h-4b, the developer's decision of
 * 15/12/2026): the most fraction digits of their compact forms (`compactDecimalText`, half-up, 2 at most), counting only
 * the numbers that read 1 or more — one below 1 keeps its own compact form and does not count. `10, 12.5` → 1, so the
 * column reads `10,0 · 12,5`. For the columns whose compact form drops to 0 decimals (quantities, the large amounts of a
 * profile). A missing or unreadable text does not count.
 */
export function alignedFractionDigits(texts: ReadonlyArray<string | null | undefined>): number {
    let digits = 0;
    for (const text of texts) {
        const compact = bareCompact(text);
        if (compact === null || !compactAtLeastOne(compact)) continue;
        digits = Math.max(digits, (compact.split('.')[1] ?? '').length);
    }
    return digits;
}

/** The decimals one number of an aligned column pads to (DF-8h-4b): the column's `digits` when its compact form reads 1
 *  or more, else 0 — a number below 1 keeps its own compact form. */
export function alignedMinFraction(text: string, digits: number): number {
    const compact = bareCompact(text);
    return compact !== null && compactAtLeastOne(compact) ? digits : 0;
}
