<!--
  The open calendar of DateRangePicker: two months side by side (stacked on a narrow viewport). With
  `usePortal` it moves to document.body; otherwise it sits in place. The picker owns the range, the pending day, the
  position and the closing (a click outside: no backdrop since FS-P3); this only draws.
-->
<script lang="ts">
    import {_} from '$lib/i18n';
    import {portal} from '$lib/actions/portal';
    import CalendarMonth, {type CalendarHighlights} from './CalendarMonth.svelte';
    import type {CalendarPair} from './calendarPair.svelte';

    interface Props {
        /** The two months on screen and their navigation. */
        pair: CalendarPair;
        weekdayLabels: string[];
        monthLabels: string[];
        highlights: CalendarHighlights;
        allowFuture: boolean;
        /** One column instead of two (viewport too narrow). */
        singleColumn: boolean;
        /** Position of the popover, computed by the picker from its fields and the panel's height. */
        popoverStyle: string;
        /** The panel, for the picker to measure. */
        panelEl?: HTMLElement | null;
        usePortal: boolean;
        /** A first day has been picked and the second one is awaited. */
        awaitingSecondDate: boolean;
        onDayClick: (iso: string) => void;
        onDayHover: (iso: string) => void;
    }

    let {pair, weekdayLabels, monthLabels, highlights, allowFuture, singleColumn, popoverStyle, panelEl = $bindable(null), usePortal, awaitingSecondDate, onDayClick, onDayHover}: Props = $props();
</script>

{#snippet panel()}
    <div bind:this={panelEl} class="drp-popover bg-lf-card rounded-xl shadow-2xl shadow-lf-shadow border border-lf-raised p-4 overflow-y-auto" style={popoverStyle} data-testid="date-range-popover">
        <div class="flex {singleColumn ? 'flex-col' : 'flex-row'} gap-4 justify-center">
            <CalendarMonth
                year={pair.leftYear}
                month={pair.leftMonth}
                {weekdayLabels}
                {monthLabels}
                {onDayClick}
                {onDayHover}
                onPrevMonth={pair.leftPrevMonth}
                onNextMonth={pair.leftNextMonth}
                onSetMonth={pair.setLeftMonth}
                onSetYear={pair.setLeftYear}
                onGoToToday={pair.goToTodayLeft}
                {highlights}
                {allowFuture}
            />
            <div class="{singleColumn ? 'hidden' : 'block'} w-px bg-lf-subtle self-stretch"></div>
            <CalendarMonth
                year={pair.rightYear}
                month={pair.rightMonth}
                {weekdayLabels}
                {monthLabels}
                {onDayClick}
                {onDayHover}
                onPrevMonth={pair.rightPrevMonth}
                onNextMonth={pair.rightNextMonth}
                onSetMonth={pair.setRightMonth}
                onSetYear={pair.setRightYear}
                onGoToToday={pair.goToTodayRight}
                {highlights}
                {allowFuture}
            />
        </div>
        {#if awaitingSecondDate}
            <div class="mt-3 text-xs text-center text-lf-muted">
                {$_('datePicker.selectSecondDate')}
            </div>
        {/if}
    </div>
{/snippet}

{#if usePortal}
    <div use:portal>
        {@render panel()}
    </div>
{:else}
    {@render panel()}
{/if}
