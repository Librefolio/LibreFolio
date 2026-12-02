/**
 * defaultDisplayCurrency — the currency a page starts in (R2 / N).
 *
 * Written RED-FIRST, before the store exists. The developer's decision («Dalla Default Currency dell'utente: è un
 * difetto»): a page that opens on a display currency takes the Default Currency of the user
 * (`userSettings.base_currency`), the instance setting (`globalSettings.default_currency`, «Default currency for new
 * users») only when the user has none, and EUR when neither names one. The Dashboard, both broker pages, the assets
 * risk panel and the FX AI Export will all read it from one derived store exported by `settings.ts`: this file pins the
 * store's rule, `e2e/portfolio/default-currency.spec.ts` the pages that read it.
 *
 * The two stores are driven through their own synchronous surface only (`setDirect`, `reset`, `clear`), never through a
 * load: `$lib/api` is replaced by a client whose every call fails, so a case that reached the network would say so
 * instead of waiting on it. `$app/environment` stays the shared mock (`browser: false`), which keeps both stores off
 * `localStorage`, and both are reset around every case: no case inherits a neighbour's settings.
 *
 * The second describe is the one place this file loads. It used to pin how `globalSettings.load()` read
 * `enable_registration` (K, step 22), the bool the login page followed to offer «Register here». Accounts lot A5a
 * replaced that setting with `registration_mode` (`open`, `invite`, `disabled`), and A5b moved the login page onto the
 * public instance configuration (`instanceConfig.config.accounts.registration_mode`, which also knows when
 * `LIBREFOLIO_REGISTRATION` pins the mode). So the describe now pins the store's new truth: `enable_registration` is
 * gone from it — not in its defaults, not after a load — and `registration_mode`, read by nobody through this store,
 * arrives as the plain string the server sent, like the other string settings. `GET /settings/global` is answered one
 * call at a time (`mockResolvedValueOnce`); the client fails again right after.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {get, type Readable} from 'svelte/store';

vi.mock('$lib/api', () => {
    function offline(operation: string) {
        return vi.fn(async () => {
            throw new Error(`settings.test.ts drives the stores without the network, yet ${operation} was called`);
        });
    }
    return {
        zodiosApi: {
            get_user_settings_endpoint_api_v1_settings_user_get: offline('GET /settings/user'),
            update_user_settings_endpoint_api_v1_settings_user_put: offline('PUT /settings/user'),
            list_global_settings_api_v1_settings_global_get: offline('GET /settings/global'),
            bulk_update_global_settings_api_v1_settings_global_bulk_patch: offline('PATCH /settings/global/bulk'),
        },
        ApiError: class ApiError extends Error {},
        axiosInstance: {},
    };
});

import {zodiosApi} from '$lib/api';
import {defaultDisplayCurrency, userSettings, type UserSettings} from '$lib/stores/app/settings';
import {globalSettings} from '$lib/stores/app/globalSettings';
import {transitionClientSession} from '$lib/stores/app/clientSession';

/** User settings naming this Default Currency, everything else at what a new account gets. */
function settingsWith(base_currency: string): UserSettings {
    return {language: 'en', base_currency, avatar_url: null, ui_preferences: {}, ui_preference_defaults: {theme: 'auto', chart_line_shape: 'segments'}};
}

/**
 * The store under test. Read through here so that, while `settings.ts` does not export it, every case fails on a
 * message naming the export: `get(undefined)` would answer `undefined` without a word.
 */
function displayCurrency(): Readable<string> {
    expect(typeof (defaultDisplayCurrency as Readable<string> | undefined)?.subscribe, 'settings.ts exports defaultDisplayCurrency, a readable store of the currency a page starts in').toBe('function');
    return defaultDisplayCurrency;
}

function resetStores(): void {
    userSettings.reset();
    globalSettings.clear();
}

