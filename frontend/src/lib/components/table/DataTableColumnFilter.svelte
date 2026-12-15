<!--
  DataTableColumnFilter - Excel-style filter popover for table columns
  
  Filter types based on column data type:
  - text: text input with match mode (contains, starts, ends, equals) - instant apply
  - number: min/max range
  - size: file size with logarithmic slider + input with unit dropdown
  - date: from/to date pickers
  - enum / multi-enum: checkbox list of available options
  - currency-stack: one amount range per currency

  Each type draws its own body from ./filters/; this component owns the popover (position, outside click,
  header reset), the date range, and the styles of the controls the bodies share.
-->
<script lang="ts">
    import {onMount} from 'svelte';
    import {t} from '$lib/i18n';
    import {RotateCcw} from 'lucide-svelte';
    import {fade} from 'svelte/transition';
    import type {ColumnType, EnumOption, FilterValue} from './types';
    import DateRangePicker from '$lib/components/ui/date/DateRangePicker.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {clamp, DROPDOWN_VIEWPORT_MARGIN} from '$lib/utils/layout/dropdownPosition';
    import {isOutsideClick} from '$lib/utils/core/clickOutside';
    import CurrencyStackFilter from './filters/CurrencyStackFilter.svelte';
    import EnumFilter from './filters/EnumFilter.svelte';
    import NumberRangeFilter from './filters/NumberRangeFilter.svelte';
    import SizeRangeFilter from './filters/SizeRangeFilter.svelte';
    import TextFilter from './filters/TextFilter.svelte';

    interface Props {
        type: ColumnType;
        enumOptions?: EnumOption[];
        /** For `currency-stack`: list of currency codes available in the current dataset (seed for the CurrencySearchSelect). */
        currencyOptions?: string[];
        /** For `currency-stack`: per-currency min/max amount in the dataset.
         *  Drives a relevant range editor for each picked currency (instead
         *  of one meaningless global range across mixed currencies). */
        currencyMinMaxByCode?: Map<string, {min: number; max: number}>;
        numberMin?: number;
        numberMax?: number;
        onApply: (filter: FilterValue | null) => void;
        onClose: () => void;
        initialValue?: FilterValue | null;
        /** Anchor element (filter button) for fixed-position popover */
        anchorElement?: HTMLElement | null;
        /** Force integer-only input (step=1, round on change). Default: false (decimal). */
        integerOnly?: boolean;
    }

    let {type, enumOptions = [], currencyOptions = [], currencyMinMaxByCode = new Map(), numberMin = 0, numberMax = 100, onApply, onClose, initialValue = null, anchorElement = null, integerOnly = false}: Props = $props();

    let popoverElement: HTMLDivElement;

    // Fixed positioning state
    let popoverStyle = $state('');

    /** BUG-C11: integer columns use step=1 and round slider values. Driven by `integerOnly` prop. */
    let isIntegerRange = $derived(integerOnly && type === 'number');

    /** The body drawn for this type (none for `date`), so the header can reset it. */
    let filterBody: {reset: () => void} | undefined = $state();

    // Date filter state
    function getInitialDateFrom(): string {
        return initialValue?.type === 'date' ? (initialValue.from ?? '') : '';
    }

    function getInitialDateTo(): string {
        return initialValue?.type === 'date' ? (initialValue.to ?? '') : '';
    }

    let dateFrom = $state(getInitialDateFrom());
    let dateTo = $state(getInitialDateTo());

    function applyDateFilter() {
        onApply(dateFrom || dateTo ? {type: 'date', from: dateFrom || undefined, to: dateTo || undefined} : null);
    }

    function clearFilter() {
        filterBody?.reset();
        dateFrom = '';
        dateTo = '';
        onApply(null);
    }

    // Click outside to close
    function handleClickOutside(event: MouseEvent) {
        // `.filter-btn` is the toggle itself; and any combobox/listbox option
        // (e.g. the CurrencySearchSelect dropdown used by the currency-stack
        // filter) mounts its options *outside* `popoverElement`. Without these
        // skips the popover would close on the button's own click or on every
        // option click (W27). They stay component-specific — they are this
        // popover's notion of "inside", not a general one.
        // The name bubble of a standard Button (`pressable`) mounts on
        // `document.body`: a tap on it, over the popover, is not an outside click
        // either (the same skip `pressable` makes for its own outside test).
        const isInside = (el: Element) => !!el.closest('.filter-btn') || !!el.closest('[role="listbox"], [role="option"], [role="combobox"]') || !!el.closest('[data-testid="tooltip-content"]') || !popoverElement || popoverElement.contains(el);
        if (isOutsideClick(event.target, isInside)) {
            onClose();
        }
    }

    onMount(() => {
        // Calculate fixed position from anchor element
        if (anchorElement) {
            const anchor = anchorElement;
            const updatePosition = () => {
                const rect = anchor.getBoundingClientRect();
                // Never let the popover be wider than the viewport (minus a safety
                // margin on each side) — narrow/mobile screens otherwise get a
                // popover wider than the screen itself.
                const maxPopW = window.innerWidth - DROPDOWN_VIEWPORT_MARGIN * 2;
                const popW = Math.min(popoverElement?.offsetWidth ?? 240, maxPopW);
                const popH = popoverElement?.offsetHeight ?? 300;
                // Clamp horizontal position on BOTH edges — previously only the right
                // edge was guarded, so a popover wider than the viewport (or anchored
                // near the left edge) could still spill off-screen to the left.
                const minLeft = DROPDOWN_VIEWPORT_MARGIN;
                const maxLeft = Math.max(minLeft, window.innerWidth - popW - DROPDOWN_VIEWPORT_MARGIN);
                const left = clamp(rect.left, minLeft, maxLeft);
                // Smart top/bottom: open upward if not enough space below
                const spaceBelow = window.innerHeight - rect.bottom - 8;
                const openAbove = spaceBelow < popH && rect.top > popH;
                const top = openAbove ? rect.top - popH - 4 : rect.bottom + 4;
                popoverStyle = `position: fixed; top: ${top}px; left: ${left}px; max-width: ${maxPopW}px;`;
            };
            updatePosition();
            // Re-measure after first render to get actual popover height
            const measureFrame = requestAnimationFrame(updatePosition);
            // Close on scroll (parent containers + window)
            const scrollParent = anchor.closest('.table-wrapper');
            const handleScroll = () => {
                const rect = anchor.getBoundingClientRect();
                if (rect.bottom < 0 || rect.top > window.innerHeight) {
                    onClose();
                } else {
                    updatePosition();
                }
            };
            scrollParent?.addEventListener('scroll', handleScroll);
            window.addEventListener('scroll', handleScroll, true);
            window.addEventListener('resize', updatePosition);

            const timer = setTimeout(() => {
                document.addEventListener('click', handleClickOutside, true);
            }, 100);

            return () => {
                cancelAnimationFrame(measureFrame);
                clearTimeout(timer);
                document.removeEventListener('click', handleClickOutside, true);
                scrollParent?.removeEventListener('scroll', handleScroll);
                window.removeEventListener('scroll', handleScroll, true);
                window.removeEventListener('resize', updatePosition);
            };
        }

        const timer = setTimeout(() => {
            document.addEventListener('click', handleClickOutside, true);
        }, 100);

        return () => {
            clearTimeout(timer);
            document.removeEventListener('click', handleClickOutside, true);
        };
    });
