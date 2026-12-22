<script lang="ts">
    /**
     * BrokerIcon.svelte
     * Unified broker icon component. Fallback chain (invariant):
     *   1. custom icon_url
     *   2. default_import_plugin icon (async, shared cache), when the plugin is made for a broker
     *   3. portal_icon_url (the portal site's icon, served by the instance)
     *   4. default_import_plugin icon, when the plugin is a generic fallback such as the generic CSV
     *   5. System briefcase icon
     *
     * All chain logic lives in brokerIconChain.svelte.ts — do not duplicate.
     * Svelte 5 runes.
     */
    import {Briefcase} from 'lucide-svelte';
    import {_} from '$lib/i18n';
    import {ensureBrokerIconFieldsLoaded} from '$lib/stores/reference/brokerStore';
    import {createBrokerIconChain} from '$lib/utils/broker/brokerIconChain.svelte';
    import {normalizeBrokerIconField} from '$lib/utils/broker/brokerHelpers';

    // Props
    interface Props {
        brokerId?: number | null;
        iconUrl?: string | null;
        portalIconUrl?: string | null;
        pluginCode?: string | null;
        altText?: string;
        size?: 'sm' | 'md' | 'lg' | number;
    }

    let {brokerId = null, iconUrl = null, portalIconUrl = null, pluginCode = null, altText, size = 'md'}: Props = $props();
    // An empty altText is decorative on purpose (an icon inside a named control): only a missing one takes the default.
    const alt = $derived(altText ?? $_('brokers.iconAlt'));

    // Size mappings
    const presetSizes = {
        sm: {container: 24, icon: 16},
        md: {container: 40, icon: 20},
        lg: {container: 64, icon: 28},
    };
    let sizeConfig = $derived.by(() => {
        if (typeof size === 'number') {
            return {container: size, icon: Math.max(12, Math.round(size * 0.6))};
        }
        return presetSizes[size];
    });

    // Shared reactive fallback chain
    const chain = createBrokerIconChain(() => ({
        icon_url: iconUrl,
        portal_icon_url: portalIconUrl,
        default_import_plugin: pluginCode,
    }));

    $effect(() => {
        if (brokerId == null || brokerId <= 0) return;
        if (normalizeBrokerIconField(iconUrl) || normalizeBrokerIconField(portalIconUrl) || normalizeBrokerIconField(pluginCode)) {
            return;
        }
        void ensureBrokerIconFieldsLoaded(brokerId);
    });
</script>

<div class="broker-icon rounded-full bg-lf-selected flex items-center justify-center shrink-0 overflow-hidden" style="width:{sizeConfig.container}px;height:{sizeConfig.container}px">
    {#if chain.currentDisplayUrl}
        {#key chain.currentDisplayUrl}
            <img src={chain.currentDisplayUrl} {alt} class="w-full h-full object-contain {chain.imageLoaded ? '' : 'opacity-0'}" onload={chain.handleLoad} onerror={chain.handleError} referrerpolicy="no-referrer" data-testid="broker-icon-img" />
        {/key}
    {/if}

    {#if !chain.imageLoaded || !chain.currentDisplayUrl}
        <div class="absolute inset-0 flex items-center justify-center" data-testid="broker-icon-fallback">
            <Briefcase size={sizeConfig.icon} class="text-lf-link" />
        </div>
    {/if}
</div>

<style>
    .broker-icon {
        position: relative;
    }

    img {
        transition: opacity 0.2s ease-in-out;
    }
</style>
