/**
 * assetModalSave — unit tests (Vitest) of the requests behind the asset window's save.
 *
 * The contract: which requests go, in which order, what stops them, what keeps the shared caches in step, and what the
 * window is told. The window itself (dialogs, toasts, closing) is the `AssetModal.*.test.ts` suites'.
 *
 * Only the boundaries are replaced: the API facade, the two shared caches, the provider catalogue, today and the day
 * format. The request builders and the readers of the server's answers are the real ones, so a server answer here has
 * the shape the server sends. `translate` answers the key: no translated text is read.
 */
import {afterEach, beforeEach, describe, expect, it, vi, type MockInstance} from 'vitest';
import type {AssetFormFields, ProviderAssignment} from './assetPayload';

const TODAY = '2026-01-15';

const mocks = vi.hoisted(() => ({
    api: {
        create_assets_bulk_api_v1_assets_post: vi.fn(),
        patch_assets_bulk_api_v1_assets_patch: vi.fn(),
        assign_providers_bulk_api_v1_assets_provider_post: vi.fn(),
        remove_providers_bulk_api_v1_assets_provider_delete: vi.fn(),
        provider_change_impact_api_v1_assets_provider_impact_post: vi.fn(),
        market_data_summary_api_v1_assets__asset_id__market_data_summary_get: vi.fn(),
        sync_prices_bulk_api_v1_assets_prices_sync_post: vi.fn(),
    },
    mergeAssets: vi.fn(),
    ensureAssetsLoaded: vi.fn(),
    invalidateAssetProfile: vi.fn(),
    ensureAssetProvidersCached: vi.fn(),
    isParametricProvider: vi.fn(),
    todayIso: vi.fn(),
    formatDay: vi.fn(),
}));

vi.mock('$lib/api', () => ({zodiosApi: mocks.api}));
vi.mock('$lib/stores/reference/assetStore', () => ({mergeAssets: mocks.mergeAssets, ensureAssetsLoaded: mocks.ensureAssetsLoaded}));
vi.mock('./profile/profileStore', () => ({invalidateAssetProfile: mocks.invalidateAssetProfile}));
vi.mock('$lib/utils/providerHelpers', () => ({ensureAssetProvidersCached: mocks.ensureAssetProvidersCached, isParametricProvider: mocks.isParametricProvider}));
vi.mock('$lib/utils/dateOnly', () => ({todayIso: mocks.todayIso}));
vi.mock('$lib/utils/core/formatAxisDate', () => ({formatDay: mocks.formatDay}));

import {createAsset, needsPriceResync, resyncPrices, startFirstPriceSync, updateAsset, type CreateDraft, type EditDraft} from './assetModalSave';
import {AssetPatchRefused} from './assetPatchResult';

const ASSET = 4201;
const api = mocks.api;

/** What happened, in order. */
let log: string[] = [];
let warn: MockInstance<typeof console.warn>;
let consoleError: MockInstance<typeof console.error>;

/** A request that answers `value` and leaves its name in the log. */
function answers(name: string, value: unknown) {
    return async () => {
        log.push(name);
        return value;
    };
}

/** A request that leaves its name in the log and fails with `error`. */
function fails(name: string, error: unknown) {
    return async () => {
        log.push(name);
        throw error;
    };
}

beforeEach(() => {
    vi.resetAllMocks();
    log = [];
    warn = vi.spyOn(console, 'warn').mockImplementation(() => {});
    consoleError = vi.spyOn(console, 'error').mockImplementation(() => {});
    mocks.todayIso.mockReturnValue(TODAY);
    mocks.formatDay.mockImplementation((iso: string) => `day:${iso}`);
    mocks.ensureAssetProvidersCached.mockImplementation(answers('providers', undefined));
    mocks.mergeAssets.mockImplementation(() => {
        log.push('merge');
    });
    mocks.invalidateAssetProfile.mockImplementation(() => {
        log.push('invalidate');
    });
    api.create_assets_bulk_api_v1_assets_post.mockImplementation(answers('create', {results: [{success: true, asset_id: ASSET}]}));
    api.patch_assets_bulk_api_v1_assets_patch.mockImplementation(answers('patch', {committed: true, issues: []}));
    api.assign_providers_bulk_api_v1_assets_provider_post.mockImplementation(answers('assign', {results: []}));
    api.remove_providers_bulk_api_v1_assets_provider_delete.mockImplementation(answers('remove', {results: []}));
    api.provider_change_impact_api_v1_assets_provider_impact_post.mockImplementation(answers('providerDryRun', {results: []}));
    api.market_data_summary_api_v1_assets__asset_id__market_data_summary_get.mockImplementation(answers('currencyDryRun', {}));
    api.sync_prices_bulk_api_v1_assets_prices_sync_post.mockImplementation(answers('sync', {results: []}));
});

