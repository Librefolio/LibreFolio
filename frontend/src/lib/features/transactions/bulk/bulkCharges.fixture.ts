/**
 * bulkCharges.fixture.ts — the shared fixtures of the tests of the Bulk's linked charges (the barrel `bulkCharges.ts` and
 * its four modules): a store of saved rows, operations built from them, and the accessors that read each function
 * through the barrel's namespace (1.5, FS-E2: moved out of `bulkCharges.test.ts` unchanged).
 */
import {expect, vi} from 'vitest';
import type {TXReadItem} from '../types';
import type {DraftFields, PendingOp} from './txBulkTypes';
import {type ChargeDraft} from '../form/txCharges';
import {magnitudeForRule} from '../txPayloadHelpers';
import {adoptCharges, chargeParentFields, parentNeedsRef} from './bulkCharges';
import * as bulkChargesModule from './bulkCharges';

export function row(id: number, type: string, extra: Partial<TXReadItem> = {}): TXReadItem {
    return {
        id,
        broker_id: 77,
        asset_id: 101,
        type,
        date: '2026-10-01',
        quantity: type === 'BUY' ? '2.000000' : '0',
        cash: {code: 'EUR', amount: '-10.000000'},
        related_transaction_id: null,
        partner_broker_id: null,
        parent_transaction_id: null,
        charges_count: 0,
        tags: [],
        description: `saved ${type} ${id}`,
        cost_basis_override: null,
        asset_event_id: null,
        ...extra,
    };
}

/** A saved BUY with two charges, a FEE and a TAX. */
export const BUY_A = row(501, 'BUY', {charges_count: 2});

export const FEE_A = row(502, 'FEE', {parent_transaction_id: 501, cash: {code: 'EUR', amount: '-1.500000'}, description: 'fee A'});

export const TAX_A = row(503, 'TAX', {parent_transaction_id: 501, cash: {code: 'EUR', amount: '-0.250000'}, description: 'tax A'});

/** Another saved BUY with one FEE. */
export const BUY_B = row(511, 'BUY', {date: '2026-10-05', charges_count: 1});

export const FEE_B = row(512, 'FEE', {parent_transaction_id: 511, date: '2026-10-05', cash: {code: 'EUR', amount: '-2.000000'}, description: 'fee B'});

/** A saved FEE that belongs to no parent. */
export const FEE_FREE = row(520, 'FEE', {cash: {code: 'EUR', amount: '-3.000000'}, description: 'fee free'});

/** A saved TRANSFER pair: never touched by the charges. */
export const PAIR_FROM = row(530, 'TRANSFER', {related_transaction_id: 531, cash: null, quantity: '-1.000000'});

export const PAIR_TO = row(531, 'TRANSFER', {related_transaction_id: 530, cash: null, quantity: '1.000000', broker_id: 88});

const STORE = new Map<number, TXReadItem>([BUY_A, FEE_A, TAX_A, BUY_B, FEE_B, FEE_FREE, PAIR_FROM, PAIR_TO].map((r) => [r.id, r]));

export const get = (id: number): TXReadItem | undefined => STORE.get(id);

/** The fields of a saved row as the editor holds them: amounts as magnitudes (`fieldsFromTx`). */
export function fieldsOf(r: TXReadItem): DraftFields {
    return {
        broker_id: r.broker_id,
        asset_id: r.asset_id ?? null,
        type: r.type as DraftFields['type'],
        date: r.date,
        quantity: magnitudeForRule(r.quantity, 'free'),
        cash: r.cash ? {code: r.cash.code, amount: magnitudeForRule(r.cash.amount, 'negative')} : null,
        tags: [...(r.tags ?? [])],
        description: r.description ?? '',
        asset_event_id: null,
        cost_basis_override: null,
        cost_basis_mode: null,
    };
}

type OpExtra = {tempId?: string; markedDelete?: boolean; chargeOf?: string; parentUnlink?: boolean; parentLinkId?: number; followsParent?: boolean; pairedWith?: string; link_uuid?: string | null};

/** The edit operation of a saved row; its `tempId` is `t-<id>` unless given. */
export function editOp(r: TXReadItem, extra: OpExtra = {}): PendingOp {
    return {op: 'edit', txId: r.id, markedDelete: false, tempId: `t-${r.id}`, createdSeq: r.id, fields: fieldsOf(r), ...extra};
}

/** A create operation. */
export function createOp(tempId: string, fields: DraftFields, extra: Omit<OpExtra, 'markedDelete' | 'tempId'> = {}): PendingOp {
    return {op: 'create', tempId, createdSeq: 0, fields, ...extra};
}

/** A new BUY typed in the Bulk. */
export function newBuyFields(): DraftFields {
    return {...fieldsOf(BUY_A), date: '2026-10-20', description: 'new buy'};
}

