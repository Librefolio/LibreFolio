// @vitest-environment jsdom
/**
 * AssetModal — the enrichers (plan 68, E8a): the «Arricchitori» button beside «Chiedi al Provider», the line that says
 * what «Riconosci» found, the enrichers' window over the asset window, and the list saved with the asset.
 *
 * Pinned (PROF, rounds 18, 21, 28 and 40):
 * - at creation «Riconosci» starts by itself with a whole ISIN in the form (prefilled or typed), asked with the asset's
 *   type, its identifiers and its price provider; without one it asks nothing; in edit mode it never starts;
 * - the button counts the enrichers chosen; the line says found / searching / refused (`data-state`);
 * - what «Riconosci» proposes is the list until the user applies one of their own from the window; after that a new
 *   answer changes nothing;
 * - «Crea Asset» sends the list (`enrichers`, in its order); answers still in flight are dropped (no background work);
 * - an edit sends `enrichers` only when the list changed (absent means unchanged);
 * - the window gets the asset, the list, the answers and the codes still asked, and hands the list back (`onapply`);
 * - E6c: opened with `enrichersOnOpen` (the «Configura» of the «Profilo» tab), the enrichers' window is already on top;
 *   opened without it, it is not, even right after a window opened with it.
 *
 * How it is tested: the real asset window, real i18n; the API a spy per method (as `AssetModal.test.ts`); «Riconosci»'s
 * stream (`recognizeStream`) faked; the enrichers' window stood in by a recorder of its props.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';

const stream = vi.hoisted(() => ({recognizeEnrichers: vi.fn()}));
vi.mock('./enrichers/recognizeStream', () => stream);

const windowStandIn = vi.hoisted(() => {
    const mounts: Array<Record<string, unknown>> = [];
    function AssetEnrichersModalStandIn(anchor: ChildNode, props: Record<string, unknown>): void {
        const element = document.createElement('div');
        element.setAttribute('data-testid', 'stand-in-enrichers-window');
        anchor.before(element);
        mounts.push(props);
    }
    return {mounts, AssetEnrichersModalStandIn};
});
const searchStandIn = vi.hoisted(() => {
    const mounts: Array<Record<string, unknown>> = [];
    function AssetSearchAutocompleteStandIn(_anchor: ChildNode, props: Record<string, unknown>): void {
        mounts.push(props);
    }
    return {mounts, AssetSearchAutocompleteStandIn};
});
vi.mock('./AssetSearchAutocomplete.svelte', () => ({default: searchStandIn.AssetSearchAutocompleteStandIn}));
vi.mock('./enrichers/AssetEnrichersModal.svelte', () => ({default: windowStandIn.AssetEnrichersModalStandIn}));

vi.mock('$lib/api', async () => {
    const {schemas} = await import('$lib/api/generated');
    const cache = new Map<string, ReturnType<typeof vi.fn>>();
    const zodiosApi = new Proxy(
        {},
        {
            get(_t, prop: string) {
                if (!cache.has(prop))
                    cache.set(
                        prop,
                        vi.fn(async () => undefined),
                    );
                return cache.get(prop);
            },
        },
    );
    return {zodiosApi, schemas, ApiError: class ApiError extends Error {}, axiosInstance: {}};
});
vi.mock('$lib/utils/providerHelpers', () => ({
    ensureAssetProvidersCached: vi.fn(() => Promise.resolve()),
    getAssetProviderName: vi.fn((c: string) => c),
    getAssetProviderIconUrl: vi.fn(() => null),
    isParametricProvider: vi.fn(() => false),
    getAssetProviderAcceptedTypes: vi.fn(() => ['TICKER', 'ISIN']),
    getAssetProviderParamKeys: vi.fn(() => ['mic']),
}));
vi.mock('$lib/stores/app/toastStore.svelte', () => ({toasts: {success: vi.fn(), error: vi.fn(), warning: vi.fn(), info: vi.fn()}}));
vi.mock('$lib/stores/reference/assetStore', () => ({mergeAssets: vi.fn(), ensureAssetsLoaded: vi.fn(async () => {}), invalidateAfterMutation: vi.fn(), loadAssetCatalogue: vi.fn(async () => [])}));

import {fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {zodiosApi} from '$lib/api';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import AssetModal from './AssetModal.svelte';
import type {RecognizeEvent, RecognizeOutcome, RecognizeRequest} from './enrichers/recognizeStream';

type Call = {request: RecognizeRequest; onEvent: (event: RecognizeEvent) => void; signal: AbortSignal; finish: (outcome: RecognizeOutcome) => void};
let calls: Call[] = [];

const ISIN = 'IE00BK5BQT80';
const JUSTETF = {identifier_type: 'ISIN', identifier: ISIN};
const YAHOO = {identifier_type: 'TICKER', identifier: 'VWCE.DE'};
const ESMA = {identifier_type: 'ISIN', identifier: ISIN};
const PREFILL = {display_name: 'Vanguard FTSE All-World', asset_type: 'ETF', currency: 'EUR', identifier_isin: ISIN};
const found = (code: string, binding: {identifier_type: string; identifier: string}) => ({event: 'enricher_result' as const, code, ...binding, status: 'found', name: `${code} name`, page_url: null, identifiers: {}, conflicts: {}, error: null});
const done = (order: string[]) => ({event: 'done' as const, found_order: order, default_order: order, identifiers: {ISIN}});

const createFn = () => vi.mocked(zodiosApi.create_assets_bulk_api_v1_assets_post as never) as ReturnType<typeof vi.fn>;
const patchFn = () => vi.mocked(zodiosApi.patch_assets_bulk_api_v1_assets_patch as never) as ReturnType<typeof vi.fn>;
const button = () => screen.getByTestId('asset-modal-enrichers');
const banner = () => screen.queryByTestId('asset-modal-enrichers-banner');
const lastWindow = () => windowStandIn.mounts.at(-1) as Record<string, unknown> & {onapply: (config: Record<string, unknown>) => void; oncancel: () => void};

async function answer(call: Call, events: RecognizeEvent[], outcome: RecognizeOutcome = {kind: 'done', done: null}) {
    for (const event of events) call.onEvent(event);
    call.finish(outcome);
    await new Promise((resolve) => setTimeout(resolve, 0));
}

/** The enrichers' list lasts the session (PERF-1): every case starts on an account of its own, so on its own catalogue. */
let accounts = 0;
const nextAccount = () => transitionClientSession(`asset-modal-enrichers-${++accounts}`);

