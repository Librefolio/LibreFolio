/**
 * txGroupRows — the rows of «The group» (lane 66, DLG-1), the list the linked-charges windows draw with `TxGroupTree`:
 * one row per transaction, a charge under its parent, the badges each row carries. Pure: the caller hands the
 * transactions and their references (`txRowRef`: `#id` saved, the caller's label new, «new» without one).
 *
 *   - `groupTrees`: one tree per parent, in the order of the panels' former table (each parent followed by its charges,
 *     a charge of no listed parent after them all). Grouped by object, never by id: two new charges both have id 0.
 *   - `linkTrees`: «Link the charges» — the rows apart before, the group they make after.
 *   - `deleteBadges`: the badges of «Delete … ?».
 *   - `roleBreakTree`: «The link cannot stay» (DLG-4) — the group with the row the window is about and the other end.
 *   - `savedLinksTree`: «Unlink a saved transaction?» (DLG-5) — the same group, the other end named by the caller.
 *   - `unlinkTrees`: «Unlink the charges» (DLG-6) — each parent with all its charges, the ones being unlinked «selected».
 */
import type {TXReadItem} from '../types';

/** A transaction and how the window names it. */
export interface GroupRowSource {
    tx: TXReadItem;
    ref: string;
    /** The caller's own key for the row (the Bulk's `op-<tempId>`), published as `data-row-key`. */
    rowKey?: string;
}

/** One row of a tree: the transaction, its reference, its place, and the badges it carries besides its reference. */
export interface GroupRow extends GroupRowSource {
    /** Unique in its window: the row's place, never a transaction id (two new rows both have id 0). */
    key: string;
    role: 'parent' | 'charge';
    /** «this row»: the transaction the window is about. */
    current: boolean;
    /** «already saved»: shown where new and saved rows mix (the Bulk). */
    saved: boolean;
    /** «selected»: one of several transactions the user chose. */
    selected: boolean;
    /** The other end of a link a window is about (DLG-4: the parent of a charge, the charges of a parent). */
    affected?: boolean;
}

export interface GroupTree {
    rows: GroupRow[];
}

const row = (source: GroupRowSource, role: GroupRow['role'], key: string): GroupRow => ({...source, key, role, current: false, saved: false, selected: false});

/** Each parent followed by its charges (a charge whose `parent_transaction_id` is the parent's id, each charge once, in
 *  the order given); the charges of no listed parent close the list, as a tree of their own. */
export function groupTrees(parents: readonly GroupRowSource[], charges: readonly GroupRowSource[]): GroupTree[] {
    const placed = new Set<number>();
    const trees: GroupTree[] = parents.map((parent, pi) => {
        const rows = [row(parent, 'parent', `p${pi}`)];
        charges.forEach((charge, ci) => {
            if (placed.has(ci) || charge.tx.parent_transaction_id !== parent.tx.id) return;
            rows.push(row(charge, 'charge', `c${ci}`));
            placed.add(ci);
        });
        return {rows};
    });
    const stray = charges.flatMap((charge, ci) => (placed.has(ci) ? [] : [row(charge, 'charge', `c${ci}`)]));
    if (stray.length > 0) trees.push({rows: stray});
    return trees;
}

/** «Link the charges»: before, the rows apart (the parent, then the charges chosen); after, the group they make — the
 *  parent, the charges it already has (`linked`), then the ones being linked. No badge but the reference. */
export function linkTrees(parent: GroupRowSource, linked: readonly GroupRowSource[], charges: readonly GroupRowSource[]): {before: GroupTree; after: GroupTree} {
    return {
        before: {rows: [row(parent, 'parent', 'p0'), ...charges.map((c, ci) => row(c, 'charge', `c${ci}`))]},
        after: {rows: [row(parent, 'parent', 'p0'), ...linked.map((c, li) => row(c, 'charge', `l${li}`)), ...charges.map((c, ci) => row(c, 'charge', `c${ci}`))]},
    };
}

/** «Delete … ?»: «this row» on the parent of a single tree, «selected» on every parent of several; «already saved» on
 *  every saved row (id > 0) only with `markSaved` — in the Bulk, where new and saved rows mix. */
