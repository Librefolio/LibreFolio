<!--
  SyncProviderBadge — the provider of a sync result row: its icon when one is known, else its code.
-->
<script lang="ts">
    import {DEFAULT_PROVIDER_COLOR, PROVIDER_COLORS} from '$lib/utils/providerHelpers';

    interface Props {
        code: string;
        /** From the registry the code belongs to: asset providers and FX providers have their own. */
        iconUrl: string | null | undefined;
    }

    let {code, iconUrl}: Props = $props();
</script>

<span class="inline-flex items-center gap-0.5 px-1 py-0.5 text-[9px] font-medium rounded {PROVIDER_COLORS[code] ?? DEFAULT_PROVIDER_COLOR}" title={code}>
    {#if iconUrl}
        <img src={iconUrl} alt={code} class="w-3.5 h-3.5 rounded-sm object-contain" />
    {:else}
        {code}
    {/if}
</span>
