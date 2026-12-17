<!--
  The smallest component that owns an ECharts host, for `echartHost.test.ts`: the host is created while the component
  initialises, as a chart does, and handed to the test; its two runes are published on the element, so the test reads
  what a template reading them would show.
-->
<script lang="ts">
    import {createEChartHost, type EChartHost, type EChartHostOptions} from '../echartHost.svelte';

    let {options, onhost}: {options: EChartHostOptions; onhost: (host: EChartHost) => void} = $props();

    // svelte-ignore state_referenced_locally
    const host = createEChartHost(options);
    // svelte-ignore state_referenced_locally
    onhost(host);
</script>

<div data-testid="echart-host" data-dark={String(host.dark)} data-colors-revision={host.colorsRevision}></div>
