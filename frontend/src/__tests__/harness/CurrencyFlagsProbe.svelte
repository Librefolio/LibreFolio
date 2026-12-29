<!--
  Test stand-in for a child that receives the two currency flags (the chart, the measure panel): it writes them as
  attributes, read through its template, so a test sees whether the parent passes a new value later.
-->
<script lang="ts">
    let {mainCurrencyFlag, displayCurrencyFlag}: {mainCurrencyFlag?: string; displayCurrencyFlag?: string} = $props();

    // What the asset page calls on the measure panel it binds.
    export function addPoint() {}
    export function clearMeasures() {}
</script>

<span data-testid="currency-flags-probe" data-main={mainCurrencyFlag ?? ''} data-display={displayCurrencyFlag ?? ''}></span>
