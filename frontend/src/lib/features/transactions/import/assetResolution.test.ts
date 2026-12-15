/**
 * The asset-resolution module of the import wizard: the merge of two archive assets from a card, and the refresh of the
 * catalogue candidates with its error and its guards.
 *
 * The wizard stays mounted while it is closed and answers arrive late, so every guard here is a user-visible promise:
 * an answer asked before a change of data, of account or of wizard never lands on what the user sees now.
 * No text is asserted: only state, calls and arguments.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';
import {groupSignature} from '$lib/features/assets/assetGrouping';
import type {AssetResolution} from '$lib/features/transactions/import/importTypes';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {createAssetResolution} from './assetResolution.svelte';

const getCandidates = vi.hoisted(() => vi.fn());
const refreshAllAssets = vi.hoisted(() => vi.fn());
const toastError = vi.hoisted(() => vi.fn());
vi.mock('$lib/api', () => ({zodiosApi: {get_asset_candidates_api_v1_brokers_import_asset_candidates_post: getCandidates}}));
vi.mock('$lib/stores/reference/assetStore', () => ({refreshAllAssets}));
vi.mock('$lib/stores/app/toastStore.svelte', () => ({toasts: {error: toastError, success: vi.fn()}}));

type Candidate = AssetResolution['candidates'][number];

const candidate = (asset_id: number, match_confidence: string, extra: Partial<Candidate> = {}): Candidate => ({asset_id, name: `Probe asset ${asset_id}`, symbol: null, isin: null, match_confidence, ...extra});

function resolution(fakeAssetId: number, overrides: Partial<AssetResolution> = {}): AssetResolution {
    const isin = `XXPROBE${Math.abs(fakeAssetId)}`;
    return {
        fakeAssetId,
        extractedSymbol: null,
        extractedIsin: isin,
        extractedName: `Probe security ${Math.abs(fakeAssetId)}`,
        candidates: [],
        resolvedAssetId: null,
        txCount: 1,
        sourceFiles: ['probe.csv'],
        notices: [],
        groupIsins: [isin],
        groupSymbols: [],
        groupNames: [],
        groupMembers: [{fakeAssetId, fileId: `probe-file-${Math.abs(fakeAssetId)}`, fileName: 'probe.csv', name: null, isin, symbol: null}],
        groupState: 'single',
        groupLinks: [],
        groupPrimaryIsin: false,
        groupPrimarySymbol: false,
        ...overrides,
    };
}

function deferred<T = void>() {
    let resolve!: (value: T) => void;
    let reject!: (reason: unknown) => void;
    const promise = new Promise<T>((res, rej) => {
        resolve = res;
        reject = rej;
    });
    return {promise, resolve, reject};
}

/** The shared state the module reads through its dependencies, so a test can move it mid-flight. */
function setup(initial: AssetResolution[]) {
    const env = {open: true, epoch: 0};
    const deps = {
        t: (key: string) => key,
        open: () => env.open,
        wizardDataEpoch: () => env.epoch,
        onBindingChanged: vi.fn(),
        reselectImportableRows: vi.fn(),
    };
    const module = createAssetResolution(deps);
    module.assetResolutions = initial;
    const byId = (id: number) => module.assetResolutions.find((r) => r.fakeAssetId === id)!;
    return {module, env, deps, byId};
}

beforeEach(() => {
    getCandidates.mockReset();
    refreshAllAssets.mockReset();
    refreshAllAssets.mockResolvedValue(undefined);
    toastError.mockReset();
    // Any earlier test that moved the account must not leak its generation into the next.
    transitionClientSession('probe-session-reset');
});

