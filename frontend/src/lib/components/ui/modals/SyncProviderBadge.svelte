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

    // An icon that cannot load gives way to the code, as when the source has none.
    let failedIcon = $state<string | null>(null);
</script>

<span class="inline-flex items-center gap-0.5 px-1 py-0.5 text-[9px] font-medium rounded {PROVIDER_COLORS[code] ?? DEFAULT_PROVIDER_COLOR}" title={code}>
    {#if iconUrl && failedIcon !== iconUrl}
        <img src={iconUrl} alt={code} class="w-3.5 h-3.5 rounded-sm object-contain" onerror={() => (failedIcon = iconUrl)} />
    {:else}
        {code}
    {/if}
</span>
