<script lang="ts">
    import type {ComponentType} from 'svelte';
    /**
     * SettingTheme.svelte
     * Theme setting with radio buttons and inline actions
     */
    import {_} from '$lib/i18n';
    import SettingActions from './SettingActions.svelte';
    import PreferenceSourceBadge from '$lib/components/ui/PreferenceSourceBadge.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';

    interface Props {
        value?: 'light' | 'dark' | 'auto';
        label: string;
        hint?: string;
        icon?: ComponentType | null;
        isModified?: boolean;
        isNonDefault?: boolean;
        isLocked?: boolean;
        isSaving?: boolean;
        /** Render without the standalone row padding/border — for embedding inside a padded card container. */
        embedded?: boolean;
        onsave?: () => void;
        onundo?: () => void;
        onreset?: () => void;
        onchange?: (value: 'light' | 'dark' | 'auto') => void;
        /** The value follows the administrator's default (lot UIP): a «Global» badge beside the label. */
        followsGlobal?: boolean;
        /** The saved value is «Auto», the browser decides (lot UIP): an «Auto» badge beside the label. */
        showAutoBadge?: boolean;
        /** Prefix of the badges' test ids: `<prefix>-badge-global`, `<prefix>-badge-auto`. */
        badgeTestIdPrefix?: string;
    }

    let {value = $bindable('auto'), label, hint = '', icon = null, isModified = false, isNonDefault = false, isLocked = false, isSaving = false, embedded = false, onsave, onundo, onreset, onchange, followsGlobal = false, showAutoBadge = false, badgeTestIdPrefix = 'setting-theme'}: Props = $props();

    const themeOptions: Array<{value: 'light' | 'dark' | 'auto'; labelKey: string}> = [
        {value: 'light', labelKey: 'settings.themeLight'},
        {value: 'dark', labelKey: 'settings.themeDark'},
        {value: 'auto', labelKey: 'settings.themeAuto'},
    ];

    function selectTheme(theme: 'light' | 'dark' | 'auto') {
        if (isLocked) return;
        value = theme;
        onchange?.(value);
    }
</script>

<div class="setting-row flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3 text-lf-primary {embedded ? '' : 'py-4 border-b border-lf-subtle last:border-0'}">
    <!-- Left: Label and hint -->
    <div class="flex-1 min-w-0">
        <div class="flex flex-wrap items-center gap-x-2 gap-y-1 text-sm font-medium text-lf-secondary">
            <span class="flex items-center">
                {#if icon}
                    {@const Icon = icon}
                    <Icon size={16} class="mr-2 text-lf-muted" />
                {/if}
                {label}
            </span>
            {#if followsGlobal}
                <PreferenceSourceBadge kind="global" testId="{badgeTestIdPrefix}-badge-global" />
            {/if}
            {#if showAutoBadge}
                <PreferenceSourceBadge kind="auto" testId="{badgeTestIdPrefix}-badge-auto" />
            {/if}
        </div>
        {#if hint}
            <p class="text-xs text-lf-muted mt-1">{hint}</p>
        {/if}
    </div>

    <!-- Right: Actions + Radio buttons - On mobile, full width aligned right -->
    <div class="flex items-center gap-2 sm:space-x-3 self-end sm:self-auto">
        <SettingActions {isModified} {isNonDefault} {isLocked} {isSaving} {onsave} {onundo} {onreset} />

        <!-- Radio buttons - wrap on mobile if needed -->
        <div class="flex flex-wrap gap-2">
            {#each themeOptions as option}
                <Button label={$_(option.labelKey)} pressed={value === option.value} reason={isLocked ? $_('settings.global.lockedReason') : undefined} reasonCode={isLocked ? 'locked' : undefined} onclick={() => selectTheme(option.value)} data-testid="setting-theme-option-{option.value}" />
            {/each}
        </div>
    </div>
</div>