describe('createAssetResolution — merging two archive assets from a card', () => {
    const twoStrong = () => [candidate(11, 'exact'), candidate(22, 'high')];

    it('offers the asset the user is not keeping when the card is bound to one of the two', () => {
        const res = resolution(-1, {candidates: twoStrong(), resolvedAssetId: 11});
        const {module} = setup([res]);

        module.openMergeFromCard(res);
        expect(module.mergeSourceAsset?.id).toBe(22);

        module.closeMerge();
        const bound = {...res, resolvedAssetId: 22};
        module.openMergeFromCard(bound);
        expect(module.mergeSourceAsset?.id).toBe(11);
    });

    it('offers one of the two strong candidates when the card is bound to nothing', () => {
        const res = resolution(-1, {candidates: twoStrong(), resolvedAssetId: null});
        const {module} = setup([res]);

        module.openMergeFromCard(res);

        expect([11, 22]).toContain(module.mergeSourceAsset?.id);
    });

    it('offers the first strong candidate when the card is bound to an asset that is neither of the two', () => {
        const res = resolution(-1, {candidates: twoStrong(), resolvedAssetId: 99});
        const {module} = setup([res]);

        module.openMergeFromCard(res);

        expect(module.mergeSourceAsset?.id).toBe(11);
    });

    it('offers nothing when there is no second strong candidate', () => {
        const alone = resolution(-1, {candidates: [candidate(11, 'exact')], resolvedAssetId: 11});
        const withNameMatch = resolution(-2, {candidates: [candidate(11, 'exact'), candidate(22, 'medium')], resolvedAssetId: 11});
        const empty = resolution(-3, {candidates: []});
        const {module} = setup([alone, withNameMatch, empty]);

        for (const res of [alone, withNameMatch, empty]) {
            module.openMergeFromCard(res);
            expect(module.mergeSourceAsset).toBeNull();
        }
    });

    it('does not let a card with nothing to fold bind a later merge answer', async () => {
        const res = resolution(-1, {candidates: [candidate(11, 'exact')]});
        const {module, deps, byId} = setup([res]);
        module.openMergeFromCard(res);

        await module.onCardMerged(11);

        expect(byId(-1).resolvedAssetId).toBeNull();
        expect(deps.onBindingChanged).not.toHaveBeenCalled();
        expect(refreshAllAssets).not.toHaveBeenCalled();
        expect(getCandidates).not.toHaveBeenCalled();
    });

    it('names the offered asset by its name, then its ISIN, then its id', () => {
        const res = resolution(-1, {
            candidates: [candidate(11, 'exact'), {asset_id: 22, name: null as unknown as string, isin: 'XXPROBEISIN22', symbol: null, match_confidence: 'exact'}],
            resolvedAssetId: 11,
        });
        const noIsin = resolution(-2, {
            candidates: [candidate(11, 'exact'), {asset_id: 33, name: null as unknown as string, isin: null, symbol: null, match_confidence: 'exact'}],
            resolvedAssetId: 11,
        });
        const {module} = setup([res, noIsin]);

        module.openMergeFromCard(res);
        expect(module.mergeSourceAsset).toEqual({id: 22, display_name: 'XXPROBEISIN22'});

        module.openMergeFromCard(noIsin);
        expect(module.mergeSourceAsset).toEqual({id: 33, display_name: '#33'});

        module.openMergeFromCard({...res, resolvedAssetId: 22});
        expect(module.mergeSourceAsset).toEqual({id: 11, display_name: 'Probe asset 11'});
    });

    it('closeMerge forgets the offered asset and the card it came from', async () => {
        const res = resolution(-1, {candidates: twoStrong(), resolvedAssetId: 11});
        const {module, deps, byId} = setup([res]);
        module.openMergeFromCard(res);
        expect(module.mergeSourceAsset, 'precondition: an asset is on offer').not.toBeNull();

        module.closeMerge();
        expect(module.mergeSourceAsset).toBeNull();

        // The card is forgotten too: a merge answer arriving now binds nothing.
        await module.onCardMerged(22);
        expect(byId(-1).resolvedAssetId).toBe(res.resolvedAssetId);
        expect(deps.onBindingChanged).not.toHaveBeenCalled();
        expect(refreshAllAssets).not.toHaveBeenCalled();
    });

    describe('onCardMerged', () => {
        it('binds the card to the target by hand, clears the merge state and tells the wizard', async () => {
            const res = resolution(-1, {candidates: twoStrong(), resolvedAssetId: 11});
            const {module, deps, byId} = setup([res]);
            getCandidates.mockResolvedValue([]);
            module.openMergeFromCard(res);

            await module.onCardMerged(22);

            expect(byId(-1).resolvedAssetId).toBe(22);
            expect(byId(-1).selectionOrigin).toBe('manual');
            expect(module.mergeSourceAsset).toBeNull();
            expect(deps.onBindingChanged).toHaveBeenCalled();
            expect(deps.reselectImportableRows).toHaveBeenCalledTimes(1);
            expect(module.manualAssetSelections.get(groupSignature({members: res.groupMembers}))).toBe(22);
        });

        it('refreshes the candidates of that card only', async () => {
            const merged = resolution(-1, {candidates: twoStrong(), resolvedAssetId: 11, groupIsins: ['XXPROBEMERGED']});
            const other = resolution(-2, {candidates: [candidate(55, 'exact')], resolvedAssetId: 55, groupIsins: ['XXPROBEOTHER']});
            const {module, byId} = setup([merged, other]);
            getCandidates.mockResolvedValue([candidate(22, 'exact')]);
            module.openMergeFromCard(merged);

            await module.onCardMerged(22);

            expect(refreshAllAssets).toHaveBeenCalledTimes(1);
            expect(getCandidates.mock.calls.map((call) => call[0])).toEqual([{extracted_isin: 'XXPROBEMERGED'}]);
            expect(byId(-1).candidates.map((c) => c.asset_id)).toEqual([22]);
            expect(byId(-2)).toBe(other);
        });

        it('keeps the target the user merged into even when the catalogue now says something else', async () => {
            const res = resolution(-1, {candidates: twoStrong(), resolvedAssetId: 11});
            const {module, byId} = setup([res]);
            getCandidates.mockResolvedValue([candidate(77, 'exact')]);
            module.openMergeFromCard(res);

            await module.onCardMerged(22);

            expect(byId(-1).candidates.map((c) => c.asset_id)).toEqual([77]);
            expect(byId(-1).resolvedAssetId).toBe(22);
        });
    });
});