</script>

<div bind:this={popoverElement} class="filter-popover" style={popoverStyle} transition:fade={{duration: 100}} data-testid="column-filter" data-filter-type={type}>
    <div class="filter-header">
        <span class="filter-title">{$t('table.filterLabel')}</span>
        <Button label={$t('common.clear')} icon={RotateCcw} display="icon" variant="ghost" size="sm" dense onclick={clearFilter} data-testid="column-filter-reset" />
    </div>

    <div class="filter-body">
        {#if type === 'text'}
            <TextFilter bind:this={filterBody} {initialValue} {onApply} />
        {:else if type === 'number'}
            <NumberRangeFilter bind:this={filterBody} {initialValue} {numberMin} {numberMax} {isIntegerRange} {onApply} />
        {:else if type === 'size'}
            <SizeRangeFilter bind:this={filterBody} {initialValue} {numberMin} {numberMax} {onApply} />
        {:else if type === 'date'}
            <div class="date-filter">
                <DateRangePicker
                    start={dateFrom}
                    end={dateTo}
                    showPresets={false}
                    showCustomWindow={false}
                    compact={true}
                    stacked={true}
                    onchange={(s, e) => {
                        dateFrom = s;
                        dateTo = e;
                        applyDateFilter();
                    }}
                />
            </div>
        {:else if type === 'enum' || type === 'multi-enum'}
            <EnumFilter bind:this={filterBody} {type} {enumOptions} {initialValue} {onApply} />
        {:else if type === 'currency-stack'}
            <CurrencyStackFilter bind:this={filterBody} {initialValue} {currencyOptions} {currencyMinMaxByCode} {numberMin} {numberMax} {onApply} />
        {/if}
    </div>
</div>

<style>
    .filter-popover {
        position: absolute;
        top: 100%;
        left: 0;
        margin-top: 0.25rem;
        min-width: 240px;
        box-sizing: border-box;
        background: var(--lf-surface-card);
        border: 1px solid var(--lf-border-raised);
        border-radius: 8px;
        box-shadow:
            0 10px 15px -3px var(--lf-shadow-raised),
            0 4px 6px -4px var(--lf-shadow-raised);
        z-index: 9999;
    }

    .filter-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 0.5rem 0.75rem;
        border-bottom: 1px solid var(--lf-border-subtle);
    }

    .filter-title {
        font-size: 0.75rem;
        font-weight: 600;
        color: var(--lf-text-muted);
        text-transform: uppercase;
    }

    .filter-body {
        padding: 0.75rem;
    }

    /*
     * Controls shared by the bodies in ./filters/. `:where()` keeps each rule at the specificity it had when
     * the bodies lived here (one class plus Svelte's scope), so a rule of a body can still override it.
     */
    .filter-popover :global(:where(.search-input-wrapper)) {
        position: relative;
        display: flex;
        align-items: center;
        margin-bottom: 0.5rem;
    }

    .filter-popover :global(:where(.search-input-wrapper) .search-icon) {
        position: absolute;
        left: 0.5rem;
        color: var(--lf-text-muted);
        pointer-events: none;
    }

    .filter-popover :global(:where(.filter-input)) {
        width: 100%;
        padding: 0.375rem 1.75rem;
        font-size: 0.8125rem;
        border: 1px solid var(--lf-border-input);
        border-radius: 6px;
        background: var(--lf-surface-field);
        color: var(--lf-text-primary);
    }

    .filter-popover :global(:where(.filter-input):focus) {
        outline: none;
        border-color: var(--lf-focus);
    }

    .filter-popover :global(:where(.filter-input)::placeholder) {
        color: var(--lf-text-placeholder);
    }

    /* Holds the field's ✕ (a standard Button, which keeps its own `relative`) at the right edge of the input. */
    .filter-popover :global(:where(.clear-input-slot)) {
        position: absolute;
        right: 0.25rem;
        display: flex;
        align-items: center;
    }

    /* Number/Date filter */
    .filter-popover :global(:where(.number-filter)),
    .date-filter {
        display: flex;
        flex-direction: column;
        gap: 0.5rem;
    }

    .filter-popover :global(:where(.range-row)) {
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }

    .filter-popover :global(:where(.range-label)) {
        min-width: 35px;
        font-size: 0.75rem;
        color: var(--lf-text-muted);
    }

    .filter-popover :global(:where(.range-input)) {
        flex: 1;
        padding: 0.375rem 0.5rem;
        font-size: 0.8125rem;
        border: 1px solid var(--lf-border-input);
        border-radius: 6px;
        background: var(--lf-surface-field);
        color: var(--lf-text-primary);
    }

    .filter-popover :global(:where(.range-input):focus) {
        outline: none;
        border-color: var(--lf-focus);
    }

    /* Dual range slider */
    .filter-popover :global(:where(.size-slider-container)) {
        position: relative;
        height: 24px;
        margin-top: 0.5rem;
    }

    .filter-popover :global(:where(.size-slider-track)) {
        position: absolute;
        top: 50%;
        left: 0;
        right: 0;
        height: 4px;
        background: var(--lf-surface-neutral);
        border-radius: 2px;
        transform: translateY(-50%);
        overflow: visible;
    }

    .filter-popover :global(:where(.size-slider-range)) {
        position: absolute;
        top: 0;
        bottom: 0;
        background: var(--lf-checked);
        border-radius: 2px;
    }

    .filter-popover :global(:where(.slider-tick)) {
        position: absolute;
        top: -4px;
        width: 2px;
        height: 12px;
        background: var(--lf-text-muted);
        transform: translateX(-50%);
        z-index: 1;
        border-radius: 1px;
    }

    .filter-popover :global(:where(.size-slider)) {
        position: absolute;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        -webkit-appearance: none;
        appearance: none;
        background: transparent;
        pointer-events: none;
    }

    .filter-popover :global(:where(.size-slider)::-webkit-slider-thumb) {
        -webkit-appearance: none;
        appearance: none;
        width: 16px;
        height: 16px;
        background: var(--lf-checked);
        border: 2px solid var(--lf-surface-card);
        border-radius: 50%;
        cursor: pointer;
        pointer-events: auto;
        box-shadow: 0 1px 3px var(--lf-shadow-raised);
    }

    .filter-popover :global(:where(.size-slider)::-moz-range-thumb) {
        width: 16px;
        height: 16px;
        background: var(--lf-checked);
        border: 2px solid var(--lf-surface-card);
        border-radius: 50%;
        cursor: pointer;
        pointer-events: auto;
        box-shadow: 0 1px 3px var(--lf-shadow-raised);
    }

    .filter-popover :global(:where(.size-slider-labels)) {
        display: flex;
        justify-content: space-between;
        font-size: 0.5625rem;
        color: var(--lf-text-muted);
        margin-top: 0.25rem;
    }

    .filter-popover :global(:where(.slider-label-mid)) {
        opacity: 0.7;
    }
</style>
