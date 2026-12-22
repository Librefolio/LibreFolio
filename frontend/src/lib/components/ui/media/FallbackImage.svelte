<!--
  FallbackImage — an image with a chain of addresses: it shows the first, moves to the next when one cannot load, and
  draws nothing once the chain is spent (with `keepPlace`: an invisible box, so what holds it keeps its shape). Every
  other attribute goes to the `<img>`.
-->
<script lang="ts">
    import type {HTMLImgAttributes} from 'svelte/elements';

    interface Props extends Omit<HTMLImgAttributes, 'src' | 'onerror'> {
        /** The addresses to try, in order; an empty one is skipped. */
        sources: ReadonlyArray<string | null | undefined>;
        /** Once the chain is spent, hide the image instead of removing it. */
        keepPlace?: boolean;
    }

    let {sources, alt = '', keepPlace = false, ...rest}: Props = $props();

    // By address, not by position: new sources start fresh by themselves.
    let failed = $state<string[]>([]);
    const shown = $derived(sources.find((source): source is string => !!source && !failed.includes(source)));
    // A spent chain that keeps its place stays on its last address: the same element, nothing asked again.
    const address = $derived(shown ?? (keepPlace ? [...sources].reverse().find((source): source is string => !!source) : undefined));

    function handleError(event: Event) {
        const address = (event.currentTarget as HTMLImageElement).getAttribute('src');
        if (address && !failed.includes(address)) failed = [...failed, address];
    }
</script>

{#if address}
    <img {...rest} src={address} {alt} style:visibility={shown ? undefined : 'hidden'} onerror={handleError} />
{/if}
