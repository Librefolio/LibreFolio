/**
 * currencyGraphStore — the session cache of the FX currency graph (Vitest, no DOM).
 *
 * B-4: right after a backend restart ECB can be too slow to list its currencies. `GET /fx/providers` then answers with
 * the provider and an empty list (`currencies_unavailable`), the graph built from it has no EUR → RON edge, and the
 * store used to keep that graph for the whole session: the add-pair modal found «no path» until the page was reloaded,
 * although ECB answered a minute later. The store now caches a graph only when every provider came with its currencies.
 *
 * PERF-1d (rule E1): `GET /fx/providers` is a reference catalogue. The store reads it through the session's
 * `fxProviderCatalogue`, shared with «About»: asked once per session, asked again when the plugin settings are saved
 * (`invalidatePluginCatalogues()`) or the account changes. B-4 stays: a list with a provider's `currencies_unavailable`
 * is never reused by the graph, whoever read it.
 *
 * Only the two network sources are mocked (`zodiosApi` and the currency reference store); the graph, the path search,
 * the catalogue and the client session are the real ones. The store and the catalogue keep module state, so each test
 * loads a fresh copy of them.
 *
 * FS-A4 — the store is named by pages that never build a graph, so `graphology` must not come with it: the last block
 * reads the sources and follows the store's static imports.
 */
import {existsSync, readFileSync, statSync} from 'node:fs';
import {dirname, join, relative} from 'node:path';
import {fileURLToPath} from 'node:url';
import {beforeEach, describe, expect, it, vi} from 'vitest';

const api = vi.hoisted(() => ({list_providers_api_v1_fx_providers_get: vi.fn()}));

vi.mock('$lib/api', () => ({zodiosApi: api}));
vi.mock('$lib/stores/reference/currencyStore', () => ({
    ensureCurrenciesLoaded: vi.fn().mockResolvedValue(undefined),
    isCurrenciesLoaded: vi.fn(() => true),
    getAllCurrencies: vi.fn(() => [{code: 'EUR'}, {code: 'USD'}, {code: 'RON'}]),
}));

const ECB_BASE = {code: 'ECB', name: 'European Central Bank', base_currency: 'EUR', base_currencies: ['EUR']};
const ECB_SLOW = {...ECB_BASE, target_currencies: [], currencies_unavailable: true};
const ECB_OK = {...ECB_BASE, target_currencies: ['EUR', 'RON', 'USD'], currencies_unavailable: false};

async function freshStore() {
    vi.resetModules();
    return import('./currencyGraphStore');
}

/** A fresh store with the catalogue and the client session it shares its modules with: the test plays the other reader. */
async function freshRegistry() {
    const store = await freshStore();
    const {fxProviderCatalogue, invalidatePluginCatalogues} = await import('$lib/stores/reference/pluginCatalogues');
    const {transitionClientSession} = await import('$lib/stores/app/clientSession');
    return {store, about: fxProviderCatalogue, invalidatePluginCatalogues, transitionClientSession};
}

const ECB_DIRECT = [[{from: 'EUR', to: 'RON', provider: 'ECB'}]];

beforeEach(() => {
    api.list_providers_api_v1_fx_providers_get.mockReset();
});

