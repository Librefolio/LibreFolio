<!--
  Value-list filter of a DataTableColumnFilter popover, for `enum` and `multi-enum` columns: a searchable list of
  ticks with «select all» / «clear all». The two differ in what counts as a filter: an `enum` list with every value
  ticked filters nothing, a `multi-enum` (tags-like) keeps whatever is ticked.
-->
<script lang="ts">
    import {t} from '$lib/i18n';
    import {Check, Search, X} from 'lucide-svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {overflowScrollTextClass} from '$lib/utils/overflowScroll';
    import {scrollOnOverflow} from '$lib/actions/scrollOnOverflow';
    import type {EnumOption, FilterValue} from '../types';

    interface Props {
        type: 'enum' | 'multi-enum';
        enumOptions: EnumOption[];
        initialValue: FilterValue | null;
        onApply: (filter: FilterValue | null) => void;
    }

    let {type, enumOptions, initialValue, onApply}: Props = $props();

    let testIdPrefix = $derived(type === 'multi-enum' ? 'filter-multi-enum' : 'filter-enum');

    // Start with an empty selection (= no filter)
    function getInitialSelection(): Set<string> {
        return new Set(initialValue && (initialValue.type === 'enum' || initialValue.type === 'multi-enum') && initialValue.type === type ? initialValue.selected : []);
    }

    let selected: Set<string> = $state(getInitialSelection());
    let search = $state('');

    function handleEnumIconError(event: Event) {
        const img = event.currentTarget as HTMLImageElement;
        try {
            const fallbacks = JSON.parse(img.dataset.fallbacks || '[]') as string[];
            const next = fallbacks.shift();
            if (next) {
                img.dataset.fallbacks = JSON.stringify(fallbacks);
                img.src = next;
                return;
            }
        } catch {
            // Ignore malformed fallback metadata and fall back to dot-only UI.
        }
        img.style.visibility = 'hidden';
    }

    /**
     * One "contains, case-insensitive, label OR hidden searchText" rule, shared by both the enum
     * and multi-enum lists so their search can never drift apart again. The multi-enum branch used
     * to match on the label alone, which left every option whose query lived only in `searchText`
     * (an ISIN standing behind an asset name, say) unreachable — the box looked live but filtered
     * nothing the user typed.
     */
    function optionMatchesQuery(option: EnumOption, rawQuery: string): boolean {
        const q = rawQuery.trim().toLowerCase();
        if (q === '') return true;
        return option.label.toLowerCase().includes(q) || (option.searchText?.toLowerCase().includes(q) ?? false);
    }
    let filteredOptions = $derived(search.trim() === '' ? enumOptions : enumOptions.filter((o) => optionMatchesQuery(o, search)));

    function toggle(value: string) {
        if (selected.has(value)) {
            selected.delete(value);
        } else {
            selected.add(value);
        }
        selected = new Set(selected);
        applyFilter();
    }

    function selectAll() {
        // Scoped to what the search left on screen: ticking rows the user filtered away would select
        // things they can no longer see. With no query active, `filteredOptions` is the whole list, so
        // the plain "select all" is unchanged.
        if (type === 'multi-enum') {
            // It *adds* to the selection rather than replacing it. Replacing looks identical with no
            // query, but with one active it silently unticks everything the search is hiding — so
            // searching, ticking, searching again and ticking again would keep only the last batch.
            // That is "select only these" wearing the label "select all".
            selected = new Set([...selected, ...filteredOptions.map((o) => o.value)]);
        } else {
            selected = new Set(filteredOptions.map((o) => o.value));
        }
        applyFilter();
    }

    function clearAll() {
        selected = new Set();
        applyFilter();
    }

    function applyFilter() {
        const isFilter = type === 'multi-enum' ? selected.size > 0 : selected.size < enumOptions.length && selected.size > 0;
        onApply(isFilter ? {type, selected: Array.from(selected)} : null);
    }

    /** Nothing ticked and an empty search; the popover reports the cleared filter. */
    export function reset() {
        selected = new Set();
        search = '';
    }
</script>

