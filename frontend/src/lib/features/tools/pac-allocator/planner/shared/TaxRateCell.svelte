<!--
  A rate of one Asset in the Tax table (F3b of project 67, the Rebalancer): the tax rate or the foreign withholding, in
  percent. It shows the prefilled value (`assetTax`) until the user writes one. A rate is public: privacy masks nothing.
-->
<script lang="ts">
    import ExactDecimalInput from '$lib/components/ui/input/ExactDecimalInput.svelte';
    import type {PlannerDraft} from '../draft.svelte';
    import {HOLD, INPUT} from '../ui';
    import {getPlannerProfile, testId} from '../profile';

    /** Read once, while the component is created: the Tool's profile. */
    const profile = getPlannerProfile();

    interface Props {
        draft: PlannerDraft;
        assetKey: string;
        field: 'ratePercent' | 'withholdingPercent';
        label: string;
    }

    let {draft, assetKey, field, label}: Props = $props();

    const value = $derived(draft.assetTax(assetKey)[field]);
</script>

<div class="flex items-center justify-end gap-1">
    <div class="w-24">
        <ExactDecimalInput
            {...HOLD}
            {value}
            step="1"
            max="100"
            className="{INPUT} text-right"
            ariaLabel={label}
            testid={testId(field === 'ratePercent' ? 'tax-rate' : 'tax-withholding', profile)}
            onchange={(next) => draft.setAssetTax(assetKey, field === 'ratePercent' ? {ratePercent: next} : {withholdingPercent: next})}
        />
    </div>
    <span class="text-xs text-lf-muted" aria-hidden="true">%</span>
</div>
