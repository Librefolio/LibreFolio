<!-- A page as the period sees it: the shared controller and the real picker, bound as the pages bind them. -->
<script lang="ts">
    import {onMount, untrack} from 'svelte';
    import DateRangePicker from '$lib/components/ui/date/DateRangePicker.svelte';
    import {createDateRangeController, type DateRangeController} from '$lib/features/dashboard/dateRangeController.svelte';

    interface Props {
        onperiod: (start: string, end: string) => void;
        onready: (controller: DateRangeController) => void;
    }
    let {onperiod, onready}: Props = $props();

    const dateRange = createDateRangeController((start, end) => onperiod(start, end));
    untrack(() => onready(dateRange));
    onMount(() => dateRange.followToday());
</script>

<DateRangePicker bind:activePreset={dateRange.activePreset} bind:customWindow={dateRange.customWindow} bind:drafting={dateRange.drafting} bind:end={dateRange.end} bind:start={dateRange.displayStart} compact={true} onchange={dateRange.onDateRangeChange} />