beforeEach(async () => {
    await setupI18n();
    vi.clearAllMocks();
    nextAccount();
    calls = [];
    windowStandIn.mounts.length = 0;
    searchStandIn.mounts.length = 0;
    stream.recognizeEnrichers.mockReset().mockImplementation((request: RecognizeRequest, options: {onEvent: (event: RecognizeEvent) => void; signal: AbortSignal}) => new Promise<RecognizeOutcome>((finish) => calls.push({request, onEvent: options.onEvent, signal: options.signal, finish})));
    vi.mocked(zodiosApi.list_providers_api_v1_assets_provider_get).mockResolvedValue([]);
    vi.mocked(zodiosApi.list_currencies_api_v1_utilities_currencies_get).mockResolvedValue({items: []});
    vi.mocked(zodiosApi.list_enrichers_api_v1_assets_enrichers_get as never as ReturnType<typeof vi.fn>).mockResolvedValue({enrichers: [], default_order: {}});
    vi.mocked(zodiosApi.profile_catalogue_api_v1_assets_profile_catalogue_get as never as ReturnType<typeof vi.fn>).mockResolvedValue({voices: []});
    // At creation a settled list starts the automatic «Chiedi» (E8b2): an answer with nothing in it fills nothing
    vi.mocked(zodiosApi.ask_profile_api_v1_assets_profile_ask_post as never as ReturnType<typeof vi.fn>).mockResolvedValue({voices: {}, outcomes: []});
    vi.stubGlobal(
        'fetch',
        vi.fn<typeof fetch>(async () => new Response(null, {status: 503})),
    );
});

afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
});

describe('at creation, «Riconosci» by itself', () => {
    it('starts with a prefilled ISIN, proposes what it found, and the creation sends it in its order', async () => {
        createFn().mockResolvedValue({results: [{success: true, asset_id: 42}]} as never);
        const oncreated = vi.fn();
        render(AssetModal, {open: true, editMode: false, prefillData: PREFILL, initialNoProvider: true, oncreated});
        await waitFor(() => expect(calls).toHaveLength(1));
        expect(calls[0].request).toEqual({asset_type: 'ETF', identifiers: {ISIN}, price_provider_code: null, seeds: []});
        expect(banner()).toHaveAttribute('data-state', 'running');

        await answer(calls[0], [found('esma', ESMA), found('justetf', JUSTETF), done(['justetf', 'esma'])]);
        await waitFor(() => expect(button()).toHaveAttribute('data-count', '2'));
        expect(banner()).toHaveAttribute('data-state', 'found');

        await fireEvent.click(screen.getByTestId('asset-modal-save'));
        await waitFor(() => expect(createFn()).toHaveBeenCalled());
        const sent = (createFn().mock.calls[0][0] as Array<Record<string, unknown>>)[0];
        expect(Object.keys(sent.enrichers as object)).toEqual(['justetf', 'esma']);
        expect(sent.enrichers).toEqual({justetf: JUSTETF, esma: ESMA});
        // 87 B7: the creation saved enrichers, so the list realigns too
        await waitFor(() => expect(oncreated).toHaveBeenCalledWith(42, {syncing: false, enrichersSaved: true}));
    });

    it('never puts in by itself one found by a ticker alone (ENR-1, R2): the creation sends the others', async () => {
        createFn().mockResolvedValue({results: [{success: true, asset_id: 44}]} as never);
        render(AssetModal, {open: true, editMode: false, prefillData: PREFILL, initialNoProvider: true, oncreated: vi.fn()});
        await waitFor(() => expect(calls).toHaveLength(1));

        await answer(calls[0], [found('yahoo_finance', YAHOO), found('justetf', JUSTETF), done(['justetf', 'yahoo_finance'])]);
        await waitFor(() => expect(banner()).toHaveAttribute('data-state', 'found'));
        expect(button()).toHaveAttribute('data-count', '1');

        await fireEvent.click(screen.getByTestId('asset-modal-save'));
        await waitFor(() => expect(createFn()).toHaveBeenCalled());
        const sent = (createFn().mock.calls[0][0] as Array<Record<string, unknown>>)[0];
        expect(sent.enrichers).toEqual({justetf: JUSTETF});
    });

    it('asks nothing without an ISIN, and sends no enrichers', async () => {
        createFn().mockResolvedValue({results: [{success: true, asset_id: 43}]} as never);
        render(AssetModal, {open: true, editMode: false, prefillData: {...PREFILL, identifier_isin: null, identifier_ticker: 'VWCE'}, initialNoProvider: true, oncreated: vi.fn()});
        await waitFor(() => expect(button()).toHaveAttribute('data-count', '0'));
        expect(calls).toHaveLength(0);
        expect(banner()).toBeNull();
        await fireEvent.click(screen.getByTestId('asset-modal-save'));
        await waitFor(() => expect(createFn()).toHaveBeenCalled());
        expect((createFn().mock.calls[0][0] as Array<Record<string, unknown>>)[0]).not.toHaveProperty('enrichers');
    });

    it('says a refusal for too many requests', async () => {
        render(AssetModal, {open: true, editMode: false, prefillData: PREFILL, initialNoProvider: true, oncreated: vi.fn()});
        await waitFor(() => expect(calls).toHaveLength(1));
        await answer(calls[0], [], {kind: 'refused', retryAfter: 30});
        await waitFor(() => expect(banner()).toHaveAttribute('data-state', 'refused'));
    });

    it('keeps the list the user applied from the window, whatever answers later', async () => {
        render(AssetModal, {open: true, editMode: false, prefillData: PREFILL, initialNoProvider: true, oncreated: vi.fn()});
        await waitFor(() => expect(calls).toHaveLength(1));
        await fireEvent.click(button());
        await waitFor(() => expect(windowStandIn.mounts.length).toBeGreaterThan(0));
        expect(lastWindow().asset).toEqual({name: PREFILL.display_name, assetType: 'ETF', identifiers: {ISIN}});
        lastWindow().onapply({yahoo_finance: YAHOO});
        await waitFor(() => expect(button()).toHaveAttribute('data-count', '1'));

        await answer(calls[0], [found('justetf', JUSTETF), found('yahoo_finance', YAHOO), done(['justetf', 'yahoo_finance'])]);
        await new Promise((resolve) => setTimeout(resolve, 0));
        expect(button()).toHaveAttribute('data-count', '1');
    });

    it('an ISIN the search suggested asks «Riconosci» once, and what it finds stays out of the list the user applied (ENR-3, R7)', async () => {
        render(AssetModal, {open: true, editMode: false, prefillData: {...PREFILL, identifier_isin: null}, initialNoProvider: true, oncreated: vi.fn()});
        await fireEvent.click(button());
        await waitFor(() => expect(windowStandIn.mounts.length).toBeGreaterThan(0));
        expect(calls).toHaveLength(0);
        const apply = lastWindow().onapply as unknown as (config: Record<string, unknown>, extras: {identifiers: Record<string, string>}) => void;
        apply({justetf: JUSTETF}, {identifiers: {ISIN}});
        await waitFor(() => expect(button()).toHaveAttribute('data-count', '1'));

        // The suggested ISIN is a whole ISIN in the form: one question
        await waitFor(() => expect(calls).toHaveLength(1));
        expect(calls[0].request.identifiers).toEqual({ISIN});
        await answer(calls[0], [found('justetf', JUSTETF), found('esma', ESMA), done(['justetf', 'esma'])]);
        await new Promise((resolve) => setTimeout(resolve, 0));
        expect(button(), 'the list was applied: what is found later waits in «Non in elenco»').toHaveAttribute('data-count', '1');

        // The same ISIN again asks nothing
        await fireEvent.click(button());
        await waitFor(() => expect(windowStandIn.mounts.length).toBeGreaterThan(1));
        (lastWindow().onapply as unknown as typeof apply)({justetf: JUSTETF}, {identifiers: {ISIN}});
        await new Promise((resolve) => setTimeout(resolve, 0));
        expect(calls).toHaveLength(1);
    });

    it('drops the answers in flight when the window closes', async () => {
        const view = render(AssetModal, {open: true, editMode: false, prefillData: PREFILL, initialNoProvider: true, oncreated: vi.fn()});
        await waitFor(() => expect(calls).toHaveLength(1));
        await view.rerender({open: false, editMode: false, prefillData: PREFILL, initialNoProvider: true, oncreated: vi.fn()});
        await waitFor(() => expect(calls[0].signal.aborted).toBe(true));
    });
});

