/**
 * Sync Toast Helpers — Standardized toast messages for asset and FX sync operations.
 *
 * Provides consistent formatting across all sync callsites (asset detail, FX detail,
 * signal card sync). Uses inline SVG icons from Lucide for visual consistency with
 * the data editor tab icons (DollarSign for prices, CalendarClock for events).
 *
 * Toast messages use HTML (rendered via {@html} in ToastContainer).
 *
 * @module utils/syncToastHelpers
 */

import {fxPairHtml, fxProviderBadgeHtml, parseProviderChain, type FxPairHtmlOptions} from '$lib/utils/providerHelpers';
import {formatDay} from '$lib/utils/core/formatAxisDate';

// Inline SVG icons (from Lucide) — small enough to embed in toast HTML strings
const ICON_STYLE = 'display:inline-block;vertical-align:middle;margin-right:4px;width:14px;height:14px';

/** DollarSign icon SVG (matches data editor Prices tab) */
const dollarSignSvg = `<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="${ICON_STYLE}"><line x1="12" x2="12" y1="2" y2="22"/><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/></svg>`;

/** CalendarClock icon SVG (matches data editor Events tab) */
const calendarClockSvg = `<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="${ICON_STYLE}"><path d="M21 7.5V6a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h3.5"/><path d="M16 2v4"/><path d="M8 2v4"/><path d="M3 10h5"/><path d="M17.5 17.5 16 16.3V14"/><circle cx="16" cy="16" r="6"/></svg>`;

/**
 * Format FX provider chain as HTML badges (icons with fallback text).
 */
function fxProviderChainHtml(providerUsed: string | null | undefined): string {
    if (!providerUsed) return '';
    const chain = parseProviderChain(providerUsed);
    return chain.map((p) => fxProviderBadgeHtml(p)).join(' <span style="opacity:0.5">→</span> ');
}

export interface SyncToastResult {
    variant: 'success' | 'warning' | 'info' | 'error';
    message: string;
}

/**
 * Build a standardized toast for asset price sync results.
 *
 * Handles 5 states (I-bis #1 + #23):
 *  - ok + points_changed>0 → success ("N↓ MΔ")
 *  - ok + points_changed==0 → warning "No new data (already up to date)"
 *    (catches the post-wipe zero-rows edge case where provider silently
 *    drops data due to currency mismatch etc.)
 *  - partial → warning with `result.message` appended when present (covers
 *    scheduled_investment "Current value only, history unavailable")
 *  - skipped → info "skipped"
 *  - other/error → error with `result.message` fallback
 *
 * @param result - Single result from sync_prices_bulk API response
 * @param label - Display label (e.g. translated "Sync prices" or asset name)
 * @param tr - Translation function (from get(t)). Required for i18n suffixes.
 * @returns Toast variant and HTML message
 */
/**
 * The line that says from which day the source has prices, when the range asked started earlier (project 76, P2b): the
 * days before are imported by hand. Empty when the outcome carries no such day. It is no error, so it never changes the
 * toast's variant.
 */
export function historyStartsNote(result: {history_starts?: string | null} | null | undefined, tr: (key: string, opts?: any) => string): string {
    const day = result?.history_starts;
    return day ? tr('prices.sync.historyStarts', {values: {date: formatDay(day)}}) : '';
}

/**
 * The one line of a sync of many assets (the consultant, 18/11): how many of them come from a source with prices only
 * from a later day, instead of one long line in each asset's toast. Empty when none does.
 */
export function historyStartsSummary(results: readonly {history_starts?: string | null}[], tr: (key: string, opts?: any) => string): string {
    const count = results.filter((result) => !!result?.history_starts).length;
    return count > 0 ? tr('prices.sync.historyStartsMany', {values: {count}}) : '';
}

/** Options of `buildAssetSyncToast`. `historyNote: false`: the caller sums the first-day lines of many assets up. */
export interface AssetSyncToastOptions {
    historyNote?: boolean;
}