describe('getCurrencyGraph', () => {
    it('does not keep a graph built while a provider had no currency list: the next call asks the backend again', async () => {
        api.list_providers_api_v1_fx_providers_get.mockResolvedValueOnce([ECB_SLOW]).mockResolvedValueOnce([ECB_OK]);
        const store = await freshStore();

        expect(await store.findConversionPaths('EUR', 'RON')).toEqual([]);
        expect(store.getCachedFxProviders()[0].currencies_unavailable).toBe(true);

        const paths = await store.findConversionPaths('EUR', 'RON');
        expect(api.list_providers_api_v1_fx_providers_get).toHaveBeenCalledTimes(2);
        expect(paths).toEqual([[{from: 'EUR', to: 'RON', provider: 'ECB'}]]);
        expect(store.getCachedFxProviders()[0].currencies_unavailable).toBe(false);
    });

    it('keeps a complete graph for the session: no second request once every provider came with its list', async () => {
        api.list_providers_api_v1_fx_providers_get.mockResolvedValue([ECB_OK]);
        const store = await freshStore();

        await store.findConversionPaths('EUR', 'RON');
        await store.findConversionPaths('EUR', 'USD');
        expect(api.list_providers_api_v1_fx_providers_get).toHaveBeenCalledTimes(1);
    });

    it('treats a provider answer without the flag as complete (an older backend)', async () => {
        const {currencies_unavailable: _flag, ...noFlag} = ECB_OK;
        api.list_providers_api_v1_fx_providers_get.mockResolvedValue([noFlag]);
        const store = await freshStore();

        await store.findConversionPaths('EUR', 'RON');
        await store.findConversionPaths('EUR', 'RON');
        expect(api.list_providers_api_v1_fx_providers_get).toHaveBeenCalledTimes(1);
    });

    it('shares one request between concurrent callers even when the graph will not be kept', async () => {
        api.list_providers_api_v1_fx_providers_get.mockResolvedValue([ECB_SLOW]);
        const store = await freshStore();

        await Promise.all([store.getCurrencyGraph(), store.getCurrencyGraph()]);
        expect(api.list_providers_api_v1_fx_providers_get).toHaveBeenCalledTimes(1);
    });
});

describe('the provider list is the session’s, shared with «About» (PERF-1d, rule E1)', () => {
    it('the graph is built from the list «About» has read: one GET in all', async () => {
        api.list_providers_api_v1_fx_providers_get.mockResolvedValue([ECB_OK]);
        const {store, about} = await freshRegistry();

        await about.load();
        const paths = await store.findConversionPaths('EUR', 'RON');

        expect(api.list_providers_api_v1_fx_providers_get).toHaveBeenCalledTimes(1);
        expect(paths).toEqual(ECB_DIRECT);
    });

    it('«About» gets the list the graph has read: one GET in all', async () => {
        api.list_providers_api_v1_fx_providers_get.mockResolvedValue([ECB_OK]);
        const {store, about} = await freshRegistry();

        await store.getCurrencyGraph();
        const listed = await about.load();

        expect(api.list_providers_api_v1_fx_providers_get).toHaveBeenCalledTimes(1);
        expect(listed, 'the list as the server gave it').toEqual([ECB_OK]);
    });

    it('asked at the same moment, the graph and «About» share one GET', async () => {
        api.list_providers_api_v1_fx_providers_get.mockResolvedValue([ECB_OK]);
        const {store, about} = await freshRegistry();

        await Promise.all([store.getCurrencyGraph(), about.load()]);

        expect(api.list_providers_api_v1_fx_providers_get).toHaveBeenCalledTimes(1);
    });

    it('a slow list «About» read first is not reused: the very first search asks again and finds the route (B-4)', async () => {
        api.list_providers_api_v1_fx_providers_get.mockResolvedValueOnce([ECB_SLOW]).mockResolvedValue([ECB_OK]);
        const {store, about} = await freshRegistry();
        expect(await about.load(), 'precondition: «About» holds the list without the currencies').toEqual([ECB_SLOW]);

        const paths = await store.findConversionPaths('EUR', 'RON');

        expect(paths).toEqual(ECB_DIRECT);
        expect(api.list_providers_api_v1_fx_providers_get).toHaveBeenCalledTimes(2);
        expect(store.getCachedFxProviders()[0].currencies_unavailable).toBe(false);
        // The graph is complete now, so it is kept.
        await store.findConversionPaths('EUR', 'USD');
        expect(api.list_providers_api_v1_fx_providers_get).toHaveBeenCalledTimes(2);
    });

    it('the list the graph asked again, over a slow one, is the one «About» gets next', async () => {
        api.list_providers_api_v1_fx_providers_get.mockResolvedValueOnce([ECB_SLOW]).mockResolvedValue([ECB_OK]);
        const {store, about} = await freshRegistry();
        await about.load();

        await store.getCurrencyGraph();

        await expect(about.load()).resolves.toEqual([ECB_OK]);
        expect(api.list_providers_api_v1_fx_providers_get).toHaveBeenCalledTimes(2);
    });

    it('a list that stays slow is asked once more by each graph call, never reused and never in a loop (B-4)', async () => {
        api.list_providers_api_v1_fx_providers_get.mockResolvedValue([ECB_SLOW]);
        const {store, about} = await freshRegistry();
        await about.load();

        await store.getCurrencyGraph();
        expect(api.list_providers_api_v1_fx_providers_get).toHaveBeenCalledTimes(2);
        await store.getCurrencyGraph();
        expect(api.list_providers_api_v1_fx_providers_get).toHaveBeenCalledTimes(3);
    });

    it.each(['«About»', 'a readiness refresh'])('after an account change, a graph not yet built reads the list again: never the answer %s got for the previous account', async (reader) => {
        const listOf = (code: string) => [{...ECB_OK, code}];
        api.list_providers_api_v1_fx_providers_get.mockResolvedValueOnce(listOf('FIRST')).mockResolvedValue(listOf('SECOND'));
        const {store, about, transitionClientSession} = await freshRegistry();
        // The first account of this fresh session; the second transition is the account change.
        transitionClientSession('perf1d-first');
        if (reader === '«About»') await about.load();
        else await store.refreshFxProviderReadiness();
        expect(api.list_providers_api_v1_fx_providers_get, 'precondition: the first account’s list was read').toHaveBeenCalledTimes(1);
        transitionClientSession('perf1d-second');
        expect(about.peek(), 'precondition: the account change reached the catalogue').toBeUndefined();

        const paths = await store.findConversionPaths('EUR', 'RON');

        expect(api.list_providers_api_v1_fx_providers_get).toHaveBeenCalledTimes(2);
        expect(paths).toEqual([[{from: 'EUR', to: 'RON', provider: 'SECOND'}]]);
    });
});

