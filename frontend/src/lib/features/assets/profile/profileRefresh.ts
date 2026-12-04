/**
 * profileRefresh.ts — «Aggiorna» of the «Profilo» tab with its notice (plan 68, E6c, I13): read the asset's enrichers
 * again and save what changed; the prices stay with «Sincronizza». What it wrote is often invisible (nothing changed, or
 * a voice off screen), so a toast is always owed:
 * - voices written → success with their count; nothing written → info;
 * - a source that failed (`error`, a refusal for too many requests included; a «not found» is no failure) → warning;
 * - the call failing, or the asset unknown → error;
 * - no enricher read (`enrichers_read` 0: every one bound is turned off, not installed or not configured; E6c2, PROF
 *   19/11) → a warning that nothing was read, never «nothing changed».
 * After a save of the enrichers (`afterSave`, 87 B5): the server's own read after the save may have written first, and
 * this round's count would then say «nothing changed» while the save changed the profile. So that round never counts:
 * success says the profile was read, a partial read names only the sources that did not answer; «none» and an error as
 * above.
 * A read done by another round (87 B5b: a source served by the read cache, or joined to a read in flight) is the same
 * case: that round may have saved first, so the notice is the one after a save, without a count, and the event says
 * `read_elsewhere`. When every read is this round's own, the count stays.
 * «Riallinea i profili» (87, A5) does the same for many assets in one call, and says it with one toast: how many assets were
 * read, how many data changed, how many sources did not answer. When an asset was read by another round (87 B5c), the
 * toast counts no data, and the event says how many assets (`read_elsewhere`). Its call has no progress to show and may outlast the wait:
 * then the server goes on by itself, and the toast says so (`running`), never «failed».
 * Each outcome is also the structured event the tests read: `asset.profile.refreshed` or `asset.profile.refreshFailed`.
 */
import {notify} from '$lib/stores/app/notify.svelte';
import {refreshAssetProfile, refreshAssetProfiles, type ProfileRefreshResult} from './profileStore';

type Translate = (key: string, values?: Record<string, string | number>) => string;

export type ProfileRefreshOutcome = 'written' | 'unchanged' | 'partial' | 'none' | 'failed';

/** The sources of a refresh that failed, by code (a «not found» is no failure). */
export function failedSources(result: ProfileRefreshResult): string[] {
    return (result.outcomes ?? []).filter((outcome) => outcome.status === 'error').map((outcome) => outcome.code);
}

/** How the refresh of one asset went. */
export function refreshOutcome(result: ProfileRefreshResult): ProfileRefreshOutcome {
    if (result.error) return 'failed';
    if ((result.enrichers_read ?? 0) === 0) return 'none';
    if (failedSources(result).length) return 'partial';
    return (result.written ?? []).length ? 'written' : 'unchanged';
}

/** A source of this refresh was read by another round (served by the cache, or joined to a read in flight): that round
 * may have saved it first, so this round's count says nothing about what changed (87 B5b). */
export function readElsewhere(result: ProfileRefreshResult): boolean {
    return (result.outcomes ?? []).some((outcome) => outcome.from_cache || outcome.joined);
}

/** The notice of one asset's refresh that went through. `uncounted` (after a save, or a read done by another round): it
 * never counts the voices written. */
function refreshToast(outcome: ProfileRefreshOutcome, written: number, sourcesFailed: number, uncounted: boolean, translate: Translate) {
    if (outcome === 'none') return {variant: 'warning' as const, message: translate('assets.profile.refresh.noneActive')};
    if (uncounted) {
        return outcome === 'partial' ? {variant: 'warning' as const, message: translate('assets.profile.refresh.afterSavePartial', {count: sourcesFailed})} : {variant: 'success' as const, message: translate('assets.profile.refresh.afterSave')};
    }
    if (outcome === 'partial') return {variant: 'warning' as const, message: translate('assets.profile.refresh.partial', {count: sourcesFailed, written})};
    if (outcome === 'written') return {variant: 'success' as const, message: translate('assets.profile.refresh.written', {count: written})};
    return {variant: 'info' as const, message: translate('assets.profile.refresh.unchanged')};
}

/** «Riallinea» one asset; tell the user how it went. The asset's profile reads are forgotten either way. `afterSave`: the
 * round right after a save of the enrichers, which never counts the voices written (87 B5). */