afterEach(() => {
    vi.restoreAllMocks();
});

// ── Fixtures ──────────────────────────────────────────────────────────────────

const ENRICHERS = {synthetic_enricher: {identifier_type: 'ISIN', identifier: 'XS0000000001'}};
const PROFILE = {description: 'A synthetic fund'};

function formFields(overrides: Partial<AssetFormFields> = {}): AssetFormFields {
    return {
        displayName: '  Synthetic Atlas  ',
        currency: 'EUR',
        assetType: 'ETF',
        iconUrl: null,
        quoteBaseQuantity: 1,
        active: true,
        isBenchmark: false,
        userUrl: '',
        identifierRows: [{id: 'row-1', type: 'ISIN', value: 'XS0000000001'}],
        enrichers: {},
        ...overrides,
    };
}

function assignment(overrides: Partial<ProviderAssignment> = {}): ProviderAssignment {
    return {code: 'synthetic_atlas', identifier: 'SYN-ATLAS', identifierType: 'TICKER', params: {note: 'saved'}, ...overrides};
}

/** The assignment request's item, written out: an oracle of its own. */
function assignItem(provider: ProviderAssignment = assignment()) {
    return {asset_id: ASSET, provider_code: provider.code, identifier: provider.identifier, identifier_type: provider.identifierType, provider_params: provider.params};
}

function createDraft(overrides: Partial<CreateDraft> = {}): CreateDraft {
    return {
        fields: formFields(),
        provider: () => assignment(),
        onCreated: () => {
            log.push('onCreated');
        },
        ...overrides,
    };
}

const translate = vi.fn<EditDraft['translate']>();

/** An edit that changes nothing of the provider and nothing of the currency. */
function editDraft(overrides: Partial<EditDraft> = {}): EditDraft {
    return {
        fields: () => formFields(),
        initialEnrichers: () => ({}),
        storedCurrency: () => 'EUR',
        currency: () => 'EUR',
        saved: {providerCode: 'synthetic_atlas', paramsJson: JSON.stringify({note: 'saved'})},
        noProvider: () => false,
        hasProvider: () => true,
        assignment: () => assignment(),
        impactConfirmed: false,
        translate,
        ...overrides,
    };
}

beforeEach(() => {
    translate.mockImplementation((key) => key);
});

function providerImpactAnswer(action: 'assign' | 'remove', reason: string) {
    return {results: [{asset_id: ASSET, action, reason, prices_deleted: 7, events_deleted: 2, transactions_unlinked: 1, blocking_splits: []}]};
}

function refusal(errorCode: string, params?: unknown) {
    return Object.assign(new Error('409'), {response: {status: 409, data: {detail: {error_code: errorCode, params}}}});
}

function expectNothingWritten() {
    expect(api.patch_assets_bulk_api_v1_assets_patch).not.toHaveBeenCalled();
    expect(api.assign_providers_bulk_api_v1_assets_provider_post).not.toHaveBeenCalled();
    expect(api.remove_providers_bulk_api_v1_assets_provider_delete).not.toHaveBeenCalled();
    expect(mocks.mergeAssets).not.toHaveBeenCalled();
    expect(mocks.invalidateAssetProfile).not.toHaveBeenCalled();
}

// ── Create ────────────────────────────────────────────────────────────────────

