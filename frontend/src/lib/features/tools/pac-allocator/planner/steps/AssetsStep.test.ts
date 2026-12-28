// @vitest-environment jsdom
/**
 * The Assets step of the PAC: what the search offers, what is read of an Asset added from LibreFolio and how its card says
 * it, the price's «Auto | Manual», the composition and the removal.
 *
 * The Asset catalogue and the Broker scope are answered in place; the allocation source answers as the backend serialises
 * it, through the real reader, loader and parser. The positions and their rates are `AssetsStep.positions.test.ts`, a
 * Broker list that cannot be read `brokerListFailure.test.ts`. Categories are given codes no reference list knows, so
 * they read as their own code. Driven through test ids.
 */
import {flushSync} from 'svelte';
import {writable} from 'svelte/store';
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const allocationSource = vi.hoisted(() => vi.fn());
const catalogue = vi.hoisted(() => [
    {id: 1, display_name: 'ETF one', currency: 'USD', asset_type: 'ETF', identifier_ticker: 'ONE', active: true},
    {id: 2, display_name: 'Stock two', currency: 'GBP', asset_type: 'STOCK', identifier_ticker: null, active: true},
    {id: 3, display_name: 'Index three', currency: 'EUR', asset_type: 'INDEX', identifier_ticker: null, active: true},
]);

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: (_target, key) => (key === 'get_portfolio_allocation_source_api_v1_portfolio_allocation_source_post' ? allocationSource : vi.fn(async () => undefined))}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));
vi.mock('../scope', async (importOriginal) => ({
    ...(await importOriginal<typeof import('../scope')>()),
    loadCopyScope: vi.fn(async () => [{id: 7, name: 'Broker probe', role: 'OWNER', share: null, active: true, selectable: true, iconUrl: null, portalIconUrl: null, pluginCode: null}]),
}));
vi.mock('$lib/stores/reference/assetStore', () => ({
    assetStoreVersion: writable(0),
    ensureAssetsLoaded: vi.fn(async () => undefined),
    getAllAssets: () => catalogue,
    getAssetInfo: (id: number) => catalogue.find((info) => info.id === id),
}));

import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {getClientSessionGeneration, transitionClientSession} from '$lib/stores/app/clientSession';
import {draftAssetFromInfo} from '../copies';
import {PlannerDraft, type DraftAsset, type DraftExposure, type ExposureDimension} from '../draft.svelte';
import {formatPlannerPercentUnits} from '../format';
import AssetsStep from './AssetsStep.svelte';

const GENERATED = '2026-11-14T09:30:00Z';
const ID = (suffix: string) => `pac-planner-${suffix}`;

interface Stored {
    /** Asset ids with a stored price. */
    priced?: number[];
    /** Sector rows as fractions of one, by category code. */
    sectors?: Record<string, string>;
}

/** What LibreFolio stores about the Assets asked for. */
function response(ids: number[], {priced = ids, sectors = {}}: Stored = {}) {
    return {
        snapshot: {as_of: '2026-11-14', target_currency: 'EUR', generated_at: GENERATED},
        provenance: [{provenance_id: 'source:market-data', kind: 'domain_copy', domain: 'market-data', source_ref: 'prices', source_label: null, captured_at: GENERATED}],
        assets: ids.map((id) => ({asset_id: `asset:${id}`, source_asset_id: id, name: `Asset ${id}`, ticker: null, asset_class: 'ETF', icon_url: null, active: true, provenance_id: 'source:market-data'})),
        brokers: [],
        holdings: [],
        cash_balances: [],
        prices: ids.filter((id) => priced.includes(id)).map((id) => ({price_id: `price:${id}`, asset_id: `asset:${id}`, amount: '101.5', currency: 'USD', quote_base_quantity: '1', reference_date: '2026-11-13', source: 'probe', days_before_requested: 1, provenance_id: 'source:market-data'})),
        classifications: ids.flatMap((id) => Object.entries(sectors).map(([code, weight]) => ({classification_id: `class:${id}:${code}`, asset_id: `asset:${id}`, dimension: 'sector', category_id: code, label: code, weight, provenance_id: 'source:market-data'}))),
        fx_quotes: [],
        current_distribution: null,
        issues: [],
    };
}