/** A new FEE draft as the form adds it (`newCharge`), with an amount and a note typed. */
export function newDraft(key: string, type: 'FEE' | 'TAX', amount: string, description: string): ChargeDraft {
    return {key, id: null, type, cash: {amount, code: 'EUR'}, description, original: null, state: 'linked'};
}

export function byTxId(ops: readonly PendingOp[], txId: number): PendingOp {
    const found = ops.filter((op) => op.op === 'edit' && op.txId === txId);
    if (found.length !== 1) throw new Error(`expected one operation for #${txId}, found ${found.length}`);
    return found[0];
}

export function byTempId(ops: readonly PendingOp[], tempId: string): PendingOp {
    const found = ops.filter((op) => op.tempId === tempId);
    if (found.length !== 1) throw new Error(`expected one operation ${tempId}, found ${found.length}`);
    return found[0];
}

export function draftByKey(drafts: readonly ChargeDraft[], key: string): ChargeDraft {
    const found = drafts.filter((draft) => draft.key === key);
    if (found.length !== 1) throw new Error(`expected one draft ${key}, found ${found.length}: ${drafts.map((d) => d.key).join(', ')}`);
    return found[0];
}

/** The dependencies `applyChargeDrafts` takes from the editor: two spies, which return operations WITHOUT `chargeOf` and
 *  `followsParent` (setting them is the module's job, whatever the editor hands back), and the store (`get`, required
 *  since 66 C22c: `unlinkCharge` reads the saved parent). */
export function makeDeps() {
    const editOpFromTx = vi.fn((id: number): PendingOp | null => {
        const r = get(id);
        return r ? editOp(r, {tempId: `fresh-${id}`}) : null;
    });
    const newChargeOp = vi.fn((draft: ChargeDraft, parent: PendingOp): PendingOp => createOp(`made-${draft.key}`, {...parent.fields, type: draft.type, cash: draft.cash ? {...draft.cash} : null, description: draft.description, quantity: '0', tags: []}));
    return {editOpFromTx, newChargeOp, get};
}

/** A deep copy, to prove an input was not mutated. */
export const snapshot = <T>(value: T): T => structuredClone(value);

type Item = Record<string, unknown>;

export type Payload = {creates: Item[]; updates: Item[]; deletes: number[]};

/**
 * A payload of the operations, reduced to what the charges decide: a create per create op (`ref` when
 * `parentNeedsRef`, plus `chargeParentFields`), a delete per marked saved row, an update per saved row whose note
 * changed or whose parent fields are not null. `_op` names the operation an item came from, for the invariants.
 */
export function payloadOf(ops: readonly PendingOp[]): Payload {
    const payload: Payload = {creates: [], updates: [], deletes: []};
    for (const op of ops) {
        const link = chargeParentFields(op, [...ops], get) ?? {};
        if (op.op === 'create') {
            payload.creates.push({_op: op.tempId, type: op.fields.type, ...(parentNeedsRef(op, [...ops]) ? {ref: op.tempId} : {}), ...link});
            continue;
        }
        if (op.markedDelete) {
            payload.deletes.push(op.txId);
            continue;
        }
        const saved = get(op.txId);
        const note = saved && (saved.description ?? '') !== op.fields.description ? {description: op.fields.description} : {};
        const update = {id: op.txId, ...note, ...link};
        if (Object.keys(update).length > 1) payload.updates.push(update);
    }
    return payload;
}

/** Every broken invariant of a payload, by name; `[]` when it holds them all. */
export function invariantViolations(payload: Payload, ops: readonly PendingOp[]): string[] {
    const out: string[] = [];
    // 1. every id once across updates and deletes
    const ids = [...payload.updates.map((u) => u.id as number), ...payload.deletes];
    const dup = ids.filter((id, i) => ids.indexOf(id) !== i);
    if (dup.length > 0) out.push(`1 ids twice: ${[...new Set(dup)].join(', ')}`);
    // 2. a deleted parent: each of its saved charges in the Bulk is deleted or unlinked
    for (const deletedId of payload.deletes) {
        const parentOp = ops.find((op) => op.op === 'edit' && op.txId === deletedId);
        const charges = ops.filter((op) => op.op === 'edit' && (get(op.txId)?.parent_transaction_id === deletedId || (parentOp && op.chargeOf === parentOp.tempId)));
        for (const charge of charges) {
            if (charge.op !== 'edit') continue;
            const unlinked = payload.updates.some((u) => u.id === charge.txId && u.parent_transaction_id === 0);
            if (!payload.deletes.includes(charge.txId) && !unlinked) out.push(`2 charge #${charge.txId} of deleted #${deletedId} kept linked`);
        }
    }
    // 3. every parent_ref names a ref of the same batch
    const refs = new Set(payload.creates.map((c) => c.ref).filter((r): r is string => typeof r === 'string'));
    for (const item of [...payload.creates, ...payload.updates]) {
        if (item.parent_ref !== undefined && !refs.has(item.parent_ref as string)) out.push(`3 parent_ref ${String(item.parent_ref)} names no ref`);
        if (item.parent_ref !== undefined && item.parent_transaction_id !== undefined) out.push(`3 both parent_ref and parent_transaction_id on one item`);
    }
    // 4. no charge kept twice: one item per operation, one operation per saved row
    const sources = payload.creates.map((c) => c._op);
    if (new Set(sources).size !== sources.length) out.push('4 one create twice');
    const txIds = ops.filter((op) => op.op === 'edit').map((op) => (op.op === 'edit' ? op.txId : 0));
    if (new Set(txIds).size !== txIds.length) out.push('4 one saved row held by two operations');
    // 5. every chargeOf names an operation present
    for (const op of ops) if (op.chargeOf !== undefined && !ops.some((o) => o.tempId === op.chargeOf)) out.push(`5 dangling chargeOf ${op.chargeOf}`);
    return out;
}

