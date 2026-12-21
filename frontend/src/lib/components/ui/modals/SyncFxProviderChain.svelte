<!--
  SyncFxProviderChain — the providers that answered an FX result row, one badge per leg of the chain, «→» between them.
-->
<script lang="ts">
    import {getFxProviderIconUrl, parseProviderChain} from '$lib/utils/providerHelpers';
    import SyncProviderBadge from './SyncProviderBadge.svelte';

    interface Props {
        /** `provider_used` of the row: one provider, or a chain. */
        providerUsed: string;
    }

    let {providerUsed}: Props = $props();

    const chain = $derived(parseProviderChain(providerUsed));
</script>

<span class="flex items-center gap-0.5">
    {#each chain as prov, i}
        <SyncProviderBadge code={prov} iconUrl={getFxProviderIconUrl(prov)} />
        {#if i < chain.length - 1}
            <span class="text-lf-muted text-[8px]">→</span>
        {/if}
    {/each}
</span>
