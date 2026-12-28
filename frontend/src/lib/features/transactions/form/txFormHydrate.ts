/**
 * txFormHydrate.ts — how the transaction form fills itself (1.5, FS-E7, moved out of `TransactionFormModal` unchanged):
 * at each opening it starts from the row it is given (a new one, a saved one, a draft of the Bulk, a pair with its other
 * side handed in or read from the server), then completes it once brokers, currencies, assets and type rules are in;
 * the snapshot it takes (the baseline) is what «unsaved changes» compares against, on closing and on «Open».
 *
 * The opening's `$effect` stays in the form, which reads what it tracks (`open`, `openKey`, `mode`, `items`) and hands it
 * to `hydrateOnOpen`, with the language, read untracked. The form's state is read and written through `form`.
 */
import {untrack} from 'svelte';
import {zodiosApi} from '$lib/api';
import {logLocalError} from '$lib/api/apiErrorConsole';
import {ensureCurrenciesLoaded} from '$lib/stores/reference/currencyStore';
import {ensureAssetsLoaded} from '$lib/stores/reference/assetStore';
import {getEditableBrokers, getBrokerRole} from '$lib/stores/reference/brokerStore';
import type {createBrokerListRead} from '$lib/features/brokers/brokerListRead.svelte';
import {type TransactionTypeCode, type PairFormLayout, getPairFormLayout, ensureTypesLoaded} from '$lib/features/transactions/transactionTypeStore';
import {emptyDualTo, withPartnerSides} from './txFormDraft';
import type {TXReadItem} from '../types';
import type {FormModalItems} from '../resolveFormItems';
import type {DualDraftTo, FormDraft, TxFormWacResult, ValidationIssue} from './txFormTypes';
import type {createTxFormLinks} from './txFormLinks.svelte';
import type {createTradeEntry} from './txFormTradeEntry.svelte';

type Mode = 'create' | 'edit' | 'view';

/** What the filling reads and writes of the form. */
export interface TxFormHydrateContext {
    readonly open: boolean;
    readonly mode: Mode;
    readonly items: FormModalItems | null;
    readonly initialOptionalOpen: boolean;
    readonly forcedBroker: number | null;
    readonly defaultBrokerId: number | null;
    readonly links: ReturnType<typeof createTxFormLinks>;
    readonly brokerList: ReturnType<typeof createBrokerListRead>;
    readonly trade: ReturnType<typeof createTradeEntry>;
    readonly _injectedPartner: TXReadItem | null;
    readonly _inaccessibleFromItems: {broker_id: number} | null;
    readonly isReadonly: boolean;
    readonly commitOnSave: boolean;
    readonly canCommit: boolean;
    readonly onOpenTransaction: ((id: number) => void) | undefined;
    readonly onOpenRow: ((tempId: string) => void) | undefined;
    readonly onClose: () => void;
    readonly committing: boolean;
    issues: ValidationIssue[];
    formError: string | null;
    commitFailed: boolean;
    optionalOpen: boolean;
    confirmCloseOpen: boolean;
    inaccessiblePartnerBrokerId: number | null;
    partnerRow: TXReadItem | null;
    loadingPartner: boolean;
    quantityInputValid: boolean;
    preFloorConfirmedKey: string;
    checksArmed: boolean;
    formWacResult: TxFormWacResult | null;
    wacCurrencyHint: string | null;
    dualTo: DualDraftTo;
    draft: FormDraft;
    costBasisMode: 'auto' | 'manual';
    lastTypeForReset: TransactionTypeCode;
    pendingOpen: (() => void) | null;
    initialDraftKey: string;
    fromTx(tx: TXReadItem): FormDraft;
    emptyDraft(): FormDraft;
    focusFirstMarkedCell(): Promise<void>;
    commit(): Promise<boolean>;
}

