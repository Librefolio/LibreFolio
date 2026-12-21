<!--
  The smallest component that owns an ECharts host, for `echartHost.test.ts`: the host is created while the component
  initialises, as a chart does, and handed to the test; its two runes are published on the element, so the test reads
  what a template reading them would show.
-->
<script lang="ts">
    import {untrack} from 'svelte';
    import {createEChartHost, type EChartHost, type EChartHostOptions} from '../echartHost.svelte';

    let {options, onhost}: {options: EChartHostOptions; onhost: (host: EChartHost) => void} = $props();

    // Made once, with the props of the first render, as a chart makes its host: read untracked, inside a function, so
    // neither the compiler nor svelte-check reports a reference that "only captures the initial value".
    const host = untrack(() => {
        const made = createEChartHost(options);
        onhost(made);
        return made;
    });
</script>

<div data-testid="echart-host" data-dark={String(host.dark)} data-colors-revision={host.colorsRevision}></div>