/** Answers every read with what `stored` holds. */
const answers = (stored: Stored = {}) => allocationSource.mockImplementation(async (asked: {asset_ids: number[]}) => response(asked.asset_ids, stored));

beforeAll(async () => {
    await setupI18n();
});

let nextUser = 1100;

beforeEach(() => {
    allocationSource.mockReset();
    answers();
    transitionClientSession(++nextUser);
});

afterEach(() => cleanup());

const copied = (id: number): DraftAsset => {
    const info = catalogue.find((item) => item.id === id)!;
    return draftAssetFromInfo(info);
};

const typed = (over: Partial<DraftAsset> = {}): DraftAsset => ({...draftAssetFromInfo({id: 90, display_name: 'Typed probe', active: true}), key: 'manual-asset:1', origin: 'manual', sourceAssetId: null, ...over});

function draftOf(...assets: DraftAsset[]): PlannerDraft {
    const draft = new PlannerDraft('EUR', 'proportional');
    for (const asset of assets) draft.addAsset(asset);
    return draft;
}

function mount(draft: PlannerDraft): PlannerDraft {
    render(AssetsStep, {props: {draft, accountGeneration: getClientSessionGeneration()}});
    flushSync();
    return draft;
}

const card = (assetKey: string) => screen.getAllByTestId(ID('asset')).find((item) => item.getAttribute('data-asset-key') === assetKey)!;
const state = (assetKey: string) => {
    const element = card(assetKey);
    return {price: element.dataset.price, mode: element.dataset.priceMode, read: element.dataset.priceRead, exposures: element.dataset.exposures};
};
const inCard = (assetKey: string, suffix: string) => within(card(assetKey)).queryByTestId(ID(suffix));
const settled = () => waitFor(() => expect(screen.getByTestId(ID('assets')).dataset.busy).toBe('false'));
const reads = () => allocationSource.mock.calls.map((call) => call[0].asset_ids);

async function click(element: HTMLElement): Promise<void> {
    await fireEvent.click(element);
    flushSync();
}

describe('the search', () => {
    const offered = () => screen.queryAllByTestId(/^search-select-option-/).map((option) => option.dataset.testid);

    it('offers the Assets of LibreFolio the plan does not hold yet, indices aside', async () => {
        mount(draftOf(copied(1)));
        await settled();

        await click(screen.getByTestId(ID('asset-search-trigger')));

        expect(offered()).toEqual(['search-select-option-2']);
    });

    it('adds the chosen Asset to the plan and reads it', async () => {
        const draft = mount(new PlannerDraft('EUR', 'proportional'));
        expect(screen.getByTestId(ID('assets-empty'))).toBeInTheDocument();
        await click(screen.getByTestId(ID('asset-search-trigger')));

        await click(screen.getByTestId('search-select-option-2'));
        await settled();

        expect(draft.data.assets.map((asset) => [asset.key, asset.origin])).toEqual([['asset:2', 'copied']]);
        expect(reads()).toEqual([[2]]);
        expect(screen.queryByTestId(ID('assets-empty'))).toBeNull();
    });
});

