/**
 * providerHelpers, section 3 — the asset providers' cache behind the badges and icons, over the session's provider
 * list (PERF-1).
 *
 * Pinned:
 *   - `ensureAssetProvidersCached()` never throws; concurrent calls share one request;
 *   - a failed read is not kept: the next call asks again;
 *   - «Aggiorna» and a plugin settings write make the next call ask again; until the new answer is in, the getters
 *     keep the old values; `assetProvidersVersion` moves when it lands; a portfolio mutation asks nothing;
 *   - an account change empties the getters at once (`configured` is per user), and a read that was out never fills
 *     them with the previous account's answer.
 *
 * And the badge's colour, by provider (round 5): each on the roles of its family, never a palette class.
 *
 * Node environment. `$lib/api` is mocked with the two aliases. The cache is module state, so each case imports a fresh
 * graph (`vi.resetModules()`) and takes `clientSession`, the bus and `savePluginSettings` from it; `load()` makes the
 * first transition, which runs no resetter. The cold import is paid once in `beforeAll`.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {get} from 'svelte/store';

const api = vi.hoisted(() => ({
    list_providers_api_v1_assets_provider_get: vi.fn(),
    update_plugin_settings_api_v1_settings_plugins_bulk_patch: vi.fn(),
}));

vi.mock('$lib/api', () => ({zodiosApi: api, ApiError: class ApiError extends Error {}}));

const listProviders = api.list_providers_api_v1_assets_provider_get;

const providers = (name: string) => [
    {
        code: 'perf1_provider',
        name,
        icon_url: '/icons/perf1.png',
        kind: 'parametric_generation',
        accepted_identifier_types: ['ISIN'],
        params_schema: [{key: 'mic'}],
        attribution: {text: 'Powered by Perf', url: 'https://provider.invalid/'},
    },
];
const ITEMS = [{family: 'asset' as const, plugin_code: 'perf1_provider', field_key: 'api_key', scope: 'system' as const, secret_value: 'test-value'}];

async function load() {
    const session = await import('$lib/stores/app/clientSession');
    session.transitionClientSession('provider-helpers-first');
    const helpers = await import('$lib/utils/providerHelpers');
    const bus = await import('$lib/stores/portfolio/portfolioMutation');
    const settings = await import('$lib/features/plugin-settings/pluginSettingsApi');
    return {session, helpers, bus, settings};
}

type Helpers = Awaited<ReturnType<typeof load>>['helpers'];

function expectKnown(helpers: Helpers, name: string) {
    expect(helpers.getAssetProviderName('perf1_provider')).toBe(name);
    expect(helpers.getAssetProviderIconUrl('perf1_provider')).toBe('/icons/perf1.png');
}

function expectUnknown(helpers: Helpers) {
    expect(helpers.getAssetProviderName('perf1_provider')).toBe('perf1_provider');
    expect(helpers.getAssetProviderIconUrl('perf1_provider')).toBeNull();
    expect(helpers.getAssetProviderAcceptedTypes('perf1_provider')).toEqual([]);
    expect(helpers.getAssetProviderParamKeys('perf1_provider')).toBeNull();
    expect(helpers.getAssetProviderAttribution('perf1_provider')).toBeNull();
    expect(helpers.getAssetProviderKind('perf1_provider')).toBe('online_scraper');
}

function deferred<T>() {
    let resolve!: (value: T) => void;
    let reject!: (reason: unknown) => void;
    const promise = new Promise<T>((yes, no) => {
        resolve = yes;
        reject = no;
    });
    return {promise, resolve, reject};
}

beforeAll(async () => {
    await load();
});

beforeEach(() => {
    vi.resetModules();
    listProviders.mockReset().mockResolvedValue(providers('Perf One'));
    api.update_plugin_settings_api_v1_settings_plugins_bulk_patch.mockReset().mockResolvedValue({});
});

afterEach(async () => {
    await vi.dynamicImportSettled();
});

describe('ensureAssetProvidersCached — one read for the session', () => {
    it('concurrent and later calls share one request', async () => {
        const {helpers} = await load();

        await Promise.all([helpers.ensureAssetProvidersCached(), helpers.ensureAssetProvidersCached()]);
        await helpers.ensureAssetProvidersCached();

        expectKnown(helpers, 'Perf One');
        expect(listProviders).toHaveBeenCalledTimes(1);
    });

    it('a failed read does not throw and is asked again at the next call, which brings the providers', async () => {
        listProviders.mockRejectedValueOnce(new Error('offline'));
        const {helpers} = await load();

        await expect(helpers.ensureAssetProvidersCached()).resolves.toBeUndefined();
        expectUnknown(helpers);

        await helpers.ensureAssetProvidersCached();

        expect(listProviders).toHaveBeenCalledTimes(2);
        expectKnown(helpers, 'Perf One');
    });
});

describe('PROVIDER_COLORS — every provider with a colour of its own takes the roles of one family (round 5, D4)', () => {
    const ROLES = {
        ECB: 'bg-lf-cat-etf-soft text-lf-cat-etf-on-soft',
        FRANKFURTER: 'bg-lf-cat-fund-soft text-lf-cat-fund-on-soft',
        FIXED_RATE: 'bg-lf-kind-cocoa-soft text-lf-kind-cocoa',
        MANUAL: 'bg-lf-warning-soft text-lf-warning-on-soft',
    };

    it('the four, and the neutral for any other', async () => {
        const {helpers} = await load();

        expect(helpers.PROVIDER_COLORS).toEqual(ROLES);
        expect(helpers.DEFAULT_PROVIDER_COLOR).toBe('bg-lf-neutral text-lf-secondary');
    });

    it('the badges draw them', async () => {
        const {helpers} = await load();

        for (const [code, roles] of Object.entries(ROLES)) {
            expect(helpers.fxProviderBadgeHtml(code), code).toContain(` ${roles}"`);
            expect(helpers.assetProviderBadgeHtml(code), code).toContain(` ${roles}"`);
        }
        expect(helpers.fxProviderBadgeHtml('BOE')).toContain(` ${helpers.DEFAULT_PROVIDER_COLOR}"`);
    });
});

describe('assetProviderBadgeHtml — a source icon that cannot load (PV-I4)', () => {
    it('gives way to the generic source icon', async () => {
        const {helpers} = await load();
        await helpers.ensureAssetProvidersCached();

        const html = helpers.assetProviderBadgeHtml('perf1_provider');

        expect(html).toContain('data-fallbacks="[&quot;/icons/generic/source.svg&quot;]" data-hide-on-error="display"');
    });
});

describe('ensureAssetProvidersCached — what reads the list again', () => {
    it('after «Aggiorna» the next call asks again; the old values stand until the new answer, then the version moves', async () => {
        const {helpers, bus} = await load();
        await helpers.ensureAssetProvidersCached();
        const reply = deferred<ReturnType<typeof providers>>();
        listProviders.mockReturnValueOnce(reply.promise);
        const before = get(helpers.assetProvidersVersion);

        bus.requestPortfolioRefresh();
        expectKnown(helpers, 'Perf One');
        const loading = helpers.ensureAssetProvidersCached();

        expect(listProviders).toHaveBeenCalledTimes(2);
        expectKnown(helpers, 'Perf One');
        reply.resolve(providers('Perf Two'));
        await loading;
        expectKnown(helpers, 'Perf Two');
        expect(get(helpers.assetProvidersVersion)).not.toBe(before);
    });

    it('after a plugin settings write the next call asks again', async () => {
        const {helpers, settings} = await load();
        await helpers.ensureAssetProvidersCached();
        listProviders.mockResolvedValue(providers('Perf Two'));

        await settings.savePluginSettings(ITEMS);
        await helpers.ensureAssetProvidersCached();

        expect(listProviders).toHaveBeenCalledTimes(2);
        expectKnown(helpers, 'Perf Two');
    });

    it('a transaction commit asks nothing', async () => {
        const {helpers, bus} = await load();
        await helpers.ensureAssetProvidersCached();

        bus.notifyPortfolioMutation('POST', '/api/v1/transactions/commit');
        await helpers.ensureAssetProvidersCached();

        expect(listProviders).toHaveBeenCalledTimes(1);
        expectKnown(helpers, 'Perf One');
    });
});

describe('ensureAssetProvidersCached — another account', () => {
    it('empties the getters at once, and the next call asks for the new account', async () => {
        const {helpers, session} = await load();
        await helpers.ensureAssetProvidersCached();
        expectKnown(helpers, 'Perf One');

        session.transitionClientSession('provider-helpers-second');

        expectUnknown(helpers);
        listProviders.mockResolvedValue(providers('Perf Two'));
        await helpers.ensureAssetProvidersCached();
        expect(listProviders).toHaveBeenCalledTimes(2);
        expectKnown(helpers, 'Perf Two');
    });

    it('a read out across an account change never fills the getters with the previous account’s answer', async () => {
        const older = deferred<ReturnType<typeof providers>>();
        listProviders.mockReturnValueOnce(older.promise).mockResolvedValue(providers('Second account'));
        const {helpers, session} = await load();
        const waiting = helpers.ensureAssetProvidersCached();

        session.transitionClientSession('provider-helpers-second');
        older.resolve(providers('First account'));

        await expect(waiting).resolves.toBeUndefined();
        expect(helpers.getAssetProviderName('perf1_provider')).not.toBe('First account');
        await helpers.ensureAssetProvidersCached();
        expectKnown(helpers, 'Second account');
        expect(listProviders).toHaveBeenCalledTimes(2);
    });
});