type FoldBulkCharges = (top: readonly PendingOp[], ops: readonly PendingOp[], expanded: ReadonlySet<string>) => PendingOp[];

type RowAnchor = (op: PendingOp, ops: readonly PendingOp[], expanded: ReadonlySet<string>) => string;

/** `foldBulkCharges`, or a failure naming it while `bulkCharges.ts` does not export it yet. */
export function foldBulkCharges(top: readonly PendingOp[], ops: readonly PendingOp[], expanded: ReadonlySet<string>): PendingOp[] {
    const fn = (bulkChargesModule as unknown as {foldBulkCharges?: FoldBulkCharges}).foldBulkCharges;
    expect(fn, 'bulkCharges exports foldBulkCharges').toBeTypeOf('function');
    return fn!(top, ops, expanded);
}

/** `rowAnchor`, or a failure naming it while `bulkCharges.ts` does not export it yet. */
export function rowAnchor(op: PendingOp, ops: readonly PendingOp[], expanded: ReadonlySet<string>): string {
    const fn = (bulkChargesModule as unknown as {rowAnchor?: RowAnchor}).rowAnchor;
    expect(fn, 'bulkCharges exports rowAnchor').toBeTypeOf('function');
    return fn!(op, ops, expanded);
}

export const tempIds = (ops: readonly PendingOp[]): string[] => ops.map((op) => op.tempId);

/**
 * The shapes pinned here (the implementer follows them):
 *
 *   linkedChargesOf(parent, ops): PendingOp[]
 *       the operations with `chargeOf` = parent.tempId for which `isUnderParent` holds, not `markedDelete`, without
 *       `parentUnlink`; new ones included; in the order of `ops`.
 *
 *   planBulkDelete(ops, selectedTempIds, unread): BulkDeletePlan
 *       unread(op) → 'loading' | 'failed' | null, asked only of a saved row about to go «del»;
 *       BulkDeletePlan = {
 *           toggles: {tempId: string; deleted: boolean}[];  // saved selected rows that flip («del» ↔ restored)
 *           removals: string[];                              // new selected rows, which leave the Bulk
 *           needsChoice: string[];                           // parents going «del» that have linked charges
 *           waiting: string[];                               // parents going «del» whose read is in flight
 *           skipped: string[];                               // parents going «del» whose read failed
 *           counts: {keep: number; all: number};
 *       }
 *       Every decision is taken on the state before any of them. A waiting or skipped parent is in no toggle.
 *       counts, as the page's panel counts its intent (66 F6): `keep` = the linked charges of the parents in
 *       needsChoice (they survive «Keep»); `all` = every row «Delete all» deletes or removes: those parents, their
 *       linked charges, and the other selected rows going «del» or leaving. A restore counts in neither.
 *
 *   applyDeleteChoice(ops, plan, choice, get): PendingOp[]
 *       `get` is the store's read (`txStoreGet`): a saved charge linked here to a parent that is not its saved one
 *       (`linkNew`) is told apart by its saved `parent_transaction_id`. `choice` is ignored when needsChoice is empty.
 *       - toggles and removals applied;
 *       - «keep»: each parent «del»; its saved linked charges `parentUnlink` + `byParentChoice`; its new ones on their
 *         own (no `chargeOf`, no `followsParent`) with the broker, asset and date they followed; a `linkNew` one only
 *         loses `chargeOf` (it never had this parent saved: nothing to send);
 *       - «all»: each parent «del»; its saved linked charges `markedDelete` + `byParentChoice` (a `linkNew` too); its
 *         new ones leave the Bulk;
 *       - a parent restored: its charges marked `byParentChoice` get back as they were (no `markedDelete`, no
 *         `parentUnlink`, no `byParentChoice`); a charge unlinked by hand stays unlinked.
 *
 * RED until `bulkCharges.ts` exports them and `PendingOp` gains `byParentChoice?: true`.
 */
