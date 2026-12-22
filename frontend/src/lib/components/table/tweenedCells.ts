/**
 * The animated number cells of a table (DF-8h-5): a `TweenedCell` whose frames are compact — the currency's decimals, or
 * the first 2 significant digits of a smaller value — drawn from the double's decimal text (`floatDecimalText`), never a float's
 * rounding. The currency is drawn apart, and the whole value rides in `data-copy-text` when the compact form dropped
 * digits and privacy does not mask the amount: «Copy cell» and «Copy row» copy the value, never a frame.
 *
 * @module components/table/tweenedCells
 */

import {floatDecimalText} from '$lib/utils/core/formatFixed';
import {compactAmountCopyText, formatCompactCurrencyAmountNumber, type CurrencyAmountFormatOptions} from '$lib/utils/currency/currencyFormat';
import TweenedCell from './TweenedCell.svelte';

/**
 * An amount of a table, animated and compact. Personal unless `opts.sensitivity` says otherwise; `classes` style the
 * cell; `jumpKey` (the currency by default) makes a change of unit jump instead of tweening.
 */
export function tweenedAmountCell(value: number, code: string, opts: CurrencyAmountFormatOptions = {}, classes = '', jumpKey: string = code) {
    const text = floatDecimalText(value);
    const options = {...opts, currency: code};
    return {
        type: 'custom' as const,
        component: TweenedCell,
        props: {
            value,
            format: (shown: number) => formatCompactCurrencyAmountNumber(floatDecimalText(shown) ?? '0', options) ?? '—',
            currency: code,
            copyText: text === null ? null : compactAmountCopyText(text, options),
            jumpKey,
            class: `tabular-nums ${classes}`.trim(),
        },
    };
}
