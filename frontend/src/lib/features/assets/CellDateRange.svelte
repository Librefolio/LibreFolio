<!--
  CellDateRange — Date range picker embedded directly in DataTable cells.

  For normal periods: renders DateRangePicker inline (stacked 2-row trigger).
  Clicking opens the dual calendar directly — 1 click, not 2.
  Uses usePortal to escape table stacking context.

  For late interest row: shows "⚡ Late (+Nd grace → ∞)" with grace days popover.

  Props:
  - start / end: ISO YYYY-MM-DD
  - disabled: disable editing
  - isLateInterest: special display mode
  - graceDays: grace period for late interest
  - onchange: callback for date changes
  - onGraceDaysChange: callback for grace days changes
-->
<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import {Button} from '$lib/components/ui/button';
    import DateRangePicker from '$lib/components/ui/date/DateRangePicker.svelte';

    import {numericArrows} from '$lib/actions/numericArrows';
    import {portal} from '$lib/actions/portal';
    import {dismissOnOutsideClick, followViewport, placeAgainst} from '$lib/utils/layout/anchoredPanel';
    interface Props {
        start: string;
        end: string;
        disabled?: boolean;
        isLateInterest?: boolean;
        graceDays?: number;
        onchange?: (start: string, end: string) => void;
        onGraceDaysChange?: (days: number) => void;
    }

    let {start, end, disabled = false, isLateInterest = false, graceDays = 0, onchange, onGraceDaysChange}: Props = $props();

    let showGracePopover = $state(false);
    let anchorEl: HTMLElement | undefined = $state();
    let gracePopoverStyle = $state('');
    let localGraceDays = $state(0);
    let localY = $state(0);
    let localM = $state(0);
    let localD = $state(0);

    function daysToYMD(total: number) {
        const y = Math.floor(total / 365);
        const rem = total % 365;
        const m = Math.floor(rem / 30);
        const d = rem % 30;
        return {y, m, d};
    }

    function ymdToDays(y: number, m: number, d: number) {
        return y * 365 + m * 30 + d;
    }

    // Sync graceDays from parent
    $effect(() => {
        localGraceDays = graceDays;
        const ymd = daysToYMD(graceDays);
        localY = ymd.y;
        localM = ymd.m;
        localD = ymd.d;
    });

    /** The grace popover's size for its placement: at least 260 px wide, about 200 high (estimated, not measured). */
    const GRACE_POPOVER = {width: 260, height: 200};

    /**
     * The placement engine (FS-P3): 4 px under the trigger while the popover fits there, else 4 px over it; its left
     * edge on the trigger's; 4 px from every viewport edge. It follows the trigger on scroll and resize: without the
     * backdrop the table under it scrolls.
     */
    function placeGracePopover() {
        if (!anchorEl) return;
        const placed = placeAgainst(anchorEl, null, {side: 'bottom', flip: 'fit', fallback: 'top', gap: 4, margin: 4, clampMain: true}, GRACE_POPOVER);
        gracePopoverStyle = `position:fixed;top:${placed.top}px;left:${placed.left}px;z-index:99999;`;
    }

    function openGracePopover() {
        if (disabled || !anchorEl) return;
        placeGracePopover();
        showGracePopover = true;
    }

    $effect(() => {
        if (!showGracePopover) return;
        return followViewport(placeGracePopover);
    });

    // A click outside the popover closes it and goes no further, the trigger's included: what its full-screen backdrop
    // did (FS-P3).
    let gracePopoverEl: HTMLDivElement | undefined = $state();
    $effect(() => {
        if (!showGracePopover) return;
        return dismissOnOutsideClick(
            (el) => !!gracePopoverEl?.contains(el),
            () => (showGracePopover = false),
        );
    });

    function handleDateChange(newStart: string, newEnd: string) {
        onchange?.(newStart, newEnd);
    }

    function handleGraceDaysBlur() {
        const clamped = Math.max(0, Math.round(localGraceDays));
        localGraceDays = clamped;
        const ymd = daysToYMD(clamped);
        localY = ymd.y;
        localM = ymd.m;
        localD = ymd.d;
        onGraceDaysChange?.(clamped);
    }

    function handleYMDBlur() {
        const y = Math.max(0, Math.round(localY || 0));
        const m = Math.max(0, Math.round(localM || 0));
        const d = Math.max(0, Math.round(localD || 0));
        localY = y;
        localM = m;
        localD = d;
        const total = ymdToDays(y, m, d);
        localGraceDays = total;
        onGraceDaysChange?.(total);
    }

    function handleKeydown(e: KeyboardEvent) {
        if (e.key === 'Escape') showGracePopover = false;
    }
</script>

<svelte:window onkeydown={handleKeydown} />