describe('an Asset of LibreFolio is read once', () => {
    it('on opening the step: price and composition, and the card says it is reading', async () => {
        let release: () => void = () => {};
        allocationSource.mockImplementation(async (asked: {asset_ids: number[]}) => {
            await new Promise<void>((resolve) => (release = resolve));
            return response(asked.asset_ids, {sectors: {'code-a': '1'}});
        });
        mount(draftOf(copied(1), typed()));
        await waitFor(() => expect(allocationSource).toHaveBeenCalled());
        flushSync();

        expect(state('asset:1')).toEqual({price: 'missing', mode: 'auto', read: 'reading', exposures: 'reading'});
        expect(inCard('asset:1', 'asset-alert'), 'no alarm while the answer is on its way').toBeNull();
        expect(allocationSource.mock.calls[0][0]).toMatchObject({requested_sections: ['assets', 'prices', 'classifications'], asset_ids: [1], broker_ids: [7]});

        release();
        await settled();

        expect(state('asset:1')).toEqual({price: 'set', mode: 'auto', read: 'idle', exposures: 'set'});
        expect(inCard('asset:1', 'asset-price')).not.toBeNull();
    });

    it('with no stored price, the card says so and links the Asset’s page; coming back reads nothing again', async () => {
        answers({priced: []});
        // Added as the user adds it: by the search, with the step open.
        const draft = mount(new PlannerDraft('EUR', 'proportional'));
        await click(screen.getByTestId(ID('asset-search-trigger')));
        await click(screen.getByTestId('search-select-option-1'));
        await waitFor(() => expect(allocationSource).toHaveBeenCalled());
        await settled();

        expect(state('asset:1')).toMatchObject({price: 'missing', read: 'not-stored'});
        expect(inCard('asset:1', 'asset-no-price')).not.toBeNull();
        expect(inCard('asset:1', 'asset-open-page')!.getAttribute('href')).toBe('/assets/1');
        expect(inCard('asset:1', 'asset-alert')).not.toBeNull();
        cleanup();

        mount(draft);
        await settled();

        expect(state('asset:1').read, 'what the read found is remembered').toBe('not-stored');
        expect(allocationSource).toHaveBeenCalledOnce();
    });

    it('a read that fails is said; «Retry» reads the same Assets again', async () => {
        allocationSource.mockRejectedValueOnce(new Error('down'));
        mount(draftOf(copied(1)));
        await screen.findByTestId(ID('assets-price-error'));
        await settled();

        await click(screen.getByTestId(ID('assets-read-retry')));
        await settled();

        expect(reads()).toEqual([[1], [1]]);
        expect(screen.queryByTestId(ID('assets-price-error'))).toBeNull();
        expect(state('asset:1').price).toBe('set');
    });

    it('«Close» puts the failure away without reading again', async () => {
        allocationSource.mockRejectedValue(new Error('down'));
        mount(draftOf(copied(1)));
        await screen.findByTestId(ID('assets-price-error'));
        await settled();

        await click(screen.getByTestId(ID('assets-price-error-dismiss')));

        expect(screen.queryByTestId(ID('assets-price-error'))).toBeNull();
        expect(allocationSource).toHaveBeenCalledOnce();
    });
});

describe('the price’s «Auto | Manual»', () => {
    const toggle = (assetKey: string, side: 'auto' | 'manual') => click(within(card(assetKey)).getByTestId(ID(`asset-price-mode-${side}`)));
    const input = (assetKey: string) => within(card(assetKey)).getByTestId(ID('asset-price-input')) as HTMLInputElement;

    it('«Manual» starts from the price on screen; typing writes it; «Auto» brings the copy back', async () => {
        const draft = mount(draftOf(copied(1)));
        await waitFor(() => expect(allocationSource).toHaveBeenCalled());
        await settled();

        await toggle('asset:1', 'manual');
        expect(input('asset:1').value).toBe('101.5');
        expect(state('asset:1').mode).toBe('manual');

        await fireEvent.input(input('asset:1'), {target: {value: '99.25'}});
        await fireEvent.change(input('asset:1'), {target: {value: '99.25'}});
        flushSync();
        expect(draft.asset('asset:1')!.price!.amount).toBe('99.25');

        await toggle('asset:1', 'auto');
        expect(draft.asset('asset:1')!.price!.amount).toBe('101.5');
        expect(allocationSource, 'the copy is on hand: nothing to read').toHaveBeenCalledOnce();
    });

    it('«Manual» with no price is in the Asset’s own currency; «Auto» reads again', async () => {
        answers({priced: []});
        const draft = mount(draftOf(copied(2)));
        await waitFor(() => expect(allocationSource).toHaveBeenCalled());
        await settled();

        await toggle('asset:2', 'manual');
        expect([draft.asset('asset:2')!.price!.amount, draft.asset('asset:2')!.price!.currency]).toEqual(['', 'GBP']);
        expect(state('asset:2')).toMatchObject({price: 'missing', mode: 'manual'});

        answers();
        await toggle('asset:2', 'auto');
        await waitFor(() => expect(allocationSource).toHaveBeenCalledTimes(2));
        await settled();

        expect(state('asset:2')).toMatchObject({price: 'set', mode: 'auto'});
    });

    it('a typed Asset has no switch, and is the one to edit', async () => {
        mount(draftOf(copied(1), typed()));
        await settled();

        expect(inCard('manual-asset:1', 'asset-price-mode')).toBeNull();
        expect(state('manual-asset:1').mode).toBe('manual-asset');
        expect(inCard('manual-asset:1', 'asset-edit')).not.toBeNull();
        expect(inCard('asset:1', 'asset-edit')).toBeNull();
        expect(allocationSource.mock.calls.flatMap((call) => call[0].asset_ids)).toEqual([1]);
    });
});

