/**
 * Broker Helpers — Shared utility functions for broker icon resolution.
 *
 * Priority for all icon lookups (matches `brokerIconChain.svelte.ts`):
 *  1. icon_url — explicitly uploaded by the user (most reliable)
 *  2. default_import_plugin → cached plugin icon, when the plugin is made for a broker
 *  3. portal_icon_url — the portal site's icon, served by the instance
 *  4. default_import_plugin → cached plugin icon, when the plugin is a generic fallback
 *     (`isFallbackPlugin`: the generic CSV's icon is the same for every broker)
 *  5. caller UI fallback (usually system briefcase icon)
 *
 * For reactive multi-URL fallback with load-error retry, use
 * `createBrokerIconChain` from `brokerIconChain.svelte.ts`.
 *
 * @module utils/brokerHelpers
 */

import type {BrokerLike} from './brokerColors';
import {importPluginCatalogue} from '$lib/stores/reference/pluginCatalogues';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {isFallbackPlugin} from '$lib/utils/brim/pluginKind';
import briefcaseRaw from 'lucide-static/icons/briefcase.svg?raw';
import {iconSvg} from '$lib/utils/icons/iconSvg';

/** Minimal shape for broker icon resolution (subset of BrokerLike). */
export interface BrokerIconSource {
    icon_url?: string | null;
    /** The portal's icon, served by the instance (`portal_icon_url` of the API). Never built from `portal_url`. */
    portal_icon_url: string | null;
    default_import_plugin?: string | null;
}

/** What the helpers read: a cached record, which may not carry every field yet. */
export type BrokerIconRecord = Omit<BrokerIconSource, 'portal_icon_url'> & {portal_icon_url?: string | null};

export type BrokerIconExhaustedAction = 'hide' | 'show-next-sibling';

export interface BrokerIconHtmlOptions {
    width?: number;
    height?: number;
    className?: string;
    style?: string;
    alt?: string;
    referrerPolicy?: string;
    onExhausted?: BrokerIconExhaustedAction;
}

// ============================================================================
// Plugin icons — read off the session's import-plugin list.
// ============================================================================

interface PluginIcons {
    from: unknown;
    icons: Map<string, string>;
    /** Generic fallback plugins (`isFallbackPlugin`): their icon comes after the portal's icon. */
    fallbacks: Set<string>;
}

let pluginIconIndex: PluginIcons = {from: undefined, icons: new Map(), fallbacks: new Set()};

/** The icons of the list held now, indexed once per answer: the old ones stand until a new answer lands, none after an account change. */
function pluginIcons(): PluginIcons {
    const plugins = importPluginCatalogue.peek();
    if (plugins === pluginIconIndex.from) return pluginIconIndex;
    const index: PluginIcons = {from: plugins, icons: new Map(), fallbacks: new Set()};
    for (const p of plugins ?? []) {
        const rawIcon = p?.icon_url as string | null | undefined;
        if (rawIcon && p.code) index.icons.set(p.code, rawIcon);
        if (p?.code && isFallbackPlugin(p)) index.fallbacks.add(p.code);
    }
    pluginIconIndex = index;
    return index;
}

/** Have the plugin icons (the session's list). Never rejects: a failed read is asked again by the next call (W6-8). */
export async function ensurePluginIconsLoaded(): Promise<void> {
    try {
        await importPluginCatalogue.load();
    } catch {
        // The API client already logged it.
    }
}

/**
 * Sync lookup — returns the cached plugin icon URL or null.
 * Returns null if the plugin icon cache has not been loaded yet;
 * call `ensurePluginIconsLoaded()` first to populate it.
 */
export function getPluginIconUrl(pluginCode: string | null | undefined): string | null {
    const normalizedCode = normalizeBrokerIconField(pluginCode);
    if (!normalizedCode) return null;
    return pluginIcons().icons.get(normalizedCode) ?? null;
}

/** Sync lookup — whether a plugin is a generic fallback, once the plugin icon cache is loaded. */
export function isFallbackPluginCode(pluginCode: string | null | undefined): boolean {
    const normalizedCode = normalizeBrokerIconField(pluginCode);
    return !!normalizedCode && pluginIcons().fallbacks.has(normalizedCode);
}

export function normalizeBrokerIconField(value: unknown): string | null {
    if (typeof value === 'string') {
        const trimmed = value.trim();
        return trimmed ? trimmed : null;
    }
    if (Array.isArray(value)) {
        for (const item of value) {
            const normalized = normalizeBrokerIconField(item);
            if (normalized) return normalized;
        }
    }
    return null;
}

function getBrokerSourceById(brokerId: number, brokers: Map<number, BrokerIconRecord> | ReadonlyArray<BrokerLike>): BrokerIconRecord | undefined {
    if (brokers instanceof Map) {
        return brokers.get(brokerId);
    }
    return brokers.find((b) => b.id === brokerId);
}

function buildBriefcaseFallbackHtml({width = 16, height = 16, className, style, visible = false}: Pick<BrokerIconHtmlOptions, 'width' | 'height' | 'className' | 'style'> & {visible?: boolean} = {}): string {
    const attrs = ['aria-hidden="true"', `style="${escapeHtml((style ?? '') + `;display:${visible ? 'inline-flex' : 'none'};align-items:center;justify-content:center;flex-shrink:0;`)}"`];
    if (className) attrs.push(`class="${escapeHtml(className)}"`);
    return [`<span ${attrs.join(' ')}>`, iconSvg(briefcaseRaw, {width, height}), '</span>'].join('');
}

/**
 * The icon of a portal typed and not saved yet, for the preview of the broker form: the one place the browser asks a
 * portal's site (PV-I4). A saved portal has `portal_icon_url`, served by the instance.
 */
