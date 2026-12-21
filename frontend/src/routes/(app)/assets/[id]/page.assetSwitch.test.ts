// @vitest-environment jsdom
/**
 * The asset detail page when it moves to another asset.
 *
 * «Detail» on a compared asset navigates on the same route, so SvelteKit keeps the page and only `data` changes. The data
 * editor opened on the asset before must not follow: it holds that asset's pending rows, and it saves under the asset the
 * page shows.
 *
 * How it is tested: the real page, mounted once, then given the `data` of another asset. The API client is a fake server
 * behind `zodiosApi` and `axiosInstance`; the chart, the currency graph and `notify` are stand-ins.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {fireEvent, render, screen, setupI18n, waitFor} from '$test/component';

const boundary = vi.hoisted(() => ({
    assets: vi.fn(),
    prices: vi.fn(),
    deletePrices: vi.fn(),
    upsertPrices: vi.fn(),
}));
vi.mock('$lib/api', async () => {
    const {schemas} = await import('$lib/api/generated');
    const programmed: Record<string, ReturnType<typeof vi.fn>> = {
        list_assets_api_v1_assets_query_get: boundary.assets,
        delete_prices_bulk_api_v1_assets_prices_delete: boundary.deletePrices,
        upsert_prices_bulk_api_v1_assets_prices_post: boundary.upsertPrices,
        list_routes_api_v1_fx_providers_routes_get: vi.fn(async () => ({items: []})),
        list_asset_signal_catalog_api_v1_assets_prices_signals_get: vi.fn(async () => ({items: []})),
        get_provider_assignments_api_v1_assets_provider_assignments_get: vi.fn(async () => []),
        read_assets_bulk_api_v1_assets_get: vi.fn(async () => []),
    };
    const others = new Map<string, ReturnType<typeof vi.fn>>();
    const zodiosApi = new Proxy(
        {},
        {
            get(_target, alias: string) {
                if (programmed[alias]) return programmed[alias];
                if (!others.has(alias))
                    others.set(
                        alias,
                        vi.fn(async () => undefined),
                    );
                return others.get(alias);
            },
        },
    );
    return {zodiosApi, schemas, ApiError: class ApiError extends Error {}, axiosInstance: {post: boundary.prices, get: vi.fn(async () => ({data: {}}))}};
});
vi.mock('$lib/stores/currencyGraphStore', async (importOriginal) => ({...(await importOriginal<object>()), getCurrencyGraph: vi.fn(async () => undefined)}));
vi.mock('$lib/stores/app/notify.svelte', () => ({notify: vi.fn()}));
vi.mock('$lib/components/charts/PriceChartFull.svelte', () => ({default: () => {}}));

import {zodiosApi} from '$lib/api';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {getSettingsForPair, setPairSettings} from '$lib/stores/chartSettingsStore.svelte';
import {setDateRange} from '$lib/stores/dateRangeStore.svelte';
import {requestPortfolioRefresh} from '$lib/stores/portfolio/portfolioMutation';
import AssetDetailPage from './+page.svelte';

/** Days long past: no live poll runs on them. */
const RANGE = {start: '2026-03-01', end: '2026-03-05'};
const ALPHA = {id: 1, display_name: 'Alpha', currency: 'USD', asset_type: 'ETF', active: true, tx_count: 1};
const BETA = {...ALPHA, id: 2, display_name: 'Beta'};
/** Each asset has its own day, so a row says whose it is. */
const DAY_OF: Record<number, string> = {1: '2026-03-02', 2: '2026-03-03'};

const pageRoot = () => screen.getByTestId('asset-detail-page');
const editorPanel = () => screen.queryByTestId('asset-detail-editor-panel');
const editButton = () => screen.getByTestId('asset-detail-editdata-btn');
const aesthetics = () => screen.getByTestId('asset-detail-aesthetics-toggle');
const saveButton = () => screen.getByTestId('asset-editor-save-btn');
const flush = () => new Promise((resolve) => setTimeout(resolve, 0));
async function settled() {
    for (let turn = 0; turn < 3; turn += 1) {
        await waitFor(() => expect(pageRoot()).toHaveAttribute('data-busy', 'false'));
        await flush();
    }
}

