/**
 * The rows of the transactions table (`TransactionsTable.svelte`) and their pages, as pure functions.
 *
 * The table builds its display rows (pairs adjacent, ghost partners), folds the linked charges under their parent
 * (project 66, lot F5) and slices them into pages here, so the rules can be tested without mounting the table.
 */
import type {TXReadItem} from './types';
import {paginateFlat} from '$lib/components/table/dataTableLogic';

/** Display row = TXReadItem + decoration metadata for adjacency rendering. */
export interface DisplayRow {
    tx: TXReadItem;
    /** True when partner is rendered for context (not in main filter set). */
    isGhost: boolean;
    /** True when this row is the receiver half of a linked pair. */
    isReceiver: boolean;
    /** Pair anchor id (giver tx id). null when not part of a pair. */
    pairAnchorId: number | null;
    /** Bug7-fix: stable sort index for flat mode — preserves date-desc order
     *  while keeping paired rows adjacent (giver then receiver). */
    sortIndex: number;
    /** A parent's linked charges in the list (F5); 0 for any other row. */
    chargeCount?: number;
    /** A charge shown under its open parent: the parent's id; `null` for any other row. */
    chargeOfId?: number | null;
    /** A FEE or TAX linked to a parent: it carries `↳` and 🔗. */
    isChargeRow?: boolean;
    /** The parent of a charge shown under it: the filters read it, so the charge follows its parent. */
    followTx?: TXReadItem | null;
}

/** How `foldCharges` folds. */
export interface FoldOptions {
    /** Folded (no sort, no filter on the type): the charges sit under their parent. */
    folded: boolean;
    /** The parents shown open. */
    expandedIds: ReadonlySet<number>;
    /** The active filters, read on a parent or a row on its own; always true without filters. */
    passes: (row: DisplayRow) => boolean;
}

/** The parent a row is linked to, when it is a charge. */
function parentIdOf(row: DisplayRow): number | null {
    const id = row.tx.parent_transaction_id ?? 0;
    return id > 0 ? id : null;
}

/**
 * Fold the linked charges under their parent (F5), after the pairs are built.
 *  - Flat (`folded: false`): every row stays, in its order; charges are marked and parents count their charges.
 *  - Folded: the filters read the parents and the rows on their own; a charge follows its parent, shown right after it
 *    only while the parent is open. A charge whose parent fails the filters is a row on its own when it passes them.
 */
export function foldCharges(rows: DisplayRow[], {folded, expandedIds, passes}: FoldOptions): DisplayRow[] {
    const present = new Map<number, DisplayRow>();
    for (const row of rows) if (!row.isGhost) present.set(row.tx.id, row);
    const byParent = new Map<number, DisplayRow[]>();
    for (const row of rows) {
        const parentId = parentIdOf(row);
        if (parentId === null || !present.has(parentId)) continue;
        const list = byParent.get(parentId);
        if (list) list.push(row);
        else byParent.set(parentId, [row]);
    }
    const plain = (row: DisplayRow): DisplayRow => ({...row, isChargeRow: parentIdOf(row) !== null, chargeCount: byParent.get(row.tx.id)?.length ?? 0, chargeOfId: null, followTx: null});
    if (!folded) return rows.map(plain);

    const verdict = new Map<DisplayRow, boolean>();
    const ok = (row: DisplayRow): boolean => {
        let value = verdict.get(row);
        if (value === undefined) {
            value = passes(row);
            verdict.set(row, value);
        }
        return value;
    };
    const out: DisplayRow[] = [];
    for (const row of rows) {
        const parentId = parentIdOf(row);
        const parent = parentId === null ? undefined : present.get(parentId);
        if (parent) {
            if (!ok(parent) && ok(row)) out.push(plain(row));
            continue;
        }
        if (!ok(row)) continue;
        out.push(plain(row));
        const charges = byParent.get(row.tx.id);
        if (charges && expandedIds.has(row.tx.id)) {
            for (const charge of charges) out.push({...charge, isChargeRow: true, chargeCount: 0, chargeOfId: row.tx.id, followTx: row.tx});
        }
    }
    return out;
}