export function deleteBadges(trees: readonly GroupTree[], {markSaved}: {markSaved: boolean}): GroupTree[] {
    const parents = trees.filter((tree) => tree.rows[0]?.role === 'parent').length;
    return trees.map((tree) => ({
        rows: tree.rows.map((r) => ({
            ...r,
            current: r.role === 'parent' && parents === 1,
            selected: r.role === 'parent' && parents > 1,
            saved: markSaved && r.tx.id > 0,
        })),
    }));
}

/** «The link cannot stay» (DLG-4): the whole group. A charge: the parent first (the other end, `affected`), this row under
 *  it (`current`), then the parent's other charges. A parent: this row first, then its charges (the other end). «already
 *  saved» on every row with an id: the window opens in the Bulk, where new and saved rows mix. */
export function roleBreakTree(input: {case: 'charge' | 'parent'; parent?: GroupRowSource | null; self: GroupRowSource; others: readonly GroupRowSource[]}): GroupRow[] {
    const badge = (r: GroupRow, current: boolean, affected: boolean): GroupRow => ({...r, current, affected, saved: r.tx.id > 0});
    if (input.case === 'parent') {
        return [badge(row(input.self, 'parent', 'self'), true, false), ...input.others.map((c, i) => badge(row(c, 'charge', `o${i}`), false, true))];
    }
    const head = input.parent ? [badge(row(input.parent, 'parent', 'parent'), false, true)] : [];
    return [...head, badge(row(input.self, 'charge', 'self'), true, false), ...input.others.map((c, i) => badge(row(c, 'charge', `o${i}`), false, false))];
}

/** «Unlink a saved transaction?» (DLG-5): the group a change of broker or asset is made in, in the order of window 1 —
 *  the parent, when this row is a charge; this row (`current`); the other charges. What stays behind is not fixed by the
 *  row's role, so the caller marks it (`affected` on a source): the saved charges under a new parent, the saved parent
 *  of a new charge, the saved sisters. «already saved» on every row with an id. */
export function savedLinksTree(input: {parent?: (GroupRowSource & {affected?: boolean}) | null; self: GroupRowSource; others: readonly (GroupRowSource & {affected?: boolean})[]}): GroupRow[] {
    const badge = (source: GroupRowSource & {affected?: boolean}, role: GroupRow['role'], key: string, current: boolean): GroupRow => {
        const {affected, ...plain} = source;
        return {...row(plain, role, key), current, affected: affected === true, saved: source.tx.id > 0};
    };
    const head = input.parent ? [badge(input.parent, 'parent', 'parent', false)] : [];
    return [...head, badge(input.self, input.parent ? 'charge' : 'parent', 'self', true), ...input.others.map((c, i) => badge(c, 'charge', `o${i}`, false))];
}

/** «Unlink the charges» (DLG-6): one tree per parent with all its charges (`siblings`, as read), the charges being
 *  unlinked (`chosen`) «selected» and the ones that stay with no badge. A chosen charge the read did not return sits
 *  under its parent all the same (once). A sister whose parent the read did not return is not drawn: only the chosen
 *  charges stand with no parent. With no parent (the read failed), the chosen charges alone, one list. */
export function unlinkTrees(parents: readonly GroupRowSource[], siblings: readonly GroupRowSource[], chosen: readonly GroupRowSource[]): GroupTree[] {
    const picked = new Set(chosen.map((c) => c.tx.id));
    const known = new Set(parents.map((p) => p.tx.id));
    const sisters = siblings.filter((c) => picked.has(c.tx.id) || known.has(c.tx.parent_transaction_id ?? 0));
    const read = new Set(sisters.map((c) => c.tx.id));
    const charges = parents.length > 0 ? [...sisters, ...chosen.filter((c) => !read.has(c.tx.id))] : chosen;
    return groupTrees(parents, charges).map((tree) => ({rows: tree.rows.map((r) => ({...r, selected: r.role === 'charge' && picked.has(r.tx.id)}))}));
}
