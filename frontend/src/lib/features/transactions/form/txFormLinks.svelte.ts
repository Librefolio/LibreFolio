/**
 * The links of the form's row (project 66, issue #25): the linked charges of a parent, the parent of a charge, the
 * pickers, the questions asked before a change breaks a link, and what the form hands the Bulk about them. The draft
 * stays the modal's: a change of it goes through the `apply` callback the modal passes.
 */
import {untrack} from 'svelte';
import {zodiosApi} from '$lib/api';
import {notify} from '$lib/stores/app/notify.svelte';
import {getAssetInfo} from '$lib/stores/reference/assetStore';
import {getBrokerInfo} from '$lib/stores/reference/brokerStore';
import type {TxChange} from '../links/TxChangeBlock.svelte';
import {TX_TYPES, getTypeRule, type PairFormLayout, type TransactionTypeCode, type TypeRule} from '../transactionTypeStore';
import type {TXReadItem} from '../types';
import {brokenSavedLinks, bulkRowOf, chargeFromPicked, chargeRowsMissingAmount, chargesFromRows, chargesKey, linkedCharges, roleBreak, type BulkSavedGroup, type ChargeDraft, type HandedNewParent, type LinkContext, type RoleBreak, type RoleBreakParent} from './txCharges';
import type {FormMode} from './txFormDraft';
import {createLinkViews, type LinkViewContext} from './txFormLinkViews';
import type {FormDraft, ParentGroup, PendingChange, PendingRoleBreak, RoleBreakView, SavedLinksView} from './txFormTypes';

type Translate = LinkViewContext['translate'];

/** What the links read of the modal: its state and props, each read when it is needed, and the two ways back. */
export interface TxFormLinksDeps {
    mode: () => FormMode;
    draft: () => FormDraft;
    mainRow: () => TXReadItem | null;
    rule: () => TypeRule;
    pairLayout: () => PairFormLayout | null;
    isReadonly: () => boolean;
    commitOnSave: () => boolean;
    allowChargeEdits: () => boolean;
    translate: () => Translate;
    locale: () => string | null | undefined;
    /** The host's own rows a picker may offer (the modal's `bulkCandidates` prop). */
    bulkCandidates: () => ((mode: 'charges' | 'parent', probe: {broker_id: number; asset_id: number | null; type: string}) => {rows: TXReadItem[]; exclude: number[]} | null) | undefined;
    /** The host's say on the group of a saved parent (the modal's `bulkSavedGroup` prop). */
    bulkSavedGroup: () => ((parentId: number) => BulkSavedGroup | null) | undefined;
    onDeletePreview: (tempIds: string[]) => void;
    /** Apply a change that is not the user's: the unsaved-changes baseline follows, unless the user already changed something. */
    keepingBaseline: (change: () => void) => void;
}

