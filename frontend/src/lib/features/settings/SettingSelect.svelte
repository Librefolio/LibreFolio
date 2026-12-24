<script lang="ts">
    /**
     * SettingSelect.svelte - Svelte 5
     * Select dropdown setting with inline actions (like GlobalSettingsTab)
     * Uses SimpleSelect for better mobile support
     */
    import {_} from '$lib/i18n';
    import {type SelectOption, SimpleSelect} from '$lib/components/ui/select';
    import type {Component} from 'svelte';
    import SettingActions from './SettingActions.svelte';

    interface Props {
        value: string;
        options?: SelectOption[];
        label: string;
        hint?: string;
        icon?: Component | null;
        isModified?: boolean;
        isNonDefault?: boolean;
        isLocked?: boolean;
        isSaving?: boolean;
        loading?: boolean;
        /** Render without the standalone row padding/border — for embedding inside a padded card container. */
        embedded?: boolean;
        /** Long options: a wider field, with its actions below it, so the label keeps its room. */
        wide?: boolean;
        onsave?: () => void;
        onundo?: () => void;
        onreset?: () => void;
        onchange?: (value: string) => void;
    }

    let {value = $bindable(''), options = [], label, hint = '', icon = null, isModified = false, isNonDefault = false, isLocked = false, isSaving = false, loading = false, embedded = false, wide = false, onsave, onundo, onreset, onchange}: Props = $props();

    function handleChange(newValue: string) {
        value = newValue;
        onchange?.(newValue);
    }
</script>

<div class="setting-row flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3 text-lf-primary {embedded ? '' : 'py-4 border-b border-lf-subtle last:border-0'}">
    <!-- Left: Label and hint -->
    <div class="flex-1 min-w-0">
        <div class="flex items-center text-sm font-medium text-lf-secondary">
            {#if icon}
                {@const Icon = icon}
                <Icon size={16} class="mr-2 text-lf-muted" />
            {/if}
            {label}
        </div>
        {#if hint}
            <p class="text-xs text-lf-muted mt-1">{hint}</p>
        {/if}
    </div>

    <!-- Right: Actions + Select - On mobile, full width aligned right -->
    <div class="flex gap-2 self-end sm:self-auto {wide ? 'flex-col-reverse items-end' : 'items-center sm:space-x-3'}">
        <SettingActions {isModified} {isNonDefault} {isLocked} {isSaving} {onsave} {onundo} {onreset} />

        <!-- SimpleSelect dropdown - responsive width -->
        <div class={wide ? 'w-60' : 'w-40 sm:w-48'}>
            <!-- `auto`: the last row of a page has no room below, and the list would end off screen -->
            <SimpleSelect bind:value dropdownPosition="auto" disabled={isLocked} {loading} onchange={handleChange} {options} optionTestId={(option) => `setting-select-option-${option.value}`} placeholder={$_('common.select')} />
        </div>
    </div>
</div>
