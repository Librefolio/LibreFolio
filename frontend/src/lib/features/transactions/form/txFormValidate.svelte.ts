/**
 * txFormValidate.svelte.ts — the transaction form's validation and save (1.5, FS-E7, moved out of `TransactionFormModal`
 * unchanged): the scheduler that asks the server about the draft (debounced, on demand, idle; inside the Bulk with the
 * Bulk's other rows), the effects that wake it, the payloads of a row and of a pair, «Validate now» and the first field
 * to fix, «Save» (or «Apply», handing the row back to the Bulk), and the market rates a missing WAC conversion needs.
 *
 * The form's state is read and written through `form`; the scheduler is the same object the form's template reads.
 */
import type {WacMissingPair} from '$lib/features/transactions/wac/missingPairDays';
import {tick} from 'svelte';
import {type TransactionTypeCode, type PairFormLayout, getTypeRule} from '$lib/features/transactions/transactionTypeStore';
import {createValidateScheduler} from '$lib/features/transactions/useValidateScheduler.svelte';
import {commitTransactions, validateTransactions} from '$lib/features/transactions/txCommitApi';
import {generateUUID} from '$lib/utils/core/uuid';
import {pairSlug} from '$lib/utils/sync/syncRange';
import {dualCreatesOf, dualUpdatesOf, txFieldsOf} from './txFormDraft';
import {computeTxFormChecks} from '$lib/features/transactions/form/txFormChecks';
import {deduplicateIssues} from '$lib/features/transactions/form/txFormFields';
import {buildCreatePayload, buildUpdateDiff, upgradeAutoToDetail, type TxFields, type TxOriginal} from '$lib/features/transactions/txPayloadHelpers';
import type {TXReadItem} from '../types';
import type {DualDraftTo, FormDraft, TxFormWacResult, ValidationIssue} from './txFormTypes';
import {chargesKey} from './txCharges';
import type {TypeRule} from '$lib/features/transactions/transactionTypeStore';
import type {createTxFormLinks} from './txFormLinks.svelte';

/** What the validation and the save read and write of the form. */
export interface TxFormValidateContext {
    readonly open: boolean;
    readonly mode: 'create' | 'edit' | 'view';
    readonly isReadonly: boolean;
    readonly isFormComplete: boolean;
    readonly hasLocalErrors: boolean;
    readonly pairLayout: PairFormLayout | null;
    readonly getBulkContext: (() => {creates: Record<string, unknown>[]; updates: Record<string, unknown>[]; deletes: number[]}) | undefined;
    readonly draft: FormDraft;
    readonly effectiveDualTo: DualDraftTo;
    readonly links: ReturnType<typeof createTxFormLinks>;
    readonly mainRow: TXReadItem | null;
    readonly rule: TypeRule;
    readonly partnerRow: TXReadItem | null;
    readonly formChecks: ReturnType<typeof computeTxFormChecks>;
    readonly dualValidationError: string | null;
    readonly preFloorPending: boolean;
    readonly commitOnSave: boolean;
    readonly formBodyEl: HTMLDivElement | undefined;
    readonly costBasisMode: 'auto' | 'manual';
    readonly onPushDraft: ((payload: Record<string, unknown>) => void) | undefined;
    readonly onClose: () => void;
    readonly onCommitted: ((resp: {transaction_id?: number | null}) => void) | undefined;
    /** The type rules' version, read live: a draft re-validates when they arrive. */
    readonly typesVersion: number;
    /** The translator, read live. */
    readonly translate: (key: string, options?: Record<string, unknown>) => string;
    lastDraftKey: string;
    issues: ValidationIssue[];
    lastValidatedDraftKey: string;
    issuesDismissed: boolean;
    formWacResult: TxFormWacResult | null;
    wacCurrencyHint: string | null;
    commitFailed: boolean;
    checksArmed: boolean;
    committing: boolean;
    formError: string | null;
    lastCommitDraftKey: string;
    lastCommitAt: number;
    fxSyncPairs: string[];
    fxSyncDateStart: string;
    fxSyncDateEnd: string;
    showFxSyncModal: boolean;
}

