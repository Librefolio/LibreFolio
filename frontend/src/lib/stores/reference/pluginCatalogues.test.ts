/**
 * pluginCatalogues — the four plugin lists of the session (PERF-1): the enrichers, the asset providers, the import
 * plugins and the FX providers (the About page's), and what invalidates them.
 *
 * Pinned:
 *   - each is asked of its own endpoint once for the session and shared by every caller;
 *   - a failed read is asked again; «Aggiorna» and an account change ask again; a portfolio mutation does not;
 *   - `invalidatePluginCatalogues()` invalidates the four;
 *   - `savePluginSettings` calls it after every outcome, saved or not: a refused or failed write may have been
 *     preceded by another administrator's, and a plugin shown «to configure» must not stay so until a reload.
 *
 * Node environment. `$lib/api` is mocked with one spy per alias: the answers are this file's. `clientSession`, the
 * mutation bus and `savePluginSettings` are the real ones. Each case starts on an account of its own, so on empty
 * catalogues; `beforeAll` consumes the first transition, which runs no resetter.
 */
import {beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {notifyPortfolioMutation, requestPortfolioRefresh} from '$lib/stores/portfolio/portfolioMutation';
import {savePluginSettings, type PluginSettingWriteItem, type SaveOutcome} from '$lib/features/plugin-settings/pluginSettingsApi';
import {assetProviderCatalogue, enricherCatalogue, fxProviderCatalogue, importPluginCatalogue, invalidatePluginCatalogues} from './pluginCatalogues';

const api = vi.hoisted(() => ({
    list_enrichers_api_v1_assets_enrichers_get: vi.fn(),
    list_providers_api_v1_assets_provider_get: vi.fn(),
    list_plugins_api_v1_brokers_import_plugins_get: vi.fn(),
    list_providers_api_v1_fx_providers_get: vi.fn(),
    update_plugin_settings_api_v1_settings_plugins_bulk_patch: vi.fn(),
}));

vi.mock('$lib/api', () => ({zodiosApi: api, ApiError: class ApiError extends Error {}}));

const CATALOGUES = [
    {name: 'enricherCatalogue', catalogue: () => enricherCatalogue, endpoint: api.list_enrichers_api_v1_assets_enrichers_get},
    {name: 'assetProviderCatalogue', catalogue: () => assetProviderCatalogue, endpoint: api.list_providers_api_v1_assets_provider_get},
    {name: 'importPluginCatalogue', catalogue: () => importPluginCatalogue, endpoint: api.list_plugins_api_v1_brokers_import_plugins_get},
    {name: 'fxProviderCatalogue', catalogue: () => fxProviderCatalogue, endpoint: api.list_providers_api_v1_fx_providers_get},
] as const;

const loadAll = () => Promise.all(CATALOGUES.map((entry) => entry.catalogue().load()));
const callsOfEach = () => CATALOGUES.map((entry) => entry.endpoint.mock.calls.length);

const ITEMS: PluginSettingWriteItem[] = [{family: 'enricher', plugin_code: 'perf1_enricher', field_key: 'api_key', scope: 'system', secret_value: 'test-value'}];

let accounts = 0;
const nextAccount = () => transitionClientSession(`plugin-catalogues-${++accounts}`);

beforeAll(() => {
    nextAccount();
});

beforeEach(() => {
    nextAccount();
    for (const spy of Object.values(api)) spy.mockReset();
    // Each answer names its own list, so a catalogue wired to another's endpoint cannot pass.
    for (const entry of CATALOGUES) entry.endpoint.mockResolvedValue({from: entry.name});
});

describe.each(CATALOGUES)('pluginCatalogues — $name', ({name, catalogue, endpoint}) => {
    it('asks its endpoint once for the session and hands the answer to every caller', async () => {
        const answers = await Promise.all([catalogue().load(), catalogue().load()]);

        expect(answers).toEqual([{from: name}, {from: name}]);
        await expect(catalogue().load()).resolves.toEqual({from: name});
        expect(endpoint).toHaveBeenCalledTimes(1);
        expect(
            callsOfEach().reduce((sum, calls) => sum + calls, 0),
            'no other list was asked',
        ).toBe(1);
    });

    it('asks again after a failed read, after «Aggiorna» and after an account change, never after a portfolio mutation', async () => {
        endpoint.mockRejectedValueOnce(new Error('offline'));
        await expect(catalogue().load()).rejects.toThrow('offline');

        await catalogue().load();
        expect(endpoint, 'the failure was not kept').toHaveBeenCalledTimes(2);

        notifyPortfolioMutation('POST', '/api/v1/transactions/commit');
        await catalogue().load();
        expect(endpoint, 'a transaction commit changes no plugin list').toHaveBeenCalledTimes(2);

        requestPortfolioRefresh();
        await catalogue().load();
        expect(endpoint, '«Aggiorna» invalidates').toHaveBeenCalledTimes(3);

        nextAccount();
        expect(catalogue().peek(), 'nothing of the previous account').toBeUndefined();
        await catalogue().load();
        expect(endpoint).toHaveBeenCalledTimes(4);
    });
});

describe('pluginCatalogues — what a plugin settings write invalidates', () => {
    it('invalidatePluginCatalogues invalidates the four, keeping what each held', async () => {
        await loadAll();
        expect(callsOfEach(), 'precondition: one read each').toEqual([1, 1, 1, 1]);

        invalidatePluginCatalogues();

        expect(CATALOGUES.map((entry) => entry.catalogue().peek())).toEqual(CATALOGUES.map((entry) => ({from: entry.name})));
        await loadAll();
        expect(callsOfEach()).toEqual([2, 2, 2, 2]);
    });

    it.each<[SaveOutcome['kind'], string, () => void]>([
        ['saved', 'a write the server takes', () => api.update_plugin_settings_api_v1_settings_plugins_bulk_patch.mockResolvedValueOnce({})],
        ['conflict', 'a 409', () => api.update_plugin_settings_api_v1_settings_plugins_bulk_patch.mockRejectedValueOnce({isAxiosError: true, response: {status: 409}})],
        ['keyUnavailable', 'a 503', () => api.update_plugin_settings_api_v1_settings_plugins_bulk_patch.mockRejectedValueOnce({isAxiosError: true, response: {status: 503}})],
        ['refused', 'a 422 naming the field', () => api.update_plugin_settings_api_v1_settings_plugins_bulk_patch.mockRejectedValueOnce({isAxiosError: true, response: {status: 422, data: {detail: {results: [{field_key: 'api_key', success: false, error_code: 'INVALID_VALUE'}]}}}})],
        ['failed', 'no answer at all', () => api.update_plugin_settings_api_v1_settings_plugins_bulk_patch.mockRejectedValueOnce(new Error('network'))],
    ])('savePluginSettings, ending «%s» (%s), invalidates the four', async (kind, _label, arrange) => {
        await loadAll();
        arrange();

        await expect(savePluginSettings(ITEMS)).resolves.toMatchObject({kind});

        await loadAll();
        expect(callsOfEach()).toEqual([2, 2, 2, 2]);
    });
});
