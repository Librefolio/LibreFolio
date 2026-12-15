// @vitest-environment jsdom
/**
 * fixStep — how the «fix flagged rows» step settles, undoes and reopens a row (Vitest).
 *
 * The state moved out of the wizard (lot L8c) with its functions unchanged. These are characterisation tests: green on the
 * move, written to fail on a later change of what a function does to the merged rows, the decisions or the snapshots. The
 * merged rows are a rune here, as they are in the wizard, so the step's derived rows follow the corrections (jsdom: the
 * client build of Svelte, where a derived is live; on the server build it is computed once).
 */
import {describe, expect, it} from 'vitest';
import type {MergedTx} from './importTypes';
import {createFixStep, ISIN_RE} from './fixStep.svelte';
import {SPLIT_LEG_INDEX_BASE} from './importChargeNames';

/** A flagged purchase: the plugin could not read its type (a blocker on a field the comparison keys on). */
function flagged(index: number, assetId = 5): MergedTx {
    return {
        index,
        sourceFileId: 'f1',
        tx: {type: 'BUY', description: 'probe row', quantity: '2', asset_id: assetId, cash: {code: 'EUR', amount: '-100.00'}} as unknown as MergedTx['tx'],
        selected: true,
        duplicateStatus: 'unique',
        dupMatches: [],
        todos: [{severity: 'blocker', field: 'type', message: 'probe'}] as unknown as MergedTx['todos'],
    };
}

function setup(rows: MergedTx[]) {
    const holder = $state({rows});
    const step = createFixStep({
        mergedTransactions: () => holder.rows,
        setMergedTransactions: (next) => (holder.rows = next),
        isBeforeHistory: () => false,
    });
    const row = (index: number) => holder.rows.find((m) => m.index === index);
    return {step, holder, row};
}