export type Unread = 'loading' | 'failed' | null;

type BulkDeletePlan = {
    toggles: {tempId: string; deleted: boolean}[];
    removals: string[];
    needsChoice: string[];
    waiting: string[];
    skipped: string[];
    counts: {keep: number; all: number};
};

type LinkedChargesOf = (parent: PendingOp, ops: readonly PendingOp[]) => PendingOp[];

type PlanBulkDelete = (ops: readonly PendingOp[], selectedTempIds: readonly string[], unread: (op: PendingOp) => Unread) => BulkDeletePlan;

type ApplyDeleteChoice = (ops: readonly PendingOp[], plan: BulkDeletePlan, choice: 'keep' | 'all', get: (id: number) => TXReadItem | undefined) => PendingOp[];

export function c2<T>(name: string): T {
    const fn = (bulkChargesModule as unknown as Record<string, unknown>)[name];
    expect(fn, `bulkCharges exports ${name}`).toBeTypeOf('function');
    return fn as T;
}

export const linkedChargesOf: LinkedChargesOf = (parent, ops) => c2<LinkedChargesOf>('linkedChargesOf')(parent, ops);

export const planBulkDelete: PlanBulkDelete = (ops, selected, unread) => c2<PlanBulkDelete>('planBulkDelete')(ops, selected, unread);

export const applyDeleteChoice: ApplyDeleteChoice = (ops, plan, choice, g) => c2<ApplyDeleteChoice>('applyDeleteChoice')(ops, plan, choice, g);

export const allRead = (): Unread => null;

export type WithChoice = PendingOp & {byParentChoice?: true};

/**
 * The shape pinned here (the implementer follows it):
 *
 *   bulkLinkSelection(rows, ops, get, opts): BulkLinkSelection
 *       rows: the selected operations (top-level rows, in selection order); ops: every operation of the Bulk; get: the
 *       store's read; opts: `LinkOptions` of `chargeLinkRules.ts` ({roleOf, canEdit}).
 *       BulkLinkSelection =
 *           | {kind: 'hidden'}
 *           | {kind: 'disabled'; reason: LinkReason | 'deleted'; params: …}   // params: the implementer's (§20.6, §22.1)
 *           | {kind: 'ok'; parent: PendingOp; charges: PendingOp[]};
 *       It reuses `linkSelection` on mirror rows: a negative synthetic id for a create; a mirror's
 *       `parent_transaction_id` is its parent in the Bulk (`chargeOf`, unless `parentUnlink`), or `parentLinkId`, or its
 *       saved one unless `parentUnlink`. Order of the outcomes: every `hidden` of `linkSelection` first (§22.2); then
 *       `deleted` (a «del» row in the selection); then the reasons of `linkSelection`.
 *
 * RED until `bulkCharges.ts` exports `bulkLinkSelection`: read through the namespace, so only these cases fail.
 */
export type BulkLinkSelection = {kind: 'hidden'} | {kind: 'disabled'; reason: string; params?: unknown} | {kind: 'ok'; parent: PendingOp; charges: PendingOp[]};

export type LinkOpts = {roleOf: (type: string) => 'charge' | 'parent' | null; canEdit: (brokerId: number) => boolean};

type BulkLinkSelectionFn = (rows: readonly PendingOp[], ops: readonly PendingOp[], g: (id: number) => TXReadItem | undefined, opts: LinkOpts) => BulkLinkSelection;

const ROLES: Record<string, 'charge' | 'parent' | null> = {BUY: 'parent', SELL: 'parent', DEPOSIT: 'parent', WITHDRAWAL: 'parent', FEE: 'charge', TAX: 'charge', TRANSFER: null, ADJUSTMENT: null};

export const LINK_OPTS: LinkOpts = {roleOf: (type) => ROLES[type] ?? null, canEdit: () => true};

export const bulkLinkSelection: BulkLinkSelectionFn = (rows, ops, g, opts) => c2<BulkLinkSelectionFn>('bulkLinkSelection')(rows, ops, g, opts);

/** A new charge typed on its own in the Bulk (not born in a parent's form: no `followsParent`). */
export function newFeeFields(extra: Partial<DraftFields> = {}): DraftFields {
    return {...fieldsOf(FEE_FREE), description: 'new fee', ...extra};
}

/** `ok`, with the parent and the charges named by tempId. */
export function expectOk(result: BulkLinkSelection, parent: string, charges: string[]): void {
    expect(result.kind, JSON.stringify(result)).toBe('ok');
    if (result.kind !== 'ok') return;
    expect(result.parent.tempId).toBe(parent);
    expect(tempIds(result.charges)).toEqual(charges);
}

/** `disabled`, with this reason. */
export function expectOff(result: BulkLinkSelection, reason: string): void {
    expect({kind: result.kind, reason: result.kind === 'disabled' ? result.reason : undefined}, JSON.stringify(result)).toEqual({kind: 'disabled', reason});
}