describe('defaultDisplayCurrency — the Default Currency of the user first, the instance setting only as a fallback', () => {
    beforeEach(resetStores);
    afterEach(resetStores);

    it('is the Default Currency of the user when there is one, whatever the instance says', () => {
        globalSettings.setDirect({default_currency: 'GBP'});
        userSettings.setDirect(settingsWith('USD'));

        expect(get(displayCurrency())).toBe('USD');
    });

    it('is the instance setting while no user settings are loaded', () => {
        globalSettings.setDirect({default_currency: 'GBP'});

        expect(userSettings.get(), 'premise: no user settings are loaded').toBeNull();
        expect(get(displayCurrency())).toBe('GBP');
    });

    it('reads an empty Default Currency as none, and falls back to the instance setting', () => {
        globalSettings.setDirect({default_currency: 'GBP'});
        userSettings.setDirect(settingsWith(''));

        expect(get(displayCurrency())).toBe('GBP');
    });

    it('is EUR when neither the user nor the instance names a currency', () => {
        // Emptied rather than cleared: the store's own instance default is EUR too, and the EUR below could come from it.
        globalSettings.setDirect({default_currency: ''});
        userSettings.setDirect(settingsWith(''));

        expect(get(displayCurrency())).toBe('EUR');

        userSettings.reset();
        expect(get(displayCurrency()), 'and with no user settings at all').toBe('EUR');
    });

    it('moves a subscriber to the Default Currency of the user when the user settings arrive after the instance ones', () => {
        globalSettings.setDirect({default_currency: 'GBP'});
        const seen: string[] = [];
        const unsubscribe = displayCurrency().subscribe((currency) => seen.push(currency));
        try {
            expect(seen, 'before the user settings: the instance setting').toEqual(['GBP']);

            userSettings.setDirect(settingsWith('USD'));

            expect(seen, 'once they arrive: the Default Currency of the user, on the same subscription').toEqual(['GBP', 'USD']);
        } finally {
            unsubscribe();
        }
    });
});

