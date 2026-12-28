<!--
  PortfolioViewStub — test-only stand-in for PortfolioView (Vitest + jsdom).

  The broker page hands the view its own pieces as snippets and reads nothing back but `refresh()`. The real view brings
  the report, the charts and the tables with it; this one only draws the snippets the way the view places them, so a test
  of the page reads the page's own decisions. The contract it mimics: `extraLoad` runs on mount and at `refresh()`,
  `onFirstLoaded` follows the first one, and `gate` stands in place of the toolbar and the tabs while `gated`.

  `data-broker` publishes the `broker` prop (JSON), which the real view hands to its panels.
-->
<script lang="ts">
    import {onMount, type Snippet} from 'svelte';

    interface Props {
        scope?: unknown;
        broker?: unknown;
        gated?: boolean;
        extraLoad?: () => Promise<unknown>;
        onFirstLoaded?: () => void;
        header?: Snippet;
        gate?: Snippet;
        actionsBefore?: Snippet<[{showActionLabels: boolean}]>;
        infoTab?: Snippet;
        transactionsBar?: Snippet<[{table: undefined; period: {start: string; end: string}; brokerIds: number[]}]>;
        transactionsWriter?: unknown;
        transactionsTable?: unknown;
    }

    let {broker = null, gated = false, extraLoad, onFirstLoaded, header, gate, actionsBefore, infoTab, transactionsBar, transactionsTable = $bindable()}: Props = $props();

    export async function refresh() {
        await extraLoad?.();
    }

    onMount(async () => {
        await extraLoad?.();
        onFirstLoaded?.();
    });
</script>

<div data-testid="portfolio-view-stub" data-gated={gated ? 'true' : 'false'} data-broker={JSON.stringify(broker)}>
    {@render header?.()}
    {#if gated}
        <div data-testid="stub-gate">{@render gate?.()}</div>
    {:else}
        {@render actionsBefore?.({showActionLabels: true})}
        {@render transactionsBar?.({table: undefined, period: {start: '2026-01-01', end: '2026-02-01'}, brokerIds: []})}
        {@render infoTab?.()}
    {/if}
</div>
