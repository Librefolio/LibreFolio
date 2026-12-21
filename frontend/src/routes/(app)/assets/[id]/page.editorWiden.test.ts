// @vitest-environment jsdom
/**
 * The asset detail page when a save of the data editor widens the period.
 *
 * A save that adds days before or after the period shown widens it (`dateRange.widen`): the page then shows a period
 * that is no longer the preset the reader had chosen, so the preset is switched off, as on the FX pair page. Before,
 * the asset page kept it lit over a period it no longer described.
 *
 * How it is tested: the real page and the real date picker, mounted once. The API client is a fake server behind
 * `zodiosApi` and `axiosInstance`; the chart, the currency graph and `notify` are stand-ins, and so is the data editor,
 * whose save the test calls with the widened period the real one hands back.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {fireEvent, render, screen, setupI18n, waitFor} from '$test/component';

const boundary = vi.hoisted(() => ({
    prices: vi.fn(),
    /** The props the page gave the data editor's stand-in, read when the test saves. */
    editor: {props: null as null | {onsave: (expandedRange?: {start: string; end: string}) => Promise<void>}},
}));
vi.mock('$lib/api', async () => {
    const {schemas} = await import('$lib/api/generated');
    const programmed: Record<string, ReturnType<typeof vi.fn>> = {
        list_assets_api_v1_assets_query_get: vi.fn(async () => [ALPHA_ROW]),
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
vi.mock('$lib/features/assets/AssetDataEditorSection.svelte', () => ({
    default: (_anchor: unknown, props: NonNullable<typeof boundary.editor.props>) => {
        boundary.editor.props = props;
    },
}));

import {transitionClientSession} from '$lib/stores/app/clientSession';
import {getSettingsForPair, setPairSettings} from '$lib/stores/chartSettingsStore.svelte';
import {setDateRange} from '$lib/stores/dateRangeStore.svelte';
import {requestPortfolioRefresh} from '$lib/stores/portfolio/portfolioMutation';
import AssetDetailPage from './+page.svelte';

/** Days long past: no live poll runs on them. */
const RANGE = {start: '2026-03-01', end: '2026-03-05'};
/** What the editor hands back after a save that added older days: no preset describes it. */
const WIDENED = {start: '2019-05-02', end: '2026-03-05'};
const ALPHA_ROW = {id: 1, display_name: 'Alpha', currency: 'USD', asset_type: 'ETF', active: true, tx_count: 1};

const pageRoot = () => screen.getByTestId('asset-detail-page');
const preset = (key: string) => screen.getByTestId(`date-preset-${key}`);
const flush = () => new Promise((resolve) => setTimeout(resolve, 0));
async function settled() {
    for (let turn = 0; turn < 3; turn += 1) {
        await waitFor(() => expect(pageRoot()).toHaveAttribute('data-busy', 'false'));
        await flush();
    }
}

beforeAll(async () => {
    await setupI18n();
});

let session = 0;

beforeEach(() => {
    session += 1;
    transitionClientSession(`asset-editor-widen-${session}`);
    requestPortfolioRefresh();
    setDateRange(RANGE.start, RANGE.end);
    setPairSettings('asset-1', {...getSettingsForPair('asset-1', 'assets'), primaryView: 'absolute', signals: []});
    boundary.editor.props = null;
    boundary.prices.mockReset().mockImplementation(async (_url: string, items: Array<{asset_id: number}>) => ({
        data: {items: items.map((item) => ({asset_id: item.asset_id, prices: [{date: '2026-03-02', close: '10', currency: 'USD'}], events: [], signals: []}))},
    }));
    vi.spyOn(console, 'error').mockImplementation(() => {});
});

afterEach(() => {
    vi.restoreAllMocks();
});

describe('asset detail — a save of the data editor that widens the period', () => {
    it('switches the chosen preset off: the period shown is no longer that preset', async () => {
        render(AssetDetailPage, {props: {data: {assetId: 1}}});
        await settled();
        await fireEvent.click(preset('1m'));
        await settled();
        expect(preset('1m'), 'precondition: the reader chose «1 month»').toHaveAttribute('data-active', 'true');

        await fireEvent.click(screen.getByTestId('asset-detail-editdata-btn'));
        await waitFor(() => expect(boundary.editor.props, 'precondition: the data editor is open').not.toBeNull());
        await boundary.editor.props!.onsave(WIDENED);
        await settled();

        expect(preset('1m')).toHaveAttribute('data-active', 'false');
        expect(document.querySelectorAll('[data-testid^="date-preset-"][data-active="true"]')).toHaveLength(0);
    });
});
