<!--
  SourceIcon — the icon of a price or rate source, or of an import plugin: its own image, and the instance's generic
  source icon when that cannot load. Without an address it shows the generic one, so the caller asks first whether there
  is an icon to show. Every other attribute goes to the `<img>`.
-->
<script lang="ts">
    import type {HTMLImgAttributes} from 'svelte/elements';
    import FallbackImage from '$lib/components/ui/media/FallbackImage.svelte';
    import {GENERIC_SOURCE_ICON_URL} from '$lib/utils/icons/genericIcon';

    interface Props extends Omit<HTMLImgAttributes, 'src' | 'onerror'> {
        src: string | null | undefined;
    }

    let {src, ...rest}: Props = $props();
</script>

<FallbackImage {...rest} sources={[src, GENERIC_SOURCE_ICON_URL]} />