describe('userSettings.updateUiPreference — optimistic write of one interface preference (lot UIP)', () => {
    const putSettings = vi.mocked(zodiosApi.update_user_settings_endpoint_api_v1_settings_user_put);

    function withOwn(own: UserSettings['ui_preferences']): UserSettings {
        return {...settingsWith('EUR'), ui_preferences: own};
    }

    beforeEach(() => {
        resetStores();
        putSettings.mockReset();
    });
    afterEach(() => {
        resetStores();
        putSettings.mockReset();
    });

    it('shows the new value before the PUT resolves, and sends only that key', async () => {
        userSettings.setDirect(withOwn({}));
        let release!: (value: UserSettings) => void;
        putSettings.mockImplementationOnce(() => new Promise((resolve) => (release = resolve as typeof release)) as never);

        const pending = userSettings.updateUiPreference('chart_line_shape', 'steps');

        expect(userSettings.get()?.ui_preferences, 'optimistic: visible while the request is in flight').toEqual({chart_line_shape: 'steps'});
        expect(putSettings).toHaveBeenCalledTimes(1);
        expect(putSettings.mock.calls[0][0], 'body is exactly the one key').toEqual({ui_preferences: {chart_line_shape: 'steps'}});

        release(withOwn({chart_line_shape: 'steps'}));
        expect(await pending).toBe(true);
    });

    it('sends null to remove a key', async () => {
        userSettings.setDirect(withOwn({theme: 'dark'}));
        putSettings.mockResolvedValueOnce(withOwn({}) as never);

        expect(await userSettings.updateUiPreference('theme', null)).toBe(true);

        expect(putSettings.mock.calls[0][0]).toEqual({ui_preferences: {theme: null}});
    });

    it('stores the server response on success, not its own guess', async () => {
        userSettings.setDirect(withOwn({}));
        // The server also holds a key another tab wrote: the response wins.
        putSettings.mockResolvedValueOnce(withOwn({theme: 'dark', chart_line_shape: 'spline'}) as never);

        await userSettings.updateUiPreference('theme', 'dark');

        expect(userSettings.get()?.ui_preferences).toEqual({theme: 'dark', chart_line_shape: 'spline'});
    });

    it('restores the previous own value on failure and returns false', async () => {
        userSettings.setDirect(withOwn({theme: 'light'}));
        putSettings.mockRejectedValueOnce(new Error('boom'));
        const consoleError = vi.spyOn(console, 'error').mockImplementation(() => {});
        try {
            expect(await userSettings.updateUiPreference('theme', 'dark')).toBe(false);
        } finally {
            consoleError.mockRestore();
        }

        expect(userSettings.get()?.ui_preferences).toEqual({theme: 'light'});
    });

    it('restores the absence of a key on failure', async () => {
        userSettings.setDirect(withOwn({}));
        putSettings.mockRejectedValueOnce(new Error('boom'));
        const consoleError = vi.spyOn(console, 'error').mockImplementation(() => {});
        try {
            expect(await userSettings.updateUiPreference('chart_line_shape', 'steps')).toBe(false);
        } finally {
            consoleError.mockRestore();
        }

        expect(userSettings.get()?.ui_preferences, 'no own key again').toEqual({});
        expect('chart_line_shape' in (userSettings.get()?.ui_preferences ?? {})).toBe(false);
    });

    /*
     * Writes in a row (UIP queue). Seen in an E2E log: the user picks `spline`, then `steps` 6 ms later; the two PUTs
     * raced on a two-process server, spline committed last, and a late answer also overwrote the newer choice on the
     * client. The contract: one PUT in flight at a time, sent in call order; the answer of a write that a later call
     * (any key) superseded never replaces the store; a failed write puts its key back only when no later call wrote that
     * key; a write still queued when the client session changes is never sent. Every answer below is a promise settled
     * by hand, every one queued before the first call, and every one settled in `finally`: the store is a singleton, so a
     * write left pending would hold the queue of every later case.
     */
    interface Deferred<T> {
        promise: Promise<T>;
        resolve: (value: T) => void;
        reject: (reason: unknown) => void;
        settled: boolean;
    }

    function deferred<T>(): Deferred<T> {
        const d = {settled: false} as Deferred<T>;
        d.promise = new Promise<T>((resolve, reject) => {
            d.resolve = (value) => {
                d.settled = true;
                resolve(value);
            };
            d.reject = (reason) => {
                d.settled = true;
                reject(reason);
            };
        });
        return d;
    }

    /** Queue one hand-settled answer per PUT, in the order the PUTs leave. */
    function answerPutsWith(...answers: Deferred<UserSettings>[]): void {
        for (const answer of answers) putSettings.mockImplementationOnce(() => answer.promise as never);
    }

    /** Let every pending continuation run: no timer, only the microtask queue. */
    async function flush(): Promise<void> {
        for (let i = 0; i < 20; i++) await Promise.resolve();
    }

    /** Settle whatever a failed assertion left open, then wait for every write to finish. */
    async function settleAll(answers: Deferred<UserSettings>[], pending: Promise<boolean>[]): Promise<void> {
        for (const answer of answers) if (!answer.settled) answer.resolve(withOwn({}));
        await Promise.allSettled(pending);
        await flush();
    }

    function putBody(call: number): unknown {
        return putSettings.mock.calls[call]?.[0];
    }

    it('sends one PUT at a time, in call order: the second leaves only after the first settles (queue)', async () => {
        userSettings.setDirect(withOwn({}));
        const first = deferred<UserSettings>();
        const second = deferred<UserSettings>();
        answerPutsWith(first, second);
        const pending: Promise<boolean>[] = [];
        try {
            pending.push(userSettings.updateUiPreference('chart_line_shape', 'spline'));
            pending.push(userSettings.updateUiPreference('chart_line_shape', 'steps'));

            expect(userSettings.get()?.ui_preferences, 'optimistic: the newest choice shows at once').toEqual({chart_line_shape: 'steps'});
            await flush();
            expect(putSettings, 'only one PUT in flight while the first is unanswered').toHaveBeenCalledTimes(1);
            expect(putBody(0), 'the first PUT carries the first choice').toEqual({ui_preferences: {chart_line_shape: 'spline'}});

            first.resolve(withOwn({chart_line_shape: 'spline'}));
            await vi.waitFor(() => expect(putSettings, 'the second PUT leaves once the first settled').toHaveBeenCalledTimes(2));
            expect(putBody(1), 'the second PUT carries the newest choice').toEqual({ui_preferences: {chart_line_shape: 'steps'}});
            expect(userSettings.get()?.ui_preferences, 'the superseded answer (spline) does not replace the store').toEqual({chart_line_shape: 'steps'});

            second.resolve(withOwn({chart_line_shape: 'steps'}));
            expect(await Promise.all(pending), 'both writes succeed').toEqual([true, true]);
            expect(userSettings.get()?.ui_preferences).toEqual({chart_line_shape: 'steps'});
        } finally {
            await settleAll([first, second], pending);
        }
    });

    it('keeps the newest choice of a key when the older answer arrives last', async () => {
        userSettings.setDirect(withOwn({}));
        const first = deferred<UserSettings>();
        const second = deferred<UserSettings>();
        answerPutsWith(first, second);
        const pending: Promise<boolean>[] = [];
        try {
            pending.push(userSettings.updateUiPreference('chart_line_shape', 'spline'));
            pending.push(userSettings.updateUiPreference('chart_line_shape', 'steps'));

            // The answer to the newest write is ready before the older one: queued, it is simply waiting for its PUT.
            second.resolve(withOwn({chart_line_shape: 'steps'}));
            await flush();
            first.resolve(withOwn({chart_line_shape: 'spline'}));

            expect(await Promise.all(pending), 'both writes succeed').toEqual([true, true]);
            expect(userSettings.get()?.ui_preferences, 'the late answer of the older write does not overwrite the newer choice').toEqual({chart_line_shape: 'steps'});
        } finally {
            await settleAll([first, second], pending);
        }
    });

    it('discards the answer of a write superseded by a write of another key', async () => {
        userSettings.setDirect(withOwn({}));
        const first = deferred<UserSettings>();
        const second = deferred<UserSettings>();
        answerPutsWith(first, second);
        const pending: Promise<boolean>[] = [];
        try {
            pending.push(userSettings.updateUiPreference('theme', 'dark'));
            pending.push(userSettings.updateUiPreference('chart_line_shape', 'steps'));
            expect(userSettings.get()?.ui_preferences, 'optimistic: both choices show at once').toEqual({theme: 'dark', chart_line_shape: 'steps'});

            // The server answers the theme write while the line shape write is still queued: it knows only the theme.
            first.resolve(withOwn({theme: 'dark'}));
            expect(await pending[0], 'the theme write succeeded').toBe(true);
            await flush();
            expect(userSettings.get()?.ui_preferences, 'the superseded answer does not drop the queued choice').toEqual({theme: 'dark', chart_line_shape: 'steps'});

            second.resolve(withOwn({theme: 'dark', chart_line_shape: 'steps'}));
            expect(await pending[1], 'the line shape write succeeded').toBe(true);
            expect(userSettings.get()?.ui_preferences, 'the latest answer replaces the store').toEqual({theme: 'dark', chart_line_shape: 'steps'});
        } finally {
            await settleAll([first, second], pending);
        }
    });

    it('keeps both keys written together when the answers arrive in reverse order', async () => {
        userSettings.setDirect(withOwn({}));
        const first = deferred<UserSettings>();
        const second = deferred<UserSettings>();
        answerPutsWith(first, second);
        const pending: Promise<boolean>[] = [];
        try {
            pending.push(userSettings.updateUiPreference('theme', 'dark'));
            pending.push(userSettings.updateUiPreference('chart_line_shape', 'steps'));

            // The newest answer (both keys) is ready first, the older one (theme only, the server before the second
            // write) last: whatever order they come in, the store ends with both.
            second.resolve(withOwn({theme: 'dark', chart_line_shape: 'steps'}));
            await flush();
            first.resolve(withOwn({theme: 'dark'}));

            expect(await Promise.all(pending), 'both writes succeed').toEqual([true, true]);
            expect(userSettings.get()?.ui_preferences, 'the most recent choice of every key wins').toEqual({theme: 'dark', chart_line_shape: 'steps'});
        } finally {
            await settleAll([first, second], pending);
        }
    });

    it('does not undo a newer choice of the same key when the superseded write fails', async () => {
        userSettings.setDirect(withOwn({}));
        const first = deferred<UserSettings>();
        const second = deferred<UserSettings>();
        answerPutsWith(first, second);
        const pending: Promise<boolean>[] = [];
        const consoleError = vi.spyOn(console, 'error').mockImplementation(() => {});
        try {
            pending.push(userSettings.updateUiPreference('chart_line_shape', 'spline'));
            pending.push(userSettings.updateUiPreference('chart_line_shape', 'steps'));

            await flush();
            first.reject(new Error('boom'));
            expect(await pending[0], 'the spline write failed').toBe(false);
            await flush();
            expect(userSettings.get()?.ui_preferences, 'the failure of the older write leaves the newer choice in place').toEqual({chart_line_shape: 'steps'});

            second.resolve(withOwn({chart_line_shape: 'steps'}));
            expect(await pending[1], 'the steps write succeeded').toBe(true);
            expect(userSettings.get()?.ui_preferences).toEqual({chart_line_shape: 'steps'});
        } finally {
            await settleAll([first, second], pending);
            consoleError.mockRestore();
        }
    });

    it('does not undo a newer choice of the same key when the superseded write fails after the newer answer', async () => {
        userSettings.setDirect(withOwn({}));
        const first = deferred<UserSettings>();
        const second = deferred<UserSettings>();
        answerPutsWith(first, second);
        const pending: Promise<boolean>[] = [];
        const consoleError = vi.spyOn(console, 'error').mockImplementation(() => {});
        try {
            pending.push(userSettings.updateUiPreference('chart_line_shape', 'spline'));
            pending.push(userSettings.updateUiPreference('chart_line_shape', 'steps'));

            // The newer answer is ready first; the older write fails last. Only a resolve is staged ahead: a rejection
            // staged before its PUT leaves would go unhandled.
            second.resolve(withOwn({chart_line_shape: 'steps'}));
            await flush();
            first.reject(new Error('boom'));

            expect(await Promise.all(pending), 'the spline write failed, the steps write succeeded').toEqual([false, true]);
            expect(userSettings.get()?.ui_preferences, 'the late failure does not put back the value before spline').toEqual({chart_line_shape: 'steps'});
        } finally {
            await settleAll([first, second], pending);
            consoleError.mockRestore();
        }
    });

    it('still puts back the previous value of a failed write when no later call wrote that key (guard, green today)', async () => {
        userSettings.setDirect(withOwn({theme: 'light'}));
        const first = deferred<UserSettings>();
        const second = deferred<UserSettings>();
        answerPutsWith(first, second);
        const pending: Promise<boolean>[] = [];
        const consoleError = vi.spyOn(console, 'error').mockImplementation(() => {});
        try {
            pending.push(userSettings.updateUiPreference('theme', 'dark'));
            pending.push(userSettings.updateUiPreference('chart_line_shape', 'steps'));

            await flush();
            first.reject(new Error('boom'));
            expect(await pending[0], 'the theme write failed').toBe(false);
            await flush();
            expect(userSettings.get()?.ui_preferences, 'theme back to light, the queued line shape untouched').toEqual({theme: 'light', chart_line_shape: 'steps'});

            second.resolve(withOwn({theme: 'light', chart_line_shape: 'steps'}));
            expect(await pending[1], 'the line shape write succeeded').toBe(true);
            expect(userSettings.get()?.ui_preferences).toEqual({theme: 'light', chart_line_shape: 'steps'});
        } finally {
            await settleAll([first, second], pending);
            consoleError.mockRestore();
        }
    });

    it('never sends a write still queued when the client session changes, and returns false', async () => {
        // A fresh identity each run: the same id twice does not move the generation.
        const run = `${Date.now()}-${Math.random().toString(36).slice(2)}`;
        transitionClientSession(`settings-test-before-${run}`);
        userSettings.setDirect(withOwn({}));
        const first = deferred<UserSettings>();
        const second = deferred<UserSettings>();
        answerPutsWith(first, second);
        const pending: Promise<boolean>[] = [];
        try {
            pending.push(userSettings.updateUiPreference('theme', 'dark'));
            pending.push(userSettings.updateUiPreference('chart_line_shape', 'steps'));

            // Logout/login while the theme write is in flight and the line shape write is queued.
            transitionClientSession(`settings-test-after-${run}`);
            await flush();
            expect(putSettings, 'only the write in flight has left').toHaveBeenCalledTimes(1);
            first.resolve(withOwn({theme: 'dark'}));

            expect(await Promise.all(pending), 'neither write counts for the new session').toEqual([false, false]);
            await flush();
            expect(putSettings, 'the queued write never left').toHaveBeenCalledTimes(1);
            expect(userSettings.get(), 'the old session answer does not fill the new session store').toBeNull();
        } finally {
            await settleAll([first, second], pending);
            transitionClientSession(null);
        }
    });
});