describe("the providers' readiness (76 N3c)", () => {
    const KEYFX_OFF = {code: 'KEYFX', name: 'Keyed FX', base_currency: 'EUR', base_currencies: ['EUR'], target_currencies: ['EUR', 'USD'], currencies_unavailable: false, configured: false, missing_settings: ['api_key'], missing_reason: 'missing_fields', invalid_variables: []};
    const KEYFX_ON = {...KEYFX_OFF, configured: true, missing_settings: [], missing_reason: null};

    it("N3c-S1: the cached providers keep the list's readiness fields; a list without them reads as configured", async () => {
        api.list_providers_api_v1_fx_providers_get.mockResolvedValue([ECB_OK, KEYFX_OFF]);
        const store = await freshStore();
        await store.getCurrencyGraph();

        const [ecb, keyfx] = store.getCachedFxProviders();
        expect(keyfx).toMatchObject({configured: false, missing_settings: ['api_key'], missing_reason: 'missing_fields', invalid_variables: []});
        expect(ecb.configured).toBe(true);
    });

    // N3c-S2 used to expect two GETs from two reads with no save in between. PERF-1d replaces that on purpose: the list
    // is the session's (rule E1), and only a change of it (a save of the plugin settings) is a reason to ask again.
    it('N3c-S2: with no save since, refreshFxProviderReadiness adds no GET: the session’s list answers', async () => {
        api.list_providers_api_v1_fx_providers_get.mockResolvedValue([ECB_OK, KEYFX_OFF]);
        const store = await freshStore();
        await store.getCurrencyGraph();

        await store.refreshFxProviderReadiness();

        expect(api.list_providers_api_v1_fx_providers_get).toHaveBeenCalledTimes(1);
        expect(store.getCachedFxProviders().find((p) => p.code === 'KEYFX')?.configured).toBe(false);
    });

    it('N3c-S2: a readiness refresh before any graph reads the list for both: one GET in all', async () => {
        api.list_providers_api_v1_fx_providers_get.mockResolvedValue([ECB_OK, KEYFX_OFF]);
        const store = await freshStore();

        await store.refreshFxProviderReadiness();
        await store.getCurrencyGraph();

        expect(api.list_providers_api_v1_fx_providers_get).toHaveBeenCalledTimes(1);
    });

    it('N3c-S2: once the plugin settings are saved, it reads the list again and updates the readiness, without rebuilding the graph', async () => {
        api.list_providers_api_v1_fx_providers_get.mockResolvedValueOnce([ECB_OK, KEYFX_OFF]).mockResolvedValue([ECB_OK, KEYFX_ON]);
        const {store, invalidatePluginCatalogues} = await freshRegistry();
        const graph = await store.getCurrencyGraph();
        const {get} = await import('svelte/store');
        const versionBefore = get(store.fxProvidersVersion);
        // What `savePluginSettings` does.
        invalidatePluginCatalogues();

        await store.refreshFxProviderReadiness();

        expect(api.list_providers_api_v1_fx_providers_get).toHaveBeenCalledTimes(2);
        expect(store.getCachedFxProviders().find((p) => p.code === 'KEYFX')?.configured).toBe(true);
        expect(get(store.fxProvidersVersion)).toBeGreaterThan(versionBefore);
        expect(await store.getCurrencyGraph(), 'the same graph').toBe(graph);
        expect(api.list_providers_api_v1_fx_providers_get).toHaveBeenCalledTimes(2);
    });

    it('N3c-S3: after a save, a refresh whose read fails leaves the cached readiness as it was, and never throws', async () => {
        api.list_providers_api_v1_fx_providers_get.mockResolvedValueOnce([ECB_OK, KEYFX_OFF]).mockRejectedValueOnce(new Error('down'));
        const {store, invalidatePluginCatalogues} = await freshRegistry();
        await store.getCurrencyGraph();
        invalidatePluginCatalogues();

        await expect(store.refreshFxProviderReadiness()).resolves.toBeUndefined();

        expect(api.list_providers_api_v1_fx_providers_get, 'precondition: the read that fails went out').toHaveBeenCalledTimes(2);
        expect(store.getCachedFxProviders().find((p) => p.code === 'KEYFX')?.configured).toBe(false);
    });
});