const SWDA = {display_name: 'iShares Core MSCI World', asset_type: 'ETF', currency: 'EUR'};
const PICK = {...SWDA, provider_code: 'yfinance', identifier: 'SWDA.MI', identifier_type: 'TICKER', provider_params: {mic: 'XMIL'}};
const SEED = {code: 'yfinance', identifier_type: 'TICKER', identifier: 'SWDA.MI', params: {mic: 'XMIL'}};
const info = (code: string, accepted: string[]) => ({code, name: code, icon: null, help_url: null, accepted_identifier_types: accepted, params_schema: [], supports_search: false, voices: {ETF: ['ter']}, default_priority: {ETF: 10}, configured: true, missing_settings: []});
const catalogue = (...codes: string[]) => vi.mocked(zodiosApi.list_enrichers_api_v1_assets_enrichers_get as never as ReturnType<typeof vi.fn>).mockResolvedValue({enrichers: codes.map((code) => info(code, ['TICKER', 'ISIN'])), default_order: {}});

/** The user picks a search result: the price assignment is in the form, as the search's `onselect` sets it. */
async function pickPrice() {
    await waitFor(() => expect(searchStandIn.mounts.length).toBeGreaterThan(0));
    (searchStandIn.mounts.at(-1) as {onselect: (result: unknown) => void}).onselect(PICK);
    await new Promise((resolve) => setTimeout(resolve, 0));
}
const lastCall = () => calls.at(-1) as Call;