describe('globalSettings.load() — enable_registration is gone, registration_mode arrives as a plain string (A5b)', () => {
    const listGlobalSettings = vi.mocked(zodiosApi.list_global_settings_api_v1_settings_global_get);

    /**
     * The store as these cases read it: every key it holds, typed `unknown` on purpose — `enable_registration` must not
     * be there at all, and `registration_mode` is no field of the `GlobalSettings` interface — with `default_currency`,
     * the witness that a load took its answer.
     */
    function observed(): Record<string, unknown> & {default_currency: string} {
        return globalSettings.get() as unknown as Record<string, unknown> & {default_currency: string};
    }

    /** One row of `GET /settings/global`, as the backend sends it. */
    function row(key: string, value: string, value_type: 'bool' | 'int' | 'string' | 'str') {
        return {key, value, value_type};
    }

    /**
     * What the server sends today, `default_currency` aside (the witness adds it): every key of the backend's
     * `GLOBAL_SETTINGS_DEFAULTS` (`schemas/settings.py`) at its default — `registration_mode` among them, no
     * `enable_registration`.
     */
    const SERVER_ROWS = [
        row('session_ttl_hours', '24', 'int'),
        row('registration_mode', 'open', 'string'),
        row('require_email_verification', 'false', 'bool'),
        row('max_file_upload_mb', '10', 'int'),
        row('scheduler_enabled', 'true', 'bool'),
        row('scheduler_current_price_frequency_minutes', '10', 'int'),
        row('scheduler_history_sync_times', '06:00,23:00', 'str'),
        row('scheduler_history_sync_days', 'mon,tue,wed,thu,fri,sat', 'str'),
        row('scheduler_history_sync_horizon_days', '14', 'int'),
        row('scheduler_timezone', 'UTC', 'str'),
        row('default_language', 'en', 'str'),
        row('default_theme', 'auto', 'str'),
    ];

    /**
     * `globalSettings.load()`, with `GET /settings/global` answering `rows` for this one call, plus a `default_currency`
     * row set to `witness`. A load that fails keeps the old values without a word, and what the store held could pass
     * for a parse, so every case first proves that the store took its answer.
     */
    async function loadAnswering(rows: ReturnType<typeof row>[], witness: string): Promise<void> {
        expect(observed().default_currency, 'premise: the witness is not in the store yet').not.toBe(witness);
        listGlobalSettings.mockResolvedValueOnce({items: [row('default_currency', witness, 'string'), ...rows]});
        await globalSettings.load();
        expect(observed().default_currency, 'the store took this answer: a failed load keeps the old values silently').toBe(witness);
    }

    // `clear()` is the whole reset. It puts the singleton back on its defaults and, in a browser, drops the
    // `global_settings` localStorage cache with them; the store reads that cache only when its module loads, never
    // between cases. Here `browser` is false anyway (the shared mock), and Vitest's node environment has no
    // localStorage. `mockReset()` empties the queue of answers and puts the failing client back.
    function reset(): void {
        globalSettings.clear();
        listGlobalSettings.mockReset();
    }
    beforeEach(reset);
    afterEach(reset);

    it('holds no enable_registration at rest: the defaults no longer carry the key A5a removed', () => {
        expect(Object.keys(observed())).not.toContain('enable_registration');
    });

    it('holds no enable_registration after loading what the server sends today', async () => {
        await loadAnswering(SERVER_ROWS, 'GBP');

        expect(Object.keys(observed()), 'premise: the answer was read, registration_mode included').toContain('registration_mode');
        expect(Object.keys(observed())).not.toContain('enable_registration');
    });

    it.each(['open', 'invite', 'disabled'])('takes registration_mode %j as the plain string the server sent, like the other string settings', async (mode) => {
        await loadAnswering([row('registration_mode', mode, 'string')], 'GBP');

        expect(observed().registration_mode).toBe(mode);
    });

    it('keeps what it held when a load fails', async () => {
        // A guard, green before A5b and after it: the catch in `load()` keeps the current values.
        await loadAnswering([row('registration_mode', 'invite', 'string')], 'GBP');
        const held = {...globalSettings.get()};

        listGlobalSettings.mockRejectedValueOnce(new Error('GET /settings/global: the server did not answer'));
        // `load()` reports the failure on the console: silenced here, where the failure is the point.
        const consoleError = vi.spyOn(console, 'error').mockImplementation(() => {});
        try {
            await globalSettings.load();
        } finally {
            consoleError.mockRestore();
        }

        expect(listGlobalSettings, 'the second read was asked, and failed').toHaveBeenCalledTimes(2);
        expect(observed().registration_mode, 'registration_mode: still what the last answer said').toBe('invite');
        expect(globalSettings.get(), 'and nothing else moved').toEqual(held);
    });
});