describe('createAssetResolution — refreshing the candidates', () => {
    const detail = (message: string) => ({response: {status: 500, data: {detail: message}}});

    describe('when the answer is an error', () => {
        it('reports the failure, raises one error toast and lets the wizard act again', async () => {
            const res = resolution(-1);
            const {module, byId} = setup([res]);
            refreshAllAssets.mockRejectedValue(detail('probe-catalogue-down'));

            const ok = await module.refreshCandidates();

            expect(ok).toBe(false);
            expect(module.candidatesError).toBe('probe-catalogue-down');
            expect(toastError).toHaveBeenCalledTimes(1);
            expect(toastError).toHaveBeenCalledWith('probe-catalogue-down');
            expect(module.candidatesRefreshing).toBe(false);
            expect(byId(-1)).toBe(res);
        });

        it('reports the failure of a candidates query the same way and applies nothing', async () => {
            const res = resolution(-1);
            const {module, byId} = setup([res]);
            getCandidates.mockRejectedValue(detail('probe-query-failed'));

            const ok = await module.refreshCandidates();

            expect(ok).toBe(false);
            expect(module.candidatesError).toBe('probe-query-failed');
            expect(toastError).toHaveBeenCalledWith('probe-query-failed');
            expect(module.candidatesRefreshing).toBe(false);
            expect(byId(-1).candidates).toEqual([]);
            expect(byId(-1).resolvedAssetId).toBeNull();
        });

        it('says the failure with the fallback when the error carries no message at all', async () => {
            const {module} = setup([resolution(-1)]);
            refreshAllAssets.mockRejectedValue(undefined);

            const ok = await module.refreshCandidates();

            expect(ok).toBe(false);
            expect(module.candidatesError).toBe('common.errorOccurred');
            expect(toastError).toHaveBeenCalledWith('common.errorOccurred');
        });

        it('works again after the failure: the error is cleared the moment the retry starts and the retry reports success', async () => {
            const res = resolution(-1);
            const {module, byId} = setup([res]);
            refreshAllAssets.mockRejectedValueOnce(detail('probe-catalogue-down'));
            await module.refreshCandidates();
            expect(module.candidatesError, 'precondition: the first try failed').not.toBeNull();

            let during: {error: string | null; refreshing: boolean} | null = null;
            refreshAllAssets.mockImplementationOnce(async () => {
                during = {error: module.candidatesError, refreshing: module.candidatesRefreshing};
            });
            getCandidates.mockResolvedValue([candidate(77, 'exact')]);

            const ok = await module.refreshCandidates();

            expect(during).toEqual({error: null, refreshing: true});
            expect(ok).toBe(true);
            expect(module.candidatesError).toBeNull();
            expect(module.candidatesRefreshing).toBe(false);
            expect(toastError).toHaveBeenCalledTimes(1);
            expect(byId(-1).candidates.map((c) => c.asset_id)).toEqual([77]);
            expect(byId(-1).resolvedAssetId).toBe(77);
        });

        it('retries from the whole list again, not from where it stopped', async () => {
            const first = resolution(-1, {groupIsins: ['XXPROBEONE']});
            const second = resolution(-2, {groupIsins: ['XXPROBETWO']});
            const {module} = setup([first, second]);
            getCandidates.mockRejectedValueOnce(detail('probe-query-failed'));
            await module.refreshCandidates();
            getCandidates.mockReset();
            getCandidates.mockResolvedValue([]);

            const ok = await module.refreshCandidates();

            expect(ok).toBe(true);
            // Nothing matched by ISIN, so the lookup falls through to the names: only the ISIN stage is compared here.
            const isinQueries = getCandidates.mock.calls.map((call) => call[0].extracted_isin).filter(Boolean);
            expect([...isinQueries].sort()).toEqual(['XXPROBEONE', 'XXPROBETWO']);
        });
    });

    describe('what is applied on success', () => {
        it('has nothing to ask and nothing to report when there is no card', async () => {
            const {module} = setup([]);

            const ok = await module.refreshCandidates();

            expect(ok).toBe(true);
            expect(refreshAllAssets).not.toHaveBeenCalled();
            expect(getCandidates).not.toHaveBeenCalled();
        });

        it('tells the wizard when the unique candidate binds a card, and leaves a manual choice alone', async () => {
            const auto = resolution(-1, {groupIsins: ['XXPROBEAUTO']});
            const manual = resolution(-2, {groupIsins: ['XXPROBEMANUAL'], resolvedAssetId: 5, selectionOrigin: 'manual'});
            const {module, deps, byId} = setup([auto, manual]);
            getCandidates.mockResolvedValue([candidate(77, 'exact')]);

            const ok = await module.refreshCandidates();

            expect(ok).toBe(true);
            expect(byId(-1).resolvedAssetId).toBe(77);
            expect(byId(-2).resolvedAssetId).toBe(5);
            expect(byId(-2).candidates.map((c) => c.asset_id)).toEqual([77]);
            expect(deps.onBindingChanged).toHaveBeenCalledTimes(1);
        });
    });

    describe('guards: an answer asked before a change is dropped', () => {
        it('drops the answer after invalidate(), shows nothing and leaves the wizard idle', async () => {
            const res = resolution(-1);
            const {module, byId} = setup([res]);
            const gate = deferred();
            refreshAllAssets.mockReturnValue(gate.promise);

            const pending = module.refreshCandidates();
            expect(module.candidatesRefreshing, 'precondition: in flight').toBe(true);
            module.invalidate();
            expect(module.candidatesRefreshing).toBe(false);
            gate.resolve();

            expect(await pending).toBe(false);
            expect(getCandidates).not.toHaveBeenCalled();
            expect(byId(-1)).toBe(res);
            expect(module.candidatesRefreshing).toBe(false);
            expect(module.candidatesError).toBeNull();
        });

        it('shows no error and no toast for a failure that arrives after invalidate()', async () => {
            const {module} = setup([resolution(-1)]);
            const gate = deferred();
            refreshAllAssets.mockReturnValue(gate.promise);

            const pending = module.refreshCandidates();
            module.invalidate();
            gate.reject(detail('probe-too-late'));

            expect(await pending).toBe(false);
            expect(module.candidatesError).toBeNull();
            expect(toastError).not.toHaveBeenCalled();
            expect(module.candidatesRefreshing).toBe(false);
        });

        it('invalidate() also clears an error that is on screen', async () => {
            const {module} = setup([resolution(-1)]);
            refreshAllAssets.mockRejectedValue(detail('probe-catalogue-down'));
            await module.refreshCandidates();
            expect(module.candidatesError, 'precondition').not.toBeNull();

            module.invalidate();

            expect(module.candidatesError).toBeNull();
            expect(module.candidatesRefreshing).toBe(false);
        });

        it('drops the answer when the wizard was closed meanwhile', async () => {
            const res = resolution(-1);
            const {module, env, byId} = setup([res]);
            const gate = deferred();
            refreshAllAssets.mockReturnValue(gate.promise);

            const pending = module.refreshCandidates();
            env.open = false;
            gate.resolve();

            expect(await pending).toBe(false);
            expect(getCandidates).not.toHaveBeenCalled();
            expect(byId(-1)).toBe(res);
        });

        it('drops the answer when what the wizard holds changed meanwhile', async () => {
            const res = resolution(-1);
            const {module, env, byId} = setup([res]);
            const gate = deferred();
            refreshAllAssets.mockReturnValue(gate.promise);

            const pending = module.refreshCandidates();
            env.epoch += 1;
            gate.resolve();

            expect(await pending).toBe(false);
            expect(getCandidates).not.toHaveBeenCalled();
            expect(byId(-1)).toBe(res);
        });

        it('drops the answer, and the error, when another account signed in meanwhile', async () => {
            const res = resolution(-1);
            const {module, byId} = setup([res]);
            const gate = deferred();
            refreshAllAssets.mockReturnValue(gate.promise);

            const pending = module.refreshCandidates();
            transitionClientSession('probe-session-other');
            gate.resolve();
            expect(await pending).toBe(false);
            expect(getCandidates).not.toHaveBeenCalled();
            expect(byId(-1)).toBe(res);

            const failing = deferred();
            refreshAllAssets.mockReturnValue(failing.promise);
            const failed = module.refreshCandidates();
            transitionClientSession('probe-session-third');
            failing.reject(detail('probe-too-late'));
            expect(await failed).toBe(false);
            expect(module.candidatesError).toBeNull();
            expect(toastError).not.toHaveBeenCalled();
        });

        it('stops asking the catalogue as soon as the wizard closes in the middle of the queries', async () => {
            const cards = [resolution(-1, {groupIsins: ['XXPROBEONE']}), resolution(-2, {groupIsins: ['XXPROBETWO']})];
            const {module, env} = setup(cards);
            const gate = deferred<Candidate[]>();
            getCandidates.mockReturnValue(gate.promise);

            const pending = module.refreshCandidates();
            await vi.waitFor(() => expect(getCandidates).toHaveBeenCalled());
            const asked = getCandidates.mock.calls.length;
            env.open = false;
            gate.resolve([candidate(77, 'exact')]);

            expect(await pending).toBe(false);
            expect(getCandidates.mock.calls.length).toBe(asked);
            expect(module.assetResolutions.every((r) => r.resolvedAssetId === null && r.candidates.length === 0)).toBe(true);
        });

        it('lets only the newest refresh land when two overlap', async () => {
            const res = resolution(-1);
            const {module, byId} = setup([res]);
            const slow = deferred();
            refreshAllAssets.mockReturnValueOnce(slow.promise);
            refreshAllAssets.mockResolvedValueOnce(undefined);
            getCandidates.mockResolvedValue([candidate(77, 'exact')]);

            const older = module.refreshCandidates();
            const newer = module.refreshCandidates();
            expect(await newer).toBe(true);
            expect(byId(-1).resolvedAssetId).toBe(77);
            const callsAfterNewer = getCandidates.mock.calls.length;

            slow.resolve();

            expect(await older).toBe(false);
            expect(getCandidates.mock.calls.length).toBe(callsAfterNewer);
            expect(module.candidatesRefreshing).toBe(false);
        });
    });
});
