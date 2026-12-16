/**
 * The implied-rate chip of an imported pair (D3, plan 31_brimDegiro), as the editor's promote suggestion draws it.
 */
import {computeFxConversionInfo} from '$lib/features/fx/fxConversionHelper';
import {formatCurrencyPairHtml} from '$lib/utils/currency/currencyFormat';
import {formatFixed} from '$lib/utils/core/formatFixed';

/** `$ 🇺🇸 USD → EUR 🇪🇺 € @ 0.8554`: the rate the two amounts imply (|to| / |from|); empty when it cannot be computed. */
export function renderImpliedRateHtml(from: {code: string; amount: number}, to: {code: string; amount: number}): string {
    if (from.code === to.code) return '';
    const info = computeFxConversionInfo(from.amount, from.code, to.amount, to.code);
    if (!info) return '';
    return `<span class="inline-flex items-center gap-0.5 text-xs text-violet-600 dark:text-violet-400" data-testid="import-tx-pair-rate">${formatCurrencyPairHtml(info.base, info.quote, 'conversion')}<span class="font-mono">@ ${formatFixed(info.impliedRate, 4)}</span></span>`;
}
