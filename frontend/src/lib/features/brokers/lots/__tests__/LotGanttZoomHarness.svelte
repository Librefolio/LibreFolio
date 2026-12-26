<!--
  Test host of LotGanttChart: it changes the shared zoom window and nothing else, as the Lots panel does when the price
  chart is zoomed. A testing-library `rerender` replaces every prop at once, which redraws the whole chart and hides
  what the chart does with the window alone.
-->
<script lang="ts">
    import type {ComponentProps} from 'svelte';
    import LotGanttChart from '../LotGanttChart.svelte';

    let {chart}: {chart: ComponentProps<typeof LotGanttChart>} = $props();

    let zoom = $state<{start: number | null; end: number | null}>({start: null, end: null});

    export function zoomTo(start: number | null, end: number | null): void {
        zoom = {start, end};
    }
</script>

<LotGanttChart {...chart} externalZoomStart={zoom.start} externalZoomEnd={zoom.end} />