describe('createAsset', () => {
    it.each<{label: string; answer: unknown; message: string}>([
        {label: 'the server’s message', answer: {results: [{success: false, message: 'A name already taken'}]}, message: 'A name already taken'},
        {label: 'a generic one when the server gives none', answer: {results: [{success: false}]}, message: 'Failed to create asset'},
        {label: 'a generic one when there is no result', answer: {results: []}, message: 'Failed to create asset'},
    ])('throws $label for a refused creation, and does nothing else', async ({answer, message}) => {
        api.create_assets_bulk_api_v1_assets_post.mockImplementation(answers('create', answer));
        const provider = vi.fn(() => assignment());
        const onCreated = vi.fn();

        await expect(createAsset(createDraft({provider, onCreated}))).rejects.toThrow(message);

        expect(log).toEqual(['create']);
        expect(provider).not.toHaveBeenCalled();
        expect(onCreated).not.toHaveBeenCalled();
    });

    it('creates, tells the window, keeps the caches in step, then assigns the provider', async () => {
        const fields = formFields({enrichers: ENRICHERS, profile: PROFILE});
        const onCreated = vi.fn(() => {
            log.push('onCreated');
        });

        const created = await createAsset(createDraft({fields, onCreated}));

        const [item] = api.create_assets_bulk_api_v1_assets_post.mock.calls[0][0];
        expect(item).toMatchObject({display_name: 'Synthetic Atlas', currency: 'EUR', identifier_isin: 'XS0000000001', enrichers: ENRICHERS, profile: PROFILE});
        expect(created).toEqual({assetId: ASSET, item, provider: 'assigned'});
        expect(onCreated).toHaveBeenCalledExactlyOnceWith(ASSET, item);

        expect(log.slice(0, 2)).toEqual(['create', 'onCreated']);
        expect(log.slice(2, 4).sort()).toEqual(['invalidate', 'merge']);
        expect(log.slice(4)).toEqual(['assign']);
        expect(mocks.invalidateAssetProfile).toHaveBeenCalledExactlyOnceWith(ASSET);
        expect(api.assign_providers_bulk_api_v1_assets_provider_post).toHaveBeenCalledExactlyOnceWith([assignItem()]);
    });

    it('merges into the asset cache the fields it sent, without the enrichers and the profile', async () => {
        const {item} = await createAsset(createDraft({fields: formFields({enrichers: ENRICHERS, profile: PROFILE})}));

        const {enrichers: _enrichers, profile: _profile, ...own} = item as Record<string, unknown>;
        expect(mocks.mergeAssets).toHaveBeenCalledExactlyOnceWith([{id: ASSET, ...own}]);
        const [[merged]] = mocks.mergeAssets.mock.calls[0];
        expect(merged).not.toHaveProperty('enrichers');
        expect(merged).not.toHaveProperty('profile');
    });

    it('PV-I4: a typed icon address never enters the asset cache, the catalogue is read again for it', async () => {
        const typed = 'https://typed.example.org/logo.png';

        const {item} = await createAsset(createDraft({fields: formFields({iconUrl: typed})}));

        expect((item as Record<string, unknown>).icon_url, 'the request still carries what was typed').toBe(typed);
        expect(mocks.mergeAssets).toHaveBeenCalledOnce();
        expect(JSON.stringify(mocks.mergeAssets.mock.calls)).not.toContain(typed);
        expect(mocks.ensureAssetsLoaded).toHaveBeenCalledOnce();
        expect(mocks.ensureAssetsLoaded.mock.invocationCallOrder[0]).toBeGreaterThan(mocks.mergeAssets.mock.invocationCallOrder[0]);
    });

    it('PV-I4: an edit keeps a typed icon address out of the cache too', async () => {
        const typed = 'https://typed.example.org/new.png';

        const outcome = await updateAsset(ASSET, editDraft({fields: () => formFields({iconUrl: typed})}));

        expect(outcome.kind).toBe('saved');
        expect(mocks.mergeAssets).toHaveBeenCalledOnce();
        expect(JSON.stringify(mocks.mergeAssets.mock.calls)).not.toContain(typed);
        expect(mocks.ensureAssetsLoaded).toHaveBeenCalledOnce();
    });

    it('asks for the provider only once the asset exists', async () => {
        let code = 'synthetic_before';
        api.create_assets_bulk_api_v1_assets_post.mockImplementation(async () => {
            code = 'synthetic_after';
            return {results: [{success: true, asset_id: ASSET}]};
        });

        await createAsset(createDraft({provider: () => assignment({code})}));

        expect(api.assign_providers_bulk_api_v1_assets_provider_post).toHaveBeenCalledExactlyOnceWith([assignItem(assignment({code: 'synthetic_after'}))]);
    });

    it('answers «failed», without throwing, when the assignment is rejected', async () => {
        const error = new Error('assignment refused');
        api.assign_providers_bulk_api_v1_assets_provider_post.mockImplementation(fails('assign', error));

        const created = await createAsset(createDraft());

        expect(created).toMatchObject({assetId: ASSET, provider: 'failed'});
        expect(mocks.mergeAssets).toHaveBeenCalledOnce();
        expect(consoleError).toHaveBeenCalledWith(expect.any(String), error);
    });

    it.each<{label: string; provider: ProviderAssignment | null}>([
        {label: 'there is no provider', provider: null},
        {label: 'a scheduled investment has no params', provider: assignment({code: 'scheduled_investment', params: null})},
        {label: 'a scheduled investment has no schedule', provider: assignment({code: 'scheduled_investment', params: {note: 'x'}})},
        {label: 'a scheduled investment has an empty schedule', provider: assignment({code: 'scheduled_investment', params: {schedule: []}})},
    ])('answers «none» and assigns nothing when $label', async ({provider}) => {
        const created = await createAsset(createDraft({provider: () => provider}));

        expect(created).toMatchObject({assetId: ASSET, provider: 'none'});
        expect(api.assign_providers_bulk_api_v1_assets_provider_post).not.toHaveBeenCalled();
        expect(mocks.mergeAssets).toHaveBeenCalledOnce();
    });

    it('assigns a scheduled investment that has a schedule', async () => {
        const scheduled = assignment({code: 'scheduled_investment', params: {schedule: [{start_date: '2026-01-01'}]}});

        const created = await createAsset(createDraft({provider: () => scheduled}));

        expect(created.provider).toBe('assigned');
        expect(api.assign_providers_bulk_api_v1_assets_provider_post).toHaveBeenCalledExactlyOnceWith([assignItem(scheduled)]);
    });
});

