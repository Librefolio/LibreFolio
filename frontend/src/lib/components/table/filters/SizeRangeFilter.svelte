<!--
  File-size filter of a DataTableColumnFilter popover: min and max with their unit, and a logarithmic slider pair
  between `numberMin` and `numberMax` (bytes). A minimum above the maximum swaps the two.
-->
<script lang="ts">
    import {onMount} from 'svelte';
    import {t} from '$lib/i18n';
    import {numericArrows} from '$lib/actions/numericArrows';
    import {byteUnit, formatBytes} from '$lib/utils/files/upload';
    import type {FilterValue} from '../types';
    import {followSwap, SLIDER_SNAP} from './rangeControls';

    type SizeUnit = 'B' | 'KB' | 'MB' | 'GB';

    interface Props {
        initialValue: FilterValue | null;
        numberMin: number;
        numberMax: number;
        onApply: (filter: FilterValue | null) => void;
    }

    let {initialValue, numberMin, numberMax, onApply}: Props = $props();

    // Size units conversion (labels are translated via getter)
    const SIZE_UNITS_BASE: {unit: SizeUnit; bytes: number; labelKey: string}[] = [
        {unit: 'B', bytes: 1, labelKey: 'common.bytes'},
        {unit: 'KB', bytes: 1024, labelKey: 'common.kilobytes'},
        {unit: 'MB', bytes: 1024 * 1024, labelKey: 'common.megabytes'},
        {unit: 'GB', bytes: 1024 * 1024 * 1024, labelKey: 'common.gigabytes'},
    ];

    // Reactive translated size units
    let SIZE_UNITS = $derived(
        SIZE_UNITS_BASE.map((u) => ({
            unit: u.unit,
            bytes: u.bytes,
            label: $t(u.labelKey) || u.unit,
        })),
    );

    function getInitialSizeMin(): number {
        return initialValue?.type === 'size' ? (initialValue.minBytes ?? numberMin) : numberMin;
    }

    function getInitialSizeMax(): number {
        return initialValue?.type === 'size' ? (initialValue.maxBytes ?? numberMax) : numberMax;
    }

    // Size filter state (stored in bytes internally)
    let sizeMinBytes = $state(getInitialSizeMin());
    let sizeMaxBytes = $state(getInitialSizeMax());

    let sizeMinInputEl: HTMLInputElement | null = $state(null);
    let sizeMaxInputEl: HTMLInputElement | null = $state(null);

    // Helper to convert bytes to display unit
    function bytesToUnit(bytes: number): {value: number; unit: SizeUnit} {
        const {unit, divisor} = byteUnit(bytes);
        return {value: unit === 'B' ? bytes : Math.round((bytes / divisor) * 10) / 10, unit};
    }

    // Helper to convert unit to bytes
    function unitToBytes(value: number, unit: SizeUnit): number {
        const unitInfo = SIZE_UNITS.find((u) => u.unit === unit);
        return Math.round(value * (unitInfo?.bytes || 1));
    }

    // Size input values (displayed with units) - initialize from bytes immediately
    function initializeMinFromBytes(): {value: number; unit: SizeUnit} {
        return bytesToUnit(getInitialSizeMin());
    }

    function initializeMaxFromBytes(): {value: number; unit: SizeUnit} {
        return bytesToUnit(getInitialSizeMax());
    }

    let sizeMinInputValue = $state(initializeMinFromBytes().value);
    let sizeMinUnit: SizeUnit = $state(initializeMinFromBytes().unit);
    let sizeMaxInputValue = $state(initializeMaxFromBytes().value);
    let sizeMaxUnit: SizeUnit = $state(initializeMaxFromBytes().unit);

    // Slider positions (0-100)
    // svelte-ignore state_referenced_locally
    let sliderMinPos = $state(bytesToSliderPos(getInitialSizeMin()));
    // svelte-ignore state_referenced_locally
    let sliderMaxPos = $state(bytesToSliderPos(getInitialSizeMax()));

    // Initialize size input values from bytes
    function initSizeInputs() {
        const minResult = bytesToUnit(sizeMinBytes);
        sizeMinInputValue = minResult.value;
        sizeMinUnit = minResult.unit;

        const maxResult = bytesToUnit(sizeMaxBytes);
        sizeMaxInputValue = maxResult.value;
        sizeMaxUnit = maxResult.unit; // Fixed: was minResult.unit

        sliderMinPos = bytesToSliderPos(sizeMinBytes);
        sliderMaxPos = bytesToSliderPos(sizeMaxBytes);
    }

    // LOGARITHMIC scale: size slider maps 0-100 position logarithmically to [numberMin, numberMax]
    function sliderPosToBytes(pos: number): number {
        if (pos <= 0) return numberMin;
        if (pos >= 100) return numberMax;
        const logMin = Math.log10(Math.max(numberMin, 1));
        const logMax = Math.log10(Math.max(numberMax, 1));
        const logVal = logMin + (pos / 100) * (logMax - logMin);
        return Math.round(Math.pow(10, logVal));
    }

    // Bytes to slider position (0-100)
    function bytesToSliderPos(bytes: number): number {
        if (bytes <= numberMin) return 0;
        if (bytes >= numberMax) return 100;
        const logMin = Math.log10(Math.max(numberMin, 1));
        const logMax = Math.log10(Math.max(numberMax, 1));
        const logVal = Math.log10(Math.max(bytes, 1));
        return Math.round(((logVal - logMin) / (logMax - logMin)) * 100);
    }

    /**
     * Puts the size bounds back in order and repaints both fields and both handles.
     *
     * Crossing the bounds used to be clamped away, which silently threw the number the
     * user had just typed on the floor. Swapping keeps it: they wrote a range, they
     * just wrote its two ends in the other order.
     */
    function normalizeSizeBounds() {
        if (sizeMinBytes > sizeMaxBytes) [sizeMinBytes, sizeMaxBytes] = [sizeMaxBytes, sizeMinBytes];
        sliderMinPos = bytesToSliderPos(sizeMinBytes);
        sliderMaxPos = bytesToSliderPos(sizeMaxBytes);
        const minResult = bytesToUnit(sizeMinBytes);
        sizeMinInputValue = minResult.value;
        sizeMinUnit = minResult.unit;
        const maxResult = bytesToUnit(sizeMaxBytes);
        sizeMaxInputValue = maxResult.value;
        sizeMaxUnit = maxResult.unit;
    }

    // Update bytes from input change
    function updateSizeMinFromInput() {
        sizeMinBytes = Math.max(numberMin, Math.min(numberMax, unitToBytes(sizeMinInputValue, sizeMinUnit)));
        const swapped = sizeMinBytes > sizeMaxBytes;
        normalizeSizeBounds();
        applyFilter();
        if (swapped) void followSwap(sizeMaxInputEl);
    }

    function updateSizeMaxFromInput() {
        sizeMaxBytes = Math.max(numberMin, Math.min(numberMax, unitToBytes(sizeMaxInputValue, sizeMaxUnit)));
        const swapped = sizeMinBytes > sizeMaxBytes;
        normalizeSizeBounds();
        applyFilter();
        if (swapped) void followSwap(sizeMinInputEl);
    }

    // Update bytes from slider change
    function updateSizeMinFromSlider() {
        if (sliderMinPos > sliderMaxPos) sliderMinPos = sliderMaxPos;
        if (sliderMinPos <= SLIDER_SNAP) {
            sizeMinBytes = numberMin;
        } else {
            sizeMinBytes = sliderPosToBytes(sliderMinPos);
        }
        const minResult = bytesToUnit(sizeMinBytes);
        sizeMinInputValue = minResult.value;
        sizeMinUnit = minResult.unit;
        applyFilter();
    }

    function updateSizeMaxFromSlider() {
        if (sliderMaxPos < sliderMinPos) sliderMaxPos = sliderMinPos;
        if (sliderMaxPos >= 100 - SLIDER_SNAP) {
            sizeMaxBytes = numberMax;
        } else {
            sizeMaxBytes = sliderPosToBytes(sliderMaxPos);
        }
        const maxResult = bytesToUnit(sizeMaxBytes);
        sizeMaxInputValue = maxResult.value;
        sizeMaxUnit = maxResult.unit;
        applyFilter();
    }

    /** On mouseup: snap slider position to boundary if within threshold. */
    function finalizeSizeSliders() {
        if (sliderMinPos <= SLIDER_SNAP) sliderMinPos = 0;
        if (sliderMinPos >= 100 - SLIDER_SNAP) sliderMinPos = 100;
        if (sliderMaxPos >= 100 - SLIDER_SNAP) sliderMaxPos = 100;
        if (sliderMaxPos <= SLIDER_SNAP) sliderMaxPos = 0;
    }

    function applyFilter() {
        onApply(sizeMinBytes > numberMin || sizeMaxBytes < numberMax ? {type: 'size', minBytes: sizeMinBytes > numberMin ? sizeMinBytes : undefined, maxBytes: sizeMaxBytes < numberMax ? sizeMaxBytes : undefined} : null);
    }

    onMount(() => {
        initSizeInputs();
    });

    /** Back to the full range; the popover reports the cleared filter. */
    export function reset() {
        sizeMinBytes = numberMin;
        sizeMaxBytes = numberMax;
        initSizeInputs();
    }
