/**
 * bulkPromoteSuggest.svelte.ts — merging two rows of the Bulk editor into a pair (1.5, FS-E10b, moved out of
 * `TransactionBulkModal` unchanged): the merge offered on two selected rows (off, with its reason, when a leg holds linked
 * charges, 66 C21/C22), the merge itself, the suggestions (the database's, asked with a debounce, and the editor's own
 * rows matched against each other, C6), «Merge all», and the market rates the FX_CONVERSION suggestions show.
 *
 * The suggestions are deriveds of this module, read through the getters it returns. The rest of the state stays the
 * editor's: `ctx` reads and writes it. The labels read the translator from `ctx`, so a change of language redraws them.
 */
import {untrack} from 'svelte';
import {zodiosApi} from '$lib/api';
import {logLocalError} from '$lib/api/apiErrorConsole';
import {notify} from '$lib/stores/app/notify.svelte';
import {txStoreGet} from '$lib/features/transactions/txStore.svelte';
import {findPromoteMatch, getTypeRule, type TransactionTypeCode} from '$lib/features/transactions/transactionTypeStore';
import {transactionTypeName} from '$lib/features/transactions/transactionTypeName';
import {applySignRules} from '$lib/features/transactions/txPayloadHelpers';
import {generateUUID} from '$lib/utils/core/uuid';
import {fxMarketKey} from '$lib/features/fx/fxMarketLookup';
import {lookupFxRate, type FxDataPoint} from '$lib/features/fx/fxStoreRegistry';
import type {PromoteAllStrategy} from './PromoteAllModal.svelte';
import {cashAmountsCancel, promoteNotesDiverge, promotePairOrder, resolvePromoteAllFields, TX_DESCRIPTION_MAX_LENGTH} from './promoteHelpers';
import {assetQuantitiesCancel, buildPromoteCtx, daysDiff, importableSuggestions as importableFromResults, mixedPromotePairs, newRowSuggestId} from './promoteSuggest';
import type {PendingOp, PromoteSelection, SuggestEntry} from './txBulkTypes';
import {collapseIntoPaired, opTxId} from './bulkRowModel';
import {rowsWithLinkedCharges} from './bulkCharges';
import type {PendingPromote} from './bulkRowActions.svelte';

/** The merge dialog's data: the two rows' notes side by side, and the rows themselves. */
export type PromoteMergeData = {txA: any; txB: any; targetTypeLabel: string; opA: PendingOp; opB: PendingOp};

/** What the merge and its suggestions read and write of the editor. */
export interface BulkPromoteSuggestContext {
    ops: PendingOp[];
    pendingPromotes: PendingPromote[];
    promoteMergeOpen: boolean;
    promoteMergeData: PromoteMergeData | null;
    suggestFromDB: Map<number, Array<{id: number; broker_id: number; date: string; type: string}>>;
    suggestTimer: ReturnType<typeof setTimeout> | null;
    lastSuggestKey: string;
    suggestAskedKey: string;
    suggestPickerSeen: boolean;
    promoteBannerSeen: boolean;
    promoteAllOpen: boolean;
    confirmSuggestionsOpen: boolean;
    readonly maxDeltaDays: number;
    readonly bulkTableSelectedRows: PendingOp[];
    readonly open: boolean;
    readonly tableRef: {navigateToRowId(id: string): void} | undefined;
    /** The translator, read live: the labels of the deriveds follow a change of language. */
    readonly translate: (key: string, options?: Record<string, unknown>) => string;
    getPartnerOp(mainTempId: string): PendingOp | undefined;
    bulkRowRef(op: PendingOp): string;
    editOpFromTx(txId: number, opts?: {markedDelete?: boolean; addedViaPicker?: boolean; loadedWithParent?: boolean}): PendingOp;
    loadMissingCharges(rows: readonly PendingOp[], extraTxIds?: ReadonlySet<number>): void;
    openSuggestPicker(): void;
    invalidateSuggest(): void;
}

