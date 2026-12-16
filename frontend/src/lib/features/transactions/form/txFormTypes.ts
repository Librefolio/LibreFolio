/**
 * The types of TransactionFormModal's state, shared by the modal and its section components
 * (features/transactions/form/). Cut from TransactionFormModal.svelte (FE8a).
 */
import type {TransactionTypeCode} from '$lib/features/transactions/transactionTypeStore';
import type {TxChange} from '../links/TxChangeBlock.svelte';
import type {GroupRow} from '../links/txGroupRows';
import type {TXReadItem} from '../types';
import type {RoleBreak} from './txCharges';
import type {WacMissingPair} from '../wac/missingPairDays';

/** One issue of POST /transactions/validate, as the form reads it. */
export interface ValidationIssue {
    operation: 'create' | 'update' | 'delete';
    index: number;
    ref_id?: number | null;
    error: string;
    code?: string | null;
    params?: Record<string, any> | null;
    field?: string | null;
    /** Pydantic loc path (e.g. "body.creates.0.broker_id"). */
    loc?: string;
}

/** The form's editable row: the "From" side when the type is paired. */
export interface FormDraft {
    broker_id: number;
    asset_id: number | null;
    type: TransactionTypeCode;
    date: string;
    quantity: string;
    cash: {code: string; amount: string} | null;
    tags: string[];
    description: string;
    asset_event_id: number | null;
    cost_basis_override: {code: string; amount: string} | null;
    link_uuid: string | null;
}

/** Dual-form "To" side state — only used when pairLayout !== null. */
export interface DualDraftTo {
    /** For transfer_asset / transfer_cash: the "To" broker. */
    broker_id: number;
    /** For fx: the "To" cash (different currency). */
    cash: {code: string; amount: string} | null;
    /** Destination date, which may differ from the source date. */
    date: string;
    /** Quantity for the "To" side (transfer_asset: receiver qty). */
    quantity?: string;
    /** Cost basis override for the receiver (transfer_asset only). */
    cost_basis_override?: {code: string; amount: string} | null;
}

/** The weighted average cost the WAC preview shows: from the BulkModal, or from the form's own validation. */
export interface TxFormWacResult {
    wac: {code: string; amount: string} | null;
    qualifying_txs: Array<Record<string, any>>;
    missing_pairs: WacMissingPair[];
}

/** 66 DLG-3: the other charges of a saved parent, as far as their read has gone. */
export type ParentGroup = {parentId: number | null; state: 'none' | 'loading' | 'ready' | 'error'; rows: TXReadItem[]};

/** 66 TL-12: a change of broker or asset waiting for the confirmation, with the saved transactions it would unlink. */
export type PendingChange = {apply: () => void; chargeKeys: string[]; parent: boolean; siblings: number[]; change: TxChange; from: string | null; to: string | null};

/** 66 TL-15: a change of type (or an asset) that would take a new row out of its role in a link. */
export type PendingRoleBreak = {apply: () => void; reason: 'type' | 'no-asset'; change: TxChange; found: RoleBreak; deleteLabel: string | null};

export type RoleBreakAfter = {action: 'unlink' | 'delete'; label: string; text: string};
export type RoleBreakView = {message: string; rows: GroupRow[]; after: RoleBreakAfter[]; why: string | null; loadFailed: boolean};
export type SavedLinksView = {shape: 'parent' | 'charge' | 'sibling'; rows: GroupRow[]; leave: string | null; follow: string | null; selfLeaves: string | null; loadFailed: boolean};