export function createTxFormValidate(form: TxFormValidateContext) {
    const tr = (key: string, options?: Record<string, unknown>): string => form.translate(key, options);

    const COMMIT_ANTI_BOUNCE_MS = 10000;

    // =========================================================================
    // Validate scheduler — debounced/manual/idle, always enabled (1 row).
    // =========================================================================

    const scheduler = createValidateScheduler({
        // Auto-fire only when the form is fully complete (both sides for paired) and holds
        // no error of its own (V-37). The manual dispatch ignores `enabled`: «Validate now»
        // checks `hasLocalErrors` itself, in `validateNow`.
        enabled: () => !form.isReadonly && form.isFormComplete && !form.hasLocalErrors,
        draftKey: () => form.lastDraftKey,
        validateFn: async () => {
            if (form.isReadonly) return {issuesCount: 0};

            // Build my payload
            const myPayload: Record<string, unknown> = form.pairLayout ? (form.mode === 'edit' ? {updates: collectDualUpdates()} : {creates: collectDualCreates()}) : form.mode === 'edit' ? {updates: [collectUpdate()]} : {creates: [collectCreate()]};

            // Context-aware: merge bulk context if available
            let payload: Record<string, unknown>;
            let myOperation: 'create' | 'update' = form.mode === 'edit' ? 'update' : 'create';
            // Where my rows sit in the list sent: after the batch's, at the end. The answer names rows by position.
            let myFirst = 0;
            const myCount = (myPayload[`${myOperation}s`] as unknown[]).length;
            const isMyRow = (i: {operation?: unknown; index?: unknown}) => i.operation === myOperation && typeof i.index === 'number' && i.index >= myFirst && i.index < myFirst + myCount;
            if (form.getBulkContext) {
                const ctx = form.getBulkContext();
                const mergedCreates = [...(ctx.creates || []), ...((myPayload.creates as Record<string, unknown>[]) || [])];
                const mergedUpdates = [...(ctx.updates || []), ...((myPayload.updates as Record<string, unknown>[]) || [])];
                payload = {};
                if (mergedCreates.length > 0) payload.creates = mergedCreates;
                if (mergedUpdates.length > 0) payload.updates = mergedUpdates;
                if (ctx.deletes?.length > 0) payload.deletes = ctx.deletes;
                myFirst = (myOperation === 'create' ? mergedCreates : mergedUpdates).length - myCount;
            } else {
                payload = myPayload;
            }

            upgradeAutoToDetail(payload);
            const sentKey = form.lastDraftKey;
            const result = await validateTransactions(payload, {fallback: tr('transactions.form.saveFailed')});
            // Superseded response: the draft moved on while the server was
            // thinking, so this verdict is about a state that no longer exists.
            // The change that moved the key already armed a newer run.
            if (form.lastDraftKey !== sentKey) return {issuesCount: form.issues.length};

            if (result.networkError) {
                form.issues = [{operation: myOperation, index: 0, error: result.networkError}];
            } else {
                // Filter: show only issues for my rows (or global with index=-1)
                const allIssues = result.issues as unknown as ValidationIssue[];
                const mine = form.getBulkContext ? allIssues.filter((i) => isMyRow(i) || i.index === -1) : allIssues;
                // W42: deduplicate issues by code (both halves produce the same error)
                form.issues = form.pairLayout ? deduplicateIssues(mine) : mine;
            }
            form.lastValidatedDraftKey = sentKey;
            form.issuesDismissed = false;

            // Phase D: extract wac_results from validate response
            if (form.costBasisMode === 'auto') {
                const rawResp = result.rawResponse as Record<string, unknown> | null;
                const rawWacResults = (rawResp?.wac_results as Array<Record<string, unknown>> | null | undefined) ?? null;
                if (rawWacResults && rawWacResults.length > 0) {
                    // The backend answers only for rows with a cost_basis_mode: of a pair, the receiving one.
                    const myWr = rawWacResults.find(isMyRow) ?? null;
                    if (myWr) {
                        form.formWacResult = {
                            wac: (myWr.wac as {code: string; amount: string} | null) ?? null,
                            qualifying_txs: (myWr.wac_qualifying_txs as Array<Record<string, any>>) ?? [],
                            missing_pairs: (myWr.wac_missing_pairs as WacMissingPair[]) ?? [],
                        };
                        // Sync currency hint from backend response (first calc or when null)
                        if (!form.wacCurrencyHint && form.formWacResult.wac?.code) {
                            form.wacCurrencyHint = form.formWacResult.wac.code;
                        }
                    } else {
                        form.formWacResult = null;
                    }
                } else {
                    form.formWacResult = null;
                }
            }

            return {issuesCount: form.issues.length};
        },
    });

    // Trigger 'change' on every meaningful draft mutation.
    $effect(() => {
        if (!form.open || form.isReadonly) return;
        const key = JSON.stringify(form.draft) + JSON.stringify(form.effectiveDualTo) + (form.wacCurrencyHint ?? '') + `:${form.typesVersion}` + chargesKey(form.links.charges);
        if (key === form.lastDraftKey) return;
        form.lastDraftKey = key;
        form.commitFailed = false;
        scheduler.trigger('change');
    });
    // V-37: when the form's own errors clear, ask the scheduler again. The change that cleared them can reach it
    // while they still stand — the quantity input and the date picker report their validity after the draft
    // moves — and the scheduler drops a change it is not enabled for. Either order ends in one debounced run.
    let hadLocalErrors = false;
    $effect(() => {
        const blocked = form.hasLocalErrors;
        if (hadLocalErrors && !blocked && form.open && !form.isReadonly) scheduler.trigger('change');
        hadLocalErrors = blocked;
    });

    // =========================================================================
    // Sanitizers
    // =========================================================================

    function collectCreate(): Record<string, unknown> {
        return buildCreatePayload(draftToTxFields(), form.rule);
    }

    function collectUpdate(): Record<string, unknown> {
        if (!form.mainRow) return {};
        const origRule = getTypeRule(form.mainRow.type as TransactionTypeCode);
        return buildUpdateDiff(draftToTxFields(), form.mainRow as unknown as TxOriginal, form.rule, origRule);
    }

    /** The form draft as the payload builders read it. */
    function draftToTxFields(): TxFields {
        return txFieldsOf(form.draft, form.costBasisMode, form.wacCurrencyHint);
    }

    /** Handle WAC currency chip change — re-trigger validate without switching to manual */
    function onWacCurrencyChange(code: string) {
        form.wacCurrencyHint = code;
        form.formWacResult = null; // clear stale result to show placeholder while recalculating
        // Re-trigger validate to recompute WAC in new currency
        scheduler.trigger('change');
    }

    // =========================================================================
    // Dual-form collect helpers
    // =========================================================================

    function collectDualCreates(): Record<string, unknown>[] {
        // Bug14-fix: reuse existing link_uuid in edit mode so BulkModal can
        // match the hidden partner draft; only generate a new UUID for create.
        const linkUuid = form.draft.link_uuid || generateUUID();
        if (!form.pairLayout) return [collectCreate()];
        return dualCreatesOf(form.pairLayout, draftToTxFields(), form.effectiveDualTo, linkUuid);
    }

    function collectDualUpdates(): Record<string, unknown>[] {
        if (!form.mainRow || !form.partnerRow) return [];
        return dualUpdatesOf(collectDualCreates(), form.pairLayout, form.mainRow, form.partnerRow, form.costBasisMode);
    }

    /**
     * Moves the focus to the first marked cell in screen order. Each cell is a `[data-cell]` wrapper that carries
     * `data-cell-invalid` while it is marked, so `querySelector` returns the first in document order whatever the layout
     * (single, pair, FX); the focus goes to the first control inside it — the typed field, or the combobox.
     */
    async function focusFirstMarkedCell() {
        await tick();
        const cell = form.formBodyEl?.querySelector<HTMLElement>('[data-cell][data-cell-invalid]');
        // The typed field or the combobox first: the date picker's calendar button comes before its text field in the DOM.
        (cell?.querySelector<HTMLElement>('input:not([disabled]), [role="combobox"]') ?? cell?.querySelector<HTMLElement>('button:not([disabled])'))?.focus();
    }

    /**
     * «Validate now» (V-37b) is always available. It arms the marks, then asks the form first: required fields, then
     * format. With anything wrong it marks every wrong cell, leads to the first and does not call the server; with
     * nothing wrong it validates.
     */
    function validateNow() {
        form.checksArmed = true;
        if (form.formChecks.length > 0) {
            void focusFirstMarkedCell();
            return;
        }
        scheduler.trigger('manual');
    }

    // =========================================================================
    // Commit
    // =========================================================================

    /** «Save», or «Apply» in the Bulk; whether the form handed its row on (66 FIX-1: «Apply and go» goes on only then). */
    async function commit(): Promise<boolean> {
        if (form.isReadonly || form.committing) return false;
        // Client-side dual validation
        if (form.pairLayout && form.dualValidationError) {
            form.formError = form.dualValidationError;
            return false;
        }
        // V-37: Apply is disabled while the form holds an error of its own; this guard
        // covers a click that lands before the button repaints.
        if (form.hasLocalErrors) {
            form.checksArmed = true;
            void focusFirstMarkedCell();
            return false;
        }
        // D-P4: a date before 1900 waits for its confirmation (the banner has the button).
        if (form.preFloorPending) return false;
        // Bugfix-5 §A4: when wired from the BulkModal, "Apply" pushes the draft
        // back to the parent grid instead of committing to the backend.
        if (!form.commitOnSave) {
            if (form.pairLayout) {
                // Dual mode: emit full pair payload so BulkModal can create
                // both the visible draft and the hidden partner draft.
                const items = collectDualCreates();
                const payload: Record<string, unknown> = {
                    _dual: true,
                    _items: items,
                    _partnerBrokerId: form.effectiveDualTo.broker_id,
                    _partnerCash: form.effectiveDualTo.cash,
                    _partnerDate: form.effectiveDualTo.date,
                    _cost_basis_mode: form.costBasisMode,
                    _wac_currency_hint: form.wacCurrencyHint,
                };
                // Also carry the "from" side fields for applyFormPayload
                Object.assign(payload, items[0]);
                // 66 TL-15: a type of pair has no link, so the choices of the role-break window ride along: the Bulk applies them.
                Object.assign(payload, form.links.linkChoices());
                form.onPushDraft?.(payload);
            } else {
                const payload = collectCreate();
                (payload as any)._cost_basis_mode = form.costBasisMode;
                (payload as any)._wac_currency_hint = form.wacCurrencyHint;
                // Project 66: every charge draft, all states; the Bulk saves them with the parent (lot F7).
                if (form.links.chargesEditable && form.links.showCharges) (payload as any)._charges = $state.snapshot(form.links.charges);
                // F3: the charge unlinked from its parent in this form; the Bulk saves it (lot F7).
                // 66 TL-12: an unlink confirmed by a change of type still goes, though the form no longer shows «Linked to».
                // 66 TL-15: so do the choices of the role-break window (`linkChoices`).
                Object.assign(payload, form.links.linkChoices());
                // F4: the parent picked for a charge that has none; the Bulk saves it (lot F7).
                // 66 PARENT-PICK: a new row of the Bulk by its key (`op-<tempId>`), a saved one by its id.
                if (form.links.chargesEditable && form.links.showParent && form.links.parentPending) {
                    if (form.links.pickedKey !== null) (payload as any)._parent_link_key = form.links.pickedKey;
                    else (payload as any)._parent_link = form.links.parentPending.id;
                }
                form.onPushDraft?.(payload);
            }
            form.onClose();
            return true;
        }
        form.committing = true;
        form.formError = null;
        form.commitFailed = false;
        // Anti-bounce: if draft unchanged and < 10s since last commit attempt, skip.
        const currentKey = form.lastDraftKey;
        if (currentKey === form.lastCommitDraftKey && Date.now() - form.lastCommitAt < COMMIT_ANTI_BOUNCE_MS) {
            form.committing = false;
            return false;
        }
        try {
            // Build payload based on mode + pairLayout
            const payload: Record<string, unknown> = form.pairLayout ? (form.mode === 'edit' && form.partnerRow ? {updates: collectDualUpdates()} : {creates: collectDualCreates()}) : form.mode === 'edit' ? {updates: [collectUpdate()]} : {creates: [collectCreate()]};

            const result = await commitTransactions(payload, {fallback: tr('transactions.form.saveFailed')});
            if (result.networkError) {
                form.formError = result.networkError;
                return false;
            }
            if (!result.committed) {
                form.issues = result.issues as unknown as ValidationIssue[];
                form.issuesDismissed = false;
                form.commitFailed = true;
                return false;
            }
            form.onCommitted?.({transaction_id: result.results?.[0]?.ids?.[0] ?? null});
            form.onClose();
            return true;
        } finally {
            form.committing = false;
            form.lastCommitDraftKey = currentKey;
            form.lastCommitAt = Date.now();
        }
    }

    // =========================================================================
    // Sync FX (WAC FX unavailable recovery)
    // =========================================================================

    async function handleSyncFx() {
        // Collect pairs and dates from wacFxUnavailable issues (pair_details has dates)
        const pairs: string[] = [];
        const allDates: string[] = [];
        for (const issue of form.issues) {
            if (issue.code === 'wacFxUnavailable' && issue.params) {
                if (issue.params.pairs) {
                    for (const p of issue.params.pairs) {
                        if (!pairs.includes(p)) pairs.push(p);
                    }
                }
                if (issue.params.pair_details) {
                    for (const pd of issue.params.pair_details as Array<{pair: string; dates: string[]}>) {
                        allDates.push(...(pd.dates ?? []));
                    }
                }
            }
        }
        if (pairs.length === 0) return;
        // The sync's own spelling of a pair: "USD/EUR" → "EUR-USD", alphabetical, each pair once.
        form.fxSyncPairs = [...new Set(pairs.map(pairSlug).filter((pair): pair is string => pair !== null))];
        // Use min/max dates from backend (covers all needed dates), fallback to draft.date
        const sortedDates = allDates.length > 0 ? allDates.sort() : [form.draft.date];
        form.fxSyncDateStart = sortedDates[0] ?? form.draft.date;
        form.fxSyncDateEnd = sortedDates[sortedDates.length - 1] ?? form.draft.date;
        form.showFxSyncModal = true;
    }

    return {scheduler, collectCreate, commit, focusFirstMarkedCell, handleSyncFx, onWacCurrencyChange, validateNow};
}