</script>

<div class="size-filter">
    <!-- Min size input -->
    <div class="size-row">
        <label class="size-label" for="size-min-input">{$t('common.min')}</label>
        <div class="size-input-group">
            <input type="number" use:numericArrows class="size-input" id="size-min-input" bind:this={sizeMinInputEl} bind:value={sizeMinInputValue} min="0" onchange={updateSizeMinFromInput} data-testid="filter-size-min" />
            <select class="size-unit-select" bind:value={sizeMinUnit} onchange={updateSizeMinFromInput} data-testid="filter-size-min-unit">
                {#each SIZE_UNITS as u}
                    <option value={u.unit}>{u.label}</option>
                {/each}
            </select>
        </div>
    </div>

    <!-- Max size input -->
    <div class="size-row">
        <label class="size-label" for="size-max-input">{$t('common.max')}</label>
        <div class="size-input-group">
            <input type="number" use:numericArrows class="size-input" id="size-max-input" bind:this={sizeMaxInputEl} bind:value={sizeMaxInputValue} min="0" onchange={updateSizeMaxFromInput} data-testid="filter-size-max" />
            <select class="size-unit-select" bind:value={sizeMaxUnit} onchange={updateSizeMaxFromInput} data-testid="filter-size-max-unit">
                {#each SIZE_UNITS as u}
                    <option value={u.unit}>{u.label}</option>
                {/each}
            </select>
        </div>
    </div>

    <!-- Dual range slider -->
    <div class="size-slider-container">
        <div class="size-slider-track">
            <div class="size-slider-range" style="left: {sliderMinPos}%; right: {100 - sliderMaxPos}%"></div>
            <!-- Tick marks at 25%, 50%, 75% -->
            <div class="slider-tick" style="left: 25%"></div>
            <div class="slider-tick" style="left: 50%"></div>
            <div class="slider-tick" style="left: 75%"></div>
        </div>
        <input type="range" class="size-slider size-slider-min" min="0" max="100" bind:value={sliderMinPos} oninput={updateSizeMinFromSlider} onchange={finalizeSizeSliders} data-testid="filter-size-slider-min" />
        <input type="range" class="size-slider size-slider-max" min="0" max="100" bind:value={sliderMaxPos} oninput={updateSizeMaxFromSlider} onchange={finalizeSizeSliders} data-testid="filter-size-slider-max" />
    </div>

    <!-- Slider labels with intermediate values -->
    <div class="size-slider-labels">
        <span>{formatBytes(numberMin)}</span>
        <span class="slider-label-mid">{formatBytes(sliderPosToBytes(25))}</span>
        <span class="slider-label-mid">{formatBytes(sliderPosToBytes(50))}</span>
        <span class="slider-label-mid">{formatBytes(sliderPosToBytes(75))}</span>
        <span>{formatBytes(numberMax)}</span>
    </div>
</div>

<style>
    /* Size filter */
    .size-filter {
        display: flex;
        flex-direction: column;
        gap: 0.625rem;
    }

    .size-row {
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }

    .size-label {
        min-width: 30px;
        font-size: 0.75rem;
        color: var(--lf-text-muted);
    }

    .size-input-group {
        display: flex;
        flex: 1;
        gap: 0.25rem;
    }

    .size-input {
        flex: 1;
        min-width: 60px;
        padding: 0.375rem 0.5rem;
        font-size: 0.8125rem;
        border: 1px solid var(--lf-border-input);
        border-radius: 6px 0 0 6px;
        background: var(--lf-surface-field);
        color: var(--lf-text-primary);
    }

    .size-input:focus {
        outline: none;
        border-color: var(--lf-focus);
    }

    .size-unit-select {
        width: 55px;
        padding: 0.375rem 0.25rem;
        font-size: 0.75rem;
        border: 1px solid var(--lf-border-input);
        border-left: none;
        border-radius: 0 6px 6px 0;
        background: var(--lf-surface-panel);
        color: var(--lf-text-primary);
        cursor: pointer;
    }
</style>
