// @vitest-environment jsdom
/**
 * The asset list and its filters in the address (K-19).
 *
 * Opening an asset and coming back used to show the whole list again: the filters lived in the page only, and the page is
 * mounted anew. They are now written into the address, which is what the app's ← returns to, and read from it when the
 * page is mounted. The parameters themselves are tested in `features/assets/list/assetListFilters.test.ts`; here it is
 * the page: what it restores, what it writes, and that a change of tab keeps both.
 *
 * The real page with a fake server: the asset card and the correlation lab are stand-ins, and `$app/*` is this file's.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {fireEvent, render, screen, setupI18n, waitFor} from '$test/component';

const boundary = vi.hoisted(() => ({
    assets: vi.fn(),
    goto: vi.fn(),
    cards: new Set<number>(),
    navigated: [] as Array<() => void>,
}));
vi.mock('$lib/api', () => {
    const programmed: Record<string, ReturnType<typeof vi.fn>> = {
        list_assets_api_v1_assets_query_get: boundary.assets,
        list_asset_signal_catalog_api_v1_assets_prices_signals_get: vi.fn(async () => ({items: []})),
        // The sync window reads it when it opens.
        list_enrichers_api_v1_assets_enrichers_get: vi.fn(async () => ({enrichers: []})),
    };
    const zodiosApi = new Proxy({} as Record<string, ReturnType<typeof vi.fn>>, {get: (_target, alias: string) => (programmed[alias] ??= vi.fn(async () => ({items: [], results: []})))});
    return {zodiosApi, ApiError: class ApiError extends Error {}, axiosInstance: {post: vi.fn(async () => ({data: {results: []}})), get: vi.fn(async () => ({data: {}}))}};
});
vi.mock('$app/navigation', () => ({
    goto: boundary.goto,
    afterNavigate: (callback: () => void) => boundary.navigated.push(callback),
    beforeNavigate: () => {},
    invalidate: async () => {},
    invalidateAll: async () => {},
}));
vi.mock('$app/stores', async () => {
    const {readable} = await import('svelte/store');
    // Read at subscription, as SvelteKit's `page` holds the address the page was opened with.
    return {page: {subscribe: (run: (value: {url: URL}) => void) => readable({url: new URL(window.location.href)}).subscribe(run)}};
});
vi.mock('$lib/workers/priceProcessingPool', () => ({processPriceItemsInParallel: async () => ({results: []})}));
vi.mock('$lib/stores/currencyGraphStore', async (importOriginal) => ({...(await importOriginal<object>()), getCurrencyGraph: vi.fn(async () => undefined)}));
vi.mock('$lib/stores/app/notify.svelte', () => ({notify: vi.fn()}));
vi.mock('$lib/features/assets/AssetCard.svelte', () => ({
    default: (_anchor: unknown, props: {asset: {id: number}}) => {
        boundary.cards.add(props.asset.id);
    },
}));
vi.mock('$lib/features/risk/AssetSetRiskPanel.svelte', () => ({default: () => {}}));

import {zodiosApi} from '$lib/api';
import {ensureCurrenciesLoaded} from '$lib/stores/reference/currencyStore';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {setDateRange} from '$lib/stores/dateRangeStore.svelte';
import AssetListPage from './+page.svelte';

const asset = (id: number, name: string, type: string, currency: string, active = true) => ({id, display_name: name, currency, asset_type: type, active, tx_count: 1});
const ASSETS = [asset(1, 'Aurora Fund', 'ETF', 'USD'), asset(2, 'Borealis Shares', 'STOCK', 'EUR'), asset(3, 'Aurora Old', 'ETF', 'USD', false)];

const address = () => new URL(window.location.href);
const open = (path: string) => history.replaceState(null, '', path);
/** The assets whose card the page drew since the last forget. */
const drawn = () => [...boundary.cards].sort();
const search = () => screen.getByTestId('assets-search-input') as HTMLInputElement;
const pressed = (testId: string) => screen.getByTestId(testId).getAttribute('aria-pressed');

