/**
 * assetModalSave — the requests of the asset window's save: create an asset, or apply an edit.
 *
 * The window keeps what is on screen (its state, the dialogs, the toasts, closing, its callbacks); this module sends the
 * requests in their order, keeps the shared caches in step and says how it went.
 *
 * Several values are asked through a getter: they are read where the requests reach them, after an answer of the server,
 * as the window holds them then.
 *
 * @module features/assets/assetModalSave
 */
import {zodiosApi} from '$lib/api';
import {logLocalError} from '$lib/api/apiErrorConsole';
import {ensureAssetsLoaded, mergeAssets} from '$lib/stores/reference/assetStore';
import {todayIso} from '$lib/utils/dateOnly';
import {formatDay} from '$lib/utils/core/formatAxisDate';
import {ensureAssetProvidersCached, isParametricProvider} from '$lib/utils/providerHelpers';
import type {AssetCreateSyncResult} from '$lib/utils/sync/syncHelpers';
import {invalidateAssetProfile} from './profile/profileStore';
import {buildCreateItem, buildPatchItem, buildProviderAssignItem, type AssetFormFields, type ProviderAssignment} from './assetPayload';
import {assertPatchCommitted} from './assetPatchResult';
import {wipeRefusalMessage} from './currencyChangeErrors';
import {hasSomethingToLose, loadCurrencyChangeImpact, type CurrencyChangeImpact} from './currencyImpact';
import {loadProviderImpact, type ProviderImpact} from './providerImpact';

type Translate = Parameters<typeof assertPatchCommitted>[1];

/**
 * Keeps the shared asset cache in step with what was just sent: the asset's own fields, not its enrichers or its profile.
 * PV-I4: not its icon either. What was typed is an address of another site; the save turned the catalogue old, so it is
 * read again and gives the address the instance serves.
 */
export function cacheSavedFields(assetId: number, item: object): void {
    const {enrichers: _enrichers, profile: _profile, icon_url: _icon, ...cached} = item as Record<string, unknown>;
    mergeAssets([{id: assetId, ...cached}]);
    void ensureAssetsLoaded();
}

// ── Create ────────────────────────────────────────────────────────────────────

export interface CreatedAsset {
    assetId: number;
    item: ReturnType<typeof buildCreateItem>;
    /** `none`: no provider to assign; `failed`: the asset exists, its provider does not. */
    provider: 'assigned' | 'failed' | 'none';
}

export interface CreateDraft {
    fields: AssetFormFields;
    /** The provider to assign once the asset exists, or null. */
    provider: () => ProviderAssignment | null;
    /** The asset exists: called before anything else is done with it. */
    onCreated: (assetId: number, item: CreatedAsset['item']) => void;
}

/** A scheduled investment without a schedule has nothing to assign yet. */
function lacksSchedule({code, params}: ProviderAssignment): boolean {
    return code === 'scheduled_investment' && !params?.schedule?.length;
}

/** Creates the asset, then assigns its provider. Throws when the asset is not created; a failed assignment does not. */
export async function createAsset({fields, provider, onCreated}: CreateDraft): Promise<CreatedAsset> {
    const item = buildCreateItem(fields);
    const response = (await zodiosApi.create_assets_bulk_api_v1_assets_post([item] as any)) as any;
    const result = response?.results?.[0];
    if (!result?.success) {
        throw new Error(result?.message || 'Failed to create asset');
    }
    const assetId: number = result.asset_id;
    onCreated(assetId, item);
    invalidateAssetProfile(assetId);
    // The response only carries `asset_id`: the fields just sent are merged, with no extra round-trip.
    cacheSavedFields(assetId, item);

    const assignment = provider();
    if (!assignment || lacksSchedule(assignment)) return {assetId, item, provider: 'none'};
    try {
        await zodiosApi.assign_providers_bulk_api_v1_assets_provider_post([buildProviderAssignItem(assetId, assignment)] as any);
    } catch (assignErr) {
        logLocalError('Provider assignment failed after asset creation:', assignErr);
        return {assetId, item, provider: 'failed'};
    }
    return {assetId, item, provider: 'assigned'};
}

