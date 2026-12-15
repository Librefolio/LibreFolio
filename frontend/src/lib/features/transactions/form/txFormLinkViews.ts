/**
 * What the two link windows of the form draw (project 66, DLG-4 and DLG-5), built from the form's data as it is when
 * they are called. Nothing here keeps state: `txFormLinks.svelte.ts` owns it.
 */
import {txRowRef} from '../chargeLinkRules';
import {roleBreakTree, savedLinksTree, type GroupRowSource} from '../links/txGroupRows';
import {buildSignedCash} from '../txPayloadHelpers';
import {getTypeRule, type TransactionTypeCode} from '../transactionTypeStore';
import {transactionTypeName} from '../transactionTypeName';
import type {TXReadItem} from '../types';
import {linkedCharges, mergeSavedGroup, type BulkSavedGroup, type ChargeDraft, type HandedNewParent} from './txCharges';
import type {FormDraft, ParentGroup, PendingChange, PendingRoleBreak, RoleBreakAfter, RoleBreakView, SavedLinksView} from './txFormTypes';

/** The form's data the two windows read; each field is read when a view is built. */
export interface LinkViewContext {
    translate: (key: string, options?: {values?: Record<string, string | number>}) => string;
    locale: string | null | undefined;
    draft: FormDraft;
    mainRow: TXReadItem | null;
    /** This row's name in the Bulk («row 2»); `null` for a row that has none. */
    selfRowRef: string | null;
    parentRow: TXReadItem | null;
    parentPending: TXReadItem | null;
    pickedNewParent: HandedNewParent | null;
    newParent: HandedNewParent | null;
    parentGroup: ParentGroup;
    bulkSavedGroup: (parentId: number) => BulkSavedGroup | null;
    charges: ChargeDraft[];
}

/** A draft as a row of «The group»: drafts hold magnitudes, so it is signed as the ledger, by its type's rule (no
 *  amount, no cash). Only id, type and amount are read. */
function draftTx(id: number | null, type: string, cash: {code: string; amount: string} | null | undefined): TXReadItem {
    const signed = cash && cash.amount.trim() !== '' ? buildSignedCash(cash, getTypeRule(type as TransactionTypeCode).cashSign) : null;
    return {id: id ?? 0, type, cash: signed, parent_transaction_id: null} as unknown as TXReadItem;
}

const capFirst = (text: string) => text.charAt(0).toLocaleUpperCase() + text.slice(1);

