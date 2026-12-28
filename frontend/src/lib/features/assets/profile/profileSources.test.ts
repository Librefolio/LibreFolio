/**
 * The two readers of the enrichers' list outside the asset window — `profileSources` (names, icons, «configured» of
 * the profile) and `features/risk/levels/l4/durationSource` (the name of a bond duration's source) — over one
 * session-long answer (PERF-1).
 *
 * Pinned:
 *   - between them one `GET /assets/enrichers`, concurrently or one after the other;
 *   - a failed read is asked again at the next call; neither reader throws (`loadProfileSources` answers `{}`);
 *   - after a plugin settings save, saved or refused, the next call reports the new `configured`; after «Aggiorna» the
 *     list is read again and the names follow; a portfolio mutation reads nothing;
 *   - an account change: the next call asks, and the previous account's sources are never handed over.
 *
 * And the author of a version of the profile, in its timelines and their legend (`versionAuthorName`, GR-D46): «written by
 * hand», never «by you» — another user may have written it.
 *
 * Node environment. `$lib/api` is mocked with the two aliases. Both readers keep module state, so each case imports a
 * fresh graph (`vi.resetModules()`), and takes `clientSession`, the mutation bus and `savePluginSettings` from that
 * same graph. In a fresh graph the first account transition resolves the identity and runs no resetter: `load()`
 * makes it. The cold import is paid once in `beforeAll`, on its own budget.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {get} from 'svelte/store';

const api = vi.hoisted(() => ({
    list_enrichers_api_v1_assets_enrichers_get: vi.fn(),
    update_plugin_settings_api_v1_settings_plugins_bulk_patch: vi.fn(),
}));

vi.mock('$lib/api', () => ({zodiosApi: api, ApiError: class ApiError extends Error {}}));

const listEnrichers = api.list_enrichers_api_v1_assets_enrichers_get;
const save = api.update_plugin_settings_api_v1_settings_plugins_bulk_patch;

const enrichers = (name: string, configured = true) => ({enrichers: [{code: 'perf1_enricher', name, icon: null, configured}], default_order: {}});
const ITEMS = [{family: 'enricher' as const, plugin_code: 'perf1_enricher', field_key: 'api_key', scope: 'system' as const, secret_value: 'test-value'}];
const translate = (key: string) => key;

async function load() {
    const session = await import('$lib/stores/app/clientSession');
    session.transitionClientSession('profile-sources-first');
    const sources = await import('./profileSources');
    const duration = await import('$lib/features/risk/levels/l4/durationSource');
    const bus = await import('$lib/stores/portfolio/portfolioMutation');
    const settings = await import('$lib/features/plugin-settings/pluginSettingsApi');
    return {session, sources, duration, bus, settings};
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
    listEnrichers.mockReset().mockResolvedValue(enrichers('Perf One'));
    save.mockReset().mockResolvedValue({});
});

afterEach(async () => {
    await vi.dynamicImportSettled();
});

describe('the enrichers’ list — one read between the two readers', () => {
    it('ensureEnricherNames and loadProfileSources at the same time share one request', async () => {
        const {sources, duration} = await load();

        const [, known] = await Promise.all([duration.ensureEnricherNames(), sources.loadProfileSources()]);

        expect(known.perf1_enricher?.name).toBe('Perf One');
        expect(duration.durationSourceName('perf1_enricher', translate)).toBe('Perf One');
        expect(listEnrichers).toHaveBeenCalledTimes(1);
    });

    it.each(['durationSource first', 'profileSources first'] as const)('one after the other (%s), the second reader asks nothing', async (order) => {
        const {sources, duration} = await load();
        const readers = [() => duration.ensureEnricherNames(), () => sources.loadProfileSources().then(() => undefined)];
        if (order === 'profileSources first') readers.reverse();

        await readers[0]();
        await readers[1]();

        expect(duration.durationSourceName('perf1_enricher', translate)).toBe('Perf One');
        expect((await sources.loadProfileSources()).perf1_enricher?.name).toBe('Perf One');
        expect(listEnrichers).toHaveBeenCalledTimes(1);
    });
});

describe('the enrichers’ list — a failed read', () => {
    it('ensureEnricherNames does not throw, leaves the code standing, and asks again at the next call', async () => {
        listEnrichers.mockRejectedValueOnce(new Error('offline'));
        const {duration} = await load();

        await expect(duration.ensureEnricherNames()).resolves.toBeUndefined();
        expect(duration.durationSourceName('perf1_enricher', translate)).toBe('perf1_enricher');
        const before = get(duration.enricherNamesVersion);

        await duration.ensureEnricherNames();

        expect(listEnrichers).toHaveBeenCalledTimes(2);
        expect(duration.durationSourceName('perf1_enricher', translate)).toBe('Perf One');
        expect(get(duration.enricherNamesVersion), 'whoever names a source is told to redraw').not.toBe(before);
    });

    it('two calls that share a failing read both settle without throwing', async () => {
        listEnrichers.mockRejectedValueOnce(new Error('offline'));
        const {duration} = await load();

        await expect(Promise.all([duration.ensureEnricherNames(), duration.ensureEnricherNames()])).resolves.toEqual([undefined, undefined]);

        expect(listEnrichers).toHaveBeenCalledTimes(1);
    });

    it('loadProfileSources answers {} and keeps nothing: the next call asks again', async () => {
        listEnrichers.mockRejectedValueOnce(new Error('offline'));
        const {sources} = await load();

        await expect(sources.loadProfileSources()).resolves.toEqual({});
        expect((await sources.loadProfileSources()).perf1_enricher?.name).toBe('Perf One');

        expect(listEnrichers).toHaveBeenCalledTimes(2);
    });
});

describe('the enrichers’ list — what reads it again', () => {
    it.each(['saved', 'refused'] as const)('after a plugin settings write that was %s, the next call reports the new «configured»', async (end) => {
        listEnrichers.mockResolvedValueOnce(enrichers('Perf One', false)).mockResolvedValue(enrichers('Perf One', true));
        const {sources, settings} = await load();
        expect((await sources.loadProfileSources()).perf1_enricher?.configured, 'precondition: to configure').toBe(false);
        if (end === 'refused') save.mockRejectedValueOnce({isAxiosError: true, response: {status: 409}});

        await settings.savePluginSettings(ITEMS);

        expect((await sources.loadProfileSources()).perf1_enricher?.configured).toBe(true);
        expect(listEnrichers).toHaveBeenCalledTimes(2);
    });

    it('after «Aggiorna» both readers get the new answer, from one request', async () => {
        const {sources, duration, bus} = await load();
        await sources.loadProfileSources();
        await duration.ensureEnricherNames();
        listEnrichers.mockClear().mockResolvedValue(enrichers('Perf Two'));
        const before = get(duration.enricherNamesVersion);

        bus.requestPortfolioRefresh();
        const [, known] = await Promise.all([duration.ensureEnricherNames(), sources.loadProfileSources()]);

        expect(known.perf1_enricher?.name).toBe('Perf Two');
        expect(duration.durationSourceName('perf1_enricher', translate)).toBe('Perf Two');
        expect(get(duration.enricherNamesVersion)).not.toBe(before);
        expect(listEnrichers).toHaveBeenCalledTimes(1);
    });

    it('a transaction commit reads nothing again', async () => {
        const {sources, bus} = await load();
        await sources.loadProfileSources();

        bus.notifyPortfolioMutation('POST', '/api/v1/transactions/commit');
        await sources.loadProfileSources();

        expect(listEnrichers).toHaveBeenCalledTimes(1);
    });

    it('clearProfileSources makes the next call ask again', async () => {
        const {sources} = await load();
        await sources.loadProfileSources();

        sources.clearProfileSources();
        await sources.loadProfileSources();

        expect(listEnrichers).toHaveBeenCalledTimes(2);
    });
});

describe('the enrichers’ list — another account', () => {
    it('the next account reads its own list: «configured» is not carried over', async () => {
        listEnrichers.mockResolvedValueOnce(enrichers('Perf One', true)).mockResolvedValue(enrichers('Perf One', false));
        const {sources, session} = await load();
        expect((await sources.loadProfileSources()).perf1_enricher?.configured).toBe(true);

        session.transitionClientSession('profile-sources-second');

        expect((await sources.loadProfileSources()).perf1_enricher?.configured).toBe(false);
        expect(listEnrichers).toHaveBeenCalledTimes(2);
    });

    it('a read out across an account change never hands over the previous account’s sources', async () => {
        const older = deferred<ReturnType<typeof enrichers>>();
        listEnrichers.mockReturnValueOnce(older.promise).mockResolvedValue(enrichers('Second account'));
        const {sources, session} = await load();
        const waiting = sources.loadProfileSources();

        session.transitionClientSession('profile-sources-second');
        older.resolve(enrichers('First account'));

        expect((await waiting).perf1_enricher?.name).not.toBe('First account');
        expect((await sources.loadProfileSources()).perf1_enricher?.name).toBe('Second account');
        expect(listEnrichers).toHaveBeenCalledTimes(2);
    });
});

describe('versionAuthorName — who wrote a version (GR-D46)', () => {
    const KNOWN = {justetf: {name: 'justETF', icon: null}};

    it('says «written by hand» for a person, never «by you»', async () => {
        const {sources} = await load();
        const said = sources.versionAuthorName('user', translate, KNOWN);
        expect(said).toBe('assets.profile.history.byHand');
        expect(said, 'the words of the edit window are for who is writing').not.toBe(sources.profileSourceName('user', translate, KNOWN));
    });

    it('says «before the profile», the declared name of a source, and the code of one it does not know', async () => {
        const {sources} = await load();
        expect(sources.versionAuthorName('legacy', translate, KNOWN)).toBe('assets.profile.edit.sourceLegacy');
        expect(sources.versionAuthorName('justetf', translate, KNOWN)).toBe('justETF');
        expect(sources.versionAuthorName('new_source', translate, KNOWN)).toBe('new_source');
    });
});
