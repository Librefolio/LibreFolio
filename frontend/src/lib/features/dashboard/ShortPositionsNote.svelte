<!--
  ShortPositionsNote — what is sold short has no slice in a pie: this line under it says what is owed, the backend's
  total and each asset by name (SH-5 of release 1.5). No arithmetic here: a total that is not known reads «—».
-->
<script lang="ts">
    import {_} from '$lib/i18n';
    import {formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';

    interface Props {
        /** `short_positions` of a summary or of an allocation answer; `null` or absent without shorts. */
        shorts?: {total: string | null; items?: ReadonlyArray<{asset_id: number; name: string}>} | null;
        currency: string;
        testId: string;
    }

    let {shorts = null, currency, testId}: Props = $props();

    const amount = $derived.by(() => {
        const total = shorts?.total == null ? Number.NaN : parseFloat(shorts.total);
        return Number.isFinite(total) ? formatCurrencyAmountPlain(total, currency, {sensitivity: 'personal'}) : '—';
    });
</script>

{#if shorts}
    <p class="flex flex-wrap items-center justify-center gap-x-1.5 gap-y-1 text-xs text-lf-muted" data-testid={testId}>
        <span>{$_('dashboard.allocationShorts', {values: {amount}})}</span>
        <span aria-hidden="true">·</span>
        {#each shorts.items ?? [] as item (item.asset_id)}
            <span class="rounded-full border border-lf-subtle bg-lf-panel px-2 text-lf-secondary" data-asset-id={item.asset_id}>{item.name}</span>
        {/each}
    </p>
{/if}
