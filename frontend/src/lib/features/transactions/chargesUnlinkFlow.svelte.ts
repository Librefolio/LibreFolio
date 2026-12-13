/**
 * chargesUnlinkFlow — «Unlink the charges» from a table's selection bar (project 66, TL-9), sibling of `chargesLinkFlow`.
 * The Transactions page and the broker's Transactions tab both use it, each with its own
 * `TxChargesActionModal mode="unlink"` bound to `open`, `charges`, `unlinking`, `confirm` and `cancel`, and its `action` in
 * the selection bar. The Bulk has its own «Unlink», which saves nothing until «Save all» (`unlinkSelectedCharges`).
 *
 *   - `action`: `unlink-charges`. It takes the selected rows `isUnlinkable` says (a saved parent, a broker the user edits)
 *     and shows their number; without one it is hidden, and it is never off. A selected parent brings none of its charges.
 *     The type rules are not needed, so they are never asked for (the broker's page opens without them).
 *   - Its click fixes those rows and opens the panel: the panel and the commit are about the rows the user saw.
 *     DLG-6: before it opens, the parents of those rows (`ids`) and all their charges (`parent_ids`) are read, for the
 *     panel's «The group» (`parents`, `siblings`). A failed read opens it all the same, with neither (the chosen charges
 *     alone). A later click or a cancel wins over a click still reading. The commit is still about the chosen rows only.
 *   - `confirm()`: one commit (`unlinkCommit`). Committed → the panel closes, `tx.charges.unlinked` is sent (the rows show
 *     the outcome: no toast) and `onUnlinked` runs (the page empties its selection and reloads). Refused → a toast with the
 *     reasons, the panel stays open. While it saves, a second `confirm()` does nothing and `cancel()` does not close.
 *   - `cancel()`: the panel closes, nothing is saved.
 */
import {fromStore} from 'svelte/store';
import {zodiosApi} from '$lib/api';
import {Unlink} from 'lucide-svelte';
import {_} from '$lib/i18n';
import {notify} from '$lib/stores/app/notify.svelte';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import {canEditBroker} from '$lib/stores/reference/brokerStore';
import type {BulkAction} from '$lib/components/table/types';
import {commitTransactions} from './txCommitApi';
import {commitRefusalMessage} from './commitRefusal';
import {isUnlinkable, unlinkCommit} from './chargeLinkRules';
import {storeIssueContext} from './chargesLinkFlow.svelte';
import type {ResolverContext} from './resolveValidationMessage';
import type {TXReadItem} from './types';

export interface ChargesUnlinkFlowDeps {
    /** The charges were unlinked: the page empties its selection and reloads. */
    onUnlinked: () => Promise<void>;
    /** What a refusal's reasons name (brokers, assets). Absent: the broker and asset stores. */
    issueContext?: () => ResolverContext;
}

export interface ChargesUnlinkFlow {
    /** The panel is open. */
    readonly open: boolean;
    /** The charges fixed at the click. */
    readonly charges: TXReadItem[];
    /** Their parents, read at the click, in the order of the charges (DLG-6). Empty when the read failed. */
    readonly parents: TXReadItem[];
    /** Every charge of those parents, the chosen ones included, read at the click (DLG-6). Empty when the read failed. */
    readonly siblings: TXReadItem[];
    /** The commit is in flight. */
    readonly unlinking: boolean;
    /** The selection bar's entry. */
    readonly action: BulkAction<TXReadItem>;
    confirm(): Promise<void>;
    cancel(): void;
}

export function createChargesUnlinkFlow({onUnlinked, issueContext}: ChargesUnlinkFlowDeps): ChargesUnlinkFlow {
    const translate = fromStore(_);
    const t = (key: string, fallback: string): string => translate.current(key) || fallback;
    const takes = (row: TXReadItem): boolean => isUnlinkable(row, (brokerId) => canEditBroker(brokerId));

    let charges = $state.raw<TXReadItem[]>([]);
    let parents = $state.raw<TXReadItem[]>([]);
    let siblings = $state.raw<TXReadItem[]>([]);
    let open = $state(false);
    let unlinking = $state(false);
    /** Bumped by every click and every cancel: a read answers only the click that asked for it. */
    let clickSeq = 0;

    /** The parents of `chosen` and all their charges; on any failure, neither. */
    async function readGroups(chosen: readonly TXReadItem[]): Promise<{parents: TXReadItem[]; siblings: TXReadItem[]}> {
        const ids = [...new Set(chosen.map((c) => c.parent_transaction_id ?? 0).filter((id) => id > 0))];
        if (ids.length === 0) return {parents: [], siblings: []};
        try {
            const [readParents, readCharges] = await Promise.all([zodiosApi.query_transactions_api_v1_transactions_get({queries: {ids}} as never), zodiosApi.query_transactions_api_v1_transactions_get({queries: {parent_ids: ids}} as never)]);
            const byId = new Map(((readParents ?? []) as TXReadItem[]).map((p) => [p.id, p]));
            const wanted = new Set(ids);
            return {
                parents: ids.flatMap((id) => byId.get(id) ?? []),
                siblings: ((readCharges ?? []) as TXReadItem[]).filter((c) => wanted.has(c.parent_transaction_id ?? 0)),
            };
        } catch {
            return {parents: [], siblings: []};
        }
    }

    const action: BulkAction<TXReadItem> = {
        id: 'unlink-charges',
        icon: Unlink,
        label: () => t('transactions.bulk.unlinkSelected', 'Unlink the charges'),
        shortLabel: () => t('transactions.form.charges.unlink', 'Unlink'),
        appliesTo: takes,
        pointless: (rows) => !rows.some(takes),
        onClick: async (rows) => {
            const seq = ++clickSeq;
            const chosen = rows.filter(takes);
            if (chosen.length === 0) return;
            const read = await readGroups(chosen);
            // A cancel or a later click: the answer is not this panel's.
            if (seq !== clickSeq) return;
            charges = chosen;
            parents = read.parents;
            siblings = read.siblings;
            open = true;
        },
    };

    async function confirm(): Promise<void> {
        if (!open || unlinking) return;
        const failed = t('transactions.chargesUnlink.failed', 'Unlinking the charges failed');
        unlinking = true;
        try {
            const result = await commitTransactions(unlinkCommit(charges), {fallback: failed});
            if (result.committed) {
                open = false;
                notify({name: 'tx.charges.unlinked', detail: {charges: charges.map((c) => c.id)}});
                await onUnlinked();
            } else {
                toasts.error(commitRefusalMessage(result, failed, translate.current, (issueContext ?? storeIssueContext)()));
            }
        } finally {
            unlinking = false;
        }
    }

    return {
        get open() {
            return open;
        },
        get charges() {
            return charges;
        },
        get parents() {
            return parents;
        },
        get siblings() {
            return siblings;
        },
        get unlinking() {
            return unlinking;
        },
        action,
        confirm,
        cancel: () => {
            if (unlinking) return;
            clickSeq++;
            open = false;
        },
    };
}
