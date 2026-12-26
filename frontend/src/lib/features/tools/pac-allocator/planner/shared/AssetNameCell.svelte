<script lang="ts">
    import AssetNameLabel from '$lib/features/assets/AssetNameLabel.svelte';
    import NowLine, {type NowLineContent} from './NowLine.svelte';

    interface Props {
        label: string;
        iconUrl?: string | null;
        assetType?: string | null;
        /** «Now» under the name, in the targets table while its column is hidden (G5-1 of project 67). */
        now?: NowLineContent | null;
    }

    let {label, iconUrl = null, assetType = null, now = null}: Props = $props();
</script>

{#snippet nowLine()}
    {#if now}<NowLine {now} />{/if}
{/snippet}

<AssetNameLabel {label} {iconUrl} {assetType} below={now ? nowLine : undefined} />
