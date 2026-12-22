<!--
  TrendFigure — a change drawn with an arrow: the arrow says the direction, so the figure beside it has no sign
  («▲ 1.23%», «▼ 1.23%»; the rule is in the design-system skill, «Gain and loss»). A change without an arrow keeps its + or −.

  The arrow is not read out: a screen reader gets the word after the figure («1.23% rising»), and nothing at zero. The word
  stays outside the figure's element, so what carries the test id holds only what is seen. The caller formats the figure
  from the absolute value and gives the colour (`signTone`); `data-direction` publishes the direction.
-->
<script lang="ts">
    import type {ComponentType} from 'svelte';
    import type {HTMLAttributes} from 'svelte/elements';
    import {_ as t} from '$lib/i18n';

    /** The rest (test id, colour, size, `data-*`) lands on the figure's element. */
    interface Props extends HTMLAttributes<HTMLSpanElement> {
        /** The signed change: only its direction is read here. */
        value: number;
        /** The figure as shown, with no sign. */
        text: string;
        /** Icons in place of ▲ and ▼. */
        icons?: {up: ComponentType; down: ComponentType};
    }

    let {value, text, icons, ...rest}: Props = $props();

    const direction = $derived(value > 0 ? 'up' : value < 0 ? 'down' : 'flat');
    const ArrowIcon = $derived(direction === 'down' ? icons?.down : icons?.up);
</script>

<span {...rest} data-direction={direction}>
    {#if ArrowIcon}<ArrowIcon size={12} aria-hidden="true" />{:else}<span aria-hidden="true">{direction === 'down' ? '▼' : '▲'}</span>{/if}
    {text}
</span>
{#if direction !== 'flat'}<span class="sr-only">{$t(direction === 'up' ? 'trend.up' : 'trend.down')}</span>{/if}