// ── The first price sync ──────────────────────────────────────────────────────

/**
 * Plans the sync to answer as `request`, and hands back the promise the module derives from it: the module discards it,
 * so only this lets a case await the report, and take a rejection of its handler.
 */
function captureSync(request: Promise<unknown>): () => Promise<unknown> {
    let derived: Promise<unknown> | undefined;
    const then = request.then.bind(request);
    request.then = ((onFulfilled?: any, onRejected?: any) => {
        derived = then(onFulfilled, onRejected);
        return derived;
    }) as typeof request.then;
    api.sync_prices_bulk_api_v1_assets_prices_sync_post.mockReturnValue(request);
    return () => {
        if (!derived) throw new Error('startFirstPriceSync attached no handler to the sync request');
        return derived;
    };
}

describe('startFirstPriceSync', () => {
    const REQUEST = [{asset_id: ASSET, date_range: {start: 'resume', end: TODAY}}];

    it('syncs from «resume» to today and reports the first result, without being awaited', async () => {
        const result = {status: 'ok', points_fetched: 12};
        const settled = captureSync(Promise.resolve({results: [result, {status: 'other'}]}));
        const report = vi.fn();

        expect(startFirstPriceSync(ASSET, report)).toBeUndefined();
        expect(report).not.toHaveBeenCalled();
        await settled();

        expect(api.sync_prices_bulk_api_v1_assets_prices_sync_post).toHaveBeenCalledExactlyOnceWith(REQUEST);
        expect(report).toHaveBeenCalledExactlyOnceWith(result);
    });

    it('reports null for an answer without a result', async () => {
        const settled = captureSync(Promise.resolve({results: []}));
        const report = vi.fn();

        startFirstPriceSync(ASSET, report);
        await settled();

        expect(report).toHaveBeenCalledExactlyOnceWith(null);
    });

    it('reports null when the request fails', async () => {
        const error = new Error('source down');
        const settled = captureSync(Promise.reject(error));
        const report = vi.fn();

        startFirstPriceSync(ASSET, report);
        await settled();

        expect(report).toHaveBeenCalledExactlyOnceWith(null);
        expect(warn).toHaveBeenCalledWith(expect.any(String), error);
    });

    it('does not report a second time when the report of a success throws', async () => {
        const result = {status: 'ok'};
        const settled = captureSync(Promise.resolve({results: [result]}));
        const report = vi.fn(() => {
            throw new Error('the caller’s handler failed');
        });

        startFirstPriceSync(ASSET, report);
        await expect(settled()).rejects.toThrow('the caller’s handler failed');

        expect(report).toHaveBeenCalledExactlyOnceWith(result);
    });
});

// ── Edit ──────────────────────────────────────────────────────────────────────

