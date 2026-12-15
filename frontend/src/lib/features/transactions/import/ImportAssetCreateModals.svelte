<!--
  ImportAssetCreateModals.svelte — the asset-creation dialogs of the import wizard.

  Three dialogs, never open together: the creation form for an instrument the files named (step `assets`/review), the
  question of which code leads when a unified group brings several, and the creation form opened from a flagged row
  (step `fix`). The wizard keeps the state in its flows (`identifierPrompt`, `fix`); this component only draws it and
  writes the closing back.
-->
<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import AssetModal from '$lib/features/assets/AssetModal.svelte';
    import IdentifierPrimaryChooser from '$lib/features/assets/IdentifierPrimaryChooser.svelte';
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {createNamesFor, createOtherFor} from '$lib/features/transactions/import/importResolutionHelpers';
    import {ISIN_RE, type createFixStep} from './fixStep.svelte';
    import type {createIdentifierPrompt} from './identifierPrompt.svelte';
    import type {AssetResolution} from './importTypes';

    interface Props {
        zIndex: number;
        assetResolutions: AssetResolution[];
        identifierPrompt: ReturnType<typeof createIdentifierPrompt>;
        fix: ReturnType<typeof createFixStep>;
        resolveAsset: (fakeId: number, assetId: number) => void;
        checkAndPromptIdentifier: ReturnType<typeof createIdentifierPrompt>['checkAndPromptIdentifier'];
        reuseExistingForCreate: ReturnType<typeof createIdentifierPrompt>['reuseExistingForCreate'];
        confirmCreatePrimary: ReturnType<typeof createIdentifierPrompt>['confirmCreatePrimary'];
        refreshAssetCatalog: () => Promise<void>;
    }

    let {zIndex, assetResolutions, identifierPrompt, fix, resolveAsset, checkAndPromptIdentifier, reuseExistingForCreate, confirmCreatePrimary, refreshAssetCatalog}: Props = $props();
</script>

