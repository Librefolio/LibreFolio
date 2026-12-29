<!--
  A money amount in a table of the planner: where its column is too narrow it wraps and is never cut, between the number
  with its symbol and the flag with its code. Only where the number with its symbol is alone wider than the cell, that
  half breaks too: before the symbol, or inside the number when the number alone does not fit. The text is the
  formatter's, unchanged, alone or inside a sentence; the caller keeps its own element, test id and colour around it.
-->
<script lang="ts">
    import {moneyRuns} from './moneyText';

    interface Props {
        text: string;
        currency: string;
    }

    let {text, currency}: Props = $props();

    /** An inline block moves to the next line whole, and breaks inside only when it cannot fit a line of its own. */
    const PART = {amount: 'inline-block max-w-full [overflow-wrap:anywhere]', currency: 'whitespace-nowrap'} as const;

    const runs = $derived(moneyRuns(text, currency));
</script>

<span class="break-normal whitespace-normal"
    >{#each runs as run, index (index)}{index ? ' ' : ''}{#if run.part}<span class={PART[run.part]} data-money-part={run.part}>{run.text}</span>{:else}{run.text}{/if}{/each}</span
>
