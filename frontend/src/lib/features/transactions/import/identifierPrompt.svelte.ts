/**
 * The questions about the codes of a security: which one leads on an asset about to be created, and whether an asset the
 * user picked learns the identifier the report quoted.
 */
import {zodiosApi} from '$lib/api';
import {assertPatchCommitted} from '$lib/features/assets/assetPatchResult';
import {pendingIdentifier, needsPrimaryChoice, mergeOther, demotedValues} from '$lib/features/assets/identifierQuestions';
import {createNamesFor} from '$lib/features/transactions/import/importResolutionHelpers';
import type {AssetResolution} from '$lib/features/transactions/import/importTypes';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import {getAssetInfo, refreshAllAssets} from '$lib/stores/reference/assetStore';

export interface IdentifierPromptDeps {
    /** The component's translator, read at every call so a language change is picked up. */
    t: (key: string, options?: {values?: Record<string, any>}) => string;
    assetResolutions: () => AssetResolution[];
    resolveAsset: (fakeAssetId: number, realAssetId: number) => void;
    clearResolution: (fakeAssetId: number) => void;
    refreshCandidates: (fakeAssetId?: number) => Promise<boolean>;
}

export function createIdentifierPrompt({t, assetResolutions, resolveAsset, clearResolution, refreshCandidates}: IdentifierPromptDeps) {
    let createAssetForFakeId = $state<number | null>(null);
    /**
     * Which code leads on an asset about to be created from a unified group.
     *
     * A group that absorbed two files can carry two ISINs — the retail bond's non-tradeable
     * issue code and its quoted one — and picking either by position would be a coin toss with
     * a real cost: only the quoted code can ever return a price. So the question is asked once,
     * before the form opens, and the form then arrives already correct.
     */
    let createPrimaryIsin = $state<string | null>(null);
    let createPrimarySymbol = $state<string | null>(null);
    let createPrimaryPending = $state<'identifier_isin' | 'identifier_ticker' | null>(null);
    /*
     * Add-identifier prompt — raised when the asset the user just picked does not already carry
     * the identifier the report quoted.
     *
     * Two shapes, one modal:
     *  - the asset holds no code of that type → a plain "save it as the primary?" confirmation;
     *  - it holds a different one → `IdentifierPrimaryChooser`, because the right answer is never
     *    to throw one away. An Italian retail bond bought at issue quotes its non-tradeable CUM
     *    code in the report while the asset already holds the quoted one: both must survive, one
     *    leads.
     */
    let identifierPromptOpen = $state(false);
    let identifierPromptAssetId = $state<number | null>(null);
    let identifierPromptFakeAssetId = $state<number | null>(null);
    let identifierPromptField = $state<'identifier_ticker' | 'identifier_isin' | null>(null);
    /** The codes the group offers that the asset does not know. More than one after unification. */
    let identifierPromptValues = $state<string[]>([]);
    let identifierPromptAssetName = $state<string | null>(null);
    let identifierPromptSaving = $state(false);
    /** true = there is an election to hold (a stored code, or several offered) → chooser shown. */
    let identifierPromptIsConflict = $state(false);
    /** Normalised: an empty column reads as `null`, never `''`, or every blank looks like a clash. */
    let identifierPromptExistingValue = $state<string | null>(null);
    /** The asset's current `identifier_other`: the PATCH replaces the list, so it must travel whole. */
    let identifierPromptExistingOther = $state<string[]>([]);
    /** Extra search keys to merge in the same PATCH — the reuse-existing flow feeds these. */
    let identifierPromptExtraOther = $state<string[]>([]);
    /** The value elected as primary (bound to `IdentifierPrimaryChooser`). */
    let identifierPromptPrimary = $state<string | null>(null);
    /** Fields already settled in this chain, so a second pass cannot re-ask the same question. */
    let identifierPromptSettled = $state<string[]>([]);
    /**
     * Cancel means "wrong asset" when the user reached the prompt by picking one from the list,
     * so the row goes back to unresolved. After *creating* an asset there is nothing to undo —
     * it exists, and unbinding it would only orphan it.
     */
    let identifierPromptClearOnCancel = $state(true);

    /**
     * Button labels for the two shapes of the prompt. Kept as plain `t` calls rather than
     * ternaries inside the markup so the i18n audit can see every key it needs to account for.
     */
    let identifierPromptLabels = $derived(
        identifierPromptIsConflict
            ? {
                  cancel: t('assets.identifiers.primaryChooser.cancel'),
                  skip: t('assets.identifiers.primaryChooser.skip'),
                  confirm: t('assets.identifiers.primaryChooser.confirm'),
              }
            : {
                  cancel: t('common.cancel'),
                  skip: t('importWizard.addIdentifier.skip'),
                  confirm: t('importWizard.addIdentifier.confirm'),
              },
    );

    /**
     * Open the creation form for a resolution, electing the leading code first when the group
     * offers more than one and nobody has ruled yet.
     *
     * The unification step is where the choice belongs — the codes are on screen there, next to
     * the files that carried them. This prompt is the fallback for the user who walked past it.
     */
    function startCreateAsset(res: AssetResolution) {
        createPrimaryIsin = null;
        createPrimarySymbol = null;
        createAssetForFakeId = res.fakeAssetId;
        if (res.groupIsins.length > 1 && !res.groupPrimaryIsin) {
            createPrimaryPending = 'identifier_isin';
            identifierPromptPrimary = res.groupIsins[0];
        } else if (res.groupSymbols.length > 1 && !res.groupPrimarySymbol) {
            createPrimaryPending = 'identifier_ticker';
            identifierPromptPrimary = res.groupSymbols[0];
        } else {
            createPrimaryPending = null;
        }
    }

    /** Record the elected code and move on to the ticker if it too is contested. */
    function confirmCreatePrimary() {
        const res = assetResolutions().find((r) => r.fakeAssetId === createAssetForFakeId);
        if (!res) return;
        if (createPrimaryPending === 'identifier_isin') {
            createPrimaryIsin = identifierPromptPrimary;
            if (res.groupSymbols.length > 1 && !res.groupPrimarySymbol) {
                createPrimaryPending = 'identifier_ticker';
                identifierPromptPrimary = res.groupSymbols[0];
                return;
            }
        } else if (createPrimaryPending === 'identifier_ticker') {
            createPrimarySymbol = identifierPromptPrimary;
        }
        createPrimaryPending = null;
    }

    /**
     * Wizard create flow: the user selected a search result whose provider name matches an
     * existing asset and chose to reuse it (instead of creating a duplicate). Bind the fake id
     * to the existing asset and, if requested, merge the import's identity into it.
     *
     * "Search keys" used to mean names only, so the ISIN and the ticker the report carried were
     * dropped on the floor — and the next import of the same file asked the very same question
     * again. They now go through the identifier prompt, which knows the difference between a code
     * the asset is *missing* (it becomes the primary: an asset with no ISIN cannot be quoted) and
     * one that *competes* with a code it already holds (the user elects, nothing is lost).
     */
    async function reuseExistingForCreate(existingAssetId: number, addKeys: boolean) {
        const fakeId = createAssetForFakeId;
        if (fakeId === null) return;
        const res = assetResolutions().find((r) => r.fakeAssetId === fakeId);
        resolveAsset(fakeId, existingAssetId);
        createAssetForFakeId = null;
        if (!addKeys || !res) {
            await refreshCandidates(fakeId);
            return;
        }
        await checkAndPromptIdentifier(fakeId, existingAssetId, res, {clearOnCancel: false, extraOther: createNamesFor(res)});
    }

    /**
     * Called when the user manually picks an existing asset in the review's picker (not a candidate chip).
     * Resolves the asset and, if the selected asset is missing the extracted identifier, opens the
     * "add identifier" prompt.
     */
    async function resolveAssetManual(fakeAssetId: number, realAssetId: number, res: AssetResolution) {
        resolveAsset(fakeAssetId, realAssetId);
        await checkAndPromptIdentifier(fakeAssetId, realAssetId, res);
    }

    /**
     * Check if a resolved asset is missing the extracted identifier and, if so, open the prompt.
     * Shared by resolveAssetManual, the oncreated callback and the reuse-existing flow.
     *
     * `extraOther` are search keys to merge in the same PATCH as the decision; when there is
     * nothing to decide they are still written, silently, because the user already asked for them.
     */
    async function checkAndPromptIdentifier(fakeAssetId: number, realAssetId: number, res: AssetResolution, options: {clearOnCancel?: boolean; extraOther?: string[]; settled?: string[]} = {}) {
        let info = getAssetInfo(realAssetId);
        if (!info) {
            await refreshAllAssets();
            info = getAssetInfo(realAssetId);
            if (!info) return;
        }
        const settled = options.settled ?? [];
        const extraOther = options.extraOther ?? [];
        const currentOther: string[] = Array.isArray(info.identifier_other) ? (info.identifier_other as string[]) : [];
        // The whole group speaks, not just its representative: a unified BTP carries the CUM code
        // and the quoted one, and offering only one of them would silently drop the other.
        // ISIN before ticker: it is the more precise of the two, and one question at a time.
        const isins = res.groupIsins.length > 0 ? res.groupIsins : [res.extractedIsin];
        const symbols = res.groupSymbols.length > 0 ? res.groupSymbols : [res.extractedSymbol];
        const pending = (settled.includes('identifier_isin') ? null : pendingIdentifier(isins, info.identifier_isin, currentOther, 'identifier_isin')) ?? (settled.includes('identifier_ticker') ? null : pendingIdentifier(symbols, info.identifier_ticker, currentOther, 'identifier_ticker'));

        if (!pending) {
            // Nothing to decide — but the search keys still have to land somewhere.
            await mergeSearchKeys(realAssetId, currentOther, extraOther);
            await refreshCandidates();
            return;
        }

        identifierPromptAssetId = realAssetId;
        identifierPromptFakeAssetId = fakeAssetId;
        identifierPromptField = pending.field;
        identifierPromptValues = pending.extracted;
        identifierPromptAssetName = info.display_name ?? `#${realAssetId}`;
        identifierPromptIsConflict = needsPrimaryChoice(pending);
        identifierPromptExistingValue = pending.existing;
        identifierPromptExistingOther = currentOther;
        identifierPromptExtraOther = extraOther;
        identifierPromptSettled = settled;
        // Default to what the asset already holds: the stored code is usually the quoted one,
        // and demoting it without being asked is exactly the destructive act being removed here.
        identifierPromptPrimary = pending.existing ?? pending.extracted[0];
        identifierPromptClearOnCancel = options.clearOnCancel ?? true;
        identifierPromptOpen = true;
    }

    /** Merge leftover search keys when the prompt had nothing to ask. The PATCH replaces the list. */
    async function mergeSearchKeys(assetId: number, currentOther: string[], extra: string[]) {
        const merged = mergeOther(currentOther, extra);
        if (merged.length === currentOther.length) return;
        try {
            // Lane 65: not `committed` means nothing was saved; the throw lands in the error toast below, never the success one.
            assertPatchCommitted(await zodiosApi.patch_assets_bulk_api_v1_assets_patch([{asset_id: assetId, identifier_other: merged}]), t, t('importWizard.reuseExisting.error'));
            toasts.success(t('importWizard.reuseExisting.success'));
            await refreshAllAssets();
        } catch {
            toasts.error(t('importWizard.reuseExisting.error'));
        }
    }

    /**
     * Confirm the prompt: a single PATCH writes the elected primary and the full alternate list.
     *
     * Nothing is dropped. Whatever the user did not elect lands in `identifier_other`, where it no
     * longer quotes but still *recognises* — which is what makes a dual-ISIN bond resolvable from
     * either code on any future import. Then the store is refreshed (so the new code is visible to
     * the review's picker and to the second pass) and the candidates are re-queried, so confidence comes
     * from the database rather than from an assumption.
     */
    async function confirmAddIdentifier() {
        const assetId = identifierPromptAssetId;
        const field = identifierPromptField;
        const extracted = identifierPromptValues;
        const fakeId = identifierPromptFakeAssetId;
        if (assetId === null || !field || extracted.length === 0 || fakeId === null) return;

        const primary = identifierPromptPrimary ?? extracted[0];
        const demoted = demotedValues(primary, [identifierPromptExistingValue, ...extracted]);
        const other = mergeOther(identifierPromptExistingOther, [...demoted, ...identifierPromptExtraOther]);

        const res = assetResolutions().find((r) => r.fakeAssetId === fakeId);
        const settled = [...identifierPromptSettled, field];
        const clearOnCancel = identifierPromptClearOnCancel;
        identifierPromptSaving = true;
        try {
            assertPatchCommitted(await zodiosApi.patch_assets_bulk_api_v1_assets_patch([{asset_id: assetId, [field]: primary, identifier_other: other}]), t, t('importWizard.addIdentifier.error'));
            toasts.success(t('importWizard.addIdentifier.success'));
            await refreshAllAssets();
            identifierPromptSaving = false;
            identifierPromptOpen = false;
            // A report can quote both an ISIN and a ticker; this pass settled one of the two.
            if (res) await checkAndPromptIdentifier(fakeId, assetId, res, {clearOnCancel, settled});
            else await refreshCandidates(fakeId);
        } catch {
            toasts.error(t('importWizard.addIdentifier.error'));
            identifierPromptSaving = false;
            identifierPromptOpen = false;
        }
    }

    /**
     * Cancel. Reaching the prompt by picking an asset from the list means cancelling is "wrong
     * asset", so the row goes back to unresolved instead of silently keeping a binding the user
     * just backed out of.
     */
    function cancelAddIdentifier() {
        const fakeId = identifierPromptFakeAssetId;
        const clear = identifierPromptClearOnCancel;
        identifierPromptOpen = false;
        if (clear && fakeId !== null) clearResolution(fakeId);
    }

    /**
     * Keep the binding, decline the identifier — but still write the search keys. The user asked
     * for those when they chose to reuse the asset, and declining one question is not declining
     * both. Cancel is the gesture that discards everything.
     */
    async function skipAddIdentifier() {
        const fakeId = identifierPromptFakeAssetId;
        const assetId = identifierPromptAssetId;
        const currentOther = identifierPromptExistingOther;
        const extra = identifierPromptExtraOther;
        identifierPromptOpen = false;
        if (assetId !== null && extra.length > 0) await mergeSearchKeys(assetId, currentOther, extra);
        if (fakeId !== null) await refreshCandidates(fakeId);
    }

    /** The creation form and its question close; the next open starts from nothing. */
    function reset() {
        createAssetForFakeId = null;
        createPrimaryPending = null;
        createPrimaryIsin = null;
        createPrimarySymbol = null;
    }

    return {
        get createAssetForFakeId() {
            return createAssetForFakeId;
        },
        set createAssetForFakeId(value: number | null) {
            createAssetForFakeId = value;
        },
        get createPrimaryIsin() {
            return createPrimaryIsin;
        },
        get createPrimarySymbol() {
            return createPrimarySymbol;
        },
        get createPrimaryPending() {
            return createPrimaryPending;
        },
        get identifierPromptOpen() {
            return identifierPromptOpen;
        },
        get identifierPromptField() {
            return identifierPromptField;
        },
        get identifierPromptValues() {
            return identifierPromptValues;
        },
        get identifierPromptAssetName() {
            return identifierPromptAssetName;
        },
        get identifierPromptSaving() {
            return identifierPromptSaving;
        },
        get identifierPromptIsConflict() {
            return identifierPromptIsConflict;
        },
        get identifierPromptExistingValue() {
            return identifierPromptExistingValue;
        },
        get identifierPromptExtraOther() {
            return identifierPromptExtraOther;
        },
        get identifierPromptPrimary() {
            return identifierPromptPrimary;
        },
        set identifierPromptPrimary(value: string | null) {
            identifierPromptPrimary = value;
        },
        get identifierPromptLabels() {
            return identifierPromptLabels;
        },
        startCreateAsset,
        confirmCreatePrimary,
        reuseExistingForCreate,
        resolveAssetManual,
        checkAndPromptIdentifier,
        confirmAddIdentifier,
        cancelAddIdentifier,
        skipAddIdentifier,
        reset,
    };
}
