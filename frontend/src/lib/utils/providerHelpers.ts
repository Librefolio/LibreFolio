/**
 * Provider helpers — shared by FX and Asset sync/table components.
 *
 * Structure:
 *  1. Shared (colours, chain parsing)
 *  2. FX Provider (icon lookup from currencyGraphStore, badge HTML)
 *  3. Asset Provider (the session's list, icon lookup, badge HTML)
 *  4. FX-specific formatting (toast text, per-leg breakdown)
 */

import {getCachedFxProviders} from '$lib/stores/currencyGraphStore';
import {getCurrencyInfo} from '$lib/stores/reference/currencyStore';
import {assetProviderCatalogue} from '$lib/stores/reference/pluginCatalogues';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {entityDetailLinkHtml} from '$lib/utils/core/entityLink';

// =========================================================================
// 1. SHARED — colours, chain parsing
// =========================================================================

export const PROVIDER_COLORS: Record<string, string> = {
    ECB: 'bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-400',
    FRANKFURTER: 'bg-indigo-100 dark:bg-indigo-900/30 text-indigo-700 dark:text-indigo-400',
    FIXED_RATE: 'bg-emerald-100 dark:bg-emerald-900/30 text-emerald-700 dark:text-emerald-400',
    /* colour: closest role, to review: MANUAL amber read as the warning tint (as the Manual badge of AssetTable); a provider identity, could be a categorical role */
    MANUAL: 'bg-lf-warning-soft text-lf-warning-on-soft',
};
/* colour: closest role, to review: the neutral chip for a provider with no colour of its own */
export const DEFAULT_PROVIDER_COLOR = 'bg-lf-neutral text-lf-secondary';

/**
 * Parse a `provider_used` string into individual provider codes.
 * "CHAIN:ECB+BOE" → ['ECB', 'BOE']
 * "ECB"           → ['ECB']
 */
export function parseProviderChain(providerUsed: string | null | undefined): string[] {
    if (!providerUsed) return [];
    if (providerUsed.startsWith('CHAIN:')) {
        return providerUsed.slice(6).split('+');
    }
    return [providerUsed];
}

// =========================================================================
// 2. FX PROVIDER — icon from currencyGraphStore cache, badge HTML
// =========================================================================

/** Get FX provider icon_url from the FX provider cache (currencyGraphStore). */
export function getFxProviderIconUrl(code: string): string | null {
    const fxProviders = getCachedFxProviders();
    return fxProviders.find((p) => p.code === code)?.icon_url ?? null;
}

/** Build a single FX provider badge as HTML (icon or 2-char initials). */
export function fxProviderBadgeHtml(providerCode: string): string {
    const providers = getCachedFxProviders();
    const info = providers.find((p) => p.code === providerCode);
    const cls = PROVIDER_COLORS[providerCode] ?? DEFAULT_PROVIDER_COLOR;
    if (info?.icon_url) {
        return `<span class="inline-flex items-center px-1 py-0.5 rounded ${cls}" title="${providerCode}"><img src="${escapeHtml(info.icon_url)}" alt="${providerCode}" class="w-3.5 h-3.5 rounded-sm object-contain" data-fallback-text="${escapeHtml(providerCode.slice(0, 2))}" /></span>`;
    }
    return `<span class="inline-flex items-center px-1 py-0.5 text-[9px] font-medium rounded ${cls}">${providerCode}</span>`;
}

/** ArrowLeftRight SVG (inline, for FX pair display in toast/badge HTML) */
const arrowLrSvg = `<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="display:inline-block;vertical-align:middle;margin:0 2px;width:10px;height:10px"><path d="M8 3 4 7l4 4"/><path d="M4 7h16"/><path d="m16 21 4-4-4-4"/><path d="M20 17H4"/></svg>`;

export interface FxPairHtmlOptions {
    outerFlags?: boolean;
    linkToDetail?: boolean;
}

/**
 * Format FX pairs with emoji flags; creation feedback can link the pair between its flags.
 * The default retains the existing ArrowLeftRight presentation.
 */
