<!--
  Number filter of a DataTableColumnFilter popover: min and max as fields and as a linear slider pair between
  `numberMin` and `numberMax`. A minimum above the maximum swaps the two.
-->
<script lang="ts">
    import {t} from '$lib/i18n';
    import {numericArrows} from '$lib/actions/numericArrows';
    import type {FilterValue} from '../types';
    import {followSwap, formatSliderNumber, linearSliderPos, linearSliderValue, SLIDER_SNAP} from './rangeControls';

    interface Props {
        initialValue: FilterValue | null;
        numberMin: number;
        numberMax: number;
        /** BUG-C11: integer columns use step=1 and round slider values. */
        isIntegerRange: boolean;
        onApply: (filter: FilterValue | null) => void;
    }

    let {initialValue, numberMin, numberMax, isIntegerRange, onApply}: Props = $props();

    function getInitialNumMin(): number {
        return initialValue?.type === 'number' ? (initialValue.min ?? numberMin) : numberMin;
    }

    function getInitialNumMax(): number {
        return initialValue?.type === 'number' ? (initialValue.max ?? numberMax) : numberMax;
    }

    let numMin = $state(getInitialNumMin());
    let numMax = $state(getInitialNumMax());

    // Number slider positions (0-100), LINEAR over [numberMin, numberMax]
    // svelte-ignore state_referenced_locally
    let numSliderMinPos = $state(numToSliderPos(getInitialNumMin()));
    // svelte-ignore state_referenced_locally
    let numSliderMaxPos = $state(numToSliderPos(getInitialNumMax()));

    function numToSliderPos(value: number): number {
        return linearSliderPos(value, numberMin, numberMax);
    }

    function sliderPosToNum(pos: number): number {
        return linearSliderValue(pos, numberMin, numberMax, isIntegerRange);
    }

    function updateNumMinFromSlider() {
        // Clamp: prevent crossing
        if (numSliderMinPos > numSliderMaxPos) numSliderMinPos = numSliderMaxPos;
        // Compute value with snap (value snaps to exact boundary, position follows mouse)
        if (numSliderMinPos <= SLIDER_SNAP) {
            numMin = numberMin;
        } else if (numSliderMinPos >= 100 - SLIDER_SNAP) {
            numMin = numberMax;
        } else {
            numMin = sliderPosToNum(numSliderMinPos);
        }
        applyFilter();
    }

    function updateNumMaxFromSlider() {
        if (numSliderMaxPos < numSliderMinPos) numSliderMaxPos = numSliderMinPos;
        if (numSliderMaxPos >= 100 - SLIDER_SNAP) {
            numMax = numberMax;
        } else if (numSliderMaxPos <= SLIDER_SNAP) {
            numMax = numberMin;
        } else {
            numMax = sliderPosToNum(numSliderMaxPos);
        }
        applyFilter();
    }

    /** On mouseup: snap slider position to boundary if within threshold. */
    function finalizeNumSliders() {
        if (numSliderMinPos <= SLIDER_SNAP) numSliderMinPos = 0;
        if (numSliderMinPos >= 100 - SLIDER_SNAP) numSliderMinPos = 100;
        if (numSliderMaxPos >= 100 - SLIDER_SNAP) numSliderMaxPos = 100;
        if (numSliderMaxPos <= SLIDER_SNAP) numSliderMaxPos = 0;
    }

    let numMinInputEl: HTMLInputElement | null = $state(null);
    let numMaxInputEl: HTMLInputElement | null = $state(null);

    function syncNumSlidersFromInput() {
        if (isIntegerRange) {
            numMin = Math.round(numMin);
            numMax = Math.round(numMax);
        }
        // A minimum above its maximum selects nothing, and a filter that quietly matches
        // nothing looks like broken data. The user typed two bounds; they meant a range,
        // so the pair is put back in order — text and slider handles together.
        if (numMin > numMax) [numMin, numMax] = [numMax, numMin];
        numSliderMinPos = numToSliderPos(numMin);
        numSliderMaxPos = numToSliderPos(numMax);
    }

    function applyFilter() {
        onApply(numMin > numberMin || numMax < numberMax ? {type: 'number', min: numMin > numberMin ? numMin : undefined, max: numMax < numberMax ? numMax : undefined} : null);
    }

    /** Back to the full range; the popover reports the cleared filter. */
    export function reset() {
        numMin = numberMin;
        numMax = numberMax;
        numSliderMinPos = 0;
        numSliderMaxPos = 100;
    }
</script>

<div class="number-filter">
    <div class="range-row">
        <label class="range-label" for="number-min-input">{$t('common.min')}</label>
        <input
            type="number"
            use:numericArrows
            step={isIntegerRange ? '1' : 'any'}
            class="range-input"
            bind:this={numMinInputEl}
            bind:value={numMin}
            min={numberMin}
            max={numberMax}
            onchange={() => {
                const swapped = numMin > numMax;
                syncNumSlidersFromInput();
                applyFilter();
                if (swapped) void followSwap(numMaxInputEl);
            }}
            id="number-min-input"
            data-testid="filter-number-min"
        />
    </div>
    <div class="range-row">
        <label class="range-label" for="number-max-input">{$t('common.max')}</label>
        <input
            type="number"
            use:numericArrows
            step={isIntegerRange ? '1' : 'any'}
            class="range-input"
            bind:this={numMaxInputEl}
            bind:value={numMax}
            min={numberMin}
            max={numberMax}
            onchange={() => {
                const swapped = numMin > numMax;
                syncNumSlidersFromInput();
                applyFilter();
                if (swapped) void followSwap(numMinInputEl);
            }}
            id="number-max-input"
            data-testid="filter-number-max"
        />
    </div>
    <!-- Dual range slider -->
    <div class="size-slider-container">
        <div class="size-slider-track">
            <div class="size-slider-range" style="left: {numSliderMinPos}%; right: {100 - numSliderMaxPos}%"></div>
            <div class="slider-tick" style="left: 25%"></div>
            <div class="slider-tick" style="left: 50%"></div>
            <div class="slider-tick" style="left: 75%"></div>
        </div>
        <input type="range" class="size-slider size-slider-min" min="0" max="100" bind:value={numSliderMinPos} oninput={updateNumMinFromSlider} onchange={finalizeNumSliders} data-testid="filter-number-slider-min" />
        <input type="range" class="size-slider size-slider-max" min="0" max="100" bind:value={numSliderMaxPos} oninput={updateNumMaxFromSlider} onchange={finalizeNumSliders} data-testid="filter-number-slider-max" />
    </div>

    <!-- Slider labels with intermediate values -->
    <div class="size-slider-labels">
        <span>{formatSliderNumber(numberMin)}</span>
        <span class="slider-label-mid">{formatSliderNumber(sliderPosToNum(25))}</span>
        <span class="slider-label-mid">{formatSliderNumber(sliderPosToNum(50))}</span>
        <span class="slider-label-mid">{formatSliderNumber(sliderPosToNum(75))}</span>
        <span>{formatSliderNumber(numberMax)}</span>
    </div>
</div>
