<!--
  TxEntryModeToggle — «Total / Unit price» (#47, FB-16): how the number written in the amount field is read.

  Two radios on the label row of the amount, so the form stays amount + currency. The selector only says what the number
  means: the amount field never changes its text, the form calculates the other value (`txTradeAmount.ts`) and shows it under
  the field (`TxCashDerived`). The total is what is saved, whichever reading is on.
-->
<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import type {TradeAmountDriver} from './txTradeAmount';

    interface Props {
        /** How the number is read: the checked radio. */
        mode: TradeAmountDriver;
        onModeChange: (mode: TradeAmountDriver) => void;
    }

    let {mode, onModeChange}: Props = $props();

    /** A choice of two values (85 BTN-4): radios in a named radiogroup; `aria-checked` says which one is on. */
    const RADIO = 'px-1.5 py-0.5 rounded cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-lf-focus';
    const ON = 'bg-lf-selected text-lf-link font-medium';
    const OFF = 'text-lf-muted hover:text-lf-secondary';
</script>

<span class="flex items-center gap-1 text-[10px]" role="radiogroup" aria-label={$t('transactions.form.entryModeLabel')} data-testid="tx-form-entry-mode">
    <button type="button" role="radio" class="{RADIO} {mode === 'amount' ? ON : OFF}" aria-checked={mode === 'amount'} onclick={() => onModeChange('amount')} data-testid="tx-form-entry-mode-amount">{$t('transactions.form.entryModeAmount')}</button>
    <span class="text-lf-muted" aria-hidden="true">|</span>
    <button type="button" role="radio" class="{RADIO} {mode === 'unit_price' ? ON : OFF}" aria-checked={mode === 'unit_price'} onclick={() => onModeChange('unit_price')} data-testid="tx-form-entry-mode-unit-price">{$t('transactions.form.entryModeUnitPrice')}</button>
</span>
