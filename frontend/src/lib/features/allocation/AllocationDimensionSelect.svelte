<!--
  AllocationDimensionSelect — the four things the allocation can be grouped by: Sector, Area, Type, Asset (lane 80, F3).
  Four buttons with an icon each at every width (86 ICONE, developer 02/12/2026): the icon and the name of `DIMENSION_FACE`,
  the same as the Dashboard's Allocation card. The names stay beside the icons while the four fit in the room the header gives
  them, measured (`ViewModeToggle` `fitLabels`), so a large phone keeps them; only the icons stay when they do not fit, and the
  name is still the button's name and its tooltip. The place must give it a width of its own (a `flex-1`).
  Test ids: `{testId}` (the group), `{testId}-{dimension}` (a button: `aria-pressed`), `{testId}-room` (`data-labels`).
-->
<script lang="ts">
    import {_} from '$lib/i18n';
    import ViewModeToggle from '$lib/components/ui/ViewModeToggle.svelte';
    import type {AllocationDimension} from './allocationQuery';
    import {ALLOCATION_DIMENSIONS} from './allocationView';
    import {DIMENSION_FACE} from './dimensionFace';

    interface Props {
        value: AllocationDimension;
        onchange: (next: AllocationDimension) => void;
        testId: string;
    }

    let {value, onchange, testId}: Props = $props();

    const options = $derived(ALLOCATION_DIMENSIONS.map((dimension) => ({value: dimension, icon: DIMENSION_FACE[dimension].icon, label: $_(DIMENSION_FACE[dimension].labelKey), testId: `${testId}-${dimension}`})));
</script>

<ViewModeToggle mode={value} {options} compact fitLabels groupLabel={$_('allocation.dimension.label')} {testId} onchange={(next) => onchange(next as AllocationDimension)} />
