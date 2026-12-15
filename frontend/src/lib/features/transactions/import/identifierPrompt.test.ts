/**
 * The choice of the primary code before an asset is created (`startCreateAsset` / `confirmCreatePrimary`).
 *
 * A unified group can carry two ISINs (or two tickers): picking one by position would be a coin toss, so the
 * question is asked before the creation form opens. These tests pin which code is asked about, in which order, what
 * is recorded for the form, and what is forgotten afterwards. No text is asserted: only state and calls.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';
import type {AssetResolution} from '$lib/features/transactions/import/importTypes';
import {createIdentifierPrompt} from './identifierPrompt.svelte';

const patchAssets = vi.hoisted(() => vi.fn());
const refreshAllAssets = vi.hoisted(() => vi.fn());
const getAssetInfo = vi.hoisted(() => vi.fn());
vi.mock('$lib/api', () => ({zodiosApi: {patch_assets_bulk_api_v1_assets_patch: patchAssets}}));
vi.mock('$lib/stores/reference/assetStore', () => ({refreshAllAssets, getAssetInfo}));
vi.mock('$lib/stores/app/toastStore.svelte', () => ({toasts: {success: vi.fn(), error: vi.fn()}}));

function resolution(fakeAssetId: number, overrides: Partial<AssetResolution> = {}): AssetResolution {
    return {
        fakeAssetId,
        extractedSymbol: null,
        extractedIsin: null,
        extractedName: 'Probe Security',
        candidates: [],
        resolvedAssetId: null,
        txCount: 1,
        sourceFiles: ['probe.csv'],
        notices: [],
        groupIsins: [],
        groupSymbols: [],
        groupNames: ['Probe Security'],
        groupMembers: [],
        groupState: 'single',
        groupLinks: [],
        groupPrimaryIsin: false,
        groupPrimarySymbol: false,
        ...overrides,
    };
}

const ISIN_A = 'XXPROBE000A1';
const ISIN_B = 'XXPROBE000B9';
const SYM_A = 'PRBA';
const SYM_B = 'PRBB';

function setup(resolutions: AssetResolution[]) {
    const deps = {
        t: (key: string) => key,
        assetResolutions: () => resolutions,
        resolveAsset: vi.fn(),
        clearResolution: vi.fn(),
        refreshCandidates: vi.fn(async () => true),
    };
    return {prompt: createIdentifierPrompt(deps), deps};
}

describe('createIdentifierPrompt — the primary code before creating an asset', () => {
    beforeEach(() => {
        patchAssets.mockReset();
        refreshAllAssets.mockReset();
        getAssetInfo.mockReset();
    });

    describe('startCreateAsset', () => {
        it('asks nothing when the group carries at most one code of each kind', () => {
            const res = resolution(-1, {groupIsins: [ISIN_A], groupSymbols: [SYM_A]});
            const {prompt} = setup([res]);

            prompt.startCreateAsset(res);

            expect(prompt.createAssetForFakeId).toBe(-1);
            expect(prompt.createPrimaryPending).toBeNull();
            expect(prompt.createPrimaryIsin).toBeNull();
            expect(prompt.createPrimarySymbol).toBeNull();
        });

        it('asks the ISIN first when the group holds two, proposing the first as the answer', () => {
            const res = resolution(-1, {groupIsins: [ISIN_A, ISIN_B], groupSymbols: [SYM_A, SYM_B]});
            const {prompt} = setup([res]);

            prompt.startCreateAsset(res);

            expect(prompt.createPrimaryPending).toBe('identifier_isin');
            expect(prompt.identifierPromptPrimary).toBe(ISIN_A);
            // Nothing is decided until the user confirms.
            expect(prompt.createPrimaryIsin).toBeNull();
            expect(prompt.createPrimarySymbol).toBeNull();
        });

        it('asks the ticker when only the tickers are contested', () => {
            const res = resolution(-1, {groupIsins: [ISIN_A], groupSymbols: [SYM_A, SYM_B]});
            const {prompt} = setup([res]);

            prompt.startCreateAsset(res);

            expect(prompt.createPrimaryPending).toBe('identifier_ticker');
            expect(prompt.identifierPromptPrimary).toBe(SYM_A);
        });

        it('does not ask again the ISIN the user already elected on the unification step', () => {
            const res = resolution(-1, {groupIsins: [ISIN_A, ISIN_B], groupPrimaryIsin: true});
            const {prompt} = setup([res]);

            prompt.startCreateAsset(res);

            expect(prompt.createPrimaryPending).toBeNull();
        });

        it('skips an elected ISIN but still asks the ticker if that one is contested and not elected', () => {
            const res = resolution(-1, {groupIsins: [ISIN_A, ISIN_B], groupPrimaryIsin: true, groupSymbols: [SYM_A, SYM_B]});
            const {prompt} = setup([res]);

            prompt.startCreateAsset(res);

            expect(prompt.createPrimaryPending).toBe('identifier_ticker');
            expect(prompt.identifierPromptPrimary).toBe(SYM_A);
        });

        it('asks nothing when both kinds were elected on the unification step', () => {
            const res = resolution(-1, {groupIsins: [ISIN_A, ISIN_B], groupPrimaryIsin: true, groupSymbols: [SYM_A, SYM_B], groupPrimarySymbol: true});
            const {prompt} = setup([res]);

            prompt.startCreateAsset(res);

            expect(prompt.createPrimaryPending).toBeNull();
        });

        it('forgets what an earlier resolution had decided', () => {
            const first = resolution(-1, {groupIsins: [ISIN_A, ISIN_B]});
            const second = resolution(-2, {groupIsins: [ISIN_A]});
            const {prompt} = setup([first, second]);
            prompt.startCreateAsset(first);
            prompt.identifierPromptPrimary = ISIN_B;
            prompt.confirmCreatePrimary();
            expect(prompt.createPrimaryIsin, 'precondition: the first answer is recorded').toBe(ISIN_B);

            prompt.startCreateAsset(second);

            expect(prompt.createAssetForFakeId).toBe(-2);
            expect(prompt.createPrimaryIsin).toBeNull();
            expect(prompt.createPrimarySymbol).toBeNull();
            expect(prompt.createPrimaryPending).toBeNull();
        });
    });

    describe('confirmCreatePrimary', () => {
        it('records the code the user picked, not the one proposed', () => {
            const res = resolution(-1, {groupIsins: [ISIN_A, ISIN_B]});
            const {prompt} = setup([res]);
            prompt.startCreateAsset(res);
            prompt.identifierPromptPrimary = ISIN_B;

            prompt.confirmCreatePrimary();

            expect(prompt.createPrimaryIsin).toBe(ISIN_B);
            expect(prompt.createPrimarySymbol).toBeNull();
            expect(prompt.createPrimaryPending).toBeNull();
        });

        it('records the proposed ISIN when the user accepts it as it is', () => {
            const res = resolution(-1, {groupIsins: [ISIN_A, ISIN_B]});
            const {prompt} = setup([res]);
            prompt.startCreateAsset(res);

            prompt.confirmCreatePrimary();

            expect(prompt.createPrimaryIsin).toBe(ISIN_A);
        });

        it('moves on to the contested ticker after the ISIN, keeping the ISIN answer', () => {
            const res = resolution(-1, {groupIsins: [ISIN_A, ISIN_B], groupSymbols: [SYM_A, SYM_B]});
            const {prompt} = setup([res]);
            prompt.startCreateAsset(res);
            prompt.identifierPromptPrimary = ISIN_B;

            prompt.confirmCreatePrimary();

            expect(prompt.createPrimaryIsin).toBe(ISIN_B);
            expect(prompt.createPrimaryPending).toBe('identifier_ticker');
            expect(prompt.identifierPromptPrimary, 'the ticker question starts from the first ticker, not the ISIN').toBe(SYM_A);
            expect(prompt.createPrimarySymbol).toBeNull();

            prompt.identifierPromptPrimary = SYM_B;
            prompt.confirmCreatePrimary();

            expect(prompt.createPrimaryIsin).toBe(ISIN_B);
            expect(prompt.createPrimarySymbol).toBe(SYM_B);
            expect(prompt.createPrimaryPending).toBeNull();
        });

        it('does not chain to the ticker when the ticker was already elected', () => {
            const res = resolution(-1, {groupIsins: [ISIN_A, ISIN_B], groupSymbols: [SYM_A, SYM_B], groupPrimarySymbol: true});
            const {prompt} = setup([res]);
            prompt.startCreateAsset(res);

            prompt.confirmCreatePrimary();

            expect(prompt.createPrimaryIsin).toBe(ISIN_A);
            expect(prompt.createPrimaryPending).toBeNull();
            expect(prompt.createPrimarySymbol).toBeNull();
        });

        it('does not chain to the ticker when only one is known', () => {
            const res = resolution(-1, {groupIsins: [ISIN_A, ISIN_B], groupSymbols: [SYM_A]});
            const {prompt} = setup([res]);
            prompt.startCreateAsset(res);

            prompt.confirmCreatePrimary();

            expect(prompt.createPrimaryPending).toBeNull();
            expect(prompt.createPrimarySymbol).toBeNull();
        });

        it('records only the ticker when only the ticker was contested', () => {
            const res = resolution(-1, {groupIsins: [ISIN_A], groupSymbols: [SYM_A, SYM_B]});
            const {prompt} = setup([res]);
            prompt.startCreateAsset(res);
            prompt.identifierPromptPrimary = SYM_B;

            prompt.confirmCreatePrimary();

            expect(prompt.createPrimarySymbol).toBe(SYM_B);
            expect(prompt.createPrimaryIsin).toBeNull();
            expect(prompt.createPrimaryPending).toBeNull();
        });

        it('records nothing when no question is pending', () => {
            const res = resolution(-1, {groupIsins: [ISIN_A], groupSymbols: [SYM_A]});
            const {prompt} = setup([res]);
            prompt.startCreateAsset(res);
            prompt.identifierPromptPrimary = ISIN_B;

            prompt.confirmCreatePrimary();

            expect(prompt.createPrimaryIsin).toBeNull();
            expect(prompt.createPrimarySymbol).toBeNull();
            expect(prompt.createPrimaryPending).toBeNull();
        });
    });

    describe('what leaves the module', () => {
        it('sends nothing to the API and leaves the binding alone while the primary is chosen', () => {
            const res = resolution(-1, {groupIsins: [ISIN_A, ISIN_B], groupSymbols: [SYM_A, SYM_B]});
            const {prompt, deps} = setup([res]);

            prompt.startCreateAsset(res);
            prompt.confirmCreatePrimary();
            prompt.confirmCreatePrimary();

            expect(patchAssets).not.toHaveBeenCalled();
            expect(refreshAllAssets).not.toHaveBeenCalled();
            expect(deps.resolveAsset).not.toHaveBeenCalled();
            expect(deps.clearResolution).not.toHaveBeenCalled();
            expect(deps.refreshCandidates).not.toHaveBeenCalled();
        });

        it('reset forgets the target, the pending question and both answers', () => {
            const res = resolution(-1, {groupIsins: [ISIN_A, ISIN_B], groupSymbols: [SYM_A, SYM_B]});
            const {prompt} = setup([res]);
            prompt.startCreateAsset(res);
            prompt.confirmCreatePrimary();
            prompt.confirmCreatePrimary();
            expect(prompt.createPrimaryIsin, 'precondition: both answers were recorded').toBe(ISIN_A);
            expect(prompt.createPrimarySymbol).toBe(SYM_A);

            prompt.reset();

            expect(prompt.createAssetForFakeId).toBeNull();
            expect(prompt.createPrimaryPending).toBeNull();
            expect(prompt.createPrimaryIsin).toBeNull();
            expect(prompt.createPrimarySymbol).toBeNull();
        });

        it('reset in the middle of the question drops it', () => {
            const res = resolution(-1, {groupIsins: [ISIN_A, ISIN_B]});
            const {prompt} = setup([res]);
            prompt.startCreateAsset(res);
            expect(prompt.createPrimaryPending, 'precondition').toBe('identifier_isin');

            prompt.reset();
            prompt.confirmCreatePrimary();

            expect(prompt.createPrimaryPending).toBeNull();
            expect(prompt.createPrimaryIsin).toBeNull();
        });
    });
});
