<!--
  AssetModal — Create/Edit asset modal.

  Features:
  - Create mode: search + auto-fill + auto-test
  - Edit mode: pre-populated form
  - Identifiers section (collapsible) with Ask Provider
  - Provider Assignment section (collapsible) with test
  - Confirmation modals (save without test, change identifier)
  - ModalBase with allowOverflow
  Svelte 5 runes.
-->
<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import {onDestroy, untrack} from 'svelte';
    import {zodiosApi} from '$lib/api';
    import {debug} from '$lib/debug';
    import {ChevronDown, ChevronRight, Search} from 'lucide-svelte';
    import {Button, CloseButton} from '$lib/components/ui/button';
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import ConfirmModal from '$lib/components/ui/modals/ConfirmModal.svelte';
    import InfoBanner from '$lib/components/ui/feedback/InfoBanner.svelte';
    import AssetSearchAutocomplete from './AssetSearchAutocomplete.svelte';
    import AssetModalDetails from './AssetModalDetails.svelte';
    import AssetEnrichersModal from './enrichers/AssetEnrichersModal.svelte';
    import {type EnricherBinding, type EnricherReadState} from './enrichers/enrichersEditState';
    import {invalidateAssetProfile} from './profile/profileStore';
    import AssetModalProfileRow from './profile/AssetModalProfileRow.svelte';
    import ProfileEditModal from './profile/ProfileEditModal.svelte';
    import {userChanges, withDescription, withoutFillsOutside} from './profile/assetProfileDraft';
    import {profilePatch, profileSince, type PendingChanges} from './profile/profileEditState';
    import {todayIso} from '$lib/utils/dateOnly';
    import {createAssetModalProfile} from './modal/assetModalProfile.svelte';
    import {createAssetComparison, suggestionHint, type QuoteBaseHint} from './modal/assetModalComparison.svelte';
    import {createIdentifierChoice} from './modal/assetModalIdentifierChoice.svelte';
    import {createAssetReuse} from './modal/assetModalReuse.svelte';
    import AssetModalFooter from './AssetModalFooter.svelte';
    import AssetModalImportNotices from './AssetModalImportNotices.svelte';
    import AssetModalIdentifiers from './AssetModalIdentifiers.svelte';
    import AssetModalProvider from './AssetModalProvider.svelte';
    import AssetModalSelectionPrompts from './AssetModalSelectionPrompts.svelte';
    import ProviderAssignmentSection from './ProviderAssignmentSection.svelte';
    import {guideAnchor} from '$lib/features/onboarding/guideAnchors.svelte';
    import ProviderComparisonModal from './ProviderComparisonModal.svelte';
    import AssetCurrencyChangeModal from './AssetCurrencyChangeModal.svelte';
    import {getIndexColor} from '$lib/utils/colors';
    import ImagePickerWrapper from '$lib/components/ui/media/ImagePickerWrapper.svelte';
    import {toasts} from '$lib/stores/app/toastStore.svelte';
    import {userSettings} from '$lib/stores/app/settings';
    import {get} from 'svelte/store';
    import {trySave} from '$lib/utils/trySave';
    import {formatDay} from '$lib/utils/core/formatAxisDate';
    import {wipeRefusalMessage} from './currencyChangeErrors';
    import {assertPatchCommitted} from './assetPatchResult';
    import {IMPACT_DIALOG, impactValues, loadProviderImpact, type ProviderImpact} from './providerImpact';
    import {currentLanguage} from '$lib/stores/app/language';
    import {columnsToIdentifierRows, identifierValue, withIdentifier} from './assetIdentifiers';
    import {searchResultAssetType, searchResultAssignmentType, searchResultIdentifier, searchResultProviderParams} from './assetSearchSelection';
    import {hasSomethingToLose, loadCurrencyChangeImpact, type CurrencyChangeImpact} from './currencyImpact';
    import {buildCreateItem, buildPatchItem, buildProviderAssignItem, savesEnrichers, type AssetFormFields, type ProviderAssignment} from './assetPayload';
    import {isQuoteBaseQuantityInvalid, quoteBaseQuantityErrorKey, defaultQuoteBaseQuantity, proposeQuoteBase, computeHasProvider, computeProviderDirty, groupImportNotices, type QuoteBaseSuggestion} from './assetFormState';
    import {ensureAssetProvidersCached, getAssetProviderAcceptedTypes, getAssetProviderName, getAssetProviderParamKeys, isParametricProvider} from '$lib/utils/providerHelpers';
    import type {AssetCreateSyncResult} from '$lib/utils/sync/syncHelpers';
    import {mergeAssets, invalidateAfterMutation, loadAssetCatalogue} from '$lib/stores/reference/assetStore';
    import {entityDetailLinkHtml} from '$lib/utils/core/entityLink';
    import {escapeHtml} from '$lib/utils/core/escapeHtml';
    import {createProviderProbeState, providerConfigurationKey, type ProviderConfiguration, type ProviderRequestTicket} from './providerProbeState.svelte';
    import {identifierQuestion, type IdentifierQuestion} from './providerComparisonQueue';

    // =========================================================================
    // Types
    // =========================================================================

    interface AssetData {
        id?: number;
        display_name: string;
        currency: string;
        asset_type: string;
        icon_url?: string | null;
        quote_base_quantity?: number | null;
        active?: boolean;
        is_benchmark?: boolean;
        // Identifiers
        identifier_isin?: string | null;
        identifier_ticker?: string | null;
        identifier_cusip?: string | null;
        identifier_sedol?: string | null;
        identifier_figi?: string | null;
        identifier_uuid?: string | null;
        identifier_other?: string | string[] | null;
        // Provider
        provider_code?: string | null;
        provider_identifier?: string;
        provider_identifier_type?: string;
        provider_params?: Record<string, any> | null;
        provider_user_url?: string;
        provider_url?: string | null;
        /** When the assigned provider was last read (ISO instant); edit mode only. */
        provider_last_fetch_at?: string | null;
        /** The asset's enrichers (plan 68, B3): bindings in their order, and the last read of each. Edit mode only. */
        enrichers?: {config: Record<string, EnricherBinding>; state?: Record<string, EnricherReadState>} | null;
    }

    // =========================================================================
    // Props
    // =========================================================================

    interface Props {
        open?: boolean;
        editMode?: boolean;
        editData?: AssetData | null;
        /**
         * Pre-fill data for create mode. When provided (and editMode=false),
         * the form opens with these fields populated instead of all-blank.
         * Useful for the BRIM import wizard: prefill identifier_ticker, identifier_isin, display_name.
         */
        prefillData?: Partial<AssetData> | null;
        /** Z-index override for stacked modal contexts. */
        zIndex?: number;
        /** Tour-only preview: no create/update action can be submitted. */
        tourPreview?: boolean;
        /**
         * Pre-fill the "Search Online" input with this query when the modal opens in create mode.
         * Useful for the BRIM import wizard: pass the extracted symbol/ISIN/name so the user
         * can immediately see provider search results without typing.
         */
        initialSearchQuery?: string;
        /**
         * Clickable badge suggestions shown above the search input (create mode only).
         * Each badge has a display label and a click value (e.g. label="Ticker: TSLA", value="TSLA").
         * Replaces concatenated initialSearchQuery for BRIM wizard.
         */
        initialSearchBadges?: Array<{label: string; value: string}>;
        /**
         * Extra search terms (ISIN + all candidate names extracted from the report),
         * forwarded to the provider search as `hints`. Used only by the link-finder
         * fallback to build a specific query when a provider's on-site search finds
         * nothing (e.g. a fund whose bare ISIN surfaces several sibling share classes).
         */
        searchHints?: string[];
        /**
         * When true, open the provider section with "No provider" pre-selected.
         * Used by the BRIM import wizard: assets created manually don't come
         * from an online search, so the UI should default to no-provider mode.
         */
        initialNoProvider?: boolean;
        /**
         * Wizard create context only: called when the user, after selecting a search result
         * whose provider name matches an existing asset, chooses to reuse that asset instead
         * of creating a duplicate. `addKeys` = also merge the import's search keys into the
         * existing asset's identifier_other. When undefined, the reuse prompt is disabled.
         */
        onReuseExisting?: (existingAssetId: number, addKeys: boolean) => void;
        /**
         * Whether reusing an existing asset may also merge the import's search keys into
         * its identifiers. False when the caller has no identifier to offer — the plugin
         * could not read one — so the prompt drops that option instead of proposing to
         * add nothing.
         */
        reuseAllowKeyMerge?: boolean;
        /**
         * Wizard create context only: advisory notices raised by the broker-import plugin for
         * this asset (e.g. a suspected maturity/redemption implying the security is delisted and
         * won't be found by the online search). Rendered as amber banners grouped by `kind`;
         * purely informational — never changes behaviour (the user decides via the active toggle).
         */
        importNotices?: Array<{kind: string; reason: string; reason_code?: string | null}>;
        /** Asset-global only; contextual creation keeps its existing plain success toast. */
        linkCreatedAsset?: boolean;
        /**
         * Edit mode: open with the enrichers' window already on top (plan 68 E6c, the «Configura» of the «Profilo» tab).
         * Read when the window opens; the caller sets it for that opening only.
         */
        enrichersOnOpen?: boolean;
        /** The asset exists. `detail.syncing`: its one price sync started, and `onsynced` will tell how it ended;
         * `detail.enrichersSaved`: it was created with enrichers, which the server starts reading (87 B7). */
        oncreated?: (assetId: number, detail?: {syncing: boolean; enrichersSaved: boolean}) => void;
        /** The one price sync after a creation ended (O-20): its result for the asset, or null when the request failed.
         * Never called when no sync starts (no provider, or its assignment failed). */
        onsynced?: (assetId: number, result: AssetCreateSyncResult | null) => void;
        /** The asset was saved. `enrichersSaved`: the save wrote a list of enrichers, which the server starts reading (87 B5);
         * `assetId`: which asset, for a caller that holds many (the Asset page, 87 B7). */
        onupdated?: (detail: {assetId: number; enrichersSaved: boolean}) => void;
        onclose?: () => void;
    }

    let {
        open = $bindable(false),
        editMode = false,
        editData = null,
        prefillData = null,
        zIndex = 50,
        tourPreview = false,
        initialSearchQuery = '',
        initialSearchBadges = [],
        searchHints = [],
        initialNoProvider = false,
        onReuseExisting,
        reuseAllowKeyMerge = true,
        importNotices = [],
        linkCreatedAsset = false,
        enrichersOnOpen = false,
        oncreated,
        onsynced,
        onupdated,
        onclose,
    }: Props = $props();

    // =========================================================================
    // Constants
    // =========================================================================

    // Asset types and icon mapping are imported from $lib/utils/assetTypes

    // =========================================================================
    // State — Form fields
    // =========================================================================

    let displayName = $state('');
    let currency = $state('USD');
    let assetType = $state('STOCK');
    let iconUrl: string | null = $state(null);
    let quoteBaseQuantity = $state(1);
    let quoteBaseHint = $state<QuoteBaseHint | null>(null);
    // R1: the latest explicit suggestion the provider gave for a line (search or probe), for a later probe whose own
    // suggestion failed (a timeout, a pause): it never proposes to undo it.
    let lineQuoteBaseSuggestion: {key: string; suggestion: QuoteBaseSuggestion} | null = null;
    let active = $state(true);
    let isBenchmark = $state(false);

    // Identifiers — dynamic rows instead of fixed fields
    interface IdentifierRow {
        id: string;
        type: string;
        value: string;
        autoFilled?: boolean;
    }
    let identifierRows: IdentifierRow[] = $state([]);
    /** Codes that arrived from `prefillData` (i.e. from the imported reports), upper-cased. */
    let prefilledIdentifiers = $state<Set<string>>(new Set());

    // Provider
    let providerCode = $state('');
    let providerIdentifier = $state('');
    let providerIdentifierType = $state('TICKER');
    let providerParams: Record<string, any> | null = $state(null);
    let providerUserUrl = $state('');
    let providerNoProvider = $state(false);
    const providerProbe = createProviderProbeState(providerConfiguration);
    let providerUrl = $derived(providerProbe.url);
    let providerTestStatus = $derived(providerProbe.status);
    let providerConfigKey = $derived(providerConfigurationKey(providerConfiguration()));
    let visibleQuoteBaseHint = $derived(quoteBaseHint && quoteBaseHint.key === providerConfigKey ? {provider: quoteBaseHint.provider, currency: quoteBaseHint.quoteCurrency, quantity: quoteBaseHint.quantity} : null);

    function providerConfiguration(): ProviderConfiguration {
        return {providerCode, identifier: providerIdentifier, identifierType: providerIdentifierType, providerParams, noProvider: providerNoProvider};
    }

    onDestroy(() => providerProbe.dispose());

    /** The pending scroll to the form's error: one at a time, and none outlives the modal (SEL-FIX1). */
    let formErrorScroll: ReturnType<typeof setTimeout> | null = null;
    /** A save that fails after the modal is gone arms nothing. */
    let destroyed = false;

    /** Brings the inline form error into view once it is drawn (a moment after the error is set). */
    function scrollToFormError(): void {
        if (destroyed) return;
        if (formErrorScroll !== null) clearTimeout(formErrorScroll);
        formErrorScroll = setTimeout(() => {
            formErrorScroll = null;
            document.querySelector('[data-form-error]')?.scrollIntoView({behavior: 'smooth', block: 'center'});
        }, 50);
    }

    onDestroy(() => {
        destroyed = true;
        if (formErrorScroll !== null) clearTimeout(formErrorScroll);
        formErrorScroll = null;
    });

    // UI state
    let moreInfoExpanded = $state(false);
    let providerExpanded = $state(false);
    let saving = $state(false);
    let formError: string | null = $state(null);
    let askingProvider = $derived(providerProbe.metadataPending);
    let conflictFields: Map<string, string> = $state(new Map());

    // Confirmation modals
    let showSaveWithoutTestConfirm = $state(false);
    let saveConfirmContext: ProviderRequestTicket | null = null;
    let showIdentifierChangeConfirm = $state(false);
    let showDiscardConfirm = $state(false);

    // Badge-driven search query — updated by clicking initialSearchBadges chips.
    // Using a separate state allows {#key} remount of AssetSearchAutocomplete.
    let activeSearchQuery = $state(untrack(() => initialSearchQuery));

    // X5-1 — one confirmation for every provider change that deletes something: new parameters of a parametric provider
    // (its series is invented from them), leaving it, and removing any provider (the events it generated go). The dialog
    // states the server's own count (the dry run `POST /assets/provider/impact`): prices, provider events, transactions that
    // lose the link to a deleted event. Confirming re-enters `saveEdit`, which skips the question while `pendingSaveAssetId`
    // is set, then triggers the re-sync of the regenerated series.
    let providerImpactDialog = $state<{impact: ProviderImpact; from: string; to: string} | null>(null);
    let pendingSaveAssetId: number | null = $state(null);
    let initialProviderParamsJson: string = $state('');

    // I-bis #2 — snapshot of the provider config as loaded from the DB.
    // Used by the ``providerDirty`` derived below to gate the
    // "Save Without Testing?" modal: it must fire **only** when one of
    // these four fields changed vs what was loaded. Non-provider edits
    // (name, description, classification, etc.) skip the modal entirely.
    let initialProviderCode: string = $state('');
    /** The saved assignment's last read (CF-2): the provider section words it while that provider stays selected. */
    let providerLastFetchAt: string | null = $state(null);
    let initialProviderIdentifier: string = $state('');
    let initialProviderIdentifierType: string = $state('TICKER');

    // I.6 + N68 — the confirm modal of a currency change that would delete something.
    let currencyChangeModalOpen = $state(false);
    let currencyChangeImpact = $state<CurrencyChangeImpact | null>(null);
    let currencyChangePatchPayload: Record<string, unknown> | null = $state(null);
    let currencyChangeProviderAssigned = $state(false);
    let pendingSearchResult: any = $state(null);

    // ── A search selection asks each identifier question once (R18) ─────────────────────
    // Picking a search result can open the primary-identifier chooser at once *and* start the
    // metadata read whose comparison asks the same ISIN again. That comparison waits while any
    // prompt of the selection is open, and loses the rows the chooser already put to the user —
    // whether the answer came before or after the read. `providerComparisonQueue.ts` decides.
    let selectionQuestions: IdentifierQuestion[] = [];
    const manualFieldRevisions = new Map<string, number>();

    function markManualField(field: string) {
        manualFieldRevisions.set(field, (manualFieldRevisions.get(field) ?? 0) + 1);
        if (field === 'quote_base_quantity') quoteBaseHint = null;
    }

    /** The form fields the comparison and the identifier choice write. */
    const comparedFields = {
        get displayName() {
            return displayName;
        },
        set displayName(value) {
            displayName = value;
        },
        get assetType() {
            return assetType;
        },
        set assetType(value) {
            assetType = value;
        },
        get currency() {
            return currency;
        },
        set currency(value) {
            currency = value;
        },
        get currencyUserSet() {
            return currencyUserSet;
        },
        get iconUrl() {
            return iconUrl;
        },
        set iconUrl(value) {
            iconUrl = value;
        },
        get quoteBaseQuantity() {
            return quoteBaseQuantity;
        },
        set quoteBaseQuantity(value) {
            quoteBaseQuantity = value;
        },
        get identifierRows() {
            return identifierRows;
        },
        set identifierRows(value) {
            identifierRows = value;
        },
        get quoteBaseHint() {
            return quoteBaseHint;
        },
        set quoteBaseHint(value) {
            quoteBaseHint = value;
        },
        get lineQuoteBaseSuggestion() {
            return lineQuoteBaseSuggestion;
        },
        set lineQuoteBaseSuggestion(value) {
            lineQuoteBaseSuggestion = value;
        },
        get moreInfoExpanded() {
            return moreInfoExpanded;
        },
        set moreInfoExpanded(value) {
            moreInfoExpanded = value;
        },
    };
    const identifierChoice = createIdentifierChoice({fields: comparedFields, prefilledIdentifiers: () => prefilledIdentifiers, editMode: () => editMode});
    const reuse = createAssetReuse({providerProbe, onReuseExisting: () => onReuseExisting, editMode: () => editMode, open: () => open, saving: () => saving, displayName: () => displayName, log: naLog});
    const comparison = createAssetComparison({
        fields: comparedFields,
        providerProbe,
        manualFieldRevisions,
        selectionQuestions: () => selectionQuestions,
        selectionPromptOpen: () => selectionPromptOpen,
        open: () => open,
        saving: () => saving,
        hasProvider: () => hasProvider,
        providerConfigKey: () => providerConfigKey,
        getIdentifierByType,
        translate: () => $t,
    });

    function resetDraftReads(seedUrl: string | null = null) {
        providerProbe.reset(seedUrl);
        manualFieldRevisions.clear();
        lineQuoteBaseSuggestion = null;
        comparison.reset();
        selectionQuestions = [];
        showSaveWithoutTestConfirm = false;
        saveConfirmContext = null;
        reuse.reset();
    }

    function reconcileProviderContext() {
        comparison.reconcile(providerProbe.configure());
        if (saveConfirmContext && !providerProbe.isContextCurrent(saveConfirmContext)) {
            showSaveWithoutTestConfirm = false;
            saveConfirmContext = null;
        }
    }

    $effect(() => {
        void providerConfigKey;
        untrack(reconcileProviderContext);
    });

    // Image picker
    let showImagePicker = $state(false);

    // Identifier selection + bulk delete
    let showIdentifierDeleteConfirm = $state(false);
    let pendingIdentifierDeleteIds: string[] = $state([]);

    // Track if search result was selected (for auto-assign banner)
    let searchResultSelected = $state(false);
    /** True once the user explicitly picks a currency in the form (manual intent). */
    let currencyUserSet = $state(false);
    /** The currency and the type a blank create form starts with (resetForm): the report of a search names them only
     * once they say something about the asset (P20). */
    let blankCurrency = $state('');
    let blankAssetType = $state('');
    /** What the form holds, for the report of a search that found nothing useful (P20): its identifiers, and the
     * currency and the type once they say something about the asset — an edit, an import's prefill, the user's choice,
     * or not the blank form's default. No other data leaves. */
    let searchReportContext = $derived({
        currency: editMode || !!prefillData?.currency || currencyUserSet || currency !== blankCurrency ? currency : null,
        assetType: editMode || !!prefillData?.asset_type || assetType !== blankAssetType ? assetType : null,
        identifiers: identifierRows.filter((row) => row.value.trim() !== '').map((row) => ({type: row.type, value: row.value})),
    });

    // Dirty tracking — snapshot of initial form to detect unsaved changes
    let initialSnapshot = $state('');

    // Duplicate name detection
    let duplicateAssetName: string | null = $state(null);

    /** A prompt of the current search selection is on screen: its comparison has to wait (R18). */
    let selectionPromptOpen = $derived(identifierChoice.identifierChoiceOpen || identifierChoice.identifierChoiceDiscardOpen || reuse.reuseModalOpen);

    // The last prompt of the selection just closed — confirmed, discarded or dismissed: a held
    // comparison may now open, with what is left once the answered rows are gone.
    $effect(() => {
        if (selectionPromptOpen) return;
        untrack(comparison.releaseHeldComparison);
    });

    // =========================================================================
    // Derived
    // =========================================================================

    /**
     * A quote base of zero or less is not a unit, it is a division by zero waiting to
     * happen in every price conversion. It used to be coerced to 1 on save, which hid
     * the mistake instead of reporting it.
     */
    let quoteBaseQuantityInvalid = $derived(isQuoteBaseQuantityInvalid(quoteBaseQuantity));
    /** A price is quoted per N units, and half a unit is not a quotation base. */
    let quoteBaseQuantityError = $derived(quoteBaseQuantityErrorKey(quoteBaseQuantity));

    let isValid = $derived(displayName.trim().length > 0 && !quoteBaseQuantityInvalid);
    let hasProvider = $derived(computeHasProvider(providerNoProvider, providerCode, providerIdentifier, providerIdentifierType));

    // Import advisory notices grouped by category (`kind`) — rendered as amber banners in the
    // wizard create context. Category label comes from app i18n; each reason bullet is authored
    // by the plugin in the report's language. Purely informational (never toggles `active`).
    let groupedNotices = $derived.by(() => groupImportNotices(importNotices));

    // I-bis #2 — dirty detection for the provider block.
    //
    // Previous behaviour: the "Save Without Testing?" modal fired on every
    // save whenever a provider was configured, even if the user only
    // touched a non-provider field (name, description, classification…).
    //
    // New behaviour: the modal fires only when any of the four provider
    // fields (code / identifier / identifier_type / params) changed
    // compared to the snapshot taken at load time. In **create mode**
    // (editMode === false) there is no snapshot, so any provider
    // configured means "dirty" by definition.
    let providerDirty = $derived(
        computeProviderDirty(editMode, hasProvider, {code: providerCode, identifier: providerIdentifier, identifierType: providerIdentifierType, params: providerParams}, initialProviderParamsJson, {
            code: initialProviderCode,
            identifier: initialProviderIdentifier,
            identifierType: initialProviderIdentifierType,
        }),
    );
    let title = $derived(editMode ? $t('assets.modal.titleEdit') : $t('assets.modal.title'));

    // Enrichers and profile (plan 68): see ./modal/assetModalProfile.svelte.ts
    const assetProfile = createAssetModalProfile({
        open: () => open,
        editMode: () => editMode,
        tourPreview: () => tourPreview,
        editData: () => editData,
        assetType: () => assetType,
        identifierRows: () => identifierRows,
        hasProvider: () => hasProvider,
        providerCode: () => providerCode,
        providerIdentifier: () => providerIdentifier,
        providerIdentifierType: () => providerIdentifierType,
        providerParams: () => providerParams,
        translate: () => $t,
    });

    /** Build form snapshot for dirty tracking — single source of truth */
    function buildFormSnapshot(): string {
        return JSON.stringify([
            // The profile's changes count once they are the user's: the automatic fills alone change nothing to discard
            JSON.stringify(userChanges(assetProfile.profilePending, assetProfile.profileAuto)),
            // The enrichers count only once the user chose them: «Riconosci»'s proposal alone changes nothing to discard
            assetProfile.enrichersChosen ? JSON.stringify(Object.entries(assetProfile.enrichersConfig)) : null,
            displayName,
            currency,
            assetType,
            iconUrl,
            quoteBaseQuantity,
            active,
            isBenchmark,
            providerUserUrl,
            JSON.stringify(identifierRows.map((r) => [r.type, r.value])),
            providerCode,
            providerIdentifier,
            providerIdentifierType,
            JSON.stringify(providerParams),
            providerNoProvider,
        ]);
    }

    /** Current form fingerprint for dirty detection */
    let currentSnapshot = $derived(buildFormSnapshot());
    let isDirty = $derived(initialSnapshot !== '' && currentSnapshot !== initialSnapshot);

    // =========================================================================
    // Helpers — Identifier rows ↔ DB columns conversion
    // (pure logic lives in ./assetIdentifiers.ts; the table and its row edits in ./AssetModalIdentifiers.svelte)
    // =========================================================================

    /** Handle image picker change — empty string means remove */
    function handleImagePickerChange(url: string) {
        iconUrl = url || null;
        showImagePicker = false;
    }

    /** Bulk delete identifiers with confirmation */
    function handleIdentifierBulkDelete(ids: string[]) {
        pendingIdentifierDeleteIds = [...ids];
        showIdentifierDeleteConfirm = true;
    }

    function confirmIdentifierBulkDelete() {
        const deleteSet = new Set(pendingIdentifierDeleteIds);
        for (const row of identifierRows) if (deleteSet.has(row.id)) markManualField(`identifier_${row.type.toLowerCase()}`);
        identifierRows = identifierRows.filter((r) => !deleteSet.has(r.id));
        pendingIdentifierDeleteIds = [];
        showIdentifierDeleteConfirm = false;
    }

    /** Get identifier value by type from rows */
    function getIdentifierByType(type: string): string {
        return identifierValue(identifierRows, type);
    }

    // =========================================================================
    // Lifecycle — Populate in edit mode
    // =========================================================================

    $effect(() => {
        void editMode;
        void editData?.id;
        if (open) {
            // Form edits must not retrigger population of the opening context.
            // populateFromEditData reads $state vars it just wrote (e.g. identifierRows.length)
            // which would create a dependency loop → effect_update_depth_exceeded.
            untrack(() => {
                identifierChoice.closeIdentifierPrimary();
                activeSearchQuery = initialSearchQuery;
                if (editMode && editData) {
                    populateFromEditData(editData);
                } else if (!editMode && prefillData) {
                    populateFromPrefill(prefillData);
                } else {
                    resetForm();
                }
                if (!editMode && initialNoProvider) {
                    providerNoProvider = true;
                    providerProbe.configure();
                }
                if (!editMode && tourPreview) {
                    providerNoProvider = false;
                    providerExpanded = true;
                }
                assetProfile.resetEnrichers(editMode && editData ? (editData.enrichers ?? null) : null, editMode);
                if (editMode && enrichersOnOpen && !tourPreview) assetProfile.openEnrichers();
                assetProfile.resetProfile();
                initialSnapshot = buildFormSnapshot();
                // The description field shows «Adesso»'s description: the profile of today is read at once in edit mode
                if (editMode && editData) assetProfile.loadProfileCurrent();
            });
        } else {
            untrack(() => {
                providerProbe.cancelPending();
                // No work in the background (round 28): the answers in flight are dropped with the window
                assetProfile.recognition.cancel();
                assetProfile.autoAsk.cancel();
            });
        }
    });

    function populateFromEditData(data: AssetData) {
        displayName = data.display_name;
        currency = data.currency;
        assetType = data.asset_type ?? 'STOCK';
        iconUrl = data.icon_url ?? null;
        quoteBaseQuantity = data.quote_base_quantity && data.quote_base_quantity > 0 ? data.quote_base_quantity : 1;
        quoteBaseHint = null;
        active = data.active !== false;
        isBenchmark = data.is_benchmark === true;
        identifierRows = columnsToIdentifierRows(data);
        prefilledIdentifiers = new Set();
        // Provider
        providerCode = data.provider_code ?? '';
        providerIdentifier = data.provider_identifier ?? '';
        providerIdentifierType = data.provider_identifier_type ?? 'TICKER';
        providerParams = data.provider_params ?? null;
        providerUserUrl = data.provider_user_url ?? '';
        providerNoProvider = !data.provider_code;
        resetDraftReads(data.provider_url ?? null);
        providerLastFetchAt = data.provider_last_fetch_at ?? null;
        // #R3-4 — snapshot initial params to detect scheduled_investment changes at save.
        initialProviderParamsJson = providerParams ? JSON.stringify(providerParams) : '';
        // I-bis #2 — snapshot the other three provider fields too so
        // ``providerDirty`` can detect any user edit and gate the
        // "Save Without Testing?" modal accordingly.
        initialProviderCode = providerCode;
        initialProviderIdentifier = providerIdentifier;
        initialProviderIdentifierType = providerIdentifierType;
        moreInfoExpanded = identifierRows.length > 0;
        providerExpanded = !!data.provider_code;
        searchResultSelected = false;
        // Edit mode: the stored currency is a real prior value, not a blank default —
        // treat it as user-set so the provider probe flags a genuine mismatch.
        currencyUserSet = true;
        comparison.clear();
        conflictFields = new Map();
        formError = null;
        duplicateAssetName = null;
    }

    function resetForm() {
        displayName = '';
        currency = get(userSettings)?.base_currency ?? 'EUR';
        assetType = 'STOCK';
        blankCurrency = currency;
        blankAssetType = assetType;
        iconUrl = null;
        quoteBaseQuantity = 1;
        quoteBaseHint = null;
        active = true;
        isBenchmark = false;
        identifierRows = [];
        prefilledIdentifiers = new Set();
        providerCode = '';
        providerIdentifier = '';
        providerIdentifierType = 'TICKER';
        providerParams = null;
        providerUserUrl = '';
        providerNoProvider = false;
        providerLastFetchAt = null;
        resetDraftReads();
        moreInfoExpanded = false;
        providerExpanded = false;
        searchResultSelected = false;
        currencyUserSet = false;
        comparison.clear();
        conflictFields = new Map();
        formError = null;
        saving = false;
        duplicateAssetName = null;
    }

    /** Pre-populate create form with partial data (e.g. from BRIM import wizard). */
    function populateFromPrefill(data: Partial<AssetData>) {
        resetForm();
        displayName = data.display_name?.trim() || data.identifier_isin?.trim() || data.identifier_ticker?.trim() || '';
        if (data.currency) currency = data.currency;
        if (data.asset_type) assetType = data.asset_type;
        // A base the import gives stays; else the type's default (Z-32 d: 100 for a bond)
        quoteBaseQuantity = data.quote_base_quantity && data.quote_base_quantity > 0 ? data.quote_base_quantity : defaultQuoteBaseQuantity(assetType);
        // Build identifier rows from prefilled columns (handles OTHER as a JSON list)
        const rows = columnsToIdentifierRows(data as AssetData);
        if (rows.length > 0) {
            identifierRows = rows;
            // Remember which codes came from the documents: it is the only way to tell the user
            // later *where* a value came from when a provider proposes a different one.
            prefilledIdentifiers = new Set(rows.map((r) => r.value.trim().toUpperCase()).filter((v) => v !== ''));
            moreInfoExpanded = true;
        }
        naLog(`prefill from import → name="${data.display_name ?? ''}" type=${data.asset_type ?? '—'} currency=${data.currency ?? '—'} qbq=${data.quote_base_quantity ?? '—'} · suggested identifiers: ${identifiersSummary()}`);
    }

    // =========================================================================
    // Duplicate name detection (debounced)
    // =========================================================================

    $effect(() => {
        if (!open) return;
        const name = displayName.trim();
        if (name.length < 2) {
            duplicateAssetName = null;
            return;
        }
        const context = untrack(() => providerProbe.captureContext());
        let current = true;
        const timer = setTimeout(async () => {
            try {
                const items = await loadAssetCatalogue();
                if (!current || !open || !providerProbe.isContextCurrent(context) || displayName.trim() !== name) return;
                const match = items.find((a) => {
                    if (editMode && editData?.id === a.id) return false;
                    return a.display_name.toLowerCase() === name.toLowerCase();
                });
                duplicateAssetName = match ? match.display_name : null;
            } catch {
                if (current && open && providerProbe.isContextCurrent(context)) duplicateAssetName = null;
            }
        }, 400);
        return () => {
            current = false;
            clearTimeout(timer);
        };
    });

    // =========================================================================
    // Search result selection — auto-fill + auto-test
    // =========================================================================

    function handleSearchSelect(result: any) {
        // If edit mode and identifier differs → show confirm
        if (editMode && providerIdentifier && providerIdentifier !== result.identifier) {
            pendingSearchResult = result;
            showIdentifierChangeConfirm = true;
            return;
        }
        applySearchResult(result);
    }

    function applySearchResult(result: any) {
        identifierChoice.closeIdentifierPrimary();
        let question: IdentifierQuestion | null = null;
        // Auto-fill form
        displayName = result.display_name || displayName;
        if (result.asset_type) assetType = searchResultAssetType(result.asset_type);
        if (result.currency) currency = result.currency;
        // Z-32 (d): the quote base like the name — the provider's suggestion, else the type's default
        const quoteBase = proposeQuoteBase(result.quote_base_suggestion, assetType);
        quoteBaseQuantity = quoteBase.quantity;

        // Auto-fill identifier based on identifier_type
        const identifier = searchResultIdentifier(identifierRows, result.identifier_type, result.identifier, result.provider_code ? {code: result.provider_code, acceptedTypes: getAssetProviderAcceptedTypes(result.provider_code)} : null);
        if (identifier.kind === 'conflict') {
            // Two codes of the same type, both legitimate: don't pick for the user.
            // The provider link below is established regardless — the search did its job;
            // only the *identity* question is deferred to the chooser.
            identifierChoice.askIdentifierPrimary(identifier.type, identifier.incoming, identifier.current, result.provider_code);
            question = identifierQuestion(identifier.type, [identifier.incoming, identifier.current]);
        } else if (identifier.kind === 'rows') {
            identifierRows = identifier.rows;
        }

        // Auto-fill provider
        providerCode = result.provider_code;
        providerIdentifier = result.identifier;
        // OTHER is an asset column, not an assignment type: the provider's own (CoinGecko's COINGECKO_ID, P3). The search
        // loaded the provider list when it opened; were it still empty, ProviderAssignmentSection sets the only type a
        // provider accepts
        providerIdentifierType = searchResultAssignmentType(result.identifier_type, getAssetProviderAcceptedTypes(result.provider_code));
        providerNoProvider = false;
        // Carry over provider_params from search result (e.g. language, currency): the provider's own take priority,
        // the result's currency is the fallback.
        providerParams = searchResultProviderParams(result.provider_params, result.currency, getAssetProviderParamKeys(result.provider_code));
        resetDraftReads(result.provider_url ?? null);
        // After the reset, which clears the previous selection's questions: these are this one's.
        selectionQuestions = question ? [question] : [];
        // The new line's key: the hint and the remembered suggestion (R1) hold only for it.
        const lineKey = providerConfigurationKey(providerConfiguration());
        lineQuoteBaseSuggestion = quoteBase.kind === 'suggestion' ? {key: lineKey, suggestion: result.quote_base_suggestion} : null;
        quoteBaseHint = suggestionHint(quoteBase, result.provider_code, lineKey);

        // Expand sections
        moreInfoExpanded = true;
        providerExpanded = true;
        searchResultSelected = true;
        formError = null;

        // Auto-trigger test + metadata fetch (global ask provider). The read is the selection's:
        // its comparison waits for the chooser and never re-asks what the chooser asked.
        autoTriggerProbe();
        void comparison.fetchAndCompareMetadata('all', 'selection');

        // Wizard create context: if the selected result's provider name matches an existing
        // asset, offer to reuse it (and add the search keys) instead of creating a duplicate.
        void reuse.maybePromptReuse(result.display_name);

        naLog(`search result selected → name="${result.display_name ?? ''}" provider=${result.provider_code ?? '—'} ${(result.identifier_type ?? 'ID').toUpperCase()}=${result.identifier ?? '—'} type=${result.asset_type ?? '—'} currency=${result.currency ?? '—'}`);
        naLog(`identifiers now present: ${identifiersSummary()}`);
    }

    /**
     * Lightweight, text-only console trace for the new-asset (create) flow. Makes the decision
     * history inspectable in the browser console: detected suggestions, identifiers already present,
     * duplicate hits (who + which asset), reuse choices and the final created asset. No side effects,
     * no network. Routed through the shared ``$lib/debug`` helper, so — exactly like the ``[API]`` and
     * ``[Toast]`` traces — it is active only in dev (``vite dev``) or a debug build (``VITE_DEBUG=true`` /
     * ``./dev.py server --debug``) and is tree-shaken away in a normal production build. Silent in edit
     * mode (this is a create-flow aid only).
     */
    function naLog(msg: string) {
        if (editMode) return;
        debug.info('new-asset', msg);
    }

    /** Compact "TYPE=value" list of the current identifier rows (for console traces). */
    function identifiersSummary(): string {
        return identifierRows.map((r) => `${r.type}=${r.value}`).join(', ') || 'none';
    }

    async function autoTriggerProbe() {
        await providerProbe.run('auto');
    }

    // =========================================================================
    // Save
    // =========================================================================

    function handleSave() {
        if (tourPreview || !isValid || assetProfile.profileBlocked) return;
        // I-bis #2 — retest 1.3 follow-up: when the user changes the provider
        // dropdown, ``ProviderAssignmentSection.handleProviderChange`` clears
        // the identifier on purpose (different providers use different ID
        // formats). As a result ``hasProvider`` becomes ``false`` →
        // (a) the "Save Without Testing?" gate below would NOT fire, and
        // (b) ``saveEdit``'s provider step would silently skip both the
        //     remove and the assign branch, so the provider change would
        //     be thrown away without any feedback.
        // Surface an explicit form error so the user completes the provider
        // block (or ticks "No provider") before saving.
        if (editMode && providerDirty && !providerNoProvider && providerCode !== '' && !hasProvider) {
            formError = $t('assets.modal.providerIncomplete');
            scrollToFormError();
            return;
        }
        // I-bis #2 — only gate on the "Save Without Testing?" modal when
        // the provider block has actually been touched. Before, the modal
        // fired on every save with a configured provider, even if the
        // user only edited non-provider metadata (name, description,
        // classification…).
        if (hasProvider && providerDirty && providerTestStatus !== 'passed') {
            saveConfirmContext = providerProbe.captureContext();
            showSaveWithoutTestConfirm = true;
            return;
        }
        doSave();
    }

    function confirmSaveWithoutTest() {
        if (!saveConfirmContext || !providerProbe.isContextCurrent(saveConfirmContext)) {
            showSaveWithoutTestConfirm = false;
            handleSave();
            return;
        }
        void doSave();
    }

    async function doSave() {
        saving = true;
        providerProbe.cancelPending();
        formError = null;
        showSaveWithoutTestConfirm = false;
        saveConfirmContext = null;

        // I-bis #22 (Batch 4.d-part2) — route the orchestrator through
        // ``trySave`` for uniform error extraction. Two custom
        // semantics are preserved:
        //   (a) **currency change** (N68): never refused. ``saveEdit`` asks the server's dry run first and,
        //       when the change would delete something, opens ``AssetCurrencyChangeModal`` and returns without
        //       throwing; if the dry run itself fails, the error lands in the inline banner like any other.
        //   (b) **409 duplicate-name** (create path) still maps to the
        //       dedicated ``duplicateName`` i18n key via the ``onError``
        //       hook below.
        // ``toast: false`` because the error is rendered inline via the
        // ``data-form-error`` banner (the existing UX).
        const result = await trySave(() => (editMode && editData?.id ? saveEdit(editData.id) : saveCreate()), {
            toast: false,
            fallback: $t('assets.modal.saveFailed'),
            onError: (err: any) => {
                if (err?.response?.status === 409) {
                    formError = $t('assets.modal.duplicateName');
                    return true;
                }
                return false;
            },
        });

        if (result.status === 'error' && !formError) {
            formError = result.message;
        }
        if (result.status === 'error') {
            // Scroll error into view (same behavior as the previous try/catch)
            scrollToFormError();
        }
        saving = false;
    }

    /** The form's values, as the save requests are built from them (./assetPayload.ts). */
    function formFields(): AssetFormFields {
        const profileChanges = withoutFillsOutside($state.snapshot(assetProfile.profilePending) as PendingChanges, assetProfile.enrichersConfig);
        return {
            displayName,
            currency,
            assetType,
            iconUrl,
            quoteBaseQuantity,
            active,
            isBenchmark,
            userUrl: providerUserUrl,
            identifierRows,
            enrichers: $state.snapshot(assetProfile.enrichersConfig),
            profile: profilePatch(profileChanges),
            profileSince: profileSince(profileChanges),
        };
    }

    /** The provider the save assigns to the asset. */
    function providerAssignment(): ProviderAssignment {
        return {code: providerCode, identifier: providerIdentifier, identifierType: providerIdentifierType, params: providerParams};
    }

    async function saveCreate() {
        // Step 1: Create asset
        const createItem = buildCreateItem(formFields());
        const createPayload = [createItem];

        const createResp = (await zodiosApi.create_assets_bulk_api_v1_assets_post(createPayload as any)) as any;
        const result = createResp?.results?.[0];
        if (!result?.success) {
            throw new Error(result?.message || 'Failed to create asset');
        }
        const assetId = result.asset_id;
        // Created: what «Riconosci» and the automatic «Chiedi» still have in flight is dropped (round 28)
        assetProfile.recognition.cancel();
        assetProfile.autoAsk.cancel();
        invalidateAssetProfile(assetId);
        naLog(`created asset #${assetId} "${displayName.trim()}" type=${assetType} currency=${currency} qbq=${createItem.quote_base_quantity} · identifiers: ${identifiersSummary()} · provider=${hasProvider ? providerCode : 'none'}`);

        // Upsert the new asset into the shared cache so other pages
        // (transactions cell, AssetCard, AssetTable, …) reflect the entry
        // immediately. The BE response only carries `asset_id`; we merge the
        // fields the FE just submitted (no extra round-trip).
        // The asset's own fields only: its enrichers and its profile are not the shared asset cache's
        const {enrichers: _enrichers, profile: _profile, ...cachedCreate} = createItem as Record<string, unknown>;
        mergeAssets([{id: assetId, ...cachedCreate}]);

        // Step 2: Assign provider (separate try/catch — asset already created)
        // Skip assignment for scheduled_investment if no schedule is configured yet
        const skipProviderAssignment = providerCode === 'scheduled_investment' && (!providerParams || !providerParams.schedule?.length);
        if (hasProvider && !skipProviderAssignment) {
            try {
                const assignPayload = [buildProviderAssignItem(assetId, providerAssignment())];
                await zodiosApi.assign_providers_bulk_api_v1_assets_provider_post(assignPayload as any);
            } catch (assignErr: any) {
                console.error('Provider assignment failed after asset creation:', assignErr);
                toasts.warning($t('assets.modal.createSuccessProviderFailed', {values: {name: displayName}}));
                open = false;
                oncreated?.(assetId, {syncing: false, enrichersSaved: savesEnrichers(createItem)});
                return;
            }
        }

        // Success UX first — close the modal and notify immediately. The historical price
        // sync below is fired in the BACKGROUND so the ~2s network round-trip no longer
        // blocks the modal close (the user reported the save felt too slow on localhost).
        const createdLabel = linkCreatedAsset ? entityDetailLinkHtml({kind: 'asset', id: assetId}, displayName) : escapeHtml(displayName);
        toasts.success($t('assets.modal.createSuccess', {values: {name: createdLabel}}));
        open = false;
        const syncing = hasProvider && !skipProviderAssignment;
        oncreated?.(assetId, {syncing, enrichersSaved: savesEnrichers(createItem)});

        // The one price sync of a new asset with a provider (O-20): fire-and-forget, so the modal
        // closes at once, and reported through `onsynced`, so the caller can show it and reload —
        // the Assets page used to start a second sync of its own. Parametric providers (e.g.
        // scheduled_investment) need it too: assigning one stores no price, the sync generates
        // the series. Errors are non-blocking (the chart stays empty until the next sync).
        //
        // `start: 'resume'` is the backend sentinel for "the day after the last price I already
        // have, or the provider's full history if I have none". A just-created asset has none,
        // so this is a full-history fetch — expressed as the same rule every other auto-sync
        // uses, instead of a hardcoded date that silently truncates whatever precedes it.
        if (syncing) {
            const end = todayIso();
            void zodiosApi.sync_prices_bulk_api_v1_assets_prices_sync_post([{asset_id: assetId, date_range: {start: 'resume', end}}]).then(
                (response) => onsynced?.(assetId, ((response as any)?.results?.[0] ?? null) as AssetCreateSyncResult | null),
                // Only the request's failure: an error of the caller's handler must not report the sync a second time.
                (syncErr) => {
                    console.warn('Post-create full-history sync failed (non-blocking):', syncErr);
                    onsynced?.(assetId, null);
                },
            );
        }
    }

    async function saveEdit(assetId: number) {
        // X5-1 — a change of provider, of its parameters, or its removal is first measured by the server (a dry run that
        // writes nothing): when it would delete something, the user is told how much and confirms; when it would delete
        // nothing, or the measure fails, the save goes on and the server judges the real call. Confirming re-enters here
        // with `pendingSaveAssetId` set, which skips the question.
        await ensureAssetProvidersCached();
        if (!pendingSaveAssetId) {
            const paramsChanged = !!initialProviderParamsJson && JSON.stringify(providerParams ?? null) !== initialProviderParamsJson;
            let impact: ProviderImpact | null = null;
            if (providerNoProvider && initialProviderCode) {
                impact = await loadProviderImpact(assetId, {action: 'remove'});
            } else if (!providerNoProvider && hasProvider && initialProviderCode && (providerCode !== initialProviderCode || paramsChanged)) {
                impact = await loadProviderImpact(assetId, {action: 'assign', item: buildProviderAssignItem(assetId, providerAssignment())});
            }
            if (impact) {
                pendingSaveAssetId = assetId;
                providerImpactDialog = {
                    impact,
                    from: getAssetProviderName(initialProviderCode) || initialProviderCode,
                    to: getAssetProviderName(providerCode) || providerCode,
                };
                return; // wait for the confirmation; the dialog re-invokes saveEdit()
            }
        }

        // Step 1: Patch asset (the profile's changes ride along as `profile`)
        const patchItem = buildPatchItem(assetId, formFields(), assetProfile.initialEnrichers);
        const patchPayload = [patchItem];

        // N68 — a currency change is never refused, but the PATCH that makes it deletes, in the same call, the asset's prices and
        // its events that are not SPLITs, and disconnects the transactions linked to them (the SPLITs stay). So the server's
        // dry run comes first: when something would go, the user is told how much and confirms (the modal sends the PATCH);
        // when nothing would, the PATCH goes on its own. The dry run is a gate: when it fails the save fails, nothing is sent.
        const storedCurrency = editData?.currency;
        if (storedCurrency && currency !== storedCurrency) {
            const impact = await loadCurrencyChangeImpact(assetId, storedCurrency, currency);
            if (hasSomethingToLose(impact)) {
                currencyChangeImpact = impact;
                currencyChangePatchPayload = patchItem;
                currencyChangeProviderAssigned = hasProvider && !providerNoProvider;
                currencyChangeModalOpen = true;
                return; // abort save — the modal sends the PATCH on confirm, or the user cancels
            }
        }

        // Lane 65: the PATCH is all or nothing and answers 200 either way. Not `committed` → nothing was saved: the sentence of
        // the first issue (the INDEX block, a name another asset has, …) lands in the inline banner, in the interface language.
        assertPatchCommitted(await zodiosApi.patch_assets_bulk_api_v1_assets_patch(patchPayload as any), $t, $t('assets.modal.saveFailed'));

        // PATCH succeeded — sync the patched fields into the shared cache so
        // every consumer (transactions cell, AssetCard, AssetTable, …) sees
        // the new icon/name/etc. without a manual reload. The BE response
        // only carries the per-item results; we merge the fields
        // the FE just submitted.
        const {enrichers: _enrichers, profile: _profile, ...cachedPatch} = patchItem as unknown as Record<string, unknown>;
        mergeAssets([{id: assetId, ...cachedPatch}]);
        // The profile may have changed (its row, the enrichers' read): the pages read it again
        invalidateAssetProfile(assetId);

        // Step 2: Handle provider change
        if (providerNoProvider) {
            // Remove provider
            try {
                await zodiosApi.remove_providers_bulk_api_v1_assets_provider_delete(undefined, {
                    queries: {asset_ids: [assetId]},
                });
            } catch (removeErr: unknown) {
                // X-R62: a removal refused because transactions are linked to the events the provider generated (or to
                // one linked meanwhile) is said here, inline and in the user's language, as X-R49's refusal below; the
                // modal stays open on the draft, whose 409 would otherwise read «duplicate name». Any other error goes on.
                const refusal = wipeRefusalMessage(removeErr, $t, (iso) => formatDay(iso));
                if (refusal === null) throw removeErr;
                formError = refusal;
                pendingSaveAssetId = null;
                scrollToFormError();
                return;
            }
        } else if (hasProvider) {
            const assignPayload = [buildProviderAssignItem(assetId, providerAssignment())];
            try {
                await zodiosApi.assign_providers_bulk_api_v1_assets_provider_post(assignPayload as any);
            } catch (assignErr: unknown) {
                // X-R49: a change refused because a split the provider generated has adjustments without a purchase cost
                // is said here, inline and in the user's language, and the modal stays open (every way in: the regenerate
                // and switch-away confirms, and the plain save, whose 409 would read «duplicate name»). Any other error goes on.
                const refusal = wipeRefusalMessage(assignErr, $t, (iso) => formatDay(iso));
                if (refusal === null) throw assignErr;
                formError = refusal;
                pendingSaveAssetId = null;
                scrollToFormError();
                return;
            }
        }

        // #R3-4 — after a confirmed scheduled_investment regenerate, trigger an
        // immediate sync so the prices are regenerated with the new params and
        // the chart refreshes on close.
        //
        // #R6-5 (2026-04-24, retest Batch 4) — extended to cover non-parametric
        // provider changes too. Scenario 1.3: user changes provider Yahoo →
        // JustETF with a valid identifier. Without this auto-sync, the page
        // reloads after save but the chart keeps showing the OLD prices (from
        // Yahoo) because nothing regenerated the series. The user perceived
        // this as "no reload happened" and had to F5 manually. Now, any
        // change to ``providerCode``, ``providerIdentifier`` or
        // ``providerIdentifierType`` triggers an opportunistic sync so the
        // new provider fetches fresh data on close. ``providerDirty`` already
        // covers all four fields including ``providerParams``.
        const didRegenerate = pendingSaveAssetId === assetId;
        pendingSaveAssetId = null;
        const providerChanged = providerDirty && !providerNoProvider && hasProvider;
        const shouldAutoSync = (didRegenerate && isParametricProvider(providerCode)) || providerChanged;
        if (shouldAutoSync && !providerNoProvider) {
            try {
                const end = todayIso();
                // One rule for both cases: resume from the day after the last price we already
                // have, and fall back to the provider's full history when there is none.
                //
                // It covers the parametric regenerate without a special case, because the backend
                // wipes every price row before this runs (services/assets/provider_management.py: "params changed … wiped
                // N price row(s)") — nothing left to resume from, so 'resume' resolves to 'min' by
                // itself. A provider change wipes nothing, so the old series stays and the new
                // provider only fills the gap.
                await zodiosApi.sync_prices_bulk_api_v1_assets_prices_sync_post([{asset_id: assetId, date_range: {start: 'resume', end}}]);
            } catch (syncErr) {
                console.warn('Post-save auto-sync failed (non-blocking):', syncErr);
                // Non-blocking: the user can manually re-sync if needed.
            }
        }

        toasts.success($t('assets.modal.saveSuccess', {values: {name: displayName}}));
        open = false;
        onupdated?.({assetId, enrichersSaved: savesEnrichers(patchItem)});
    }

    /**
     * Currency-change wipe-confirm flow: triggered when the user accepts the
     * destructive currency change. Sync the patched fields into the shared
     * cache, then evict so any consumer refetches fresh data on next access.
     */
    function handleCurrencyChangeConfirmed(): void {
        const payload = currencyChangePatchPayload;
        const id = payload && typeof payload.asset_id === 'number' ? payload.asset_id : editData?.id;
        if (payload && typeof payload.asset_id === 'number') {
            mergeAssets([{id: payload.asset_id, ...payload}]);
            invalidateAfterMutation(payload.asset_id);
        }
        open = false;
        if (typeof id === 'number') onupdated?.({assetId: id, enrichersSaved: savesEnrichers(payload)});
    }

    // =========================================================================
    // Close
    // =========================================================================

    function handleClose() {
        if (saving) return;
        if (tourPreview) {
            doClose();
            return;
        }
        if (isDirty) {
            showDiscardConfirm = true;
            return;
        }
        doClose();
    }

    function doClose() {
        showDiscardConfirm = false;
        providerProbe.cancelPending();
        open = false;
        onclose?.();
    }