export function fxPairHtml(slug: string, options: FxPairHtmlOptions = {}): string {
    const parts = slug.split('-');
    const base = parts[0] ?? slug;
    const quote = parts[1] ?? '';
    const baseFlag = getCurrencyInfo(base).flag_emoji;
    const quoteFlag = quote ? getCurrencyInfo(quote).flag_emoji : '';
    if (!quote) return `${escapeHtml(baseFlag)} ${escapeHtml(base)}`;
    if (options.outerFlags || options.linkToDetail) {
        const label = `${base} / ${quote}`;
        const pair = options.linkToDetail ? entityDetailLinkHtml({kind: 'fx', slug}, label) : escapeHtml(label);
        return `<span class="emoji-flag">${escapeHtml(baseFlag)}</span> ${pair} <span class="emoji-flag">${escapeHtml(quoteFlag)}</span>`;
    }
    return `${escapeHtml(baseFlag)} ${escapeHtml(base)} ${arrowLrSvg} ${escapeHtml(quoteFlag)} ${escapeHtml(quote)}`;
}

// =========================================================================
// 3. ASSET PROVIDER — lazy cache from API, icon, badge HTML
// =========================================================================

/** What the asset providers' getters answer from, read off the session's list. Kept apart from the FX providers (their codes could collide). */
interface AssetProviderIndex {
    from: unknown;
    icons: Map<string, string | null>;
    names: Map<string, string>;
    kinds: Map<string, string>;
    acceptedTypes: Map<string, string[]>;
    paramKeys: Map<string, string[]>;
    attributions: Map<string, {text: string; url: string}>;
}

function emptyIndex(from: unknown): AssetProviderIndex {
    return {from, icons: new Map(), names: new Map(), kinds: new Map(), acceptedTypes: new Map(), paramKeys: new Map(), attributions: new Map()};
}

let assetProviderIndex = emptyIndex(undefined);

/** The index of the list held now, built once per answer: the old one stands until a new answer lands, none after an account change. */
function assetProviders(): AssetProviderIndex {
    const providers = assetProviderCatalogue.peek();
    if (providers === assetProviderIndex.from) return assetProviderIndex;
    const index = emptyIndex(providers);
    for (const p of (providers ?? []) as any[]) {
        index.icons.set(p.code, p.icon_url ?? null);
        index.names.set(p.code, p.name ?? p.code);
        // kind is optional on the schema (defaults to "online_scraper" BE-side)
        index.kinds.set(p.code, p.kind ?? 'online_scraper');
        index.acceptedTypes.set(p.code, Array.isArray(p.accepted_identifier_types) ? [...p.accepted_identifier_types] : []);
        index.paramKeys.set(p.code, Array.isArray(p.params_schema) ? p.params_schema.map((field: {key?: unknown}) => String(field?.key ?? '')).filter(Boolean) : []);
        if (p.attribution?.text && p.attribution?.url) index.attributions.set(p.code, {text: p.attribution.text, url: p.attribution.url});
    }
    assetProviderIndex = index;
    return index;
}

/**
 * Reactive version counter — moves when the asset providers are read, or turn old.
 * Subscribe in Svelte components to trigger re-evaluation when provider icons load.
 */
export const assetProvidersVersion = assetProviderCatalogue.version;

/**
 * Ensure asset provider info is cached (the session's list; concurrent calls share the request).
 * Never rejects; a failed read is asked again by the next call.
 */
export async function ensureAssetProvidersCached(): Promise<void> {
    try {
        await assetProviderCatalogue.load();
    } catch {
        // Fail silently — icon lookup will just return null
    }
}

/** Get asset provider icon_url from the asset provider cache. */
export function getAssetProviderIconUrl(code: string): string | null {
    return assetProviders().icons.get(code) ?? null;
}

/** Get asset provider display name from the asset provider cache. */
export function getAssetProviderName(code: string): string {
    return assetProviders().names.get(code) ?? code;
}

/**
 * The input types an asset provider accepts, first the one it prefers (project 76, P3); empty when unknown. Requires
 * `ensureAssetProvidersCached()`.
 */
export function getAssetProviderAcceptedTypes(code: string | null | undefined): string[] {
    return code ? (assetProviders().acceptedTypes.get(code) ?? []) : [];
}

/**
 * The keys of an asset provider's params schema (project 76, P3), or null when the provider is not cached. Requires
 * `ensureAssetProvidersCached()`.
 */
