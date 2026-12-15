/**
 * The «fix flagged rows» step of the import wizard: how each flagged row was settled, the snapshots that let a correction be
 * undone, the rows the step lists, and the functions that apply, accept, reopen and reset a correction. The wizard keeps
 * the merged rows; they come in as a getter and a setter, because a correction rewrites them and a split adds the legs.
 */
import {getTypeRule} from '$lib/features/transactions/transactionTypeStore';
import {applySignRules, type ImportTodo} from '$lib/features/transactions/txPayloadHelpers';
import type {TransactionCreateItem} from '$lib/types';
import {isFixStepTodo, rowStaysInFixStep, todosAfterSettle, todosAfterReopen} from '$lib/features/transactions/import/fixRowLifecycle';
import type {MergedTx} from '$lib/features/transactions/import/importTypes';
import {MAX_SPLIT_LEGS, SPLIT_LEG_INDEX_BASE, splitLegRows} from '$lib/features/transactions/import/importChargeNames';
import type {FixPatch} from '$lib/features/transactions/import/FixFlaggedStep.svelte';

/** Bare ISIN detector: 2 country letters, 9 alphanumerics, 1 check digit. */
export const ISIN_RE = /\b([A-Z]{2}[A-Z0-9]{9}\d)\b/;

export interface FixStepDeps {
    mergedTransactions: () => MergedTx[];
    setMergedTransactions: (rows: MergedTx[]) => void;
    isBeforeHistory: (mt: MergedTx) => boolean;
}