/**
 * TL-3 (FEE consultant): cloning a parent that still has linked charges copies them too, linked to the parent's copy.
 * TL-10 (the developer, 25/11: «non lasciamola collegata alla madre e non ricreiamo la madre») reverses TL-3's other
 * half: the copy of a charge cloned without its parent is born FREE — no `parentLinkId`, no `chargeOf` — and the parent
 * is not cloned. The pure half lives in `bulkCharges.ts`:
 *
 *   - `PendingOp.clonedFields`  a charge copy brought by «Clona» with or under its parent holds the values it was born
 *                               with; `isUntouchedClone` = a create whose fields still equal them (`sameDraftFields`:
 *                               decimals exactly, `'10' == '10.00'`; tags by value).
 *   - `cloneChargeLink`         (TL-3) gone with TL-10, and `CloneLink` with it: a charge's copy has no link to decide.
 *                               Pinned by its absence from the module (read through the namespace, so this file
 *                               compiles before and after the function leaves).
 *   - `cloneChargesUnder`       the copies of the charges still linked under a parent, owned by the parent's copy.
 *   - `wireClonedRows`          the page's clone intent: a cloned charge whose parent is cloned too goes under the
 *                               parent's clone; one cloned without it comes out as it went in (TL-10: free); the charges
 *                               read added as copies under their parent's clone.
 *   - `withoutRows`             a parent's copy trashed takes its untouched charge copies with it; a touched one stays,
 *                               free.
 *   - `unlinkCharge`, `linkInBulk`, the «unlink» branch of `applyChargeDrafts`: `clonedFields` goes with the link.
 *
 * RED until `bulkCharges.ts` exports the new functions (read through the namespace, `c2`, so only their cases fail) and
 * the existing ones drop or honour `clonedFields`. `clonedFields` is read through a local cast (`WithClone`) until
 * `PendingOp` declares it.
 */
export type WithClone = PendingOp & {clonedFields?: DraftFields};

type SameDraftFields = (a: DraftFields, b: DraftFields) => boolean;

type IsUntouchedClone = (op: PendingOp) => boolean;

type CloneChargesUnder = (parent: PendingOp, parentCopyTempId: string, ops: readonly PendingOp[], makeCopy: (charge: PendingOp) => PendingOp) => PendingOp[];

type WireClonedRows = (sources: readonly TXReadItem[], clones: readonly PendingOp[], readCharges: readonly TXReadItem[] | null, makeCreate: (tx: TXReadItem) => PendingOp) => {ops: PendingOp[]; expanded: string[]};

type WithoutRowsFn = (ops: readonly PendingOp[], ids: Iterable<string>) => PendingOp[];

type UnlinkChargeFn = (op: PendingOp, ops: readonly PendingOp[], g: (id: number) => TXReadItem | undefined) => PendingOp;

type LinkInBulkFn = (ops: readonly PendingOp[], parent: PendingOp, charges: readonly PendingOp[]) => PendingOp[];

export const sameDraftFields: SameDraftFields = (a, b) => c2<SameDraftFields>('sameDraftFields')(a, b);

export const isUntouchedClone: IsUntouchedClone = (op) => c2<IsUntouchedClone>('isUntouchedClone')(op);

export const cloneChargesUnder: CloneChargesUnder = (parent, copyId, ops, makeCopy) => c2<CloneChargesUnder>('cloneChargesUnder')(parent, copyId, ops, makeCopy);

export const wireClonedRows: WireClonedRows = (sources, clones, read, makeCreate) => c2<WireClonedRows>('wireClonedRows')(sources, clones, read, makeCreate);

export const tl3WithoutRows: WithoutRowsFn = (ops, ids) => c2<WithoutRowsFn>('withoutRows')(ops, ids);

export const tl3UnlinkCharge: UnlinkChargeFn = (op, ops, g) => c2<UnlinkChargeFn>('unlinkCharge')(op, ops, g);

export const tl3LinkInBulk: LinkInBulkFn = (ops, parent, charges) => c2<LinkInBulkFn>('linkInBulk')(ops, parent, charges);

/** A saved BUY whose FEE and TAX sit on days of their own (rule 4: a charge's date is free), so «keeps its own date»
 *  cannot be told apart from «took the parent's». */
export const BUY_D = row(601, 'BUY', {date: '2026-10-01', charges_count: 2, description: 'buy D'});

export const FEE_D = row(602, 'FEE', {parent_transaction_id: 601, date: '2026-10-03', cash: {code: 'EUR', amount: '-1.500000'}, description: 'fee D'});

export const TAX_D = row(603, 'TAX', {parent_transaction_id: 601, date: '2026-10-04', cash: {code: 'EUR', amount: '-0.250000'}, description: 'tax D'});