<!-- Asset creation modal (Step 4 Zone C) -->
{#if identifierPrompt.createAssetForFakeId !== null && identifierPrompt.createPrimaryPending === null}
    {@const _createRes = assetResolutions.find((r) => r.fakeAssetId === identifierPrompt.createAssetForFakeId)}
    {@const _createIsin = identifierPrompt.createPrimaryIsin ?? _createRes?.groupIsins[0] ?? _createRes?.extractedIsin ?? null}
    {@const _createSymbol = identifierPrompt.createPrimarySymbol ?? _createRes?.groupSymbols[0] ?? _createRes?.extractedSymbol ?? null}
    {@const _createNames = createNamesFor(_createRes)}
    <!-- The name elected (or typed) on the unification step, or the raw extraction if nobody ruled. -->
    {@const _createName = _createRes?.groupNames[0] || _createRes?.extractedName || ''}
    {@const _createOther = createOtherFor(_createRes, _createIsin, _createSymbol)}
    <!-- The names the files found are the asset's OTHER identifiers (createOtherFor), not its description: that is the
         source's or the user's (plan 68, E9) -->
    <AssetModal
        open={true}
        editMode={false}
        prefillData={_createRes
            ? {
                  display_name: _createName,
                  identifier_ticker: _createSymbol ?? undefined,
                  identifier_isin: _createIsin ?? undefined,
                  identifier_other: _createOther.length > 0 ? _createOther : undefined,
              }
            : null}
        initialSearchBadges={_createRes ? [...(_createSymbol ? [{label: `Ticker: ${_createSymbol}`, value: _createSymbol}] : []), ...(_createIsin ? [{label: `ISIN: ${_createIsin}`, value: _createIsin}] : []), ...(_createName ? [{label: _createName, value: _createName}] : [])] : []}
        searchHints={_createRes ? [...(_createIsin ? [_createIsin] : []), ...(_createSymbol ? [_createSymbol] : []), ..._createNames] : []}
        initialSearchQuery=""
        zIndex={90}
        initialNoProvider={true}
        importNotices={_createRes ? _createRes.notices : []}
        onReuseExisting={reuseExistingForCreate}
        oncreated={(assetId) => {
            const fakeId = identifierPrompt.createAssetForFakeId!;
            const res = assetResolutions.find((r) => r.fakeAssetId === fakeId);
            resolveAsset(fakeId, assetId);
            identifierPrompt.createAssetForFakeId = null;
            if (res) {
                // The asset was just created, so cancelling the prompt must not unbind it.
                void checkAndPromptIdentifier(fakeId, assetId, res, {clearOnCancel: false});
            }
        }}
        onclose={() => (identifierPrompt.createAssetForFakeId = null)}
    />
{/if}

<!--
  Which code leads, asked before the creation form opens.

  A unified group can bring two ISINs for one bond; the form has a single primary field, so the
  choice has to be made somewhere. Making it here means the form arrives already correct instead
  of being corrected afterwards.
-->
{#if identifierPrompt.createAssetForFakeId !== null && identifierPrompt.createPrimaryPending !== null}
    {@const _primaryRes = assetResolutions.find((r) => r.fakeAssetId === identifierPrompt.createAssetForFakeId)}
    <ModalBase open={true} maxWidth="lg" onRequestClose={() => (identifierPrompt.createAssetForFakeId = null)} zIndex={zIndex + 30}>
        <div class="p-6">
            <IdentifierPrimaryChooser
                choices={(identifierPrompt.createPrimaryPending === 'identifier_isin' ? (_primaryRes?.groupIsins ?? []) : (_primaryRes?.groupSymbols ?? [])).map((v) => ({value: v, origin: 'report' as const}))}
                assetName={_primaryRes?.extractedName ?? ''}
                typeLabel={identifierPrompt.createPrimaryPending === 'identifier_ticker' ? 'Ticker' : 'ISIN'}
                isIsin={identifierPrompt.createPrimaryPending === 'identifier_isin'}
                bind:primary={identifierPrompt.identifierPromptPrimary}
                testid="create-primary-chooser"
            />
            <div class="mt-5 flex justify-end gap-2">
                <Button label={$t('assets.identifiers.primaryChooser.cancel')} compact onclick={() => (identifierPrompt.createAssetForFakeId = null)} data-testid="create-primary-cancel" />
                <Button label={$t('assets.identifiers.primaryChooser.confirm')} variant="primary" compact onclick={confirmCreatePrimary} data-testid="create-primary-confirm" />
            </div>
        </div>
    </ModalBase>
{/if}

<!-- Asset creation from the correction step — seeded with the row's own description -->
{#if fix.fixCreateAssetIndex !== null}
    {@const _fixDesc = fix.fixRowDescription(fix.fixCreateAssetIndex)}
    {@const _fixHints = fix.fixCreateHints(fix.fixCreateAssetIndex)}
    {@const _fixIsin = _fixDesc.match(ISIN_RE)?.[1]}
    <AssetModal
        open={true}
        editMode={false}
        prefillData={{
            display_name: fix.fixCreateAssetQuery,
            identifier_isin: _fixIsin ?? undefined,
        }}
        initialSearchBadges={_fixHints.slice(0, 8).map((h) => ({label: h, value: h}))}
        searchHints={_fixHints}
        initialSearchQuery={fix.fixCreateAssetQuery}
        zIndex={zIndex + 30}
        initialNoProvider={true}
        onReuseExisting={(existingAssetId) => {
            fix.fixCreatedAssets = {...fix.fixCreatedAssets, [fix.fixCreateAssetIndex!]: existingAssetId};
            fix.fixCreateAssetIndex = null;
        }}
        reuseAllowKeyMerge={false}
        oncreated={(assetId) => {
            fix.fixCreatedAssets = {...fix.fixCreatedAssets, [fix.fixCreateAssetIndex!]: assetId};
            fix.fixCreateAssetIndex = null;
            void refreshAssetCatalog();
        }}
        onclose={() => (fix.fixCreateAssetIndex = null)}
    />
{/if}