/** A row the page size counts: every row but a charge shown under its open parent (66 TL-19). */
export function countsOnPage(row: DisplayRow): boolean {
    return row.chargeOfId == null;
}

/** A row that never opens a page: the receiver of a pair, or a charge under its open parent. */
function follows(row: DisplayRow): boolean {
    return row.isReceiver || row.chargeOfId != null;
}

/**
 * Slice the rows into pages.
 *  - Grouped mode (`grouped`): a page closes only before a row that does not follow the previous one, so the receiver
 *    half of a pair stays with its giver even when the page is full (that page holds `pageSize + 1` rows).
 *  - Flat mode: standard fixed-size pagination — every row is independent
 *    and ordering wins over pair coupling. `pageSize <= 0` ⇒ single page.
 * In both, a charge shown under its open parent never opens a page and takes no room on it (66 TL-19, the developer's
 * choice): a page of 10 holds 10 rows and every charge open under them, so opening or closing a parent moves no row
 * to another page, and the pager counts the same rows (`countsOnPage`).
 */
export function paginateRows(rows: DisplayRow[], pageSize: number, grouped: boolean): DisplayRow[][] {
    const result: DisplayRow[][] = [];
    // Flat mode: a charge under its open parent never opens a page nor fills one (`paginateFlat`, shared with the
    // Bulk's grid, where it still fills).
    if (!grouped) return paginateFlat(rows, pageSize, countsOnPage, 'openers');
    // Grouped mode — pair-never-split paginator.
    let buf: DisplayRow[] = [];
    let filled = 0;
    for (let i = 0; i < rows.length; i++) {
        const row = rows[i];
        const isPair = row.pairAnchorId != null;
        const nextIsPartner = isPair && i + 1 < rows.length && rows[i + 1].pairAnchorId === row.pairAnchorId && !row.isReceiver;
        const wouldExceed = filled >= pageSize;
        const wouldSplitPair = nextIsPartner && filled + 1 > pageSize;
        if ((wouldExceed && !follows(row)) || wouldSplitPair) {
            result.push(buf);
            buf = [];
            filled = 0;
        }
        buf.push(row);
        if (countsOnPage(row)) filled++;
    }
    if (buf.length > 0) result.push(buf);
    if (result.length === 0) result.push([]);
    return result;
}

/** Determine which row of a pair is the giver (rendered above receiver). */
function isGiver(tx: TXReadItem): boolean {
    // TRANSFER: qty<0 = giver. FX_CONVERSION / DEPOSIT-WITHDRAWAL: cash<0 = giver.
    const q = Number(tx.quantity);
    if (Number.isFinite(q) && q !== 0) return q < 0;
    const c = tx.cash ? Number(tx.cash.amount) : 0;
    return c < 0;
}

/** Partner lookup: id → tx, from the main rows and the partner rows fetched for context. */
export function partnerLookupOf(mainRows: TXReadItem[], partnerRows: TXReadItem[]): Map<number, TXReadItem> {
    const m = new Map<number, TXReadItem>();
    for (const r of mainRows) m.set(r.id, r);
    for (const r of partnerRows) m.set(r.id, r);
    return m;
}

/**
 * Build display rows.
 *
 * **Grouped mode** (no filter + no sort, `grouped`): always
 * pair-adjacent semantics — for each main row with a partner, emit
 * giver+receiver in order; missing partners surface as ghost rows. This
 * is the "browse" experience: linked TX stay glued together.
 *
 * **Flat mode** (any filter or sort active, `!grouped`): each
 * `mainRows` entry becomes an independent row. Ghost partners are not
 * synthesized — if the partner doesn't match the active filters the
 * server didn't return it, so it stays out (consistent with the rest of
 * the table). The ⬆/⬇ arrow is still rendered when the row has a
 * partner, so direction is recognizable even out of context — the
 * tooltip resolves any ambiguity at distance.
 */