describe('the price assignment as a seed (ENR-2)', () => {
    it('the request carries the price assignment as a seed, params included', async () => {
        render(AssetModal, {open: true, editMode: false, prefillData: {...SWDA, identifier_isin: ISIN}, oncreated: vi.fn()});
        await waitFor(() => expect(calls).toHaveLength(1));
        expect(calls[0].request.seeds).toEqual([]);
        await pickPrice();
        await waitFor(() => expect(lastCall().request.seeds).toHaveLength(1));
        expect(lastCall().request).toMatchObject({asset_type: 'ETF', price_provider_code: 'yfinance'});
        expect(lastCall().request.seeds?.[0]).toMatchObject({code: 'yfinance', identifier_type: 'TICKER', identifier: 'SWDA.MI', params: {mic: 'XMIL'}});
        expect(calls[0].signal.aborted, 'the new question replaces the old').toBe(true);
    });

    it('the window gets the price chip data and the trusted ticker', async () => {
        render(AssetModal, {open: true, editMode: false, prefillData: {...SWDA, identifier_isin: ISIN}, oncreated: vi.fn()});
        await waitFor(() => expect(calls).toHaveLength(1));
        await pickPrice();
        await waitFor(() => expect(calls.length).toBeGreaterThan(1));
        await fireEvent.click(button());
        await waitFor(() => expect(windowStandIn.mounts.length).toBeGreaterThan(0));
        expect(lastWindow().price).toEqual({name: 'yfinance', identifier: 'SWDA.MI'});
        expect(lastWindow().trustedTickers).toEqual(['SWDA.MI']);
    });

    it('no price assignment: the request has no seed and the window no price', async () => {
        render(AssetModal, {open: true, editMode: false, prefillData: PREFILL, initialNoProvider: true, oncreated: vi.fn()});
        await waitFor(() => expect(calls).toHaveLength(1));
        await fireEvent.click(button());
        await waitFor(() => expect(windowStandIn.mounts.length).toBeGreaterThan(0));
        expect(calls[0].request.seeds).toEqual([]);
        expect(lastWindow().price ?? null).toBeNull();
        expect(lastWindow().trustedTickers).toEqual([]);
    });

    it("at creation a ticker found by the seed's symbol enters the list; one found by another ticker does not (the ENR-1 gap)", async () => {
        render(AssetModal, {open: true, editMode: false, prefillData: {...SWDA, identifier_isin: ISIN}, oncreated: vi.fn()});
        await waitFor(() => expect(calls).toHaveLength(1));
        await pickPrice();
        await waitFor(() => expect(lastCall().request.seeds).toHaveLength(1));
        await answer(lastCall(), [found('yfinance', {identifier_type: 'TICKER', identifier: 'SWDA.MI'}), found('borsa_italiana', {identifier_type: 'TICKER', identifier: 'SWDA'}), done(['yfinance', 'borsa_italiana'])]);
        await waitFor(() => expect(banner()).toHaveAttribute('data-state', 'found'));
        expect(button()).toHaveAttribute('data-count', '1');
        await fireEvent.click(button());
        await waitFor(() => expect(windowStandIn.mounts.length).toBeGreaterThan(0));
        expect(Object.keys(lastWindow().proposal as object)).toEqual(['yfinance']);
    });

    it("a seed's found params reach the proposal the window adopts", async () => {
        render(AssetModal, {open: true, editMode: false, prefillData: {...SWDA, identifier_isin: ISIN}, oncreated: vi.fn()});
        await waitFor(() => expect(calls).toHaveLength(1));
        await pickPrice();
        await waitFor(() => expect(lastCall().request.seeds).toHaveLength(1));
        await answer(lastCall(), [{...found('yfinance', {identifier_type: 'TICKER', identifier: 'SWDA.MI'}), params: {mic: 'XMIL'}}, done(['yfinance'])]);
        await waitFor(() => expect(button()).toHaveAttribute('data-count', '1'));
        await fireEvent.click(button());
        await waitFor(() => expect(windowStandIn.mounts.length).toBeGreaterThan(0));
        expect(lastWindow().proposal).toEqual({yfinance: {mic: 'XMIL', identifier_type: 'TICKER', identifier: 'SWDA.MI'}});
    });

    it('at creation with no ISIN: nothing is asked while the form sits, the first opening of the window asks once with the seed, reopening asks nothing', async () => {
        catalogue('yfinance');
        render(AssetModal, {open: true, editMode: false, prefillData: SWDA, oncreated: vi.fn()});
        await pickPrice();
        await waitFor(() => expect(button()).toHaveAttribute('data-count', '0'));
        await new Promise((resolve) => setTimeout(resolve, 0));
        expect(calls, 'the form sitting asks nothing').toHaveLength(0);

        await fireEvent.click(button());
        await waitFor(() => expect(calls).toHaveLength(1));
        expect(calls[0].request).toMatchObject({asset_type: 'ETF', price_provider_code: 'yfinance'});
        expect(calls[0].request.seeds?.[0]).toMatchObject({code: 'yfinance', identifier_type: 'TICKER', identifier: 'SWDA.MI'});

        lastWindow().oncancel();
        await fireEvent.click(button());
        await waitFor(() => expect(windowStandIn.mounts.length).toBeGreaterThan(1));
        await new Promise((resolve) => setTimeout(resolve, 0));
        expect(calls, 'reopening asks nothing more').toHaveLength(1);
    });

    it('at creation with a whole ISIN the question starts as before and opening the window asks nothing extra', async () => {
        catalogue('yfinance');
        render(AssetModal, {open: true, editMode: false, prefillData: {...SWDA, identifier_isin: ISIN}, oncreated: vi.fn()});
        await waitFor(() => expect(calls).toHaveLength(1));
        await pickPrice();
        await waitFor(() => expect(calls).toHaveLength(2));
        await fireEvent.click(button());
        await waitFor(() => expect(windowStandIn.mounts.length).toBeGreaterThan(0));
        await new Promise((resolve) => setTimeout(resolve, 0));
        expect(calls).toHaveLength(2);
    });
});

