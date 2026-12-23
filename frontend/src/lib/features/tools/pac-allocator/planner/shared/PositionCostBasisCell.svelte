<!--
  The «Average cost» cell of a position (F3b of project 67, the Rebalancer, M7): LibreFolio's cost of one unit, the user's
  to correct, with «Auto | Manual» to the right of the field, always shown. Typing makes it «Manual»; «Auto» brings back the
  copied cost. It is in the plan's valuation currency: the planner converts nothing, so a cost kept in another currency
  leaves the field empty. A cost paid is personal: with privacy on the field gives way to the masked amount.
-->
<script lang="ts">
    import {t} from '$lib/i18n';
    import {isPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
    import ExactDecimalInput from '$lib/components/ui/input/ExactDecimalInput.svelte';
    import {costBasisIsManual, positionCostBasis, type PlannerDraft} from '../draft.svelte';
    import {formatPlannerMoneyPlain} from '../format';
    import {INPUT} from '../ui';
    import AutoManualToggle from './AutoManualToggle.svelte';
    import CurrencyCode from './CurrencyCode.svelte';
    import {getPlannerProfile, testId} from '../profile';

    /** Read once, while the component is created: the Tool's profile. */
    const profile = getPlannerProfile();

    interface Props {
        draft: PlannerDraft;
        positionKey: string;
        assetLabel: string;
    }

    let {draft, positionKey, assetLabel}: Props = $props();

    const position = $derived(draft.data.positions.find((item) => item.key === positionKey));
    const currency = $derived(draft.data.valuationCurrency);
    const amount = $derived(position ? positionCostBasis(position, currency) : '');
    const manual = $derived(position ? costBasisIsManual(position, currency) : false);
    const label = $derived($t('tools.portfolioRebalancer.planner.positions.costBasisLabel', {values: {asset: assetLabel, broker: position?.brokerName ?? ''}}));
</script>

{#if position}
    <!-- One row: «Auto | Manual» stays to the right of the field (M7), the column is wide enough for both. -->
    <div class="flex items-center justify-end gap-1.5 whitespace-nowrap" data-testid={testId('position-cost-cell', profile)} data-position-key={positionKey} data-mode={manual ? 'manual' : 'auto'}>
        {#if isPrivacyEnabled()}
            <span class="font-mono text-lf-primary" data-testid={testId('position-cost-masked', profile)}>{formatPlannerMoneyPlain(amount || null, currency)}</span>
        {:else}
            <div class="w-28">
                <ExactDecimalInput
                    value={amount}
                    step="0.01"
                    className="{INPUT} text-right"
                    ariaLabel={label}
                    testid={testId('position-cost', profile)}
                    onchange={(value) => {
                        position.typedCostBasis = {amount: value, currency};
                    }}
                />
            </div>
            <span class="text-xs text-lf-muted"><CurrencyCode code={currency} /></span>
        {/if}
        <AutoManualToggle
            {manual}
            {label}
            testid={testId('position-cost-mode', profile)}
            onchange={(next) => {
                position.typedCostBasis = next ? {amount, currency} : null;
            }}
        />
    </div>
{/if}