export function buildDisplayRows(mainRows: TXReadItem[], partnerLookup: ReadonlyMap<number, TXReadItem>, grouped: boolean): DisplayRow[] {
    if (!grouped) {
        // Bug7-fix: build flat rows with sortIndex that keeps paired rows
        // adjacent (giver then receiver) while maintaining date-desc order.
        const mainIdSet = new Set(mainRows.map((r) => r.id));
        const processed = new Set<number>();
        const out: DisplayRow[] = [];
        let idx = 0;

        for (const r of mainRows) {
            if (processed.has(r.id)) continue;
            const hasPartner = r.related_transaction_id != null;
            const partnerId = r.related_transaction_id;
            const partnerInMain = partnerId != null && mainIdSet.has(partnerId) && !processed.has(partnerId);

            if (hasPartner && partnerInMain) {
                // Paired: emit giver then receiver with consecutive sortIndex
                const partner = mainRows.find((p) => p.id === partnerId)!;
                const rIsGiverFlag = isGiver(r);
                const giver = rIsGiverFlag ? r : partner;
                const receiver = rIsGiverFlag ? partner : r;
                out.push({
                    tx: giver,
                    isGhost: false,
                    isReceiver: false,
                    pairAnchorId: giver.related_transaction_id ?? null,
                    sortIndex: idx,
                });
                out.push({
                    tx: receiver,
                    isGhost: false,
                    isReceiver: true,
                    pairAnchorId: receiver.related_transaction_id ?? null,
                    sortIndex: idx + 0.5,
                });
                processed.add(giver.id);
                processed.add(receiver.id);
                idx += 1;
            } else {
                out.push({
                    tx: r,
                    isGhost: false,
                    isReceiver: hasPartner ? !isGiver(r) : false,
                    pairAnchorId: hasPartner ? (partnerId ?? null) : null,
                    sortIndex: idx,
                });
                processed.add(r.id);
                idx += 1;
            }
        }
        // Sort by sortIndex to ensure paired adjacency
        out.sort((a, b) => a.sortIndex - b.sortIndex);
        return out;
    }

    // Grouped mode — original always-pair-adjacent algorithm.
    const mainIds = new Set(mainRows.map((r) => r.id));
    const rendered = new Set<number>();
    const out: DisplayRow[] = [];
    let gIdx = 0;

    for (const r of mainRows) {
        if (rendered.has(r.id)) continue;
        const partnerId = r.related_transaction_id ?? null;
        if (partnerId == null || !partnerLookup.has(partnerId)) {
            // Stand-alone row.
            out.push({tx: r, isGhost: false, isReceiver: false, pairAnchorId: null, sortIndex: gIdx++});
            rendered.add(r.id);
            continue;
        }
        const partner = partnerLookup.get(partnerId)!;
        const partnerIsGhost = !mainIds.has(partner.id);

        // Determine giver / receiver order.
        const rIsGiver = isGiver(r);
        const partnerIsGiverFlag = isGiver(partner);
        // If both report the same role (data quirk) prefer the one with neg qty
        // as giver; fallback: keep `r` as giver.
        const giver: TXReadItem = rIsGiver || !partnerIsGiverFlag ? r : partner;
        const receiver: TXReadItem = giver.id === r.id ? partner : r;
        const giverIsGhost = !mainIds.has(giver.id);
        const receiverIsGhost = !mainIds.has(receiver.id);

        out.push({tx: giver, isGhost: giverIsGhost, isReceiver: false, pairAnchorId: giver.id, sortIndex: gIdx});
        out.push({tx: receiver, isGhost: receiverIsGhost, isReceiver: true, pairAnchorId: giver.id, sortIndex: gIdx + 0.5});
        gIdx += 1;
        rendered.add(giver.id);
        rendered.add(receiver.id);

        // Mark partner ghost-id as rendered too (defensive — ghost rows are
        // never in mainRows so they wouldn't be revisited anyway).
        if (partnerIsGhost) rendered.add(partner.id);
    }
    return out;
}
