<!--
  The «Quantity» cell of a position (F3a of project 67, the Rebalancer): the planning quantity, the user's to change. PN-R2B:
  where it comes from is an icon inside the field, always in the same place (copied from LibreFolio, with a tooltip); once
  changed it becomes a yellow arrow that brings the copied quantity back. Writes the draft directly, as the targets table's
  cells do. A quantity held is personal: with privacy on the field gives way to the masked quantity
  (`formatPlannerQuantity`), with no icon, and it is editable again once privacy is off.
-->
<script lang="ts">
    import {Copy, Undo2} from 'lucide-svelte';
    import {t} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import Tooltip from '$lib/components/ui/feedback/Tooltip.svelte';
    import {isPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
    import ExactDecimalInput from '$lib/components/ui/input/ExactDecimalInput.svelte';
    import {positionIsCopied, type PlannerDraft} from '../draft.svelte';
    import {formatPlannerQuantity} from '../format';
    import {HOLD, INPUT} from '../ui';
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
</script>

{#if position}
    {@const modified = !positionIsCopied(position)}
    <div class="flex items-center justify-end" data-testid={testId('position-quantity-cell', profile)} data-position-key={positionKey}>
        {#if isPrivacyEnabled()}
            <span class="font-mono text-lf-primary" data-testid={testId('position-quantity-masked', profile)}>{formatPlannerQuantity(position.quantity)}</span>
        {:else}
            <div class="relative w-32">
                <!-- A fixed slot at the field's left edge: an error line below the input moves nothing. -->
                <span class="absolute top-1.5 left-1 z-10 flex h-6.5 w-6.5 items-center justify-center text-lf-muted" data-testid={testId('position-origin', profile)} data-origin="copied" data-modified={modified ? 'true' : 'false'}>
                    {#if modified}
                        <Button
                            variant="chip"
                            tone="warning"
                            size="xs"
                            display="icon"
                            dense
                            icon={Undo2}
                            label={$t('tools.portfolioRebalancer.planner.positions.quantityRestore')}
                            help={$t('tools.portfolioRebalancer.planner.positions.quantityModified', {values: {quantity: formatPlannerQuantity(position.copiedQuantity)}})}
                            data-testid={testId('position-quantity-restore', profile)}
                            onclick={() => (position.quantity = position.copiedQuantity)}
                        />
                    {:else}
                        <Tooltip text={$t('tools.portfolioRebalancer.planner.positions.quantityCopied')}>
                            <span role="img" aria-label={$t('tools.portfolioRebalancer.planner.positions.quantityCopied')}><Copy size={14} aria-hidden="true" /></span>
                        </Tooltip>
                    {/if}
                </span>
                <ExactDecimalInput
                    value={position.quantity}
                    step="1"
                    {...HOLD}
                    className="{INPUT} pl-9 text-right"
                    ariaLabel={$t('tools.portfolioRebalancer.planner.positions.quantityLabel', {values: {asset: assetLabel, broker: position.brokerName}})}
                    testid={testId('position-quantity', profile)}
                    onchange={(value) => {
                        position.quantity = value;
                    }}
                />
            </div>
        {/if}
    </div>
{/if}