<div class="enum-filter">
    <div class="enum-actions">
        <Button label={$t('common.selectAll')} variant="secondary" size="xs" dense class="flex-1" onclick={selectAll} data-testid="{testIdPrefix}-select-all" />
        <Button label={$t('common.clearAll')} variant="secondary" size="xs" dense class="flex-1" onclick={clearAll} data-testid="{testIdPrefix}-clear-all" />
    </div>
    <div class="search-input-wrapper">
        <Search size={14} class="search-icon" />
        <input type="text" class="filter-input" placeholder={$t('common.search')} bind:value={search} data-testid="{testIdPrefix}-search" />
        {#if search}
            <span class="clear-input-slot">
                <Button label={$t('common.clear')} icon={X} display="icon" variant="ghost" size="xs" pill dense onclick={() => (search = '')} data-testid="{testIdPrefix}-search-clear" />
            </span>
        {/if}
    </div>
    <div class="enum-list">
        {#if filteredOptions.length === 0}
            <div class="enum-empty" data-testid="{testIdPrefix}-empty">{$t('table.filter.empty') || 'No options'}</div>
        {:else}
            <div role="listbox" aria-multiselectable="true" aria-label={$t('table.filterLabel')}>
                {#each filteredOptions as option}
                    {@const iconCandidates = option.iconCandidates?.length ? option.iconCandidates : option.iconUrl ? [option.iconUrl] : []}
                    <button type="button" role="option" aria-selected={selected.has(option.value)} class="enum-option" onclick={() => toggle(option.value)} data-testid={`${testIdPrefix}-option-${option.value}`} data-checked={selected.has(option.value)}>
                        <span class="enum-checkbox" class:checked={selected.has(option.value)}>
                            {#if selected.has(option.value)}
                                <Check size={12} />
                            {/if}
                        </span>
                        <span class="enum-icon-wrapper">
                            {#if option.dotColor}
                                <span class="enum-option-dot" style="background:{option.dotColor}"></span>
                            {/if}
                            {#if iconCandidates.length > 0}
                                <img src={iconCandidates[0]} alt="" class="enum-option-icon enum-icon-overlay" data-fallbacks={JSON.stringify(iconCandidates.slice(1))} onerror={handleEnumIconError} referrerpolicy="no-referrer" />
                            {/if}
                        </span>
                        <span use:scrollOnOverflow class="enum-label {overflowScrollTextClass}" title={option.label}>{option.label}</span>
                        {#if option.count != null}
                            <span class="enum-count">{option.count}</span>
                        {/if}
                    </button>
                {/each}
            </div>
        {/if}
    </div>
</div>

<style>
    /* Enum filter */
    .enum-actions {
        display: flex;
        gap: 0.5rem;
        margin-bottom: 0.5rem;
    }

    .enum-list {
        max-height: 180px;
        overflow-y: auto;
        border: 1px solid var(--lf-border-subtle);
        border-radius: 6px;
    }

    .enum-option {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        width: 100%;
        padding: 0.375rem 0.5rem;
        border: none;
        background: transparent;
        color: var(--lf-text-secondary);
        font-size: 0.8125rem;
        text-align: left;
        cursor: pointer;
        transition: background 0.15s;
    }

    .enum-option:hover {
        background: var(--lf-surface-hover);
    }

    .enum-checkbox {
        display: flex;
        align-items: center;
        justify-content: center;
        width: 16px;
        height: 16px;
        border: 1px solid var(--lf-border-input);
        border-radius: 3px;
        background: var(--lf-surface-field);
        transition: all 0.15s;
    }

    .enum-checkbox.checked {
        background: var(--lf-checked);
        border-color: var(--lf-checked);
        color: var(--lf-on-checked);
    }

    .enum-empty {
        padding: 0.5rem;
        font-size: 0.75rem;
        color: var(--lf-text-muted);
        text-align: center;
        max-width: 200px;
        margin: 0 auto;
        /* .filter-popover is rendered inside the column <th> in the DOM (only escaped
         * visually via position:fixed) and th { white-space: nowrap } in DataTable.svelte
         * is inherited straight through — max-width alone can't wrap text while nowrap
         * is still inherited, so it must be reset explicitly here. */
        white-space: normal;
    }

    /* flex/min-width let this shrink inside .enum-option instead of forcing the row (and
     * the whole popover) wider than intended; overflow-x-hidden/whitespace-nowrap/block come
     * from overflowScrollTextClass (applied in the markup) for the auto-scroll marquee —
     * same pattern as AssetCard/BrokerCard for long names. */
    .enum-label {
        flex: 1 1 auto;
        min-width: 0;
    }

    .enum-option-icon {
        width: 1rem;
        height: 1rem;
        object-fit: contain;
        flex-shrink: 0;
        border-radius: 2px;
    }

    /* Overlay wrapper: dot as background, img absolutely positioned on top */
    .enum-icon-wrapper {
        position: relative;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 1rem;
        height: 1rem;
        flex-shrink: 0;
    }

    .enum-icon-wrapper .enum-option-dot {
        position: absolute;
    }

    .enum-icon-wrapper .enum-option-icon {
        position: absolute;
        width: 1rem;
        height: 1rem;
    }

    .enum-option-dot {
        display: inline-block;
        width: 0.625rem;
        height: 0.625rem;
        border-radius: 9999px;
        flex-shrink: 0;
        box-shadow: 0 0 0 1px color-mix(in oklab, var(--lf-text-primary) 8%, transparent);
    }

    .enum-count {
        margin-left: auto;
        font-size: 0.6875rem;
        font-variant-numeric: tabular-nums;
        color: var(--lf-text-secondary);
        background: var(--lf-surface-neutral);
        padding: 0 0.35rem;
        border-radius: 9999px;
        min-width: 1.25rem;
        text-align: center;
        line-height: 1.4;
    }
</style>
