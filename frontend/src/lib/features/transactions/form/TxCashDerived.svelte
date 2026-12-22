<!--
  TxCashDerived — the other value of a trade, under the amount field and in place of the sign hint (#47, FB-16).

  Read as a unit price, the field's number gives a total: «= 1,000.80 in total». Read as the total, it gives a unit price:
  «= 83.40 per unit» (per `base` units for an asset quoted on a base other than 1, a bond on 100). The value is the exact decimal
  the form calculated (`data-value`); the text only localises it. In view mode the unit price is shown, so a saved trade reads in
  both forms.
-->
<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import {formatExactDecimal} from '$lib/utils/core/formatFixed';
    import {NO_DECIMAL_CAP} from '$lib/utils/core/parseDecimalInput';
    import {cldrCurrencyDigits} from '$lib/utils/currency/currencyDigits';

    interface Props {
        /** What is shown: the total, or the unit price. */
        mode: 'total' | 'unit_price';
        /** The calculated value, a plain decimal. */
        value: string;
        /** The asset's `quote_base_quantity`, for the unit price's «per N units». */
        base: number;
        /** The currency of the cash: its decimals are the least shown (two when absent). */
        currency?: string;
    }

    let {mode, value, base, currency}: Props = $props();

    // Every digit of the computed value (DF-8: no decimal limit, 15 significant digits); at least the currency's, as money
    // is read.
    let shown = $derived(formatExactDecimal(value, {minFrac: currency ? cldrCurrencyDigits(currency) : 2, maxFrac: NO_DECIMAL_CAP}));
</script>

<span class="text-[10px] text-lf-muted" data-testid="tx-form-cash-derived" data-mode={mode} data-value={value}>
    {mode === 'total' ? $t('transactions.form.entryDerivedTotal', {values: {value: shown}}) : $t('transactions.form.entryDerivedUnit', {values: {value: shown, base}})}
</span>