/**
 * The one price sync of a new asset with a provider (O-20): not awaited, so the window closes at once, and reported
 * through `report` (null when the request failed). Parametric providers need it too: assigning one stores no price, the
 * sync generates the series.
 *
 * `start: 'resume'` is the backend's «the day after the last price I have, or the provider's full history if I have
 * none»: a new asset has none, so this fetches everything by the rule every other automatic sync uses.
 */
export function startFirstPriceSync(assetId: number, report: (result: AssetCreateSyncResult | null) => void): void {
    void zodiosApi.sync_prices_bulk_api_v1_assets_prices_sync_post([{asset_id: assetId, date_range: {start: 'resume', end: todayIso()}}]).then(
        (response) => report(((response as any)?.results?.[0] ?? null) as AssetCreateSyncResult | null),
        // Only the request's failure: an error of the caller's handler must not report the sync a second time.
        (syncErr) => {
            logLocalError('Post-create full-history sync failed (non-blocking):', syncErr, 'warn');
            report(null);
        },
    );
}

// ── Edit ──────────────────────────────────────────────────────────────────────

export interface EditDraft {
    fields: () => AssetFormFields;
    initialEnrichers: () => Parameters<typeof buildPatchItem>[2];
    /** The currency the asset is stored in. */
    storedCurrency: () => string | undefined;
    currency: () => string;
    /** The provider as the asset was loaded, its parameters as JSON ('' without any). */
    saved: {providerCode: string; paramsJson: string};
    noProvider: () => boolean;
    hasProvider: () => boolean;
    assignment: () => ProviderAssignment;
    /** The user already confirmed what the provider change deletes: the server is not asked again. */
    impactConfirmed: boolean;
    translate: Translate;
}

export type EditOutcome =
    /** The provider change deletes something: nothing was written, confirm and call again. */
    | {kind: 'confirmProvider'; impact: ProviderImpact}
    /** The currency change deletes something: nothing was written, the confirmation sends `patchItem` itself. */
    | {kind: 'confirmCurrency'; impact: CurrencyChangeImpact; patchItem: ReturnType<typeof buildPatchItem>}
    /** The asset was saved, its provider change was refused. */
    | {kind: 'providerRefused'; message: string}
    | {kind: 'saved'; patchItem: ReturnType<typeof buildPatchItem>};

/**
 * X5-1 — a change of provider, of its parameters, or its removal is first measured by the server (a dry run that writes
 * nothing). Null when nothing would be deleted, or the measure failed: the save goes on and the server judges the call.
 */
async function providerChangeImpact(assetId: number, draft: EditDraft): Promise<ProviderImpact | null> {
    const {providerCode: savedCode, paramsJson} = draft.saved;
    if (!savedCode) return null;
    if (draft.noProvider()) return loadProviderImpact(assetId, {action: 'remove'});
    if (!draft.hasProvider()) return null;
    const assignment = draft.assignment();
    const paramsChanged = !!paramsJson && JSON.stringify(assignment.params ?? null) !== paramsJson;
    if (assignment.code === savedCode && !paramsChanged) return null;
    return loadProviderImpact(assetId, {action: 'assign', item: buildProviderAssignItem(assetId, assignment)});
}

/**
 * Removes or assigns the provider, after the asset's own fields. The sentence of a refusal the user can act on (X-R49,
 * X-R62: transactions linked to the provider's events, a split without a purchase cost), else null. Other errors throw.
 */
