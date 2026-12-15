/**
 * assetModalReuse.svelte.ts — «this asset already exists»: offered after a search selection in the create flow of the
 * import wizard, when an asset already has the provider's name, so the user can reuse it instead of creating a double.
 *
 * @module features/assets/modal/assetModalReuse
 */

import {loadAssetCatalogue} from '$lib/stores/reference/assetStore';
import type {createProviderProbeState} from '../providerProbeState.svelte';

/** What the window holds and this prompt reads: getters, so each is read where it changes. */
export interface AssetReuseDeps {
    providerProbe: ReturnType<typeof createProviderProbeState>;
    onReuseExisting: () => ((existingAssetId: number, addKeys: boolean) => void) | undefined;
    editMode: () => boolean;
    open: () => boolean;
    saving: () => boolean;
    displayName: () => string;
    log: (message: string) => void;
}

export function createAssetReuse(deps: AssetReuseDeps) {
    let reuseModalOpen = $state(false);
    let reuseExistingId: number | null = $state(null);
    let reuseExistingName = $state('');

    /** A new provider draft: the prompt of the one before is gone. */
    function reset() {
        reuseModalOpen = false;
        reuseExistingId = null;
    }

    /**
     * After a search selection in the wizard create flow, check whether an existing asset
     * already has the same provider-supplied name. If so, prompt the user to reuse it
     * (optionally adding the import's search keys to its identifiers) instead of creating a
     * duplicate. No-op outside the wizard create context (onReuseExisting undefined) or edit mode.
     */
    async function maybePromptReuse(name: string) {
        if (!deps.onReuseExisting() || deps.editMode()) return;
        const trimmed = (name ?? '').trim();
        if (trimmed.length < 2) return;
        const context = deps.providerProbe.captureContext();
        try {
            const items = await loadAssetCatalogue();
            if (!deps.open() || deps.saving() || !deps.providerProbe.isContextCurrent(context) || deps.displayName().trim() !== trimmed) return;
            const match = items.find((a) => (a.display_name ?? '').toLowerCase() === trimmed.toLowerCase());
            if (match) {
                reuseExistingId = match.id;
                reuseExistingName = match.display_name;
                reuseModalOpen = true;
                deps.log(`duplicate name detected → existing asset #${match.id} "${match.display_name}" matches provider name "${trimmed}". Prompting reuse (annulla / usa / usa+aggiungi identificatore).`);
            } else {
                deps.log(`no duplicate for provider name "${trimmed}" → proceeding as a new asset`);
            }
        } catch {
            /* best-effort: if the lookup fails, just let the user create the asset normally */
        }
    }

    function reuseExisting(addKeys: boolean) {
        const id = reuseExistingId;
        reuseModalOpen = false;
        reuseExistingId = null;
        deps.log(`reuse choice → asset #${id} ${addKeys ? 'REUSE + add provider search key to its identifiers' : 'REUSE only (no identifier change)'}`);
        if (id != null) deps.onReuseExisting()?.(id, addKeys);
    }

    function dismissReuse() {
        reuseModalOpen = false;
        reuseExistingId = null;
        deps.log('reuse dismissed → keeping the new-asset form (will create a distinct asset)');
    }

    return {
        reset,
        maybePromptReuse,
        reuseExisting,
        dismissReuse,
        get reuseModalOpen() {
            return reuseModalOpen;
        },
        get reuseExistingName() {
            return reuseExistingName;
        },
    };
}