export function getAssetProviderParamKeys(code: string | null | undefined): string[] | null {
    return code ? (assetProviders().paramKeys.get(code) ?? null) : null;
}

/**
 * The line an asset provider's terms ask for (CoinGecko's «Powered by CoinGecko», project 76, P4), shown on its card in
 * Settings › Plugins only (TL42), or null. Requires `ensureAssetProvidersCached()`; read it with `assetProvidersVersion` to follow the cache.
 */
export function getAssetProviderAttribution(code: string | null | undefined): {text: string; url: string} | null {
    return code ? (assetProviders().attributions.get(code) ?? null) : null;
}

/**
 * Get asset provider kind from the asset provider cache (#R3-4).
 *
 * Returns one of:
 * - `"online_scraper"` — fetches data from external source (yfinance, justetf, cssscraper).
 *   Params changes do NOT invalidate the historical series.
 * - `"parametric_generation"` — deterministically generates the series from provider_params
 *   (scheduled_investment). Params changes invalidate the series by definition; consumers
 *   must wipe + regenerate.
 *
 * Default `"online_scraper"` for unknown providers (safe fallback, matches BE default).
 * Requires `ensureAssetProvidersCached()` to have been called (or will return the default).
 */
export function getAssetProviderKind(code: string | null | undefined): 'online_scraper' | 'parametric_generation' {
    if (!code) return 'online_scraper';
    const v = assetProviders().kinds.get(code);
    return v === 'parametric_generation' ? 'parametric_generation' : 'online_scraper';
}

/** Convenience: true when the provider regenerates its series from params (#R3-4). */
export function isParametricProvider(code: string | null | undefined): boolean {
    return getAssetProviderKind(code) === 'parametric_generation';
}

/** Build an asset provider badge as HTML (icon + name). */
export function assetProviderBadgeHtml(providerCode: string): string {
    const iconUrl = assetProviders().icons.get(providerCode);
    const name = assetProviders().names.get(providerCode) ?? providerCode;
    const cls = PROVIDER_COLORS[providerCode] ?? DEFAULT_PROVIDER_COLOR;
    if (iconUrl) {
        return `<span class="inline-flex items-center gap-1 px-1.5 py-0.5 rounded ${cls}" title="${providerCode}"><img src="${escapeHtml(iconUrl)}" alt="${providerCode}" class="w-3.5 h-3.5 rounded-sm object-contain" data-hide-on-error="display" /><span class="text-[10px] font-medium">${escapeHtml(name)}</span></span>`;
    }
    return `<span class="inline-flex items-center px-1.5 py-0.5 text-[10px] font-medium rounded ${cls}">${escapeHtml(name)}</span>`;
}

// =========================================================================
// 4. FX-SPECIFIC — text formatting for toasts, per-leg breakdown
// =========================================================================

/**
 * Format a `provider_used` string for text-only display (toasts).
 * "CHAIN:ECB+BOE" → "ECB + BOE"
 * "ECB"           → "ECB"
 */
export function formatProviderText(providerUsed: string | null | undefined): string {
    if (!providerUsed) return '?';
    const chain = parseProviderChain(providerUsed);
    return chain.join(' + ');
}

export interface LegDetail {
    provider: string;
    leg: string;
    dates_available: number;
    error?: string | null;
}

/**
 * Format per-leg detail from a sync response into a human-readable text string.
 * Uses the provided translation function for UI strings.
 */
export function formatSyncDetail(r: {detail?: LegDetail[] | null; message?: string | null}, tr: (key: string, opts?: Record<string, unknown>) => string): string {
    if (!r.detail?.length) return r.message ? '\n' + r.message : '';
    let out = '\n── ' + tr('fx.sync.legBreakdown') + ' ──';
    for (const leg of r.detail) {
        if (leg.error) {
            out += `\n• ${leg.leg} (${leg.provider}): ❌ ${leg.error}`;
        } else if (leg.dates_available === 0) {
            out += `\n• ${leg.leg} (${leg.provider}): ${tr('fx.sync.legNoData')}`;
        } else {
            out += `\n• ${leg.leg} (${leg.provider}): ${leg.dates_available} ${tr('fx.sync.legDates')}`;
        }
    }
    return out;
}
