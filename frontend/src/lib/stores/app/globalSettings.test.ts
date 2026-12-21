// @vitest-environment jsdom
/**
 * globalSettings — the `global_settings` entry of localStorage: what is read, what is written, and under which key.
 *
 * The key is the instance's, not a user's: no `lf_<id>_` prefix. The cache is read once, when the module loads, so each
 * case seeds storage with literal strings, resets the module registry and imports the store again. jsdom gives a
 * `window`, so the cases hold whether the store guards its storage on `browser` or on `window`.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {get} from 'svelte/store';

const api = vi.hoisted(() => ({list: vi.fn(), bulk: vi.fn()}));

vi.mock('$app/environment', () => ({browser: true}));
vi.mock('$lib/api', () => ({
    zodiosApi: {
        list_global_settings_api_v1_settings_global_get: api.list,
        bulk_update_global_settings_api_v1_settings_global_bulk_patch: api.bulk,
    },
}));

const DEFAULTS = {
    default_language: 'en',
    default_currency: 'EUR',
    default_theme: 'auto',
    default_chart_line_shape: 'segments',
    session_ttl_hours: 24,
    max_file_upload_mb: 10,
    scheduler_enabled: true,
    scheduler_current_price_frequency_minutes: 10,
    scheduler_history_sync_times: '06:00,23:00',
    scheduler_history_sync_days: 'mon,tue,wed,thu,fri,sat',
    scheduler_history_sync_horizon_days: 14,
};

const backing = new Map<string, string>();

/** The store as a fresh page load builds it. */
async function loadModule() {
    vi.resetModules();
    const {globalSettings} = await import('./globalSettings');
    return globalSettings;
}

/** The stored entry, parsed; the premise that it is the only entry there is. */
function written(): unknown {
    expect([...backing.keys()]).toEqual(['global_settings']);
    return JSON.parse(backing.get('global_settings')!);
}

beforeEach(() => {
    backing.clear();
    vi.stubGlobal('localStorage', {
        getItem: (key: string) => backing.get(key) ?? null,
        setItem: (key: string, value: string) => void backing.set(key, value),
        removeItem: (key: string) => void backing.delete(key),
    });
    api.list.mockReset();
    api.bulk.mockReset();
});

afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
});

describe('globalSettings — read when the module loads', () => {
    it('takes the defaults when nothing is stored, and writes nothing', async () => {
        const store = await loadModule();

        expect(get(store)).toEqual(DEFAULTS);
        expect([...backing]).toEqual([]);
    });

    it('lays the stored JSON over the defaults', async () => {
        backing.set('global_settings', '{"default_currency":"GBP","session_ttl_hours":48,"scheduler_enabled":false}');
        const store = await loadModule();

        expect(get(store)).toEqual({...DEFAULTS, default_currency: 'GBP', session_ttl_hours: 48, scheduler_enabled: false});
    });

    it.each(['{not json', 'GBP', ''])('falls back to the defaults for %j, without throwing and without touching the entry', async (raw) => {
        backing.set('global_settings', raw);
        const store = await loadModule();

        expect(get(store)).toEqual(DEFAULTS);
        expect([...backing]).toEqual([['global_settings', raw]]);
    });

    it('is not user-scoped: a session user neither changes the key nor empties the store', async () => {
        backing.set('global_settings', '{"default_currency":"GBP"}');
        const store = await loadModule();
        const {transitionClientSession} = await import('$lib/stores/app/clientSession');

        transitionClientSession(7);
        transitionClientSession(8);
        expect(store.get().default_currency).toBe('GBP');

        store.setDirect({default_currency: 'CHF'});
        expect(written()).toEqual({...DEFAULTS, default_currency: 'CHF'});
    });
});

describe('globalSettings — written as JSON under global_settings', () => {
    it('after load(), with numbers and booleans typed', async () => {
        api.list.mockResolvedValue({
            items: [
                {key: 'default_currency', value: 'GBP'},
                {key: 'session_ttl_hours', value: '48'},
                {key: 'scheduler_enabled', value: 'false'},
            ],
        });
        const store = await loadModule();

        await store.load();

        expect(written()).toEqual({...DEFAULTS, default_currency: 'GBP', session_ttl_hours: 48, scheduler_enabled: false});
    });

    it('not after a load() that fails', async () => {
        vi.spyOn(console, 'error').mockImplementation(() => {});
        api.list.mockRejectedValue(new Error('synthetic: offline'));
        const store = await loadModule();

        await store.load();

        expect([...backing]).toEqual([]);
    });

    it('after updateSetting()', async () => {
        api.bulk.mockResolvedValue({});
        const store = await loadModule();

        await expect(store.updateSetting('max_file_upload_mb', '25')).resolves.toBe(true);

        expect(written()).toEqual({...DEFAULTS, max_file_upload_mb: 25});
    });

    it('after setDirect()', async () => {
        const store = await loadModule();

        store.setDirect({default_theme: 'dark'});

        expect(written()).toEqual({...DEFAULTS, default_theme: 'dark'});
    });

    it('is removed by clear(), which puts the defaults back', async () => {
        backing.set('global_settings', '{"default_currency":"GBP"}');
        const store = await loadModule();
        expect(store.get().default_currency, 'premise: the cache was read').toBe('GBP');

        store.clear();

        expect([...backing]).toEqual([]);
        expect(get(store)).toEqual(DEFAULTS);
    });
});