/** Opens the editor and marks the asset's only price for deletion: a pending row, not saved. */
async function markPriceForDeletion(assetId: number) {
    await fireEvent.click(editButton());
    await waitFor(() => expect(screen.getByTestId(`row-actions-${DAY_OF[assetId]}`)).toBeInTheDocument());
    const rowMenu = screen.getByTestId(`row-actions-${DAY_OF[assetId]}`);
    // jsdom measures every box as zero, and an anchored menu closes itself on a zero box: give the ⋮ a real one.
    rowMenu.getBoundingClientRect = () => ({x: 10, y: 10, left: 10, top: 10, right: 30, bottom: 30, width: 20, height: 20, toJSON: () => ({})});
    await fireEvent.click(rowMenu);
    await fireEvent.click(screen.getByTestId('context-menu-action-delete'));
    await waitFor(() => expect(saveButton(), 'precondition: the row is pending').not.toBeDisabled());
}

beforeAll(async () => {
    await setupI18n();
});

let session = 0;

beforeEach(() => {
    session += 1;
    transitionClientSession(`asset-switch-${session}`);
    requestPortfolioRefresh();
    setDateRange(RANGE.start, RANGE.end);
    for (const asset of [ALPHA, BETA]) setPairSettings(`asset-${asset.id}`, {...getSettingsForPair(`asset-${asset.id}`, 'assets'), primaryView: 'absolute', signals: []});
    boundary.assets.mockReset().mockImplementation(async () => [ALPHA, BETA]);
    boundary.deletePrices.mockReset().mockImplementation(async () => ({results: []}));
    boundary.upsertPrices.mockReset().mockImplementation(async () => ({results: []}));
    boundary.prices.mockReset().mockImplementation(async (_url: string, items: Array<{asset_id: number}>) => ({
        data: {items: items.map((item) => ({asset_id: item.asset_id, prices: [{date: DAY_OF[item.asset_id], close: '10', currency: 'USD'}], events: [], signals: []}))},
    }));
    vi.spyOn(console, 'error').mockImplementation(() => {});
});

afterEach(() => {
    vi.restoreAllMocks();
});

describe('asset detail — moving to another asset on the same page', () => {
    it('closes the data editor opened on the asset before, drops its pending rows and puts its panel back', async () => {
        const view = render(AssetDetailPage, {props: {data: {assetId: 1}}});
        await settled();
        await fireEvent.click(aesthetics());
        await markPriceForDeletion(1);
        expect(aesthetics(), 'precondition: the editor folds the panel').toHaveAttribute('aria-expanded', 'false');

        await view.rerender({data: {assetId: 2}});
        await settled();

        expect(editorPanel()).not.toBeInTheDocument();
        expect(editButton()).toHaveAttribute('aria-pressed', 'false');
        expect(aesthetics()).toHaveAttribute('aria-expanded', 'true');

        await fireEvent.click(editButton());
        await waitFor(() => expect(screen.getByTestId(`row-actions-${DAY_OF[2]}`)).toBeInTheDocument());
        expect(screen.queryByTestId(`row-actions-${DAY_OF[1]}`)).not.toBeInTheDocument();
        expect(saveButton()).toBeDisabled();
        expect(boundary.deletePrices).not.toHaveBeenCalled();
    });
});

describe('asset detail — the asset window opened from the page', () => {
    it('is told when the saved provider was last read (CF-2): the page hands the window its own assignment', async () => {
        const lastFetchAt = '2026-12-14T09:00:00+00:00';
        const assignment = {asset_id: ALPHA.id, provider_code: 'mockprov', identifier: 'ALPHA', identifier_type: 'TICKER', provider_params: {}, last_fetch_at: lastFetchAt};
        vi.mocked(zodiosApi.get_provider_assignments_api_v1_assets_provider_assignments_get).mockResolvedValue([assignment] as never);
        render(AssetDetailPage, {props: {data: {assetId: ALPHA.id}}});
        await settled();

        await waitFor(() => expect(screen.getByTestId('asset-detail-edit-btn')).not.toBeDisabled());
        await fireEvent.click(screen.getByTestId('asset-detail-edit-btn'));

        await waitFor(() => expect(screen.getByTestId('provider-last-fetch')).toHaveAttribute('data-value', lastFetchAt));
    });
});