export function typedPortalIconUrl(portalUrl: string | null | undefined): string | null {
    const value = normalizeBrokerIconField(portalUrl);
    if (!value) return null;
    try {
        const url = new URL(value);
        return url.protocol === 'https:' || url.protocol === 'http:' ? `${url.origin}/favicon.ico` : null;
    } catch {
        return null;
    }
}

/**
 * Build the ordered list of candidate icon URLs for a broker.
 * Priority matches the reactive chain in `brokerIconChain.svelte.ts`:
 *   1. icon_url (custom, most reliable)
 *   2. default_import_plugin → cached plugin icon, when the plugin is made for a broker
 *   3. portal_icon_url (the portal site's icon, served by the instance)
 *   4. default_import_plugin → cached plugin icon, when the plugin is a generic fallback
 *
 * For non-reactive contexts (inline HTML renderers). For full fallback
 * chain with load-error retry use `createBrokerIconChain` in components.
 */
export function getBrokerIconCandidates(broker: BrokerIconRecord | null | undefined): string[] {
    if (!broker) return [];
    const urls: string[] = [];
    const iconUrl = normalizeBrokerIconField(broker.icon_url);
    const portalIconUrl = normalizeBrokerIconField(broker.portal_icon_url);
    const pluginIcon = getPluginIconUrl(broker.default_import_plugin);
    const genericPlugin = isFallbackPluginCode(broker.default_import_plugin);
    if (iconUrl) urls.push(iconUrl);
    if (pluginIcon && !genericPlugin) urls.push(pluginIcon);
    if (portalIconUrl) urls.push(portalIconUrl);
    if (pluginIcon && genericPlugin) urls.push(pluginIcon);
    return urls;
}

/**
 * Resolve the ordered list of broker icon candidates by id.
 *
 * Accepts both `Map<number, BrokerIconSource>` and `ReadonlyArray<BrokerLike>`.
 */
export function getBrokerIconCandidatesById(brokerId: number, brokers: Map<number, BrokerIconRecord> | ReadonlyArray<BrokerLike>): string[] {
    return getBrokerIconCandidates(getBrokerSourceById(brokerId, brokers));
}

/**
 * Resolve the best icon URL for a broker using the fallback chain.
 * Returns the first available URL from the candidate list (sync, cache-dependent).
 *
 * NOTE: The returned URL may still fail to load (e.g. favicon 404).
 * Components that support multi-URL fallback should use `getBrokerIconCandidates()`
 * and `BrokerIcon.svelte` instead, which handle load errors reactively.
 */
export function getBrokerIconUrl(broker: BrokerIconRecord | null | undefined): string | null {
    const candidates = getBrokerIconCandidates(broker);
    return candidates[0] ?? null;
}

/**
 * Resolve a broker icon URL by id from a list/map of brokers.
 *
 * Accepts both `Map<number, BrokerIconSource>` and `ReadonlyArray<BrokerLike>`.
 */
export function getBrokerIconUrlById(brokerId: number, brokers: Map<number, BrokerIconRecord> | ReadonlyArray<BrokerLike>): string | null {
    return getBrokerIconCandidatesById(brokerId, brokers)[0] ?? null;
}

/**
 * Build chained `<img>` HTML for raw-HTML contexts (tooltips, HtmlCell).
 * Uses the same ordered candidate list as the reactive Svelte components.
 */
export function getBrokerIconImgHtml(broker: BrokerIconRecord | null | undefined, {width = 16, height = 16, className, style, alt = '', referrerPolicy = 'no-referrer', onExhausted = 'hide'}: BrokerIconHtmlOptions = {}): string {
    const candidates = getBrokerIconCandidates(broker);
    if (candidates.length === 0) return '';
    const attrs = [
        `src="${escapeHtml(candidates[0])}"`,
        `alt="${escapeHtml(alt)}"`,
        `width="${width}"`,
        `height="${height}"`,
        `data-fallbacks="${escapeHtml(JSON.stringify(candidates.slice(1)))}"`,
        // The chain and what follows it are done by imageErrorFallback.ts: no inline handler under the enforced CSP (H-55 v2)
        `data-hide-on-error="${onExhausted === 'show-next-sibling' ? 'next-sibling' : 'display'}"`,
        `referrerpolicy="${escapeHtml(referrerPolicy)}"`,
    ];
    if (className) attrs.push(`class="${escapeHtml(className)}"`);
    if (style) attrs.push(`style="${escapeHtml(style)}"`);
    return `<img ${attrs.join(' ')}>`;
}

/**
 * Build broker icon HTML with a hidden briefcase fallback sibling.
 * Useful in raw-HTML contexts that still need the full 4-step chain.
 */
export function getBrokerIconHtml(broker: BrokerIconRecord | null | undefined, options: BrokerIconHtmlOptions = {}): string {
    const imgHtml = getBrokerIconImgHtml(broker, {...options, onExhausted: 'show-next-sibling'});
    if (!imgHtml) {
        return buildBriefcaseFallbackHtml({...options, visible: true});
    }
    return imgHtml + buildBriefcaseFallbackHtml(options);
}

export function getBrokerIconImgHtmlById(brokerId: number, brokers: Map<number, BrokerIconRecord> | ReadonlyArray<BrokerLike>, options: BrokerIconHtmlOptions = {}): string {
    return getBrokerIconImgHtml(getBrokerSourceById(brokerId, brokers), options);
}

export function getBrokerIconHtmlById(brokerId: number, brokers: Map<number, BrokerIconRecord> | ReadonlyArray<BrokerLike>, options: BrokerIconHtmlOptions = {}): string {
    return getBrokerIconHtml(getBrokerSourceById(brokerId, brokers), options);
}