async function mount() {
    boundary.cards.clear();
    const view = render(AssetListPage);
    await waitFor(() => expect(screen.getByTestId('assets-page')).toHaveAttribute('data-busy', 'false'));
    return view;
}

let account = 0;

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    transitionClientSession(`asset-filters-${++account}`);
    setDateRange('2026-03-01', '2026-03-05');
    boundary.assets.mockReset().mockResolvedValue(ASSETS);
    boundary.goto.mockReset().mockResolvedValue(undefined);
    boundary.navigated.length = 0;
});

afterEach(() => {
    open('/assets');
});

describe('asset list: the filters live in the address (K-19)', () => {
    it('shows the list as the address says it was left', async () => {
        open('/assets?q=aurora&type=ETF&currency=USD&status=all');

        await mount();

        expect(search().value).toBe('aurora');
        expect([pressed('assets-active-toggle'), pressed('assets-inactive-toggle')]).toEqual(['true', 'true']);
        await waitFor(() => expect(drawn()).toEqual([1, 3]));
    });

    it('writes what the user filters, keeping the rest of the address, and takes it out again', async () => {
        open('/assets?start=2026-03-01&end=2026-03-05');
        await mount();
        expect(address().searchParams.has('q')).toBe(false);

        await fireEvent.input(search(), {target: {value: 'aurora'}});
        await fireEvent.click(screen.getByTestId('assets-inactive-toggle'));

        await waitFor(() => expect([address().searchParams.get('q'), address().searchParams.get('status')]).toEqual(['aurora', 'all']));
        expect([address().searchParams.get('start'), address().searchParams.get('end')]).toEqual(['2026-03-01', '2026-03-05']);

        await fireEvent.input(search(), {target: {value: ''}});
        await fireEvent.click(screen.getByTestId('assets-inactive-toggle'));

        await waitFor(() => expect(address().search).toBe('?start=2026-03-01&end=2026-03-05'));
    });

    it('writes the typed search at once, before the pause that filters the list', async () => {
        await mount();
        // Only the search's own pause is frozen: an asset opened right after typing must find the search in the address,
        // which is what the app's ← returns to (the layout records it as the page is left).
        vi.useFakeTimers({toFake: ['setTimeout', 'clearTimeout']});
        try {
            await fireEvent.input(search(), {target: {value: 'aurora'}});

            expect(address().searchParams.get('q')).toBe('aurora');
        } finally {
            vi.useRealTimers();
        }
    });

    it('leaves no search pause running once the page is left', async () => {
        const {unmount} = await mount();
        vi.useFakeTimers({toFake: ['setTimeout', 'clearTimeout']});
        try {
            await fireEvent.input(search(), {target: {value: 'aurora'}});
            expect(vi.getTimerCount()).toBeGreaterThan(0);

            unmount();

            expect(vi.getTimerCount()).toBe(0);
        } finally {
            vi.useRealTimers();
        }
    });

    it('keeps the filters typed here across a change of tab', async () => {
        await mount();
        await fireEvent.input(search(), {target: {value: 'aurora'}});
        // The address follows the keys; the list filters after a pause in typing.
        await waitFor(() => expect(address().searchParams.get('q')).toBe('aurora'));

        await fireEvent.click(screen.getByTestId('assets-tab-correlation'));

        expect(boundary.goto).toHaveBeenCalledTimes(1);
        const target = new URL(boundary.goto.mock.calls[0][0] as string, window.location.href);
        expect([target.searchParams.get('tab'), target.searchParams.get('q')]).toEqual(['correlation', 'aurora']);
    });

    it('writes them again after a navigation that stays on the page', async () => {
        open('/assets?q=aurora');
        await mount();

        // A click on the sidebar while on the list: the address turns plain, the page and its filters stay.
        open('/assets');
        boundary.navigated.forEach((callback) => callback());

        expect(address().searchParams.get('q')).toBe('aurora');
    });
});

