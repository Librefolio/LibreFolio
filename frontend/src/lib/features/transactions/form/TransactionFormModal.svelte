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
    import type {WacMissingPair} from '$lib/features/transactions/wac/missingPairDays';
    import {onDestroy, tick, untrack} from 'svelte';
    import {_ as t, locale} from '$lib/i18n';
    import {currentLanguage} from '$lib/stores/app/language';
    import {X, Check, Pencil, Save} from 'lucide-svelte';
    import {getBrokerIconHtmlById} from '$lib/utils/broker/brokerHelpers';

    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import CloseButton from '$lib/components/ui/button/CloseButton.svelte';
    import ConfirmModal from '$lib/components/ui/modals/ConfirmModal.svelte';
    import WacPreviewSection from '../wac/WacPreviewSection.svelte';

    import {zodiosApi} from '$lib/api';
    import {ensureCurrenciesLoaded} from '$lib/stores/reference/currencyStore';
    import {assetStoreVersion, ensureAssetsLoaded, getAssetInfo, getAllAssets} from '$lib/stores/reference/assetStore';
    import {toasts} from '$lib/stores/app/toastStore.svelte';
    import {ensureBrokersLoaded, getEditableBrokers, brokerStoreVersion, getBrokerRole, type BrokerInfo} from '$lib/stores/reference/brokerStore';
    import {type TransactionTypeCode, type PairFormLayout, getTypeRule, getPairFormLayout, isDraftReadyForValidation, ensureTypesLoaded, isTypesLoaded, getSwapGroup, typesVersion} from '$lib/features/transactions/transactionTypeStore';
    import {createValidateScheduler} from '$lib/features/transactions/useValidateScheduler.svelte';
    import {commitTransactions, validateTransactions} from '$lib/features/transactions/txCommitApi';
    import {type ResolverContext} from '$lib/features/transactions/resolveValidationMessage';
    import {generateUUID} from '$lib/utils/core/uuid';
    import {pairSlug} from '$lib/utils/sync/syncRange';
    import {draftFromTx, dualCreatesOf, dualUpdatesOf, emptyDraftFor, emptyDualTo, txFieldsOf, withPartnerSides} from './txFormDraft';
    import {preFloorDates} from '$lib/features/transactions/preFloorDate';
    import {createTradeEntry} from './txFormTradeEntry.svelte';
    import {createTxFormLinks} from './txFormLinks.svelte';
    import {fetchRewardValue, sameRewardValue, type RewardValueSuggestion} from '$lib/features/transactions/form/rewardValue';
    import {computeTxFormChecks, type TxFormCell, type TxFormCheckKind} from '$lib/features/transactions/form/txFormChecks';
    import {deduplicateIssues, signLabel, signHintKey} from '$lib/features/transactions/form/txFormFields';
    import {isBulkBalanceIssue} from '$lib/features/transactions/bulk/bulkDisplay';
    import {buildCreatePayload, buildUpdateDiff, exactDecimalSign, upgradeAutoToDetail, type TxFields, type TxOriginal} from '$lib/features/transactions/txPayloadHelpers';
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
    import {bulkRowOf, chargeCashDirection, chargesKey, type BulkSavedGroup} from './txCharges';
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
    const COMMIT_ANTI_BOUNCE_MS = 10000;
    let optionalOpen = $state(untrack(() => initialOptionalOpen));
    /** Snapshot of `draft` at modal-open time, used to detect unsaved
     *  changes (Bugfix-3 §C11). */
    let initialDraftKey = $state('');
    let confirmCloseOpen = $state(false);
    /** «Open» waiting for the discard confirmation: what shows the other row once the user confirms. */
    let pendingOpen = $state.raw<(() => void) | null>(null);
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
        untrack(() => {
            // Extract partner info from items[1]
            const injected = _injectedPartner;
            const inaccessFromItems = _inaccessibleFromItems;

            issues = [];
            formError = null;
            commitFailed = false;
            optionalOpen = initialOptionalOpen;
            confirmCloseOpen = false;
            inaccessiblePartnerBrokerId = inaccessFromItems?.broker_id ?? null;
            partnerRow = null;
            loadingPartner = false;
            quantityInputValid = true;
            preFloorConfirmedKey = '';
            checksArmed = false;
            trade.reset();
            formWacResult = null;
            wacCurrencyHint = null;
            dualTo = emptyDualTo();
            if (m === 'create') {
                // C1-fix: when items[0] is present (e.g. editing a 'new' draft
                // from BulkModal), populate from it instead of starting blank.
                if (row) {
                    draft = fromTx(row);
                    // Injected partner for paired drafts
                    if (injected) {
                        partnerRow = injected;
                        const layout = getPairFormLayout(row.type);
                        if (layout) {
                            applyPartnerToDualTo(row, injected, layout);
                        }
                        // Derive costBasisMode from receiver's state
                        if (layout === 'transfer_asset' && (injected as any).cost_basis_mode === 'manual') {
                            costBasisMode = 'manual';
                        } else {
                            costBasisMode = 'auto';
                        }
                        // Restore receiver's cost_basis_override into draft so WacPreviewSection.value is correct
                        if (dualTo.cost_basis_override) {
                            draft = {...draft, cost_basis_override: dualTo.cost_basis_override};
                            // Recover WAC currency hint from the stored sentinel override
                            if (costBasisMode === 'auto' && dualTo.cost_basis_override.code && String(dualTo.cost_basis_override.amount) === '0') {
                                wacCurrencyHint = dualTo.cost_basis_override.code;
                            }
                        }
                    } else {
                        // Solo op (no partner) — use explicit mode from BulkModal when available
                        costBasisMode = row.cost_basis_mode === 'manual' || row.cost_basis_mode === 'auto' ? row.cost_basis_mode : 'auto';
                        // Recover WAC currency hint from stored sentinel override
                        const cbo = row.cost_basis_override;
                        if (costBasisMode === 'auto' && cbo && typeof cbo === 'object' && cbo.code && String(cbo.amount) === '0') {
                            wacCurrencyHint = cbo.code;
                        }
                    }
                } else {
                    draft = emptyDraft();
                    costBasisMode = 'auto';
                }
            } else if ((m === 'edit' || m === 'view') && row) {
                draft = fromTx(row);
                // Use injected partner directly instead of fetching from the API.
                if (injected) {
                    partnerRow = injected;
                    const layout = getPairFormLayout(row.type);
                    if (layout) {
                        applyPartnerToDualTo(row, injected, layout);
                    }
                    // Derive costBasisMode from receiver's state
                    if (layout === 'transfer_asset') {
                        costBasisMode = (injected as any).cost_basis_mode === 'manual' ? 'manual' : 'auto';
                    } else {
                        costBasisMode = row.cost_basis_mode === 'manual' || row.cost_basis_mode === 'auto' ? row.cost_basis_mode : 'auto';
                    }
                    // Restore receiver's cost_basis_override into draft for WacPreviewSection
                    if (dualTo.cost_basis_override) {
                        draft = {...draft, cost_basis_override: dualTo.cost_basis_override};
                        // Recover WAC currency hint from stored sentinel override
                        if (costBasisMode === 'auto' && dualTo.cost_basis_override.code && String(dualTo.cost_basis_override.amount) === '0') {
                            wacCurrencyHint = dualTo.cost_basis_override.code;
                        }
                    }
                } else if (row.related_transaction_id != null && row.related_transaction_id > 0) {
                    // If the row has a linked partner and its type has a pairFormLayout,
                    // fetch the partner for dual-form editing.
                    const layout = getPairFormLayout(row.type);

                    // Bug13-fix: pre-populate dualTo synchronously from partner_broker_id
                    // so the template shows the correct state immediately (lock/name),
                    // BEFORE fetchPartner resolves. Don't gate on `layout` because
                    // getPairFormLayout may return null if types haven't loaded yet.
                    const pBid = row.partner_broker_id;
                    if (pBid != null) {
                        dualTo = {broker_id: pBid, cash: null, date: ''};
                        // If the user has no role on the partner broker, mark it inaccessible now
                        if (getBrokerRole(pBid) == null) {
                            inaccessiblePartnerBrokerId = pBid;
                        }
                    }
                    // Use explicit mode if available (BulkModal); fallback to override heuristic for DB rows
                    costBasisMode = row.cost_basis_mode === 'manual' || row.cost_basis_mode === 'auto' ? row.cost_basis_mode : draft.cost_basis_override ? 'manual' : 'auto';

                    if (layout) {
                        loadingPartner = true;
                        fetchPartner(row);
                    } else {
                        // Types not loaded yet — defer fetchPartner to when types arrive.
                        // The $derived pairLayout will re-trigger via $typesVersion,
                        // but we need to also trigger fetchPartner. Schedule it.
                        loadingPartner = true;
                        void ensureTypesLoaded().then(() => {
                            const l = getPairFormLayout(row.type);
                            if (l) fetchPartner(row);
                            else loadingPartner = false;
                        });
                    }
                } else if (row.related_transaction_id === -1) {
                    // C1-fix: sentinel -1 means "paired but new/no DB id" —
                    // partner should have been injected above. If not, the dual
                    // form will still show (from pairLayout) but partner fields empty.
                    const layout = getPairFormLayout(row.type);
                    void layout; // dual form will activate via pairLayout derived
                    costBasisMode = row.cost_basis_mode === 'manual' || row.cost_basis_mode === 'auto' ? row.cost_basis_mode : 'auto';
                } else {
                    // Standalone edit (no partner) — use explicit mode from BulkModal when available
                    costBasisMode = row.cost_basis_mode === 'manual' || row.cost_basis_mode === 'auto' ? row.cost_basis_mode : 'auto';
                }
            } else {
                draft = emptyDraft();
                costBasisMode = 'auto';
            }
            lastTypeForReset = draft.type;
            links.load(row);
            pendingOpen = null;
            initialDraftKey = baselineKey();
        });
        // Async hydration (brokers + currencies + asset cache for the picked asset).
        void (async () => {
            await Promise.all([ensureBrokersLoaded(), ensureCurrenciesLoaded($currentLanguage), ensureAssetsLoaded(), ensureTypesLoaded()]);
            untrack(() => {
                // P-18 (66 TL-1d): opened before the type rules arrived, `fromTx` read the permissive fallback, so a Buy's
                // amount kept its minus. Rebuild the draft of a saved row standing alone, if nobody has touched it yet.
                const stillShown = open && mode === m && items?.[0] === row;
                const standalone = row != null && (row.related_transaction_id == null || row.related_transaction_id <= 0);
                if (!typesAtOpen && stillShown && (m === 'edit' || m === 'view') && row && standalone && baselineKey() === initialDraftKey) {
                    draft = fromTx(row);
                    lastTypeForReset = draft.type;
                }
            });
            // After brokers loaded, backfill broker_id only if a single broker is
            // available (Bugfix-2 §C9) — otherwise leave it 0 so the user must
            // pick. `forcedBroker` (locked) and `defaultBrokerId` (soft) still win.
            untrack(() => {
                if (mode === 'create' && draft.broker_id === 0) {
                    if (forcedBroker != null) {
                        draft = {...draft, broker_id: forcedBroker};
                    } else if (defaultBrokerId != null) {
                        draft = {...draft, broker_id: defaultBrokerId};
                    } else {
                        const all = getEditableBrokers();
                        if (all.length === 1) draft = {...draft, broker_id: all[0].id};
                    }
                }
                // Refresh the unsaved-changes baseline now that any auto-set
                // broker_id is in place — otherwise the user would be asked
                // to confirm "discard" on a broker we ourselves just picked.
                initialDraftKey = baselineKey();
            });
        })();
    });

    // =========================================================================
    // Dual-form: partner fetch for edit mode
    // =========================================================================

    async function fetchPartner(row: TXReadItem) {
        if (!row.related_transaction_id) return;
        try {
            const results = (await zodiosApi.query_transactions_api_v1_transactions_get({
                queries: {ids: [row.related_transaction_id], limit: 1},
            })) as unknown as TXReadItem[];
            if (results.length > 0) {
                const partner = results[0];
                partnerRow = partner;
                // Bug13-fix: clear pre-set inaccessible flag — partner IS accessible
                inaccessiblePartnerBrokerId = null;
                const layout = getPairFormLayout(row.type);
                if (layout) {
                    applyPartnerToDualTo(row, partner, layout);
                }
            } else {
                // Bug5-fix: partner not accessible — use partner_broker_id to
                // show a placeholder in the dual form "To" side.
                const pBid = row.partner_broker_id;
                if (pBid != null) {
                    const layout = getPairFormLayout(row.type);
                    if (layout && layout !== 'fx') {
                        dualTo = {broker_id: pBid, cash: null, date: row.date};
                    }
                    inaccessiblePartnerBrokerId = pBid;
                }
            }
        } catch (e) {
            console.error('[TransactionFormModal] Failed to fetch partner', e);
        } finally {
            loadingPartner = false;
        }
    }

    function applyPartnerToDualTo(row: TXReadItem, partner: TXReadItem, layout: PairFormLayout) {
        const sides = withPartnerSides(row, partner, layout, {draft, dualTo}, mode);
        draft = sides.draft;
        dualTo = sides.dualTo;
        initialDraftKey = baselineKey();
    }

    /** The form's state as one string: the draft, the pair's other side and the linked charges. */
    function baselineKey(): string {
        return JSON.stringify(draft) + JSON.stringify(dualTo) + links.baselinePart();
    }

    /** A change the form makes itself (a load) joins the baseline, unless the user already changed something. */
    function keepingBaseline(change: () => void) {
        const clean = baselineKey() === initialDraftKey;
        change();
        if (clean) initialDraftKey = baselineKey();
    }

    /** «Open» (F3): show another transaction in this modal; with unsaved changes, after the discard confirmation. */
    function requestOpenTransaction(id: number) {
        requestOpen(() => onOpenTransaction?.(id));
    }

    /** The same on a new row of the Bulk (66 TL-11). */
    function requestOpenRow(tempId: string) {
        requestOpen(() => onOpenRow?.(tempId));
    }

    function requestOpen(show: () => void) {
        if (hasUnsavedChanges()) {
            pendingOpen = show;
            confirmCloseOpen = true;
            return;
        }
        show();
    }

    /** Detect unsaved changes vs. the snapshot taken at modal-open. */
    function hasUnsavedChanges(): boolean {
        if (isReadonly) return false;
        return baselineKey() !== initialDraftKey;
    }

    function requestClose() {
        if (committing) return;
        if (hasUnsavedChanges()) {
            confirmCloseOpen = true;
            return;
        }
        onClose();
    }

    function confirmDiscardAndClose() {
        confirmCloseOpen = false;
        if (pendingOpen !== null) {
            const show = pendingOpen;
            pendingOpen = null;
            show();
            return;
        }
        onClose();
    }

    /** 66 FIX-1: «Apply and go» of the discard window reached from «Open» in the Bulk: the row goes to the Bulk's table as
     *  «Apply» takes it (nothing is saved), then the form shows the other row. A form that cannot apply stays open, its
     *  cells marked, and nothing changes. */
    async function applyAndOpen() {
        const show = pendingOpen;
        confirmCloseOpen = false;
        pendingOpen = null;
        if (show === null || commitOnSave) return;
        if (!canCommit) {
            checksArmed = true;
            void focusFirstMarkedCell();
            return;
        }
        if (await commit()) show();
    }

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

    // =========================================================================
    // Validate scheduler — debounced/manual/idle, always enabled (1 row).
    // =========================================================================

    const scheduler = createValidateScheduler({
        // Auto-fire only when the form is fully complete (both sides for paired) and holds
        // no error of its own (V-37). The manual dispatch ignores `enabled`: «Validate now»
        // checks `hasLocalErrors` itself, in `validateNow`.
        enabled: () => !isReadonly && isFormComplete && !hasLocalErrors,
        draftKey: () => lastDraftKey,
        validateFn: async () => {
            if (isReadonly) return {issuesCount: 0};

            // Build my payload
            const myPayload: Record<string, unknown> = pairLayout ? (mode === 'edit' ? {updates: collectDualUpdates()} : {creates: collectDualCreates()}) : mode === 'edit' ? {updates: [collectUpdate()]} : {creates: [collectCreate()]};

            // Context-aware: merge bulk context if available
            let payload: Record<string, unknown>;
            let myOperation: 'create' | 'update' = mode === 'edit' ? 'update' : 'create';
            // Where my rows sit in the list sent: after the batch's, at the end. The answer names rows by position.
            let myFirst = 0;
            const myCount = (myPayload[`${myOperation}s`] as unknown[]).length;
            const isMyRow = (i: {operation?: unknown; index?: unknown}) => i.operation === myOperation && typeof i.index === 'number' && i.index >= myFirst && i.index < myFirst + myCount;
            if (getBulkContext) {
                const ctx = getBulkContext();
                const mergedCreates = [...(ctx.creates || []), ...((myPayload.creates as Record<string, unknown>[]) || [])];
                const mergedUpdates = [...(ctx.updates || []), ...((myPayload.updates as Record<string, unknown>[]) || [])];
                payload = {};
                if (mergedCreates.length > 0) payload.creates = mergedCreates;
                if (mergedUpdates.length > 0) payload.updates = mergedUpdates;
                if (ctx.deletes?.length > 0) payload.deletes = ctx.deletes;
                myFirst = (myOperation === 'create' ? mergedCreates : mergedUpdates).length - myCount;
            } else {
                payload = myPayload;
            }

            upgradeAutoToDetail(payload);
            const sentKey = lastDraftKey;
            const result = await validateTransactions(payload, {fallback: $t('transactions.form.saveFailed')});
            // Superseded response: the draft moved on while the server was
            // thinking, so this verdict is about a state that no longer exists.
            // The change that moved the key already armed a newer run.
            if (lastDraftKey !== sentKey) return {issuesCount: issues.length};

            if (result.networkError) {
                issues = [{operation: myOperation, index: 0, error: result.networkError}];
            } else {
                // Filter: show only issues for my rows (or global with index=-1)
                const allIssues = result.issues as unknown as ValidationIssue[];
                const mine = getBulkContext ? allIssues.filter((i) => isMyRow(i) || i.index === -1) : allIssues;
                // W42: deduplicate issues by code (both halves produce the same error)
                issues = pairLayout ? deduplicateIssues(mine) : mine;
            }
            lastValidatedDraftKey = sentKey;
            issuesDismissed = false;

            // Phase D: extract wac_results from validate response
            if (costBasisMode === 'auto') {
                const rawResp = result.rawResponse as Record<string, unknown> | null;
                const rawWacResults = (rawResp?.wac_results as Array<Record<string, unknown>> | null | undefined) ?? null;
                if (rawWacResults && rawWacResults.length > 0) {
                    // The backend answers only for rows with a cost_basis_mode: of a pair, the receiving one.
                    const myWr = rawWacResults.find(isMyRow) ?? null;
                    if (myWr) {
                        formWacResult = {
                            wac: (myWr.wac as {code: string; amount: string} | null) ?? null,
                            qualifying_txs: (myWr.wac_qualifying_txs as Array<Record<string, any>>) ?? [],
                            missing_pairs: (myWr.wac_missing_pairs as WacMissingPair[]) ?? [],
                        };
                        // Sync currency hint from backend response (first calc or when null)
                        if (!wacCurrencyHint && formWacResult.wac?.code) {
                            wacCurrencyHint = formWacResult.wac.code;
                        }
                    } else {
                        formWacResult = null;
                    }
                } else {
                    formWacResult = null;
                }
            }

            return {issuesCount: issues.length};
        },
    });

    onDestroy(() => {
        scheduler.dispose();
        if (guideObservedOpen) releaseCreateGuideHost();
    });

    // Trigger 'change' on every meaningful draft mutation.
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
    $effect(() => {
        if (!open || isReadonly) return;
        const key = JSON.stringify(draft) + JSON.stringify(effectiveDualTo) + (wacCurrencyHint ?? '') + `:${$typesVersion}` + chargesKey(links.charges);
        if (key === lastDraftKey) return;
        lastDraftKey = key;
        commitFailed = false;
        scheduler.trigger('change');
    });
    // V-37: when the form's own errors clear, ask the scheduler again. The change that cleared them can reach it
    // while they still stand — the quantity input and the date picker report their validity after the draft
    // moves — and the scheduler drops a change it is not enabled for. Either order ends in one debounced run.
    let hadLocalErrors = false;
    $effect(() => {
        const blocked = hasLocalErrors;
        if (hadLocalErrors && !blocked && open && !isReadonly) scheduler.trigger('change');
        hadLocalErrors = blocked;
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
    // Sanitizers
    // =========================================================================

    function collectCreate(): Record<string, unknown> {
        return buildCreatePayload(draftToTxFields(), rule);
    }

    function collectUpdate(): Record<string, unknown> {
        if (!mainRow) return {};
        const origRule = getTypeRule(mainRow.type as TransactionTypeCode);
        return buildUpdateDiff(draftToTxFields(), mainRow as unknown as TxOriginal, rule, origRule);
    }

    /** The form draft as the payload builders read it. */
    function draftToTxFields(): TxFields {
        return txFieldsOf(draft, costBasisMode, wacCurrencyHint);
    }

    /** Handle WAC currency chip change — re-trigger validate without switching to manual */
    function onWacCurrencyChange(code: string) {
        wacCurrencyHint = code;
        formWacResult = null; // clear stale result to show placeholder while recalculating
        // Re-trigger validate to recompute WAC in new currency
        scheduler.trigger('change');
    }

    // =========================================================================
    // Dual-form collect helpers
    // =========================================================================

    function collectDualCreates(): Record<string, unknown>[] {
        // Bug14-fix: reuse existing link_uuid in edit mode so BulkModal can
        // match the hidden partner draft; only generate a new UUID for create.
        const linkUuid = draft.link_uuid || generateUUID();
        if (!pairLayout) return [collectCreate()];
        return dualCreatesOf(pairLayout, draftToTxFields(), effectiveDualTo, linkUuid);
    }

    function collectDualUpdates(): Record<string, unknown>[] {
        if (!mainRow || !partnerRow) return [];
        return dualUpdatesOf(collectDualCreates(), pairLayout, mainRow, partnerRow, costBasisMode);
    }

    // =========================================================================
    // Local errors (V-37): «Validate now» and the first field to fix
    // =========================================================================

    /** The scrollable form body, searched by `focusFirstMarkedCell`. */
    let formBodyEl = $state<HTMLDivElement | undefined>(undefined);

    /**
     * Moves the focus to the first marked cell in screen order. Each cell is a `[data-cell]` wrapper that carries
     * `data-cell-invalid` while it is marked, so `querySelector` returns the first in document order whatever the layout
     * (single, pair, FX); the focus goes to the first control inside it — the typed field, or the combobox.
     */
    async function focusFirstMarkedCell() {
        await tick();
        const cell = formBodyEl?.querySelector<HTMLElement>('[data-cell][data-cell-invalid]');
        // The typed field or the combobox first: the date picker's calendar button comes before its text field in the DOM.
        (cell?.querySelector<HTMLElement>('input:not([disabled]), [role="combobox"]') ?? cell?.querySelector<HTMLElement>('button:not([disabled])'))?.focus();
    }

    /**
     * «Validate now» (V-37b) is always available. It arms the marks, then asks the form first: required fields, then
     * format. With anything wrong it marks every wrong cell, leads to the first and does not call the server; with
     * nothing wrong it validates.
     */
    function validateNow() {
        checksArmed = true;
        if (formChecks.length > 0) {
            void focusFirstMarkedCell();
            return;
        }
        scheduler.trigger('manual');
    }

    // =========================================================================
    // Commit
    // =========================================================================

    /** «Save», or «Apply» in the Bulk; whether the form handed its row on (66 FIX-1: «Apply and go» goes on only then). */
    async function commit(): Promise<boolean> {
        if (isReadonly || committing) return false;
        // Client-side dual validation
        if (pairLayout && dualValidationError) {
            formError = dualValidationError;
            return false;
        }
        // V-37: Apply is disabled while the form holds an error of its own; this guard
        // covers a click that lands before the button repaints.
        if (hasLocalErrors) {
            checksArmed = true;
            void focusFirstMarkedCell();
            return false;
        }
        // D-P4: a date before 1900 waits for its confirmation (the banner has the button).
        if (preFloorPending) return false;
        // Bugfix-5 §A4: when wired from the BulkModal, "Apply" pushes the draft
        // back to the parent grid instead of committing to the backend.
        if (!commitOnSave) {
            if (pairLayout) {
                // Dual mode: emit full pair payload so BulkModal can create
                // both the visible draft and the hidden partner draft.
                const items = collectDualCreates();
                const payload: Record<string, unknown> = {
                    _dual: true,
                    _items: items,
                    _partnerBrokerId: effectiveDualTo.broker_id,
                    _partnerCash: effectiveDualTo.cash,
                    _partnerDate: effectiveDualTo.date,
                    _cost_basis_mode: costBasisMode,
                    _wac_currency_hint: wacCurrencyHint,
                };
                // Also carry the "from" side fields for applyFormPayload
                Object.assign(payload, items[0]);
                // 66 TL-15: a type of pair has no link, so the choices of the role-break window ride along: the Bulk applies them.
                Object.assign(payload, links.linkChoices());
                onPushDraft?.(payload);
            } else {
                const payload = collectCreate();
                (payload as any)._cost_basis_mode = costBasisMode;
                (payload as any)._wac_currency_hint = wacCurrencyHint;
                // Project 66: every charge draft, all states; the Bulk saves them with the parent (lot F7).
                if (links.chargesEditable && links.showCharges) (payload as any)._charges = $state.snapshot(links.charges);
                // F3: the charge unlinked from its parent in this form; the Bulk saves it (lot F7).
                // 66 TL-12: an unlink confirmed by a change of type still goes, though the form no longer shows «Linked to».
                // 66 TL-15: so do the choices of the role-break window (`linkChoices`).
                Object.assign(payload, links.linkChoices());
                // F4: the parent picked for a charge that has none; the Bulk saves it (lot F7).
                // 66 PARENT-PICK: a new row of the Bulk by its key (`op-<tempId>`), a saved one by its id.
                if (links.chargesEditable && links.showParent && links.parentPending) {
                    if (links.pickedKey !== null) (payload as any)._parent_link_key = links.pickedKey;
                    else (payload as any)._parent_link = links.parentPending.id;
                }
                onPushDraft?.(payload);
            }
            onClose();
            return true;
        }
        committing = true;
        formError = null;
        commitFailed = false;
        // Anti-bounce: if draft unchanged and < 10s since last commit attempt, skip.
        const currentKey = lastDraftKey;
        if (currentKey === lastCommitDraftKey && Date.now() - lastCommitAt < COMMIT_ANTI_BOUNCE_MS) {
            committing = false;
            return false;
        }
        try {
            // Build payload based on mode + pairLayout
            const payload: Record<string, unknown> = pairLayout ? (mode === 'edit' && partnerRow ? {updates: collectDualUpdates()} : {creates: collectDualCreates()}) : mode === 'edit' ? {updates: [collectUpdate()]} : {creates: [collectCreate()]};

            const result = await commitTransactions(payload, {fallback: $t('transactions.form.saveFailed')});
            if (result.networkError) {
                formError = result.networkError;
                return false;
            }
            if (!result.committed) {
                issues = result.issues as unknown as ValidationIssue[];
                issuesDismissed = false;
                commitFailed = true;
                return false;
            }
            onCommitted?.({transaction_id: result.results?.[0]?.ids?.[0] ?? null});
            onClose();
            return true;
        } finally {
            committing = false;
            lastCommitDraftKey = currentKey;
            lastCommitAt = Date.now();
        }
    }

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
    function applyAsset(v: number | null) {
        draft = {...draft, asset_id: v};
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
    // Sync FX (WAC FX unavailable recovery)
    // =========================================================================

    async function handleSyncFx() {
        // Collect pairs and dates from wacFxUnavailable issues (pair_details has dates)
        const pairs: string[] = [];
        const allDates: string[] = [];
        for (const issue of issues) {
            if (issue.code === 'wacFxUnavailable' && issue.params) {
                if (issue.params.pairs) {
                    for (const p of issue.params.pairs) {
                        if (!pairs.includes(p)) pairs.push(p);
                    }
                }
                if (issue.params.pair_details) {
                    for (const pd of issue.params.pair_details as Array<{pair: string; dates: string[]}>) {
                        allDates.push(...(pd.dates ?? []));
                    }
                }
            }
        }
        if (pairs.length === 0) return;
        // The sync's own spelling of a pair: "USD/EUR" → "EUR-USD", alphabetical, each pair once.
        fxSyncPairs = [...new Set(pairs.map(pairSlug).filter((pair): pair is string => pair !== null))];
        // Use min/max dates from backend (covers all needed dates), fallback to draft.date
        const sortedDates = allDates.length > 0 ? allDates.sort() : [draft.date];
        fxSyncDateStart = sortedDates[0] ?? draft.date;
        fxSyncDateEnd = sortedDates[sortedDates.length - 1] ?? draft.date;
        showFxSyncModal = true;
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
        links.changeContext({asset_id: assetId}, () => (draft = {...draft, asset_id: assetId}));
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
        <div class="flex items-center justify-between gap-2 p-5 pb-4 border-b border-lf-subtle shrink-0">
            <h2 class="min-w-0 break-words text-lg font-semibold text-lf-primary" data-testid="tx-form-title">
                {#if pairLayout}
                    {#if pairLayout === 'fx'}💱{:else if pairLayout === 'transfer_asset'}📦{:else}🏦{/if}
                    {#if mode === 'edit'}
                        ✎ {dualTitle}
                        {#if mainRow?.id != null && mainRow?.related_transaction_id != null && mainRow.related_transaction_id > 0}
                            #{mainRow.id} ↔ #{mainRow.related_transaction_id}
                        {:else if mainRow?.id != null}
                            #{mainRow.id}
                        {:else}
                            {$t('transactions.form.newPair')}
                        {/if}
                    {:else if mode === 'view'}
                        👁 {dualTitle}
                        {#if mainRow?.id != null && mainRow?.related_transaction_id != null && mainRow.related_transaction_id > 0}
                            #{mainRow.id} ↔ #{mainRow.related_transaction_id}
                        {:else if mainRow?.id != null}
                            #{mainRow.id}
                        {/if}
                    {:else}{dualTitle}{/if}
                {:else if mode === 'create'}
                    ➕ {$t('transactions.form.titleCreate')}
                {:else if mode === 'edit'}
                    ✎ {$t('transactions.form.titleEdit')} #{mainRow?.id}
                {:else}
                    👁 {$t('transactions.form.titleView')} #{mainRow?.id}
                {/if}
            </h2>
            <div class="flex shrink-0 items-center gap-1">
                {#if isReadonly && onSwitchToEdit && canEdit}
                    <Button label={$t('transactions.form.titleEdit') || 'Edit'} icon={Pencil} display="icon" variant="ghost" onclick={onSwitchToEdit} data-testid="tx-form-switch-edit" />
                {/if}
                <CloseButton onclick={requestClose} data-testid="tx-form-close" />
            </div>
        </div>

        <!-- ============================================================= -->
        <!-- Body (scrollable) -->
        <!-- ============================================================= -->
        <div class="overflow-y-auto flex-1 min-h-0 px-5 py-4 space-y-4" data-testid="tx-form-body" data-guide-scroll-root bind:this={formBodyEl}>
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
        <div class="flex items-center justify-between gap-2 px-5 py-3 border-t border-lf-subtle shrink-0 text-xs">
            <div class="flex items-center gap-2 flex-wrap">
                {#if !isReadonly}
                    <Button label={$t('transactions.validate.now')} display="auto" hideWordBelow="sm" variant="ghost-strong" size="sm" onclick={validateNow} data-testid="tx-form-validate-now">
                        {#snippet leading()}⚡{/snippet}
                    </Button>
                {/if}
                {#if markedCount > 0}
                    <span class="text-[11px] text-lf-danger" data-testid="tx-form-check-summary" data-check-count={markedCount}>{$t('transactions.validate.checkSummary', {values: {n: markedCount}})}</span>
                {:else if scheduler.state.isValidating || scheduler.state.isPending}
                    <span class="text-[11px] text-lf-muted">{$t('transactions.validate.validating')}</span>
                {:else if isFreshlyValid}
                    <span class="text-lf-success text-xs flex items-center gap-1" data-testid="tx-form-valid-inline">
                        <Check size={14} />
                        {$t('transactions.validate.ok')}
                    </span>
                {/if}
            </div>
            <div class="flex items-center gap-2">
                <Button label={isReadonly ? $t('common.close') || 'Close' : $t('common.cancel')} icon={X} display="auto" hideWordBelow="sm" onclick={requestClose} data-testid="tx-form-cancel" />
                {#if !isReadonly}
                    <!-- D2 (85 BTN-4): while saving, the spinner takes the icon's place and «Saving…» the word, so the button never
                         goes blank; below `sm` the icon (or the spinner) stays alone. -->
                    <Button
                        label={commitOnSave ? $t('common.save') : $t('common.apply')}
                        icon={commitOnSave ? Save : Check}
                        display="auto"
                        hideWordBelow="sm"
                        variant="primary"
                        busy={committing}
                        busyLabel={$t('common.saving')}
                        disabled={!canCommit}
                        onclick={commit}
                        bind:element={saveButtonEl}
                        data-testid="tx-form-save"
                    />
                {/if}
            </div>
        </div>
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
