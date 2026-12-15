<!--
  Text filter of a DataTableColumnFilter popover: the text and how it matches. Applies 300 ms after the last
  keystroke; the match mode and the ✕ apply at once.
-->
<script lang="ts">
    import {onDestroy} from 'svelte';
    import {t} from '$lib/i18n';
    import {Search, X} from 'lucide-svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import type {FilterValue} from '../types';

    type TextMatchMode = 'contains' | 'startsWith' | 'endsWith' | 'equals';

    interface Props {
        initialValue: FilterValue | null;
        onApply: (filter: FilterValue | null) => void;
    }

    let {initialValue, onApply}: Props = $props();

    function getInitialTextValue(): string {
        return initialValue?.type === 'text' ? initialValue.value : '';
    }

    function getInitialTextMatchMode(): TextMatchMode {
        return initialValue?.type === 'text' ? initialValue.matchMode : 'contains';
    }

    let textValue = $state(getInitialTextValue());
    let textMatchMode: TextMatchMode = $state(getInitialTextMatchMode());

    // Auto-apply for text filter with debounce
    let debounceTimer: ReturnType<typeof setTimeout> | null = null;

    function autoApplyTextFilter() {
        if (debounceTimer) clearTimeout(debounceTimer);
        debounceTimer = setTimeout(() => {
            applyFilter();
        }, 300);
    }

    function applyFilter() {
        onApply(textValue.trim() ? {type: 'text', value: textValue.trim(), matchMode: textMatchMode} : null);
    }

    onDestroy(() => {
        if (debounceTimer) clearTimeout(debounceTimer);
    });

    /** Back to an empty field; the popover reports the cleared filter. */
    export function reset() {
        textValue = '';
        textMatchMode = 'contains';
    }
</script>

<div class="text-filter">
    <div class="search-input-wrapper">
        <Search size={14} class="search-icon" />
        <input type="text" class="filter-input" placeholder={$t('common.search')} bind:value={textValue} oninput={autoApplyTextFilter} id="text-filter-input" data-testid="filter-text-input" />
        {#if textValue}
            <span class="clear-input-slot">
                <Button
                    label={$t('common.clear')}
                    icon={X}
                    display="icon"
                    variant="ghost"
                    size="xs"
                    pill
                    dense
                    data-testid="filter-text-clear"
                    onclick={() => {
                        textValue = '';
                        applyFilter();
                    }}
                />
            </span>
        {/if}
    </div>
    <select class="match-mode-select" bind:value={textMatchMode} onchange={applyFilter} id="text-match-mode-select" data-testid="filter-text-match-mode">
        <option value="contains">{$t('filter.contains')}</option>
        <option value="startsWith">{$t('filter.startsWith')}</option>
        <option value="endsWith">{$t('filter.endsWith')}</option>
        <option value="equals">{$t('filter.equals')}</option>
    </select>
</div>

<style>
    .match-mode-select {
        width: 100%;
        padding: 0.375rem 0.5rem;
        font-size: 0.8125rem;
        border: 1px solid var(--lf-border-input);
        border-radius: 6px;
        background: var(--lf-surface-field);
        color: var(--lf-text-primary);
        cursor: pointer;
    }
</style>