export function createBulkPromoteSuggest(ctx: BulkPromoteSuggestContext) {
    const {getPartnerOp, bulkRowRef, editOpFromTx, loadMissingCharges, openSuggestPicker} = ctx;
    const tr = (key: string, options?: Record<string, unknown>): string => ctx.translate(key, options);

    // cashAmountsCancel is imported from '$lib/features/transactions/bulk/promoteHelpers'
    // (extracted for unit-testability — see promoteHelpers.ts). It takes `getTypeRule`
    // because a cash amount cannot be compared without knowing the sign its type implies:
    // pool rows arrive signed, DB rows arrive normalised to a magnitude by fieldsFromTx.

    /** 66 C21: the rows that still hold linked charges (under them, or saved and not read yet): rule 6 refuses to promote
     *  them, so no offer takes them, on either side. A charge «unlink»ed or «del» does not count. */
    let chargeHolders = $derived(rowsWithLinkedCharges(ctx.ops, txStoreGet));
    function hasLinkedCharges(op: PendingOp): boolean {
        return chargeHolders.has(op.tempId);
    }

    /** Selection-based promote detection — 2 standalone rows with matching promote rule. 66 C22: a pair that only the
     *  linked charges of a leg forbid (rule 6) is offered off, with the reason; any other failure keeps it absent. */
    let selectedForPromote = $derived.by((): PromoteSelection => {
        const hidden: PromoteSelection = {kind: 'hidden'};
        if (ctx.bulkTableSelectedRows.length !== 2) return hidden;
        const [a, b] = ctx.bulkTableSelectedRows;
        // Both must be standalone (no hidden partner)
        if (getPartnerOp(a.tempId) || getPartnerOp(b.tempId)) return hidden;
        // Check markedDelete
        if ((a.op === 'edit' && a.markedDelete) || (b.op === 'edit' && b.markedDelete)) return hidden;
        const match = findPromoteMatch(a.fields.type, b.fields.type, ctx.translate, buildPromoteCtx(a, b));
        if (!match) return hidden;
        // For CASH_TRANSFER: require exact cash cancel (same currency, opposite sign).
        // For TRANSFER: the same asset by exactly opposite quantities, compared as decimals like
        // the banner and the backend do (findPromoteMatch compares JavaScript numbers).
        // For FX_CONVERSION: amounts are in different currencies — no cancel check.
        if (match.targetType === 'CASH_TRANSFER' && !cashAmountsCancel(a, b, getTypeRule)) return hidden;
        if (match.targetType === 'TRANSFER' && !assetQuantitiesCancel(a, b, getTypeRule)) return hidden;
        // 66 C22: the one place the off state is born (to drop it, return `hidden` here).
        const holder = [a, b].find(hasLinkedCharges);
        if (holder) return {kind: 'disabled', reason: 'hasCharges', holder, targetLabel: match.targetLabel};
        return {...match, kind: 'ok', opA: a, opB: b};
    });

    /** 66 C22: why the merge button is off — the leg that still holds linked charges. */
    let promoteHint = $derived(selectedForPromote.kind === 'disabled' ? tr('transactions.promote.chargesBlock', {values: {type: transactionTypeName(ctx.translate, selectedForPromote.holder.fields.type), ref: bulkRowRef(selectedForPromote.holder)}}) : '');

    /** Handle promote of 2 selected rows. */
    function handlePromoteSelected() {
        if (selectedForPromote.kind !== 'ok') return;
        const {opA, opB, targetLabel} = selectedForPromote;
        // Check if fields diverge (only description + tags — date/cost_basis handled in FormModal)
        const descA = opA.fields.description,
            descB = opB.fields.description;
        const tagsA = opA.fields.tags,
            tagsB = opB.fields.tags;
        const diverges = promoteNotesDiverge(opA.fields, opB.fields);
        if (diverges) {
            const labelA = opA.op === 'edit' ? `#${(opA as any).txId}` : opA.tempId.slice(0, 6);
            const labelB = opB.op === 'edit' ? `#${(opB as any).txId}` : opB.tempId.slice(0, 6);
            ctx.promoteMergeData = {
                txA: {label: labelA, description: descA, tags: tagsA, date: opA.fields.date},
                txB: {label: labelB, description: descB, tags: tagsB, date: opB.fields.date},
                targetTypeLabel: targetLabel,
                opA,
                opB,
            };
            ctx.promoteMergeOpen = true;
            return;
        }
        executePromote(opA, opB, {});
    }

    /** Execute a promote between two ops. */
    function executePromote(opA: PendingOp, opB: PendingOp, resolved: Record<string, unknown>) {
        const match = findPromoteMatch(opA.fields.type, opB.fields.type, ctx.translate, buildPromoteCtx(opA, opB));
        if (!match) return;
        // 66 C21: a defence — the offers already leave such rows out; a charge can still land while the merge dialog is open.
        const holder = [opA, opB].find(hasLinkedCharges);
        if (holder) {
            notify({
                name: 'tx.bulk.promote.refused.charges',
                detail: {tempId: holder.tempId, txId: opTxId(holder) ?? null},
                toast: {variant: 'error', message: tr('transactions.promote.chargesBlock', {values: {type: transactionTypeName(ctx.translate, holder.fields.type), ref: bulkRowRef(holder)}})},
            });
            return;
        }

        // Apply resolved fields (from MergeModal) to *both* ops before collapsing.
        //
        // Not just opA, for two reasons. The create+create branch below is purely
        // local — it assigns a shared link_uuid and sends no `resolved_fields`, so
        // nothing else would ever reach opB and the commit is rejected with
        // `pairDescriptionMismatch`, quoting a description the user never chose.
        // And `collapseIntoPaired` picks the displayed row by cash sign, so opB can
        // become the *visible* one: resolving into opA alone can hide the chosen
        // value as well as fail on it.
        //
        // For the edit+edit and mixed branches the backend applies `resolved_fields`
        // to both sides anyway, so writing them here is idempotent — and it keeps
        // the grid showing what will actually be persisted.
        for (const op of [opA, opB]) {
            if (resolved.description != null) op.fields.description = resolved.description as string;
            if (resolved.tags != null) op.fields.tags = resolved.tags as string[];
            if (resolved.date != null) op.fields.date = resolved.date as string;
            if (resolved.cost_basis_override != null) op.fields.cost_basis_override = resolved.cost_basis_override as any;
        }

        // The editor shows a magnitude and lets the type carry the sign (fieldsFromTx, txCreateItemToPendingOp, the
        // form). The target type is free-sign (CASH_TRANSFER, FX_CONVERSION), so in every branch the sign moves into the
        // amount before the type changes, or the pair is shown, ordered and split as if the withdrawal were a deposit
        // (J-67). The save is unchanged: a promoted saved row is not sent as an update, and a new row's create signs by
        // its source type (`promoteFromType`), on which applySign is idempotent.
        for (const op of [opA, opB]) {
            const {signedQty, signedCash} = applySignRules(op.fields.quantity, op.fields.cash, getTypeRule(op.fields.type));
            op.fields.quantity = signedQty;
            op.fields.cash = signedCash;
        }

        if (opA.op === 'edit' && opB.op === 'edit') {
            // 2 saved → batch promotes
            ctx.pendingPromotes = [
                ...ctx.pendingPromotes,
                {
                    id_a: (opA as any).txId,
                    id_b: (opB as any).txId,
                    ...(Object.keys(resolved).length > 0 ? {resolved_fields: resolved} : {}),
                },
            ];
            opA.fields.type = match.targetType as TransactionTypeCode;
            opB.fields.type = match.targetType as TransactionTypeCode;
        } else if (opA.op === 'create' && opB.op === 'create') {
            // 2 new → local transformation (assign shared link_uuid)
            const sharedUuid = generateUUID();
            for (const op of [opA, opB]) {
                op.link_uuid = sharedUuid;
                op.fields.type = match.targetType as TransactionTypeCode;
            }
        } else {
            // 1 saved + 1 new (mixed)
            const savedOp = opA.op === 'edit' ? opA : opB;
            const newOp = opA.op === 'create' ? opA : opB;
            if (!newOp.link_uuid) newOp.link_uuid = generateUUID();
            ctx.pendingPromotes = [
                ...ctx.pendingPromotes,
                {
                    id_a: (savedOp as any).txId,
                    link_uuid_b: newOp.link_uuid,
                    ...(Object.keys(resolved).length > 0 ? {resolved_fields: resolved} : {}),
                },
            ];
            // The backend derives the target from the two *source* types, so the new
            // row has to reach it un-promoted; the grid still shows the target below.
            newOp.promoteFromType = newOp.fields.type as TransactionTypeCode;
            savedOp.fields.type = match.targetType as TransactionTypeCode;
            newOp.fields.type = match.targetType as TransactionTypeCode;
        }

        // F5: Collapse into paired row (DD-BF2) — removes opB from grid, sets partner display on opA
        const {removeTempId} = collapseIntoPaired(opA, opB);
        ctx.ops = ctx.ops.filter((o) => o.tempId !== removeTempId);
        ctx.ops = [...ctx.ops]; // trigger reactivity
        ctx.lastSuggestKey = ''; // B9: invalidate suggest after promote
    }

    /** Promote merge modal confirm handler. */
    function onBulkPromoteMergeConfirm(resolved: Record<string, unknown>) {
        if (!ctx.promoteMergeData) return;
        executePromote(ctx.promoteMergeData.opA, ctx.promoteMergeData.opB, resolved);
        ctx.promoteMergeOpen = false;
        ctx.promoteMergeData = null;
    }

    // =========================================================================
    // C6 — Promote Suggest: DB candidates ($effect + debounce) + local candidates ($derived)
    // =========================================================================

    /** The id a row is asked under in promote-suggest: its transaction id when saved, a negative id when new. */
    function suggestKeyOf(op: PendingOp): number {
        return op.op === 'edit' ? ((op as any).txId as number) : newRowSuggestId(op.createdSeq);
    }

    /**
     * The rows the database search is asked about: standalone saved rows not marked for deletion, and
     * new rows not linked to anything that can be compared (type, broker, date, and an amount or a
     * quantity: without them the backend skips the "opposite amounts" check and every deposit or
     * withdrawal of the window would come back). A new row's other side may already be saved — the
     * overnight account imported a month after the broker account.
     */
    function isSuggestable(op: PendingOp): boolean {
        if (op.pairedWith || getPartnerOp(op.tempId)) return false;
        if (hasLinkedCharges(op)) return false; // 66 C21
        if (op.op === 'edit') return !(op as any).markedDelete;
        const measured = Number(op.fields.cash?.amount ?? 0) !== 0 || Number(op.fields.quantity ?? 0) !== 0;
        return !op.link_uuid && !!op.fields.type && Number(op.fields.broker_id) > 0 && !!op.fields.date && measured;
    }

    /** Reactive effect: when ops change, debounce-call promote-suggest API for
     *  standalone rows, saved and new. */
    $effect(() => {
        if (!ctx.open) return;
        const asked = ctx.ops.filter(isSuggestable);
        if (asked.length === 0) {
            untrack(() => {
                ctx.suggestAskedKey = '';
                if (ctx.suggestTimer) {
                    clearTimeout(ctx.suggestTimer);
                    ctx.suggestTimer = null;
                }
                ctx.suggestFromDB = new Map();
            });
            return;
        }
        const inputs = asked.map((o) => {
            const rule = getTypeRule(o.fields.type);
            const {signedQty, signedCash} = applySignRules(o.fields.quantity, o.fields.cash, rule);
            return {
                id: suggestKeyOf(o),
                type: o.fields.type,
                broker_id: o.fields.broker_id,
                date: o.fields.date,
                currency: signedCash?.code ?? null,
                asset_id: o.fields.asset_id,
                amount: Number(signedCash?.amount ?? 0) || null,
                quantity: Number(signedQty ?? 0) || null,
                asset_event_id: o.fields.asset_event_id ?? null,
            };
        });
        // The window is part of the search: moving the Max Δ days slider asks again.
        const toleranceDays = ctx.maxDeltaDays;
        const key = JSON.stringify({inputs, toleranceDays});
        untrack(() => {
            ctx.suggestAskedKey = key;
            if (key === ctx.lastSuggestKey) return;
            if (ctx.suggestTimer) clearTimeout(ctx.suggestTimer);
            ctx.suggestTimer = setTimeout(async () => {
                try {
                    const resp = await zodiosApi.promote_suggest_api_v1_transactions_promote_suggest_post(inputs as never, {queries: {tolerance_days: toleranceDays}});
                    // The rows changed while the request was out (a promote, an edit): this answer is stale.
                    if (key !== ctx.suggestAskedKey) return;
                    const raw = (resp as any).results ?? {};
                    const result = new Map(Object.entries(raw).map(([k, v]) => [Number(k), v as Array<{id: number; broker_id: number; date: string; type: string}>]));
                    // BUG-C7 fix: do NOT filter here — bannerSuggestions and importableSuggestions
                    // handle the split between "already in ops" and "importable" in their derived logic.
                    ctx.suggestFromDB = result;
                    ctx.lastSuggestKey = key;
                } catch (e) {
                    logLocalError('[promote-suggest]', e, 'warn');
                }
            }, 500);
        });
    });

    /** Local promote suggestions: match new standalone ops against each other. */
    let localSuggestions = $derived.by(() => {
        const newStandalone = ctx.ops.filter((o) => o.op === 'create' && !o.pairedWith && !getPartnerOp(o.tempId) && !o.link_uuid && !hasLinkedCharges(o));
        const results: SuggestEntry[] = [];
        for (let i = 0; i < newStandalone.length; i++) {
            for (let j = i + 1; j < newStandalone.length; j++) {
                const dA = newStandalone[i].fields.date;
                const dB = newStandalone[j].fields.date;
                const delta = daysDiff(dA, dB);
                if (delta > ctx.maxDeltaDays) continue;
                const match = findPromoteMatch(newStandalone[i].fields.type, newStandalone[j].fields.type, ctx.translate, buildPromoteCtx(newStandalone[i], newStandalone[j]));
                if (match && (match.targetType !== 'CASH_TRANSFER' || cashAmountsCancel(newStandalone[i], newStandalone[j], getTypeRule)) && (match.targetType !== 'TRANSFER' || assetQuantitiesCancel(newStandalone[i], newStandalone[j], getTypeRule))) {
                    results.push({
                        tempIdA: newStandalone[i].tempId,
                        tempIdB: newStandalone[j].tempId,
                        targetType: match.targetType,
                    });
                }
            }
        }
        return results;
    });

    /** Banner suggestions: only pairs where BOTH TX are already in ops[] (local↔local or local↔imported-DB) */
    let bannerSuggestions = $derived.by(() => {
        const combined: SuggestEntry[] = [];
        // Local new+new (both in ops by definition)
        for (const s of localSuggestions) combined.push(s);

        // Local edit+edit: match standalone edit ops against each other (works even after suggestFromDB is refreshed)
        const editStandalone = ctx.ops.filter((o) => o.op === 'edit' && !o.pairedWith && !getPartnerOp(o.tempId) && !(o as any).markedDelete && !hasLinkedCharges(o));
        const seenPairs = new Set<string>(); // avoid duplicates
        for (let i = 0; i < editStandalone.length; i++) {
            for (let j = i + 1; j < editStandalone.length; j++) {
                const a = editStandalone[i],
                    b = editStandalone[j];
                const dA = a.fields.date,
                    dB = b.fields.date;
                const delta = daysDiff(dA, dB);
                if (delta > ctx.maxDeltaDays) continue;
                const match = findPromoteMatch(a.fields.type, b.fields.type, ctx.translate, buildPromoteCtx(a, b));
                if (!match) continue;
                // CASH_TRANSFER: amounts must cancel. TRANSFER: same asset, quantities must cancel. FX_CONVERSION: different currencies, no cancel check.
                if (match.targetType === 'CASH_TRANSFER' && !cashAmountsCancel(a, b, getTypeRule)) continue;
                if (match.targetType === 'TRANSFER' && !assetQuantitiesCancel(a, b, getTypeRule)) continue;
                const pairKey = `${(a as any).txId}-${(b as any).txId}`;
                if (seenPairs.has(pairKey)) continue;
                seenPairs.add(pairKey);
                combined.push({
                    tempIdA: a.tempId,
                    tempIdB: b.tempId,
                    targetType: match.targetType,
                    isDB: true,
                    dbCandidateId: (b as any).txId,
                });
            }
        }

        // New + saved: a side imported now whose other side was saved earlier, both in the editor.
        // The mixed branch of executePromote links the saved id to the new row's link_uuid.
        const newStandalone = ctx.ops.filter((o) => o.op === 'create' && !o.pairedWith && !getPartnerOp(o.tempId) && !o.link_uuid && !hasLinkedCharges(o));
        const mixed = mixedPromotePairs(newStandalone, editStandalone, {
            keyOf: (o) => o.tempId,
            daysBetween: (a, b) => daysDiff(a.fields.date, b.fields.date),
            maxDeltaDays: ctx.maxDeltaDays,
            match: (a, b) => {
                const match = findPromoteMatch(a.fields.type, b.fields.type, ctx.translate, buildPromoteCtx(a, b));
                if (!match) return null;
                if (match.targetType === 'CASH_TRANSFER' && !cashAmountsCancel(a, b, getTypeRule)) return null;
                if (match.targetType === 'TRANSFER' && !assetQuantitiesCancel(a, b, getTypeRule)) return null;
                return match.targetType;
            },
        });
        for (const pair of mixed) combined.push({tempIdA: pair.newTempId, tempIdB: pair.savedTempId, targetType: pair.targetType});

        return combined;
    });

    /** The pairs «Merge all» merges: the banner's, in its order, without a pair that shares a row with an earlier one. */
    let mergeAllPairs = $derived.by(() => {
        const used = new Set<string>();
        return bannerSuggestions.filter((sug) => {
            if (used.has(sug.tempIdA) || used.has(sug.tempIdB)) return false;
            used.add(sug.tempIdA);
            used.add(sug.tempIdB);
            return true;
        });
    });

    /**
     * Importable suggestions: DB candidates NOT yet in ops, for saved and new rows (for 💡 button).
     * Only rows that would still be asked count: a row merged meanwhile has no counterpart to import.
     */
    let importableSuggestions = $derived.by(() => {
        const opsEditIds = new Set(ctx.ops.filter((o) => o.op === 'edit').map((o) => (o as any).txId as number));
        const tempIdByKey = new Map(ctx.ops.filter(isSuggestable).map((o) => [suggestKeyOf(o), o.tempId]));
        return importableFromResults(
            ctx.suggestFromDB,
            (key) => tempIdByKey.get(key),
            opsEditIds,
            (id) => txStoreGet(id) != null,
        );
    });

    let suggestPickerIncludeIds = $derived(new Set(importableSuggestions.flatMap((s) => s.candidates.map((c) => c.id))));

    /** Suggestions the save gate asks about: the lightbulb's candidates until it is opened, the banner's pairs until it is touched. */
    let unseenSuggestionCount = $derived((ctx.suggestPickerSeen ? 0 : importableSuggestions.reduce((n, s) => n + s.candidates.length, 0)) + (ctx.promoteBannerSeen ? 0 : bannerSuggestions.length));

    /** «Show the suggestions» of the save gate: the lightbulb's picker if it was never opened, the banner otherwise. */
    function reviewSuggestions() {
        ctx.confirmSuggestionsOpen = false;
        if (!ctx.suggestPickerSeen && importableSuggestions.length > 0) {
            openSuggestPicker();
            return;
        }
        ctx.promoteBannerSeen = true;
        document.querySelector('[data-testid="promote-suggest-banner"]')?.scrollIntoView({behavior: 'smooth', block: 'center'});
    }

    // =========================================================================
    // FX Implied Rate — reactive market cache for FX_CONVERSION suggestions
    // =========================================================================

    /**
     * Reactive bridge for async FX market rates. Key: "BASE-QUOTE-DATE" (`fxMarketKey`). A key is absent while its rate is
     * on its way (the chip's tooltip says it is loading, H2-4) and holds the answer once it arrives: a point, or null when
     * the pair has none. The answer is kept whatever the suggestions became meanwhile: the key alone names the value.
     */
    let fxMarketCache = $state<Map<string, FxDataPoint | null>>(new Map());
    const fxMarketAsked = new Set<string>();

    $effect(() => {
        const fxEntries = bannerSuggestions.filter((s) => s.targetType === 'FX_CONVERSION');

        for (const entry of fxEntries) {
            const opA = ctx.ops.find((o) => o.tempId === entry.tempIdA);
            const opB = ctx.ops.find((o) => o.tempId === entry.tempIdB);
            if (!opA?.fields.cash || !opB?.fields.cash) continue;

            const {from: fromOp, to: toOp} = promotePairOrder(opA, opB, getTypeRule);
            if (!fromOp.fields.cash || !toOp.fields.cash) continue;
            const base = fromOp.fields.cash.code;
            const quote = toOp.fields.cash.code;
            const date = fromOp.fields.date;
            if (!base || !quote || base === quote || !date) continue;
            const cacheKey = fxMarketKey(base, quote, date);

            if (fxMarketAsked.has(cacheKey)) continue;
            fxMarketAsked.add(cacheKey);

            lookupFxRate(base, quote, date).then((result) => {
                fxMarketCache = new Map(fxMarketCache).set(cacheKey, result);
            });
        }
    });

    /** Combined for backward compat with triggerPromoteFromSuggestion */
    let allSuggestions = $derived([...bannerSuggestions]);

    /** Scroll to a row in the DataTable by tempId. */
    function scrollToSuggestRow(tempIdOrDbRef: string) {
        if (tempIdOrDbRef.startsWith('db-')) return; // DB row not in batch — cannot scroll
        ctx.tableRef?.navigateToRowId(tempIdOrDbRef);
    }

    /** The two rows of a suggestion; a saved counterpart joins the grid first when it is not there yet. Null when a row is gone. */
    function suggestionOps(sug: (typeof allSuggestions)[number]): {opA: PendingOp; opB: PendingOp} | null {
        const opA = ctx.ops.find((o) => o.tempId === sug.tempIdA);
        if (!opA) return null;
        if (!sug.isDB) {
            const opB = ctx.ops.find((o) => o.tempId === sug.tempIdB);
            return opB ? {opA, opB} : null;
        }
        if (!sug.dbCandidateId) return null;
        // DB suggestion: edit → DB candidate. Check if DB candidate is already in ops
        let opB = ctx.ops.find((o) => o.op === 'edit' && (o as any).txId === sug.dbCandidateId);
        if (!opB) {
            // Add DB candidate to ops via picker
            const tx = txStoreGet(sug.dbCandidateId);
            if (!tx) return null; // TX not in store — can't proceed
            opB = editOpFromTx(sug.dbCandidateId, {addedViaPicker: true});
            ctx.ops = [...ctx.ops, opB];
            // 66 F7-c1 (§14.2): a saved parent entering from a suggestion has its charges read, as from the picker.
            loadMissingCharges([opB]);
        }
        return {opA, opB};
    }

    /** Trigger promote from a suggestion line (auto-select both ops + invoke handler). */
    function triggerPromoteFromSuggestion(sug: (typeof allSuggestions)[number]) {
        // The banner's own order (`promotePairOrder`, read as the banner and «Merge all» read it, before `suggestionOps`
        // may add a saved candidate): the dialog lists first the row the banner lists first, so its first text is the
        // one «Merge all → All left» keeps (J-66). Only what the dialog shows follows it; the promote keeps opA and opB.
        const rawA = ctx.ops.find((o) => o.tempId === sug.tempIdA);
        const rawB = ctx.ops.find((o) => o.tempId === sug.tempIdB);
        const swapped = !!(rawA && rawB) && promotePairOrder(rawA, rawB, getTypeRule).swapped;
        const pair = suggestionOps(sug);
        if (!pair) return;
        const {opA, opB} = pair;
        // Directly execute promote (no need to simulate DataTable selection)
        const match = findPromoteMatch(opA.fields.type, opB.fields.type, ctx.translate, buildPromoteCtx(opA, opB));
        if (!match) return;
        // Check divergence
        const descA = opA.fields.description,
            descB = opB.fields.description;
        const tagsA = opA.fields.tags,
            tagsB = opB.fields.tags;
        const diverges = promoteNotesDiverge(opA.fields, opB.fields);
        if (diverges) {
            const [first, second] = swapped ? [opB, opA] : [opA, opB];
            const labelOf = (op: PendingOp) => (sug.isDB ? `#${(op as any).txId ?? ''} ${op.fields.type}` : op.fields.type);
            ctx.promoteMergeData = {
                txA: {label: labelOf(first), description: first.fields.description, tags: first.fields.tags, date: first.fields.date},
                txB: {label: labelOf(second), description: second.fields.description, tags: second.fields.tags, date: second.fields.date},
                targetTypeLabel: match.targetLabel,
                opA,
                opB,
            };
            ctx.promoteMergeOpen = true;
        } else {
            executePromote(opA, opB, {});
        }
    }

    /** A row already merged with another: a second suggestion on it must not promote it again. */
    function isPaired(op: PendingOp): boolean {
        return !!op.pairedWith || !!getPartnerOp(op.tempId);
    }

    /**
     * «Merge all» of the banner: every suggested pair at once. Where the two rows of a pair differ in
     * description or tags, one answer settles all of them: the left row's (the one the banner lists
     * first), the right row's, or both combined — PromoteMergeModal's default. A pair whose combined notes would pass
     * the description's limit is left unpromoted, for the merge dialog, and a notice counts them (W-B70).
     */
    function mergeAllSuggestions(strategy: PromoteAllStrategy) {
        ctx.promoteAllOpen = false;
        let leftForManualMerge = 0;
        for (const sug of [...mergeAllPairs]) {
            const rawA = ctx.ops.find((o) => o.tempId === sug.tempIdA);
            if (!rawA || isPaired(rawA)) continue;
            const rawB = ctx.ops.find((o) => o.tempId === sug.tempIdB);
            if (rawB && isPaired(rawB)) continue;
            // The banner's own order (`promotePairOrder`): the paying row first, the one «left» names.
            const swapped = !!rawB && promotePairOrder(rawA, rawB, getTypeRule).swapped;
            const pair = suggestionOps(sug);
            if (!pair || isPaired(pair.opB)) continue;
            const {opA, opB} = pair;
            if (!findPromoteMatch(opA.fields.type, opB.fields.type, ctx.translate, buildPromoteCtx(opA, opB))) continue;
            const [left, right] = swapped ? [opB, opA] : [opA, opB];
            const resolved = resolvePromoteAllFields(strategy, left.fields, right.fields);
            if (resolved === null) {
                leftForManualMerge += 1;
                continue;
            }
            executePromote(opA, opB, resolved);
        }
        if (leftForManualMerge > 0) {
            notify({
                name: 'tx.bulk.promote-all.left-for-manual-merge',
                detail: {pairs: leftForManualMerge},
                toast: {variant: 'warning', message: tr('transactions.promote.mergeAllLeftTooLong', {values: {count: leftForManualMerge, max: TX_DESCRIPTION_MAX_LENGTH}})},
            });
        }
    }

    return {
        handlePromoteSelected,
        onBulkPromoteMergeConfirm,
        reviewSuggestions,
        triggerPromoteFromSuggestion,
        mergeAllSuggestions,
        get selectedForPromote() {
            return selectedForPromote;
        },
        get promoteHint() {
            return promoteHint;
        },
        get bannerSuggestions() {
            return bannerSuggestions;
        },
        get mergeAllPairs() {
            return mergeAllPairs;
        },
        get importableSuggestions() {
            return importableSuggestions;
        },
        get suggestPickerIncludeIds() {
            return suggestPickerIncludeIds;
        },
        get unseenSuggestionCount() {
            return unseenSuggestionCount;
        },
        get fxMarketCache() {
            return fxMarketCache;
        },
        get allSuggestions() {
            return allSuggestions;
        },
    };
}
