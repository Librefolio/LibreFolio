<!--
  The «Value» cell of a position (F3b of project 67, the Rebalancer, D3): the quantity × the Asset's price, in the price's
  currency, following both while they are typed (`positionValue`). «—» without a price. Personal, as the quantity is:
  masked in privacy mode (`formatPlannerMoneyPlain`).
-->
<script lang="ts">
    import type {PlannerDraft} from '../draft.svelte';
    import MoneyText from './MoneyText.svelte';
    import {formatPlannerMoneyPlain} from '../format';
    import {positionValue} from '../positionValue';
    import {getPlannerProfile, testId} from '../profile';

    /** Read once, while the component is created: the Tool's profile. */
    const profile = getPlannerProfile();

    interface Props {
        draft: PlannerDraft;
        positionKey: string;
    }

    let {draft, positionKey}: Props = $props();

    const position = $derived(draft.data.positions.find((item) => item.key === positionKey));
    const price = $derived(position ? draft.asset(position.assetKey)?.price : null);
    const value = $derived(position ? positionValue(position.quantity, price) : null);
</script>

{#if position}
    {@const currency = price?.currency ?? draft.data.valuationCurrency}
    <span class="font-mono text-lf-primary" data-testid={testId('position-value', profile)} data-position-key={positionKey}><MoneyText text={formatPlannerMoneyPlain(value, currency, {minorUnit: true})} {currency} /></span>
{/if}
