<!--
  TransactionFormModal.svelte — Single-row CRUD modal for transactions.

  Modes:
  - 'create'   → blank form, POST /transactions/commit with 1 item in creates
  - 'edit'     → pre-filled from items[0] (id immutable, type/broker locked),
                   POST /transactions/commit with 1 TXUpdateItem in updates
  - 'view'     → readonly display (Save button hidden)

  With commitOnSave=false, Apply only emits the local draft to BulkModal;
  the parent owns batch validation and commit.

  Field gating per type comes from `transactionTypeStore.ts` (UI hint only —
  authoritative validation is server-side via POST /transactions/validate).

  Sections:
   • Required: type, broker, date, asset (gated), quantity, cash
   • Optional (collapsible): tags, description, asset_event_id,
     cost_basis_override, link_uuid (RO), pair-partner chip
   • Read-only footer (edit/view): id, created_at, updated_at

  Dual-form mode (R6-B.1–B.3):
   • When pairLayout !== null, shows a dual-transaction form
   • FX: shared date+broker, two CompactCashCells (Da/A)
   • Transfer Asset: shared date+asset+qty, two broker selects (Da/A)
   • Transfer Cash: shared date+cash, two broker selects (Da/A)

  Validate scheduler: 1 row → always under threshold → debounce + idle ON.
  On commit rolled_back=true → banner persistent, modal stays open.

  Pattern: Svelte 5 runes, ModalBase shell, savewithretry for HTTP errors,
  data-testid everywhere.