</script>

<ModalBase {open} maxWidth="4xl" allowOverflow={true} onRequestClose={handleClose} {zIndex} testId="asset-modal">
    <!-- Header -->
    <div class="flex items-center justify-between px-6 py-4 border-b border-lf-subtle">
        <h2 class="text-lg font-semibold text-lf-primary">{title}</h2>
        <CloseButton disabled={saving} onclick={handleClose} data-testid="asset-modal-close" />
    </div>

    <!-- Body. The scroll box is this div, not the fieldset: when flex shrinks a fieldset that scrolls,
         Chromium keeps painting its content down to the max height — under the footer, which it shows
         through on a phone. -->
    <div class="min-h-0 max-h-[70vh] overflow-y-auto">
        <fieldset disabled={saving} class="min-w-0 px-6 py-4 space-y-5" data-testid="asset-modal-form" aria-busy={saving || askingProvider} data-busy={saving || askingProvider} data-snapshot-ready={initialSnapshot !== '' ? 'true' : 'false'} data-dirty={isDirty ? 'true' : 'false'}>
            <!-- Import advisory notices (wizard create context): amber banners grouped by kind. -->
            {#if !editMode && groupedNotices.length > 0}
                <AssetModalImportNotices groups={groupedNotices} />
            {/if}
            <!-- Search Online -->
            <div use:guideAnchor={'asset.search'} data-testid="asset-tour-search">
                {#if !editMode && initialSearchBadges.length > 0}
                    <!-- All three (title, badges, input) in one space-y-1.5 wrapper → uniform 6px gaps -->
                    <div class="space-y-1.5">
                        <div class="flex items-center gap-2 text-xs font-semibold text-lf-muted uppercase tracking-wider">
                            <Search size={12} />
                            <span>{$t('assets.modal.searchOnline')}</span>
                        </div>
                        <div class="flex flex-wrap items-center gap-1.5">
                            <span class="flex items-center gap-1 text-xs text-lf-muted shrink-0">
                                <Search size={11} class="opacity-60" />
                                {$t('assets.modal.searchSuggestions')}:
                            </span>
                            {#each initialSearchBadges as badge, i}
                                {@const color = getIndexColor(i, 200)}
                                <!-- The suggestion's colour belongs to the data: a swatch beside the word, the button keeps its look (rule 13) -->
                                {#snippet swatch()}
                                    <span class="inline-block h-2.5 w-2.5 shrink-0 rounded-full" style="background-color:{color.vivid}" aria-hidden="true"></span>
                                {/snippet}
                                <Button label={badge.label} size="xs" pill leading={swatch} data-testid="asset-modal-search-badge-{i}" onclick={() => (activeSearchQuery = badge.value)} />
                            {/each}
                        </div>
                        {#key activeSearchQuery}
                            <AssetSearchAutocomplete onselect={handleSearchSelect} initialQuery={activeSearchQuery} hideTitle={true} hints={searchHints} reportContext={searchReportContext} />
                        {/key}
                    </div>
                {:else}
                    {#key activeSearchQuery}
                        <AssetSearchAutocomplete onselect={handleSearchSelect} initialQuery={editMode ? '' : activeSearchQuery} hints={searchHints} reportContext={searchReportContext} />
                    {/key}
                {/if}
            </div>

            <AssetModalDetails
                bind:displayName
                bind:assetType
                bind:quoteBaseQuantity
                quoteBaseSuggestion={visibleQuoteBaseHint}
                bind:providerUserUrl
                description={assetProfile.descriptionValue}
                {currency}
                {iconUrl}
                {hasProvider}
                {askingProvider}
                {duplicateAssetName}
                {quoteBaseQuantityInvalid}
                {quoteBaseQuantityError}
                onmanualedit={markManualField}
                onaskprovider={comparison.handleAskProvider}
                onpickicon={() => (showImagePicker = true)}
                oncurrencychange={(v) => {
                    currency = v;
                    currencyUserSet = true;
                    markManualField('currency');
                }}
                ondescriptioninput={(text) => (assetProfile.profilePending = withDescription(assetProfile.profilePending, assetProfile.profileCurrent, text))}
                enricherCount={Object.keys(assetProfile.enrichersConfig).length}
                enrichersBanner={assetProfile.enrichersBanner}
                onenrichers={tourPreview ? undefined : assetProfile.openEnrichers}
            />

            <!-- The profile's data (plan 68, E8b2), right under the description (87, A1): a window over this one; what it keeps leaves with the save -->
            <AssetModalProfileRow summary={assetProfile.profileSummary} onopen={assetProfile.openProfile} disabled={tourPreview} />

            <!-- More Info (collapsible — Identifiers) -->
            <div class="border border-lf-subtle rounded-lg" use:guideAnchor={'asset.provider'} data-testid="asset-tour-provider">
                <!-- svelte-ignore a11y_no_static_element_interactions -->
                <div
                    class="w-full flex items-center justify-between px-4 py-2.5 text-sm font-medium text-lf-secondary bg-lf-panel hover:bg-lf-neutral transition-colors cursor-pointer select-none"
                    role="button"
                    tabindex="0"
                    data-testid="asset-modal-more-info"
                    data-expanded={moreInfoExpanded}
                    onclick={() => {
                        moreInfoExpanded = !moreInfoExpanded;
                    }}
                    onkeydown={(e) => {
                        if (e.key === 'Enter' || e.key === ' ') {
                            e.preventDefault();
                            moreInfoExpanded = !moreInfoExpanded;
                        }
                    }}
                >
                    <div class="flex items-center gap-2">
                        {#if moreInfoExpanded}
                            <ChevronDown size={16} />
                        {:else}
                            <ChevronRight size={16} />
                        {/if}
                        <span>{$t('assets.modal.moreInfo')}</span>
                    </div>
                </div>

                {#if moreInfoExpanded}
                    <div class="px-4 py-3 space-y-4 border-t border-lf-subtle">
                        <AssetModalIdentifiers bind:rows={identifierRows} {hasProvider} {askingProvider} onmanualedit={markManualField} onaskprovider={() => comparison.handleAskProviderSection('identifiers')} onbulkdelete={handleIdentifierBulkDelete} />
                    </div>
                {/if}
            </div>

            <AssetModalProvider
                bind:expanded={providerExpanded}
                bind:noProvider={providerNoProvider}
                bind:providerCode
                savedProviderCode={editMode ? initialProviderCode : ''}
                lastFetchAt={editMode ? providerLastFetchAt : null}
                bind:identifier={providerIdentifier}
                bind:identifierType={providerIdentifierType}
                bind:providerParams
                {providerUrl}
                probeState={providerProbe}
                testStatus={providerTestStatus}
                {saving}
                onreconcile={reconcileProviderContext}
            />

            <!-- Auto-assign info banner -->
            {#if searchResultSelected && hasProvider && !editMode}
                <InfoBanner variant="info">
                    <span>{$t('assets.modal.autoAssignInfo', {values: {provider: providerCode}})}</span>
                </InfoBanner>
            {/if}

            <!-- Error -->
            {#if formError}
                <div data-form-error data-testid="asset-modal-form-error" class="text-sm text-lf-danger-on-soft bg-lf-danger-soft px-4 py-2 rounded-lg">
                    {formError}
                </div>
            {/if}
        </fieldset>
    </div>

    <AssetModalFooter bind:active bind:isBenchmark {saving} isValid={isValid && !assetProfile.profileBlocked} {tourPreview} {editMode} oncancel={handleClose} onsave={handleSave} />
</ModalBase>

<!-- Confirmation: Save without test -->
<ConfirmModal
    open={showSaveWithoutTestConfirm}
    title={$t('assets.confirm.saveWithoutTest')}
    message={$t('assets.confirm.saveWithoutTestMessage')}
    confirmText={$t('assets.confirm.saveAnyway')}
    warning={true}
    onConfirm={confirmSaveWithoutTest}
    onCancel={() => {
        showSaveWithoutTestConfirm = false;
        saveConfirmContext = null;
    }}
    zIndex={zIndex + 20}
/>

<AssetModalSelectionPrompts
    {zIndex}
    assetName={displayName}
    choiceOpen={identifierChoice.identifierChoiceOpen}
    choiceType={identifierChoice.identifierChoiceType}
    choiceOptions={identifierChoice.identifierChoiceOptions}
    bind:choicePrimary={identifierChoice.identifierChoicePrimary}
    choiceProvider={identifierChoice.identifierChoiceProvider}
    bind:choiceDiscardOpen={identifierChoice.identifierChoiceDiscardOpen}
    onchoicerequestclose={identifierChoice.requestCloseIdentifierPrimary}
    onchoiceconfirm={identifierChoice.confirmIdentifierPrimary}
    onchoicediscard={identifierChoice.closeIdentifierPrimary}
    identifierChangeOpen={showIdentifierChangeConfirm}
    onidentifierchangeconfirm={() => {
        showIdentifierChangeConfirm = false;
        if (pendingSearchResult) applySearchResult(pendingSearchResult);
        pendingSearchResult = null;
    }}
    onidentifierchangecancel={() => {
        showIdentifierChangeConfirm = false;
        pendingSearchResult = null;
    }}
    reuseOpen={reuse.reuseModalOpen}
    {reuseAllowKeyMerge}
    reuseExistingName={reuse.reuseExistingName}
    onreuse={reuse.reuseExisting}
    onreusedismiss={reuse.dismissReuse}
/>

<!-- Confirmation: Discard unsaved changes -->
<ConfirmModal
    open={showDiscardConfirm}
    title={$t('common.discardChanges')}
    message={$t('common.discardChangesMessage')}
    confirmText={$t('common.discardAndClose')}
    cancelText={$t('common.continueEditing')}
    warning={true}
    testId="asset-modal-discard-confirm"
    onConfirm={() => doClose()}
    onCancel={() => {
        showDiscardConfirm = false;
    }}
    zIndex={zIndex + 20}
/>

<!-- X5-1 — Confirmation: a provider change that deletes prices or provider events, with the server's own count -->
<ConfirmModal
    open={providerImpactDialog !== null}
    title={providerImpactDialog ? $t(IMPACT_DIALOG[providerImpactDialog.impact.kind].title) : ''}
    message={providerImpactDialog
        ? $t(IMPACT_DIALOG[providerImpactDialog.impact.kind].message, {
              values: {...impactValues(providerImpactDialog.impact, $t, $currentLanguage), from: providerImpactDialog.from, to: providerImpactDialog.to},
          })
        : ''}
    confirmText={providerImpactDialog ? $t(IMPACT_DIALOG[providerImpactDialog.impact.kind].confirm) : ''}
    cancelText={$t('common.cancel')}
    danger={true}
    testId={providerImpactDialog ? IMPACT_DIALOG[providerImpactDialog.impact.kind].testId : 'asset-provider-impact-confirm'}
    onConfirm={() => {
        providerImpactDialog = null;
        const aid = pendingSaveAssetId;
        // pendingSaveAssetId stays non-null so the guard in saveEdit() skips the question on the second pass and
        // proceeds to PATCH + assign/remove + sync.
        if (aid !== null) {
            saveEdit(aid).catch((err) => {
                console.error('saveEdit after the provider-impact confirmation failed:', err);
                toasts.error($t('common.errorOccurred'));
                pendingSaveAssetId = null;
            });
        }
    }}
    onCancel={() => {
        providerImpactDialog = null;
        pendingSaveAssetId = null;
    }}
    zIndex={zIndex + 20}
/>

<!-- Provider Comparison Modal -->
<!-- The enrichers' window over the asset window (plan 68, E8a): it hands the list back, saved with the asset -->
<!-- The profile window over the asset window (plan 68, E8b2): «Tieni le modifiche» hands the changes back here -->
{#if assetProfile.profileModalOpen}
    <ProfileEditModal
        bind:open={assetProfile.profileModalOpen}
        assetName={displayName}
        mode="keep"
        {assetType}
        assetId={editMode ? (editData?.id ?? null) : null}
        askTarget={editMode ? null : {asset_type: assetType, enrichers: assetProfile.enrichersConfig}}
        catalogue={assetProfile.profileVoices}
        current={assetProfile.profileCurrent}
        pending={assetProfile.profilePending}
        sourceNames={assetProfile.enricherNames}
        zIndex={zIndex + 30}
        onkeep={(pending) => {
            assetProfile.profilePending = pending;
            assetProfile.profileModalOpen = false;
        }}
        oncancel={() => (assetProfile.profileModalOpen = false)}
    />
{/if}

{#if assetProfile.enrichersModalOpen}
    <AssetEnrichersModal
        bind:open={assetProfile.enrichersModalOpen}
        asset={{name: displayName, assetType, identifiers: assetProfile.formIdentifiers}}
        config={assetProfile.enrichersConfig}
        readState={assetProfile.enrichersReadState}
        catalogue={assetProfile.enricherCatalogue}
        profileCatalogue={assetProfile.profileTopics}
        recognitions={assetProfile.recognition.recognitions}
        searching={assetProfile.enrichersSearching}
        proposal={assetProfile.recognition.proposal}
        adopt={editMode ? Object.keys(assetProfile.enrichersConfig).length === 0 : !assetProfile.enrichersChosen}
        line={assetProfile.enrichersLine}
        price={assetProfile.priceSeed ? {name: getAssetProviderName(assetProfile.priceSeed.code), identifier: assetProfile.priceSeed.identifier} : null}
        trustedTickers={assetProfile.recognition.trustedTickers}
        zIndex={zIndex + 30}
        onapply={(config, extras) => {
            assetProfile.enrichersConfig = config;
            assetProfile.enrichersChosen = true;
            assetProfile.enrichersModalOpen = false;
            // R7: what the search found goes to the asset's empty columns only, as suggested rows saved with the asset
            for (const [type, value] of Object.entries(extras?.identifiers ?? {})) {
                if (!identifierValue(identifierRows, type).trim()) identifierRows = withIdentifier(identifierRows, type, value);
            }
        }}
        oncancel={() => (assetProfile.enrichersModalOpen = false)}
    />
{/if}

<ProviderComparisonModal
    bind:open={comparison.showComparisonModal}
    differences={comparison.comparisonDifferences}
    assetName={displayName}
    zIndex={zIndex + 20}
    onapply={comparison.handleComparisonApply}
    oncancel={() => {
        comparison.showComparisonModal = false;
    }}
/>

<!-- I.6 + R3-3 Policy D + N68 — confirm modal of a currency change that deletes market data. Opened by the dry run of saveEdit. -->
<AssetCurrencyChangeModal
    bind:open={currencyChangeModalOpen}
    impact={currencyChangeImpact}
    patchPayload={currencyChangePatchPayload}
    providerAssigned={currencyChangeProviderAssigned}
    zIndex={zIndex + 20}
    onconfirmed={() => {
        // The flow completed: the child modal already emitted the final
        // `currencyChange.done` toast. I-bis #12 — suppress the generic
        // "updated successfully" toast here to avoid duplicate notifications.
        // Cache eviction + merge handled by `handleCurrencyChangeConfirmed`.
        handleCurrencyChangeConfirmed();
    }}
    oncanceled={() => {
        currencyChangeImpact = null;
        currencyChangePatchPayload = null;
    }}
/>

<!-- Image Picker for asset icon -->
<ImagePickerWrapper open={showImagePicker} preset="asset-icon" title={$t('uploads.selectIcon')} initialUrl={iconUrl ?? ''} circularPreview={false} filterImages={true} onchange={handleImagePickerChange} oncancel={() => (showImagePicker = false)} zIndex={zIndex + 20} />

<!-- Confirmation: Bulk delete identifiers -->
<ConfirmModal
    open={showIdentifierDeleteConfirm}
    title={$t('assets.identifiers.deleteSelected')}
    message={$t('assets.identifiers.deleteConfirmMessage', {values: {n: pendingIdentifierDeleteIds.length}})}
    confirmText={$t('common.delete')}
    warning={true}
    onConfirm={confirmIdentifierBulkDelete}
    onCancel={() => {
        showIdentifierDeleteConfirm = false;
        pendingIdentifierDeleteIds = [];
    }}
    zIndex={zIndex + 20}
/>
