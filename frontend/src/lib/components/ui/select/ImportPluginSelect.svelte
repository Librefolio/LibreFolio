<script lang="ts">
    /**
     * ImportPluginSelect - Svelte 5
     * Reusable dropdown for selecting import plugins.
     * Uses SearchSelect with broker icons for better UX.
     * Supports filtering by compatible plugins (from BrimFile.compatible_plugins).
     */
    import {onMount} from 'svelte';
    import {_} from '$lib/i18n';
    import type {BrimPlugin} from '$lib/types';
    import {importPluginCatalogue} from '$lib/stores/reference/pluginCatalogues';
    import {isCatalogueSessionChange} from '$lib/stores/reference/referenceCatalogue';
    import {SearchSelect, type SelectOption} from '$lib/components/ui/select';
    import BrokerIcon from '$lib/components/ui/display/BrokerIcon.svelte';
    import {brimPluginDescription, brimPluginName} from '$lib/utils/brim/pluginText';
    import {logLocalError} from '$lib/api/apiErrorConsole';

    interface Props {
        value?: string;
        disabled?: boolean;
        placeholder?: string;
        /** When set, only show these plugins (ordered by priority from backend) */
        compatiblePlugins?: string[];
        /** When true, hides the description paragraph below the select (for use in compact table cells) */
        compact?: boolean;
        onchange?: (value: string) => void;
    }

    let {value = $bindable(''), disabled = false, placeholder = '', compatiblePlugins, compact = false, onchange}: Props = $props();

    /** The list the session already holds is drawn at once. */
    const held = importPluginCatalogue.peek() as BrimPlugin[] | undefined;
    let plugins: BrimPlugin[] = $state.raw(held ?? []);
    let loading = $state(held === undefined);
    let error: string | null = $state(null);

    // Filter and order plugins by compatible list
    let filteredPlugins = $derived.by(() => {
        if (!compatiblePlugins || compatiblePlugins.length === 0) return plugins;
        // Preserve order from compatiblePlugins (sorted by priority desc from backend)
        const pluginMap = new Map(plugins.map((p) => [p.code, p]));
        const ordered: BrimPlugin[] = [];
        for (const code of compatiblePlugins) {
            const p = pluginMap.get(code);
            if (p) ordered.push(p);
        }
        return ordered;
    });

    // Convert plugins to SelectOption format with icon_url in data; name and description in the UI language
    let pluginOptions: SelectOption[] = $derived(
        filteredPlugins.map((p) => ({
            value: p.code,
            label: brimPluginName(p, $_),
            searchText: brimPluginDescription(p, $_),
            icon: (p.icon_url as string | null | undefined) || undefined,
            data: p,
        })),
    );

    // Get selected plugin info
    let selectedPlugin = $derived(plugins.find((p) => p.code === value));
    let selectedDescription = $derived(selectedPlugin ? brimPluginDescription(selectedPlugin, $_) : '');

    onMount(() => {
        void loadPlugins();
    });

    /** The session's list: asked of the server only when none is held or it turned old. */
    async function loadPlugins() {
        error = null;
        try {
            plugins = ((await importPluginCatalogue.load()) as BrimPlugin[]) || [];
        } catch (e) {
            if (isCatalogueSessionChange(e)) return;
            logLocalError('Failed to load import plugins:', e);
            if (plugins.length === 0) error = 'Failed to load plugins';
        } finally {
            loading = false;
        }
    }

    function getDescription(option: SelectOption): string | undefined {
        return option.searchText || undefined;
    }

    function handleChange(newValue: string) {
        value = newValue;
        onchange?.(newValue);
    }
</script>

<div class="import-plugin-select text-lf-primary" data-testid="import-plugin-select">
    <SearchSelect bind:value {disabled} inlineSearch={true} {loading} onchange={handleChange} options={pluginOptions} placeholder={placeholder || $_('brokers.selectPlugin')}>
        {#snippet item(option)}
            <div class="flex items-center gap-2">
                <BrokerIcon iconUrl={option.icon} altText={option.label} size="sm" />
                <div class="min-w-0 flex-1">
                    <div class="text-sm font-medium">{option.label}</div>
                    {#if getDescription(option)}
                        <div class="text-xs text-lf-muted truncate">{getDescription(option)}</div>
                    {/if}
                </div>
            </div>
        {/snippet}
        {#snippet selectedItem(option)}
            <div class="flex items-center gap-2">
                <BrokerIcon iconUrl={option.icon} altText={option.label} size="sm" />
                <span class="truncate">{option.label}</span>
            </div>
        {/snippet}
    </SearchSelect>

    {#if !compact}
        {#if loading}
            <p class="text-xs text-lf-muted mt-1">{$_('common.loading')}</p>
        {:else if error}
            <p class="text-xs text-lf-danger mt-1">{error}</p>
        {:else if selectedDescription}
            <p class="text-xs text-lf-muted mt-1">{selectedDescription}</p>
        {/if}
    {/if}
</div>