/** The copy of a saved row as the editor makes it: a create with the row's fields. */
export function copyOf(tempId: string, r: TXReadItem, extra: Omit<OpExtra, 'markedDelete' | 'tempId'> & {clonedFields?: DraftFields} = {}): WithClone {
    return {...createOp(tempId, fieldsOf(r)), ...extra} as WithClone;
}

/** A charge copy brought by «Clona» under the parent copy `chargeOf`, born untouched. */
export function broughtCopy(tempId: string, r: TXReadItem, chargeOf: string): WithClone {
    const fields = fieldsOf(r);
    return {...createOp(tempId, fields, {chargeOf}), clonedFields: structuredClone(fields)} as WithClone;
}

/**
 * TL-2: inside the Bulk, «Link an existing charge…» of a parent's form reads the candidates on the Bulk's current state,
 * not only on the database. The pure half:
 *
 *   bulkChargeCandidates(parent, probe, ops, get, opts, typeOf?): {candidates: PendingOp[]; excluded: number[]}
 *       parent: the parent's operation, or null when its form creates it (a synthetic probe create stands in).
 *       probe:  the form's current broker, asset and type (`BulkChargeProbe`): they decide, not the parent's fields.
 *       Every charge-type operation (FEE/TAX through `typeOf`) other than the parent and not already owned by it (in the
 *       section): the «Link» rule (`bulkLinkSelection` on the probe parent and that operation) ok → a candidate; otherwise
 *       a saved one's txId goes to `excluded` (the form drops it from the DB rows).
 *
 * And the pick is the selection's «Link»: a saved charge picked in a parent's form comes out of `applyChargeDrafts` as
 * `linkInBulk` makes it (`byParentChoice` and `clonedFields` dropped as well).
 *
 * RED until `bulkCharges.ts` exports `bulkChargeCandidates` (read through the namespace, `c2`, so only these cases fail)
 * and `applyChargeDrafts`' saved «linked» branch drops `byParentChoice`.
 */
type BulkChargeProbe = {broker_id: number; asset_id: number | null; type: string};

type BulkChargeCandidatesFn = (parent: PendingOp | null, probe: BulkChargeProbe, ops: readonly PendingOp[], g: (id: number) => TXReadItem | undefined, opts: LinkOpts, typeOf?: (op: PendingOp) => string) => {candidates: PendingOp[]; excluded: number[]};

export const bulkChargeCandidates: BulkChargeCandidatesFn = (parent, probe, ops, g, opts, typeOf) => c2<BulkChargeCandidatesFn>('bulkChargeCandidates')(parent, probe, ops, g, opts, typeOf);

/** The probe of a parent's form left as the parent is: its broker, asset and type. */
export const probeOf = (op: PendingOp): BulkChargeProbe => ({broker_id: op.fields.broker_id, asset_id: op.fields.asset_id ?? null, type: op.fields.type});

/** The probe of a BUY form on BUY_A / BUY_B's broker and asset. */
export const PROBE_BUY: BulkChargeProbe = {broker_id: 77, asset_id: 101, type: 'BUY'};

export const sortedIds = (ids: readonly number[]): number[] => [...ids].sort((a, b) => a - b);

/** BUY_A with its FEE and TAX adopted (`chargeOf: 't-501'`), plus BUY_B with none of its own in the Bulk. */
export function twoParents(): PendingOp[] {
    return [...adoptCharges([editOp(BUY_A), editOp(FEE_A), editOp(TAX_A)], get), editOp(BUY_B)];
}

/**
 * TL-3b (developer's rule): in the Bulk a group is a parent row and the linked charges under it. When every row of the
 * group is new (op `create`), a broker or an asset changed in the form of ANY of its rows is written on all of them;
 * a group holding a saved row keeps today's behaviour (no sync: the Bulk flags the charge that differs).
 *
 *   - `newGroupOf(ops, tempId)`  the rows of the group of `tempId` (its parent first, then the charges still linked under
 *                                it) when every one is new; else `null`. Not counted: a charge «scollega»
 *                                (`parentUnlink`) and a saved charge marked «del». A pair leg is never a parent.
 *   - `syncNewGroup(ops, tempId, before, opts)`  after the row `tempId` changed in its form, the broker and the asset
 *                                that changed against `before` (its effective values before; «after» read through
 *                                `opts.effective`) are written on every row of its all-new group. Only the changed field
 *                                propagates (a divergent group is not straightened); an asset only when non-null and the
 *                                parent's type allows one, and only onto members whose type allows one. The date never.
 *                                Unchanged rows keep their reference; nothing changes outside an all-new group.
 *   - `isUntouchedClone`         leaves broker and asset out: a clone copy that only followed a sync is still untouched.
 *
 * The operations are given in the state the Bulk holds them right after the form's patch: the edited row already
 * carries its new values, `before` is passed apart. RED until `bulkCharges.ts` exports `newGroupOf` and `syncNewGroup`
 * (read through the namespace, `c2`, so only these cases fail) and `isUntouchedClone` drops broker and asset.
 */