export function createTxFormHydrate(form: TxFormHydrateContext) {
    const {emptyDraft, fromTx, focusFirstMarkedCell, commit} = form;

    function hydrateOnOpen(m: Mode, row: TXReadItem | null, typesAtOpen: boolean, language: string): void {
        untrack(() => {
            // Extract partner info from items[1]
            const injected = form._injectedPartner;
            const inaccessFromItems = form._inaccessibleFromItems;

            form.issues = [];
            form.formError = null;
            form.commitFailed = false;
            form.optionalOpen = form.initialOptionalOpen;
            form.confirmCloseOpen = false;
            form.inaccessiblePartnerBrokerId = inaccessFromItems?.broker_id ?? null;
            form.partnerRow = null;
            form.loadingPartner = false;
            form.quantityInputValid = true;
            form.preFloorConfirmedKey = '';
            form.checksArmed = false;
            form.trade.reset();
            form.formWacResult = null;
            form.wacCurrencyHint = null;
            form.dualTo = emptyDualTo();
            if (m === 'create') {
                // C1-fix: when items[0] is present (e.g. editing a 'new' draft
                // from BulkModal), populate from it instead of starting blank.
                if (row) {
                    form.draft = fromTx(row);
                    // Injected partner for paired drafts
                    if (injected) {
                        form.partnerRow = injected;
                        const layout = getPairFormLayout(row.type);
                        if (layout) {
                            applyPartnerToDualTo(row, injected, layout);
                        }
                        // Derive costBasisMode from receiver's state
                        if (layout === 'transfer_asset' && (injected as any).cost_basis_mode === 'manual') {
                            form.costBasisMode = 'manual';
                        } else {
                            form.costBasisMode = 'auto';
                        }
                        // Restore receiver's cost_basis_override into draft so WacPreviewSection.value is correct
                        if (form.dualTo.cost_basis_override) {
                            form.draft = {...form.draft, cost_basis_override: form.dualTo.cost_basis_override};
                            // Recover WAC currency hint from the stored sentinel override
                            if (form.costBasisMode === 'auto' && form.dualTo.cost_basis_override.code && String(form.dualTo.cost_basis_override.amount) === '0') {
                                form.wacCurrencyHint = form.dualTo.cost_basis_override.code;
                            }
                        }
                    } else {
                        // Solo op (no partner) — use explicit mode from BulkModal when available
                        form.costBasisMode = row.cost_basis_mode === 'manual' || row.cost_basis_mode === 'auto' ? row.cost_basis_mode : 'auto';
                        // Recover WAC currency hint from stored sentinel override
                        const cbo = row.cost_basis_override;
                        if (form.costBasisMode === 'auto' && cbo && typeof cbo === 'object' && cbo.code && String(cbo.amount) === '0') {
                            form.wacCurrencyHint = cbo.code;
                        }
                    }
                } else {
                    form.draft = emptyDraft();
                    form.costBasisMode = 'auto';
                }
            } else if ((m === 'edit' || m === 'view') && row) {
                form.draft = fromTx(row);
                // Use injected partner directly instead of fetching from the API.
                if (injected) {
                    form.partnerRow = injected;
                    const layout = getPairFormLayout(row.type);
                    if (layout) {
                        applyPartnerToDualTo(row, injected, layout);
                    }
                    // Derive costBasisMode from receiver's state
                    if (layout === 'transfer_asset') {
                        form.costBasisMode = (injected as any).cost_basis_mode === 'manual' ? 'manual' : 'auto';
                    } else {
                        form.costBasisMode = row.cost_basis_mode === 'manual' || row.cost_basis_mode === 'auto' ? row.cost_basis_mode : 'auto';
                    }
                    // Restore receiver's cost_basis_override into draft for WacPreviewSection
                    if (form.dualTo.cost_basis_override) {
                        form.draft = {...form.draft, cost_basis_override: form.dualTo.cost_basis_override};
                        // Recover WAC currency hint from stored sentinel override
                        if (form.costBasisMode === 'auto' && form.dualTo.cost_basis_override.code && String(form.dualTo.cost_basis_override.amount) === '0') {
                            form.wacCurrencyHint = form.dualTo.cost_basis_override.code;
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
                        form.dualTo = {broker_id: pBid, cash: null, date: ''};
                        // If the user has no role on the partner broker, mark it inaccessible now
                        if (getBrokerRole(pBid) == null) {
                            form.inaccessiblePartnerBrokerId = pBid;
                        }
                    }
                    // Use explicit mode if available (BulkModal); fallback to override heuristic for DB rows
                    form.costBasisMode = row.cost_basis_mode === 'manual' || row.cost_basis_mode === 'auto' ? row.cost_basis_mode : form.draft.cost_basis_override ? 'manual' : 'auto';

                    if (layout) {
                        form.loadingPartner = true;
                        fetchPartner(row);
                    } else {
                        // Types not loaded yet — defer fetchPartner to when types arrive.
                        // The $derived pairLayout will re-trigger via $typesVersion,
                        // but we need to also trigger fetchPartner. Schedule it.
                        form.loadingPartner = true;
                        void ensureTypesLoaded().then(() => {
                            const l = getPairFormLayout(row.type);
                            if (l) fetchPartner(row);
                            else form.loadingPartner = false;
                        });
                    }
                } else if (row.related_transaction_id === -1) {
                    // C1-fix: sentinel -1 means "paired but new/no DB id" —
                    // partner should have been injected above. If not, the dual
                    // form will still show (from pairLayout) but partner fields empty.
                    const layout = getPairFormLayout(row.type);
                    void layout; // dual form will activate via pairLayout derived
                    form.costBasisMode = row.cost_basis_mode === 'manual' || row.cost_basis_mode === 'auto' ? row.cost_basis_mode : 'auto';
                } else {
                    // Standalone edit (no partner) — use explicit mode from BulkModal when available
                    form.costBasisMode = row.cost_basis_mode === 'manual' || row.cost_basis_mode === 'auto' ? row.cost_basis_mode : 'auto';
                }
            } else {
                form.draft = emptyDraft();
                form.costBasisMode = 'auto';
            }
            form.lastTypeForReset = form.draft.type;
            form.links.load(row);
            form.pendingOpen = null;
            form.initialDraftKey = baselineKey();
        });
        // Async hydration (brokers + currencies + asset cache for the picked asset).
        void (async () => {
            await Promise.all([form.brokerList.read(), ensureCurrenciesLoaded(language), ensureAssetsLoaded(), ensureTypesLoaded()]);
            untrack(() => {
                // P-18 (66 TL-1d): opened before the type rules arrived, `fromTx` read the permissive fallback, so a Buy's
                // amount kept its minus. Rebuild the draft of a saved row standing alone, if nobody has touched it yet.
                const stillShown = form.open && form.mode === m && form.items?.[0] === row;
                const standalone = row != null && (row.related_transaction_id == null || row.related_transaction_id <= 0);
                if (!typesAtOpen && stillShown && (m === 'edit' || m === 'view') && row && standalone && baselineKey() === form.initialDraftKey) {
                    form.draft = fromTx(row);
                    form.lastTypeForReset = form.draft.type;
                }
            });
            untrack(() => {
                backfillBroker();
                // Refresh the unsaved-changes baseline now that any auto-set
                // broker_id is in place — otherwise the user would be asked
                // to confirm "discard" on a broker we ourselves just picked.
                form.initialDraftKey = baselineKey();
            });
        })();
    }

    /** After brokers loaded, backfill broker_id only if a single broker is
     *  available (Bugfix-2 §C9) — otherwise leave it 0 so the user must
     *  pick. `forcedBroker` (locked) and `defaultBrokerId` (soft) still win. */
    function backfillBroker(): void {
        if (form.mode !== 'create' || form.draft.broker_id !== 0) return;
        if (form.forcedBroker != null) {
            form.draft = {...form.draft, broker_id: form.forcedBroker};
        } else if (form.defaultBrokerId != null) {
            form.draft = {...form.draft, broker_id: form.defaultBrokerId};
        } else {
            const all = getEditableBrokers();
            if (all.length === 1) form.draft = {...form.draft, broker_id: all[0].id};
        }
    }

    /** «Retry» on an unread Broker list (BRK-2): reads it again, then picks the only Broker as the opening would have. A
     *  form nobody touched stays untouched. */
    async function retryBrokerList(): Promise<void> {
        if (!(await form.brokerList.read())) return;
        untrack(() => {
            const untouched = baselineKey() === form.initialDraftKey;
            backfillBroker();
            if (untouched) form.initialDraftKey = baselineKey();
        });
    }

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
                form.partnerRow = partner;
                // Bug13-fix: clear pre-set inaccessible flag — partner IS accessible
                form.inaccessiblePartnerBrokerId = null;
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
                        form.dualTo = {broker_id: pBid, cash: null, date: row.date};
                    }
                    form.inaccessiblePartnerBrokerId = pBid;
                }
            }
        } catch (e) {
            logLocalError('[TransactionFormModal] Failed to fetch partner', e);
        } finally {
            form.loadingPartner = false;
        }
    }

    function applyPartnerToDualTo(row: TXReadItem, partner: TXReadItem, layout: PairFormLayout) {
        const sides = withPartnerSides(row, partner, layout, {draft: form.draft, dualTo: form.dualTo}, form.mode);
        form.draft = sides.draft;
        form.dualTo = sides.dualTo;
        form.initialDraftKey = baselineKey();
    }

    /** The form's state as one string: the draft, the pair's other side and the linked charges. */
    function baselineKey(): string {
        return JSON.stringify(form.draft) + JSON.stringify(form.dualTo) + form.links.baselinePart();
    }

    /** A change the form makes itself (a load) joins the baseline, unless the user already changed something. */
    function keepingBaseline(change: () => void) {
        const clean = baselineKey() === form.initialDraftKey;
        change();
        if (clean) form.initialDraftKey = baselineKey();
    }

    /** «Open» (F3): show another transaction in this modal; with unsaved changes, after the discard confirmation. */
    function requestOpenTransaction(id: number) {
        requestOpen(() => form.onOpenTransaction?.(id));
    }

    /** The same on a new row of the Bulk (66 TL-11). */
    function requestOpenRow(tempId: string) {
        requestOpen(() => form.onOpenRow?.(tempId));
    }

    function requestOpen(show: () => void) {
        if (hasUnsavedChanges()) {
            form.pendingOpen = show;
            form.confirmCloseOpen = true;
            return;
        }
        show();
    }

    /** Detect unsaved changes vs. the snapshot taken at modal-open. */
    function hasUnsavedChanges(): boolean {
        if (form.isReadonly) return false;
        return baselineKey() !== form.initialDraftKey;
    }

    function requestClose() {
        if (form.committing) return;
        if (hasUnsavedChanges()) {
            form.confirmCloseOpen = true;
            return;
        }
        form.onClose();
    }

    function confirmDiscardAndClose() {
        form.confirmCloseOpen = false;
        if (form.pendingOpen !== null) {
            const show = form.pendingOpen;
            form.pendingOpen = null;
            show();
            return;
        }
        form.onClose();
    }

    /** 66 FIX-1: «Apply and go» of the discard window reached from «Open» in the Bulk: the row goes to the Bulk's table as
     *  «Apply» takes it (nothing is saved), then the form shows the other row. A form that cannot apply stays open, its
     *  cells marked, and nothing changes. */
    async function applyAndOpen() {
        const show = form.pendingOpen;
        form.confirmCloseOpen = false;
        form.pendingOpen = null;
        if (show === null || form.commitOnSave) return;
        if (!form.canCommit) {
            form.checksArmed = true;
            void focusFirstMarkedCell();
            return;
        }
        if (await commit()) show();
    }

    return {hydrateOnOpen, applyAndOpen, confirmDiscardAndClose, keepingBaseline, requestClose, requestOpenRow, requestOpenTransaction, retryBrokerList};
}
