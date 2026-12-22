/**
 * Currency Format Helpers — Shared formatting for currency amounts across pages.
 *
 * Used by: TransactionsTable (cash cell), AssetTable (lastPrice cell), FxTable.
 *
 * The decimals of an amount are its currency's, from CLDR (`cldrCurrencyDigits`, FMT-1): two for EUR, none for JPY,
 * three for KWD. A function that is handed no code takes the currency in `opts.currency`.
 *
 * An amount of the transactions' tables is shown compact (DF-8, Q2, the developer's decision of 15/12/2026): its decimals
 * are max(its currency's, as many as its first 2 significant digits need), rounded half-up on its text as Intl rounds every other
 * amount shown (the stored value is half-even at its 15th digit, the backend's) — `12.345` → `12.35`,
 * `0.02600996` → `0.026`, `0.00000000354` → `0.0000000035`. Only the display: the form shows every digit, and «Copy cell»
 * and «Copy row» copy the whole value (`data-copy-text`, never while privacy masks it).
 *
 * The number is written in the interface locale (`uiLocale()`, M-18) unless a
 * `locale` is passed: `14.788,01 € 🇪🇺 EUR` under an Italian interface, never
 * the browser's own format.
 *
 * @module utils/currencyFormat
 */

import {getCurrencyInfo} from '$lib/stores/reference/currencyStore';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {maskable, shouldMaskAmount, type AmountSensitivity} from '$lib/utils/privacy/maskable';
import {decimalDigitCounts} from '$lib/utils/core/parseDecimalInput';
import {compactDecimalParts, compactDecimalText, floatDecimalText, localeDecimalText, padDecimalFraction} from '$lib/utils/core/formatFixed';
import {cldrCurrencyDigits} from '$lib/utils/currency/currencyDigits';
import {uiLocale} from '$lib/stores/app/uiLocale';

/**
 * Escape a string for safe inclusion in an HTML attribute / text node.
 */
export interface CurrencyAmountFormatOptions {
    /** Show +/- sign prefix (default: false) */
    showSign?: boolean;
    /** Minimum fraction digits (default: the currency's) */
    minFraction?: number;
    /** Maximum fraction digits (default: the currency's) */
    maxFraction?: number;
    /** The currency of the amount, which gives the default digits. A function that takes a code sets it; a caller of one
     *  that writes the number alone passes it, or gets two decimals. */
    currency?: string;
    /** Omitted ⇒ treated as personal money ⇒ masked while privacy is on. */
    sensitivity?: AmountSensitivity;
    /** The locale the number is written in (default: the interface locale, `uiLocale()`). */
    locale?: string;
}

/** The decimals of the amount's currency; two when none is named. */
function amountDigits({currency}: CurrencyAmountFormatOptions): number {
    return currency === undefined ? 2 : cldrCurrencyDigits(currency);
}

/**
 * The amount alone, without its currency: the sign (`+` only with `showSign` and above zero, `-` below zero), then the
 * number in the interface locale, masked under privacy. Both formatters below begin with it, so a figure that moves on its
 * own (`TweenedValue`) can sit beside the currency of `formatCurrencyCodeHtml` and read exactly as `formatCurrencyAmountHtml`.
 */
export function formatCurrencyAmountNumber(amount: number, opts: CurrencyAmountFormatOptions = {}): string {
    const {showSign = false, sensitivity, locale = uiLocale()} = opts;
    const digits = amountDigits(opts);
    // A bound the caller gives holds and the other follows it: `toLocaleString` throws on a minimum above the maximum.
    const minFraction = opts.minFraction ?? Math.min(digits, opts.maxFraction ?? digits);
    const maxFraction = Math.max(opts.maxFraction ?? digits, minFraction);
    const sign = showSign && amount > 0 ? '+' : '';
    const abs = Math.abs(amount).toLocaleString(locale, {minimumFractionDigits: minFraction, maximumFractionDigits: maxFraction});
    // D8: the sign stays outside the mask on purpose. See `maskable` for what it costs.
    return `${sign}${amount < 0 ? '-' : ''}${maskable(abs, sensitivity)}`;
}

/**
 * Format a currency amount as plain text (no HTML).
 *
 * Output: `1,000.00 $ 🇺🇸 USD` or `1,000.00 🇺🇸 USD` (no symbol).
 * Suitable for tooltips, title attributes, plain-text contexts.
 */
export function formatCurrencyAmountPlain(amount: number, code: string, opts: CurrencyAmountFormatOptions = {}): string {
    return plainWithCurrency(formatCurrencyAmountNumber(amount, {...opts, currency: code}), code);
}