export function createLinkViews(ctx: LinkViewContext) {
    const t = ctx.translate;

    /** A row inside a sentence: article and type, then `#id` (saved) or «(row 2)» (new, named). */
    function groupRowName(tx: TXReadItem, ref: string | null): string {
        return t('transactions.links.rowName', {values: {type: tx.type || 'other', form: tx.id > 0 ? 'saved' : ref ? 'new' : 'none', ref: tx.id > 0 ? `#${tx.id}` : (ref ?? '')}});
    }

    /** This row inside a sentence: «row 2», or «this row» when it has no name. */
    function selfNameText(): string {
        return t('transactions.links.selfName', {values: {named: ctx.selfRowRef ? 'yes' : 'no', ref: ctx.selfRowRef ?? ''}});
    }

    /** This row in «The group», with its type of before (the change is not applied yet). */
    function selfSource(): GroupRowSource {
        return {tx: draftTx(null, ctx.draft.type, ctx.draft.cash), ref: ctx.selfRowRef ?? txRowRef(null, null, t)};
    }

    function buildRoleBreakView(pending: PendingRoleBreak): RoleBreakView {
        const {found} = pending;
        const typeName = (type: string) => transactionTypeName(t, type);
        const named = ctx.selfRowRef ? 'yes' : 'no';
        const selfName = selfNameText();
        const self = selfSource();
        const unlinkLabel = t('transactions.form.charges.unlink');
        const after: RoleBreakAfter[] = [];
        if (found.case === 'charge') {
            const group = roleBreakParentGroup();
            const parentName = groupRowName(group.parent.tx, group.parent.ref);
            const values = {parent: parentName, ptype: group.parent.tx.type || 'other', row: selfName, n: group.others.length};
            const unlinkKey = group.others.length > 0 ? 'chargeUnlinkSisters' : group.saved ? 'chargeUnlinkSaved' : 'chargeUnlink';
            after.push({action: 'unlink', label: unlinkLabel, text: t(`transactions.form.roleBreak.after.${unlinkKey}`, {values})});
            if (pending.deleteLabel) after.push({action: 'delete', label: pending.deleteLabel, text: t('transactions.form.roleBreak.after.chargeDelete', {values})});
            const why = pending.deleteLabel ? null : t(group.saved ? 'transactions.form.roleBreak.why.parentSaved' : 'transactions.form.roleBreak.why.parentHasCharges', {values});
            const message = pending.reason === 'no-asset' ? t('transactions.form.roleBreak.noAssetMessage', {values: {type: typeName(group.parent.tx.type), row: selfName}}) : t('transactions.form.roleBreak.chargeMessage', {values: {type: typeName(pending.change.to ?? ''), row: selfName}});
            return {message, rows: roleBreakTree({case: 'charge', parent: group.parent, self, others: group.others}), after, why: why && capFirst(why), loadFailed: group.failed};
        }
        const others: GroupRowSource[] = found.charges.map((charge) => ({tx: draftTx(charge.id, charge.type, charge.cash), ref: charge.id !== null ? `#${charge.id}` : charge.ref || txRowRef(null, null, t), rowKey: charge.key}));
        const n = found.charges.length;
        after.push({action: 'unlink', label: unlinkLabel, text: t('transactions.form.roleBreak.after.parentUnlink', {values: {n}})});
        if (pending.deleteLabel) after.push({action: 'delete', label: pending.deleteLabel, text: t('transactions.form.roleBreak.after.parentDelete', {values: {n}})});
        const saved = found.charges.filter((charge) => charge.id !== null).length;
        const why = pending.deleteLabel ? null : saved > 0 ? t('transactions.form.roleBreak.why.chargeSaved', {values: {n: saved}}) : t('transactions.form.roleBreak.why.chargePicked');
        const message = t('transactions.form.roleBreak.parentMessage', {values: {type: typeName(pending.change.to ?? ''), named, ref: ctx.selfRowRef ?? ''}});
        return {message, rows: roleBreakTree({case: 'parent', self, others}), after, why: why && capFirst(why), loadFailed: false};
    }

    /** The parent of this charge as the window draws it, with its other charges: a new parent of the Bulk hands its group
     *  (DLG-3); a saved one (passed or picked) has the group read from the server (`parentGroup`; none while it loads or
     *  when the read failed) joined with the host's say (`bulkSavedGroup`: the Bulk shows what will be saved — its
     *  charges «del» or unlinked go, the new ones linked to it come, its drafts' values show). DLG-5 draws it too. */
    function roleBreakParentGroup(): {parent: GroupRowSource; others: GroupRowSource[]; saved: boolean; failed: boolean} {
        // 66 PARENT-PICK: a new row of the Bulk picked here hands its group too.
        const handed = ctx.parentPending ? ctx.pickedNewParent : ctx.newParent;
        if (handed !== null) {
            const others = (handed.charges ?? []).map((charge) => ({tx: charge.row, ref: charge.ref, rowKey: charge.key}));
            return {parent: {tx: handed.row, ref: handed.ref, rowKey: handed.key}, others, saved: false, failed: false};
        }
        const shown = ctx.parentPending ?? ctx.parentRow;
        const id = ctx.parentPending?.id ?? ctx.mainRow?.parent_transaction_id ?? 0;
        const bulk = ctx.bulkSavedGroup(id);
        const tx = bulk?.parent ?? (shown?.id === id ? shown : ({id, type: '', cash: null, parent_transaction_id: null} as unknown as TXReadItem));
        const others = mergeSavedGroup(ctx.parentGroup.state === 'ready' ? ctx.parentGroup.rows : [], bulk).map((charge) => ({tx: charge.row, ref: charge.ref, rowKey: charge.key}));
        return {parent: {tx, ref: `#${id}`}, others, saved: true, failed: ctx.parentGroup.state === 'error'};
    }

    function buildSavedLinksView(pending: PendingChange): SavedLinksView {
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
        const rowsOf = (sources: Source[]) => ({rows: new Intl.ListFormat(ctx.locale ?? 'en', {type: 'conjunction'}).format(sources.map(nameOf)), n: sources.length, ptype: sources[0]?.tx.type || 'other'});
        const leaveText = (sources: Source[]) => t('transactions.form.savedLinks.after.leave', {values: {...rowsOf(sources), old, hasOld}});
        const followText = (sources: Source[]) => (sources.length > 0 ? capFirst(t('transactions.form.savedLinks.after.follow', {values: {...rowsOf(sources), new: fresh, hasNew}})) : null);
        if (pending.parent) {
            const group = roleBreakParentGroup();
            const parent: Source = {...group.parent, affected: true};
            const selfLeaves = t('transactions.form.savedLinks.after.selfLeaves', {values: {...rowsOf([group.parent, ...group.others]), row: selfName, new: fresh, hasNew}});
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
        const others: Source[] = linkedCharges(ctx.charges).map((charge) => ({tx: draftTx(charge.id, charge.type, charge.cash), ref: charge.id !== null ? `#${charge.id}` : charge.ref || txRowRef(null, null, t), rowKey: charge.key, affected: leaving.has(charge.key)}));
        const stay = others.filter((charge) => charge.affected);
        return {shape: 'parent', rows: savedLinksTree({self, others}), leave: leaveText(stay), follow: followText(others.filter((charge) => !charge.affected)), selfLeaves: null, loadFailed: false};
    }

    return {buildRoleBreakView, buildSavedLinksView};
}
