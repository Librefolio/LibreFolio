<!--
  CurrencyAmount — one money amount through the D8 formatter, rendered in runes mode.

  For legacy-mode parents. A legacy template compiles a function call inside an
  expression to `$.untrack(() => …)`, tracking only the values the expression names —
  so `{@html formatCurrencyAmountHtml(…)}` written directly in a legacy component never
  sees the privacy flag that `maskable` reads inside the call. The amount keeps the
  state it had at mount: turned on in place, privacy leaves it in the clear; turned off,
  it stays masked (R20, measured 2026-09-24 on the brokers list and on broker detail).

  In runes mode the same call is tracked through, so the same markup follows the toggle
  both ways. Prefer migrating a legacy parent to runes when it is small; use this where
  it is not.

  `tweened` (ANIM, 01/12/2026): the amount moves to a new value instead of jumping (`TweenedValue`, so it starts at its
  value under a page's hydration context and follows «reduce motion»). It reads as the formatter's markup: the amount
  (`formatCurrencyAmountNumber`) in `.currency-amount`, then the currency of `formatCurrencyCodeHtml` (symbol, flag, code).
-->
<script lang="ts">
    import TweenedValue from '$lib/components/ui/TweenedValue.svelte';
    import {formatCurrencyAmountHtml, formatCurrencyAmountNumber, formatCurrencyCodeHtml, type CurrencyAmountFormatOptions} from '$lib/utils/currency/currencyFormat';

    interface Props {
        amount: number;
        code: string;
        options?: CurrencyAmountFormatOptions;
        /** The amount moves to a new value instead of jumping. */
        tweened?: boolean;
    }

    let {amount, code, options = {}, tweened = false}: Props = $props();
</script>

{#if tweened}<span class="currency-amount"><TweenedValue value={amount} format={(v) => formatCurrencyAmountNumber(v, options)} /></span> {@html formatCurrencyCodeHtml(code)}{:else}{@html formatCurrencyAmountHtml(amount, code, options)}{/if}
