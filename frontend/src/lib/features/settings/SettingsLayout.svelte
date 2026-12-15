<script lang="ts">
    import type {ComponentType, Snippet} from 'svelte';
    /**
     * SettingsLayout.svelte
     * Responsive layout for settings pages
     * - Desktop: 2-column (sidebar + content)
     * - Mobile: custom dropdown + content
     * - Every category entry publishes a `data-testid` and its selected state as `aria-selected` (a tab in the
     *   sidebar, an option in the dropdown: project 85)
     * - The menu, sidebar and dropdown, is the shared `SettingsCategoryNav` (project 76, S1a)
     */
    import {_} from '$lib/i18n';
    import {Lock, Unlock} from 'lucide-svelte';
    import SettingBulkActions from './SettingBulkActions.svelte';
    import SettingsCategoryNav from './SettingsCategoryNav.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';

    interface Category {
        id: string;
        icon: ComponentType;
        labelKey: string;
    }

    interface Props {
        categories?: Category[];
        selectedCategory?: string;
        hasChanges?: boolean;
        hasNonDefaults?: boolean;
        isLocked?: boolean;
        showLock?: boolean;
        title?: string;
        description?: string;
        isSaving?: boolean;
        onsaveAll?: () => void;
        onundoAll?: () => void;
        onresetAll?: () => void;
        ontoggleLock?: () => void;
        /** Publishes "an async operation is in flight" — a load or a save — on the
         *  layout root as `data-busy`, the attribute `waitForSettled()` reads. Both
         *  a test and a screen reader can then read the state directly instead of
         *  inferring it from a disabled button somewhere else in the tree. */
        isBusy?: boolean;
        children?: Snippet;
    }

    let {categories = [], selectedCategory = $bindable(''), hasChanges = false, hasNonDefaults = false, isLocked = false, showLock = false, title = '', description = '', isSaving = false, onsaveAll, onundoAll, onresetAll, ontoggleLock, isBusy = false, children}: Props = $props();

    // Get selected category label for display
    const selectedCategoryLabel = $derived(selectedCategory === '' ? $_('settings.all') : $_(categories.find((c) => c.id === selectedCategory)?.labelKey || 'settings.all'));

    // Get selected category icon
    const selectedCategoryIcon = $derived(selectedCategory === '' ? null : categories.find((c) => c.id === selectedCategory)?.icon || null);

    // «All» (id '', test key `all`) and every category, as the shared menu draws them; the labels follow the language
    const navEntries = $derived([{id: '', testKey: 'all', label: $_('settings.all')}, ...categories.map((category) => ({id: category.id, icon: category.icon, label: $_(category.labelKey)}))]);

    function selectCategory(id: string) {
        selectedCategory = id;
    }
</script>

<SettingsCategoryNav entries={navEntries} mode="phone" onselect={selectCategory} selected={selectedCategory} testIdPrefix="settings" triggerIcon={selectedCategoryIcon} triggerLabel={selectedCategoryLabel} />

<div class="flex flex-col sm:flex-row gap-4 sm:gap-6 min-h-[300px] sm:min-h-[400px] text-lf-primary" data-testid="settings-layout" data-busy={isBusy ? 'true' : 'false'} aria-busy={isBusy}>
    <SettingsCategoryNav entries={navEntries} mode="sidebar" onselect={selectCategory} selected={selectedCategory} testIdPrefix="settings" />

    <!-- Right side: Settings content -->
    <div class="flex-1 space-y-4">
        <!-- Header with actions - Title and icons on same row, description below -->
        <div class="pb-4 border-b border-lf-subtle">
            <div class="flex items-center justify-between gap-2 mb-1 min-h-[36px]">
                <h3 class="text-lg font-semibold text-lf-primary">{title}</h3>

                <!-- Action buttons - inline with title -->
                {#if showLock || hasChanges || hasNonDefaults}
                    <div class="flex items-center gap-1 flex-shrink-0">
                        <SettingBulkActions {hasChanges} {hasNonDefaults} {isLocked} {isSaving} {onsaveAll} {onundoAll} {onresetAll} />
                        {#if showLock}
                            <Button label={isLocked ? $_('settings.unlock') : $_('settings.lock')} icon={isLocked ? Lock : Unlock} display="icon" variant="ghost" tone={isLocked ? 'danger' : 'success'} onclick={() => ontoggleLock?.()} />
                        {/if}
                    </div>
                {/if}
            </div>
            {#if description}
                <p class="text-sm text-lf-muted">{description}</p>
            {/if}
        </div>

        <!-- Content -->
        <div class="space-y-4">
            {@render children?.()}
        </div>
    </div>
</div>