describe('in edit mode', () => {
    const EDIT = {id: 7, display_name: 'Vanguard FTSE All-World', currency: 'EUR', asset_type: 'ETF', quote_base_quantity: 1, active: true, identifier_isin: ISIN, enrichers: {config: {justetf: JUSTETF}, state: {}}};

    it('never starts «Riconosci», and an untouched save sends no enrichers', async () => {
        patchFn().mockResolvedValue({results: [{success: true, asset_id: 7}], success_count: 1, committed: true, issues: []} as never);
        const onupdated = vi.fn();
        render(AssetModal, {open: true, editMode: true, editData: EDIT, onupdated});
        await waitFor(() => expect(button()).toHaveAttribute('data-count', '1'));
        expect(calls).toHaveLength(0);
        await fireEvent.input(screen.getByTestId('asset-modal-display-name'), {target: {value: 'Vanguard FTSE All-World UCITS'}});
        await fireEvent.click(screen.getByTestId('asset-modal-save'));
        await waitFor(() => expect(patchFn()).toHaveBeenCalled());
        expect((patchFn().mock.calls[0][0] as Array<Record<string, unknown>>)[0]).not.toHaveProperty('enrichers');
        // 87 B5: the page realigns only after a save that wrote enrichers
        await waitFor(() => expect(onupdated).toHaveBeenCalledWith({assetId: 7, enrichersSaved: false}));
    });

    it('a list emptied is saved, and says no enrichers were saved to read (87 B5)', async () => {
        patchFn().mockResolvedValue({results: [{success: true, asset_id: 7}], success_count: 1, committed: true, issues: []} as never);
        const onupdated = vi.fn();
        render(AssetModal, {open: true, editMode: true, editData: EDIT, onupdated});
        await waitFor(() => expect(button()).toHaveAttribute('data-count', '1'));
        await fireEvent.click(button());
        await waitFor(() => expect(windowStandIn.mounts.length).toBeGreaterThan(0));
        lastWindow().onapply({});
        await waitFor(() => expect(button()).toHaveAttribute('data-count', '0'));
        await fireEvent.click(screen.getByTestId('asset-modal-save'));
        await waitFor(() => expect(patchFn()).toHaveBeenCalled());
        expect((patchFn().mock.calls[0][0] as Array<Record<string, unknown>>)[0]).toHaveProperty('enrichers', {});
        await waitFor(() => expect(onupdated).toHaveBeenCalledWith({assetId: 7, enrichersSaved: false}));
    });

    it('sends the list the user applied, and hands the window the last reads', async () => {
        patchFn().mockResolvedValue({results: [{success: true, asset_id: 7}], success_count: 1, committed: true, issues: []} as never);
        const state = {justetf: {last_read: '2026-11-08', outcome: 'ok'}};
        const onupdated = vi.fn();
        render(AssetModal, {open: true, editMode: true, editData: {...EDIT, enrichers: {config: {justetf: JUSTETF}, state}}, onupdated});
        await waitFor(() => expect(button()).toHaveAttribute('data-count', '1'));
        await fireEvent.click(button());
        await waitFor(() => expect(windowStandIn.mounts.length).toBeGreaterThan(0));
        expect(lastWindow().readState).toEqual(state);
        lastWindow().onapply({yahoo_finance: YAHOO, justetf: JUSTETF});
        await waitFor(() => expect(button()).toHaveAttribute('data-count', '2'));
        await fireEvent.click(screen.getByTestId('asset-modal-save'));
        await waitFor(() => expect(patchFn()).toHaveBeenCalled());
        const sent = (patchFn().mock.calls[0][0] as Array<Record<string, unknown>>)[0];
        expect(Object.keys(sent.enrichers as object)).toEqual(['yahoo_finance', 'justetf']);
        // 87 B5: the save wrote enrichers, the page realigns
        await waitFor(() => expect(onupdated).toHaveBeenCalledWith({assetId: 7, enrichersSaved: true}));
    });

    describe('the identifiers the search found (ENR-3, R7)', () => {
        const FOUND = 'IE00B4L5Y983';
        const open = async (editData: Record<string, unknown>) => {
            patchFn().mockResolvedValue({results: [{success: true, asset_id: 7}], success_count: 1} as never);
            render(AssetModal, {open: true, editMode: true, editData: editData as never, onupdated: vi.fn()});
            await waitFor(() => expect(button()).toHaveAttribute('data-count', '1'));
            await fireEvent.click(button());
            await waitFor(() => expect(windowStandIn.mounts.length).toBeGreaterThan(0));
        };
        const apply = (extras: {identifiers: Record<string, string>}) => (lastWindow().onapply as unknown as (config: Record<string, unknown>, extras: unknown) => void)({justetf: JUSTETF, yahoo_finance: YAHOO}, extras);
        const save = async () => {
            await fireEvent.click(screen.getByTestId('asset-modal-save'));
            await waitFor(() => expect(patchFn()).toHaveBeenCalled());
            return (patchFn().mock.calls[0][0] as Array<Record<string, unknown>>)[0];
        };

        it('an ISIN found fills the empty column, saved with the asset', async () => {
            await open({...EDIT, identifier_isin: null});
            apply({identifiers: {ISIN: FOUND}});
            await waitFor(() => expect(button()).toHaveAttribute('data-count', '2'));
            const sent = await save();
            expect(sent.identifier_isin).toBe(FOUND);
        });

        it('never overwrites an ISIN the asset has', async () => {
            await open(EDIT);
            apply({identifiers: {ISIN: FOUND}});
            await waitFor(() => expect(button()).toHaveAttribute('data-count', '2'));
            const sent = await save();
            expect(sent.identifier_isin).toBe(ISIN);
        });

        it('a window that found nothing leaves the identifiers as they are', async () => {
            await open({...EDIT, identifier_isin: null});
            apply({identifiers: {}});
            await waitFor(() => expect(button()).toHaveAttribute('data-count', '2'));
            const sent = await save();
            expect(sent.identifier_isin).toBeNull();
        });
    });

    it('opens with the enrichers window on top when asked (the tab\u2019s «Configura», E6c), and only then', async () => {
        const bare = {...EDIT, enrichers: {config: {}, state: {}}};
        const view = render(AssetModal, {open: true, editMode: true, editData: bare, enrichersOnOpen: true, onupdated: vi.fn()});
        await waitFor(() => expect(screen.getByTestId('stand-in-enrichers-window')).toBeInTheDocument());
        expect(zodiosApi.list_enrichers_api_v1_assets_enrichers_get, 'the window gets its catalogue').toHaveBeenCalled();

        // The stand-in leaves its element behind: count the mounts of the window instead
        const mounted = windowStandIn.mounts.length;
        await view.rerender({open: false, editMode: true, editData: bare, enrichersOnOpen: false, onupdated: vi.fn()});
        await view.rerender({open: true, editMode: true, editData: bare, enrichersOnOpen: false, onupdated: vi.fn()});
        await waitFor(() => expect(button()).toHaveAttribute('data-count', '0'));
        await new Promise((resolve) => setTimeout(resolve, 0));
        expect(windowStandIn.mounts.length, 'opened without it, no enrichers window').toBe(mounted);
    });
});

describe('the enrichers’ catalogue is the session’s (PERF-1)', () => {
    it('two asset windows, one after the other, read it once', async () => {
        catalogue('justetf');
        const read = () => zodiosApi.list_enrichers_api_v1_assets_enrichers_get;
        const first = render(AssetModal, {open: true, editMode: false, prefillData: {...SWDA, identifier_isin: ISIN}, oncreated: vi.fn()});
        await waitFor(() => expect(calls).toHaveLength(1));
        await waitFor(() => expect(read(), 'precondition: the first window read the catalogue').toHaveBeenCalledTimes(1));
        first.unmount();

        render(AssetModal, {open: true, editMode: false, prefillData: {...SWDA, identifier_isin: ISIN}, oncreated: vi.fn()});
        // The second window asks «Riconosci» too, and its enrichers' window gets the same catalogue.
        await waitFor(() => expect(calls).toHaveLength(2));
        await fireEvent.click(button());
        await waitFor(() => expect(windowStandIn.mounts.length).toBeGreaterThan(0));
        await waitFor(() => expect((lastWindow().catalogue as Array<{code: string}>).map((entry) => entry.code)).toEqual(['justetf']));

        expect(read()).toHaveBeenCalledTimes(1);
    });
});