-->
<script lang="ts">
    import {onDestroy, untrack} from 'svelte';
    import {_ as t, locale} from '$lib/i18n';
    import {currentLanguage} from '$lib/stores/app/language';
    import {getBrokerIconHtmlById} from '$lib/utils/broker/brokerHelpers';

    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import ConfirmModal from '$lib/components/ui/modals/ConfirmModal.svelte';
    import WacPreviewSection from '../wac/WacPreviewSection.svelte';

    import {assetStoreVersion, getAssetInfo, getAllAssets} from '$lib/stores/reference/assetStore';
    import {toasts} from '$lib/stores/app/toastStore.svelte';
    import {getEditableBrokers, brokerStoreVersion, type BrokerInfo} from '$lib/stores/reference/brokerStore';
    import {createBrokerListRead} from '$lib/features/brokers/brokerListRead.svelte';
    import BrokerListNotice from '$lib/features/brokers/BrokerListNotice.svelte';
    import {eventAfterAssetChange} from '../assetEventLink';
    import {type TransactionTypeCode, type PairFormLayout, getTypeRule, getPairFormLayout, isDraftReadyForValidation, isTypesLoaded, getSwapGroup, typesVersion} from '$lib/features/transactions/transactionTypeStore';
    import {type ResolverContext} from '$lib/features/transactions/resolveValidationMessage';
    import {draftFromTx, emptyDraftFor, emptyDualTo} from './txFormDraft';
    import {preFloorDates} from '$lib/features/transactions/preFloorDate';
    import {createTradeEntry} from './txFormTradeEntry.svelte';
    import {createTxFormLinks} from './txFormLinks.svelte';
    import {createTxFormHydrate} from './txFormHydrate';
    import {createTxFormValidate} from './txFormValidate.svelte';
    import TxFormHeader from './TxFormHeader.svelte';
    import TxFormFooter from './TxFormFooter.svelte';
    import {createStateContext} from '$lib/utils/core/stateContext';
    import {fetchRewardValue, sameRewardValue, type RewardValueSuggestion} from '$lib/features/transactions/form/rewardValue';
    import {computeTxFormChecks, type TxFormCell, type TxFormCheckKind} from '$lib/features/transactions/form/txFormChecks';
    import {signLabel, signHintKey} from '$lib/features/transactions/form/txFormFields';
    import {isBulkBalanceIssue} from '$lib/features/transactions/bulk/bulkDisplay';
    import {exactDecimalSign} from '$lib/features/transactions/txPayloadHelpers';
    import {lookupFxRate, type FxDataPoint} from '$lib/features/fx/fxStoreRegistry';
    import type {TXReadItem} from '../types';
    import {type FormModalItems, isInaccessible} from '../resolveFormItems';
    import {guideAnchors} from '$lib/features/onboarding/guideAnchors.svelte';
    import {onboardingGuide} from '$lib/features/onboarding/onboardingGuide.svelte';
    import type {DualDraftTo, FormDraft, TxFormWacResult, ValidationIssue} from './txFormTypes';
    import TxFormBanners from './TxFormBanners.svelte';
    import TxFormPairSection from './TxFormPairSection.svelte';
    import TxFormSingleSection from './TxFormSingleSection.svelte';
    import TxFormOptionalSection from './TxFormOptionalSection.svelte';
    import TxFormChargesSection from './TxFormChargesSection.svelte';
    import TxFormParentSection from './TxFormParentSection.svelte';
    import {bulkRowOf, chargeCashDirection, type BulkSavedGroup} from './txCharges';
    import TxFormLinkDialogs from './TxFormLinkDialogs.svelte';
    import TxFormSideModals from './TxFormSideModals.svelte';

    // =========================================================================
    // Types
    // =========================================================================

    type Mode = 'create' | 'edit' | 'view';

    interface Props {
        open: boolean;
        mode: Mode;
        /** Unified items input: [main] | [main, partner] | [main, InaccessiblePartner] | null.
         *  Replaces the old `initialRow` + `injectedPartnerRow` pair.
         *  Built by resolveFormItemsForView / resolveFormItemsFromOps. */
        items?: FormModalItems | null;
        /** When opened from the wizard: pre-select this broker. */
        forcedBroker?: number | null;
        /** Soft default (unlike forcedBroker, does NOT lock the field) — e.g. when
         *  opened from a broker-scoped page: pre-populate but let the user change it. */
        defaultBrokerId?: number | null;
        /** Bugfix-5 §A4: when `false`, the Save button does NOT call the
         *  bulk endpoint — instead it invokes `onPushDraft` with the
         *  collected create-shaped payload, so the parent (BulkModal) can
         *  apply the change to its in-flight grid. Default `true` (commit). */
        commitOnSave?: boolean;
        /** Bugfix-5 §A4: when `true`, override the default immutability of
         *  `type`/`broker` in `mode='edit'` (deep-edit single row from the
         *  BulkModal). Default `false`. */
        unlockImmutable?: boolean;
        /** Bugfix-5 §U20: client-side tag suggestions for the autocomplete.
         *  Caller is expected to aggregate from the loaded transactions
         *  (no dedicated backend endpoint). */
        availableTags?: string[];
        /** Z-index override — needed when the form is mounted as a stacked
         *  modal on top of another (e.g. BulkModal → FormModal). */
        zIndex?: number;
        onClose: () => void;
        onCommitted?: (resp: {transaction_id?: number | null}) => void;
        /** Called instead of committing when `commitOnSave=false`. Receives
         *  the same payload shape as `collectCreate()` (which is also valid
         *  as an update payload because all fields are present). */
        onPushDraft?: (payload: Record<string, unknown>) => void;
        /** Called when the user clicks "Edit" in view mode to switch to edit. */
        onSwitchToEdit?: () => void;
        /** Bug3-fix: when false, the edit pencil button is hidden in view mode
         *  (user lacks EDITOR access on the broker). Default true. */
        canEdit?: boolean;
        /** Bug15-fix: monotonic key that forces re-init when the modal is
         *  re-opened without `open` transitioning through `false`. */
        openKey?: number;
        /** Context-aware validation: when set, the FormModal sends the entire
         *  bulk payload (from this callback) merged with its own row to /validate,
         *  so the balance walk sees all in-flight changes. */
        getBulkContext?: () => {creates: Record<string, unknown>[]; updates: Record<string, unknown>[]; deletes: number[]};
        /** V5: WAC result getter — when non-null, WacPreviewSection uses external
         *  mode (no own fetch). Provided by BulkModal's single source of truth. */
        getWacResult?: ((tempId: string) => TxFormWacResult | null) | null;
        /** V5: The tempId of the op currently being edited in the BulkModal. */
        editingTempId?: string | null;
        /** Set of TX IDs from the current batch (uncommitted). Passed to WacPreviewSection for pending markers. */
        pendingTxIds?: Set<number> | null;
        /** When true, the optional section (description, tags, etc.) is expanded when the modal opens. Default false. */
        initialOptionalOpen?: boolean;
        /** Project 66: the linked charges can be added, changed, unlinked and deleted here. Off by default: the host must
         *  save the `_charges` it receives (the Bulk does, from lot F7); until then the section is read-only. */
        allowChargeEdits?: boolean;
        /** Project 66 (F3): open another transaction in this same modal, in the same mode («Open» on a charge or on the
         *  parent). Without it there is no «Open». */
        onOpenTransaction?: (id: number) => void;
        /** Project 66 (TL-11): the same for a new row of the Bulk, which has no id, by its `tempId`. */
        onOpenRow?: (tempId: string) => void;
        /** 66 FIX-1: the new rows of the Bulk (`tempId`s) that «Apply» will remove for the link choices made here («Delete…»
         *  of the role-break window), sent each time the list changes, so the Bulk shows them going before «Apply». */
        onDeletePreview?: (tempIds: string[]) => void;
        /** Project 66 (F3): the charge the user came from, highlighted among the parent's charges; a new one by its key
         *  (`op-<tempId>`, TL-11). */
        highlightTxId?: number | null;
        highlightKey?: string | null;
        /** Project 66 (TL-2): the host's own rows a picker may offer, read on the host's state (the Bulk). `rows` join the
         *  database's (a row in both is the host's), `exclude` drops database rows the host already marked or linked; `null`
         *  for a mode the host does not answer. A new row carries `_bulkKey` (`op-<tempId>`) and its name in `_rowRef`. */
        bulkCandidates?: (mode: 'charges' | 'parent', probe: {broker_id: number; asset_id: number | null; type: string}) => {rows: TXReadItem[]; exclude: number[]} | null;
        /** Project 66 (DLG-4): the host's say on the group of a SAVED parent (the Bulk: the parent as it holds it, the
         *  charges linked to it there, the saved ids it holds), joined with the group read from the server. */
        bulkSavedGroup?: (parentId: number) => BulkSavedGroup | null;
        /** Project 66 (TL-3b): the row belongs to an all-new group of the Bulk, whose broker and asset move together: a line
         *  under the broker says so. */
        groupSync?: boolean;
    }

    let {
        open,
        mode,
        items = null,
        forcedBroker = null,
        defaultBrokerId = null,
        commitOnSave = true,
        unlockImmutable = false,
        availableTags = [],
        zIndex = 50,
        onClose,
        onCommitted,
        onPushDraft,
        onDeletePreview,
        onSwitchToEdit,
        canEdit = true,
        openKey = 0,
        getBulkContext,
        getWacResult = null,
        editingTempId = null,
        pendingTxIds = null,
        initialOptionalOpen = false,
        allowChargeEdits = false,
        onOpenTransaction,
        onOpenRow,
        highlightTxId = null,
        highlightKey = null,
        bulkCandidates,
        bulkSavedGroup,
        groupSync = false,
    }: Props = $props();

    let guideObservedOpen = false;

    function releaseCreateGuideHost(): void {
        if (onboardingGuide.active?.flow === 'transaction_create_guide') {
            onboardingGuide.dismissHost({restartAtFirst: true});
        }
        onboardingGuide.clearQueued('transaction_create_guide');
        guideObservedOpen = false;
    }

    $effect(() => {
        const isOpen = open && mode === 'create';
        if (isOpen && !guideObservedOpen) {
            guideObservedOpen = true;
            onboardingGuide.maybeStartContextual('transaction_create_guide');
            return;
        }
        if (!isOpen && guideObservedOpen) {
            releaseCreateGuideHost();
        }
    });

    /** The create guide's «Save» step (85 BTN-4): anchored on the Button itself. */
    let saveButtonEl = $state<HTMLElement | undefined>(undefined);
    $effect(() => {
        if (saveButtonEl) return guideAnchors.register('transaction.create.save', saveButtonEl);
    });

    // Internal derived: main row from items[0], partner info from items[1]
    let mainRow = $derived(items?.[0] ?? null);
    /** Extract injected partner TXReadItem from items[1] (when not inaccessible). */
    let _injectedPartner = $derived.by<TXReadItem | null>(() => {
        const second = items?.[1];
        if (!second) return null;
        return isInaccessible(second) ? null : second;
    });
    /** Extract inaccessible partner info from items[1] (when present). */
    let _inaccessibleFromItems = $derived.by<{broker_id: number} | null>(() => {
        const second = items?.[1];
        if (!second) return null;
        return isInaccessible(second) ? second : null;
    });

    /** V5: External WAC result from BulkModal (single source of truth). */
    /** Phase D: local WAC result from FormModal's own validate response (standalone mode). */
    let formWacResult = $state<TxFormWacResult | null>(null);
    let externalWacResult = $derived((getWacResult && editingTempId ? getWacResult(editingTempId) : null) ?? formWacResult);
    /** Derive available currencies from qualifying TXs for the currency chip */
    let wacAvailableCurrencies = $derived.by(() => {
        const qtxs = externalWacResult?.qualifying_txs ?? [];
        const codes = [...new Set(qtxs.map((q) => (q.original_currency ?? q.currency) as string | null).filter(Boolean))] as string[];
        // Always include asset currency as fallback
        const assetCcy = draft?.cash?.code ?? 'EUR';
        if (!codes.includes(assetCcy)) codes.push(assetCcy);
        return codes;
    });

    // =========================================================================
    // Form state
    // =========================================================================

    const emptyDraft = () => emptyDraftFor(forcedBroker, defaultBrokerId);
    /** `mode` is read at each call: a partner may arrive after the form changed mode. */
    const fromTx = (tx: TXReadItem) => draftFromTx(tx, mode);

    // Single source-of-truth state (computed from props in $effect, never read inside the same effect).
    let draft = $state<FormDraft>(emptyDraft());
    /** Dual-form "To" side — populated when pairLayout !== null. */
    let dualTo = $state<DualDraftTo>(emptyDualTo());
    /** Cost basis mode tracking for BulkModal propagation. */
    let costBasisMode = $state<'auto' | 'manual'>('auto');
    /** Currency hint for WAC calculation — null = backend decides (last acquisition) */
    let wacCurrencyHint = $state<string | null>(null);
    /** In auto mode, display the WAC result value (not the sentinel {code, amount:"0"}) */
    let displayedCostBasis = $derived(costBasisMode === 'auto' && externalWacResult?.wac ? externalWacResult.wac : costBasisMode === 'auto' && wacCurrencyHint ? {code: wacCurrencyHint, amount: ''} : draft.cost_basis_override);
    // Phase D + G5: clear local WAC result on any mode change (manual: stop showing; auto: force re-fetch)
    $effect(() => {
        void costBasisMode; // track
        formWacResult = null;
    });
    /** The partner TXReadItem when editing a paired transaction. */
    let partnerRow = $state<TXReadItem | null>(null);
    /** Loading state for the partner fetch. */
    let loadingPartner = $state(false);
    let issues = $state<ValidationIssue[]>([]);
    let formError = $state<string | null>(null);
    let commitFailed = $state(false);
    let committing = $state(false);
    /** Anti-bounce: track last commit draft key + timestamp to prevent duplicate network requests. */
    let lastCommitDraftKey = $state('');
    let lastCommitAt = $state(0);
    let optionalOpen = $state(untrack(() => initialOptionalOpen));
    /** Snapshot of `draft` at modal-open time, used to detect unsaved
     *  changes (Bugfix-3 §C11). */
    let initialDraftKey = $state('');
    let confirmCloseOpen = $state(false);
    /** «Open» waiting for the discard confirmation: what shows the other row once the user confirms. */
    let pendingOpen = $state.raw<(() => void) | null>(null);
    /** BRK-2: whether the Broker list arrived. Until it does, the picker offers no new Broker. */
    const brokerList = createBrokerListRead();

    // The one context of the form's modules: its state read and written live, and its helpers (`utils/core/stateContext.ts`).
    const form = createStateContext(
        {
            issues: [() => issues, (value) => (issues = value)],
            formError: [() => formError, (value) => (formError = value)],
            commitFailed: [() => commitFailed, (value) => (commitFailed = value)],
            optionalOpen: [() => optionalOpen, (value) => (optionalOpen = value)],
            confirmCloseOpen: [() => confirmCloseOpen, (value) => (confirmCloseOpen = value)],
            inaccessiblePartnerBrokerId: [() => inaccessiblePartnerBrokerId, (value) => (inaccessiblePartnerBrokerId = value)],
            partnerRow: [() => partnerRow, (value) => (partnerRow = value)],
            loadingPartner: [() => loadingPartner, (value) => (loadingPartner = value)],
            quantityInputValid: [() => quantityInputValid, (value) => (quantityInputValid = value)],
            preFloorConfirmedKey: [() => preFloorConfirmedKey, (value) => (preFloorConfirmedKey = value)],
            checksArmed: [() => checksArmed, (value) => (checksArmed = value)],
            formWacResult: [() => formWacResult, (value) => (formWacResult = value)],
            wacCurrencyHint: [() => wacCurrencyHint, (value) => (wacCurrencyHint = value)],
            dualTo: [() => dualTo, (value) => (dualTo = value)],
            draft: [() => draft, (value) => (draft = value)],
            costBasisMode: [() => costBasisMode, (value) => (costBasisMode = value)],
            lastTypeForReset: [() => lastTypeForReset, (value) => (lastTypeForReset = value)],
            pendingOpen: [() => pendingOpen, (value) => (pendingOpen = value)],
            initialDraftKey: [() => initialDraftKey, (value) => (initialDraftKey = value)],
            lastDraftKey: [() => lastDraftKey, (value) => (lastDraftKey = value)],
            lastValidatedDraftKey: [() => lastValidatedDraftKey, (value) => (lastValidatedDraftKey = value)],
            issuesDismissed: [() => issuesDismissed, (value) => (issuesDismissed = value)],
            committing: [() => committing, (value) => (committing = value)],
            lastCommitDraftKey: [() => lastCommitDraftKey, (value) => (lastCommitDraftKey = value)],
            lastCommitAt: [() => lastCommitAt, (value) => (lastCommitAt = value)],
            fxSyncPairs: [() => fxSyncPairs, (value) => (fxSyncPairs = value)],
            fxSyncDateStart: [() => fxSyncDateStart, (value) => (fxSyncDateStart = value)],
            fxSyncDateEnd: [() => fxSyncDateEnd, (value) => (fxSyncDateEnd = value)],
            showFxSyncModal: [() => showFxSyncModal, (value) => (showFxSyncModal = value)],
            open: [() => open],
            mode: [() => mode],
            items: [() => items],
            forcedBroker: [() => forcedBroker],
            defaultBrokerId: [() => defaultBrokerId],
            initialOptionalOpen: [() => initialOptionalOpen],
            links: [() => links],
            trade: [() => trade],
            _injectedPartner: [() => _injectedPartner],
            _inaccessibleFromItems: [() => _inaccessibleFromItems],
            isReadonly: [() => isReadonly],
            commitOnSave: [() => commitOnSave],
            canCommit: [() => canCommit],
            onOpenTransaction: [() => onOpenTransaction],
            onOpenRow: [() => onOpenRow],
            onClose: [() => onClose],
            onCommitted: [() => onCommitted],
            onPushDraft: [() => onPushDraft],
            getBulkContext: [() => getBulkContext],
            isFormComplete: [() => isFormComplete],
            hasLocalErrors: [() => hasLocalErrors],
            pairLayout: [() => pairLayout],
            effectiveDualTo: [() => effectiveDualTo],
            mainRow: [() => mainRow],
            rule: [() => rule],
            formChecks: [() => formChecks],
            dualValidationError: [() => dualValidationError],
            preFloorPending: [() => preFloorPending],
            formBodyEl: [() => formBodyEl],
            typesVersion: [() => $typesVersion],
            translate: [() => $t],
        },
        {
            brokerList,
            emptyDraft,
            fromTx,
            focusFirstMarkedCell: () => focusFirstMarkedCell(),
            commit: () => commit(),
        },
    );
    // How the form fills itself at each opening, its baseline and the close guard (`txFormHydrate.ts`).
    const hydrate = createTxFormHydrate(form);
    const {hydrateOnOpen, applyAndOpen, confirmDiscardAndClose, keepingBaseline, requestClose, requestOpenRow, requestOpenTransaction, retryBrokerList} = hydrate;
    // The links of the row (project 66). Created here: their effect keeps this place among the form's effects.
    const links = createTxFormLinks({
        mode: () => mode,
        draft: () => draft,
        mainRow: () => mainRow,
        rule: () => rule,
        pairLayout: () => pairLayout,
        isReadonly: () => isReadonly,
        commitOnSave: () => commitOnSave,
        allowChargeEdits: () => allowChargeEdits,
        translate: () => $t,
        locale: () => $locale,
        bulkCandidates: () => bulkCandidates,
        bulkSavedGroup: () => bulkSavedGroup,
        onDeletePreview: (tempIds) => onDeletePreview?.(tempIds),
        keepingBaseline,
    });
    /** Bug5-fix: broker_id of partner that the user cannot access.
     *  When set, the "To" side shows a locked placeholder instead of empty. */
    let inaccessiblePartnerBrokerId = $state<number | null>(null);
    /** ExactQuantityInput owns the locale-specific edit buffer; the draft stays normalized. */
    let quantityInputValid = $state(true);
    /** V-37: each date picker's verdict on its typed text. A refused text never reaches the draft, so the draft
     *  alone cannot tell that the field on screen shows another date. Not reset on open: the picker is the source
     *  of truth for its own text, and reports it on mount, on every change, and once more if it unmounts refusing. */
    let dateMainValid = $state(true);
    let dateToValid = $state(true);

    // Reset draft on open; broker store must be loaded first.
    $effect(() => {
        if (!open) return;
        // Bug15-fix: track openKey to force re-init even when `open` doesn't toggle.
        void openKey;
        // Read props — the $effect depends on open, openKey, mode, items.
        const m = mode;
        const row = items?.[0] ?? null;
        const typesAtOpen = untrack(() => isTypesLoaded());
        // The language read untracked: tracked, a language change filled the open form again and threw away what was typed.
        // The currency names still follow it: the currency select asks for them itself.
        hydrateOnOpen(
            m,
            row,
            typesAtOpen,
            untrack(() => $currentLanguage),
        );
    });

    // -------------------------------------------------------------------------
    // Type-rule enforcement: when `draft.type` changes the rules for
    // `asset/cash/quantity` may change too. Any value that becomes
    // *forbidden* must be cleared from the draft (otherwise the UI hides it
    // but the backend still receives the stale value — see Bugfix-1 §C3).
    // -------------------------------------------------------------------------
    let lastTypeForReset = $state<TransactionTypeCode>('BUY');
    $effect(() => {
        if (!open || isReadonly) return;
        const t = draft.type;
        if (t === lastTypeForReset) return;
        lastTypeForReset = t;
        const r = getTypeRule(t);
        untrack(() => {
            const next = {...draft};
            if (r.assetField === 'forbidden' && next.asset_id != null) next.asset_id = null;
            if (r.cashField === 'forbidden' && next.cash != null) next.cash = null;
            if (r.quantityMode === 'forbidden') {
                next.quantity = '0';
            }
            // Clear linked event when no longer applicable.
            if (!r.eventLinkable && next.asset_event_id != null) next.asset_event_id = null;
            // Clear cost basis when not a TRANSFER (only meaningful there).
            if (t !== 'TRANSFER' && next.cost_basis_override) next.cost_basis_override = null;
            draft = next;
            // Reset dualTo when switching to/from dual mode
            const newLayout = getPairFormLayout(t);
            if (!newLayout) {
                dualTo = emptyDualTo();
                partnerRow = null;
            }
        });
    });

    // =========================================================================
    // Brokers (reactive view of brokerStore)
    // =========================================================================

    let brokers = $derived.by<BrokerInfo[]>(() => {
        void $brokerStoreVersion;
        return getEditableBrokers();
    });

    // =========================================================================
    // Type rule + derived UI state
    // =========================================================================

    let rule = $derived.by(() => {
        void $typesVersion; // re-derive when server type rules load
        return getTypeRule(draft.type);
    });
    /** Dual-form layout — null for standard single form.
     *  W32 fix: dual mode ONLY when the type requires a link (TRANSFER,
     *  FX_CONVERSION) OR when editing an existing linked pair. Types like
     *  DEPOSIT/WITHDRAWAL have pair_form_layout set but requires_link=false
     *  → they stay in single form by default. */
    let pairLayout = $derived.by<PairFormLayout | null>(() => {
        void $typesVersion; // Bug9-fix: re-derive when server type rules load
        const r = getTypeRule(draft.type);
        // Types that ALWAYS require a pair → auto dual
        if (r.requiresPair) return r.pairFormLayout;
        // When editing an existing linked pair → use the layout
        if (mainRow?.related_transaction_id != null) {
            return getPairFormLayout(mainRow.type);
        }
        return null;
    });
    /** FX has one broker, including presets, late hydration and type switches.
     *  Keep the stored partner untouched in view mode so historical facts stay visible. */
    let effectiveDualTo = $derived<DualDraftTo>(pairLayout === 'fx' && mode !== 'view' ? {...dualTo, broker_id: draft.broker_id} : dualTo);
    /** Auto-sign: user enters positive, backend expects negative cash. */
    let autoNegateCash = $derived(rule.cashSign === 'negative');
    let isReadonly = $derived(mode === 'view');
    // Bugfix-5 §A4: `unlockImmutable=true` (deep-edit from BulkModal) overrides
    // the default immutability so the user can change `type`/`broker` on an
    // existing draft. `view` mode always wins (everything stays readonly).
    let typeImmutable = $derived((mode === 'edit' || mode === 'view') && !unlockImmutable);
    /** H6: when editing a DB row (unlockImmutable=true), restrict the type
     *  dropdown to the swap group of the original type. For create/duplicate,
     *  show all standalone types (no restriction). */
    let allowedTypes = $derived.by<TransactionTypeCode[] | undefined>(() => {
        // In edit mode with unlockImmutable (deep-edit from BulkModal),
        // restrict to swap group of the original type.
        if (mode === 'edit' && unlockImmutable && mainRow) {
            return getSwapGroup(mainRow.type as TransactionTypeCode);
        }
        // No restriction for create/duplicate
        return undefined;
    });
    /** #58: a saved transaction keeps its asset and its broker(s): the update the backend accepts has neither `asset_id`
     *  nor `broker_id`, so a change shown in the grid was never sent. A new row (`create`) still picks them; a stored
     *  one in `edit` shows them, in the grid's deep-edit too (`unlockImmutable` frees the type only). */
    let rowSaved = $derived(mode === 'edit' || mode === 'view');
    let brokerImmutable = $derived(rowSaved || forcedBroker != null);
    let canShowAssetEvent = $derived(rule.eventLinkable && draft.asset_id != null && draft.date !== '');

    /** H4-fix: true when all required fields for the current type are filled.
     *  Gates the auto-validate scheduler, the ⚡ Validate button, and the Apply/Save button.
     *  In paired mode also requires the partner side fields (broker, cash for FX). */
    let isFormComplete = $derived.by(() => {
        void $typesVersion; // re-derive when server type rules load
        if (!draft.date || !isDraftReadyForValidation(draft)) return false;
        // Paired mode: partner side must also be populated
        if (pairLayout != null) {
            if (!effectiveDualTo.broker_id || effectiveDualTo.broker_id <= 0 || !effectiveDualTo.date) return false;
            if (pairLayout === 'fx') {
                return [draft.cash, effectiveDualTo.cash].every((cash) => {
                    if (!cash?.code.trim() || !cash.amount.trim()) return false;
                    const amount = Number(cash.amount);
                    return Number.isFinite(amount) && amount !== 0;
                });
            }
        }
        return true;
    });

    // cost_basis_override is meaningful only for units coming in: the receiver of a TRANSFER pair, or a standalone type the
    // table gives `required_qty_pos` (ADJUSTMENT, REWARD) with a positive quantity. An ADJUSTMENT taking units out has no
    // value (N78-1): it only lowers the quantity.
    let showCostBasisField = $derived(draft.type === 'TRANSFER' || (rule.costBasisMode === 'required_qty_pos' && (exactDecimalSign(draft.quantity) ?? 0) > 0));

    // A type whose cost basis is a stated value (`costBasisAuto` false: a REWARD, its value on receipt) never takes the
    // average cost: the form keeps it on Manual, whatever mode a row or a type change brought (rule 12c refuses Auto).
    $effect(() => {
        if (!rule.costBasisAuto && costBasisMode === 'auto') costBasisMode = 'manual';
    });

    // A REWARD's value on receipt, suggested from the asset's price history (project 79, STK-2a, aligned by STK-4b): the
    // close of that very day, per unit, read by the backend (the same reader as the bulk's «fill from price history»).
    // It goes into an empty field only, and while it stays untouched it follows the asset and the day (86): a new day empties
    // the field first, so the close of another day can never be saved. The user's own value is never overwritten; when it
    // differs from the day's close, a link brings the close back. A row opened with a value asks nothing until the user
    // changes something.
    let rewardClose = $state.raw<{key: string; suggestion: RewardValueSuggestion | null} | null>(null);
    /** The value the form put in the field, and the asset and day it is the close of. */
    let rewardFilled = $state.raw<{key: string; code: string; amount: string} | null>(null);
    let rewardAskedKey = '';
    let rewardOpenedWith = '';
    let rewardKey = $derived(draft.type === 'REWARD' && draft.asset_id != null && draft.date ? `${draft.asset_id}|${draft.date}` : '');
    const rewardStateOf = (key: string) => `${key}|${draft.cost_basis_override?.code ?? ''}|${draft.cost_basis_override?.amount ?? ''}`;
    // Each opening starts from nothing known: a value equal to the last form's suggestion is the row's own.
    $effect(() => {
        if (!open) return;
        void openKey;
        void mode;
        void items;
        untrack(() => {
            rewardClose = null;
            rewardFilled = null;
            rewardAskedKey = '';
            rewardOpenedWith = draft.cost_basis_override?.amount?.trim() ? rewardStateOf(rewardKey) : '';
        });
    });
    function fillRewardValue(key: string, suggestion: RewardValueSuggestion): void {
        rewardFilled = {key, code: suggestion.code, amount: suggestion.amount};
        draft = {...draft, cost_basis_override: {code: suggestion.code, amount: suggestion.amount}};
    }
    $effect(() => {
        const key = rewardKey;
        if (!open || isReadonly || !key) return;
        if (rewardFilled && rewardFilled.key !== key) {
            const untouched = sameRewardValue(draft.cost_basis_override, rewardFilled);
            untrack(() => {
                rewardFilled = null;
                if (untouched) draft = {...draft, cost_basis_override: null};
            });
            return;
        }
        if (key === rewardAskedKey || rewardOpenedWith === rewardStateOf(key)) return;
        rewardAskedKey = key;
        void fetchRewardValue(
            untrack(() => draft.asset_id!),
            untrack(() => draft.date),
        ).then((suggestion) => {
            if (rewardKey !== key) return;
            rewardClose = {key, suggestion};
            if (suggestion && !draft.cost_basis_override?.amount?.trim()) fillRewardValue(key, suggestion);
        });
    });
    /** The day's close, once read for the asset and day on screen. */
    let rewardDayClose = $derived(!isReadonly && rewardKey !== '' && rewardClose?.key === rewardKey ? rewardClose.suggestion : null);
    let rewardValueDate = $derived(rewardDayClose && sameRewardValue(draft.cost_basis_override, rewardDayClose) ? rewardDayClose.priceDate : null);
    let rewardCloseDate = $derived(rewardDayClose && rewardValueDate === null ? rewardDayClose.priceDate : null);
    function useRewardClose(): void {
        if (rewardDayClose) fillRewardValue(rewardKey, rewardDayClose);
    }

    // Pair partner chip (only when editing an existing linked tx — non-dual mode).
    let pairPartnerId = $derived(pairLayout ? null : (mainRow?.related_transaction_id ?? null));

    // =========================================================================
    // FX Implied Rate — market rate lookup for FX conversion form
    // =========================================================================

    let fxMarketPoint = $state<FxDataPoint | null | undefined>(undefined);
    let fxLookupKey = $state('');

    $effect(() => {
        if (pairLayout !== 'fx') {
            fxMarketPoint = undefined;
            return;
        }
        const fromCode = draft.cash?.code;
        const toCode = dualTo.cash?.code;
        const fromDate = draft.date;
        if (!fromCode || !toCode || fromCode === toCode || !fromDate) {
            fxMarketPoint = undefined;
            return;
        }
        const key = `${fromCode}-${toCode}-${fromDate}`;
        if (key === fxLookupKey) return;
        fxLookupKey = key;
        fxMarketPoint = undefined;
        lookupFxRate(fromCode, toCode, fromDate).then((result) => {
            if (`${fromCode}-${toCode}-${fromDate}` === fxLookupKey) {
                fxMarketPoint = result;
            }
        });
    });

    // =========================================================================
    // Dual-form title
    // =========================================================================

    let dualTitle = $derived.by(() => {
        if (!pairLayout) return '';
        switch (pairLayout) {
            case 'fx':
                return $t('transactions.form.fxTitle');
            case 'transfer_asset':
                return $t('transactions.form.transferAssetTitle');
            case 'transfer_cash':
                return $t('transactions.form.transferCashTitle');
            default:
                return '';
        }
    });

    // =========================================================================
    // Dual-form validation helpers
    // =========================================================================

    /** Client-side validation error for the dual form (shown in the form, not from backend). */
    let dualValidationError = $derived.by<string | null>(() => {
        if (!pairLayout) return null;
        if (pairLayout === 'fx') {
            const fromCode = draft.cash?.code ?? '';
            const toCode = dualTo.cash?.code ?? '';
            if (fromCode && toCode && fromCode === toCode) {
                return $t('transactions.form.sameCurrencyError');
            }
        } else {
            // transfer_asset / transfer_cash: brokers must differ
            if (draft.broker_id && dualTo.broker_id && draft.broker_id === dualTo.broker_id) {
                return $t('transactions.form.sameBrokerError');
            }
        }
        return null;
    });

    // D-P4 (W5-10): a date before 1900 is usually a typo. The form warns, and its own save waits for one confirmation
    // (the key is the dates asked about: a different date asks again). An edited row is asked about a date it changes,
    // not about the one it already holds. When the form only hands the row to the bulk editor (`!commitOnSave`) the
    // bulk editor asks, once for all its rows.
    let preFloorList = $derived(preFloorDates([mode === 'edit' && draft.date === mainRow?.date ? null : draft.date, !pairLayout || (mode === 'edit' && effectiveDualTo.date === partnerRow?.date) ? null : effectiveDualTo.date]));
    let preFloorConfirmedKey = $state('');
    let preFloorPending = $derived(!isReadonly && commitOnSave && preFloorList.length > 0 && preFloorConfirmedKey !== preFloorList.join(','));

    /**
     * V-37 / V-37b: what is wrong with the form on its own, found without the server — `computeTxFormChecks`: first the
     * required fields, then the format (a quantity or cash sign it refuses, two sides that must differ, a typed date the
     * picker refused, a cash amount past the significant digits, B-48). The «format» entries are the errors that keep the
     * server out: while any is on screen the payload would carry the sign-corrected quantity or the previous date, and
     * its verdict would be about a draft that is not the one shown. So no automatic run, no manual one, no «valid» and
     * no Apply. Declared before the scheduler, whose constructor already reads `enabled`.
     */
    let formChecks = $derived.by(() => {
        void $typesVersion; // the type rule may arrive after the first paint
        return computeTxFormChecks({pairLayout, rule, draft, dualTo: pairLayout ? effectiveDualTo : null, dateValid: dateMainValid, dateToValid, quantityValid: quantityInputValid});
    });
    let hasLocalErrors = $derived(formChecks.some((check) => check.kind === 'format') || (links.showCharges && links.chargesMissing.length > 0));
    /** Whether «Save» / «Apply» can go now: the button's own gate. */
    let canCommit = $derived(!(loadingPartner || hasLocalErrors || preFloorPending || (!commitOnSave && !isFormComplete) || (links.chargesEditable && links.showCharges && links.chargesLoad !== 'ready')));

    /** V-37b: the cells are marked only after «Validate now» was pressed, and stay marked only while they are wrong. */
    let checksArmed = $state(false);
    let markedCells = $derived.by<Partial<Record<TxFormCell, TxFormCheckKind>>>(() => (checksArmed ? Object.fromEntries(formChecks.map((check) => [check.cell, check.kind])) : {}));
    let markedCount = $derived(Object.keys(markedCells).length);

    // «Total / Unit price» (#47, FB-16). Created here: its effect keeps this place among the form's effects.
    const trade = createTradeEntry({
        draft: () => draft,
        setDraft: (next) => (draft = next),
        rule: () => rule,
        pairLayout: () => pairLayout,
        setCash: (next) => setCash(next),
        watchAssets: () => void $assetStoreVersion,
    });

    // The validation and the save: the scheduler, its triggers, the payloads, «Validate now», «Save» (`txFormValidate.svelte.ts`).
    const validation = createTxFormValidate(form);
    const {scheduler, collectCreate, commit, focusFirstMarkedCell, handleSyncFx, onWacCurrencyChange, validateNow} = validation;

    onDestroy(() => {
        scheduler.dispose();
        if (guideObservedOpen) releaseCreateGuideHost();
    });

    let lastDraftKey = $state('');
    /** Bugfix-4 §U16: track validate freshness for the green/warning banner UX. */
    let lastValidatedDraftKey = $state('');
    let issuesDismissed = $state(false);
    let isFreshlyValid = $derived(!isReadonly && !hasLocalErrors && scheduler.state.lastValidatedAt != null && issues.length === 0 && lastValidatedDraftKey === lastDraftKey && lastDraftKey !== '');
    let showIssuesBanner = $derived(issues.length > 0 && !issuesDismissed);
    let fieldIssues = $derived(issues.filter((i) => i.index >= 0 && !isBulkBalanceIssue(i)));
    let balanceIssues = $derived(issues.filter((i) => i.index < 0 || isBulkBalanceIssue(i)));
    let hasWacFxIssues = $derived(issues.some((i) => i.code === 'wacFxUnavailable'));
    let showFxSyncModal = $state(false);
    let fxSyncPairs = $state<string[]>([]);
    let fxSyncDateStart = $state('');
    let fxSyncDateEnd = $state('');

    /** Context for resolving validation issue codes into translated messages. */
    let resolverCtx: ResolverContext = $derived({
        brokers: brokers as unknown as Array<{id: number; name: string}>,
        assets: getAllAssets() as unknown as Array<{id: number; display_name: string; icon_url?: string | null; asset_type?: string | null}>,
        getBrokerIconHtml: (brokerId: number) =>
            getBrokerIconHtmlById(brokerId, brokers as any[], {
                width: 16,
                height: 16,
                style: 'display:inline-block;vertical-align:middle;margin-right:2px;border-radius:2px',
            }),
    });
    // -------------------------------------------------------------------------
    // UI helpers (SimpleSelect options for Type, autocomplete name suffix)
    // -------------------------------------------------------------------------

    /** Random suffix used as the `name` attribute on numeric inputs to
     *  defeat browser autofill heuristics (Bugfix-1 §U7). Stable per modal
     *  open. */
    const autocompleteNonce = $derived(Math.random().toString(36).slice(2, 10));
    let quantityInputId = $derived(`tx-form-quantity-${autocompleteNonce}`);
    let quantityHintId = $derived(`tx-form-quantity-hint-${autocompleteNonce}`);

    /** BrokerSearchSelect expects `BrokerSelectItem[]`; the brokerStore's
     *  `BrokerInfo` is structurally compatible (id/name/icon_url present)
     *  but TS can't widen via the prop attribute. We cast in script. */
    let brokersForSelect = $derived(brokers as unknown as Array<{id: number; name: string; icon_url?: string | null}>);
    /** W37: Filtered broker lists for dual form — prevent same broker on both sides. */
    let brokersForFrom = $derived(pairLayout && pairLayout !== 'fx' ? brokersForSelect.filter((b) => b.id !== dualTo.broker_id || !dualTo.broker_id) : brokersForSelect);
    let brokersForTo = $derived(pairLayout && pairLayout !== 'fx' ? brokersForSelect.filter((b) => b.id !== draft.broker_id || !draft.broker_id) : brokersForSelect);
    let brokerIdValue = $derived<number | null>(draft.broker_id || null);
    let brokerToIdValue = $derived<number | null>(dualTo.broker_id || null);

    // =========================================================================
    // Local errors (V-37): «Validate now» and the first field to fix
    // =========================================================================

    /** The scrollable form body, searched by `focusFirstMarkedCell`. */
    let formBodyEl = $state<HTMLDivElement | undefined>(undefined);

    // =========================================================================
    // Field handlers
    // =========================================================================

    function setType(v: string) {
        const next = v as TransactionTypeCode;
        const found = links.typeRoleBreak(next);
        if (found) {
            links.openRoleBreak(found, {apply: () => applyType(next), reason: 'type', change: {kind: 'type', from: draft.type, to: next}, deleteType: next});
            return;
        }
        applyType(next);
    }

    function applyType(next: TransactionTypeCode) {
        links.changeContext(getTypeRule(next).assetField === 'forbidden' ? {asset_id: null} : {}, () => (draft = {...draft, type: next}), {from: draft.type, to: next});
    }

    function setBroker(v: number) {
        links.changeContext({broker_id: v}, () => (draft = {...draft, broker_id: v}));
    }
    function setBrokerTo(v: number) {
        dualTo = {...dualTo, broker_id: v};
    }
    function setDate(v: string) {
        draft = {...draft, date: v};
    }
    function setDateTo(v: string) {
        dualTo = {...dualTo, date: v};
    }
    function setAsset(v: number | null) {
        links.changeContext({asset_id: v}, () => applyAsset(v));
    }
    /** The draft's asset, written together with the link to its event (`assetEventLink.ts`). */
    function putAsset(v: number | null) {
        draft = {...draft, asset_id: v, asset_event_id: eventAfterAssetChange(draft.asset_event_id, draft.asset_id, v)};
    }
    function applyAsset(v: number | null) {
        putAsset(v);
        // If the new asset has a known native currency, seed cash code when empty.
        if (v != null && draft.cash == null) {
            const a = getAssetInfo(v);
            if (a?.currency) draft = {...draft, cash: {code: a.currency, amount: ''}};
        }
    }
    function setQuantity(v: string) {
        draft = {...draft, quantity: v};
    }
    function setCash(v: {code: string; amount: string} | null) {
        draft = {...draft, cash: v};
    }
    function setCashTo(v: {code: string; amount: string} | null) {
        dualTo = {...dualTo, cash: v};
    }
    /** W36: Swap Da↔A sides in dual form. */
    function swapDualSides() {
        if (!pairLayout) return;
        const tmpDate = draft.date;
        if (pairLayout === 'fx') {
            // FX shares a broker, not necessarily a settlement date.
            const tmpCash = draft.cash;
            draft = {...draft, cash: dualTo.cash, date: dualTo.date};
            dualTo = {...dualTo, cash: tmpCash, date: tmpDate};
        } else {
            // transfer_asset / transfer_cash: swap brokers and dates
            const tmpBroker = draft.broker_id;
            draft = {...draft, broker_id: dualTo.broker_id, date: dualTo.date};
            dualTo = {...dualTo, broker_id: tmpBroker, date: tmpDate};
        }
    }
    function addTag(raw: string) {
        const v = raw.trim();
        if (!v) return;
        if ((draft.tags ?? []).includes(v)) return;
        draft = {...draft, tags: [...(draft.tags ?? []), v]};
    }
    function onQuantityValidityChange(state: {valid: boolean}) {
        quantityInputValid = state.valid;
    }
    function onDateMainValidityChange(state: {valid: boolean}) {
        dateMainValid = state.valid;
    }
    function onDateToValidityChange(state: {valid: boolean}) {
        dateToValid = state.valid;
    }
    function onDescriptionInput(e: Event) {
        draft = {...draft, description: (e.currentTarget as HTMLTextAreaElement).value};
    }
    function onCostBasisChange(next: {code: string; amount: string} | null) {
        draft = {...draft, cost_basis_override: next};
    }

    // =========================================================================
    // Quantity / cash sign hints
    // =========================================================================
    // Sign hints — unified for both quantity and cash fields
    // =========================================================================

    /** Label suffix for a sign rule: (+), (−), (≠0), or empty. */
    /** Hint text below the field explaining the sign constraint. */
    function signHintText(sign: import('$lib/features/transactions/transactionTypeStore').SignRule): string {
        const key = signHintKey(sign);
        return key ? $t(key) : '';
    }

    let qtyHint = $derived(signHintText(rule.quantityRule));
    let qtyLabel = $derived(signLabel(rule.quantityRule));
    let cashHint = $derived(signHintText(rule.cashSign));
    let cashLabel = $derived(signLabel(rule.cashSign));

    // The quantity editor classifies sign from the exact string. Negative backend
    // rules are auto-flipped, so their user-facing entry rule is positive.
    let effectiveQtyRule = $derived(pairLayout != null ? 'positive' : rule.quantityRule);
    let quantityInputSignRule = $derived.by<'positive' | 'nonzero' | 'zero' | 'any'>(() => {
        if (effectiveQtyRule === 'positive' || effectiveQtyRule === 'negative') return 'positive';
        if (effectiveQtyRule === 'nonzero' || effectiveQtyRule === 'zero') return effectiveQtyRule;
        return 'any';
    });

    // The form's own checks (`formChecks`, `hasLocalErrors`) live above the validate scheduler: its constructor already reads them.

    // =========================================================================
    // W39: Inline broker / asset creation modals
    // =========================================================================
    let createBrokerOpen = $state(false);
    let createAssetOpen = $state(false);
    let createEventOpen = $state(false);

    function handleBrokerCreated(d: {id: number}) {
        // BrokerModal merges into brokerStore; just set the draft field
        createBrokerOpen = false;
        links.changeContext({broker_id: d.id}, () => (draft = {...draft, broker_id: d.id}));
    }
    function handleAssetCreated(assetId: number) {
        createAssetOpen = false;
        links.changeContext({asset_id: assetId}, () => putAsset(assetId));
        // Show info toast: remind user to sync prices after completing transactions
        const info = getAssetInfo(assetId);
        const name = info?.display_name || `#${assetId}`;
        toasts.info(`ℹ️ ${name} — ${$t('transactions.toast.assetCreatedHint')}`);
    }

    // =========================================================================
    // Validate-state chip text
    // =========================================================================

    /** W42: Deduplicate validation issues by `code` — in dual mode both halves
     *  can produce the same error code, showing it once is enough. */
    // Bugfix-4 §U16: validate chip removed in favor of the green/warning
    // banners (single source of truth). The footer now shows only an inline
    // "Validating…" indicator while a request is in flight (see template).