/** A number already written (and masked) followed by its currency as plain text: `1,000.00 $ 🇺🇸 USD`. */
function plainWithCurrency(formatted: string, code: string): string {
    const info = getCurrencyInfo(code);
    const symbol = info.symbol ?? '';
    const hasRealSymbol = symbol !== '' && symbol !== code;
    const flag = info.flag_emoji && info.flag_emoji !== '🏳️' ? info.flag_emoji : '';
    const parts = [formatted];
    if (hasRealSymbol) parts.push(symbol);
    if (flag) parts.push(flag);
    parts.push(code);
    return parts.join(' ');
}

/**
 * Format a currency amount as HTML string: `amount symbol flag code`.
 *
 * @returns HTML string ready for HtmlCell rendering
 */
export function formatCurrencyAmountHtml(amount: number, code: string, opts: CurrencyAmountFormatOptions = {}): string {
    return htmlWithCurrency(formatCurrencyAmountNumber(amount, {...opts, currency: code}), code, null);
}

/** A number already written (and masked) followed by its currency as HTML; `copyText`, when given, is what «Copy cell»
 *  and «Copy row» copy instead of the number shown (`rowCopyText.ts`). */
function htmlWithCurrency(formatted: string, code: string, copyText: string | null): string {
    const suffixHtml = formatCurrencyCodeHtml(code);
    const copyAttribute = copyText === null ? '' : ` data-copy-text="${escapeHtml(copyText)}"`;
    return `<span class="currency-amount"${copyAttribute}>${escapeHtml(formatted)}</span> ${suffixHtml}`;
}

// ─── compact amounts (DF-8, Q2) ──────────────────────────────────────────────────────────────────────────────────────

/**
 * The text an amount of a table shows (DF-8, Q2; FMT-1): `compactDecimalText` with the currency's decimals (two with no
 * `currency`) — `12.345` → `12.35` (half-up, as Intl), `0.02600996` → `0.026`, `0.0995` → `0.10`, `0.020000` → `0.02`;
 * in JPY `1234.56` → `1235`.
 * Null for a text that is no decimal.
 */
export function compactAmountText(text: string, currency?: string): string | null {
    const digits = amountDigits({currency});
    return compactDecimalText(text, digits, digits);
}

/** `formatCurrencyAmountNumber` for a magnitude already written in the locale: `-` below zero, `+` above it with
 *  `showSign`, none for zero; the magnitude masked. */
function signedLocaleNumber(localized: string, sign: -1 | 0 | 1, opts: CurrencyAmountFormatOptions): string {
    const {showSign = false, sensitivity} = opts;
    const prefix = sign < 0 ? '-' : showSign && sign > 0 ? '+' : '';
    // D8: the sign stays outside the mask on purpose, as in `formatCurrencyAmountNumber`.
    return `${prefix}${maskable(localized, sensitivity)}`;
}

/** The sign of a canonical decimal text: -1, 0 or 1. */
function signOf(stripped: string): -1 | 0 | 1 {
    return stripped === '0' ? 0 : stripped.startsWith('-') ? -1 : 1;
}

/** The compact number of `text` (sign, magnitude) and, when it shows fewer digits than the value has, the whole value
 *  written the same way — never while privacy masks it; null for a text that is no decimal. */
function compactParts(text: string, opts: CurrencyAmountFormatOptions): {shown: string; whole: string | null} | null {
    // The minimum decimals: the currency's for an amount, fewer for a column that lines up its numbers (DF-8h-4b), never
    // more: it would pad back a digit the rounding dropped.
    const digits = amountDigits(opts);
    const parts = compactDecimalParts(text, {minFraction: Math.min(opts.minFraction ?? digits, digits), unitPlaces: digits, locale: opts.locale ?? uiLocale()});
    const counts = decimalDigitCounts(text.trim());
    if (parts === null || counts === null) return null;
    const sign = signOf(counts.stripped);
    const shown = signedLocaleNumber(parts.shown, sign, opts);
    if (parts.whole === null || shouldMaskAmount(opts.sensitivity)) return {shown, whole: null};
    return {shown, whole: signedLocaleNumber(parts.whole, sign, opts)};
}

/**
 * An amount of a table as HTML, compact (`compactAmountText`): `formatCurrencyAmountHtml` on its decimal text. When the
 * compact number drops digits and privacy does not mask it, the whole value rides in `data-copy-text`, what «Copy cell»
 * and «Copy row» copy. A text that is no decimal falls back to `formatCurrencyAmountHtml(Number(text))`.
 */