async function writeProvider(assetId: number, draft: EditDraft): Promise<string | null> {
    try {
        if (draft.noProvider()) {
            await zodiosApi.remove_providers_bulk_api_v1_assets_provider_delete(undefined, {queries: {asset_ids: [assetId]}});
        } else if (draft.hasProvider()) {
            await zodiosApi.assign_providers_bulk_api_v1_assets_provider_post([buildProviderAssignItem(assetId, draft.assignment())] as any);
        }
    } catch (providerErr: unknown) {
        const refusal = wipeRefusalMessage(providerErr, draft.translate, (iso) => formatDay(iso));
        if (refusal === null) throw providerErr;
        return refusal;
    }
    return null;
}

/** Applies an edit: the provider's dry run, the currency's dry run, the asset's fields, its provider. */
export async function updateAsset(assetId: number, draft: EditDraft): Promise<EditOutcome> {
    await ensureAssetProvidersCached();
    if (!draft.impactConfirmed) {
        const impact = await providerChangeImpact(assetId, draft);
        if (impact) return {kind: 'confirmProvider', impact};
    }

    // The profile's changes ride along as `profile`.
    const patchItem = buildPatchItem(assetId, draft.fields(), draft.initialEnrichers());

    // N68 — a currency change is never refused, but the PATCH that makes it deletes, in the same call, the asset's prices and
    // its events that are not SPLITs, and disconnects the transactions linked to them (the SPLITs stay). So the server's
    // dry run comes first: when something would go, the user is told how much and confirms; when nothing would, the PATCH
    // goes on its own. The dry run is a gate: when it fails the save fails, nothing is sent.
    const storedCurrency = draft.storedCurrency();
    const currency = draft.currency();
    if (storedCurrency && currency !== storedCurrency) {
        const impact = await loadCurrencyChangeImpact(assetId, storedCurrency, currency);
        if (hasSomethingToLose(impact)) return {kind: 'confirmCurrency', impact, patchItem};
    }

    // Lane 65: the PATCH is all or nothing and answers 200 either way. Not `committed` → nothing was saved: the sentence of
    // the first issue (the INDEX block, a name another asset has, …) is thrown, in the interface language.
    assertPatchCommitted(await zodiosApi.patch_assets_bulk_api_v1_assets_patch([patchItem] as any), draft.translate, draft.translate('assets.modal.saveFailed'));
    cacheSavedFields(assetId, patchItem);
    // The profile may have changed (its row, the enrichers' read): the pages read it again.
    invalidateAssetProfile(assetId);

    const refusal = await writeProvider(assetId, draft);
    return refusal === null ? {kind: 'saved', patchItem} : {kind: 'providerRefused', message: refusal};
}

/**
 * Whether the saved asset's prices are read again at once: a confirmed change of a parametric provider (#R3-4: its series
 * is regenerated), or any change of the provider block (#R6-5: the new provider fetches fresh data).
 */
export function needsPriceResync(change: {impactConfirmed: boolean; providerDirty: boolean; noProvider: boolean; hasProvider: boolean; providerCode: string}): boolean {
    if (change.noProvider) return false;
    return (change.impactConfirmed && isParametricProvider(change.providerCode)) || (change.providerDirty && change.hasProvider);
}

/**
 * The sync after an edit, awaited. `resume` covers both cases: the backend wipes the prices of a regenerated series before
 * this runs, so it reads the full history; a provider change wipes nothing, so the new provider only fills the gap.
 * A failure does not block the save: the user can sync again. Answers whether the prices could be updated: not when the
 * request fails, when no result comes back or when the source gave none (`failed`, with a 200).
 */
export async function resyncPrices(assetId: number): Promise<boolean> {
    try {
        const response = await zodiosApi.sync_prices_bulk_api_v1_assets_prices_sync_post([{asset_id: assetId, date_range: {start: 'resume', end: todayIso()}}]);
        const result = (response as any)?.results?.[0] as AssetCreateSyncResult | undefined;
        return !!result && result.status !== 'failed';
    } catch (syncErr) {
        logLocalError('Post-save auto-sync failed (non-blocking):', syncErr, 'warn');
        return false;
    }
}