</script>

<ModalBase {open} maxWidth="3xl" onRequestClose={requestClose} testId="tx-form-modal" allowOverflow={true} {zIndex}>
    <div class="flex flex-col max-h-[90vh] min-h-[50vh]" data-testid="tx-form-modal-root" data-busy={scheduler.state.isPending || scheduler.state.isValidating || committing || loadingPartner} data-validate-runs={scheduler.state.validateRuns}>
        <!-- ============================================================= -->
        <!-- Header -->
        <!-- ============================================================= -->
        <TxFormHeader {pairLayout} {mode} {dualTitle} {mainRow} {isReadonly} {onSwitchToEdit} {canEdit} {requestClose} />

        <!-- ============================================================= -->
        <!-- Body (scrollable) -->
        <!-- ============================================================= -->
        <div class="overflow-y-auto flex-1 min-h-0 px-5 py-4 space-y-4" data-testid="tx-form-body" data-guide-scroll-root bind:this={formBodyEl}>
            {#if brokerList.failed}
                <BrokerListNotice onretry={retryBrokerList} />
            {/if}

            <TxFormBanners
                {getBulkContext}
                bind:commitFailed
                bind:formError
                {issues}
                bind:issuesDismissed
                {loadingPartner}
                {balanceIssues}
                {dualValidationError}
                {fieldIssues}
                {resolverCtx}
                {showIssuesBanner}
                {handleSyncFx}
                preFloorDates={isReadonly ? [] : preFloorList}
                {preFloorPending}
                onConfirmPreFloor={commitOnSave ? () => (preFloorConfirmedKey = preFloorList.join(',')) : undefined}
            />

            <!-- ============================================================= -->
            <!-- DUAL FORM — FX / Transfer Asset / Transfer Cash -->
            <!-- ============================================================= -->
            {#if pairLayout}
                <TxFormPairSection
                    {open}
                    {openKey}
                    {pendingTxIds}
                    bind:costBasisMode
                    bind:createAssetOpen
                    bind:createBrokerOpen
                    canCreateBroker={brokerList.ready}
                    bind:draft
                    {dualTo}
                    {fxMarketPoint}
                    {inaccessiblePartnerBrokerId}
                    {partnerRow}
                    {wacCurrencyHint}
                    {allowedTypes}
                    {autocompleteNonce}
                    {brokerIdValue}
                    {rowSaved}
                    {brokerImmutable}
                    {brokerToIdValue}
                    {brokers}
                    {brokersForFrom}
                    {brokersForSelect}
                    {brokersForTo}
                    {displayedCostBasis}
                    {effectiveDualTo}
                    {externalWacResult}
                    {isReadonly}
                    {pairLayout}
                    {quantityInputId}
                    {quantityInputSignRule}
                    {markedCells}
                    {typeImmutable}
                    {wacAvailableCurrencies}
                    {handleSyncFx}
                    {onCostBasisChange}
                    {onDateMainValidityChange}
                    {onDateToValidityChange}
                    {onQuantityValidityChange}
                    {onWacCurrencyChange}
                    {setAsset}
                    {setBroker}
                    {setBrokerTo}
                    {setCash}
                    {setCashTo}
                    {setDate}
                    {setDateTo}
                    {setQuantity}
                    {setType}
                    {swapDualSides}
                />

                <!-- ============================================================= -->
                <!-- STANDARD SINGLE FORM (unchanged) -->
                <!-- ============================================================= -->
            {:else}
                <TxFormSingleSection
                    {open}
                    {openKey}
                    {pendingTxIds}
                    bind:costBasisMode
                    bind:createAssetOpen
                    bind:createBrokerOpen
                    canCreateBroker={brokerList.ready}
                    bind:draft
                    {wacCurrencyHint}
                    {allowedTypes}
                    {autocompleteNonce}
                    {brokerIdValue}
                    {rowSaved}
                    groupSync={(groupSync || links.pickedGroupSync) && !isReadonly}
                    revertSeq={links.revertSeq}
                    {brokerImmutable}
                    {brokers}
                    {brokersForSelect}
                    {cashHint}
                    {cashLabel}
                    {displayedCostBasis}
                    {externalWacResult}
                    {isReadonly}
                    {pairLayout}
                    {qtyHint}
                    {qtyLabel}
                    {quantityHintId}
                    {quantityInputId}
                    {quantityInputSignRule}
                    {markedCells}
                    showTradePrice={trade.showTradePrice}
                    entryMode={trade.entryMode}
                    cashCellValue={trade.cashCellValue}
                    derivedCash={trade.derivedCash}
                    onEntryModeChange={trade.onEntryModeChange}
                    onCashInput={trade.onCashInput}
                    {rule}
                    {showCostBasisField}
                    {rewardValueDate}
                    {rewardCloseDate}
                    onUseRewardClose={useRewardClose}
                    {typeImmutable}
                    {wacAvailableCurrencies}
                    {handleSyncFx}
                    {onCostBasisChange}
                    {onDateMainValidityChange}
                    {onQuantityValidityChange}
                    {onWacCurrencyChange}
                    {setAsset}
                    {setBroker}
                    {setCash}
                    {setDate}
                    {setQuantity}
                    {setType}
                />
            {/if}

            <!-- Cost basis override — TRANSFER single-form (editing existing linked pair, non-dual) -->
            {#if !pairLayout && showCostBasisField && rule.costBasisMode !== 'required_qty_pos'}
                <div class="mt-3" data-testid="tx-form-cost-basis-inline">
                    <WacPreviewSection
                        value={displayedCostBasis}
                        onChange={onCostBasisChange}
                        mode={costBasisMode}
                        defaultCode={draft.cash?.code ?? 'EUR'}
                        disabled={isReadonly}
                        hideTable={isReadonly}
                        testid="tx-form-cost-basis"
                        senderBrokerId={draft.broker_id}
                        assetId={draft.asset_id}
                        txDate={draft.date}
                        onModeChange={(m) => (costBasisMode = m)}
                        externalResult={externalWacResult}
                        {pendingTxIds}
                        wacCurrency={wacCurrencyHint}
                        onCurrencyChange={onWacCurrencyChange}
                        availableCurrencies={wacAvailableCurrencies}
                        onOpenFxSync={handleSyncFx}
                        quantity={draft.quantity}
                    />
                </div>
            {/if}

            <!-- Linked charges (project 66): the FEE and TAX rows of a parent, and the total with them -->
            {#if links.showCharges}
                <TxFormChargesSection
                    bind:charges={links.charges}
                    editable={links.chargesEditable}
                    canAdd={links.chargesEditable && mainRow?.related_transaction_id == null}
                    parentCash={draft.cash}
                    direction={chargeCashDirection(rule.cashSign)}
                    loadState={links.chargesLoad}
                    missingKeys={links.chargesMissing}
                    onOpen={onOpenTransaction ? requestOpenTransaction : null}
                    onOpenRow={onOpenRow ? requestOpenRow : null}
                    highlightId={highlightTxId}
                    {highlightKey}
                    pickedKeys={links.pickedKeys}
                    onLinkExisting={links.chargesEditable && mainRow?.related_transaction_id == null ? links.openChargesPicker : null}
                />
            {/if}

            <!-- F3: the transaction a charge belongs to, «Open» and «Unlink» -->
            {#if links.showParent}
                <TxFormParentSection
                    parentId={links.hasSavedParent ? (mainRow?.parent_transaction_id ?? null) : null}
                    parent={links.parentRow}
                    loadState={links.parentLoad}
                    unlinked={links.parentUnlinked}
                    handed={links.newParent}
                    onOpenHanded={onOpenRow && !links.parentUnlinked ? (key) => requestOpenRow(bulkRowOf(key) ?? key) : null}
                    onOpen={onOpenTransaction && !links.parentUnlinked ? requestOpenTransaction : null}
                    onUnlink={links.chargesEditable && !links.parentUnlinked ? links.unlinkParent : null}
                    pending={links.parentPending}
                    onLink={links.chargesEditable && !links.hasSavedParent && links.newParent === null && mainRow?.related_transaction_id == null ? links.openParentPicker : null}
                    onUndo={links.dropPick}
                    groupState={links.parentGroup.state}
                    groupCount={links.parentGroup.rows.length}
                />
            {/if}

            <!-- Optional disclosure -->
            {#if !isReadonly || (draft.tags && draft.tags.length > 0) || (draft.description ?? '').trim() || draft.asset_event_id != null || draft.link_uuid != null || pairPartnerId != null}
                <TxFormOptionalSection {availableTags} bind:createEventOpen bind:draft bind:optionalOpen {canShowAssetEvent} {isReadonly} {pairPartnerId} {onDescriptionInput} />
            {/if}

            <!-- Read-only footer (edit/view) -->
            {#if (mode === 'edit' || mode === 'view') && mainRow}
                <div class="text-[10px] text-lf-muted border-t border-lf-subtle pt-3" data-testid="tx-form-readonly-footer">
                    ID #{mainRow.id}
                    {#if partnerRow}+ #{partnerRow.id}{/if}
                    {#if mainRow.created_at}· {$t('common.created')} {mainRow.created_at}{/if}
                    {#if mainRow.updated_at}· {$t('common.updated')} {mainRow.updated_at}{/if}
                </div>
            {/if}
        </div>

        <!-- ============================================================= -->
        <!-- Footer -->
        <!-- ============================================================= -->
        <TxFormFooter {isReadonly} {validateNow} {markedCount} {scheduler} {isFreshlyValid} {requestClose} {commitOnSave} {committing} {canCommit} {commit} bind:saveButtonEl />
    </div>
</ModalBase>

<!-- Bugfix-3 §C11: confirm dialog when closing with unsaved changes. -->
<ConfirmModal
    open={confirmCloseOpen}
    title={$t('common.discardChanges') || 'Discard changes?'}
    message={$t('common.discardChangesMessage')}
    confirmText={$t('common.discard') || $t('common.confirm')}
    cancelText={$t('common.cancel')}
    warning
    onConfirm={confirmDiscardAndClose}
    onCancel={() => {
        confirmCloseOpen = false;
        pendingOpen = null;
    }}
    extraAction={pendingOpen !== null && !commitOnSave ? {label: $t('transactions.form.applyAndOpen'), onclick: () => void applyAndOpen(), testId: 'tx-form-apply-and-open', tone: 'primary'} : undefined}
    zIndex={70}
/>

<TxFormLinkDialogs
    {zIndex}
    pendingChange={links.pendingChange}
    savedLinksView={links.savedLinksView}
    onConfirmChange={links.confirmChange}
    onCancelChange={links.cancelChange}
    pendingRoleBreak={links.pendingRoleBreak}
    roleBreakView={links.roleBreakView}
    onConfirmRoleBreak={links.confirmRoleBreak}
    onCancelRoleBreak={links.cancelRoleBreak}
    onDeleteRoleBreak={links.deleteRoleBreak}
    selfRowRef={links.selfRowRef}
    pickerMode={links.pickerMode}
    pickerRows={links.pickerRows}
    brokerId={draft.broker_id}
    assetLabel={links.assetLabel}
    onPicked={links.handlePicked}
    onPickerClose={links.closePicker}
/>

<TxFormSideModals
    {zIndex}
    bind:createBrokerOpen
    bind:createAssetOpen
    bind:createEventOpen
    onBrokerCreated={handleBrokerCreated}
    onAssetCreated={handleAssetCreated}
    {draft}
    {getBulkContext}
    onEventCreated={(eventId) => (draft = {...draft, asset_event_id: eventId})}
    bind:showFxSyncModal
    {fxSyncDateStart}
    {fxSyncDateEnd}
    {fxSyncPairs}
    onFxSynced={() => {
        if (!hasLocalErrors) scheduler.trigger('manual');
    }}
/>

<style>
    /* Bugfix-5 walkthrough #6: numeric inputs (quantity, cost basis) — hide
       the browser spinner controls so the field reads cleaner alongside the
       hint text and matches the CompactCashCell amount input. */
    :global(.qty-input)::-webkit-outer-spin-button,
    :global(.qty-input)::-webkit-inner-spin-button {
        -webkit-appearance: none;
        margin: 0;
    }
    :global(.qty-input) {
        -moz-appearance: textfield;
        appearance: textfield;
    }

    /* Duplicate-compare highlight: soft amber background + smooth entrance.
       Starts transparent → peaks bright yellow → settles to a light tint.
       animation-fill-mode: forwards keeps the resting state after the animation. */
</style>