describe('findConversionPaths applies the depth rule (lane 75, L20b, decision Q6)', () => {
    // EUR→RON: direct (ECB), 2 steps (EUR→USD by ECB, USD→RON by FED), 3 steps (EUR→GBP by BOE, GBP→CHF by SNB, CHF→RON by SNB2).
    const provider = (code: string, base: string, targets: string[], extra: Record<string, unknown> = {}) => ({code, name: code, base_currency: base, base_currencies: [base], target_currencies: targets, currencies_unavailable: false, ...extra});
    const ECB_RON = provider('ECB', 'EUR', ['RON', 'USD']);
    const FED_RON = provider('FED', 'USD', ['RON']);
    const THREE_STEPS = [provider('BOE', 'EUR', ['GBP']), provider('SNB', 'GBP', ['CHF']), provider('SNB2', 'CHF', ['RON'])];

    it('returns only the direct and 2-step chains when a 3-step chain also exists', async () => {
        api.list_providers_api_v1_fx_providers_get.mockResolvedValue([ECB_RON, FED_RON, ...THREE_STEPS]);
        const store = await freshStore();

        const paths = await store.findConversionPaths('EUR', 'RON');

        expect(paths.map((path) => path.length)).toEqual([1, 2]);
        expect(paths[0]).toEqual([{from: 'EUR', to: 'RON', provider: 'ECB'}]);
        expect(paths[1]).toEqual([
            {from: 'EUR', to: 'USD', provider: 'ECB'},
            {from: 'USD', to: 'RON', provider: 'FED'},
        ]);
    });

    it('keeps the signature: a third argument caps the depth', async () => {
        api.list_providers_api_v1_fx_providers_get.mockResolvedValue([ECB_RON, FED_RON, ...THREE_STEPS]);
        const store = await freshStore();

        const paths = await store.findConversionPaths('EUR', 'RON', 1);

        expect(paths).toEqual([[{from: 'EUR', to: 'RON', provider: 'ECB'}]]);
    });

    it('an unconfigured provider does not set the levels, but its routes are still returned', async () => {
        // Configured: 2 and 3 steps → depth 3. Read from the full graph the levels would be 1 and 2 → depth 2 and the
        // 3-step chain would be missing. The unconfigured KEYFX direct route is returned all the same.
        const KEYFX = provider('KEYFX', 'EUR', ['RON'], {configured: false, missing_settings: ['api_key'], missing_reason: 'missing_fields'});
        api.list_providers_api_v1_fx_providers_get.mockResolvedValue([KEYFX, provider('ECB', 'EUR', ['USD']), FED_RON, ...THREE_STEPS]);
        const store = await freshStore();

        const paths = await store.findConversionPaths('EUR', 'RON');

        expect(paths.map((path) => path.length)).toEqual([1, 2, 3]);
        expect(paths[0], 'the unconfigured provider route is returned').toEqual([{from: 'EUR', to: 'RON', provider: 'KEYFX'}]);
    });

    it('configured 3 and 4 steps give depth 4 even though the only direct route is unconfigured', async () => {
        // Read from the full graph the levels would be 1 and 3 → depth 3, and the 4-step chain would be missing.
        const KEYFX = provider('KEYFX', 'EUR', ['RON'], {configured: false});
        const FOUR_STEPS = [provider('Q1', 'EUR', ['AUD']), provider('Q2', 'AUD', ['NZD']), provider('Q3', 'NZD', ['CAD']), provider('Q4', 'CAD', ['RON'])];
        api.list_providers_api_v1_fx_providers_get.mockResolvedValue([KEYFX, ...THREE_STEPS, ...FOUR_STEPS]);
        const store = await freshStore();

        const paths = await store.findConversionPaths('EUR', 'RON');

        expect(paths.map((path) => path.length)).toEqual([1, 3, 4]);
        expect(paths[0][0].provider).toBe('KEYFX');
    });

    it('returns [] when no chain exists in either graph', async () => {
        api.list_providers_api_v1_fx_providers_get.mockResolvedValue([provider('ECB', 'EUR', ['USD'])]);
        const store = await freshStore();

        expect(await store.findConversionPaths('EUR', 'RON')).toEqual([]);
    });
});

