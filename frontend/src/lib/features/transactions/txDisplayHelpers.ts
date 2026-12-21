/**
 * Shared display formatting helpers for transaction modals and tables.
 *
 * Centralizes quantity, cash, and tag rendering logic so it stays
 * consistent across ActionModal, DeleteModal, BulkModal, and Table.
 */

import {formatExactCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import {NO_DECIMAL_CAP} from '$lib/utils/core/parseDecimalInput';
import {alignedMinFraction, compactDecimalParts, formatExactDecimal} from '$lib/utils/core/formatFixed';
import {formatCompactQuantityHtml} from '$lib/utils/core/quantityHtml';
import {escapeHtml} from '$lib/utils/core/escapeHtml';

/**
 * Format a quantity string for display:
 * - null / empty / 0 → "—"
 * - positive → "+1,234.5 📈"
 * - negative → "-1,234.5 📉"
 */
export function formatTxQuantity(qty: string | null | undefined): string {
    if (qty == null || qty === '') return '—';
    const n = parseFloat(qty);
    if (isNaN(n) || n === 0) return '—';
    // C-97c: exact, up to the 10 decimals a quantity keeps (C-97a); 6, through a float, cut a satoshi to nothing.
    // A modal's detail: every digit (DF-8, the developer's decision of 15/12/2026).
    const formatted = formatExactDecimal(qty, {maxFrac: NO_DECIMAL_CAP});
    const emoji = n > 0 ? ' 📈' : ' 📉';
    return `${n > 0 ? '+' : ''}${formatted}${emoji}`;
}

/**
 * A quantity as the transactions table shows it (DF-8, Q2: every number a table shows is compact, the detail and the
 * copies keep the whole value), as HTML: `+0.12 📈` for `0.12345678`, `+10 📈` for `10` (a quantity is not padded to 2
 * decimals), «—» for none or zero. When the compact number drops digits, the whole value rides in `data-copy-text`, what
 * «Copy cell» and «Copy row» copy. A quantity is not masked by privacy (D5′).
 */
export function formatTxQuantityHtml(qty: string | null | undefined, {alignTo}: {alignTo?: number} = {}): string {
    if (qty == null || qty === '') return '—';
    const n = parseFloat(qty);
    if (isNaN(n) || n === 0) return '—';
    if (compactDecimalParts(qty, {minFraction: 0}) === null) return escapeHtml(formatTxQuantity(qty));
    // DF-8h-4b: aligned to its column on the page (`CellContext.fractionDigits`), a quantity of 1 or more pads to its decimals.
    const minFraction = alignTo === undefined ? 0 : alignedMinFraction(qty, alignTo);
    return `${formatCompactQuantityHtml(qty, {showSign: true, minFraction, className: 'tx-quantity'})}${n > 0 ? ' 📈' : ' 📉'}`;
}

/**
 * Format a Cash object ({code, amount}) for display:
 * - null/undefined → "—"
 * - otherwise → formatted with sign (e.g. "+$500.00 🇺🇸 USD")
 */
export function formatTxCash(cash: {code: string; amount: string} | null | undefined): string {
    if (!cash) return '—';
    return formatExactCurrencyAmountPlain(cash.amount, cash.code, {showSign: true});
}