export function createTxFormLinks(deps: TxFormLinksDeps) {
    const mode = $derived(deps.mode());
    const draft = $derived(deps.draft());
    const mainRow = $derived(deps.mainRow());
    const rule = $derived(deps.rule());
    const pairLayout = $derived(deps.pairLayout());
    const t: Translate = (key, options) => deps.translate()(key, options);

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
    /** 66 PARENT-PICK: a row of the Bulk the parent picker offers: a new one has its key, its name and its group. */
    type BulkPickedRow = TXReadItem & {_bulkKey?: string; _rowRef?: string; _bulkHanded?: HandedNewParent};
    const NO_GROUP: ParentGroup = {parentId: null, state: 'none', rows: []};
    /** 66 DLG-3: the other charges of a SAVED parent (`GET ?parent_ids`), for the windows that draw the group (DLG-4, DLG-5).
     *  Two slots, each its own read beside the parent's (`ids`), so either may fail alone: the parent the row arrives with,
     *  read at opening, and the one picked here, read at the pick and valid only while it is the one picked. Read only in
     *  the Bulk's form of a new row (`groupReads`), the only one whose windows draw the group. */
    let savedGroup = $state.raw<ParentGroup>(NO_GROUP);
    let pickedGroup = $state.raw<ParentGroup>(NO_GROUP);
    let savedGroupRequest = 0;
    let pickedGroupRequest = 0;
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
    let pendingChange = $state.raw<PendingChange | null>(null);
    /** 66 TL-16: the saved charges beside this new charge under its new parent that «Unlink» took out of the group; the Bulk
     *  unlinks them (`_sibling_unlink`) before the group moves together. */
    let siblingUnlink = $state.raw<number[]>([]);
    /** Raised when a change is refused: the selects hold their own value, so they are drawn again on the draft's. */
    let revertSeq = $state(0);
    /** 66 TL-15: a change of type that would take this new row out of its role in a link, waiting for the answer. Nothing
     *  of it reaches the draft before «Unlink» or «Delete». DLG-4: only the change is kept; what the window draws (the
     *  group, «After», why «Delete…» is missing) is derived from the form's data as it is now (`roleBreakView`). */
    let pendingRoleBreak = $state.raw<PendingRoleBreak | null>(null);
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
        untrack(() => deps.onDeletePreview(going));
    });
    /** 66 TL-15b: the row's broker, asset and date when «Unlink» set its charges free (the parent's window), before the
     *  new type could drop the asset; the Bulk gives them to the new charges freed when no row of its own was edited. */
    let breakBefore = $state.raw<{broker_id: number; asset_id: number | null; date: string} | null>(null);
    /** The linked charges: editable only in the form the Bulk hosts (it saves them, lot F7); read-only elsewhere. */
    let chargesEditable = $derived(!deps.isReadonly() && !deps.commitOnSave() && deps.allowChargeEdits());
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
    /** This row's name in the Bulk («row 2»); `null` for a row that has none (a row of «Add row»). */
    let selfRowRef = $derived((mainRow as unknown as {_rowRef?: string} | null)?._rowRef || null);
    const viewContext: LinkViewContext = {
        translate: t,
        get locale() {
            return deps.locale();
        },
        get draft() {
            return draft;
        },
        get mainRow() {
            return mainRow;
        },
        get selfRowRef() {
            return selfRowRef;
        },
        get parentRow() {
            return parentRow;
        },
        get parentPending() {
            return parentPending;
        },
        get pickedNewParent() {
            return pickedNewParent;
        },
        get newParent() {
            return newParent;
        },
        get parentGroup() {
            return parentGroup;
        },
        bulkSavedGroup: (parentId) => deps.bulkSavedGroup()?.(parentId) ?? null,
        get charges() {
            return charges;
        },
    };
    const views = createLinkViews(viewContext);

    /** 66 DLG-4: what the role-break window draws, from the form's data as it is now — the group read for a saved parent
     *  (DLG-3) may land while the window is open. The window's own data only draws: the buttons and what they send are
     *  `found` and `deleteLabel`, as before. */
    let roleBreakView = $derived<RoleBreakView | null>(pendingRoleBreak ? views.buildRoleBreakView(pendingRoleBreak) : null);
    /** 66 DLG-5: what «Unlink a saved transaction?» draws, from the form's data as it is now (a saved parent's group may
     *  land while it is open). Three shapes, by what stays behind (`affected`, exactly what «Confirm» takes out):
     *    - `parent`: this row is a new parent; its saved charges stay behind, its new ones follow;
     *    - `charge`: this new charge leaves its saved parent, which stays with its other charges;
     *    - `sibling`: this new charge's saved sisters stay behind; the new parent, this row and the new sisters follow.
     *  «After» is one line, for «Unlink»: who leaves and who follows, or this row leaving alone. */
    let savedLinksView = $derived<SavedLinksView | null>(pendingChange ? views.buildSavedLinksView(pendingChange) : null);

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
                deps.keepingBaseline(() => {
                    charges = chargesFromRows(rows.filter((charge) => charge.parent_transaction_id === id));
                    chargesLoad = 'ready';
                });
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
        return draft.asset_id != null ? getAssetInfo(draft.asset_id)?.display_name || `#${draft.asset_id}` : t('transactions.picker.noAsset');
    }

    /** F4: «Link an existing charge…» — the unlinked charges of this broker with this asset, not already in the section. */
    async function openChargesPicker() {
        try {
            const rows = (await zodiosApi.query_transactions_api_v1_transactions_get({queries: {without_parent: true, broker_id: draft.broker_id}} as never)) as TXReadItem[];
            const inSection = new Set(charges.map((charge) => charge.id));
            const sectionKeys = new Set(charges.map((charge) => charge.key));
            // 66 TL-2: inside the Bulk its own rows join, read on its state: a row in both sources is the Bulk's, a row the
            // Bulk marked «del» or linked elsewhere is dropped.
            const host = deps.bulkCandidates()?.('charges', {broker_id: draft.broker_id, asset_id: draft.asset_id ?? null, type: draft.type}) ?? null;
            const hostIds = new Set((host?.rows ?? []).map((row) => row.id));
            const dropped = new Set(host?.exclude ?? []);
            const merged = [...(rows ?? []).filter((row) => !dropped.has(row.id) && !hostIds.has(row.id)), ...(host?.rows ?? [])];
            pickerRows = merged.filter((row) => sameAsset(row) && !inSection.has(row.id) && !sectionKeys.has((row as TXReadItem & {_bulkKey?: string})._bulkKey ?? ''));
            pickerMode = 'charges';
        } catch {
            notify({name: 'tx.form.charges.candidates.failed', detail: {brokerId: draft.broker_id}, toast: {variant: 'error', message: t('transactions.form.candidatesFailed')}});
        }
    }

    /** F4: «Link to a transaction…» — the parents of this broker with this asset that are no leg of a pair (rule 8). */
    async function openParentPicker() {
        const types = TX_TYPES.filter((type) => getTypeRule(type).chargeRole === 'parent');
        try {
            const rows = (await zodiosApi.query_transactions_api_v1_transactions_get({queries: {broker_id: draft.broker_id, types}} as never)) as TXReadItem[];
            // 66 PARENT-PICK: inside the Bulk its own rows join, read on its state, as in the charges picker (TL-2): a row
            // in both sources is the Bulk's, a row the Bulk marked «del», paired or changed is dropped, its new parents come.
            const host = deps.bulkCandidates()?.('parent', {broker_id: draft.broker_id, asset_id: draft.asset_id ?? null, type: draft.type}) ?? null;
            const hostIds = new Set((host?.rows ?? []).map((row) => row.id));
            const dropped = new Set(host?.exclude ?? []);
            const merged = [...(rows ?? []).filter((row) => !dropped.has(row.id) && !hostIds.has(row.id)), ...(host?.rows ?? [])];
            pickerRows = merged.filter((row) => sameAsset(row) && row.related_transaction_id == null);
            pickerMode = 'parent';
        } catch {
            notify({name: 'tx.form.parent.candidates.failed', detail: {brokerId: draft.broker_id}, toast: {variant: 'error', message: t('transactions.form.candidatesFailed')}});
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
                deleteLabel = row.type === change.deleteType ? t('transactions.form.roleBreak.deleteOneRow', {values: {type: row.type, ref: newParent.ref}}) : t('transactions.form.roleBreak.deleteOne', {values: {type: row.type}});
            }
        } else if (found.canDelete) {
            deleteLabel = found.charges.length === 1 ? t('transactions.form.roleBreak.deleteOne', {values: {type: found.charges[0].type}}) : t('transactions.form.roleBreak.deleteMany', {values: {n: found.charges.length}});
        }
        pendingRoleBreak = {apply: change.apply, reason: change.reason, change: change.change, found, deleteLabel};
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

    return {
        get charges() {
            return charges;
        },
        set charges(next: ChargeDraft[]) {
            charges = next;
        },
        get chargesLoad() {
            return chargesLoad;
        },
        get chargesEditable() {
            return chargesEditable;
        },
        get chargesMissing() {
            return chargesMissing;
        },
        get showCharges() {
            return showCharges;
        },
        get showParent() {
            return showParent;
        },
        get hasSavedParent() {
            return hasSavedParent;
        },
        get parentRow() {
            return parentRow;
        },
        get parentLoad() {
            return parentLoad;
        },
        get parentUnlinked() {
            return parentUnlinked;
        },
        get parentPending() {
            return parentPending;
        },
        get parentGroup() {
            return parentGroup;
        },
        get newParent() {
            return newParent;
        },
        get pickedKey() {
            return pickedKey;
        },
        get pickedKeys() {
            return pickedKeys;
        },
        get pickedGroupSync() {
            return pickedGroupSync;
        },
        get pickerMode() {
            return pickerMode;
        },
        get pickerRows() {
            return pickerRows;
        },
        get pendingChange() {
            return pendingChange;
        },
        get savedLinksView() {
            return savedLinksView;
        },
        get pendingRoleBreak() {
            return pendingRoleBreak;
        },
        get roleBreakView() {
            return roleBreakView;
        },
        get selfRowRef() {
            return selfRowRef;
        },
        get revertSeq() {
            return revertSeq;
        },
        /** The part of the unsaved-changes baseline the links hold. */
        baselinePart(): string {
            return chargesKey(charges) + (parentUnlinked ? '|parent-unlinked' : '') + (parentDelete ? '|parent-delete' : '') + (parentPending ? `|parent-link:${pickedKey ?? parentPending.id}` : '') + (siblingUnlink.length > 0 ? `|sibling-unlink:${siblingUnlink.join(',')}` : '');
        },
        /** The links of the row the form opens on. */
        load(row: TXReadItem | null) {
            startChargesLoad(row);
            startParentLoad(row);
        },
        /** «Unlink» on «Linked to». */
        unlinkParent() {
            parentUnlinked = true;
        },
        closePicker() {
            pickerMode = null;
        },
        assetLabel,
        openChargesPicker,
        openParentPicker,
        dropPick,
        handlePicked,
        changeContext,
        confirmChange,
        cancelChange,
        linkChoices,
        typeRoleBreak,
        openRoleBreak,
        confirmRoleBreak,
        deleteRoleBreak,
        cancelRoleBreak,
    };
}
