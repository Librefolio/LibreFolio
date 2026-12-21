// @vitest-environment jsdom
/**
 * signalCatalogueLoader — the signal catalog the Assets and FX list pages hold: the definitions, whether the server could
 * give them, and «retry», which reads the catalog again and then lets the page ask its data again.
 *
 * The store under it is the real one over a local stand-in for the server, so what is asked and what is kept is the
 * store's own rule.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';
import {createSignalCatalogueLoader} from './signalCatalogueLoader.svelte';
import {getLocalSignalDefinitions} from './registry';

const {server, store} = vi.hoisted(() => ({server: vi.fn(), store: {current: null as null | {load(domain: 'asset' | 'fx', force?: boolean): Promise<unknown>}}}));

vi.mock('./signalCatalogStore.svelte', async (importOriginal) => {
    const original = await importOriginal<typeof import('./signalCatalogStore.svelte')>();
    return {
        ...original,
        signalCatalogStore: {load: (domain: 'asset' | 'fx', force?: boolean) => store.current!.load(domain, force)},
        newStore: () => new original.SignalCatalogStore(server),
    };
});

const {track} = vi.hoisted(() => ({track: vi.fn((_label: string, run: () => Promise<unknown>) => run())}));
vi.mock('$lib/stores/app/pageBusy.svelte', () => ({pageBusy: {track}}));

beforeEach(async () => {
    server.mockReset();
    server.mockResolvedValue({items: []});
    track.mockClear();
    const mocked = (await import('./signalCatalogStore.svelte')) as unknown as {newStore: () => never};
    store.current = mocked.newStore();
    vi.spyOn(console, 'error').mockImplementation(() => undefined);
});

describe.each(['asset', 'fx'] as const)('createSignalCatalogueLoader — %s', (domain) => {
    it('holds nothing before it is loaded', () => {
        const catalogue = createSignalCatalogueLoader(domain);

        expect(catalogue.definitions).toEqual([]);
        expect(catalogue.failed).toBe(false);
        expect(server).not.toHaveBeenCalled();
    });

    it('holds the definitions of its domain, also by type, once loaded', async () => {
        const catalogue = createSignalCatalogueLoader(domain);

        await catalogue.load();

        expect(server.mock.calls).toEqual([[domain]]);
        expect(catalogue.failed).toBe(false);
        expect(catalogue.definitions.length, 'the local registry is merged in').toBeGreaterThan(0);
        expect([...catalogue.definitionsByType.keys()]).toEqual(catalogue.definitions.map((definition) => definition.type));
    });

    it('does not read a catalog that is already there', async () => {
        const catalogue = createSignalCatalogueLoader(domain);

        await catalogue.load();
        await catalogue.load();

        expect(server).toHaveBeenCalledTimes(1);
    });

    it('keeps the local definitions after a failure, and the next load asks again', async () => {
        server.mockRejectedValueOnce(new Error('synthetic catalog failure'));
        const catalogue = createSignalCatalogueLoader(domain);

        await catalogue.load();

        expect(catalogue.failed).toBe(true);
        expect(catalogue.definitions).toEqual(getLocalSignalDefinitions());

        await catalogue.load();

        expect(server).toHaveBeenCalledTimes(2);
        expect(catalogue.failed).toBe(false);
    });

    it('«retry» reads the catalog again, and only then lets the page reload, all under the page’s busy label', async () => {
        const catalogue = createSignalCatalogueLoader(domain);
        await catalogue.load();
        const order: string[] = [];
        server.mockImplementation(async () => {
            order.push('catalog');
            return {items: []};
        });

        await catalogue.retry('synthetic-retry', async () => void order.push('page'));

        expect(order).toEqual(['catalog', 'page']);
        expect(track).toHaveBeenCalledTimes(1);
        expect(track.mock.calls[0][0]).toBe('synthetic-retry');
    });
});
