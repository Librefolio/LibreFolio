/**
 * A quantity as text (DF-8h-0): compact in a table, every digit in a detail.
 *
 * - **Table** (`formatCompactQuantityHtml`): DF-8's compact form — `max(2, decimals for 2 significant digits)`, rounded
 *   half-up on the text, trailing zeros down to `minFraction` (0 for a quantity, or the decimals of its aligned column,
 *   DF-8h-4b). When it drops digits, the whole value rides in `data-copy-text`, what «Copy cell» and «Copy row» copy.
 * - **Detail** (`formatExactQuantityPlain`): every digit of the decimal text, in the locale.
 *
 * Whether a quantity is masked is decided by its context, not by this module (D5′: masked in a lot or a position, next
 * to a price; visible in a transaction): the caller says so with `masked`. A masked quantity under privacy shows the
 * placeholder and carries no copy text, which would give the number away. Both read the decimal text the backend sends;
 * a value already a double goes through `floatDecimalText` first.
 *
 * @module utils/core/quantityHtml
 */

import {uiLocale} from '$lib/stores/app/uiLocale';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {compactDecimalParts, formatExactDecimal} from '$lib/utils/core/formatFixed';
import {decimalDigitCounts, NO_DECIMAL_CAP} from '$lib/utils/core/parseDecimalInput';
import {maskableQuantity, shouldMaskAmount} from '$lib/utils/privacy/maskable';

export interface QuantityTextOptions {
    /** The fewest decimals shown: 0 for a quantity (the default), or its column's (DF-8h-4b). */
    minFraction?: number;
    /** The quantity's context masks it (a lot, a position, D5′): hidden under privacy. */
    masked?: boolean;
    /** `+` before a quantity above zero. */
    showSign?: boolean;
    locale?: string;
    /** The span's class: `quantity` by default; a table keeps its own (`tx-quantity`). */
    className?: string;
}

/** `+` for a quantity above zero when asked, `-` below zero, nothing for zero. */
function signOf(text: string, showSign: boolean): string {
    const stripped = decimalDigitCounts(text.trim())?.stripped ?? '0';
    if (stripped.startsWith('-')) return '-';
    return showSign && stripped !== '0' ? '+' : '';
}

/** Whether privacy hides this quantity now. */
function hidden(masked: boolean): boolean {
    return masked && shouldMaskAmount('personal');
}

/** A quantity of a table as HTML, compact, in a `.quantity` span; the whole value in `data-copy-text` when digits were
 *  dropped and privacy does not hide it. A text that is no decimal comes back escaped. */
export function formatCompactQuantityHtml(text: string, {minFraction = 0, masked = false, showSign = false, locale = uiLocale(), className = 'quantity'}: QuantityTextOptions = {}): string {
    const open = `<span class="${escapeHtml(className)}"`;
    const parts = compactDecimalParts(text, {minFraction, locale});
    if (parts === null) return `${open}>${escapeHtml(text)}</span>`;
    const sign = signOf(text, showSign);
    const shown = `${sign}${parts.shown}`;
    if (hidden(masked)) return `${open}>${escapeHtml(maskableQuantity(shown))}</span>`;
    const copy = parts.whole === null ? '' : ` data-copy-text="${escapeHtml(`${sign}${parts.whole}`)}"`;
    return `${open}${copy}>${escapeHtml(shown)}</span>`;
}

/** A quantity of a detail, every digit, in the locale; masked under privacy when its context masks it. */
export function formatExactQuantityPlain(text: string, {minFraction = 0, masked = false, showSign = false, locale = uiLocale()}: QuantityTextOptions = {}): string {
    const exact = formatExactDecimal(text, {minFrac: minFraction, maxFrac: NO_DECIMAL_CAP, locale});
    const signed = signOf(text, showSign) === '+' ? `+${exact}` : exact;
    return hidden(masked) ? maskableQuantity(signed) : signed;
}

/**
 * A public number of a table that is no amount — a rate, a Δ, a measure (DF-8h-3): compact with 2 decimals at least,
 * signed on request, its whole value to copy when digits were dropped. Never masked: it reveals no holding.
 */
export function formatCompactNumberHtml(text: string, {minFraction = 2, showSign = false, locale = uiLocale()}: Pick<QuantityTextOptions, 'minFraction' | 'showSign' | 'locale'> = {}): string {
    return formatCompactQuantityHtml(text, {minFraction, showSign, locale, className: 'number'});
}