export function formatCompactCurrencyAmountHtml(text: string, code: string, opts: CurrencyAmountFormatOptions = {}): string {
    const parts = compactParts(text, {...opts, currency: code});
    if (parts === null) return formatCurrencyAmountHtml(Number(text), code, opts);
    return htmlWithCurrency(parts.shown, code, parts.whole);
}

/** Every digit of `text`, at least the currency's decimals: the sign and the magnitude written in the locale, masked; null for a text
 *  that is no decimal. */
function exactNumber(text: string, opts: CurrencyAmountFormatOptions): string | null {
    const counts = decimalDigitCounts(text.trim());
    if (counts === null) return null;
    // Every digit, padded to `minFraction` (the currency's for money; 0 for a large public figure that shows none, DF-8h-2).
    const magnitude = padDecimalFraction(counts.stripped.replace(/^-/, ''), opts.minFraction ?? amountDigits(opts));
    return signedLocaleNumber(localeDecimalText(magnitude, opts.locale ?? uiLocale()), signOf(counts.stripped), opts);
}

/**
 * An amount with every digit it has, at least its currency's decimals (DF-8, Q2): where the detail is read — the transaction form, a
 * chooser whose candidates may differ in the 7th decimal. `formatCurrencyAmountHtml` on the decimal text, never a float;
 * a text that is no decimal falls back to `formatCurrencyAmountHtml(Number(text))`.
 */
export function formatExactCurrencyAmountHtml(text: string, code: string, opts: CurrencyAmountFormatOptions = {}): string {
    const shown = exactNumber(text, {...opts, currency: code});
    return shown === null ? formatCurrencyAmountHtml(Number(text), code, opts) : htmlWithCurrency(shown, code, null);
}

/**
 * The whole value of an amount, every digit, signed and written in the locale, for the `data-copy-text` of a cell that
 * draws a number of its own (an animated `TweenedCell`, DF-8h-0): «Copy cell» and «Copy row» then copy the value, never
 * a frame of the animation nor its rounding. Null while privacy masks the amount — the copy would give it away — and for
 * a text that is no decimal.
 */
export function exactAmountCopyText(text: string, opts: CurrencyAmountFormatOptions = {}): string | null {
    if (shouldMaskAmount(opts.sensitivity)) return null;
    return exactNumber(text, opts);
}

/** `formatExactCurrencyAmountHtml` as plain text. */
export function formatExactCurrencyAmountPlain(text: string, code: string, opts: CurrencyAmountFormatOptions = {}): string {
    const shown = exactNumber(text, {...opts, currency: code});
    return shown === null ? formatCurrencyAmountPlain(Number(text), code, opts) : plainWithCurrency(shown, code);
}

/**
 * The compact number of an amount alone, sign and magnitude, masked under privacy: for a cell that draws its currency
 * apart (`TweenedCell` with `currency`, DF-8h-3/5). Null for a text that is no decimal.
 */
export function formatCompactCurrencyAmountNumber(text: string, opts: CurrencyAmountFormatOptions = {}): string | null {
    return compactParts(text, opts)?.shown ?? null;
}

/**
 * The whole value of an amount whose compact form drops digits — what «Copy cell» and «Copy row» take (DF-8h-3/5); null
 * when the compact form is the whole value, while privacy masks it, or for a text that is no decimal.
 */
export function compactAmountCopyText(text: string, opts: CurrencyAmountFormatOptions = {}): string | null {
    return compactParts(text, opts)?.whole ?? null;
}

/**
 * `formatExactCurrencyAmountPlain` for an amount that arrives as a double (DF-8h-5): its shortest decimal text
 * (`floatDecimalText`), every digit it holds, never an exponent nor a float's noise — for a tooltip, a paragraph, a
 * detail.
 */
export function formatExactCurrencyAmountPlainOf(value: number, code: string, opts: CurrencyAmountFormatOptions = {}): string {
    const text = floatDecimalText(value);
    return text === null ? formatCurrencyAmountPlain(value, code, opts) : formatExactCurrencyAmountPlain(text, code, opts);
}

/** `formatCompactCurrencyAmountHtml` as plain text, for a tooltip or a list: the compact number and its currency. */
export function formatCompactCurrencyAmountPlain(text: string, code: string, opts: CurrencyAmountFormatOptions = {}): string {
    const parts = compactParts(text, {...opts, currency: code});
    if (parts === null) return formatCurrencyAmountPlain(Number(text), code, opts);
    return plainWithCurrency(parts.shown, code);
}

/**
 * Format ONLY the currency identifier (no amount): `symbol flag code` —
 * e.g. `$ 🇺🇸 USD`. Used in filter UIs / labels where we need the rich
 * "valuta" representation without an associated amount.
 */
