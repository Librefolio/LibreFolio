/**
 * «Link as pair» and «Split pair» on the Transactions page: what the selection allows, the confirmations and the saves.
 */
import {transactionTypeName} from '$lib/features/transactions/transactionTypeName';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import {canEditBroker} from '$lib/stores/reference/brokerStore';
import {promoteNotesDiverge} from '../bulk/promoteHelpers';
import {txRowRef} from '../chargeLinkRules';
import {commitRefusalMessage} from '../commitRefusal';
import type {ResolverContext} from '../resolveValidationMessage';
import {findPromoteMatch} from '../transactionTypeStore';
import {commitTransactions} from '../txCommitApi';
import {txStoreGet} from '../txStore.svelte';
import type {TXReadItem} from '../types';

type Translate = (key: string, options?: {values?: Record<string, string | number>}) => string;

export interface PromoteSplitDeps {
    selection: () => TXReadItem[];
    /** The page's `$_`, read when called, so what is derived from it follows the language. */
    translate: () => Translate;
    /** Read the transaction types' version, so the match is found once they are loaded. */
    watchTypes: () => void;
    /** After a save: empty the selection and reload. */
    onSaved: () => Promise<void>;
    issueContext: () => ResolverContext;
}

export function createPromoteSplit({selection, translate, watchTypes, onSaved, issueContext}: PromoteSplitDeps) {
    // B1-17: Selection-based promote (replaces PromotePairWizardModal).
    let promoteConfirmOpen = $state(false);
    let promoteTarget = $state<{targetType: string; targetLabel: string; idA: number; idB: number} | null>(null);
    let promoting = $state(false);
    let promoteMergeOpen = $state(false);
    let promoteMergeData = $state<{txA: any; txB: any; targetTypeLabel: string} | null>(null);

    // Split state
    let splitConfirmOpen = $state(false);
    let splitConfirmTx = $state<TXReadItem | null>(null);
    let splitConfirmPartner = $state<TXReadItem | null>(null);
    let splitting = $state(false);

    /**
     * True when the current selection is a compatible DEPOSIT+WITHDRAWAL pair
     * with no existing link. Used to seed the wizard slots with the selected
     * rows; otherwise the wizard opens empty and the user picks from
     * "Saved transactions" / "Create new".
     */
    // B1-17: Selection-based promote — uses server-driven promote_from metadata.
    let promoteMatch = $derived.by(() => {
        watchTypes(); // re-evaluate when type cache is populated
        if (selection().length !== 2) return null;
        const [a, b] = selection();
        // Both must be unpaired DB rows
        if (a.related_transaction_id != null || b.related_transaction_id != null) return null;
        // Access guard: both brokers must be EDITOR+
        if (!canEditBroker(a.broker_id) || !canEditBroker(b.broker_id)) return null;
        return findPromoteMatch(a.type, b.type, translate(), {
            brokerA: a.broker_id,
            brokerB: b.broker_id,
            currencyA: a.cash?.code,
            currencyB: b.cash?.code,
            assetA: a.asset_id,
            assetB: b.asset_id,
            qtyA: Number(a.quantity ?? 0),
            qtyB: Number(b.quantity ?? 0),
            eventA: a.asset_event_id ?? null,
            eventB: b.asset_event_id ?? null,
        });
    });

    /** 66 C22: a pair the linked charges of a row forbid (rule 6) is offered off, with the reason; the backend stays the
     *  defence (`chargesBlockParentType`). The one place the off state is born: to drop it, return null here. */
    let promoteChargesHolder = $derived(promoteMatch ? (selection().find((row) => (row.charges_count ?? 0) > 0) ?? null) : null);
    let promoteHint = $derived.by(() => {
        if (!promoteChargesHolder) return '';
        const t = translate();
        return t('transactions.promote.chargesBlock', {values: {type: transactionTypeName(t, promoteChargesHolder.type), ref: txRowRef(promoteChargesHolder.id, null, t)}});
    });

    function onPromotePair() {
        if (selection().length !== 2 || !promoteMatch || promoteChargesHolder) return;
        const a = selection()[0];
        const b = selection()[1];
        promoteTarget = {
            targetType: promoteMatch.targetType,
            targetLabel: promoteMatch.targetLabel,
            idA: a.id,
            idB: b.id,
        };
        // Check if fields diverge → MergeModal, else direct ConfirmModal
        const descA = a.description ?? '',
            descB = b.description ?? '';
        const tagsA = a.tags ?? [],
            tagsB = b.tags ?? [];
        const dateA = a.date,
            dateB = b.date;
        const cbA = a.cost_basis_override ?? '',
            cbB = b.cost_basis_override ?? '';
        const diverges = promoteNotesDiverge(a, b);
        if (diverges) {
            promoteMergeData = {
                txA: {label: `#${a.id}`, description: descA, tags: tagsA, date: dateA, cost_basis_override: cbA},
                txB: {label: `#${b.id}`, description: descB, tags: tagsB, date: dateB, cost_basis_override: cbB},
                targetTypeLabel: promoteMatch.targetLabel,
            };
            promoteMergeOpen = true;
        } else {
            promoteConfirmOpen = true;
        }
    }

    async function confirmPromote() {
        if (!promoteTarget) return;
        // Direct commit (no merge needed — fields identical)
        await onPromoteMergeConfirm({});
    }

    async function onPromoteMergeConfirm(resolved: Record<string, unknown>) {
        if (!promoteTarget) return;
        promoting = true;
        try {
            const payload: Record<string, unknown> = {
                promotes: [{id_a: promoteTarget.idA, id_b: promoteTarget.idB, ...(Object.keys(resolved).length > 0 ? {resolved_fields: resolved} : {})}],
            };
            const result = await commitTransactions(payload, {fallback: translate()('transactions.promote.failed') || 'Promote failed'});
            if (result.committed) {
                promoteMergeOpen = false;
                promoteConfirmOpen = false;
                promoteTarget = null;
                promoteMergeData = null;
                await onSaved();
            } else {
                // W-B39: a refusal says why; the confirmation stays open.
                toasts.error(commitRefusalMessage(result, translate()('transactions.promote.failed') || 'Promote failed', translate(), issueContext()));
            }
        } finally {
            promoting = false;
        }
    }

    function handleSplitRow(row: TXReadItem) {
        splitConfirmTx = row;
        splitConfirmPartner = row.related_transaction_id ? ((txStoreGet(row.related_transaction_id) as TXReadItem | null) ?? null) : null;
        splitConfirmOpen = true;
    }

    async function confirmSplit() {
        if (!splitConfirmTx) return;
        if (!splitConfirmPartner) {
            toasts.error(translate()('transactions.split.noPartner') || 'Cannot split: partner not found');
            return;
        }
        splitting = true;
        try {
            const result = await commitTransactions({splits: [{id_a: splitConfirmTx.id, id_b: splitConfirmPartner.id}]}, {fallback: translate()('transactions.split.failed') || 'Split failed'});
            if (result.committed) {
                toasts.success(translate()('transactions.split.success') || 'Pair unlinked successfully');
                splitConfirmOpen = false;
                splitConfirmTx = null;
                splitConfirmPartner = null;
                await onSaved();
            } else {
                // W-B39: a refusal says why; the confirmation stays open.
                toasts.error(commitRefusalMessage(result, translate()('transactions.split.failed') || 'Split failed', translate(), issueContext()));
            }
        } finally {
            splitting = false;
        }
    }

    function cancelPromote(): void {
        promoteConfirmOpen = false;
        promoteTarget = null;
    }

    function cancelMerge(): void {
        promoteMergeOpen = false;
        promoteMergeData = null;
    }

    function cancelSplit(): void {
        splitConfirmOpen = false;
        splitConfirmTx = null;
        splitConfirmPartner = null;
    }

    return {
        get match() {
            return promoteMatch;
        },
        get chargesHolder() {
            return promoteChargesHolder;
        },
        get hint() {
            return promoteHint;
        },
        get confirmOpen() {
            return promoteConfirmOpen;
        },
        get target() {
            return promoteTarget;
        },
        get promoting() {
            return promoting;
        },
        get mergeOpen() {
            return promoteMergeOpen;
        },
        get mergeData() {
            return promoteMergeData;
        },
        get splitOpen() {
            return splitConfirmOpen;
        },
        get splitTx() {
            return splitConfirmTx;
        },
        get splitPartner() {
            return splitConfirmPartner;
        },
        get splitting() {
            return splitting;
        },
        start: onPromotePair,
        confirm: confirmPromote,
        confirmMerge: onPromoteMergeConfirm,
        cancelPromote,
        cancelMerge,
        startSplit: handleSplitRow,
        confirmSplit,
        cancelSplit,
    };
}