export async function refreshProfile(assetId: number, translate: Translate, {afterSave = false}: {afterSave?: boolean} = {}): Promise<ProfileRefreshOutcome> {
    const failed = () => {
        notify({name: 'asset.profile.refreshFailed', detail: {asset_id: assetId}, toast: {variant: 'error', message: translate('assets.profile.refresh.failed')}});
        return 'failed' as const;
    };
    let result;
    try {
        result = await refreshAssetProfile(assetId);
    } catch {
        return failed();
    }
    if (result.error) return failed();
    const written = result.written ?? [];
    const sourcesFailed = failedSources(result);
    const enrichersRead = result.enrichers_read ?? 0;
    const outcome = refreshOutcome(result);
    const elsewhere = readElsewhere(result);
    const toast = refreshToast(outcome, written.length, sourcesFailed.length, afterSave || elsewhere, translate);
    notify({name: 'asset.profile.refreshed', detail: {asset_id: assetId, written, failed: sourcesFailed, enrichers_read: enrichersRead, ...(afterSave ? {after_save: true} : {}), ...(elsewhere ? {read_elsewhere: true} : {})}, toast});
    return outcome;
}

/** How a refresh of many assets ended: one result per asset, or the server still at it, or the call refused. */
export type ProfilesRefresh = {kind: 'done'; results: ProfileRefreshResult[]} | {kind: 'running'} | {kind: 'failed'};

/** The wait ended before the answer (the browser's, or a proxy's): the server goes on reading and saving by itself. */
function stillRunning(error: unknown): boolean {
    const {code, response} = (error ?? {}) as {code?: unknown; response?: {status?: unknown}};
    return code === 'ECONNABORTED' || code === 'ETIMEDOUT' || response?.status === 502 || response?.status === 504;
}

/** The notice of «Riallinea i profili». `uncounted` (an asset read by another round, 87 B5c): no count of the data. */
function bulkToast(read: number, written: number, sourcesFailed: number, failed: number, uncounted: boolean, translate: Translate) {
    if (read === 0 && failed === 0) return {variant: 'warning' as const, message: translate('assets.profile.bulk.noneActive')};
    if (sourcesFailed || failed) {
        const message = uncounted ? translate('assets.profile.bulk.partialRead', {read, sources: sourcesFailed, failed}) : translate('assets.profile.bulk.partial', {read, written, sources: sourcesFailed, failed});
        return {variant: 'warning' as const, message};
    }
    return {variant: 'success' as const, message: uncounted ? translate('assets.profile.bulk.doneRead', {read}) : translate('assets.profile.bulk.done', {read, written})};
}

/** «Riallinea i profili»: read the enrichers of those assets in one call; tell the user how it went. `timeoutMs`: the
 * wait for the answer, else the store's own. */
export async function refreshProfiles(assetIds: number[], translate: Translate, options: {timeoutMs?: number} = {}): Promise<ProfilesRefresh> {
    let results: ProfileRefreshResult[];
    try {
        results = await refreshAssetProfiles(assetIds, options);
    } catch (error) {
        const running = stillRunning(error);
        notify({
            name: running ? 'asset.profiles.refreshRunning' : 'asset.profiles.refreshFailed',
            detail: {assets: assetIds.length},
            toast: running ? {variant: 'info', message: translate('assets.profile.bulk.stillRunning')} : {variant: 'error', message: translate('assets.profile.refresh.failed')},
        });
        return {kind: running ? 'running' : 'failed'};
    }
    const outcomes = results.map(refreshOutcome);
    const written = results.reduce((sum, result) => sum + (result.written ?? []).length, 0);
    const sourcesFailed = new Set(results.flatMap(failedSources)).size;
    const failed = outcomes.filter((outcome) => outcome === 'failed').length;
    const read = outcomes.filter((outcome) => outcome !== 'failed' && outcome !== 'none').length;
    const elsewhere = results.filter((result, index) => outcomes[index] !== 'failed' && outcomes[index] !== 'none' && readElsewhere(result)).length;
    notify({name: 'asset.profiles.refreshed', detail: {assets: assetIds.length, read, written, sources_failed: sourcesFailed, failed, ...(elsewhere ? {read_elsewhere: elsewhere} : {})}, toast: bulkToast(read, written, sourcesFailed, failed, elsewhere > 0, translate)});
    return {kind: 'done', results};
}
