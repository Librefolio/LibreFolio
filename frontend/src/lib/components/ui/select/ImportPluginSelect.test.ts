// @vitest-environment jsdom
/**
 * ImportPluginSelect — the select of a broker's import plugin, over the session's import-plugin list (PERF-1).
 *
 * Pinned:
 *   - a remount asks nothing more;
 *   - after a plugin settings write, «Aggiorna» or an account change the next mount reads the list again and shows the
 *     new answer;
 *   - the select and the broker icons (`brokerHelpers.ensurePluginIconsLoaded`) share one request.
 *
 * How it is tested: `$lib/api` is mocked with the two aliases. The chosen plugin's name, a value this file supplies, is
 * what says the list has arrived. The cache outlives a mount, so no case assumes it starts empty: each moves to an
 * account of its own where it needs a cold one, and counts the requests from its own baseline.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, render, screen, setupI18n, waitFor} from '$test/component';

const api = vi.hoisted(() => ({
    list_plugins_api_v1_brokers_import_plugins_get: vi.fn(),
    update_plugin_settings_api_v1_settings_plugins_bulk_patch: vi.fn(),
}));

vi.mock('$lib/api', () => ({zodiosApi: api, ApiError: class ApiError extends Error {}, axiosInstance: {}}));

import {transitionClientSession} from '$lib/stores/app/clientSession';
import {requestPortfolioRefresh} from '$lib/stores/portfolio/portfolioMutation';
import {savePluginSettings} from '$lib/features/plugin-settings/pluginSettingsApi';
import {ensurePluginIconsLoaded} from '$lib/utils/broker/brokerHelpers';
import ImportPluginSelect from './ImportPluginSelect.svelte';

const listPlugins = api.list_plugins_api_v1_brokers_import_plugins_get;
const CODE = 'perf1_import_plugin';
const plugins = (name: string) => [{code: CODE, name, description: 'Owned fixture plugin', detection_priority: 100}];

let accounts = 0;
const nextAccount = () => transitionClientSession(`import-plugin-select-${++accounts}`);

/** Mount the select with the owned plugin chosen, and wait until its name, which only the list knows, is shown. */
async function mountShowing(name: string) {
    render(ImportPluginSelect, {value: CODE});
    await waitFor(() => expect(screen.getByTestId('import-plugin-select')).toHaveTextContent(name));
}

beforeAll(async () => {
    await setupI18n();
    nextAccount();
});

beforeEach(() => {
    nextAccount();
    listPlugins.mockReset().mockResolvedValue(plugins('Owned Import One'));
    api.update_plugin_settings_api_v1_settings_plugins_bulk_patch.mockReset().mockResolvedValue({});
});

afterEach(() => {
    cleanup();
});

describe('ImportPluginSelect — the session’s plugin list', () => {
    it('shares one request with the broker icons of the same account', async () => {
        nextAccount();
        listPlugins.mockClear();

        await ensurePluginIconsLoaded();
        await mountShowing('Owned Import One');

        expect(listPlugins).toHaveBeenCalledTimes(1);
    });

    it('a remount asks nothing more', async () => {
        await mountShowing('Owned Import One');
        cleanup();
        const asked = listPlugins.mock.calls.length;

        await mountShowing('Owned Import One');

        expect(listPlugins).toHaveBeenCalledTimes(asked);
    });

    it.each(['a plugin settings write', '«Aggiorna»', 'an account change'] as const)('after %s the next mount reads the list again and shows the new answer', async (change) => {
        await mountShowing('Owned Import One');
        cleanup();
        listPlugins.mockClear().mockResolvedValue(plugins('Owned Import Two'));

        if (change === '«Aggiorna»') requestPortfolioRefresh();
        else if (change === 'an account change') nextAccount();
        else await savePluginSettings([{family: 'brim', plugin_code: CODE, field_key: 'api_key', scope: 'system', secret_value: 'test-value'}]);

        await mountShowing('Owned Import Two');
        expect(listPlugins).toHaveBeenCalledTimes(1);
    });
});