describe('updateAsset — the provider’s dry run', () => {
    it.each<{label: string; draft: Partial<EditDraft>; action: 'assign' | 'remove'; reason: string; kind: string; body: unknown}>([
        {
            label: 'another provider',
            draft: {assignment: () => assignment({code: 'synthetic_borea'})},
            action: 'assign',
            reason: 'provider_changed',
            kind: 'switch',
            body: {assignments: [assignItem(assignment({code: 'synthetic_borea'}))], removals: []},
        },
        {
            label: 'other parameters',
            draft: {assignment: () => assignment({params: {note: 'new'}})},
            action: 'assign',
            reason: 'params_changed',
            kind: 'regenerate',
            body: {assignments: [assignItem(assignment({params: {note: 'new'}}))], removals: []},
        },
        {label: 'the removal', draft: {noProvider: () => true}, action: 'remove', reason: 'provider_removed', kind: 'remove', body: {assignments: [], removals: [ASSET]}},
    ])('asks to confirm $label, and writes nothing', async ({draft, action, reason, kind, body}) => {
        api.provider_change_impact_api_v1_assets_provider_impact_post.mockImplementation(answers('providerDryRun', providerImpactAnswer(action, reason)));
        const fields = vi.fn(() => formFields());

        const outcome = await updateAsset(ASSET, editDraft({...draft, fields}));

        expect(outcome).toEqual({kind: 'confirmProvider', impact: {kind, pricesDeleted: 7, eventsDeleted: 2, transactionsUnlinked: 1}});
        expect(api.provider_change_impact_api_v1_assets_provider_impact_post).toHaveBeenCalledExactlyOnceWith(body);
        expect(log).toEqual(['providers', 'providerDryRun']);
        expect(fields).not.toHaveBeenCalled();
        expectNothingWritten();
    });

    it('does not ask again once the user confirmed: the change is written', async () => {
        api.provider_change_impact_api_v1_assets_provider_impact_post.mockImplementation(answers('providerDryRun', providerImpactAnswer('assign', 'provider_changed')));

        const outcome = await updateAsset(ASSET, editDraft({impactConfirmed: true, assignment: () => assignment({code: 'synthetic_borea'})}));

        expect(outcome.kind).toBe('saved');
        expect(api.provider_change_impact_api_v1_assets_provider_impact_post).not.toHaveBeenCalled();
        expect(api.assign_providers_bulk_api_v1_assets_provider_post).toHaveBeenCalledExactlyOnceWith([assignItem(assignment({code: 'synthetic_borea'}))]);
    });

    it.each<{label: string; draft: Partial<EditDraft>}>([
        {label: 'the asset had no provider', draft: {saved: {providerCode: '', paramsJson: ''}}},
        {label: 'the provider and its parameters are unchanged', draft: {}},
        {label: 'the asset was loaded without parameters', draft: {saved: {providerCode: 'synthetic_atlas', paramsJson: ''}, assignment: () => assignment({params: {note: 'new'}})}},
        {label: 'the form holds no usable provider', draft: {hasProvider: () => false, assignment: () => assignment({code: 'synthetic_borea'})}},
    ])('asks the server nothing when $label', async ({draft}) => {
        const outcome = await updateAsset(ASSET, editDraft(draft));

        expect(outcome.kind).toBe('saved');
        expect(api.provider_change_impact_api_v1_assets_provider_impact_post).not.toHaveBeenCalled();
        expect(api.patch_assets_bulk_api_v1_assets_patch).toHaveBeenCalledOnce();
    });

    it.each<{label: string; plan: () => void}>([
        {label: 'finds nothing to lose', plan: () => {}},
        {label: 'fails: it is advice, not a gate', plan: () => api.provider_change_impact_api_v1_assets_provider_impact_post.mockImplementation(fails('providerDryRun', new Error('no measure')))},
    ])('saves at once when the dry run $label', async ({plan}) => {
        plan();

        const outcome = await updateAsset(ASSET, editDraft({assignment: () => assignment({code: 'synthetic_borea'})}));

        expect(outcome.kind).toBe('saved');
        expect(log).toEqual(['providers', 'providerDryRun', 'patch', 'merge', 'invalidate', 'assign']);
    });
});