type BrokerAsset = {broker_id: number; asset_id: number | null};

type SyncOpts = {effective: (op: PendingOp) => DraftFields; assetAllowed: (type: string) => boolean};

type NewGroupOfFn = (ops: readonly PendingOp[], tempId: string) => PendingOp[] | null;

type SyncNewGroupFn = (ops: readonly PendingOp[], tempId: string, before: BrokerAsset, opts: SyncOpts) => PendingOp[];

export const newGroupOf: NewGroupOfFn = (ops, tempId) => c2<NewGroupOfFn>('newGroupOf')(ops, tempId);

export const syncNewGroup: SyncNewGroupFn = (ops, tempId, before, opts) => c2<SyncNewGroupFn>('syncNewGroup')(ops, tempId, before, opts);

/** The broker and the asset of BUY_D's family (`row()`), and the ones a form moves them to. */
export const OLD: BrokerAsset = {broker_id: 77, asset_id: 101};

export const NEW_BROKER = 88;

export const NEW_ASSET = 202;

/** The types whose rule forbids an asset (`getTypeRule(type).assetField === 'forbidden'`), as the Bulk reads them. */
const ASSET_FORBIDDEN = new Set(['DEPOSIT', 'WITHDRAWAL']);

const assetAllowed = (type: string): boolean => !ASSET_FORBIDDEN.has(type);

/** A local copy of the Bulk's `followedFields`: a create born in its parent's form shows the parent's broker, asset and
 *  date until it is opened on its own. */
function effectiveIn(ops: readonly PendingOp[]): (op: PendingOp) => DraftFields {
    return (op) => {
        if (op.op !== 'create' || !op.followsParent || op.chargeOf === undefined) return op.fields;
        const owner = ops.find((other) => other.tempId === op.chargeOf);
        if (!owner) return op.fields;
        return {...op.fields, broker_id: owner.fields.broker_id, asset_id: owner.fields.asset_id, date: owner.fields.date};
    };
}

export function syncOpts(ops: readonly PendingOp[], allowed: (type: string) => boolean = assetAllowed): SyncOpts {
    return {effective: effectiveIn(ops), assetAllowed: allowed};
}

/** An all-new group: a new BUY and two new charges under it, each charge on a day of its own; plus a new free FEE outside
 *  any group, on the same broker and asset. */
export function newGroup(): PendingOp[] {
    return [createOp('n-buy', fieldsOf(BUY_D)), createOp('n-fee', fieldsOf(FEE_D), {chargeOf: 'n-buy'}), createOp('n-tax', fieldsOf(TAX_D), {chargeOf: 'n-buy'}), createOp('n-free', {...fieldsOf(FEE_FREE), description: 'outside'})];
}

/** The operations as the Bulk holds them right after the form of `tempId` was applied: that row with these fields. */
export function patched(ops: readonly PendingOp[], tempId: string, change: Partial<DraftFields>): PendingOp[] {
    return ops.map((op) => (op.tempId === tempId ? ({...op, fields: {...op.fields, ...change}} as PendingOp) : op));
}

export const brokerAsset = (op: PendingOp): BrokerAsset => ({broker_id: op.fields.broker_id, asset_id: op.fields.asset_id ?? null});

/**
 * TL-4 (lane 66, the developer's P-2 = C): every charge sitting under its parent has its own checkbox, and the Bulk's
 * selection bar gets «Scollega». Its pure half (signatures fixed by the lane):
 *
 *   unlinkableCharges(rows, ops): PendingOp[]
 *       the ticked rows «Scollega» takes — charges still linked under their parent (`isUnderParent`, no `parentUnlink`),
 *       one marked «del» too; in the order of `rows`. A parent ticked is not a charge; a charge already «scollega»,
 *       a free charge, a charge under a leg of a pair are not taken.
 *   unlinkSelectedCharges(ops, tempIds, get): PendingOp[]
 *       «Scollega» on the selection: each of `tempIds` that is such a charge is unlinked as the form does
 *       (`unlinkCharge`: a saved parent → `parentUnlink`; a link made only in this Bulk → dropped; a `followsParent`
 *       create → a row of its own with the parent's broker, asset and date); a «del» one is no longer «del» (the step
 *       Del → Scollega of the 16/11 diagram). Every other operation comes out as the same reference.
 *
 * And two existing functions, signatures unchanged:
 *   planBulkDelete (P-19, the developer: «sì, ovviamente deve restare del»): a ticked parent going «del» together with
 *       a ticked charge of it already «del» leaves that charge «del» (today the toggle restores it). A «del» charge
 *       ticked alone still toggles back.
 *   bulkLinkSelection: a charge under a NEW parent (a create) is linked to it — new parent + its charge → hidden (as for
 *       a saved parent); another parent + that charge → off, `linked`.
 *
 * RED until `bulkCharges.ts` exports the two functions (read through the namespace, `c2`, so only their cases fail) and
 * the two rules above hold. The cases marked «guard» pin today's behaviour and must stay green.
 */
