// @vitest-environment jsdom
/**
 * The currency flag of the asset detail page opened directly: the asset arrives before the currency list, so the flag
 * starts as the white placeholder and must turn into the currency's own when the list arrives — in the header and in the
 * measure panel.
 *
 * How it is tested: the real page over a fake server, as `page.priceCurrency.test.ts`, with the currency list held until the
 * header is on screen. The measure panel is a stand-in that writes the flags it receives. Invented data.
 */
import {beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {render, screen, setupI18n, waitFor} from '$test/component';

interface PriceItem {
    asset_id: number;
    target_currency?: string;
    include_price?: boolean;
}

const boundary = vi.hoisted(() => ({
    assets: vi.fn(),
    routes: vi.fn(),
    prices: vi.fn(),
    changes: vi.fn(),
    provider: vi.fn(),
    quote: vi.fn(),
    convert: vi.fn(),
    currencies: vi.fn(),
}));
vi.mock('$lib/api', async () => {
    const {schemas} = await import('$lib/api/generated');
    const programmed: Record<string, ReturnType<typeof vi.fn>> = {
        list_assets_api_v1_assets_query_get: boundary.assets,
        list_routes_api_v1_fx_providers_routes_get: boundary.routes,
        list_currencies_api_v1_utilities_currencies_get: boundary.currencies,
        list_asset_signal_catalog_api_v1_assets_prices_signals_get: vi.fn(async () => ({items: []})),
        get_provider_assignments_api_v1_assets_provider_assignments_get: boundary.provider,
        get_current_prices_bulk_api_v1_assets_prices_current_post: boundary.quote,
        convert_currency_bulk_api_v1_fx_currencies_convert_post: boundary.convert,
        read_assets_bulk_api_v1_assets_get: vi.fn(async () => []),
        post: boundary.changes,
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
vi.mock('$lib/features/signals/components/MeasurePanel.svelte', async () => ({default: (await import('$test/harness/CurrencyFlagsProbe.svelte')).default}));

import AssetDetailPage from './+page.svelte';

const ALPHA = {id: 1, display_name: 'Alpha', currency: 'USD', asset_type: 'ETF', active: true, tx_count: 1};
const FLAG = '🇺🇸';

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    boundary.assets.mockResolvedValue([ALPHA]);
    boundary.routes.mockResolvedValue({items: []});
    boundary.provider.mockResolvedValue([]);
    boundary.prices.mockImplementation(async (_url: string, items: PriceItem[]) => ({data: {items: items.map((item) => ({asset_id: item.asset_id, prices: [], events: [], signals: []}))}}));
    boundary.changes.mockResolvedValue({items: []});
    boundary.quote.mockResolvedValue({items: []});
    boundary.convert.mockResolvedValue({results: [], errors: []});
});

describe('the currency flag of a page opened directly', () => {
    it('turns from the placeholder into the flag of the currency when the list arrives after the page', async () => {
        let arrive!: () => void;
        boundary.currencies.mockImplementation(
            () =>
                new Promise((resolve) => {
                    arrive = () => resolve({items: [{code: 'USD', name: 'US Dollar', symbol: '$', flag_emoji: FLAG, country_codes: [], country_names: []}]});
                }),
        );
        render(AssetDetailPage, {props: {data: {assetId: ALPHA.id}}});

        const header = () => screen.getByTestId('asset-detail-currency-flag');
        await waitFor(() => expect(header(), 'precondition: the header is drawn before the list, with the placeholder').toHaveTextContent('🏳️'), {timeout: 5_000});
        // The page draws two measure panels; only the price one is given flags.
        const panelFlags = () => screen.getAllByTestId('currency-flags-probe').map((panel) => panel.getAttribute('data-main'));

        arrive();

        await waitFor(() => expect(header()).toHaveTextContent(FLAG));
        await waitFor(() => expect(panelFlags()).toContain(FLAG));
    });
});