describe('updateAsset — the currency’s dry run', () => {
    const toUsd: Partial<EditDraft> = {currency: () => 'USD', fields: () => formFields({currency: 'USD'})};

    it('asks to confirm a change that deletes something, hands over the patch and sends none', async () => {
        api.market_data_summary_api_v1_assets__asset_id__market_data_summary_get.mockImplementation(answers('currencyDryRun', {prices: 5, events_manual: 1, oldest: '2025-01-02', newest: '2025-12-30'}));

        const outcome = await updateAsset(ASSET, editDraft(toUsd));

        expect(api.market_data_summary_api_v1_assets__asset_id__market_data_summary_get).toHaveBeenCalledExactlyOnceWith({params: {asset_id: ASSET}});
        expect(outcome).toMatchObject({
            kind: 'confirmCurrency',
            impact: {assetId: ASSET, from: 'EUR', to: 'USD', prices: 5, eventsManual: 1, oldest: '2025-01-02', newest: '2025-12-30'},
            patchItem: {asset_id: ASSET, currency: 'USD', display_name: 'Synthetic Atlas'},
        });
        expect(log).toEqual(['providers', 'currencyDryRun']);
        expectNothingWritten();
    });

    it('sends the PATCH when nothing would be lost, the kept splits included', async () => {
        api.market_data_summary_api_v1_assets__asset_id__market_data_summary_get.mockImplementation(answers('currencyDryRun', {prices: 0, splits_kept: 2}));

        const outcome = await updateAsset(ASSET, editDraft(toUsd));

        expect(outcome.kind).toBe('saved');
        expect(log).toEqual(['providers', 'currencyDryRun', 'patch', 'merge', 'invalidate', 'assign']);
    });

    it('is a gate: when it fails the save fails and nothing is sent', async () => {
        const error = new Error('summary unavailable');
        api.market_data_summary_api_v1_assets__asset_id__market_data_summary_get.mockImplementation(fails('currencyDryRun', error));

        await expect(updateAsset(ASSET, editDraft(toUsd))).rejects.toBe(error);

        expect(log).toEqual(['providers', 'currencyDryRun']);
        expectNothingWritten();
    });

    it.each<{label: string; draft: Partial<EditDraft>}>([
        {label: 'the currency is the stored one', draft: {}},
        {label: 'the asset has no stored currency', draft: {storedCurrency: () => undefined, currency: () => 'USD'}},
    ])('is not asked when $label', async ({draft}) => {
        const outcome = await updateAsset(ASSET, editDraft(draft));

        expect(outcome.kind).toBe('saved');
        expect(api.market_data_summary_api_v1_assets__asset_id__market_data_summary_get).not.toHaveBeenCalled();
    });
});

