<!--
  Currency-stack filter of a DataTableColumnFilter popover: currencies are picked one by one, each with its own
  optional min/max (fields and a linear slider pair over that currency's range in the dataset).
-->
<script lang="ts">
    import {t} from '$lib/i18n';
    import {Filter as FilterIcon, Trash2} from 'lucide-svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import CurrencySearchSelect from '$lib/components/ui/select/CurrencySearchSelect.svelte';
    import {numericArrows} from '$lib/actions/numericArrows';
    import {formatCurrencyCodeHtml} from '$lib/utils/currency/currencyFormat';
    import {currencyStoreVersion} from '$lib/stores/reference/currencyStore';
    import type {FilterValue} from '../types';
    import {formatSliderNumber, linearSliderPos, linearSliderValue, SLIDER_SNAP} from './rangeControls';

    interface Props {
        initialValue: FilterValue | null;
        /** List of currency codes available in the current dataset (seed for the CurrencySearchSelect). */
        currencyOptions: string[];
        /** Per-currency min/max amount in the dataset. Drives a relevant range editor for each picked
         *  currency (instead of one meaningless global range across mixed currencies). */
        currencyMinMaxByCode: Map<string, {min: number; max: number}>;
        numberMin: number;
        numberMax: number;
        onApply: (filter: FilterValue | null) => void;
    }

    let {initialValue, currencyOptions, currencyMinMaxByCode, numberMin, numberMax, onApply}: Props = $props();

    // Sentinel: ensure formatCurrencyCodeHtml re-evaluates after currency data loads.
    void $currencyStoreVersion;

    // Currency-stack filter state
    type CurrencyStackItem = {code: string; min?: number; max?: number};
    function getInitialCurrencyStack(): CurrencyStackItem[] {
        return initialValue?.type === 'currency-stack' ? initialValue.items.map((i) => ({...i})) : [];
    }
    let currencyStack: CurrencyStackItem[] = $state(getInitialCurrencyStack());
    let currencyToAdd = $state('');
    /** Index of the currency-stack row whose range editor is currently open. */
    let currencyOpenIdx: number | null = $state(null);
    /** Per-row slider position state for the currency-stack range editor.
     *  Mirrors the linear scale used by `type:'number'` so the UX is identical. */
    let currencyMinPos: Record<number, number> = $state({});
    let currencyMaxPos: Record<number, number> = $state({});

    /** The range a row's slider covers: the dataset's min/max of its currency, else `numberMin`/`numberMax`. */
    function curRange(idx: number): {min: number; max: number} {
        const code = currencyStack[idx]?.code;
        if (code) {
            const r = currencyMinMaxByCode.get(code);
            if (r) return r;
        }
        return {min: numberMin, max: numberMax};
    }

    // Per-currency linear helpers — same scale as the number filter, scoped to the currency's own range.
    function curNumToSliderPos(idx: number, value: number): number {
        const r = curRange(idx);
        return linearSliderPos(value, r.min, r.max);
    }

    function curSliderPosToNum(idx: number, pos: number): number {
        const r = curRange(idx);
        return linearSliderValue(pos, r.min, r.max);
    }

    function curMinPos(idx: number): number {
        if (currencyMinPos[idx] != null) return currencyMinPos[idx];
        const v = currencyStack[idx]?.min;
        return v == null ? 0 : curNumToSliderPos(idx, v);
    }
    function curMaxPos(idx: number): number {
        if (currencyMaxPos[idx] != null) return currencyMaxPos[idx];
        const v = currencyStack[idx]?.max;
        return v == null ? 100 : curNumToSliderPos(idx, v);
    }

    // ---- Currency-stack helpers ----
    /** Set of currency codes already in the stack (to exclude from the picker). */
    let usedCurrencies = $derived(new Set(currencyStack.map((i) => i.code)));
    function addCurrencyToStack(code: string) {
        if (!code || usedCurrencies.has(code)) return;
        currencyStack = [...currencyStack, {code}];
        currencyToAdd = '';
        applyFilter();
    }
    /**
     * Drops a currency row and keeps the index-keyed editor state aligned with it.
     *
     * The stack renders keyed by currency code, but the three pieces of editor state
     * around it — which row is expanded, and both slider thumb positions — are keyed
     * by array index. Removing a row from the middle shifts every later row down one
     * slot, so without re-indexing the next currency silently inherits the removed
     * one's thumbs: a row showing "any amount" with an empty min field would display
     * its predecessor's handle at 80%, and dragging from there produced a value the
     * user never aimed at. The expanded editor jumped to a different currency for the
     * same reason.
     */
    function removeCurrencyFromStack(idx: number) {
        currencyStack = currencyStack.filter((_, i) => i !== idx);
        currencyOpenIdx = currencyOpenIdx === null || currencyOpenIdx === idx ? null : currencyOpenIdx > idx ? currencyOpenIdx - 1 : currencyOpenIdx;
        currencyMinPos = shiftPositionsAfterRemoval(currencyMinPos, idx);
        currencyMaxPos = shiftPositionsAfterRemoval(currencyMaxPos, idx);
        applyFilter();
    }
    /** Drops `removedIdx` and slides every higher index down by one. */
    function shiftPositionsAfterRemoval(positions: Record<number, number>, removedIdx: number): Record<number, number> {
        const next: Record<number, number> = {};
        for (const [key, pos] of Object.entries(positions)) {
            const i = Number(key);
            if (i === removedIdx) continue;
            next[i > removedIdx ? i - 1 : i] = pos;
        }
        return next;
    }
    /** Reorders one currency row's bounds and repaints both handles. A minimum above its maximum swaps the two, as in the size filter. */
    function normalizeCurrencyBounds(idx: number) {
        const item = currencyStack[idx];
        if (!item) return;
        if (item.min != null && item.max != null && item.min > item.max) {
            currencyStack = currencyStack.map((it, i) => (i === idx ? {...it, min: item.max, max: item.min} : it));
        }
        const fixed = currencyStack[idx];
        currencyMinPos = {...currencyMinPos, [idx]: curNumToSliderPos(idx, fixed?.min ?? curRange(idx).min)};
        currencyMaxPos = {...currencyMaxPos, [idx]: curNumToSliderPos(idx, fixed?.max ?? curRange(idx).max)};
    }

    function updateCurrencyMin(idx: number, value: string) {
        const v = value === '' ? undefined : Number(value);
        currencyStack = currencyStack.map((it, i) => (i === idx ? {...it, min: Number.isFinite(v as number) ? (v as number) : undefined} : it));
        normalizeCurrencyBounds(idx);
        applyFilter();
    }
    function updateCurrencyMax(idx: number, value: string) {
        const v = value === '' ? undefined : Number(value);
        currencyStack = currencyStack.map((it, i) => (i === idx ? {...it, max: Number.isFinite(v as number) ? (v as number) : undefined} : it));
        normalizeCurrencyBounds(idx);
        applyFilter();
    }
    function updateCurrencyMinSlider(idx: number, pos: number, el: HTMLInputElement) {
        const maxP = curMaxPos(idx);
        // Clamp: prevent crossing
        if (pos > maxP) pos = maxP;
        // Force DOM thumb position (one-way `value={}` doesn't sync during drag)
        el.value = String(pos);
        currencyMinPos = {...currencyMinPos, [idx]: pos};
        // Compute value with snap (snap value, not position — position snaps on release)
        const r = curRange(idx);
        let v: number;
        if (pos <= SLIDER_SNAP) {
            v = r.min;
        } else if (pos >= 100 - SLIDER_SNAP) {
            v = r.max;
        } else {
            v = curSliderPosToNum(idx, pos);
        }
        currencyStack = currencyStack.map((it, i) => (i === idx ? {...it, min: v} : it));
        applyFilter();
    }
    function updateCurrencyMaxSlider(idx: number, pos: number, el: HTMLInputElement) {
        const minP = curMinPos(idx);
        if (pos < minP) pos = minP;
        el.value = String(pos);
        currencyMaxPos = {...currencyMaxPos, [idx]: pos};
        const r = curRange(idx);
        let v: number;
        if (pos >= 100 - SLIDER_SNAP) {
            v = r.max;
        } else if (pos <= SLIDER_SNAP) {
            v = r.min;
        } else {
            v = curSliderPosToNum(idx, pos);
        }
        currencyStack = currencyStack.map((it, i) => (i === idx ? {...it, max: v} : it));
        applyFilter();
    }
    /** On mouseup: snap slider thumb position to boundary if within threshold. */
    function finalizeCurrencySlider(idx: number, el: HTMLInputElement, role: 'min' | 'max') {
        if (role === 'min') {
            let p = curMinPos(idx);
            if (p <= SLIDER_SNAP) p = 0;
            else if (p >= 100 - SLIDER_SNAP) p = 100;
            currencyMinPos = {...currencyMinPos, [idx]: p};
            el.value = String(p);
        } else {
            let p = curMaxPos(idx);
            if (p >= 100 - SLIDER_SNAP) p = 100;
            else if (p <= SLIDER_SNAP) p = 0;
            currencyMaxPos = {...currencyMaxPos, [idx]: p};
            el.value = String(p);
        }
    }

    function applyFilter() {
        onApply(currencyStack.length > 0 ? {type: 'currency-stack', items: currencyStack.map((i) => ({...i}))} : null);
    }

    /** An empty stack; the popover reports the cleared filter. */
    export function reset() {
        currencyStack = [];
        currencyToAdd = '';
        currencyOpenIdx = null;
        currencyMinPos = {};
        currencyMaxPos = {};
    }
</script>

<div class="currency-stack-filter">
    <div class="currency-add-row">
        <CurrencySearchSelect
            bind:value={currencyToAdd}
            compact={true}
            excludedCurrencies={usedCurrencies}
            allowedCurrencies={currencyOptions.length > 0 ? currencyOptions : undefined}
            placeholder={$t('table.filter.currencyStack.addCurrency') || 'Add currency…'}
            onchange={(v) => addCurrencyToStack(v)}
        />
    </div>
    {#if currencyStack.length === 0}
        <div class="currency-stack-empty" data-testid="filter-currency-empty">{$t('table.filter.currencyStack.empty') || 'Pick a currency to add a numeric range filter.'}</div>
    {:else}
        <ul class="currency-stack-list">
            {#each currencyStack as item, idx (item.code)}
                <li class="currency-stack-row" data-testid={`filter-currency-row-${item.code}`}>
                    <span class="currency-stack-code">{@html formatCurrencyCodeHtml(item.code)}</span>
                    <span class="currency-stack-range">
                        {#if item.min != null || item.max != null}
                            {item.min != null ? formatSliderNumber(item.min) : '−∞'} … {item.max != null ? formatSliderNumber(item.max) : '+∞'}
                        {:else}
                            <span class="currency-stack-any">{$t('table.filter.currencyStack.any') || 'any amount'}</span>
                        {/if}
                    </span>
                    <Button label={$t('table.filterLabel')} icon={FilterIcon} display="icon" variant="ghost" size="xs" dense expanded={currencyOpenIdx === idx} onclick={() => (currencyOpenIdx = currencyOpenIdx === idx ? null : idx)} data-testid={`filter-currency-funnel-${item.code}`} />
                    <Button label={$t('common.delete')} icon={Trash2} display="icon" variant="danger" size="xs" dense onclick={() => removeCurrencyFromStack(idx)} data-testid={`filter-currency-trash-${item.code}`} />
                    {#if currencyOpenIdx === idx}
                        {@const r = curRange(idx)}
                        <div class="currency-stack-range-editor number-filter" data-testid={`filter-currency-editor-${item.code}`}>
                            <div class="range-row">
                                <label class="range-label" for={`cur-min-${idx}`}>{$t('common.min')}</label>
                                <input type="number" use:numericArrows class="range-input" id={`cur-min-${idx}`} value={item.min ?? ''} onchange={(e) => updateCurrencyMin(idx, e.currentTarget.value)} data-testid={`filter-currency-min-${item.code}`} />
                            </div>
                            <div class="range-row">
                                <label class="range-label" for={`cur-max-${idx}`}>{$t('common.max')}</label>
                                <input type="number" use:numericArrows class="range-input" id={`cur-max-${idx}`} value={item.max ?? ''} onchange={(e) => updateCurrencyMax(idx, e.currentTarget.value)} data-testid={`filter-currency-max-${item.code}`} />
                            </div>
                            <!-- Linear dual range slider — same UX as `type:'number'`, scoped to per-currency min/max. -->
                            <div class="size-slider-container">
                                <div class="size-slider-track">
                                    <div class="size-slider-range" style="left: {curMinPos(idx)}%; right: {100 - curMaxPos(idx)}%"></div>
                                    <div class="slider-tick" style="left: 25%"></div>
                                    <div class="slider-tick" style="left: 50%"></div>
                                    <div class="slider-tick" style="left: 75%"></div>
                                </div>
                                <input
                                    type="range"
                                    class="size-slider size-slider-min"
                                    min="0"
                                    max="100"
                                    value={curMinPos(idx)}
                                    oninput={(e) => updateCurrencyMinSlider(idx, Number(e.currentTarget.value), e.currentTarget)}
                                    onchange={(e) => finalizeCurrencySlider(idx, e.currentTarget, 'min')}
                                    data-testid="filter-currency-slider-min-{item.code}"
                                />
                                <input
                                    type="range"
                                    class="size-slider size-slider-max"
                                    min="0"
                                    max="100"
                                    value={curMaxPos(idx)}
                                    oninput={(e) => updateCurrencyMaxSlider(idx, Number(e.currentTarget.value), e.currentTarget)}
                                    onchange={(e) => finalizeCurrencySlider(idx, e.currentTarget, 'max')}
                                    data-testid="filter-currency-slider-max-{item.code}"
                                />
                            </div>
                            <div class="size-slider-labels">
                                <span>{formatSliderNumber(r.min)}</span>
                                <span class="slider-label-mid">{formatSliderNumber(curSliderPosToNum(idx, 25))}</span>
                                <span class="slider-label-mid">{formatSliderNumber(curSliderPosToNum(idx, 50))}</span>
                                <span class="slider-label-mid">{formatSliderNumber(curSliderPosToNum(idx, 75))}</span>
                                <span>{formatSliderNumber(r.max)}</span>
                            </div>
                        </div>
                    {/if}
                </li>
            {/each}
        </ul>
    {/if}
</div>

<style>
    /* Currency-stack filter */
    .currency-stack-filter {
        display: flex;
        flex-direction: column;
        gap: 0.5rem;
        min-width: min(280px, 100%);
    }
    .currency-add-row {
        display: flex;
        align-items: center;
    }
    .currency-stack-empty {
        font-size: 0.75rem;
        color: var(--lf-text-muted);
        text-align: center;
        padding: 0.5rem;
        max-width: 200px;
        margin: 0 auto;
        /* Same inherited-nowrap issue as .enum-empty above — reset explicitly. */
        white-space: normal;
    }
    .currency-stack-list {
        list-style: none;
        margin: 0;
        padding: 0;
        display: flex;
        flex-direction: column;
        gap: 0.25rem;
    }
    .currency-stack-row {
        position: relative;
        display: grid;
        grid-template-columns: auto 1fr auto auto;
        align-items: center;
        gap: 0.4rem;
        padding: 0.3rem 0.5rem;
        border: 1px solid var(--lf-border-subtle);
        border-radius: 6px;
        background: var(--lf-surface-panel);
    }

    .currency-stack-code {
        font-weight: 600;
        font-size: 0.75rem;
        color: var(--lf-link);
    }

    .currency-stack-range {
        font-size: 0.75rem;
        color: var(--lf-text-secondary);
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
        max-width: 120px;
    }

    .currency-stack-any {
        color: var(--lf-text-muted);
        font-style: italic;
    }

    /* Specific enough to win over the popover's shared `.number-filter` gap, which this editor also carries. */
    .currency-stack-row .currency-stack-range-editor {
        grid-column: 1 / -1;
        margin-top: 0.4rem;
        padding-top: 0.4rem;
        border-top: 1px dashed var(--lf-border-subtle);
        display: flex;
        flex-direction: column;
        gap: 0.3rem;
    }
</style>
