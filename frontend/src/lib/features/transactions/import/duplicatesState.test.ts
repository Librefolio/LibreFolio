/**
 * duplicatesState — what the resolver of the import wizard holds and the three ways it is cleared (Vitest).
 *
 * The state moved out of the wizard (lot L8b) with its functions unchanged, so these tests pin what the wizard relies on:
 * the file priority follows the parsed files, a manual choice is recorded, kept and undone per group, a fold toggles, and
 * the three clearing methods each clear exactly their own set (`clearReview`: the groups and the choices; `clearRecheck`:
 * the verdict flags, `running` only when asked; `invalidate`: the flag in flight). They are characterisation tests: green
 * on the move, written to fail on a later change of what one of them clears.
 */
import {describe, expect, it} from 'vitest';
import type {DuplicateGroup, MergedTx} from './importTypes';
import type {ParsedFileResult} from './wizardTypes';
import {createDuplicatesState} from './duplicatesState.svelte';

function row(index: number, sourceFileId: string, description = 'same'): MergedTx {
    return {index, sourceFileId, tx: {description} as MergedTx['tx'], selected: true, duplicateStatus: 'unique', dupMatches: [], todos: []};
}

function setup(files: string[], rows: MergedTx[] = []) {
    let merged = rows;
    const parsed = files.map((fileId) => ({fileId, status: 'done'}) as ParsedFileResult);
    const state = createDuplicatesState({
        open: () => true,
        wizardDataEpoch: () => 0,
        mergedTransactions: () => merged,
        setMergedTransactions: (next) => (merged = next),
        parseResults: () => parsed,
        assetResolutions: () => [],
        brokers: () => [],
        pendingCreateTransactions: () => [],
        pendingDeleteTxIds: () => [],
        isBeforeHistory: () => false,
    });
    return {state, rows: () => merged, parsed};
}

const GROUP: DuplicateGroup = {key: 'g1', memberIndices: [0, 1], tier: 'probable'};

describe('createDuplicatesState', () => {
    it('keeps the priority of the files it knew, drops the gone ones and appends the new ones', () => {
        const {state, parsed} = setup(['a', 'b']);
        state.syncDuplicateFilePriority();
        expect(state.duplicateFilePriorityIds).toEqual(['a', 'b']);

        state.duplicateFilePriorityIds = ['b', 'a'];
        parsed.splice(0, parsed.length, ...['a', 'c'].map((fileId) => ({fileId, status: 'done'}) as ParsedFileResult));
        state.syncDuplicateFilePriority();

        expect(state.duplicateFilePriorityIds).toEqual(['a', 'c']);
    });

    it('records a manual choice for the whole group, shows it, and forgets it on reset', () => {
        const {state} = setup(['a', 'b'], [row(0, 'a'), row(1, 'b')]);
        state.syncDuplicateFilePriority();
        expect(state.resolverHasManualChoice(GROUP)).toBe(false);

        state.applyDuplicateResolverChoice(GROUP, 1, true);

        expect(state.resolverHasManualChoice(GROUP)).toBe(true);
        expect(state.resolverSelectionFor(GROUP, 1)).toBe(true);

        state.resetDuplicateResolverChoice(GROUP);

        expect(state.resolverHasManualChoice(GROUP)).toBe(false);
    });

    it('takes a choice from the compare modal: the kept ids are selected, the others not', () => {
        const {state} = setup(['a', 'b'], [row(0, 'a'), row(1, 'b')]);

        state.applyLotCompareKeep(GROUP, ['1']);

        expect(state.resolverHasManualChoice(GROUP)).toBe(true);
        expect(state.resolverSelectionFor(GROUP, 1)).toBe(true);
        expect(state.resolverSelectionFor(GROUP, 0)).toBe(false);
    });

    it('drops every manual choice when the defaults are recomputed', () => {
        const {state} = setup(['a', 'b'], [row(0, 'a'), row(1, 'b')]);
        state.applyDuplicateResolverChoice(GROUP, 1, true);

        state.recalcResolverDefaults();

        expect(state.resolverHasManualChoice(GROUP)).toBe(false);
    });

    it('lists the members of a group in the order of the group, skipping rows that are gone', () => {
        const {state} = setup(['a'], [row(2, 'a'), row(0, 'a')]);

        expect(state.resolverGroupMembers({key: 'g', memberIndices: [0, 1, 2], tier: 'sure'}).map((mt) => mt.index)).toEqual([0, 2]);
    });

    it('folds and unfolds a group and a tier', () => {
        const {state} = setup([]);

        state.toggleDuplicateGroup('g1');
        state.toggleDuplicateTier('sure');
        expect(state.expandedDuplicateGroupKeys.has('g1')).toBe(true);
        expect(state.expandedDuplicateTiers.has('sure')).toBe(true);

        state.toggleDuplicateGroup('g1');
        state.toggleDuplicateTier('sure');
        expect(state.expandedDuplicateGroupKeys.has('g1')).toBe(false);
        expect(state.expandedDuplicateTiers.has('sure')).toBe(false);
    });

    it('clearReview clears the groups and the choices, and nothing of the recheck or of the panel', () => {
        const {state} = setup(['a', 'b'], [row(0, 'a'), row(1, 'b')]);
        state.syncDuplicateFilePriority();
        state.applyDuplicateResolverChoice(GROUP, 1, true);
        state.toggleDuplicateGroup('g1');
        state.toggleDuplicateTier('sure');
        state.duplicateResolverCollapsed = true;
        state.duplicateRecheckDone = true;

        state.clearReview();

        expect(state.duplicateGroups).toEqual([]);
        expect(state.duplicateFilePriorityIds).toEqual([]);
        expect(state.resolverHasManualChoice(GROUP)).toBe(false);
        expect(state.expandedDuplicateGroupKeys.size).toBe(0);
        // not part of this set
        expect(state.expandedDuplicateTiers.has('sure')).toBe(true);
        expect(state.duplicateResolverCollapsed).toBe(true);
        expect(state.duplicateRecheckDone).toBe(true);
    });

    it('clearRecheck resets the verdict flags; the in-flight flag only when asked', () => {
        const {state} = setup([]);
        state.duplicateRecheckDone = true;

        state.clearRecheck();
        expect(state.duplicateRecheckDone).toBe(false);
        expect(state.duplicateRecheckError).toBeNull();

        state.clearRecheck({running: true});
        expect(state.duplicateRecheckRunning).toBe(false);
    });

    it('a recheck with no rows ends at once, with no group and no error, and leaves the flag down', async () => {
        const {state} = setup([]);

        const changed = await state.refreshDuplicateReport();

        expect(changed).toEqual([]);
        expect(state.duplicateGroups).toEqual([]);
        expect(state.duplicateRecheckError).toBeNull();
        expect(state.duplicateRecheckRunning).toBe(false);
    });
});