describe('updateAsset — the write', () => {
    it('saves the fields, keeps the caches in step, then assigns the provider', async () => {
        const outcome = await updateAsset(ASSET, editDraft({fields: () => formFields({enrichers: ENRICHERS, profile: PROFILE})}));

        const [patchItem] = api.patch_assets_bulk_api_v1_assets_patch.mock.calls[0][0];
        expect(patchItem).toMatchObject({asset_id: ASSET, display_name: 'Synthetic Atlas', enrichers: ENRICHERS, profile: PROFILE});
        expect(outcome).toEqual({kind: 'saved', patchItem});
        expect(log).toEqual(['providers', 'patch', 'merge', 'invalidate', 'assign']);
        expect(mocks.invalidateAssetProfile).toHaveBeenCalledExactlyOnceWith(ASSET);

        const [[merged]] = mocks.mergeAssets.mock.calls[0];
        expect(merged).toMatchObject({id: ASSET, display_name: 'Synthetic Atlas', currency: 'EUR', identifier_isin: 'XS0000000001'});
        expect(merged).not.toHaveProperty('enrichers');
        expect(merged).not.toHaveProperty('profile');
    });

    it('leaves the enrichers out of the patch when they are the ones the window opened with', async () => {
        await updateAsset(ASSET, editDraft({fields: () => formFields({enrichers: ENRICHERS}), initialEnrichers: () => ENRICHERS}));

        const [patchItem] = api.patch_assets_bulk_api_v1_assets_patch.mock.calls[0][0];
        expect(patchItem).not.toHaveProperty('enrichers');
    });

    it('reads the form only once the dry run has answered', async () => {
        let name = 'Before the answer';
        api.provider_change_impact_api_v1_assets_provider_impact_post.mockImplementation(async () => {
            name = 'After the answer';
            return {results: []};
        });

        await updateAsset(ASSET, editDraft({fields: () => formFields({displayName: name}), assignment: () => assignment({code: 'synthetic_borea'})}));

        const [patchItem] = api.patch_assets_bulk_api_v1_assets_patch.mock.calls[0][0];
        expect(patchItem.display_name).toBe('After the answer');
    });

    it('reads the assignment only once the PATCH has answered', async () => {
        let identifier = 'SYN-BEFORE';
        api.patch_assets_bulk_api_v1_assets_patch.mockImplementation(async () => {
            identifier = 'SYN-AFTER';
            return {committed: true};
        });

        await updateAsset(ASSET, editDraft({assignment: () => assignment({identifier})}));

        expect(api.assign_providers_bulk_api_v1_assets_provider_post).toHaveBeenCalledExactlyOnceWith([assignItem(assignment({identifier: 'SYN-AFTER'}))]);
    });

    it('removes the provider when the user chose none', async () => {
        const outcome = await updateAsset(ASSET, editDraft({noProvider: () => true, hasProvider: () => false}));

        expect(outcome.kind).toBe('saved');
        expect(api.remove_providers_bulk_api_v1_assets_provider_delete).toHaveBeenCalledExactlyOnceWith(undefined, {queries: {asset_ids: [ASSET]}});
        expect(api.assign_providers_bulk_api_v1_assets_provider_post).not.toHaveBeenCalled();
    });

    it('touches no provider when the form holds none and none was removed', async () => {
        const outcome = await updateAsset(ASSET, editDraft({saved: {providerCode: '', paramsJson: ''}, hasProvider: () => false}));

        expect(outcome.kind).toBe('saved');
        expect(api.remove_providers_bulk_api_v1_assets_provider_delete).not.toHaveBeenCalled();
        expect(api.assign_providers_bulk_api_v1_assets_provider_post).not.toHaveBeenCalled();
    });

    it.each<{label: string; answer: unknown; sentence: string; issues: number}>([
        {label: 'the sentence of its first issue', answer: {committed: false, issues: [{asset_id: ASSET, index: 0, code: 'assetNameTaken', message: 'taken', params: {name: 'Synthetic Atlas'}}]}, sentence: 'assets.patchIssue.assetNameTaken', issues: 1},
        {label: 'the generic sentence when there is no issue', answer: {committed: false, issues: []}, sentence: 'assets.modal.saveFailed', issues: 0},
    ])('throws $label for a refused PATCH, and writes nothing else', async ({answer, sentence, issues}) => {
        api.patch_assets_bulk_api_v1_assets_patch.mockImplementation(answers('patch', answer));

        const error = await updateAsset(ASSET, editDraft()).then(
            () => null,
            (thrown: unknown) => thrown,
        );

        expect(error).toBeInstanceOf(AssetPatchRefused);
        expect((error as AssetPatchRefused).message).toBe(sentence);
        expect((error as AssetPatchRefused).issues).toHaveLength(issues);
        expect(log).toEqual(['providers', 'patch']);
    });
});

describe('updateAsset — a refused provider change', () => {
    const CALLS = [
        {call: 'remove', draft: {noProvider: () => true}, request: api.remove_providers_bulk_api_v1_assets_provider_delete},
        {call: 'assign', draft: {}, request: api.assign_providers_bulk_api_v1_assets_provider_post},
    ] satisfies {call: string; draft: Partial<EditDraft>; request: unknown}[];

    describe.each(CALLS)('on $call', ({call, draft, request}) => {
        // The dry run of the removal answers «nothing to tell», so the save reaches the write.
        it('says «providerRefused» for a wipe refusal, after the asset was saved', async () => {
            const splits = [{date: '2024-03-01', transaction_ids: [11, 12], hidden_transactions_count: 1}];
            request.mockImplementation(fails(call, refusal('PROVIDER_WIPE_SPLIT_ADJUSTMENTS_WITHOUT_COST', {splits})));

            const outcome = await updateAsset(ASSET, editDraft(draft));

            expect(outcome).toEqual({kind: 'providerRefused', message: 'assets.modal.planSplitAdjustmentsWithoutCost'});
            expect(translate).toHaveBeenCalledWith('assets.modal.planSplitAdjustmentsWithoutCost', {values: {date: 'day:2024-03-01', n: 3, hidden: 1, more: 0}});
            expect(log.filter((entry) => entry !== 'providerDryRun')).toEqual(['providers', 'patch', 'merge', 'invalidate', call]);
        });

        it('says «providerRefused» for a link made meanwhile', async () => {
            request.mockImplementation(fails(call, refusal('PROVIDER_REMOVAL_CONFLICT')));

            const outcome = await updateAsset(ASSET, editDraft(draft));

            expect(outcome).toEqual({kind: 'providerRefused', message: 'assets.modal.providerRemovalConflict'});
        });

        it.each<{label: string; error: unknown}>([
            {label: 'a refusal it has no sentence for', error: refusal('SOME_OTHER_CONFLICT')},
            {label: 'any other error', error: new Error('network down')},
        ])('throws $label as it came, the asset already saved', async ({error}) => {
            request.mockImplementation(fails(call, error));

            await expect(updateAsset(ASSET, editDraft(draft))).rejects.toBe(error);

            expect(mocks.mergeAssets).toHaveBeenCalledOnce();
            expect(mocks.invalidateAssetProfile).toHaveBeenCalledExactlyOnceWith(ASSET);
        });
    });
});