type UnlinkableChargesFn = (rows: readonly PendingOp[], ops: readonly PendingOp[]) => PendingOp[];

type UnlinkSelectedChargesFn = (ops: readonly PendingOp[], tempIds: readonly string[], g: (id: number) => TXReadItem | undefined) => PendingOp[];

export const unlinkableCharges: UnlinkableChargesFn = (rows, ops) => c2<UnlinkableChargesFn>('unlinkableCharges')(rows, ops);

export const unlinkSelectedCharges: UnlinkSelectedChargesFn = (ops, ids, g) => c2<UnlinkSelectedChargesFn>('unlinkSelectedCharges')(ops, ids, g);

/** `markedDelete` of an operation, which only an edit carries (`undefined` for a create). */
export const deletedOf = (op: PendingOp): boolean | undefined => (op.op === 'edit' ? op.markedDelete : undefined);

/** A new FEE whose own broker, asset and date differ from BUY_A's, so that taking the parent's shows. */
export const TL4_NEW_FEE_FIELDS: DraftFields = {...newBuyFields(), broker_id: 99, asset_id: 202, date: '2026-11-11', type: 'FEE' as DraftFields['type'], quantity: '0', cash: {code: 'EUR', amount: '1.000000'}, description: 'TL-4 new fee'};

/**
 * Inside the Bulk, «Link to a transaction…» of a charge's form reads the candidates on the Bulk's current state, not only
 * on the database. The pure half:
 *
 *   bulkParentCandidates(charge, probe, ops, get, opts, typeOf?): {candidates: PendingOp[]; excluded: number[]}
 *       charge: the operation the form edits, or null while the form creates it.
 *       probe:  the form's current broker, asset and type (the charge as typed). The probe charge is built from these
 *               values only and is FREE: no `chargeOf`, `parentLinkId`, `parentUnlink` inherited from `charge`.
 *       Every op with a parent role (by `typeOf`), other than `charge`, not a hidden half of a pair: judged with
 *       `bulkLinkSelection([op, probeCharge])` — ok with `parent === op` → offered; otherwise a saved one is excluded
 *       (its txId: the form drops it from the database's rows), a new one is just not offered.
 *
 * RED until `bulkCharges.ts` exports `bulkParentCandidates`: read through the namespace (`c2`), so only these cases fail.
 * Each case first proves its premise with the existing `bulkLinkSelection` (green today), so its fixture is checked
 * before the missing export stops it.
 */
type BulkParentCandidatesFn = (charge: PendingOp | null, probe: BulkChargeProbe, ops: readonly PendingOp[], g: (id: number) => TXReadItem | undefined, opts: LinkOpts, typeOf?: (op: PendingOp) => string) => {candidates: PendingOp[]; excluded: number[]};

type BulkLinkSelectionTyped = (rows: readonly PendingOp[], ops: readonly PendingOp[], g: (id: number) => TXReadItem | undefined, opts: LinkOpts, typeOf?: (op: PendingOp) => string) => BulkLinkSelection;

export const bulkParentCandidates: BulkParentCandidatesFn = (charge, probe, ops, g, opts, typeOf) => c2<BulkParentCandidatesFn>('bulkParentCandidates')(charge, probe, ops, g, opts, typeOf);

const bulkLinkSelectionTyped: BulkLinkSelectionTyped = (rows, ops, g, opts, typeOf) => c2<BulkLinkSelectionTyped>('bulkLinkSelection')(rows, ops, g, opts, typeOf);

/** The probe of a FEE form on BUY_A / BUY_B's broker and asset. */
export const PROBE_FEE: BulkChargeProbe = {broker_id: 77, asset_id: 101, type: 'FEE'};

/** The probe charge as the rule must see it: a free create with the probe's values (premises only). */
function freeProbeCharge(probe: BulkChargeProbe = PROBE_FEE): PendingOp {
    return createOp('~premise-probe-charge', newFeeFields({broker_id: probe.broker_id, asset_id: probe.asset_id, type: probe.type as DraftFields['type']}));
}

/** The «Link» rule on one candidate parent and the free probe charge, the way the picker must judge it (premise). */
export function premise(op: PendingOp, ops: readonly PendingOp[], g: (id: number) => TXReadItem | undefined = get, typeOf?: (op: PendingOp) => string): BulkLinkSelection {
    const probe = freeProbeCharge();
    return bulkLinkSelectionTyped([op, probe], [...ops, probe], g, LINK_OPTS, typeOf);
}