export function createFixStep({mergedTransactions, setMergedTransactions, isBeforeHistory}: FixStepDeps) {
    /**
     * How the user settled each flagged row in the `fix` step: by correcting it, or by
     * accepting the plugin's fallback. Kept apart from the todos themselves so a re-parse
     * can restore the original verdict, and kept per-row (rather than as a bare "done"
     * set) so the list can show *which* decision was taken.
     */
    let fixDecisions = $state<Record<number, 'corrected' | 'kept'>>({});
    /** The flagged todos as they were before being retired — the row stays readable. */
    let fixTodoSnapshot = $state<Record<number, ImportTodo[]>>({});
    /** The transaction as the plugin read it, so a correction can always be undone. */
    let fixTxSnapshot = $state<Record<number, TransactionCreateItem>>({});
    let fixExpandedIndices = $state<Set<number>>(new Set());
    /**
     * Row index whose asset is being created, and the ids created so far. The instrument
     * of a flagged row can be in neither the analysis list nor the database — the file
     * only ever named it in the free-text description of this one line — so the step
     * needs a way out that does not send the user off to another screen.
     */
    let fixCreateAssetIndex = $state<number | null>(null);
    /** What the user had typed in the picker when they gave up looking — usually the name. */
    let fixCreateAssetQuery = $state('');
    let fixCreatedAssets = $state<Record<number, number>>({});

    /**
     * Rows the plugin could not fully understand: it booked them somehow, but said so.
     * They must be settled before the database comparison, because a purchase misread as
     * a cash withdrawal gets compared against cash withdrawals — the wrong question,
     * asked confidently.
     *
     * A settled row stays in the list, badged with the decision and still editable: the
     * blockers it carried are retired from the transaction (so the bulk editor no longer
     * refuses to save), which is why the todos shown here come from `fixTodoSnapshot`.
     */
    let fixStepRows = $derived(
        mergedTransactions()
            .filter((m) => !isBeforeHistory(m) && rowStaysInFixStep(m.todos, fixDecisions[m.index]))
            // Only the todos this step can actually act on are handed over: showing a row a
            // cost-basis complaint it cannot fix here would be noise at best.
            .map((m) => ({
                index: m.index,
                tx: m.tx as unknown as Record<string, unknown>,
                todos: fixTodoSnapshot[m.index] ?? m.todos.filter(isFixStepTodo),
                decision: fixDecisions[m.index] ?? null,
            })),
    );

    let fixStepPendingCount = $derived(fixStepRows.filter((r) => r.decision === null).length);

    function toggleFixRow(index: number) {
        const next = new Set(fixExpandedIndices);
        if (next.has(index)) next.delete(index);
        else next.add(index);
        fixExpandedIndices = next;
    }

    /** Every index a given source row's legs can occupy, in order (`SPLIT_LEG_INDEX_BASE`, `importChargeNames.ts`). */
    function legIndices(index: number): number[] {
        return Array.from({length: MAX_SPLIT_LEGS}, (_, k) => SPLIT_LEG_INDEX_BASE * (k + 1) + index);
    }

    /**
     * Writes the user's correction onto the merged transaction and retires its blocker
     * todos. The parse response itself is left untouched: it stays the plugin's objective
     * reading of the file, and a re-parse must be able to restore it.
     */
    function applyFixToRow(index: number, patch: FixPatch) {
        snapshotFixTodos(index);
        let legs: MergedTx[] = [];
        setMergedTransactions(
            mergedTransactions().map((m) => {
                if (m.index !== index) return m;
                const tx = {...m.tx} as TransactionCreateItem;
                if (patch.type) (tx as {type?: string}).type = patch.type;
                if (patch.asset_id !== undefined) (tx as {asset_id?: number | null}).asset_id = patch.asset_id;
                if (patch.quantity !== undefined && patch.quantity !== '') (tx as {quantity?: string}).quantity = String(patch.quantity);
                // Retyping a row changes what its numbers are allowed to mean: a deposit becoming
                // a sale needs a negative quantity, a withdrawal becoming a purchase a negative
                // amount. The user states magnitudes — the sign is the type's business, exactly as
                // in the transaction form — and getting it wrong here fails the whole duplicate
                // re-check with a validation error and falls back to a stale verdict.
                const rule = getTypeRule(String((tx as {type?: string}).type ?? ''));
                const signed = applySignRules(String((tx as {quantity?: string}).quantity ?? '0'), (tx as {cash?: {code: string; amount: string} | null}).cash ?? null, rule);
                (tx as {quantity?: string}).quantity = signed.signedQty;
                (tx as {cash?: {code: string; amount: string} | null}).cash = signed.signedCash;
                if (patch.split) {
                    // The bank moved one amount and that amount is the one thing in the row we
                    // know to be right, so the legs are written as a share of it: what the user
                    // named, and the rest. Their sum is the original by construction — there is
                    // no arithmetic here that could drift away from the statement.
                    //
                    // The trade keeps the row's direction; a charge is always money leaving, on
                    // a purchase as much as on a sale, where it was withheld from the proceeds.
                    const cash = (tx as {cash?: {code: string; amount: string} | null}).cash ?? null;
                    const code = cash?.code ?? 'EUR';
                    const sign = Number(cash?.amount ?? '0') < 0 ? '-' : '';
                    (tx as {cash?: {code: string; amount: string} | null}).cash = {code, amount: `${sign}${patch.split.main}`};
                    // 66 P1b (D10): the legs are born linked to the trade, which is named for them.
                    const split = splitLegRows({...m, tx}, patch.split.legs);
                    legs = split.legs;
                    return {...m, tx: split.parent.tx, todos: todosAfterSettle(m.todos)};
                }
                return {...m, tx, todos: todosAfterSettle(m.todos)};
            }),
        );
        // Re-applying with different charges replaces the legs instead of stacking new ones.
        const stale = new Set(legIndices(index));
        setMergedTransactions(mergedTransactions().filter((m) => !stale.has(m.index)));
        if (legs.length > 0) {
            const at = mergedTransactions().findIndex((m) => m.index === index);
            setMergedTransactions([...mergedTransactions().slice(0, at + 1), ...legs, ...mergedTransactions().slice(at + 1)]);
        }
        markFixResolved(index, 'corrected');
    }

    /** The user judged the plugin's fallback good enough — record the decision, keep the row. */
    function acceptPluginFallback(index: number) {
        // "Keep as read" is a statement about the plugin's reading, so a correction already
        // applied — and the legs it created — has to be undone first. Without this the row
        // kept the corrected transaction under a badge that denies it was ever corrected.
        // A row that was never applied has no snapshot, and the reset is a no-op.
        resetFixRow(index);
        snapshotFixTodos(index);
        setMergedTransactions(mergedTransactions().map((m) => (m.index === index ? {...m, todos: todosAfterSettle(m.todos)} : m)));
        markFixResolved(index, 'kept');
    }

    /**
     * The user touched a field on a row they had already settled: the decision lapses, the row
     * goes back to the colour and the wording it had when it was flagged. The transaction is
     * deliberately left alone — the draft they are editing was read off it, so restoring it
     * would move the values under their hands.
     */
    function reopenFixRow(index: number) {
        if (fixDecisions[index] === undefined) return;
        fixDecisions = Object.fromEntries(Object.entries(fixDecisions).filter(([k]) => Number(k) !== index));
        // Settling a row retires its todos, so from that moment the row stayed in the step
        // only because it carried a decision. Withdrawing the decision without giving the
        // todos back left it matching neither half of the filter and the row vanished from
        // under the user mid-edit, recoverable only by reloading. The transaction itself is
        // deliberately untouched: the draft being edited was read off it.
        const todos = fixTodoSnapshot[index];
        if (!todos) return;
        setMergedTransactions(mergedTransactions().map((m) => (m.index === index ? {...m, todos: todosAfterReopen(m.todos, todos)} : m)));
    }

    /** "Everything the plugin proposed is fine" — settles every row still waiting. */
    function acceptAllPluginFallbacks(indices?: number[]) {
        const scope = indices ? new Set(indices) : null;
        for (const row of fixStepRows.filter((r) => r.decision === null && (scope === null || scope.has(r.index)))) acceptPluginFallback(row.index);
    }

    function fixRowDescription(index: number): string {
        const row = mergedTransactions().find((m) => m.index === index);
        const desc = row?.tx?.description;
        return typeof desc === 'string' ? desc.trim() : '';
    }

    /**
     * Search seeds taken from the description. The plugin could not read an instrument out
     * of it, so nothing here is claimed to be the name — these are candidates the user
     * filters, which is why the whole description is offered alongside its parts.
     */
    function fixCreateHints(index: number): string[] {
        const desc = fixRowDescription(index);
        if (desc === '') return [];
        const isin = desc.match(ISIN_RE)?.[1];
        const words = desc
            .split(/[\s:;,/|]+/)
            .map((w) => w.trim())
            .filter((w) => w.length >= 3 && w.length <= 24 && /[A-Za-z]/.test(w) && !/^\d+$/.test(w));
        return [...new Set([...(isin ? [isin] : []), desc, ...words])];
    }

    /**
     * Keeps the flagged todos alive for display after they have been retired from the
     * transaction: the row stays visible and editable, so its reason must stay readable.
     */
    function snapshotFixTodos(index: number) {
        const row = mergedTransactions().find((m) => m.index === index);
        if (!row) return;
        if (!fixTxSnapshot[index]) fixTxSnapshot = {...fixTxSnapshot, [index]: {...row.tx}};
        if (fixTodoSnapshot[index]) return;
        const todos = row.todos.filter(isFixStepTodo);
        if (todos.length > 0) fixTodoSnapshot = {...fixTodoSnapshot, [index]: todos};
    }

    /**
     * Puts a settled row back exactly as the plugin read it. Correcting a row rewrites the
     * transaction and retires its todos, so without the snapshots there would be no way
     * back from a wrong answer other than re-uploading the file.
     */
    function resetFixRow(index: number) {
        const original = fixTxSnapshot[index];
        const todos = fixTodoSnapshot[index];
        const staleLegs = new Set(legIndices(index));
        setMergedTransactions(
            mergedTransactions()
                // A leg only exists because of a correction, so undoing the correction removes it.
                .filter((m) => !staleLegs.has(m.index))
                .map((m) => {
                    if (m.index !== index) return m;
                    return {
                        ...m,
                        // The snapshot is the row as the plugin read it, before any split named it (66 P1b): a reset trade
                        // never keeps the wizard's name.
                        tx: original ? ({...original} as TransactionCreateItem) : withoutSplitName(m.tx, index),
                        todos: todosAfterReopen(m.todos, todos),
                    };
                }),
        );
        fixDecisions = Object.fromEntries(Object.entries(fixDecisions).filter(([k]) => Number(k) !== index));
        fixCreatedAssets = Object.fromEntries(Object.entries(fixCreatedAssets).filter(([k]) => Number(k) !== index));
    }

    /** A row without the name the wizard's split gave it (`split:<index>`, `splitLegRows`); any other name is kept. */
    function withoutSplitName(tx: TransactionCreateItem, index: number): TransactionCreateItem {
        const {ref, ...rest} = tx as TransactionCreateItem & {ref?: string | null};
        return ref === `split:${index}` ? (rest as TransactionCreateItem) : tx;
    }

    function resetAllFixRows(indices?: number[]) {
        const scope = indices ? new Set(indices) : null;
        for (const row of fixStepRows.filter((r) => r.decision !== null && (scope === null || scope.has(r.index)))) resetFixRow(row.index);
    }

    function markFixResolved(index: number, decision: 'corrected' | 'kept') {
        fixDecisions = {...fixDecisions, [index]: decision};
        const open = new Set(fixExpandedIndices);
        open.delete(index);
        fixExpandedIndices = open;
    }

    /** A full reset: every decision, snapshot and fold, and the asset being created. */
    function reset() {
        fixDecisions = {};
        fixTodoSnapshot = {};
        fixTxSnapshot = {};
        fixExpandedIndices = new Set();
        fixCreateAssetIndex = null;
        fixCreateAssetQuery = '';
        fixCreatedAssets = {};
    }

    /** What a change upstream throws away: the same as `reset()`, except the snapshot of the rows as the plugin read them. */
    function resetDownstream() {
        fixDecisions = {};
        fixTodoSnapshot = {};
        fixExpandedIndices = new Set();
        fixCreateAssetIndex = null;
        fixCreateAssetQuery = '';
        fixCreatedAssets = {};
    }

    return {
        get fixStepRows() {
            return fixStepRows;
        },
        get fixStepPendingCount() {
            return fixStepPendingCount;
        },
        get fixExpandedIndices() {
            return fixExpandedIndices;
        },
        get fixCreateAssetIndex() {
            return fixCreateAssetIndex;
        },
        set fixCreateAssetIndex(value: number | null) {
            fixCreateAssetIndex = value;
        },
        get fixCreateAssetQuery() {
            return fixCreateAssetQuery;
        },
        set fixCreateAssetQuery(value: string) {
            fixCreateAssetQuery = value;
        },
        get fixCreatedAssets() {
            return fixCreatedAssets;
        },
        set fixCreatedAssets(value: Record<number, number>) {
            fixCreatedAssets = value;
        },
        reset,
        resetDownstream,
        toggleFixRow,
        applyFixToRow,
        acceptPluginFallback,
        reopenFixRow,
        acceptAllPluginFallbacks,
        fixRowDescription,
        fixCreateHints,
        resetFixRow,
        resetAllFixRows,
    };
}
