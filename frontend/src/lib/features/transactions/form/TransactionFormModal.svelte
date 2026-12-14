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
    import {todayIso} from '$lib/utils/dateOnly';
    import {onDestroy, tick, untrack} from 'svelte';
    import {_ as t, locale} from '$lib/i18n';
    import {currentLanguage} from '$lib/stores/app/language';
    import {X, ArrowRight, ArrowDown, Check, Pencil, Save, Info, Unlink} from 'lucide-svelte';
    import {getRoleIcon, getRoleIconColor} from '$lib/utils/broker/brokerRoleHelpers';
    import {getBrokerIconHtmlById} from '$lib/utils/broker/brokerHelpers';

    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import CloseButton from '$lib/components/ui/button/CloseButton.svelte';
    import Tooltip from '$lib/components/ui/feedback/Tooltip.svelte';
    import AssetSelect from '$lib/components/ui/select/AssetSelect.svelte';
    import BrokerSearchSelect from '$lib/components/ui/select/BrokerSearchSelect.svelte';
    import BrokerIcon from '$lib/components/ui/display/BrokerIcon.svelte';
    import SingleDatePicker from '$lib/components/ui/date/SingleDatePicker.svelte';
    import TagInput from '$lib/components/ui/input/TagInput.svelte';
    import ExactQuantityInput from '$lib/components/ui/input/ExactQuantityInput.svelte';
    import InfoBanner from '$lib/components/ui/feedback/InfoBanner.svelte';
    import ConfirmModal from '$lib/components/ui/modals/ConfirmModal.svelte';
    import CompactCashCell from '$lib/features/transactions/form/CompactCashCell.svelte';
    import FxSyncModal from '$lib/features/fx/FxSyncModal.svelte';
    import TransactionTypeSearchSelect from '../TransactionTypeSearchSelect.svelte';
    import WacPreviewSection from '../wac/WacPreviewSection.svelte';
    import AssetEventPicker from '../events/AssetEventPicker.svelte';
    import EventCreateMiniModal from '../events/EventCreateMiniModal.svelte';
    import BrokerModal from '$lib/features/brokers/BrokerModal.svelte';
    import AssetModal from '$lib/features/assets/AssetModal.svelte';

    import {zodiosApi} from '$lib/api';
    import {ensureCurrenciesLoaded} from '$lib/stores/reference/currencyStore';
    import {assetStoreVersion, ensureAssetsLoaded, getAssetInfo, getAllAssets, refreshAllAssets} from '$lib/stores/reference/assetStore';
    import {toasts} from '$lib/stores/app/toastStore.svelte';
    import {ensureBrokersLoaded, getEditableBrokers, brokerStoreVersion, refreshAllBrokers, getBrokerInfo, getBrokerRole, type BrokerInfo} from '$lib/stores/reference/brokerStore';
    import {type TransactionTypeCode, type PairFormLayout, TX_TYPES, getTransactionTypeIconUrl, getTypeRule, getPairFormLayout, isDraftReadyForValidation, ensureTypesLoaded, isTypesLoaded, getSwapGroup, typesVersion} from '$lib/features/transactions/transactionTypeStore';
    import {createValidateScheduler} from '$lib/features/transactions/useValidateScheduler.svelte';
    import {commitTransactions, validateTransactions} from '$lib/features/transactions/txCommitApi';
    import {resolveIssueMessage, type ResolverContext} from '$lib/features/transactions/resolveValidationMessage';
    import {sanitizeHtml} from '$lib/utils/core/sanitizeHtml';
    import {generateUUID} from '$lib/utils/core/uuid';
    import {normalizeDecimalInput} from '$lib/utils/core/parseDecimalInput';
    import {preFloorDates} from '$lib/features/transactions/preFloorDate';
    import {calculateTradeValue, tradeHasUnitPrice, type TradeAmountDriver} from '$lib/features/transactions/form/txTradeAmount';
    import {fetchRewardValue, sameRewardValue, type RewardValueSuggestion} from '$lib/features/transactions/form/rewardValue';
    import {computeTxFormChecks, type TxFormCell, type TxFormCheckKind} from '$lib/features/transactions/form/txFormChecks';
    import {deduplicateIssues, signLabel, signHintKey} from '$lib/features/transactions/form/txFormFields';
    import {isBulkBalanceIssue} from '$lib/features/transactions/bulk/bulkDisplay';
    import {applySign, buildCreatePayload, buildSignedCash, buildUpdateDiff, diffDualItem, buildDualCreatePayloads, exactDecimalSign, upgradeAutoToDetail, type TxFields, type TxOriginal, type TxDualSide, type PairFormLayout as PayloadPairLayout} from '$lib/features/transactions/txPayloadHelpers';
    import {lookupFxRate, type FxDataPoint} from '$lib/features/fx/fxStoreRegistry';
    import {computeFxConversionInfo, buildFxTooltipData, buildFxTooltipHtml} from '$lib/features/fx/fxConversionHelper';
    import type {TXReadItem} from '../types';
    import {type FormModalItems, isInaccessible} from '../resolveFormItems';
    import {guideAnchors} from '$lib/features/onboarding/guideAnchors.svelte';
    import {onboardingGuide} from '$lib/features/onboarding/onboardingGuide.svelte';
    import {formatFixed} from '$lib/utils/core/formatFixed';
    import type {DualDraftTo, FormDraft, TxFormWacResult, ValidationIssue} from './txFormTypes';
    import TxFormBanners from './TxFormBanners.svelte';
    import TxFormPairSection from './TxFormPairSection.svelte';
    import TxFormSingleSection from './TxFormSingleSection.svelte';
    import TxFormOptionalSection from './TxFormOptionalSection.svelte';
    import TxFormChargesSection from './TxFormChargesSection.svelte';
    import TxFormParentSection from './TxFormParentSection.svelte';
    import TransactionPickerModal from '../bulk/TransactionPickerModal.svelte';
    import {notify} from '$lib/stores/app/notify.svelte';
    import {
        brokenSavedLinks,
        bulkRowOf,
        chargeCashDirection,
        chargeFromPicked,
        chargeRowsMissingAmount,
        chargesFromRows,
        chargesKey,
        linkedCharges,
        roleBreak,
        mergeSavedGroup,
        type BulkSavedGroup,
        type ChargeDraft,
        type HandedNewParent,
        type LinkContext,
        type RoleBreak,
        type RoleBreakParent,
    } from './txCharges';
    import {txRowRef} from '../chargeLinkRules';
    import {transactionTypeName} from '../transactionTypeName';
    import TxGroupTree from '../links/TxGroupTree.svelte';
    import TxChangeBlock, {type TxChange} from '../links/TxChangeBlock.svelte';
    import {roleBreakTree, savedLinksTree, type GroupRow, type GroupRowSource} from '../links/txGroupRows';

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

    function emptyDraft(): FormDraft {
        const brokers = getEditableBrokers();
        // Bugfix-2 §C9: only auto-pick a broker if exactly one is available;
        // otherwise leave the field empty (0 = unset sentinel) so the user
        // is forced to choose consciously. defaultBrokerId (soft, editable) wins
        // over that heuristic but not over forcedBroker (hard-locked).
        const defaultBroker = forcedBroker ?? defaultBrokerId ?? (brokers.length === 1 ? brokers[0].id : 0);
        return {
            broker_id: defaultBroker,
            asset_id: null,
            type: 'BUY',
            date: todayIso(),
            // Empty on purpose (T1-b): a pre-filled "0" forces the user to
            // cursor around it just to type decimals. Validation already
            // rejects empty/zero until a real quantity is typed.
            quantity: '',
            cash: null,
            tags: [],
            description: '',
            asset_event_id: null,
            cost_basis_override: null,
            link_uuid: null,
        };
    }

    function emptyDualTo(): DualDraftTo {
        return {broker_id: 0, cash: null, date: todayIso()};
    }

    function fromTx(tx: TXReadItem, opts: {regenerateLink?: boolean} = {}): FormDraft {
        const txRule = getTypeRule(tx.type);
        // Auto-sign: show positive values for auto-negated types
        // Also normalize paired types (transfer_asset, transfer_cash) — the dual
        // form always displays absolute values; sign is determined by From/To sides.
        let qty = tx.quantity;
        if (txRule.quantityRule === 'negative' || txRule.pairFormLayout != null) {
            qty = applySign(qty, 'positive');
        }
        let cash = tx.cash ? {code: tx.cash.code, amount: tx.cash.amount} : null;
        // Paired cash editors show magnitudes; the collector signs the two legs.
        if (cash && (txRule.cashSign === 'negative' || (txRule.requiresPair && mode !== 'view'))) {
            cash = {code: cash.code, amount: applySign(cash.amount, 'positive')};
        }
        return {
            broker_id: tx.broker_id,
            asset_id: tx.asset_id ?? null,
            type: tx.type as TransactionTypeCode,
            // T3: the date is always preserved — duplicating is how users fix a
            // misclassified historical row, and resetting to today destroyed
            // exactly the field they needed to keep.
            date: tx.date,
            quantity: qty,
            cash,
            tags: [...(tx.tags ?? [])],
            description: tx.description ?? '',
            asset_event_id: tx.asset_event_id ?? null,
            cost_basis_override: (() => {
                const cbo = tx.cost_basis_override;
                if (!cbo) return null;
                if (typeof cbo === 'object' && cbo !== null) return {code: String((cbo as any).code ?? ''), amount: String((cbo as any).amount ?? '')};
                // Legacy string "42.50" (no currency) → use TX cash code as fallback
                const s = String(cbo).trim();
                if (!s) return null;
                const parts = s.split(/\s+/);
                if (parts.length >= 2) return {amount: parts[0], code: parts[1]};
                return {amount: parts[0], code: tx.cash?.code ?? ''};
            })(),
            link_uuid: opts.regenerateLink ? generateUUID() : null,
        };
    }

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
    /** Linked charges of a parent (project 66, issue #25): every draft, all states (`txCharges.ts`). The section shows
     *  the linked ones; the Bulk receives them all (`_charges`) and saves them (lot F7). */
    let charges = $state<ChargeDraft[]>([]);
    let chargesLoad = $state<'loading' | 'ready' | 'error'>('ready');
    /** Guards the charges' load: an answer for a row the form no longer shows is dropped. */
    let chargesRequest = 0;
    /** The parent of a charge (F3): loaded by id, and whether the user unlinked the charge in this form. */
    let parentRow = $state<TXReadItem | null>(null);
    let parentLoad = $state<'loading' | 'ready' | 'error'>('ready');
    let parentUnlinked = $state(false);
    let parentRequest = 0;
    /** 66 DLG-3: the other charges of a SAVED parent (`GET ?parent_ids`), for the windows that draw the group (DLG-4, DLG-5).
     *  Two slots, each its own read beside the parent's (`ids`), so either may fail alone: the parent the row arrives with,
     *  read at opening, and the one picked here, read at the pick and valid only while it is the one picked. Read only in
     *  the Bulk's form of a new row (`groupReads`), the only one whose windows draw the group. */
    type ParentGroup = {parentId: number | null; state: 'none' | 'loading' | 'ready' | 'error'; rows: TXReadItem[]};
    /** 66 PARENT-PICK: a row of the Bulk the parent picker offers: a new one has its key, its name and its group. */
    type BulkPickedRow = TXReadItem & {_bulkKey?: string; _rowRef?: string; _bulkHanded?: HandedNewParent};
    const NO_GROUP: ParentGroup = {parentId: null, state: 'none', rows: []};
    let savedGroup = $state.raw<ParentGroup>(NO_GROUP);
    let pickedGroup = $state.raw<ParentGroup>(NO_GROUP);
    let savedGroupRequest = 0;
    let pickedGroupRequest = 0;
    /** «Open» waiting for the discard confirmation: what shows the other row once the user confirms. */
    let pendingOpen = $state.raw<(() => void) | null>(null);
    /** F4: the transaction picked as this charge's parent, linked when the host saves. */
    let parentPending = $state<TXReadItem | null>(null);
    /** F4: the picker, for the charges of this parent or for the parent of this charge. */
    let pickerMode = $state<'charges' | 'parent' | null>(null);
    let pickerRows = $state<TXReadItem[]>([]);
    /** 66 TL-11: the Bulk's new rows picked in this opening (`op-<tempId>`). */
    let pickedKeys = $state.raw<ReadonlySet<string>>(new Set());
    /** 66 TL-12: a change of broker or asset waiting for the confirmation, with the saved transactions it would unlink:
     *  the saved charges under this new parent (`chargeKeys`), the saved parent of this new charge (`parent`), the saved
     *  sisters under its new parent (`siblings`). Nothing of it reaches the draft before «Confirm». DLG-5: `change` is «The
     *  change», `from` and `to` the field's values by name (`null`: none); the rest the window draws is `savedLinksView`. */
    let pendingChange = $state.raw<{apply: () => void; chargeKeys: string[]; parent: boolean; siblings: number[]; change: TxChange; from: string | null; to: string | null} | null>(null);
    /** 66 TL-16: the saved charges beside this new charge under its new parent that «Unlink» took out of the group; the Bulk
     *  unlinks them (`_sibling_unlink`) before the group moves together. */
    let siblingUnlink = $state.raw<number[]>([]);
    /** Raised when a change is refused: the selects hold their own value, so they are drawn again on the draft's. */
    let revertSeq = $state(0);
    /** 66 TL-15: a change of type that would take this new row out of its role in a link, waiting for the answer. Nothing
     *  of it reaches the draft before «Unlink» or «Delete». DLG-4: only the change is kept; what the window draws (the
     *  group, «After», why «Delete…» is missing) is derived from the form's data as it is now (`roleBreakView`). */
    let pendingRoleBreak = $state.raw<{apply: () => void; reason: 'type' | 'no-asset'; change: TxChange; found: RoleBreak; deleteLabel: string | null} | null>(null);
    /** 66 TL-15: «Delete the <type>» from a charge's window: its new parent leaves the Bulk on «Apply» (with `parentUnlinked`). */
    let parentDelete = $state(false);
    /** 66 TL-15: the parent's window answered, so `_charges` goes even when the new type hides the section. */
    let chargesBroken = $state(false);
    /** 66 FIX-1: the new rows of the Bulk the link choices remove on «Apply»: a new parent deleted with its last charge,
     *  the Bulk's new charges marked «delete» (one typed here is no row of the Bulk). The Bulk keeps the ones it owns. */
    let deletePreview = $derived.by<string[]>(() => {
        if (!chargesEditable) return [];
        const going: string[] = [];
        const parentKey = parentUnlinked && parentDelete ? bulkRowOf(newParent?.key ?? '') : null;
        if (parentKey !== null) going.push(parentKey);
        for (const charge of charges) {
            const key = charge.id === null && charge.state === 'delete' ? bulkRowOf(charge.key) : null;
            if (key !== null) going.push(key);
        }
        return going;
    });
    $effect(() => {
        const going = deletePreview;
        untrack(() => onDeletePreview?.(going));
    });
    /** 66 TL-15b: the row's broker, asset and date when «Unlink» set its charges free (the parent's window), before the
     *  new type could drop the asset; the Bulk gives them to the new charges freed when no row of its own was edited. */
    let breakBefore = $state.raw<{broker_id: number; asset_id: number | null; date: string} | null>(null);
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
            tradeEntryMode = 'amount';
            unitPrice = '';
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
            startChargesLoad(row);
            startParentLoad(row);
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

    /** C1-fix: apply partner data to the dual-form "To" side. Shared by
     *  both `fetchPartner` (API) and items[1] injection. */
    function applyPartnerToDualTo(row: TXReadItem, partner: TXReadItem, layout: PairFormLayout) {
        if (layout === 'fx') {
            const myAmount = Number(row.cash?.amount ?? 0);
            const partnerAmount = Number(partner.cash?.amount ?? 0);
            if (myAmount > 0 && partnerAmount < 0) {
                draft = fromTx(partner);
                dualTo = {
                    broker_id: partner.broker_id,
                    cash: row.cash ? {code: row.cash.code, amount: applySign(row.cash.amount, 'positive')} : null,
                    date: row.date,
                };
            } else {
                dualTo = {
                    broker_id: partner.broker_id,
                    cash: partner.cash ? {code: partner.cash.code, amount: applySign(partner.cash.amount, 'positive')} : null,
                    date: partner.date,
                };
            }
        } else if (layout === 'transfer_asset') {
            const myQtySign = exactDecimalSign(row.quantity) ?? 0;
            if (myQtySign > 0) {
                // row is receiver (qty>0), partner is sender (qty<0)
                draft = fromTx(partner);
                dualTo = {broker_id: row.broker_id, cash: null, date: row.date, cost_basis_override: row.cost_basis_override ? (typeof row.cost_basis_override === 'object' ? (row.cost_basis_override as {code: string; amount: string}) : null) : null};
            } else {
                // row is sender (qty<0), partner is receiver (qty>0)
                dualTo = {broker_id: partner.broker_id, cash: null, date: partner.date, cost_basis_override: partner.cost_basis_override ? (typeof partner.cost_basis_override === 'object' ? (partner.cost_basis_override as {code: string; amount: string}) : null) : null};
            }
            // Sender draft must have empty cost_basis_override
            draft = {...draft, cost_basis_override: null};
            // Dual form always shows absolute qty — sign is determined by From/To sides
            draft = {...draft, quantity: applySign(draft.quantity, 'positive')};
        } else if (layout === 'transfer_cash') {
            const myAmount = Number(row.cash?.amount ?? 0);
            const fromRow = myAmount < 0 ? row : partner;
            const toRow = myAmount < 0 ? partner : row;
            draft = fromTx(fromRow);
            if (draft.cash) {
                draft = {...draft, cash: {code: draft.cash.code, amount: applySign(draft.cash.amount, 'positive')}};
            }
            dualTo = {broker_id: toRow.broker_id, cash: null, date: toRow.date};
        }
        // B1-fix: if the pair has mismatched description, concatenate with explanatory note
        const rowDesc = row.description ?? '';
        const partnerDesc = partner.description ?? '';
        if (rowDesc !== partnerDesc) {
            const parts: string[] = [];
            if (rowDesc) parts.push(rowDesc);
            if (partnerDesc) parts.push(partnerDesc);
            draft = {...draft, description: parts.join(' | ') + ' [auto-merged: pair had mismatched descriptions]'};
        }
        // B1-fix: if the pair has mismatched tags, union them
        const rowTags = row.tags ?? [];
        const partnerTags = partner.tags ?? [];
        if (JSON.stringify([...rowTags].sort()) !== JSON.stringify([...partnerTags].sort())) {
            const merged = [...new Set([...rowTags, ...partnerTags])].sort();
            draft = {...draft, tags: merged};
        }
        initialDraftKey = baselineKey();
    }

    /** The form's state as one string: the draft, the pair's other side and the linked charges. */
    function baselineKey(): string {
        return (
            JSON.stringify(draft) +
            JSON.stringify(dualTo) +
            chargesKey(charges) +
            (parentUnlinked ? '|parent-unlinked' : '') +
            (parentDelete ? '|parent-delete' : '') +
            (parentPending ? `|parent-link:${pickedKey ?? parentPending.id}` : '') +
            (siblingUnlink.length > 0 ? `|sibling-unlink:${siblingUnlink.join(',')}` : '')
        );
    }

    /**
     * The linked charges of the row the form opens on (project 66): the ones the Bulk hands over (`_charges`, lot F7),
     * or those saved (`GET /transactions?parent_ids=…`) when the row is a saved transaction that may have some. A late
     * answer for another row is dropped; the rows loaded become part of the baseline unless the user already changed
     * something.
     */
    function startChargesLoad(row: TXReadItem | null) {
        const request = ++chargesRequest;
        pickedKeys = new Set();
        chargesBroken = false;
        breakBefore = null;
        const handed = (row as unknown as {_charges?: unknown} | null)?._charges;
        if (Array.isArray(handed)) {
            charges = handed as ChargeDraft[];
            chargesLoad = 'ready';
            return;
        }
        charges = [];
        const id = row?.id ?? 0;
        if (!row || id <= 0 || row.charges_count === 0 || (row.type as string) === 'FEE' || (row.type as string) === 'TAX') {
            chargesLoad = 'ready';
            return;
        }
        chargesLoad = 'loading';
        void (async () => {
            try {
                const rows = (await zodiosApi.query_transactions_api_v1_transactions_get({queries: {parent_ids: [id]}} as never)) as TXReadItem[];
                if (request !== chargesRequest) return;
                const clean = baselineKey() === initialDraftKey;
                charges = chargesFromRows(rows.filter((charge) => charge.parent_transaction_id === id));
                chargesLoad = 'ready';
                if (clean) initialDraftKey = baselineKey();
            } catch {
                if (request !== chargesRequest) return;
                chargesLoad = 'error';
            }
        })();
    }

    /** The parent of the charge the form opens on (F3), fetched by id; a late answer for another row is dropped. */
    function startParentLoad(row: TXReadItem | null) {
        const request = ++parentRequest;
        parentRow = null;
        parentUnlinked = false;
        parentDelete = false;
        parentPending = null;
        siblingUnlink = [];
        pickerMode = null;
        pendingChange = null;
        pendingRoleBreak = null;
        const id = row?.parent_transaction_id ?? 0;
        pickedGroupRequest++;
        pickedGroup = NO_GROUP;
        startGroupLoad('saved', id > 0 ? id : null, row?.id ?? null);
        if (!id || id <= 0) {
            parentLoad = 'ready';
            return;
        }
        parentLoad = 'loading';
        void (async () => {
            try {
                const rows = (await zodiosApi.query_transactions_api_v1_transactions_get({queries: {ids: [id]}} as never)) as TXReadItem[];
                if (request !== parentRequest) return;
                parentRow = (rows ?? []).find((candidate) => candidate.id === id) ?? null;
                parentLoad = parentRow ? 'ready' : 'error';
            } catch {
                if (request !== parentRequest) return;
                parentLoad = 'error';
            }
        })();
    }

    /** 66 DLG-3: the other charges of the saved parent `parentId` (`null`: none) into one slot; a late answer for an earlier
     *  read of that slot is dropped. `selfId` is this row, never one of the others. */
    function startGroupLoad(slot: 'saved' | 'picked', parentId: number | null, selfId: number | null) {
        const request = slot === 'saved' ? ++savedGroupRequest : ++pickedGroupRequest;
        const current = () => request === (slot === 'saved' ? savedGroupRequest : pickedGroupRequest);
        const set = (group: ParentGroup) => (slot === 'saved' ? (savedGroup = group) : (pickedGroup = group));
        if (parentId === null || !groupReads) {
            set(NO_GROUP);
            return;
        }
        set({parentId, state: 'loading', rows: []});
        void (async () => {
            try {
                const rows = (await zodiosApi.query_transactions_api_v1_transactions_get({queries: {parent_ids: [parentId]}} as never)) as TXReadItem[];
                if (!current()) return;
                set({parentId, state: 'ready', rows: (rows ?? []).filter((charge) => charge.parent_transaction_id === parentId && charge.id !== selfId)});
            } catch {
                if (!current()) return;
                set({parentId, state: 'error', rows: []});
            }
        })();
    }

    /** The asset rule of a link (rule 3): the same asset, or none on both sides. */
    function sameAsset(row: TXReadItem): boolean {
        return (row.asset_id ?? null) === (draft.asset_id ?? null);
    }

    /** The asset as the picker's filter label names it. */
    function assetLabel(): string {
        return draft.asset_id != null ? getAssetInfo(draft.asset_id)?.display_name || `#${draft.asset_id}` : $t('transactions.picker.noAsset');
    }

    /** F4: «Link an existing charge…» — the unlinked charges of this broker with this asset, not already in the section. */
    async function openChargesPicker() {
        try {
            const rows = (await zodiosApi.query_transactions_api_v1_transactions_get({queries: {without_parent: true, broker_id: draft.broker_id}} as never)) as TXReadItem[];
            const inSection = new Set(charges.map((charge) => charge.id));
            const sectionKeys = new Set(charges.map((charge) => charge.key));
            // 66 TL-2: inside the Bulk its own rows join, read on its state: a row in both sources is the Bulk's, a row the
            // Bulk marked «del» or linked elsewhere is dropped.
            const host = bulkCandidates?.('charges', {broker_id: draft.broker_id, asset_id: draft.asset_id ?? null, type: draft.type}) ?? null;
            const hostIds = new Set((host?.rows ?? []).map((row) => row.id));
            const dropped = new Set(host?.exclude ?? []);
            const merged = [...(rows ?? []).filter((row) => !dropped.has(row.id) && !hostIds.has(row.id)), ...(host?.rows ?? [])];
            pickerRows = merged.filter((row) => sameAsset(row) && !inSection.has(row.id) && !sectionKeys.has((row as TXReadItem & {_bulkKey?: string})._bulkKey ?? ''));
            pickerMode = 'charges';
        } catch {
            notify({name: 'tx.form.charges.candidates.failed', detail: {brokerId: draft.broker_id}, toast: {variant: 'error', message: $t('transactions.form.candidatesFailed')}});
        }
    }

    /** F4: «Link to a transaction…» — the parents of this broker with this asset that are no leg of a pair (rule 8). */
    async function openParentPicker() {
        const types = TX_TYPES.filter((type) => getTypeRule(type).chargeRole === 'parent');
        try {
            const rows = (await zodiosApi.query_transactions_api_v1_transactions_get({queries: {broker_id: draft.broker_id, types}} as never)) as TXReadItem[];
            // 66 PARENT-PICK: inside the Bulk its own rows join, read on its state, as in the charges picker (TL-2): a row
            // in both sources is the Bulk's, a row the Bulk marked «del», paired or changed is dropped, its new parents come.
            const host = bulkCandidates?.('parent', {broker_id: draft.broker_id, asset_id: draft.asset_id ?? null, type: draft.type}) ?? null;
            const hostIds = new Set((host?.rows ?? []).map((row) => row.id));
            const dropped = new Set(host?.exclude ?? []);
            const merged = [...(rows ?? []).filter((row) => !dropped.has(row.id) && !hostIds.has(row.id)), ...(host?.rows ?? [])];
            pickerRows = merged.filter((row) => sameAsset(row) && row.related_transaction_id == null);
            pickerMode = 'parent';
        } catch {
            notify({name: 'tx.form.parent.candidates.failed', detail: {brokerId: draft.broker_id}, toast: {variant: 'error', message: $t('transactions.form.candidatesFailed')}});
        }
    }

    /** The parent picked here goes (F4 «Undo», or a window's «Unlink»): the saved charges its group would have left go
     *  back with it (66 TL-16, `_sibling_unlink`). */
    function dropPick() {
        parentPending = null;
        siblingUnlink = [];
    }

    function handlePicked(rows: TXReadItem[]) {
        if (pickerMode === 'charges') {
            const picked = rows.map(chargeFromPicked).filter((draftRow): draftRow is ChargeDraft => draftRow !== null);
            charges = [...charges, ...picked];
            pickedKeys = new Set([...pickedKeys, ...picked.map((charge) => charge.key).filter((key) => bulkRowOf(key) !== null)]);
        } else if (pickerMode === 'parent' && rows.length === 1) {
            parentPending = rows[0];
            siblingUnlink = [];
            // 66 PARENT-PICK: a new row of the Bulk has no id to read: its group comes with it (`_bulkHanded`).
            const handed = (rows[0] as BulkPickedRow)._bulkHanded;
            if (handed) {
                ++pickedGroupRequest;
                pickedGroup = {parentId: rows[0].id, state: 'ready', rows: (handed.charges ?? []).map((charge) => charge.row)};
            } else startGroupLoad('picked', rows[0].id, mainRow?.id ?? null);
        }
        pickerMode = null;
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
    /** The linked charges: editable only in the form the Bulk hosts (it saves them, lot F7); read-only elsewhere. */
    let chargesEditable = $derived(!isReadonly && !commitOnSave && allowChargeEdits);
    let chargesMissing = $derived(chargesEditable ? chargeRowsMissingAmount(charges) : []);
    let hasSavedParent = $derived((mainRow?.parent_transaction_id ?? 0) > 0);
    /** 66 DLG-3: the group is read only where a window draws it: the Bulk's form of a new row (`typeRoleBreak`). */
    let groupReads = $derived(chargesEditable && mode === 'create');
    /** 66 DLG-3: the group of the saved parent shown: the one picked here while it is picked, else the one the row came with. */
    let parentGroup = $derived<ParentGroup>(parentPending ? (pickedGroup.parentId === parentPending.id ? pickedGroup : NO_GROUP) : hasSavedParent ? savedGroup : NO_GROUP);
    /** 66 TL-11: the charge's parent, when it is a new row of the Bulk (handed with the row). */
    let newParent = $derived((mainRow as unknown as {_newParent?: HandedNewParent | null} | null)?._newParent ?? null);
    /** 66 PARENT-PICK: the parent picked here when it is a new row of the Bulk — its key, and its group as the Bulk hands
     *  it; from then on it is this charge's new parent, as one handed with the row. */
    let pickedKey = $derived((parentPending as BulkPickedRow | null)?._bulkKey ?? null);
    let pickedNewParent = $derived((parentPending as BulkPickedRow | null)?._bulkHanded ?? null);
    /** 66 PARENT-PICK: this new charge and the new parent picked here, with no saved charge beside it, are an all-new
     *  group, which moves together: the line the Bulk shows for one (`groupSync`) shows from the pick on. */
    let pickedGroupSync = $derived(pickedNewParent !== null && rule.chargeRole === 'charge' && chargesEditable && mode === 'create' && (pickedNewParent.savedSiblings ?? []).length === 0);
    /** The charge's «Linked to»: with a saved parent always; without one only where it can be linked (F4). */
    let showParent = $derived(!pairLayout && rule.chargeRole === 'charge' && (hasSavedParent || newParent !== null || chargesEditable));
    let showCharges = $derived(!pairLayout && rule.chargeRole === 'parent' && (chargesEditable || chargesLoad !== 'ready' || linkedCharges(charges).length > 0));
    let hasLocalErrors = $derived(formChecks.some((check) => check.kind === 'format') || (showCharges && chargesMissing.length > 0));
    /** Whether «Save» / «Apply» can go now: the button's own gate. */
    let canCommit = $derived(!(loadingPartner || hasLocalErrors || preFloorPending || (!commitOnSave && !isFormComplete) || (chargesEditable && showCharges && chargesLoad !== 'ready')));

    /** V-37b: the cells are marked only after «Validate now» was pressed, and stay marked only while they are wrong. */
    let checksArmed = $state(false);
    let markedCells = $derived.by<Partial<Record<TxFormCell, TxFormCheckKind>>>(() => (checksArmed ? Object.fromEntries(formChecks.map((check) => [check.cell, check.kind])) : {}));
    let markedCount = $derived(Object.keys(markedCells).length);

    // =========================================================================
    // «Total / Unit price» (#47, FB-16): the selector says how the number in the amount field is read
    // =========================================================================

    /**
     * How the number typed in the amount field is read: `amount` = the total, `unit_price` = the price per unit (per `quote_base_quantity`
     * units). Only the reading changes: the form stays amount + currency, and the total is what is saved, always (FB-16, developer decision of
     * 28/10/2026). The open form always starts on the total.
     */
    let tradeEntryMode = $state<TradeAmountDriver>('amount');
    /** The unit price: the text typed in the amount field while it is read as one (the total is then calculated into `draft.cash`), the calculated value while the amount is the total. Never part of the payload. */
    let unitPrice = $state('');
    /** A BUY or SELL and any single type with a quantity and a cash amount both: the only ones with a unit price. A pair has none. Shown in view mode too, so a saved trade reads in both forms. */
    let showTradePrice = $derived(!pairLayout && tradeHasUnitPrice(rule));
    /** The asset's quote base, `null` while the asset is not in the store (the store's version makes this follow its loading). */
    let tradeQuoteBase = $derived.by<number | null>(() => {
        void $assetStoreVersion;
        const info = draft.asset_id != null ? getAssetInfo(draft.asset_id) : null;
        return info ? (info.quote_base_quantity ?? 1) : null;
    });
    let tradeValue = $derived(showTradePrice ? calculateTradeValue({driver: tradeEntryMode, quoteBaseQuantity: tradeQuoteBase, quantity: draft.quantity, amount: draft.cash?.amount ?? '', unitPrice: normalizeDecimalInput(unitPrice)}) : null);
    /** The other value, shown under the amount field in place of the sign hint: the total when the number is read as a unit price, the unit price when it is read as the total. `null` when there is nothing to calculate. */
    let derivedCash = $derived<{mode: 'total' | 'unit_price'; value: string; base: number} | null>(tradeValue ? {mode: tradeEntryMode === 'unit_price' ? 'total' : 'unit_price', value: tradeValue.result, base: tradeQuoteBase ?? 1} : null);
    /** What the amount field shows: the total, or the unit price while the number is read as one. */
    let cashCellValue = $derived<{code: string; amount: string} | null>(showTradePrice && tradeEntryMode === 'unit_price' ? {code: draft.cash?.code ?? defaultCashCode(), amount: unitPrice} : draft.cash);

    function defaultCashCode(): string {
        return (draft.asset_id != null && getAssetInfo(draft.asset_id)?.currency) || 'EUR';
    }

    /** The calculated value lands in the one the user does not type: the unit price while the number is the total, the total while it is the unit price. */
    function applyTradeValue(mode: 'price_to_amount' | 'amount_to_price', result: string | null) {
        if (mode === 'amount_to_price') {
            unitPrice = result ?? '';
            return;
        }
        if (result === null || draft.cash?.amount === result) return;
        draft = {...draft, cash: {code: draft.cash?.code || defaultCashCode(), amount: result}};
    }

    $effect(() => {
        const value = tradeValue;
        untrack(() => {
            if (!value) {
                // Nothing to calculate from. Total: a calculated unit price has no source left. Unit price: the total has none either,
                // and what is saved is the total, so the one calculated before is cleared, never left as a stale amount.
                if (tradeEntryMode === 'amount' && unitPrice !== '') unitPrice = '';
                if (tradeEntryMode === 'unit_price' && showTradePrice && draft.cash && draft.cash.amount !== '') draft = {...draft, cash: {...draft.cash, amount: ''}};
                return;
            }
            applyTradeValue(value.mode, value.result);
        });
    });

    /** Changing the reading keeps the number written and reads it the other way: 83.40 as the total, then as the unit price of 12 units, is a total of 1000.80. */
    function onEntryModeChange(mode: TradeAmountDriver) {
        if (mode === tradeEntryMode) return;
        const typed = tradeEntryMode === 'unit_price' ? unitPrice : (draft.cash?.amount ?? '');
        tradeEntryMode = mode;
        if (mode === 'unit_price') {
            unitPrice = typed;
            return;
        }
        draft = {...draft, cash: typed === '' && draft.cash == null ? null : {code: draft.cash?.code || defaultCashCode(), amount: typed}};
    }

    /** The amount field's change, whichever way its number is read: the total goes to the draft, the unit price to its own text (the total follows from it). A currency change is the draft's in both. */
    function onCashInput(next: {code: string; amount: string} | null) {
        if (!(showTradePrice && tradeEntryMode === 'unit_price')) {
            setCash(next);
            return;
        }
        unitPrice = next?.amount ?? '';
        if (next == null) draft = {...draft, cash: null};
        else if (next.code !== (draft.cash?.code ?? '')) draft = {...draft, cash: {code: next.code, amount: draft.cash?.amount ?? ''}};
    }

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
                            missing_pairs: (myWr.wac_missing_pairs as string[]) ?? [],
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
        const key = JSON.stringify(draft) + JSON.stringify(effectiveDualTo) + (wacCurrencyHint ?? '') + `:${$typesVersion}` + chargesKey(charges);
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

    /** Convert the form draft to the shared TxFields interface. */
    function draftToTxFields(): TxFields {
        // Normalize cost_basis_override: treat empty amount as null
        const cbo = draft.cost_basis_override?.amount?.trim() ? draft.cost_basis_override : null;
        // In auto mode, use wacCurrencyHint as currency override (amount=0 sentinel)
        const cbOverride = costBasisMode === 'auto' ? (wacCurrencyHint ? {code: wacCurrencyHint, amount: '0'} : null) : cbo;
        return {
            type: draft.type,
            broker_id: draft.broker_id,
            date: draft.date,
            quantity: draft.quantity,
            asset_id: draft.asset_id,
            cash: draft.cash,
            tags: draft.tags,
            description: draft.description,
            cost_basis_override: cbOverride,
            cost_basis_mode: costBasisMode,
            asset_event_id: draft.asset_event_id,
            link_uuid: draft.link_uuid,
        };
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

    /**
     * Build 2 TXCreateItem payloads for dual-form mode.
     * Shared link_uuid connects them as a pair.
     */
    function collectDualCreates(): Record<string, unknown>[] {
        // Bug14-fix: reuse existing link_uuid in edit mode so BulkModal can
        // match the hidden partner draft; only generate a new UUID for create.
        const linkUuid = draft.link_uuid || generateUUID();
        if (!pairLayout) return [collectCreate()];

        const toSide: TxDualSide = {
            broker_id: effectiveDualTo.broker_id,
            date: effectiveDualTo.date,
            cash: effectiveDualTo.cash,
            quantity: effectiveDualTo.quantity,
            cost_basis_override: effectiveDualTo.cost_basis_override,
        };
        return buildDualCreatePayloads(pairLayout as PayloadPairLayout, draftToTxFields(), toSide, linkUuid);
    }

    /**
     * Build 2 TXUpdateItem payloads for dual-form edit mode.
     * Only include PATCHABLE fields that actually changed vs the original.
     */
    function collectDualUpdates(): Record<string, unknown>[] {
        if (!mainRow || !partnerRow) return [];
        const items = collectDualCreates();

        // Determine which original row maps to which item (From=items[0], To=items[1])
        let fromOrig: TXReadItem = mainRow;
        let toOrig: TXReadItem = partnerRow;
        if (pairLayout === 'fx') {
            if (Number(mainRow.cash?.amount ?? 0) > 0) {
                fromOrig = partnerRow;
                toOrig = mainRow;
            }
        } else if (pairLayout === 'transfer_asset') {
            if ((exactDecimalSign(mainRow.quantity) ?? 0) > 0) {
                fromOrig = partnerRow;
                toOrig = mainRow;
            }
        } else if (pairLayout === 'transfer_cash') {
            if (Number(mainRow.cash?.amount ?? 0) >= 0) {
                fromOrig = partnerRow;
                toOrig = mainRow;
            }
        }

        const allItems = [diffDualItem(items[0], fromOrig as unknown as TxOriginal, null), diffDualItem(items[1], toOrig as unknown as TxOriginal, costBasisMode)];
        // Only include items that have actual changes (more than just `id`)
        return allItems.filter((item) => Object.keys(item).length > 1);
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
                Object.assign(payload, linkChoices());
                onPushDraft?.(payload);
            } else {
                const payload = collectCreate();
                (payload as any)._cost_basis_mode = costBasisMode;
                (payload as any)._wac_currency_hint = wacCurrencyHint;
                // Project 66: every charge draft, all states; the Bulk saves them with the parent (lot F7).
                if (chargesEditable && showCharges) (payload as any)._charges = $state.snapshot(charges);
                // F3: the charge unlinked from its parent in this form; the Bulk saves it (lot F7).
                // 66 TL-12: an unlink confirmed by a change of type still goes, though the form no longer shows «Linked to».
                // 66 TL-15: so do the choices of the role-break window (`linkChoices`).
                Object.assign(payload, linkChoices());
                // F4: the parent picked for a charge that has none; the Bulk saves it (lot F7).
                // 66 PARENT-PICK: a new row of the Bulk by its key (`op-<tempId>`), a saved one by its id.
                if (chargesEditable && showParent && parentPending) {
                    if (pickedKey !== null) (payload as any)._parent_link_key = pickedKey;
                    else (payload as any)._parent_link = parentPending.id;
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

    /** 66 TL-12: every change of the broker or the asset goes through here. When it would break a link not saved yet whose
     *  other end is saved (`brokenSavedLinks`), a window names those transactions and asks first; otherwise it applies.
     *  `typeChange`: the change is the type's, which takes the asset with it (DLG-5: «The change» shows the two types). */
    function changeContext(next: Partial<LinkContext>, apply: () => void, typeChange?: {from: string; to: string}) {
        const current: LinkContext = {broker_id: draft.broker_id, asset_id: draft.asset_id ?? null};
        if (assetUnderNoAssetParent(current, next, apply)) return;
        if (siblingsCannotFollow(current, next, apply, typeChange)) return;
        const savedParentId = hasSavedParent && !parentUnlinked ? (mainRow?.parent_transaction_id ?? null) : null;
        // 66 PARENT-PICK: a new row of the Bulk picked here is not saved: its group follows the change (TL-16 above).
        const parentId = pickedKey !== null ? null : (parentPending?.id ?? savedParentId);
        const broken = pairLayout ? {charges: [], parent: null} : brokenSavedLinks(current, {...current, ...next}, showCharges ? charges : [], showParent ? parentId : null);
        if (broken.charges.length === 0 && broken.parent === null) {
            apply();
            return;
        }
        pendingChange = {apply, chargeKeys: broken.charges.map((charge) => charge.key), parent: broken.parent !== null, siblings: [], ...describeChange(current, next, typeChange)};
    }

    /** A broker or an asset by its name (the stores'), `#id` when the store has none; `null` for no asset. */
    function contextName(field: keyof LinkContext, id: number | null | undefined): string | null {
        if (id == null) return null;
        return field === 'broker_id' ? getBrokerInfo(id)?.name || `#${id}` : getAssetInfo(id)?.display_name || `#${id}`;
    }

    /** DLG-5: «The change» of a change of broker or asset (one field at a time), or of the type that takes the asset; and
     *  the field's values before and after, by name, for «After». */
    function describeChange(current: LinkContext, next: Partial<LinkContext>, typeChange?: {from: string; to: string}): {change: TxChange; from: string | null; to: string | null} {
        const target = {...current, ...next};
        const field: keyof LinkContext = target.broker_id !== current.broker_id ? 'broker_id' : 'asset_id';
        const from = contextName(field, current[field]);
        const to = contextName(field, target[field]);
        return {change: typeChange ? {kind: 'type', ...typeChange} : {kind: 'field', type: draft.type, field, from, to}, from, to};
    }

    /** The new parent of the Bulk this NEW charge is still linked under, handed with the row or picked here (66
     *  PARENT-PICK), and only that (a saved parent picked here is not one; a saved charge cannot change broker or asset,
     *  #58). */
    function linkedNewParent(): HandedNewParent | null {
        const parent = parentPending ? pickedNewParent : parentUnlinked ? null : newParent;
        return parent !== null && rule.chargeRole === 'charge' && chargesEditable && mode === 'create' ? parent : null;
    }

    /** 66 TL-16 (point 1, row 4 of TL-12): this new charge's broker or asset changes while saved charges sit beside it under
     *  its new parent. They keep theirs, so the group could not move together: the window of TL-12 names them. «Unlink»
     *  takes them out of the group (`_sibling_unlink`), then the parent and the new charges follow the change. */
    function siblingsCannotFollow(current: LinkContext, next: Partial<LinkContext>, apply: () => void, typeChange?: {from: string; to: string}): boolean {
        const parent = linkedNewParent();
        if (!parent) return false;
        const target = {...current, ...next};
        if (target.broker_id === current.broker_id && target.asset_id === current.asset_id) return false;
        const gone = new Set(siblingUnlink);
        const siblings = (parent.savedSiblings ?? []).filter((sibling) => !gone.has(sibling.id));
        if (siblings.length === 0) return false;
        pendingChange = {apply, chargeKeys: [], parent: false, siblings: siblings.map((sibling) => sibling.id), ...describeChange(current, next, typeChange)};
        return true;
    }

    /** 66 TL-16 (point 3): an asset given to this new charge under a new parent whose type has none (a deposit, a
     *  withdrawal): the parent cannot follow it, so the link cannot stay. The window of TL-15 asks, for that reason. */
    function assetUnderNoAssetParent(current: LinkContext, next: Partial<LinkContext>, apply: () => void): boolean {
        const parent = linkedNewParent();
        if (!parent || next.asset_id == null || next.asset_id === current.asset_id) return false;
        if (getTypeRule(parent.row.type as TransactionTypeCode).assetField !== 'forbidden') return false;
        // A parent picked here is not this charge's to delete: «Unlink» only drops the pick.
        const found: RoleBreak = {case: 'charge', charges: [], canDelete: !parentPending && (parent.otherCharges ?? 0) === 0};
        openRoleBreak(found, {apply, reason: 'no-asset', change: describeChange(current, {asset_id: next.asset_id}).change, deleteType: null});
        return true;
    }

    /** «Confirm»: the links go as «Unlink» takes them, then the change applies. */
    function confirmChange() {
        const change = pendingChange;
        pendingChange = null;
        if (!change) return;
        charges = charges.filter((charge) => !change.chargeKeys.includes(charge.key));
        if (change.siblings.length > 0) siblingUnlink = [...siblingUnlink, ...change.siblings];
        if (change.parent) {
            if (parentPending) dropPick();
            else parentUnlinked = true;
        }
        change.apply();
    }

    function cancelChange() {
        pendingChange = null;
        revertSeq++;
    }

    /** What the form hands the Bulk about the links whatever the type shown (66 TL-12, TL-15): an unlink, the new parent
     *  to delete with it, and the charges after the parent's window (sent even though the section is hidden). */
    function linkChoices(): Record<string, unknown> {
        const out: Record<string, unknown> = {};
        if (!chargesEditable) return out;
        if (chargesBroken && !showCharges) out._charges = $state.snapshot(charges);
        if (parentUnlinked) out._parent_unlink = true;
        if (parentUnlinked && parentDelete) out._parent_delete = true;
        if (breakBefore) out._parent_before = breakBefore;
        if (siblingUnlink.length > 0 && !parentUnlinked) out._sibling_unlink = [...siblingUnlink];
        return out;
    }

    function setType(v: string) {
        const next = v as TransactionTypeCode;
        const found = typeRoleBreak(next);
        if (found) {
            openRoleBreak(found, {apply: () => applyType(next), reason: 'type', change: {kind: 'type', from: draft.type, to: next}, deleteType: next});
            return;
        }
        applyType(next);
    }

    function applyType(next: TransactionTypeCode) {
        changeContext(getTypeRule(next).assetField === 'forbidden' ? {asset_id: null} : {}, () => (draft = {...draft, type: next}), {from: draft.type, to: next});
    }

    /** 66 TL-15: whether `next` takes this NEW row of the Bulk out of its role in a link (`roleBreak`); `null` when not. */
    function typeRoleBreak(next: TransactionTypeCode): RoleBreak | null {
        if (!chargesEditable || mode !== 'create') return null;
        const parent: RoleBreakParent = parentUnlinked ? null : parentPending ? 'picked' : newParent !== null ? 'new' : hasSavedParent ? 'saved' : null;
        const found = roleBreak({from: rule.chargeRole ?? null, to: getTypeRule(next).chargeRole ?? null, parent, otherCharges: newParent?.otherCharges ?? 0, charges});
        // A row of the Bulk picked in this opening is not this row's to delete: the Bulk would only unlink it.
        if (found?.case === 'parent' && found.charges.some((charge) => pickedKeys.has(charge.key))) return {...found, canDelete: false};
        return found;
    }

    /** The window's «Delete…» label (a new parent of the row's new type is named by its row). `apply` is the change waiting
     *  for the answer; `deleteType` the row's new type, when that is the change. The rest is `roleBreakView`. */
    function openRoleBreak(found: RoleBreak, change: {apply: () => void; reason: 'type' | 'no-asset'; change: TxChange; deleteType: TransactionTypeCode | null}) {
        let deleteLabel: string | null = null;
        if (found.case === 'charge') {
            if (found.canDelete && newParent !== null && !parentPending) {
                const row = newParent.row;
                deleteLabel = row.type === change.deleteType ? $t('transactions.form.roleBreak.deleteOneRow', {values: {type: row.type, ref: newParent.ref}}) : $t('transactions.form.roleBreak.deleteOne', {values: {type: row.type}});
            }
        } else if (found.canDelete) {
            deleteLabel = found.charges.length === 1 ? $t('transactions.form.roleBreak.deleteOne', {values: {type: found.charges[0].type}}) : $t('transactions.form.roleBreak.deleteMany', {values: {n: found.charges.length}});
        }
        pendingRoleBreak = {apply: change.apply, reason: change.reason, change: change.change, found, deleteLabel};
    }

    /** 66 DLG-4: what the role-break window draws, from the form's data as it is now — the group read for a saved parent
     *  (DLG-3) may land while the window is open. The window's own data only draws: the buttons and what they send are
     *  `found` and `deleteLabel`, as before. */
    type RoleBreakAfter = {action: 'unlink' | 'delete'; label: string; text: string};
    type RoleBreakView = {message: string; rows: GroupRow[]; after: RoleBreakAfter[]; why: string | null; loadFailed: boolean};
    /** This row's name in the Bulk («row 2»); `null` for a row that has none (a row of «Add row»). */
    let selfRowRef = $derived((mainRow as unknown as {_rowRef?: string} | null)?._rowRef || null);
    let roleBreakView = $derived<RoleBreakView | null>(pendingRoleBreak ? buildRoleBreakView(pendingRoleBreak) : null);

    // The two windows name and draw rows alike (DLG-4, DLG-5).
    /** A draft as a row of «The group»: drafts hold magnitudes, so it is signed as the ledger, by its type's rule (no
     *  amount, no cash). Only id, type and amount are read. */
    function draftTx(id: number | null, type: string, cash: {code: string; amount: string} | null | undefined): TXReadItem {
        const signed = cash && cash.amount.trim() !== '' ? buildSignedCash(cash, getTypeRule(type as TransactionTypeCode).cashSign) : null;
        return {id: id ?? 0, type, cash: signed, parent_transaction_id: null} as unknown as TXReadItem;
    }
    /** A row inside a sentence: article and type, then `#id` (saved) or «(row 2)» (new, named). */
    function groupRowName(tx: TXReadItem, ref: string | null): string {
        return $t('transactions.links.rowName', {values: {type: tx.type || 'other', form: tx.id > 0 ? 'saved' : ref ? 'new' : 'none', ref: tx.id > 0 ? `#${tx.id}` : (ref ?? '')}});
    }
    /** This row inside a sentence: «row 2», or «this row» when it has no name. */
    function selfNameText(): string {
        return $t('transactions.links.selfName', {values: {named: selfRowRef ? 'yes' : 'no', ref: selfRowRef ?? ''}});
    }
    /** This row in «The group», with its type of before (the change is not applied yet). */
    function selfSource(): GroupRowSource {
        return {tx: draftTx(null, draft.type, draft.cash), ref: selfRowRef ?? txRowRef(null, null, $t)};
    }
    const capFirst = (text: string) => text.charAt(0).toLocaleUpperCase() + text.slice(1);

    function buildRoleBreakView(pending: NonNullable<typeof pendingRoleBreak>): RoleBreakView {
        const {found} = pending;
        const typeName = (type: string) => transactionTypeName($t, type);
        const named = selfRowRef ? 'yes' : 'no';
        const selfName = selfNameText();
        const self = selfSource();
        const unlinkLabel = $t('transactions.form.charges.unlink');
        const after: RoleBreakAfter[] = [];
        if (found.case === 'charge') {
            const group = roleBreakParentGroup();
            const parentName = groupRowName(group.parent.tx, group.parent.ref);
            const values = {parent: parentName, ptype: group.parent.tx.type || 'other', row: selfName, n: group.others.length};
            const unlinkKey = group.others.length > 0 ? 'chargeUnlinkSisters' : group.saved ? 'chargeUnlinkSaved' : 'chargeUnlink';
            after.push({action: 'unlink', label: unlinkLabel, text: $t(`transactions.form.roleBreak.after.${unlinkKey}`, {values})});
            if (pending.deleteLabel) after.push({action: 'delete', label: pending.deleteLabel, text: $t('transactions.form.roleBreak.after.chargeDelete', {values})});
            const why = pending.deleteLabel ? null : $t(group.saved ? 'transactions.form.roleBreak.why.parentSaved' : 'transactions.form.roleBreak.why.parentHasCharges', {values});
            const message = pending.reason === 'no-asset' ? $t('transactions.form.roleBreak.noAssetMessage', {values: {type: typeName(group.parent.tx.type), row: selfName}}) : $t('transactions.form.roleBreak.chargeMessage', {values: {type: typeName(pending.change.to ?? ''), row: selfName}});
            return {message, rows: roleBreakTree({case: 'charge', parent: group.parent, self, others: group.others}), after, why: why && capFirst(why), loadFailed: group.failed};
        }
        const others: GroupRowSource[] = found.charges.map((charge) => ({tx: draftTx(charge.id, charge.type, charge.cash), ref: charge.id !== null ? `#${charge.id}` : charge.ref || txRowRef(null, null, $t), rowKey: charge.key}));
        const n = found.charges.length;
        after.push({action: 'unlink', label: unlinkLabel, text: $t('transactions.form.roleBreak.after.parentUnlink', {values: {n}})});
        if (pending.deleteLabel) after.push({action: 'delete', label: pending.deleteLabel, text: $t('transactions.form.roleBreak.after.parentDelete', {values: {n}})});
        const saved = found.charges.filter((charge) => charge.id !== null).length;
        const why = pending.deleteLabel ? null : saved > 0 ? $t('transactions.form.roleBreak.why.chargeSaved', {values: {n: saved}}) : $t('transactions.form.roleBreak.why.chargePicked');
        const message = $t('transactions.form.roleBreak.parentMessage', {values: {type: typeName(pending.change.to ?? ''), named, ref: selfRowRef ?? ''}});
        return {message, rows: roleBreakTree({case: 'parent', self, others}), after, why: why && capFirst(why), loadFailed: false};
    }

    /** The parent of this charge as the window draws it, with its other charges: a new parent of the Bulk hands its group
     *  (DLG-3); a saved one (passed or picked) has the group read from the server (`parentGroup`; none while it loads or
     *  when the read failed) joined with the host's say (`bulkSavedGroup`: the Bulk shows what will be saved — its
     *  charges «del» or unlinked go, the new ones linked to it come, its drafts' values show). DLG-5 draws it too. */
    function roleBreakParentGroup(): {parent: GroupRowSource; others: GroupRowSource[]; saved: boolean; failed: boolean} {
        // 66 PARENT-PICK: a new row of the Bulk picked here hands its group too.
        const handed = parentPending ? pickedNewParent : newParent;
        if (handed !== null) {
            const others = (handed.charges ?? []).map((charge) => ({tx: charge.row, ref: charge.ref, rowKey: charge.key}));
            return {parent: {tx: handed.row, ref: handed.ref, rowKey: handed.key}, others, saved: false, failed: false};
        }
        const shown = parentPending ?? parentRow;
        const id = parentPending?.id ?? mainRow?.parent_transaction_id ?? 0;
        const bulk = bulkSavedGroup?.(id) ?? null;
        const tx = bulk?.parent ?? (shown?.id === id ? shown : ({id, type: '', cash: null, parent_transaction_id: null} as unknown as TXReadItem));
        const others = mergeSavedGroup(parentGroup.state === 'ready' ? parentGroup.rows : [], bulk).map((charge) => ({tx: charge.row, ref: charge.ref, rowKey: charge.key}));
        return {parent: {tx, ref: `#${id}`}, others, saved: true, failed: parentGroup.state === 'error'};
    }

    /** «Unlink»: the link goes, the row keeps its values (a new charge set free keeps the parent's), then the type changes. */
    function confirmRoleBreak() {
        const pending = pendingRoleBreak;
        pendingRoleBreak = null;
        if (!pending) return;
        if (pending.found.case === 'charge') {
            if (parentPending) dropPick();
            else parentUnlinked = true;
        } else {
            const leaving = new Set(pending.found.charges.map((charge) => charge.key));
            charges = charges.map((charge) => (leaving.has(charge.key) ? {...charge, state: 'unlink' as const} : charge));
            chargesBroken = true;
            breakBefore = {broker_id: draft.broker_id, asset_id: draft.asset_id ?? null, date: draft.date};
        }
        pending.apply();
    }

    /** «Delete…»: everything at the other end is new. A charge's parent leaves the Bulk on «Apply»; a parent's charges of
     *  the Bulk go «delete» and the ones written here leave the list. Nothing reaches the Bulk before «Apply». */
    function deleteRoleBreak() {
        const pending = pendingRoleBreak;
        pendingRoleBreak = null;
        if (!pending || !pending.found.canDelete) return;
        if (pending.found.case === 'charge') {
            parentUnlinked = true;
            parentDelete = true;
        } else {
            const leaving = new Set(pending.found.charges.map((charge) => charge.key));
            charges = charges.flatMap((charge) => (!leaving.has(charge.key) ? [charge] : charge.key.startsWith('new-') ? [] : [{...charge, state: 'delete' as const}]));
            chargesBroken = true;
        }
        pending.apply();
    }

    function cancelRoleBreak() {
        pendingRoleBreak = null;
        revertSeq++;
    }

    /** 66 DLG-5: what «Unlink a saved transaction?» draws, from the form's data as it is now (a saved parent's group may
     *  land while it is open). Three shapes, by what stays behind (`affected`, exactly what «Confirm» takes out):
     *    - `parent`: this row is a new parent; its saved charges stay behind, its new ones follow;
     *    - `charge`: this new charge leaves its saved parent, which stays with its other charges;
     *    - `sibling`: this new charge's saved sisters stay behind; the new parent, this row and the new sisters follow.
     *  «After» is one line, for «Unlink»: who leaves and who follows, or this row leaving alone. */
    type SavedLinksView = {shape: 'parent' | 'charge' | 'sibling'; rows: GroupRow[]; leave: string | null; follow: string | null; selfLeaves: string | null; loadFailed: boolean};
    let savedLinksView = $derived<SavedLinksView | null>(pendingChange ? buildSavedLinksView(pendingChange) : null);

    function buildSavedLinksView(pending: NonNullable<typeof pendingChange>): SavedLinksView {
        // DLG-5b: an absent value is never named («moves to none»): the sentences take `hasOld` / `hasNew` and say «is left
        // without an asset», or drop «, on …».
        const old = pending.from ?? '';
        const hasOld = pending.from != null ? 'yes' : 'no';
        const fresh = pending.to ?? '';
        const hasNew = pending.to != null ? 'yes' : 'no';
        const self = selfSource();
        const selfName = selfNameText();
        type Source = GroupRowSource & {affected?: boolean};
        const nameOf = (source: Source) => (source === self ? selfName : groupRowName(source.tx, source.ref));
        // Several rows in one sentence: «A, B and C»; the verb agrees with their number (with the noun's own number where a
        // language has plural type names: `ptype`, the type of a single row).
        const rowsOf = (sources: Source[]) => ({rows: new Intl.ListFormat($locale ?? 'en', {type: 'conjunction'}).format(sources.map(nameOf)), n: sources.length, ptype: sources[0]?.tx.type || 'other'});
        const leaveText = (sources: Source[]) => $t('transactions.form.savedLinks.after.leave', {values: {...rowsOf(sources), old, hasOld}});
        const followText = (sources: Source[]) => (sources.length > 0 ? capFirst($t('transactions.form.savedLinks.after.follow', {values: {...rowsOf(sources), new: fresh, hasNew}})) : null);
        if (pending.parent) {
            const group = roleBreakParentGroup();
            const parent: Source = {...group.parent, affected: true};
            const selfLeaves = $t('transactions.form.savedLinks.after.selfLeaves', {values: {...rowsOf([group.parent, ...group.others]), row: selfName, new: fresh, hasNew}});
            return {shape: 'charge', rows: savedLinksTree({parent, self, others: group.others}), leave: null, follow: null, selfLeaves, loadFailed: group.failed};
        }
        if (pending.siblings.length > 0) {
            const leaving = new Set(pending.siblings);
            const group = roleBreakParentGroup();
            const others: Source[] = group.others.map((charge) => ({...charge, affected: leaving.has(charge.tx.id)}));
            const stay = others.filter((charge) => charge.affected);
            const follow = [group.parent, self, ...others.filter((charge) => !charge.affected)];
            return {shape: 'sibling', rows: savedLinksTree({parent: group.parent, self, others}), leave: leaveText(stay), follow: followText(follow), selfLeaves: null, loadFailed: false};
        }
        const leaving = new Set(pending.chargeKeys);
        const others: Source[] = linkedCharges(charges).map((charge) => ({tx: draftTx(charge.id, charge.type, charge.cash), ref: charge.id !== null ? `#${charge.id}` : charge.ref || txRowRef(null, null, $t), rowKey: charge.key, affected: leaving.has(charge.key)}));
        const stay = others.filter((charge) => charge.affected);
        return {shape: 'parent', rows: savedLinksTree({self, others}), leave: leaveText(stay), follow: followText(others.filter((charge) => !charge.affected)), selfLeaves: null, loadFailed: false};
    }
    function setBroker(v: number) {
        changeContext({broker_id: v}, () => (draft = {...draft, broker_id: v}));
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
        changeContext({asset_id: v}, () => applyAsset(v));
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
        // Convert "USD/EUR" → "EUR-USD" (alphabetical slug format for sync API)
        fxSyncPairs = pairs.map((p) => {
            const [a, b] = p.split('/');
            return [a, b].sort().join('-');
        });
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
        changeContext({broker_id: d.id}, () => (draft = {...draft, broker_id: d.id}));
    }
    function handleAssetCreated(assetId: number) {
        createAssetOpen = false;
        changeContext({asset_id: assetId}, () => (draft = {...draft, asset_id: assetId}));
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
                    groupSync={(groupSync || pickedGroupSync) && !isReadonly}
                    {revertSeq}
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
                    {showTradePrice}
                    entryMode={tradeEntryMode}
                    {cashCellValue}
                    {derivedCash}
                    {onEntryModeChange}
                    {onCashInput}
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
            {#if showCharges}
                <TxFormChargesSection
                    bind:charges
                    editable={chargesEditable}
                    canAdd={chargesEditable && mainRow?.related_transaction_id == null}
                    parentCash={draft.cash}
                    direction={chargeCashDirection(rule.cashSign)}
                    loadState={chargesLoad}
                    missingKeys={chargesMissing}
                    onOpen={onOpenTransaction ? requestOpenTransaction : null}
                    onOpenRow={onOpenRow ? requestOpenRow : null}
                    highlightId={highlightTxId}
                    {highlightKey}
                    {pickedKeys}
                    onLinkExisting={chargesEditable && mainRow?.related_transaction_id == null ? openChargesPicker : null}
                />
            {/if}

            <!-- F3: the transaction a charge belongs to, «Open» and «Unlink» -->
            {#if showParent}
                <TxFormParentSection
                    parentId={hasSavedParent ? (mainRow?.parent_transaction_id ?? null) : null}
                    parent={parentRow}
                    loadState={parentLoad}
                    unlinked={parentUnlinked}
                    handed={newParent}
                    onOpenHanded={onOpenRow && !parentUnlinked ? (key) => requestOpenRow(bulkRowOf(key) ?? key) : null}
                    onOpen={onOpenTransaction && !parentUnlinked ? requestOpenTransaction : null}
                    onUnlink={chargesEditable && !parentUnlinked ? () => (parentUnlinked = true) : null}
                    pending={parentPending}
                    onLink={chargesEditable && !hasSavedParent && newParent === null && mainRow?.related_transaction_id == null ? openParentPicker : null}
                    onUndo={dropPick}
                    groupState={parentGroup.state}
                    groupCount={parentGroup.rows.length}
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

<!-- «The group» of the two link windows (DLG-4, DLG-5): the tree, and a line when a saved parent's charges were not read. -->
{#snippet linkGroup(rows: GroupRow[], loadFailed: boolean)}
    <div class="flex flex-col gap-1.5" data-testid="tx-link-group">
        <div class="text-xs font-semibold text-lf-muted uppercase tracking-wide">{$t('transactions.links.group')}</div>
        <TxGroupTree {rows} />
        {#if loadFailed}
            <p class="text-xs text-lf-warning" data-testid="tx-link-load-failed">{$t('transactions.links.loadFailed')}</p>
        {/if}
    </div>
{/snippet}

<!-- 66 TL-12, DLG-5: a change of broker or asset that would unlink transactions already saved. «The change», one sentence,
     «The group» (what stays behind `data-affected`), «After» (who leaves, who follows), and the way to keep them together. -->
<ConfirmModal
    open={pendingChange !== null}
    title={$t('transactions.form.savedLinks.title', {values: {n: pendingChange ? pendingChange.chargeKeys.length + pendingChange.siblings.length + (pendingChange.parent ? 1 : 0) : 0}})}
    message={$t('transactions.form.savedLinks.keep')}
    confirmText={$t('transactions.form.charges.unlink')}
    confirmIcon={Unlink}
    cancelText={$t('common.cancel')}
    warning
    onConfirm={confirmChange}
    onCancel={cancelChange}
    zIndex={zIndex + 10}
    testId="tx-form-unlink-saved"
    headerData={{'data-shape': savedLinksView?.shape}}
>
    {#snippet lead()}
        {#if pendingChange}
            <TxChangeBlock change={pendingChange.change} rowRef={selfRowRef ?? undefined} />
        {/if}
    {/snippet}
    {#snippet details()}
        {#if savedLinksView}
            <div class="mt-3 flex flex-col gap-3 text-sm">
                {@render linkGroup(savedLinksView.rows, savedLinksView.loadFailed)}
                <div class="flex flex-col gap-1.5">
                    <div class="text-xs font-semibold text-lf-muted uppercase tracking-wide">{$t('common.after')}</div>
                    <ul class="flex flex-col gap-1 leading-normal text-lf-secondary" data-testid="tx-link-after">
                        <li data-testid="tx-link-after-unlink">
                            <b class="font-medium text-lf-primary">{$t('transactions.form.charges.unlink')}</b>:
                            {#if savedLinksView.selfLeaves}
                                <span data-testid="tx-link-after-selfLeaves">{savedLinksView.selfLeaves}</span>
                            {:else}
                                <span data-testid="tx-link-after-leave">{savedLinksView.leave}</span>
                                {#if savedLinksView.follow}
                                    <span data-testid="tx-link-after-follow">{savedLinksView.follow}</span>
                                {/if}
                            {/if}
                        </li>
                    </ul>
                </div>
                <p class="leading-normal text-lf-muted" data-testid="tx-form-unlink-saved-way-out">{$t('transactions.form.savedLinks.wayOut')}</p>
            </div>
        {/if}
    {/snippet}
</ConfirmModal>

<!-- 66 TL-15, DLG-4: a change of type (or an asset) that takes this new row out of its role in a link. «The change», the
     sentence, «The group» (the other end of the link `data-affected`), «After» one line per button, and why «Delete…» is
     missing when it is. -->
<ConfirmModal
    open={pendingRoleBreak !== null}
    title={$t('transactions.form.roleBreak.title')}
    message={roleBreakView?.message ?? ''}
    confirmText={$t('transactions.form.charges.unlink')}
    confirmIcon={Unlink}
    cancelText={$t('common.cancel')}
    warning
    onConfirm={confirmRoleBreak}
    onCancel={cancelRoleBreak}
    extraAction={pendingRoleBreak?.deleteLabel ? {label: pendingRoleBreak.deleteLabel, onclick: deleteRoleBreak, testId: 'tx-form-role-break-delete'} : undefined}
    zIndex={zIndex + 10}
    testId="tx-form-role-break"
    headerData={{'data-case': pendingRoleBreak?.found.case, 'data-reason': pendingRoleBreak?.reason}}
>
    {#snippet lead()}
        {#if pendingRoleBreak}
            <TxChangeBlock change={pendingRoleBreak.change} rowRef={selfRowRef ?? undefined} />
        {/if}
    {/snippet}
    {#snippet details()}
        {#if roleBreakView}
            <div class="mt-3 flex flex-col gap-3 text-sm">
                {@render linkGroup(roleBreakView.rows, roleBreakView.loadFailed)}
                <div class="flex flex-col gap-1.5">
                    <div class="text-xs font-semibold text-lf-muted uppercase tracking-wide">{$t('common.after')}</div>
                    <ul class="flex flex-col gap-1 leading-normal text-lf-secondary" data-testid="tx-link-after">
                        {#each roleBreakView.after as line (line.action)}
                            <li data-testid="tx-link-after-{line.action}"><b class="font-medium text-lf-primary">{line.label}</b>: {line.text}</li>
                        {/each}
                    </ul>
                </div>
                {#if roleBreakView.why}
                    <p class="leading-normal text-lf-muted" data-testid="tx-link-why">{roleBreakView.why}</p>
                {/if}
            </div>
        {/if}
    {/snippet}
</ConfirmModal>

<!-- F4: the picker of the charges of this parent, or of the parent of this charge -->
<TransactionPickerModal
    open={pickerMode !== null}
    excludeIds={new Set()}
    rows={pickerRows}
    title={pickerMode === 'parent' ? $t('transactions.picker.parentTitle') : $t('transactions.picker.chargesTitle')}
    filterLabel={pickerMode === 'parent'
        ? {short: $t('transactions.picker.parentFilterShort'), long: $t('transactions.picker.parentFilterLong', {values: {broker: getBrokerInfo(draft.broker_id)?.name ?? `#${draft.broker_id}`, asset: assetLabel()}})}
        : {short: $t('transactions.picker.chargesFilterShort'), long: $t('transactions.picker.chargesFilterLong', {values: {broker: getBrokerInfo(draft.broker_id)?.name ?? `#${draft.broker_id}`, asset: assetLabel()}})}}
    addLabel={(n) => (pickerMode === 'parent' ? $t('transactions.picker.link') : $t('transactions.picker.linkN', {values: {n}}))}
    maxSelect={pickerMode === 'parent' ? 1 : undefined}
    zIndex={zIndex + 10}
    onAdd={handlePicked}
    onClose={() => (pickerMode = null)}
/>

<!-- W39: Inline broker creation modal. -->
<BrokerModal isOpen={createBrokerOpen} mode="create" zIndex={zIndex + 10} oncreated={(d) => handleBrokerCreated(d)} onclose={() => (createBrokerOpen = false)} />

<!-- W39: Inline asset creation modal. AssetModal is Svelte 5 (runes). -->
<AssetModal bind:open={createAssetOpen} zIndex={zIndex + 10} oncreated={handleAssetCreated} onclose={() => (createAssetOpen = false)} />

<!-- Inline event creation mini-modal -->
{#if draft.asset_id != null}
    <EventCreateMiniModal
        open={createEventOpen}
        assetId={draft.asset_id}
        assetName={getAssetInfo(draft.asset_id)?.display_name || ''}
        assetCurrency={getAssetInfo(draft.asset_id)?.currency || 'USD'}
        defaultDate={draft.date}
        suggestedAmount={draft.cash?.amount || ''}
        defaultEventType={draft.type}
        zIndex={zIndex + 10}
        oncreated={(eventId) => {
            draft = {...draft, asset_event_id: eventId};
            createEventOpen = false;
        }}
        onclose={() => (createEventOpen = false)}
    />
{/if}

<!-- FxSyncModal for WAC missing pairs -->
{#if showFxSyncModal}
    <FxSyncModal
        bind:open={showFxSyncModal}
        dateStart={fxSyncDateStart}
        dateEnd={fxSyncDateEnd}
        pairs={fxSyncPairs}
        zIndex={zIndex + 10}
        onsynced={() => {
            if (!hasLocalErrors) scheduler.trigger('manual');
        }}
        onclose={() => {
            showFxSyncModal = false;
        }}
    />
{/if}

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
