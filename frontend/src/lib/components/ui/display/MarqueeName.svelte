<!--
  R11.6: a name inside a table cell. When it does not fit, it ends with an ellipsis and scrolls by
  itself (the project marquee, `scrollOnOverflow`); the full text is then also in the tooltip.
  C21 (67 BTN-1): the tooltip only while the name is not all in view, measured on the still container — the span whose
  box stays put while the text scrolls inside it (`scrollWidth` against `clientWidth`), never on the moving text.
-->
<script lang="ts">
    import {scrollOnOverflow} from '$lib/actions/scrollOnOverflow';
    import {overflowScrollTextClass} from '$lib/utils/overflowScroll';

    interface Props {
        text: string;
    }

    let {text}: Props = $props();

    let box = $state<HTMLElement | undefined>(undefined);
    let cut = $state(false);

    $effect(() => {
        const node = box;
        if (!node) return;
        void text;
        const measure = () => (cut = node.scrollWidth > node.clientWidth + 1);
        measure();
        if (typeof ResizeObserver === 'undefined') return;
        const observer = new ResizeObserver(measure);
        observer.observe(node);
        return () => observer.disconnect();
    });
</script>

<span bind:this={box} use:scrollOnOverflow class="{overflowScrollTextClass} font-medium text-lf-primary" title={cut ? text : undefined}>{text}</span>