/**
 * The type filter of the list, as the user and the E2E reach it: the button names how many types are on, the panel is a
 * multi-select list with «Select all» and «Clear all», and a pick narrows the list at once without closing the panel.
 */
describe('asset list: the type filter', () => {
    const trigger = () => screen.getByTestId('assets-type-filter');
    const option = (type: string) => screen.getByTestId(`assets-type-filter-option-${type}`);
    const optionIds = () => screen.getAllByRole('option').map((element) => element.getAttribute('data-testid'));

    it('offers the types that have an asset, and narrows the list to the picked ones', async () => {
        open('/assets?status=all');
        await mount();
        expect(screen.queryByRole('listbox')).toBeNull();

        await fireEvent.click(trigger());

        expect(screen.getByRole('listbox')).toHaveAttribute('aria-multiselectable', 'true');
        expect(optionIds()).toEqual(['assets-type-filter-option-STOCK', 'assets-type-filter-option-ETF']);
        expect(option('ETF')).toHaveAttribute('aria-selected', 'false');
        // Each row draws its type through the shared icon map, which `asset-list.spec.ts` reads too.
        expect(option('ETF').querySelector('img')?.getAttribute('src')).toMatch(/^\/icons\/asset-types\//);

        boundary.cards.clear();
        await fireEvent.click(option('STOCK'));

        expect(option('STOCK')).toHaveAttribute('aria-selected', 'true');
        expect(trigger().textContent).toContain('(1)');
        expect(address().searchParams.get('type')).toBe('STOCK');
    });

    it('«Select all» and «Clear all» act on every type offered; the button closes the panel', async () => {
        await mount();
        await fireEvent.click(trigger());

        await fireEvent.click(screen.getByRole('button', {name: /select all/i}));
        expect(trigger().textContent).toContain('(2)');

        await fireEvent.click(screen.getByRole('button', {name: /clear all/i}));
        expect(trigger().textContent).not.toContain('(');
        expect(address().searchParams.has('type')).toBe(false);

        await fireEvent.click(trigger());
        expect(screen.queryByRole('listbox')).toBeNull();
        expect(screen.queryByTestId('assets-type-filter-option-STOCK')).toBeNull();
    });
});

/**
 * «Sync all» of the toolbar. It is drawn inside the toolbar's `actions` snippet, where a page name `actions` is the snippet
 * itself: what the button calls must not go by that name.
 */
describe('asset list: the toolbar’s «Sync all»', () => {
    it('opens the sync window of the listed assets', async () => {
        boundary.assets.mockResolvedValue(ASSETS.map((entry) => ({...entry, provider_code: 'mock'})));
        await mount();
        expect(screen.queryByTestId('asset-sync-modal')).toBeNull();

        await fireEvent.click(screen.getByTestId('assets-sync-all-button'));

        expect(await screen.findByTestId('asset-sync-modal')).toBeInTheDocument();
    });
});

describe('asset list: the currency filter’s badges', () => {
    it('take the currency’s own flag when the list of currencies arrives after the page', async () => {
        vi.mocked(zodiosApi.list_currencies_api_v1_utilities_currencies_get).mockResolvedValue({items: [{code: 'USD', name: 'US Dollar', symbol: '$', flag_emoji: '🇺🇸', country_codes: [], country_names: []}]} as never);
        open('/assets?currency=USD');
        await mount();
        const badge = screen.getByTestId('assets-currency-badge-USD');
        expect(badge, 'premise: the list is not in yet').toHaveTextContent('🏳️ USD');

        // Another language: the page's own menus have already asked for the list in English, answered empty by this file.
        await ensureCurrenciesLoaded('it');

        await waitFor(() => expect(badge).toHaveTextContent('🇺🇸 USD'));
    });
});