export function formatCurrencyCodeHtml(code: string): string {
    const info = getCurrencyInfo(code);
    const symbol = info.symbol ?? '';
    const hasRealSymbol = symbol !== '' && symbol !== code;
    const flagHtml = info.flag_emoji && info.flag_emoji !== '🏳️' ? `<span class="emoji-flag">${info.flag_emoji}</span>` : '';
    const codeHtml = `<span class="currency-code">${escapeHtml(code)}</span>`;
    // One space between the parts that are there: a currency with no flag (or no symbol) leaves no doubled space.
    return [hasRealSymbol ? `<span class="currency-symbol">${escapeHtml(symbol)}</span>` : '', flagHtml, codeHtml].filter(Boolean).join(' ');
}

/**
 * The two forms of a currency pair: `conversion` (`→`: something is converted from one currency to the other — an amount, the
 * rate a conversion used, the Yield on Cost, an import) and `pair` (`/`: the forex pair in itself — the banners of a missing or
 * old rate, a list of pairs). The default is `pair`.
 */
export type CurrencyPairForm = 'pair' | 'conversion';

const pairSeparator = (form: CurrencyPairForm): string => (form === 'conversion' ? '→' : '/');

/**
 * A currency pair, in the direction of the conversion, as HTML: `$ 🇺🇸 USD / EUR 🇪🇺 €` (form `pair`) or `$ 🇺🇸 USD → EUR 🇪🇺 €`
 * (form `conversion`) for USD → EUR.
 *
 * The currency a conversion starts from is written as `formatCurrencyCodeHtml` writes it (symbol, flag, code); the one it
 * arrives in is its mirror (code, flag, symbol), so the two read as one line pointing from left to right. A currency with no
 * symbol of its own (the symbol is its code) leaves the symbol out on its side. The flag stays in `.emoji-flag`.
 * `EUR → USD` is `€ 🇪🇺 EUR / USD 🇺🇸 $`: the order is the direction, never alphabetical.
 */
export function formatCurrencyPairHtml(from: string, to: string, form: CurrencyPairForm = 'pair'): string {
    const arrival = currencyParts(to);
    const arrivalHtml = [`<span class="currency-code">${escapeHtml(to)}</span>`, arrival.flag ? `<span class="emoji-flag">${arrival.flag}</span>` : '', arrival.symbol ? `<span class="currency-symbol">${escapeHtml(arrival.symbol)}</span>` : ''].filter(Boolean).join(' ');
    return `${formatCurrencyCodeHtml(from).trim()} ${pairSeparator(form)} ${arrivalHtml}`;
}

/** `formatCurrencyPairHtml` as plain text (tooltips, titles): `$ 🇺🇸 USD / EUR 🇪🇺 €`, or with `→` for a `conversion`. */
export function formatCurrencyPairPlain(from: string, to: string, form: CurrencyPairForm = 'pair'): string {
    const start = currencyParts(from);
    const arrival = currencyParts(to);
    return `${[start.symbol, start.flag, from].filter(Boolean).join(' ')} ${pairSeparator(form)} ${[to, arrival.flag, arrival.symbol].filter(Boolean).join(' ')}`;
}

/** The pair of a `FROM/TO` slug (`USD/EUR`, also `USD-EUR`), as `formatCurrencyPairHtml`; the text itself, escaped, when it is no pair. */
export function formatPairSlugHtml(slug: string, form: CurrencyPairForm = 'pair'): string {
    const codes = slugCodes(slug);
    return codes ? formatCurrencyPairHtml(codes[0], codes[1], form) : escapeHtml(slug);
}

/** `formatPairSlugHtml` as plain text. */
export function formatPairSlugPlain(slug: string, form: CurrencyPairForm = 'pair'): string {
    const codes = slugCodes(slug);
    return codes ? formatCurrencyPairPlain(codes[0], codes[1], form) : slug;
}

function slugCodes(slug: string): [string, string] | null {
    const parts = slug.includes('/') ? slug.split('/') : slug.split('-');
    const [from, to] = [parts[0]?.trim().toUpperCase(), parts[1]?.trim().toUpperCase()];
    return from && to && parts.length === 2 ? [from, to] : null;
}

/** The symbol (none when it is the code itself) and the flag (none for the white flag) of a currency. */
export function currencyParts(code: string): {symbol: string; flag: string} {
    const info = getCurrencyInfo(code);
    const symbol = info.symbol ?? '';
    return {symbol: symbol !== '' && symbol !== code ? symbol : '', flag: info.flag_emoji && info.flag_emoji !== '🏳️' ? info.flag_emoji : ''};
}