// ── The price sync after an edit ──────────────────────────────────────────────

describe('needsPriceResync', () => {
    it.each<{impactConfirmed: boolean; providerDirty: boolean; noProvider: boolean; hasProvider: boolean; parametric: boolean; expected: boolean}>([
        {impactConfirmed: false, providerDirty: false, noProvider: false, hasProvider: true, parametric: true, expected: false},
        {impactConfirmed: false, providerDirty: false, noProvider: false, hasProvider: true, parametric: false, expected: false},
        {impactConfirmed: true, providerDirty: false, noProvider: false, hasProvider: true, parametric: true, expected: true},
        {impactConfirmed: true, providerDirty: false, noProvider: false, hasProvider: false, parametric: true, expected: true},
        {impactConfirmed: true, providerDirty: false, noProvider: false, hasProvider: true, parametric: false, expected: false},
        {impactConfirmed: false, providerDirty: true, noProvider: false, hasProvider: true, parametric: false, expected: true},
        {impactConfirmed: false, providerDirty: true, noProvider: false, hasProvider: false, parametric: true, expected: false},
        {impactConfirmed: true, providerDirty: true, noProvider: false, hasProvider: true, parametric: false, expected: true},
        {impactConfirmed: true, providerDirty: true, noProvider: true, hasProvider: true, parametric: true, expected: false},
    ])('confirmed $impactConfirmed, dirty $providerDirty, removed $noProvider, usable $hasProvider, parametric $parametric → $expected', ({parametric, expected, ...change}) => {
        mocks.isParametricProvider.mockImplementation((code: string) => parametric && code === 'synthetic_atlas');

        expect(needsPriceResync({...change, providerCode: 'synthetic_atlas'})).toBe(expected);
    });
});

describe('resyncPrices', () => {
    /** What the server answers for the one asset asked. */
    const synced = (result: object | null) => answers('sync', {results: result ? [result] : []});

    it('syncs from «resume» to today', async () => {
        await resyncPrices(ASSET);

        expect(api.sync_prices_bulk_api_v1_assets_prices_sync_post).toHaveBeenCalledExactlyOnceWith([{asset_id: ASSET, date_range: {start: 'resume', end: TODAY}}]);
    });

    it.each(['ok', 'partial', 'skipped', undefined])('answers that the prices were updated when the status is %s', async (status) => {
        api.sync_prices_bulk_api_v1_assets_prices_sync_post.mockImplementation(synced({asset_id: ASSET, status}));

        await expect(resyncPrices(ASSET)).resolves.toBe(true);
    });

    it.each([
        ['the source gave no prices: status «failed»', {asset_id: ASSET, status: 'failed'}],
        ['no result comes back', null],
    ])('answers that the prices could not be updated when %s', async (_name, result) => {
        api.sync_prices_bulk_api_v1_assets_prices_sync_post.mockImplementation(synced(result));

        await expect(resyncPrices(ASSET)).resolves.toBe(false);
    });

    it('swallows a failed request, and answers that the prices could not be updated', async () => {
        const error = new Error('source down');
        api.sync_prices_bulk_api_v1_assets_prices_sync_post.mockImplementation(fails('sync', error));

        await expect(resyncPrices(ASSET)).resolves.toBe(false);

        expect(warn).toHaveBeenCalledWith(expect.any(String), error);
    });

    it('leaves an API error to the client, which writes its own line', async () => {
        api.sync_prices_bulk_api_v1_assets_prices_sync_post.mockImplementation(fails('sync', Object.assign(new Error('refused'), {isAxiosError: true})));

        await expect(resyncPrices(ASSET)).resolves.toBe(false);

        expect(warn).not.toHaveBeenCalled();
        expect(consoleError).not.toHaveBeenCalled();
    });
});