{#if isLateInterest}
    <!-- Late interest: special compact display with grace popover -->
    <!-- svelte-ignore a11y_click_events_have_key_events -->
    <!-- svelte-ignore a11y_no_static_element_interactions -->
    <div
        bind:this={anchorEl}
        class="inline-flex items-center gap-1 text-sm cursor-pointer select-none
               {disabled ? 'opacity-50 cursor-not-allowed' : 'hover:text-lf-link'}"
        onclick={() => !disabled && openGracePopover()}
        data-testid="celldr-late-trigger"
        data-grace-days={graceDays}
        data-disabled={disabled}
    >
        <span class="text-lf-warning">⚡</span>
        <span class="font-medium">{$t('assets.schedule.late')}</span>
        <span class="text-lf-muted text-xs">{$t('assets.schedule.graceSummary', {values: {days: graceDays}})}</span>
    </div>

    {#if showGracePopover}
        <div use:portal>
            <div bind:this={gracePopoverEl} style={gracePopoverStyle} data-testid="celldr-grace-popover">
                <div
                    class="bg-lf-card border border-lf-raised
                            rounded-xl shadow-xl shadow-lf-shadow p-3 space-y-3"
                    style="min-width:260px;"
                >
                    <div class="text-xs font-medium text-lf-muted">⚡ {$t('assets.schedule.gracePeriodTitle')}</div>
                    <!-- Y / M / D inputs -->
                    <div class="flex items-center gap-1.5">
                        <input
                            type="number"
                            use:numericArrows
                            bind:value={localY}
                            oninput={handleYMDBlur}
                            min="0"
                            data-testid="celldr-grace-y"
                            class="w-14 px-1.5 py-1.5 text-sm border border-lf-input hover:border-lf-input-hover rounded-lg
                                   bg-lf-field text-lf-primary text-center
                                   focus:outline-none focus:ring-2 focus:ring-lf-focus/50"
                        />
                        <span class="text-xs text-lf-muted">{$t('datePicker.granularity.yearsShort')}</span>
                        <input
                            type="number"
                            use:numericArrows
                            bind:value={localM}
                            oninput={handleYMDBlur}
                            min="0"
                            data-testid="celldr-grace-m"
                            class="w-14 px-1.5 py-1.5 text-sm border border-lf-input hover:border-lf-input-hover rounded-lg
                                   bg-lf-field text-lf-primary text-center
                                   focus:outline-none focus:ring-2 focus:ring-lf-focus/50"
                        />
                        <span class="text-xs text-lf-muted">{$t('datePicker.granularity.monthsShort')}</span>
                        <input
                            type="number"
                            use:numericArrows
                            bind:value={localD}
                            oninput={handleYMDBlur}
                            min="0"
                            data-testid="celldr-grace-d"
                            class="w-14 px-1.5 py-1.5 text-sm border border-lf-input hover:border-lf-input-hover rounded-lg
                                   bg-lf-field text-lf-primary text-center
                                   focus:outline-none focus:ring-2 focus:ring-lf-focus/50"
                        />
                        <span class="text-xs text-lf-muted">{$t('datePicker.granularity.daysShort')}</span>
                    </div>
                    <!-- Total days (also editable for convenience) -->
                    <div class="flex items-center gap-2">
                        <label for="grace-days" class="text-xs text-lf-muted whitespace-nowrap">= {$t('assets.schedule.graceTotalDays')}</label>
                        <input
                            id="grace-days"
                            type="number"
                            use:numericArrows
                            bind:value={localGraceDays}
                            oninput={handleGraceDaysBlur}
                            min="0"
                            data-testid="celldr-grace-total"
                            class="w-20 px-2 py-1 text-sm border border-lf-input hover:border-lf-input-hover rounded-lg
                                   bg-lf-field text-lf-primary text-center
                                   focus:outline-none focus:ring-2 focus:ring-lf-focus/50"
                        />
                        <span class="text-xs text-lf-muted">days</span>
                    </div>
                    <Button label={$t('common.close')} size="sm" class="w-full" data-testid="celldr-grace-close" onclick={() => (showGracePopover = false)} />
                </div>
            </div>
        </div>
    {/if}
{:else}
    <!-- Normal period: DateRangePicker embedded directly — 1 click to open calendar -->
    <div class="cell-drp-inline" class:opacity-50={disabled} class:pointer-events-none={disabled} data-testid="celldr-inline">
        <DateRangePicker {start} {end} showPresets={false} showCustomWindow={false} showDateFields={true} compact={true} stacked={true} usePortal={true} allowFuture={true} onchange={handleDateChange} />
    </div>
{/if}

<style>
    .cell-drp-inline {
        max-width: 100%;
    }
    .cell-drp-inline :global(.drp-trigger) {
        width: 100%;
    }
</style>
