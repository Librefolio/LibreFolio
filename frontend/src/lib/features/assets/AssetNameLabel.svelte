<!--
  AssetNameLabel — an asset inside a table cell: its icon and its name, which scrolls by itself when it does not fit
  (`MarqueeName`). `below` puts a second line under the name.
-->
<script lang="ts">
    import type {Snippet} from 'svelte';
    import MarqueeName from '$lib/components/ui/display/MarqueeName.svelte';
    import AssetIcon from './AssetIcon.svelte';

    interface Props {
        label: string;
        iconUrl?: string | null;
        assetType?: string | null;
        below?: Snippet;
    }

    let {label, iconUrl = null, assetType = null, below}: Props = $props();
</script>

<span class="flex min-w-0 items-center gap-2">
    <AssetIcon {iconUrl} {assetType} altText="" size="sm" />
    {#if below}
        <span class="flex min-w-0 flex-col">
            <MarqueeName text={label} />
            {@render below()}
        </span>
    {:else}
        <MarqueeName text={label} />
    {/if}
</span>
