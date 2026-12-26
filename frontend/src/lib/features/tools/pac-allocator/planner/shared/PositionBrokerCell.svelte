<!--
  A position's Broker (the Rebalancer's positions, R1-D of project 67; R2 of release 1.5): on one line, the Broker's icon,
  on a shared account the user's share as the Broker page's badge with the role's icon, and the name, which scrolls when
  it does not fit (`MarqueeName`). A whole account (share 1) has no badge.
-->
<script lang="ts">
    import BrokerQuotaBadge from '$lib/features/brokers/BrokerQuotaBadge.svelte';
    import MarqueeName from '$lib/components/ui/display/MarqueeName.svelte';
    import type {DraftBroker} from '../draft.svelte';
    import PlannerBrokerIcon from './PlannerBrokerIcon.svelte';
    import {getPlannerProfile, testId} from '../profile';

    interface Props {
        name: string;
        /** The position's own facts of its Broker, for the icon: there even when the Broker left the draft. */
        broker: Pick<DraftBroker, 'sourceBrokerId' | 'iconUrl' | 'fundingOnly'>;
        positionKey: string;
        /** The user's role on the account; null when the copy did not say. */
        role: string | null;
        /** The share as shown («40%», «33,33%»), null for a whole account. */
        share: string | null;
        /** The share in words, the badge's hover text. */
        shareTitle: string;
    }

    let {name, broker, positionKey, role, share, shareTitle}: Props = $props();

    /** Read once, while the component is created: the Tool's profile. */
    const profile = getPlannerProfile();
</script>

<span class="flex min-w-0 max-w-full items-center gap-2" data-testid={testId('position-broker', profile)}>
    <span class="flex shrink-0" data-testid={testId('position-broker-icon', profile)}><PlannerBrokerIcon {broker} size={24} /></span>
    {#if share !== null}
        <BrokerQuotaBadge {role} {share} size={12} title={shareTitle} testid={testId('position-quota', profile)} data-position-key={positionKey} />
    {/if}
    <span class="flex min-w-0 flex-1" data-testid={testId('position-broker-name', profile)}><MarqueeName text={name} /></span>
</span>