export function buildAssetSyncToast(result: any, label: string, tr: (key: string, opts?: any) => string, options: AssetSyncToastOptions = {}): SyncToastResult {
    if (!result) {
        return {variant: 'error', message: `${label} — ${tr('prices.sync.noResponse')}`};
    }

    const fetched = result.points_fetched ?? 0;
    const changed = result.points_changed ?? 0;
    const evtFetched = result.events_fetched ?? 0;
    const evtChanged = result.events_changed ?? 0;

    const priceLine = `${dollarSignSvg} ${fetched}↓ ${changed}Δ`;
    const eventLine = evtFetched > 0 ? `\n${calendarClockSvg} ${evtFetched}↓ ${evtChanged}Δ` : '';
    const note = options.historyNote === false ? '' : historyStartsNote(result, tr);
    const historyLine = note ? `\n${note}` : '';

    if (result.status === 'ok') {
        // I-bis #1 — surface "ok but zero changes" as a warning so the user doesn't
        // miss silent failures (e.g. provider returned rows in wrong currency and the
        // backend dropped them all).
        if (changed === 0 && evtChanged === 0) {
            return {variant: 'warning', message: `${label}:\n${priceLine}${eventLine}\n${tr('prices.sync.noChanges')}${historyLine}`};
        }
        return {variant: 'success', message: `${label}:\n${priceLine}${eventLine}${historyLine}`};
    } else if (result.status === 'partial') {
        // I-bis #23 — append provider message when present (e.g. "Current value only, history unavailable")
        const detail = result.message ? `\n${result.message}` : '';
        return {variant: 'warning', message: `${label} (${tr('prices.sync.partialSuffix')}):\n${priceLine}${eventLine}${detail}${historyLine}`};
    } else if (result.status === 'skipped') {
        return {variant: 'info', message: `${label} — ${tr('prices.sync.skippedSuffix')}`};
    } else {
        return {variant: 'error', message: `${label} — ${result.message || tr('prices.sync.failedDefault')}${historyLine}`};
    }
}

/**
 * Build a standardized toast for FX sync results.
 * Uses HTML with flags, ArrowLeftRight icon, and provider badge icons.
 *
 * @param result - Single result from sync_rates API response
 * @param slug - FX pair slug (e.g. "EUR-USD")
 * @param tr - Translation function (from get(t))
 * @param _formatProvider - DEPRECATED (kept for API compat, ignored)
 * @param formatDetail - Optional function to format sync detail (for partial results)
 * @param pairOptions - Opt-in linked pair presentation for creation feedback
 * @returns Toast variant and HTML message
 */
export function buildFxSyncToast(result: any, slug: string, tr: (key: string, opts?: any) => string, _formatProvider?: (p: any) => string, formatDetail?: (r: any, tr: (key: string, opts?: any) => string) => string, pairOptions: FxPairHtmlOptions = {}): SyncToastResult {
    if (!result) {
        return {variant: 'error', message: `${slug} — ${tr('prices.sync.noResponse')}`};
    }

    const pairLabel = fxPairHtml(slug, pairOptions);
    const fetched = result.points_fetched ?? 0;
    const changed = result.points_changed ?? 0;
    const providerHtml = fxProviderChainHtml(result.provider_used);
    const dataLine = `${fetched}↓ ${changed}Δ`;
    const pairAndData = `${pairLabel}${pairOptions.linkToDetail ? ' ' : '\n'}${dataLine}${providerHtml ? ' ' + providerHtml : ''}`;

    if (result.status === 'ok') {
        return {
            variant: 'success',
            message: `${tr('fx.sync.synced')}:\n${pairAndData}`,
        };
    } else if (result.status === 'partial') {
        let msg = `${tr('prices.sync.partialSuffix')}:\n${pairAndData}`;
        if (formatDetail) msg += formatDetail(result, tr);
        return {variant: 'warning', message: msg};
    } else if (result.status === 'skipped') {
        return {variant: 'info', message: `${tr('prices.sync.skippedSuffix')}:\n${pairLabel}\n${tr('prices.sync.manualOnly')}`};
    } else {
        const errDetail = result.message ? ': ' + result.message : '';
        return {variant: 'error', message: `${tr('prices.sync.failedDefault')}:\n${pairLabel}${errDetail}`};
    }
}