describe('the composition', () => {
    const row = (dimension: ExposureDimension, categoryId: string, weightPercent: string): DraftExposure => ({key: `${dimension}:${categoryId}`, dimension, categoryId, label: categoryId, weightPercent, provenanceId: null});
    const line = (assetKey: string, dimension: ExposureDimension) =>
        within(card(assetKey))
            .getAllByTestId(ID('asset-dimension'))
            .find((item) => item.dataset.dimension === dimension)!;

    it('lists each dimension by weight, three categories on the line and the rest counted', async () => {
        const exposures = [row('sector', 'code-a', '10'), row('sector', 'code-b', '60'), row('sector', 'code-c', '0.5'), row('sector', 'code-d', '29.5')];
        mount(draftOf(typed({exposures})));
        await settled();

        const sector = line('manual-asset:1', 'sector');
        const shown = `code-b ${formatPlannerPercentUnits('60', 0)} · code-d ${formatPlannerPercentUnits('29.5', 0)} · code-a ${formatPlannerPercentUnits('10', 0)}`;
        expect(sector.textContent).toContain(shown);
        expect(sector.textContent).not.toContain('code-c');
        expect(within(sector).getByTestId(ID('asset-dimension-more')).textContent).toContain('+1');
        expect([sector.dataset.state, line('manual-asset:1', 'geography').dataset.state]).toEqual(['set', 'missing']);
        expect(within(card('manual-asset:1')).getAllByTestId(ID('asset-dimension'))).toHaveLength(2);
    });

    it('a share under one per cent keeps a decimal; a single category that is the whole has no percentage', async () => {
        mount(draftOf(typed({exposures: [row('sector', 'code-a', '100'), row('geography', 'xxa', '99.5'), row('geography', 'xxb', '0.5')]})));
        await settled();

        expect(line('manual-asset:1', 'sector').textContent).toMatch(/code-a\s*$/);
        expect(line('manual-asset:1', 'geography').textContent).toContain(`xxb ${formatPlannerPercentUnits('0.5', 1)}`);
    });

    it('a dimension LibreFolio holds nothing for is told apart from one left empty', async () => {
        answers({sectors: {'code-a': '1'}});
        mount(draftOf(copied(1), typed()));
        await waitFor(() => expect(allocationSource).toHaveBeenCalled());
        await settled();

        expect([line('asset:1', 'geography').dataset.state, line('manual-asset:1', 'geography').dataset.state]).toEqual(['not-stored', 'missing']);
    });
});

describe('a removal', () => {
    it('asks first: «Cancel» keeps the Asset, «Remove» takes it and its target out', async () => {
        const draft = draftOf(typed());
        draft.data.targets['manual-asset:1'] = '100';
        mount(draft);
        await settled();

        await click(inCard('manual-asset:1', 'asset-remove')!);
        expect(screen.getByTestId(ID('asset-removal'))).toBeInTheDocument();
        await click(screen.getByTestId('confirm-modal-cancel'));
        expect(draft.data.assets).toHaveLength(1);

        await click(inCard('manual-asset:1', 'asset-remove')!);
        await click(screen.getByTestId('confirm-modal-confirm'));

        expect(draft.data.assets).toEqual([]);
        expect(draft.data.targets).toEqual({});
    });
});

describe('the two ways in beside the search', () => {
    it.each<[string, string, string]>([
        ['«Your Assets»', 'owned-assets-open', 'owned-assets-body'],
        ['«Manual Asset»', 'asset-add', 'asset-editor-name'],
    ])('%s opens its window', async (_case, button, opened) => {
        mount(new PlannerDraft('EUR', 'proportional'));
        await settled();
        expect(screen.queryByTestId(ID(opened))).toBeNull();

        await click(screen.getByTestId(ID(button)));

        expect(screen.getByTestId(ID(opened))).toBeInTheDocument();
    });
});
