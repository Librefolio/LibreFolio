/**
 * Which asset of the archive each extracted security is: the choice by hand, the candidates of the catalogue and the
 * merge of two archive assets seen as the same one. The wizard builds the list; this module keeps it.
 */
import {zodiosApi} from '$lib/api';
import {groupSignature} from '$lib/features/assets/assetGrouping';
import {mergeCandidates, uniqueCandidateId} from '$lib/features/transactions/import/importMerge';
import {duplicateCandidates} from '$lib/features/transactions/import/importResolutionHelpers';
import type {AssetResolution} from '$lib/features/transactions/import/importTypes';
import {mapWithConcurrency} from '$lib/features/transactions/import/requestConcurrency';
import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import {refreshAllAssets} from '$lib/stores/reference/assetStore';
import {safeString} from '$lib/types/common';
import {extractErrorMessage} from '$lib/utils/trySave';

export interface AssetResolutionDeps {
    /** The component's translator, read at every call so a language change is picked up. */
    t: (key: string, options?: {values?: Record<string, any>}) => string;
    open: () => boolean;
    /** Grows when what the wizard holds changes: an answer asked before it is dropped. */
    wizardDataEpoch: () => number;
    /** A row bound to another asset: the duplicate report is stale. */
    onBindingChanged: () => void;
    reselectImportableRows: () => void;
}

export function createAssetResolution({t, open, wizardDataEpoch, onBindingChanged, reselectImportableRows}: AssetResolutionDeps) {
    let assetResolutions = $state<AssetResolution[]>([]);
    let candidatesRefreshing = $state(false);
    let candidatesError = $state<string | null>(null);
    let candidateRequestEpoch = 0;
    /** What the user chose by hand, by group signature: a later merge replays it. */
    const manualAssetSelections = new Map<string, number | null>();

    function resolveAsset(fakeAssetId: number, realAssetId: number) {
        assetResolutions = assetResolutions.map((r): AssetResolution => {
            if (r.fakeAssetId !== fakeAssetId) return r;
            manualAssetSelections.set(groupSignature({members: r.groupMembers}), realAssetId);
            return {...r, resolvedAssetId: realAssetId, selectionOrigin: 'manual'};
        });
        onBindingChanged();
        // W7: rows gated on before-opening while this asset was unresolved never
        // got re-selected — re-run the importable pass now that they resolve.
        reselectImportableRows();
    }

    function clearResolution(fakeAssetId: number) {
        assetResolutions = assetResolutions.map((r): AssetResolution => {
            if (r.fakeAssetId !== fakeAssetId) return r;
            manualAssetSelections.set(groupSignature({members: r.groupMembers}), null);
            return {...r, resolvedAssetId: null, selectionOrigin: 'manual'};
        });
        onBindingChanged();
        reselectImportableRows();
    }

    /** Asset offered for folding in the merge modal, opened from a resolution card. */
    let mergeSourceAsset = $state<{id: number; display_name: string} | null>(null);
    let mergeForFakeAssetId = $state<number | null>(null);

    function openMergeFromCard(res: AssetResolution) {
        const strong = duplicateCandidates(res);
        // Fold the one the user is *not* keeping: the bound asset is their stated answer.
        const source = strong.find((c) => c.asset_id !== res.resolvedAssetId) ?? strong[1];
        if (!source) return;
        mergeForFakeAssetId = res.fakeAssetId;
        mergeSourceAsset = {id: source.asset_id, display_name: source.name ?? source.isin ?? `#${source.asset_id}`};
    }

    async function onCardMerged(targetId: number) {
        const fakeId = mergeForFakeAssetId;
        mergeSourceAsset = null;
        mergeForFakeAssetId = null;
        if (fakeId === null) return;
        resolveAsset(fakeId, targetId);
        await refreshCandidates(fakeId);
    }

    function closeMerge() {
        mergeSourceAsset = null;
        mergeForFakeAssetId = null;
    }

    /** Refresh catalog-dependent matches, never the cached parser facts or manual choices. */
    async function refreshCandidates(fakeAssetId?: number): Promise<boolean> {
        const targets = assetResolutions.filter((resolution) => fakeAssetId === undefined || resolution.fakeAssetId === fakeAssetId);
        if (targets.length === 0) return true;
        const request = ++candidateRequestEpoch;
        const context = wizardDataEpoch();
        const session = getClientSessionGeneration();
        const current = () => open() && request === candidateRequestEpoch && context === wizardDataEpoch() && isClientSessionCurrent(session);
        candidatesRefreshing = true;
        candidatesError = null;
        try {
            await refreshAllAssets();
            if (!current()) return false;
            const updates = new Map<number, AssetResolution['candidates']>();
            await mapWithConcurrency(
                targets,
                async (resolution) => {
                    const isins = resolution.groupIsins.length ? resolution.groupIsins : [resolution.extractedIsin ?? ''];
                    const symbols = resolution.groupSymbols.length ? resolution.groupSymbols : [resolution.extractedSymbol ?? ''];
                    const names = resolution.groupNames.length ? resolution.groupNames : [resolution.extractedName ?? ''];
                    const stages = [isins.filter(Boolean).map((value) => ({extracted_isin: value})), symbols.filter(Boolean).map((value) => ({extracted_symbol: value})), names.filter(Boolean).map((value) => ({extracted_name: value}))];
                    let candidates: AssetResolution['candidates'] = [];
                    // Match the backend's precedence across the whole group: fuzzy names must
                    // not compete with a primary/alternate ISIN found through another member.
                    for (const queries of stages) {
                        for (const query of queries) {
                            if (!current()) return;
                            const result = await zodiosApi.get_asset_candidates_api_v1_brokers_import_asset_candidates_post(query);
                            candidates = mergeCandidates(
                                candidates,
                                result.map((candidate) => ({asset_id: candidate.asset_id, symbol: safeString(candidate.symbol), isin: safeString(candidate.isin), name: candidate.name, match_confidence: candidate.match_confidence})),
                            );
                        }
                        if (candidates.length > 0) break;
                    }
                    updates.set(resolution.fakeAssetId, candidates);
                },
                {shouldStop: () => !current()},
            );
            if (!current()) return false;
            assetResolutions = assetResolutions.map((r) => {
                const candidates = updates.get(r.fakeAssetId);
                if (!candidates) return r;
                const resolvedAssetId = r.selectionOrigin === 'manual' ? r.resolvedAssetId : uniqueCandidateId(candidates);
                if (resolvedAssetId !== r.resolvedAssetId) onBindingChanged();
                return {...r, candidates, resolvedAssetId};
            });
            return true;
        } catch (error: unknown) {
            if (!current()) return false;
            candidatesError = extractErrorMessage(error, t('common.errorOccurred'));
            toasts.error(candidatesError);
            return false;
        } finally {
            if (current()) candidatesRefreshing = false;
        }
    }

    /** Drops the answers still in flight. */
    function invalidate() {
        candidateRequestEpoch += 1;
        candidatesRefreshing = false;
        candidatesError = null;
    }

    return {
        get assetResolutions() {
            return assetResolutions;
        },
        set assetResolutions(value: AssetResolution[]) {
            assetResolutions = value;
        },
        get candidatesRefreshing() {
            return candidatesRefreshing;
        },
        get candidatesError() {
            return candidatesError;
        },
        get mergeSourceAsset() {
            return mergeSourceAsset;
        },
        manualAssetSelections,
        resolveAsset,
        clearResolution,
        openMergeFromCard,
        onCardMerged,
        closeMerge,
        refreshCandidates,
        invalidate,
    };
}