describe('graphology is not loaded with the store (FS-A4)', () => {
    const SRC = fileURLToPath(new URL('../../', import.meta.url));
    /** What a module loads with itself: `import … from`, `export … from` and `import '…'`; never `import type` / `export type`, nor `import()`. */
    const staticImports = (text: string): string[] => [...text.matchAll(/^[ \t]*(?:import|export)\s+(?!type\s)(?:[^;'"]*?\sfrom\s+|(?=['"]))['"]([^'"]+)['"]/gm)].map((match) => match[1]);
    /** The file of a `$lib/` or relative specifier; `null` for a package. */
    function resolveModule(specifier: string, from: string): string | null {
        const base = specifier.startsWith('$lib/') ? join(SRC, 'lib', specifier.slice('$lib/'.length)) : specifier === '$lib' ? join(SRC, 'lib') : specifier.startsWith('.') ? join(dirname(from), specifier) : null;
        if (base === null) return null;
        const file = [base, `${base}.ts`, join(base, 'index.ts')].find((candidate) => existsSync(candidate) && statSync(candidate).isFile());
        if (!file) throw new Error(`cannot resolve ${specifier} from ${from}`);
        return file;
    }

    it('has no chain of static imports from the store to the package: the graph code is loaded when a graph is built', () => {
        const reached = [join(SRC, 'lib/stores/currencyGraphStore.ts')];
        const importers: string[] = [];
        for (const file of reached) {
            for (const specifier of staticImports(readFileSync(file, 'utf8'))) {
                if (specifier === 'graphology') importers.push(relative(SRC, file));
                const target = resolveModule(specifier, file);
                if (target !== null && !reached.includes(target)) reached.push(target);
            }
        }

        expect(
            reached.map((file) => relative(SRC, file)),
            'the walk followed the store into its own modules',
        ).toEqual(expect.arrayContaining(['lib/workers/currencyRoutesPool.ts', 'lib/stores/reference/pluginCatalogues.ts']));
        expect(importers).toEqual([]);
    });
});
