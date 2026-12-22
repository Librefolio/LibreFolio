/**
 * The figures inside a translated backend message, written like the rest of the app (lot 66 IMP-AMT).
 *
 * A backend message (a BRIM import notice, a data-quality issue) carries its figures as plain decimals in its params
 * (`"5.000000"`), and its wording used to interpolate them as sent. A caller states which params are figures, by NAME,
 * in a `MessageFigures` map — never guessed from a value's look — and `formatMessageFigures` writes each of them:
 *   - `money`: an amount in the currency named by the param `currency` of its entry → the shared exact money formatter
 *     on its text, every digit (the currency's decimals at least: a message is a detail, DF-8h-5b), `personal`: masked under privacy, the
 *     currency kept;
 *   - `price`: a unit price in that currency → the same formatter, `public` (never masked);
 *   - `quantity`: units of an asset in a transaction → the locale number, every digit, never masked;
 *   - `heldQuantity`: units of a lot or a position → the same number, masked under privacy (`maskableQuantity`).
 * The wording then names the currency once, through the amount: a template never writes `{currency}` after a money
 * or price param.
 *
 * A currency is any code of the contract's shape (`isCurrencyCode`, three capital letters): a crypto ticker (BTC) is
 * written like an ISO currency, with its symbol when the catalogue has one. Fallbacks, so a figure never loses its
 * currency nor leaks under privacy: a code of another shape (lower case, a word) writes the locale number, every digit,
 * masked as its kind, then the code as sent; a value that is not a plain decimal is written as sent (masked as its kind)
 * with its currency; a figure with no currency at all is written as a number only. A param the map does not name passes
 * as sent.
 * Formatting only: no figure is computed here.
 *
 * Call it where the message is rendered, inside a runes template: the privacy flag is read during the call, so the
 * message follows the toggle in place. Grouping and de-duplication keep reading the raw params.
 *
 * @module utils/currency/messageFigures
 */
import {formatExactCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import {isCurrencyCode} from '$lib/utils/currency/currencyCode';
import {formatExactDecimal} from '$lib/utils/core/formatFixed';
import {NO_DECIMAL_CAP} from '$lib/utils/core/parseDecimalInput';
import {maskable, maskableQuantity, maskFormattedNumber, type AmountSensitivity} from '$lib/utils/privacy/maskable';

/** What a param is, and for money and prices the param that names its currency. */
export type MessageFigure = {kind: 'money'; currency: string} | {kind: 'price'; currency: string} | {kind: 'quantity'} | {kind: 'heldQuantity'};

/** Param name → what it is. */
export type MessageFigures = Readonly<Record<string, MessageFigure>>;

const PLAIN_DECIMAL = /^-?\d+(\.\d+)?$/;

/** The value as a plain decimal string, or null when it is not one (a word, an exponent, a non-finite number). */
function plainDecimal(value: unknown): string | null {
    const text = typeof value === 'number' ? (Number.isFinite(value) ? String(value) : '') : typeof value === 'string' ? value.trim() : '';
    return PLAIN_DECIMAL.test(text) ? text : null;
}

/** A currency as sent, when there is one to name; null for an absent or blank one. */
function namedCurrency(code: unknown): string | null {
    return typeof code === 'string' && code.trim() !== '' ? code.trim() : null;
}

/** An amount written with its currency, every digit (DF-8h-5b), masked under privacy; null when it cannot be. */
export function formatMoneyFigure(value: unknown, currency: unknown): string | null {
    const decimal = plainDecimal(value);
    if (decimal === null || !isCurrencyCode(currency)) return null;
    return formatExactCurrencyAmountPlain(decimal, currency, {sensitivity: 'personal'});
}

/**
 * A money figure for a caller that shows it on its own (a fact of a todo): as `formatMoneyFigure`, and with a currency
 * that is not an ISO code its number then the currency as sent (masked the same). Null without a plain decimal or a
 * currency, so the caller can leave the fact out.
 */
export function formatMoneyFigureAnyCurrency(value: unknown, currency: unknown): string | null {
    if (plainDecimal(value) === null || namedCurrency(currency) === null) return null;
    return formatMoneyFigure(value, currency) ?? formatFigureFallback(value, currency, 'personal');
}

function formatPriceFigure(value: unknown, currency: unknown): string | null {
    const decimal = plainDecimal(value);
    if (decimal === null || !isCurrencyCode(currency)) return null;
    return formatExactCurrencyAmountPlain(decimal, currency, {sensitivity: 'public'});
}

/**
 * A money or price figure the shared formatter cannot write: its number (at least two decimals, as money and prices
 * are written), masked as `sensitivity`, then its currency as sent.
 */
function formatFigureFallback(value: unknown, currency: unknown, sensitivity: AmountSensitivity): string | null {
    const decimal = plainDecimal(value);
    const code = namedCurrency(currency);
    const number = decimal !== null ? maskFormattedNumber(formatExactDecimal(decimal, {minFrac: 2, maxFrac: NO_DECIMAL_CAP}), sensitivity) : null;
    if (code === null) return number;
    const text = number ?? (typeof value === 'string' && value.trim() !== '' ? maskable(value.trim(), sensitivity) : null);
    return text === null ? null : `${text} ${code}`;
}

function formatQuantityFigure(value: unknown, held: boolean): string | null {
    const decimal = plainDecimal(value);
    if (decimal === null) return null;
    const written = formatExactDecimal(decimal, {maxFrac: NO_DECIMAL_CAP});
    return held ? maskableQuantity(written) : written;
}

function formatFigure(value: unknown, figure: MessageFigure, params: Record<string, unknown>): string | null {
    switch (figure.kind) {
        case 'money':
            return formatMoneyFigure(value, params[figure.currency]) ?? formatFigureFallback(value, params[figure.currency], 'personal');
        case 'price':
            return formatPriceFigure(value, params[figure.currency]) ?? formatFigureFallback(value, params[figure.currency], 'public');
        case 'quantity':
            return formatQuantityFigure(value, false);
        case 'heldQuantity':
            return formatQuantityFigure(value, true);
    }
}

/**
 * The values a message is translated with: its params, the figures `figures` names written as above. A new object;
 * the params are read as `unknown` (a generated client may type them loosely), and anything but a plain object gives
 * no values.
 */
export function formatMessageFigures(params: unknown, figures: MessageFigures): Record<string, unknown> {
    const source: Record<string, unknown> = params !== null && typeof params === 'object' && !Array.isArray(params) ? (params as Record<string, unknown>) : {};
    const values: Record<string, unknown> = {...source};
    for (const [name, figure] of Object.entries(figures)) {
        if (!(name in source)) continue;
        const written = formatFigure(source[name], figure, source);
        if (written !== null) values[name] = written;
    }
    return values;
}
