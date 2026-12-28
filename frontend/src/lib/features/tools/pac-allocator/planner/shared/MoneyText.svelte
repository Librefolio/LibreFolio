<!--
  A money amount in a table of the planner: where its column is too narrow it wraps and is never cut, and only between
  the number with its symbol and the flag with its code. The text is the formatter's, unchanged, alone or inside a
  sentence; the caller keeps its own element, test id and colour around it.
-->
<script lang="ts">
    import {moneyRuns} from './moneyText';

    interface Props {
        text: string;
        currency: string;
    }

    let {text, currency}: Props = $props();

    const runs = $derived(moneyRuns(text, currency));
</script>

<span class="break-normal whitespace-normal"
    >{#each runs as run, index (index)}{index ? ' ' : ''}{#if run.part}<span class="whitespace-nowrap" data-money-part={run.part}>{run.text}</span>{:else}{run.text}{/if}{/each}</span
>
