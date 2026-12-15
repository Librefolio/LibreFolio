// @vitest-environment jsdom
/**
 * What the cards of the FX list and their settings window draw from the signals, without the page: the series of the
 * assets the cards compare (asked once for the whole list, only for what the cache lacks), where each signal reads its data,
 * and the preview of the settings window. Invented data; every test uses pairs of its own, because the chart settings are
 * shared by the whole file.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';
import {createSignalConfig, getLocalSignalDefinitions} from '$lib/features/signals';
import {getSettingsForPair, setPairSettings} from '$lib/stores/chartSettingsStore.svelte';
import {createFxListSignals, type FxListSignalsDeps} from './fxListSignals.svelte';

const {ensure} = vi.hoisted(() => ({ensure: vi.fn()}));

vi.mock('$lib/features/signals/comparisonSeries', async (importOriginal) => ({...(await importOriginal<typeof import('$lib/features/signals/comparisonSeries')>()), ensureComparisonSeries: ensure}));

/** A saved comparison with an asset, built from the catalogue's definition, as the settings window builds it. */
const assetSignal = (assetId: number) => {
    const definition = getLocalSignalDefinitions().find((candidate) => candidate.type === 'asset-comparison')!;
    const config = createSignalConfig(definition, 0);
    return {...config, params: {...config.params, assetId}};
};

let counter = 0;

/** A list of two pairs of its own, a catalogue of two assets (one without currency) and a period. */
function mount() {
    const id = ++counter;
    const slugs = [`S${id}A-S${id}B`, `S${id}C-S${id}D`];
    const page = {
        alive: true,
        settingsTarget: null as string | null,
        assets: [
            {id: 1000 + id, display_name: 'Alpha', currency: 'EUR'},
            {id: 2000 + id, display_name: 'Beta', currency: null},
        ],
        period: {start: '2030-01-01', end: '2030-03-31'},
    };
    const deps: FxListSignalsDeps = {
        pairs: () => slugs.map((slug) => ({config: {slug}, data: []})),
        period: () => page.period,
        alive: () => page.alive,
        t: () => ((key: string) => key) as never,
        assets: () => page.assets,
        settingsTarget: () => page.settingsTarget,
        definitions: () => [],
        definitionsByType: () => new Map(),
        results: () => [],
    };
    return {slugs, page, assetIds: [page.assets[0].id, page.assets[1].id], signals: createFxListSignals(deps)};
}

function compare(slug: string, ...assetIds: number[]) {
    setPairSettings(slug, {...getSettingsForPair(slug, 'fx'), signals: assetIds.map((assetId) => assetSignal(assetId))});
}

beforeEach(() => {
    ensure.mockReset();
    ensure.mockResolvedValue(undefined);
});

describe('the series of the compared assets', () => {
    it('asks nothing when no card compares an asset', async () => {
        const {signals} = mount();
        await signals.fetchComparisonSeries();
        expect(ensure).not.toHaveBeenCalled();
    });

    it('is asked once for every asset the cards compare, once each, over the period on screen', async () => {
        const {signals, slugs, assetIds} = mount();
        compare(slugs[0], assetIds[0]);
        compare(slugs[1], assetIds[0]);
        await signals.fetchComparisonSeries();
        expect(ensure).toHaveBeenCalledTimes(1);
        expect(ensure).toHaveBeenCalledWith([{id: assetIds[0], currency: 'EUR'}], {start: '2030-01-01', end: '2030-03-31'});
    });

    it('leaves out an asset the catalogue gives no currency, and adds the ones the settings window is about to draw', async () => {
        const {signals, slugs, assetIds} = mount();
        compare(slugs[0], assetIds[1]);
        await signals.fetchComparisonSeries();
        expect(ensure).not.toHaveBeenCalled();
        await signals.fetchComparisonSeries([assetIds[0]]);
        expect(ensure).toHaveBeenCalledWith([{id: assetIds[0], currency: 'EUR'}], expect.anything());
    });

    it('says busy from the call of a load that is not silent, and stops when it ends', async () => {
        const {signals, slugs, assetIds} = mount();
        compare(slugs[0], assetIds[0]);
        let release: () => void = () => undefined;
        ensure.mockReturnValue(new Promise<void>((resolve) => (release = resolve)));
        const load = signals.fetchComparisonSeries();
        expect(signals.loading).toBe(true);
        release();
        await load;
        expect(signals.loading).toBe(false);
    });

    it('does not say busy for a silent load', async () => {
        const {signals, slugs, assetIds} = mount();
        compare(slugs[0], assetIds[0]);
        let release: () => void = () => undefined;
        ensure.mockReturnValue(new Promise<void>((resolve) => (release = resolve)));
        const load = signals.fetchComparisonSeries([], true);
        expect(signals.loading).toBe(false);
        release();
        await load;
    });
});

describe('where the signals read their data', () => {
    it('hands an asset nobody holds as null, and asks it only for the settings window, once per period', async () => {
        const {signals, assetIds} = mount();
        expect(signals.fxListSignalSources.comparisonTarget?.(assetIds[0])).toBeNull();
        await Promise.resolve();
        expect(ensure).not.toHaveBeenCalled();
        expect(signals.settingsSignalSources.comparisonTarget?.(assetIds[0])).toBeNull();
        expect(signals.settingsSignalSources.comparisonTarget?.(assetIds[0])).toBeNull();
        await vi.waitFor(() => expect(ensure).toHaveBeenCalledTimes(1));
    });

    it('hands null for an asset the catalogue does not know', () => {
        const {signals} = mount();
        expect(signals.settingsSignalSources.comparisonTarget?.(987654321)).toBeNull();
        expect(ensure).not.toHaveBeenCalled();
    });
});

describe('the signals a card renders and the settings preview', () => {
    it('draws nothing for a card without signals', () => {
        const {signals, slugs} = mount();
        expect(signals.getRenderedSignals(slugs[0], [], 'absolute')).toEqual([]);
    });

    it('has no backend preview for the list’s own settings, and none for a pair without rates', () => {
        const {signals, slugs, page} = mount();
        expect(signals.resolveSettingsBackendPreview('absolute')).toEqual([]);
        page.settingsTarget = slugs[0];
        expect(signals.resolveSettingsBackendPreview('absolute')).toEqual([]);
    });

    it('asks no backend preview when no signal needs the backend, or the curve is empty', async () => {
        const {signals} = mount();
        await expect(signals.resolveGlobalBackendPreview([], [{date: '2030-01-02', value: 1}], 'absolute')).resolves.toEqual([]);
        await expect(signals.resolveGlobalBackendPreview([], [], 'absolute')).resolves.toEqual([]);
    });
});