describe('createFixStep', () => {
    it('lists a flagged row with its todos, still waiting', () => {
        const {step} = setup([flagged(0)]);

        expect(step.fixStepRows.map((r) => [r.index, r.decision, r.todos.length])).toEqual([[0, null, 1]]);
        expect(step.fixStepPendingCount).toBe(1);
    });

    it('a correction writes the row, retires its blocker, keeps it listed and settled', () => {
        const {step, row} = setup([flagged(0)]);

        step.applyFixToRow(0, {asset_id: 9});

        expect((row(0)!.tx as {asset_id?: number}).asset_id).toBe(9);
        expect(row(0)!.todos).toEqual([]);
        expect(step.fixStepRows.map((r) => [r.index, r.decision, r.todos.length])).toEqual([[0, 'corrected', 1]]);
        expect(step.fixStepPendingCount).toBe(0);
    });

    it('resetting a corrected row gives back the transaction as the plugin read it, and the pending state', () => {
        const {step, row} = setup([flagged(0)]);
        step.applyFixToRow(0, {asset_id: 9});

        step.resetFixRow(0);

        expect((row(0)!.tx as {asset_id?: number}).asset_id).toBe(5);
        expect(row(0)!.todos).toHaveLength(1);
        expect(step.fixStepRows.map((r) => r.decision)).toEqual([null]);
    });

    it('a split adds the legs under the trade, and applying it again replaces them instead of stacking', () => {
        const {step, holder, row} = setup([flagged(0), flagged(1, 6)]);
        const split = (amount: string) => ({main: '90.00', legs: [{type: 'FEE' as never, amount, description: 'probe charge'}]});

        step.applyFixToRow(0, {split: split('10.00')});
        step.applyFixToRow(0, {split: split('8.00')});

        const legIndex = SPLIT_LEG_INDEX_BASE * 1 + 0;
        expect(holder.rows.map((m) => m.index)).toEqual([0, legIndex, 1]);
        expect((row(0)!.tx as {cash?: {amount: string}}).cash?.amount).toBe('-90.00');

        step.resetFixRow(0);

        expect(holder.rows.map((m) => m.index)).toEqual([0, 1]);
    });

    it('accepting the plugin reading settles the row as kept, and undoes an earlier correction first', () => {
        const {step, row} = setup([flagged(0)]);
        step.applyFixToRow(0, {asset_id: 9});

        step.acceptPluginFallback(0);

        expect((row(0)!.tx as {asset_id?: number}).asset_id).toBe(5);
        expect(step.fixStepRows.map((r) => r.decision)).toEqual(['kept']);
    });

    it('accepts every row still waiting, or only the ones named', () => {
        const {step} = setup([flagged(0), flagged(1), flagged(2)]);

        step.acceptAllPluginFallbacks([0, 2]);
        expect(step.fixStepRows.map((r) => r.decision)).toEqual(['kept', null, 'kept']);

        step.acceptAllPluginFallbacks();
        expect(step.fixStepRows.map((r) => r.decision)).toEqual(['kept', 'kept', 'kept']);
    });

    it('reopening a settled row withdraws the decision and gives the todos back, so the row stays', () => {
        const {step, row} = setup([flagged(0)]);
        step.acceptPluginFallback(0);
        expect(row(0)!.todos).toEqual([]);

        step.reopenFixRow(0);

        expect(row(0)!.todos).toHaveLength(1);
        expect(step.fixStepRows.map((r) => [r.index, r.decision])).toEqual([[0, null]]);
    });

    it('resetting all rows undoes only the settled ones in scope', () => {
        const {step} = setup([flagged(0), flagged(1)]);
        step.acceptAllPluginFallbacks();

        step.resetAllFixRows([1]);

        expect(step.fixStepRows.map((r) => r.decision)).toEqual(['kept', null]);
    });

    it('settling a row folds it; toggling opens and closes it', () => {
        const {step} = setup([flagged(0)]);
        step.toggleFixRow(0);
        expect(step.fixExpandedIndices.has(0)).toBe(true);

        step.acceptPluginFallback(0);

        expect(step.fixExpandedIndices.has(0)).toBe(false);
        step.toggleFixRow(0);
        expect(step.fixExpandedIndices.has(0)).toBe(true);
    });

    it('seeds the asset search from the description: an ISIN first, then the whole text, then its words', () => {
        const row = flagged(0);
        (row.tx as {description?: string}).description = 'Acquisto XS1234567890 Probe Bond';
        const {step} = setup([row]);

        expect(step.fixRowDescription(0)).toBe('Acquisto XS1234567890 Probe Bond');
        expect(step.fixCreateHints(0)).toEqual(['XS1234567890', 'Acquisto XS1234567890 Probe Bond', 'Acquisto', 'Probe', 'Bond']);
        expect('Acquisto XS1234567890'.match(ISIN_RE)?.[1]).toBe('XS1234567890');
        expect(step.fixRowDescription(99)).toBe('');
    });

    it('reset clears the decisions, the snapshots and the asset being created', () => {
        const {step} = setup([flagged(0)]);
        step.applyFixToRow(0, {asset_id: 9});
        step.fixCreateAssetIndex = 0;
        step.fixCreateAssetQuery = 'probe';
        step.fixCreatedAssets = {0: 3};

        step.reset();

        expect(step.fixCreateAssetIndex).toBeNull();
        expect(step.fixCreateAssetQuery).toBe('');
        expect(step.fixCreatedAssets).toEqual({});
        // No decision is left and the row's blocker was retired: it leaves the list until the rows are rebuilt.
        expect(step.fixStepRows).toEqual([]);
    });

    it('a snapshot of the previous merge never reaches a row of the next one: indices are given again at every merge', () => {
        const {step, holder, row} = setup([flagged(0, 5)]);
        step.applyFixToRow(0, {asset_id: 9});

        // Going back and merging again: the same index now names another row, which is flagged too.
        step.reset();
        holder.rows = [flagged(0, 7)];
        step.resetFixRow(0);

        expect((row(0)!.tx as {asset_id?: number}).asset_id).toBe(7);
        expect(row(0)!.todos).toHaveLength(1);
    });

    it('after a reset there is nothing to go back to: the row stays as it is', () => {
        const {step, row} = setup([flagged(0)]);
        step.applyFixToRow(0, {asset_id: 9});
        step.reset();

        step.resetFixRow(0);

        expect((row(0)!.tx as {asset_id?: number}).asset_id).toBe(9);
    });
});
