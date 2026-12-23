/**
 * The «Allocazione» tab of the portfolio view (lane 80, issue #89, F2 + F3): Dashboard and broker page.
 *
 * Where am I exposed, looking at only a part? The tab asks `POST /portfolio/allocation` with the page's own scope, the dimension
 * and the user's filters; the backend answers with the base (the 100 % of the chart), what the class filter leaves out and what is
 * excluded, and `base + outside + excluded` is the net worth of the view's day. The frontend computes none of it, and neither does
 * this spec: it reads what the page sent and what the backend answered, and asserts the screen follows both.
 *
 * A question the session already answered is not asked again (ALLOC-2, `allocationCache`): a step that comes back to one is asserted
 * on the screen (the earlier answer's figures) and on the record (nothing sent since the step). The cache is the page's memory, so a
 * document load (`navigateTo`) empties it. Those tests abort the Dashboard's live price poll (`holdOffLivePrices`), whose success
 * would mark the answers stale in a test that outlasted its minute.
 *
 * Read-only on the shared database: TEST_USER, nothing written but the browser's own localStorage — the filters the tab remembers
 * per page (`lf_<userId>_allocation-filters:dashboard`, `…:broker:<id>`) and the privacy flag (`librefolio-privacy`). Each test
 * starts from the first opening (its keys removed before the tab mounts) and removes what it wrote, so no other spec meets a
 * remembered filter. A Playwright context is fresh per test, so the removal is hygiene, not a dependency.
 *
 * What the data must hold is read from the answer, never assumed: the class to turn off is one the answer lists with an amount, the
 * bucket to exclude is one the answer has a slice for, the slice to open is one that really lists assets, the broker is an owned one
 * whose answer has two classes. A missing case is a thrown Error pointing at `populate_mock_data.py`, never a skip. Owned brokers come
 * from `GET /brokers` (`page.request`, which nothing intercepts), never hard-coded. Every allocation request the page sends is recorded
 * with `page.on('request')` together with the answer it got; nothing here counts a request it did not watch the page send.
 *
 * Both projects run it. The layout is read from the same media queries the product reads (`lg` 1024: the filter column or the
 * «Filters» button with chips; `md` 768: the side boxes of the tiles; `sm` 640: dimension buttons or a select), never from the
 * project's name.
 *
 * The Class × dimension matrix (F4) is read the same way: the cells on screen are compared with the `matrix` of the answer the page
 * was given (`data-share`, the dot of an empty cell, `data-selected`, the set of columns), never with a value written here. Its
 * clicks are asserted on the next request body (or, back to a question already answered, on the screen) and on the remembered filters.
 *
 * The chart «Now» and the table point at each other. Where a slice or a country is drawn is asked of the chart itself (`__lfChart`
 * on its host), and it is pressed there with the device's own events, a double click under a mouse and two taps under a finger:
 * what is asserted is the row (`data-highlighted`, its assets) and the tooltip the chart opens, found by the name the chart holds.
 *
 * Settled states read: the tab root's `data-busy`, `T-tiles` and `T-results` visible, `T-results` `data-dimension` / `data-view`,
 * `T-results-matrix` `data-dimension`, the chart host's `data-chart-ready`, a row's `data-highlighted`.
 */

import type {Request} from '@playwright/test';
import {expect, test, type Locator, type Page} from '../fixtures/playwright';
import {waitForSettled} from '../fixtures/app-events';
import {login, navigateTo} from '../fixtures/auth-helpers';
import {focusHeaderControlByKeyboard} from '../fixtures/headerKeyboardFocus';
import {TEST_USER} from '../fixtures/test-users';

const API = '/api/v1';
const ALLOCATION_PATH = `${API}/portfolio/allocation`;
const REPORT_PATH = `${API}/portfolio/report`;
const PAGE_TIMEOUT = 30_000;

const DASH = 'dashboard-allocation-tab';
const BROKER = 'broker-allocation-tab';

/** `PRIVACY_PLACEHOLDER` of `src/lib/utils/privacy/maskable.ts`, copied rather than imported: that module needs `$app/environment`, which Playwright's node cannot resolve (as `privacy-masking.spec.ts` does). */
const PRIVACY_PLACEHOLDER = '•••';
/** `PRIVACY_STORAGE_KEY` of `privacyStore.svelte.ts`: a bare key, device-local. */
const PRIVACY_STORAGE_KEY = 'librefolio-privacy';

/** What the first opening leaves out of the body: no class filter, no exclusion, no history. */
const FILTER_KEYS = ['classes', 'types', 'exclude_buckets', 'exclude_asset_ids', 'include_history'];

type AllocationBody = {
    broker_ids?: number[];
    date_range?: {start?: string; end?: string};
    target_currency?: string;
    apply_ownership_share?: boolean;
    dimension?: string;
    classes?: string[];
    types?: string[];
    exclude_buckets?: string[];
    exclude_asset_ids?: number[];
    include_history?: boolean;
};

type AllocationAnswer = {
    currency: string;
    dimension: string;
    applicable_buckets: string[];
    portfolio_total: string;
    base: string;
    base_share_of_portfolio: string | null;
    slices: Array<{key: string; asset_id: number | null; amount: string; assets: Array<{asset_id: number; amount: string}>}>;
    outside: {amount: string; by_class: Array<{asset_class: string; amount: string}>};
    excluded: {amount: string; by_bucket: Array<{key: string; amount: string}>; by_asset: Array<{asset_id: number; amount: string}>};
    classes: Array<{asset_class: string; amount: string; types: Array<{asset_type: string; amount: string}>}>;
    assets: Array<{asset_id: number; asset_class: string; amount: string; name: string}>;
    matrix: AllocationMatrixAnswer | null;
    history: unknown[] | null;
};

/** `AllocationMatrix` of `schemas/portfolio/allocation.py`: classes and buckets largest first; `null` in the asset dimension; it does not depend on the filters. */
type AllocationMatrixAnswer = {
    rows: string[];
    columns: string[];
    cells: Array<{asset_class: string; key: string; amount: string; share_of_portfolio: string | null}>;
    unattributed: Array<{reason: string; amount: string}>;
};

/** One allocation request the page sent, and the answer it got (null until it lands, and for a request that failed). */
interface Allocation {
    body: AllocationBody;
    answer: AllocationAnswer | null;
}

type BrokerListItem = {id: number; name: string; user_role?: string | null; user_share_percentage?: string | number | null};
type StoredFilters = {classes: string[] | null; types: string[]; excludeBuckets: string[]; excludeAssetIds: number[]};

// ---------------------------------------------------------------------------------------------------------------------------------
// What the page asked, and what it was told
// ---------------------------------------------------------------------------------------------------------------------------------

/** Every `POST /portfolio/allocation` the page sends, in order, each with its answer once it lands. Armed before the navigation that opens the tab. */
function recordAllocations(page: Page): Allocation[] {
    const calls: Allocation[] = [];
    const byRequest = new Map<Request, Allocation>();
    page.on('request', (request) => {
        if (request.method() !== 'POST' || new URL(request.url()).pathname !== ALLOCATION_PATH) return;
        const call: Allocation = {body: (request.postDataJSON() ?? {}) as AllocationBody, answer: null};
        byRequest.set(request, call);
        calls.push(call);
    });
    page.on('response', async (response) => {
        const call = byRequest.get(response.request());
        if (!call || !response.ok()) return;
        try {
            call.answer = (await response.json()) as AllocationAnswer;
        } catch {
            // The page navigated away while the body was read: that request has no answer to keep.
        }
    });
    return calls;
}

/** One report the page asked from «All»'s `"min"` sentinel: the first day of the history it answered (null: none, or no answer yet). */
interface ReportFromMin {
    answered: boolean;
    firstDay: string | null;
}

/** Every `POST /portfolio/report` with the history the page sends from `"min"`. Armed before the navigation that opens the page under «All». */
function recordReportsFromMin(page: Page): ReportFromMin[] {
    const reports: ReportFromMin[] = [];
    const byRequest = new Map<Request, ReportFromMin>();
    page.on('request', (request) => {
        if (request.method() !== 'POST' || new URL(request.url()).pathname !== REPORT_PATH) return;
        const body = request.postDataJSON() as {date_range?: {start?: string}; include_history?: boolean} | null;
        if (body?.date_range?.start !== 'min' || body.include_history !== true) return;
        const report: ReportFromMin = {answered: false, firstDay: null};
        byRequest.set(request, report);
        reports.push(report);
    });
    page.on('response', async (response) => {
        const report = byRequest.get(response.request());
        if (!report || !response.ok()) return;
        try {
            report.firstDay = ((await response.json()) as {history?: Array<{date: string}> | null}).history?.[0]?.date ?? null;
            report.answered = true;
        } catch {
            // The page navigated away while the body was read: that request has no answer to keep.
        }
    });
    return reports;
}

/** The first request sent after `since` whose body `accept`s, once its answer has landed. */
async function answeredAfter(calls: readonly Allocation[], since: number, accept: (body: AllocationBody) => boolean, message: string): Promise<Allocation & {answer: AllocationAnswer}> {
    const find = () => calls.slice(since).find((call) => call.answer !== null && accept(call.body));
    await expect.poll(() => find() !== undefined, {message, timeout: PAGE_TIMEOUT}).toBe(true);
    const found = find();
    if (!found || found.answer === null) throw new Error(message);
    return {body: found.body, answer: found.answer};
}

/**
 * ALLOC-2: the step led to a question the session had already answered. Call it once the screen shows that answer: the tab is settled
 * and has sent nothing since `since` (a request that had left would be on record, and the tab busy until its answer).
 */
async function expectNothingAsked(tab: Locator, calls: readonly Allocation[], since: number, where: string): Promise<void> {
    await waitForSettled(tab, PAGE_TIMEOUT);
    expect(
        calls.slice(since).map((call) => call.body),
        `${where}: the session holds that answer, yet the page asked again`,
    ).toEqual([]);
}

/**
 * The Dashboard follows the current prices: a minute after its report, and every minute after, it posts `/assets/prices/current`, a
 * write, which marks the session's allocation answers stale. A test that expects an answer from the cache aborts that request in the
 * browser, so its length never decides the verdict; nothing is written and no price provider is asked.
 */
async function holdOffLivePrices(page: Page): Promise<void> {
    await page.route('**/api/v1/assets/prices/current*', (route) => route.abort());
}

/** The first opening: no class filter, no exclusion, no history, the sector dimension. */
function isFirstOpening(body: AllocationBody): boolean {
    return body.dimension === 'sector' && FILTER_KEYS.every((key) => !(key in body));
}

function sorted<T extends string | number>(values: readonly T[] | undefined): T[] {
    return [...(values ?? [])].sort();
}

function sameSet(actual: readonly string[] | undefined, expected: readonly string[]): boolean {
    return actual !== undefined && JSON.stringify(sorted(actual)) === JSON.stringify(sorted(expected));
}

/** `base + outside + excluded` is the net worth of the view's day: the backend's invariant, read on the strings it wrote. */
function expectNavIdentity(answer: AllocationAnswer, where: string): void {
    const sum = parseFloat(answer.base) + parseFloat(answer.outside.amount) + parseFloat(answer.excluded.amount);
    expect(Math.abs(sum - parseFloat(answer.portfolio_total)), `${where}: base + outside + excluded (${sum}) is not the net worth (${answer.portfolio_total})`).toBeLessThanOrEqual(0.01);
}

/** The base tile draws `answer`: its bar carries the share the backend sent, as written (the amount beside it is animated). */
async function expectBaseOf(page: Page, answer: AllocationAnswer, where: string): Promise<void> {
    await expect(page.getByTestId(`${DASH}-tiles-base-bar`), `${where}: the base tile does not show that answer`).toHaveAttribute('data-share', String(answer.base_share_of_portfolio ?? ''));
}

// ---------------------------------------------------------------------------------------------------------------------------------
// Owned brokers
// ---------------------------------------------------------------------------------------------------------------------------------

/** The brokers the Dashboard counts as the user's own: OWNER with a share unset or above zero, as `getOwnedBrokers()` keeps them. */
async function ownedBrokerIds(page: Page): Promise<number[]> {
    const response = await page.request.get(`${API}/brokers`);
    expect(response.ok(), `GET ${API}/brokers → HTTP ${response.status()}`).toBe(true);
    const items = ((await response.json()) as {items?: BrokerListItem[]}).items ?? [];
    return items
        .filter((broker) => broker.user_role === 'OWNER' && (broker.user_share_percentage == null || Number(broker.user_share_percentage) > 0))
        .map((broker) => broker.id)
        .sort((left, right) => left - right);
}

function requireOwned(owned: readonly number[]): void {
    if (owned.length === 0) throw new Error(`${TEST_USER.username} owns no broker: the Dashboard cannot ask the allocation. Check populate_mock_data.py.`);
}

/**
 * The Dashboard's scope is the brokers the user owns, never none (which the backend widens to every broker the user can see). `readings`
 * are the owned set as the backend listed it on both sides of the page's own read: a neighbour may create or delete a broker of this user
 * in between, so the body must equal one of them.
 */
function isOwnedScope(body: AllocationBody, readings: readonly (readonly number[])[]): boolean {
    const ids = body.broker_ids;
    return Array.isArray(ids) && ids.length > 0 && readings.some((owned) => JSON.stringify(sorted(owned)) === JSON.stringify(sorted(ids)));
}

/** An owned broker whose own answer (the broker page's: counted whole) holds two classes with an amount — a class filter needs one to turn off and one to keep. */
async function ownedBrokerWithTwoClasses(page: Page, owned: readonly number[]): Promise<number> {
    for (const id of owned) {
        const response = await page.request.post(ALLOCATION_PATH, {data: {broker_ids: [id], apply_ownership_share: false, dimension: 'sector'}, timeout: PAGE_TIMEOUT});
        expect(response.ok(), `POST ${ALLOCATION_PATH} for broker ${id} → HTTP ${response.status()}`).toBe(true);
        const answer = (await response.json()) as AllocationAnswer;
        if (answer.classes.filter((row) => parseFloat(row.amount) > 0).length >= 2) return id;
    }
    throw new Error(`None of ${TEST_USER.username}'s owned brokers (${owned.join(', ')}) holds two classes: a class filter on the broker page needs two. Check backend/test_scripts/test_db/populate_mock_data.py.`);
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The browser's memory
// ---------------------------------------------------------------------------------------------------------------------------------

interface StorageKeys {
    dashboard: string;
    broker: (brokerId: number) => string;
}

/** The user-scoped keys the tab writes (`getUserStorageKey`: `lf_<userId>_<key>`), for the user this page is signed in as. */
async function userStorageKeys(page: Page): Promise<StorageKeys> {
    const response = await page.request.get(`${API}/auth/me`);
    expect(response.ok(), `GET ${API}/auth/me → HTTP ${response.status()}`).toBe(true);
    const id = ((await response.json()) as {user?: {id?: number | string}}).user?.id;
    if (id === undefined) throw new Error('GET /auth/me carries no user id: the storage key of the filters cannot be built');
    return {dashboard: `lf_${id}_allocation-filters:dashboard`, broker: (brokerId) => `lf_${id}_allocation-filters:broker:${brokerId}`};
}

async function readStored(page: Page, key: string): Promise<StoredFilters | null> {
    const raw = await page.evaluate((storageKey) => localStorage.getItem(storageKey), key);
    return raw === null ? null : (JSON.parse(raw) as StoredFilters);
}

async function forgetStored(page: Page, keys: readonly string[]): Promise<void> {
    await page.evaluate((storageKeys) => {
        for (const key of storageKeys) localStorage.removeItem(key);
    }, keys as string[]);
}

/** The `finally` half: what the test wrote is removed. It never throws, so it cannot hide the failure that brought the test here. */
async function cleanUp(page: Page, keys: readonly string[]): Promise<void> {
    await forgetStored(page, keys).catch(() => undefined);
}

// ---------------------------------------------------------------------------------------------------------------------------------
// Layout, as the product reads it
// ---------------------------------------------------------------------------------------------------------------------------------

async function matches(page: Page, query: string): Promise<boolean> {
    return page.evaluate((mediaQuery) => window.matchMedia(mediaQuery).matches, query);
}

/** `lg`: the filter panel is a column; below it, behind the «Filters» button, with the choices as chips. */
const isWide = (page: Page) => matches(page, '(min-width: 1024px)');
/** `md`: the «Outside the filter» and «Excluded» boxes of the tiles are drawn; below it, one line under the base. */
const hasSideBoxes = (page: Page) => matches(page, '(min-width: 768px)');

// ---------------------------------------------------------------------------------------------------------------------------------
// Opening the tab
// ---------------------------------------------------------------------------------------------------------------------------------

function dashboard(page: Page): Locator {
    return page.getByTestId('dashboard-page');
}

/** The tab has asked, been answered, and drawn: tiles and results on screen, no failure, `data-busy` ended `false`. */
async function tabReady(page: Page, tabId: string): Promise<Locator> {
    const tab = page.getByTestId(tabId);
    await expect(tab).toBeVisible({timeout: PAGE_TIMEOUT});
    await expect(page.getByTestId(`${tabId}-tiles`)).toBeVisible({timeout: PAGE_TIMEOUT});
    await expect(page.getByTestId(`${tabId}-results`)).toBeVisible({timeout: PAGE_TIMEOUT});
    await waitForSettled(tab, PAGE_TIMEOUT);
    await expect(page.getByTestId(`${tabId}-failed`)).toHaveCount(0);
    return tab;
}

/** The Dashboard, then its «Allocazione» tab through the tab bar. */
async function openDashboardTab(page: Page): Promise<Locator> {
    await navigateTo(page, '/dashboard');
    await waitForSettled(dashboard(page), PAGE_TIMEOUT);
    await page.getByTestId('dashboard-tab-allocazione').click();
    return tabReady(page, DASH);
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The filters: a column on a wide screen, a popover below it
// ---------------------------------------------------------------------------------------------------------------------------------

/** The filter panel on screen, whichever way the layout shows it; a toggle is asked for its state and clicked only if it is not there. */
async function openFilters(page: Page, tabId: string): Promise<Locator> {
    if (!(await isWide(page))) {
        const button = page.getByTestId(`${tabId}-filters-button`);
        await expect(button).toBeVisible({timeout: PAGE_TIMEOUT});
        if ((await button.getAttribute('aria-expanded')) !== 'true') await button.click();
        await expect(button).toHaveAttribute('aria-expanded', 'true');
    }
    const panel = page.getByTestId(`${tabId}-filters`);
    await expect(panel).toBeVisible({timeout: PAGE_TIMEOUT});
    return panel;
}

/** Below `lg`, the popover closed (Escape), so what lies under it can be clicked; on a wide screen the column stays. */
async function closeFilters(page: Page, tabId: string): Promise<void> {
    if (await isWide(page)) return;
    const button = page.getByTestId(`${tabId}-filters-button`);
    if ((await button.getAttribute('aria-expanded')) === 'true') await page.keyboard.press('Escape');
    await expect(button).toHaveAttribute('aria-expanded', 'false');
    await expect(page.getByTestId(`${tabId}-filters`)).toBeHidden();
}

/** A class switch of the panel, asserted in the state it is expected to be in before it is pressed. */
async function pressClassSwitch(page: Page, tabId: string, assetClass: string, from: 'on' | 'off'): Promise<void> {
    const toggle = page.getByTestId(`${tabId}-filters-class-${assetClass}-switch`);
    await expect(toggle, `precondition: class ${assetClass} is ${from}`).toHaveAttribute('aria-checked', String(from === 'on'));
    await toggle.click();
}

/** The «Included assets» fold of the open panel: it starts closed (again after a reload), so it is pressed only if it is. */
async function openAssetsFold(page: Page, tabId: string): Promise<void> {
    const fold = page.getByTestId(`${tabId}-filters-assets`);
    await expect(fold).toBeVisible({timeout: PAGE_TIMEOUT});
    if ((await fold.getAttribute('data-open')) !== 'true') await page.getByTestId(`${tabId}-filters-assets-toggle`).click();
    await expect(fold).toHaveAttribute('data-open', 'true');
}

// ---------------------------------------------------------------------------------------------------------------------------------
// Dimension and view
// ---------------------------------------------------------------------------------------------------------------------------------

/** The dimension the way a user picks it: its button, at every width (86 ICONE). Ends on the choice made. */
async function chooseDimension(page: Page, tabId: string, dimension: 'sector' | 'geography' | 'type' | 'asset'): Promise<void> {
    const button = page.getByTestId(`${tabId}-results-dimension-${dimension}`);
    await button.click();
    await expect(button).toHaveAttribute('aria-pressed', 'true');
}

/** A CSS attribute-selector string value. */
function cssString(value: string): string {
    return `"${value.replace(/\\/g, '\\\\').replace(/"/g, '\\"')}"`;
}

/** A row of the results table by its `data-row-id` (`slice:<key>`, `detail:<key>:<assetId>`, `excluded:bucket:<key>`…). */
function tableRow(page: Page, tabId: string, rowId: string): Locator {
    return page.getByTestId(`${tabId}-results-table`).locator(`tr[data-row-id=${cssString(rowId)}]`);
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The chart «Now»: where a slice or a country is drawn, asked of the chart itself
// ---------------------------------------------------------------------------------------------------------------------------------

/** A point of a chart, in its own pixels: from the top left corner of its host. */
type ChartPoint = {x: number; y: number};

/** An arc of the one-ring pie: its slice's key, the name the chart holds for it (what its tooltip opens with), its middle and its length. */
type PieArc = ChartPoint & {key: string; name: string; length: number};

/** The host of the chart «Now», once it has drawn: the element that counts its renders and keeps its ECharts instance (`attachChartReady`). */
async function drawnChart(page: Page): Promise<Locator> {
    const host = page.getByTestId(`${DASH}-results-chart`).locator('[data-chart-ready]');
    await expect(host).toHaveAttribute('data-chart-ready', 'true', {timeout: PAGE_TIMEOUT});
    return host;
}

/** The arcs of the pie as ECharts laid them out (a one-shot read). */
async function pieArcs(host: Locator): Promise<PieArc[]> {
    return host.evaluate((node) => {
        type Sector = {cx: number; cy: number; r0: number; r: number; startAngle: number; endAngle: number};
        type Data = {count: () => number; getName: (index: number) => string; getRawDataItem: (index: number) => {rawName: string}; getItemLayout: (index: number) => Sector | undefined};
        const chart = (node as unknown as {__lfChart: {getModel: () => {getSeriesByIndex: (index: number) => {getData: () => Data}}}}).__lfChart;
        const data = chart.getModel().getSeriesByIndex(0).getData();
        const arcs: Array<{key: string; name: string; x: number; y: number; length: number}> = [];
        for (let index = 0; index < data.count(); index++) {
            const sector = data.getItemLayout(index);
            if (!sector) continue;
            const middle = (sector.startAngle + sector.endAngle) / 2;
            const radius = (sector.r0 + sector.r) / 2;
            arcs.push({key: data.getRawDataItem(index).rawName, name: data.getName(index), x: sector.cx + Math.cos(middle) * radius, y: sector.cy + Math.sin(middle) * radius, length: Math.abs(sector.endAngle - sector.startAngle) * radius});
        }
        return arcs;
    });
}

/** The longest arc among the slices `keys`: the surest one to press. */
async function longestArc(host: Locator, keys: readonly string[]): Promise<PieArc> {
    const [longest] = (await pieArcs(host)).filter((arc) => keys.includes(arc.key)).sort((left, right) => right.length - left.length);
    if (!longest || longest.length < 8) throw new Error(`The pie draws no arc long enough to press among ${keys.join(', ')}. Check backend/test_scripts/test_db/populate_mock_data.py.`);
    return longest;
}

/** The feature names of the world the map draws, by ISO A3 code: the product's own file. */
async function worldNames(page: Page): Promise<Map<string, string>> {
    const response = await page.request.get('/data/world.json');
    expect(response.ok(), `GET /data/world.json → HTTP ${response.status()}`).toBe(true);
    const world = (await response.json()) as {features: Array<{properties: {name?: string; ISO_A3?: string}}>};
    return new Map(world.features.flatMap(({properties}) => (properties.ISO_A3 && properties.name ? [[properties.ISO_A3, properties.name] as const] : [])));
}

/**
 * Among `countries`, the point of the map with the most of its own country around it, on the chart as drawn (a one-shot read).
 * The bottom left corner is left alone: the colour scale lies over it.
 */
async function countryPoint(host: Locator, countries: ReadonlyArray<{key: string; name: string}>): Promise<ChartPoint & {key: string}> {
    const found = await host.evaluate(
        (node, candidates) => {
            type Region = {getBoundingRect: () => {x: number; y: number; width: number; height: number}; contain: (coordinate: number[]) => boolean};
            type Chart = {
                getWidth: () => number;
                getHeight: () => number;
                convertToPixel: (finder: {seriesIndex: number}, value: number[]) => number[] | null;
                convertFromPixel: (finder: {seriesIndex: number}, value: number[]) => number[] | null;
                getModel: () => {getSeriesByIndex: (index: number) => {coordinateSystem: {getRegion: (name: string) => Region | undefined}}};
            };
            const chart = (node as unknown as {__lfChart: Chart}).__lfChart;
            const finder = {seriesIndex: 0};
            const geo = chart.getModel().getSeriesByIndex(0).coordinateSystem;
            const around = [
                [1, 0],
                [-1, 0],
                [0, 1],
                [0, -1],
                [0.7, 0.7],
                [-0.7, 0.7],
                [0.7, -0.7],
                [-0.7, -0.7],
            ];
            const steps = 32;
            let best: {key: string; x: number; y: number; room: number} | null = null;
            for (const {key, name} of candidates) {
                const region = geo.getRegion(name);
                if (!region) continue;
                const inside = (x: number, y: number): boolean => {
                    const coordinate = chart.convertFromPixel(finder, [x, y]);
                    return coordinate !== null && region.contain(coordinate);
                };
                const box = region.getBoundingRect();
                for (let column = 1; column < steps; column++) {
                    for (let line = 1; line < steps; line++) {
                        const pixel = chart.convertToPixel(finder, [box.x + (box.width * column) / steps, box.y + (box.height * line) / steps]);
                        if (!pixel) continue;
                        const [x, y] = pixel;
                        const onScale = x < 200 && y > chart.getHeight() - 45;
                        if (onScale || x < 0 || y < 0 || x >= chart.getWidth() || y >= chart.getHeight() || !inside(x, y)) continue;
                        let room = 0;
                        while (room < 12 && around.every(([dx, dy]) => inside(x + dx * (room + 1), y + dy * (room + 1)))) room++;
                        if (!best || room > best.room) best = {key, x, y, room};
                    }
                }
            }
            return best;
        },
        [...countries],
    );
    if (!found || found.room < 2) throw new Error(`The map draws no country large enough to press among ${countries.map(({key}) => key).join(', ')}. Check backend/test_scripts/test_db/populate_mock_data.py.`);
    return found;
}

/** Two presses on a point of a chart, as the device makes them: two taps under a finger, a double click under a mouse. */
async function pressTwice(page: Page, host: Locator, at: ChartPoint): Promise<void> {
    await host.evaluate((element) => element.scrollIntoView({block: 'center', behavior: 'instant'}));
    const box = await host.boundingBox();
    if (!box) throw new Error('the chart has no box: it cannot be pressed');
    const [x, y] = [box.x + at.x, box.y + at.y];
    if (await matches(page, '(pointer: coarse)')) {
        await page.touchscreen.tap(x, y);
        await page.touchscreen.tap(x, y);
    } else {
        await page.mouse.dblclick(x, y);
    }
}

/**
 * Presses twice where `aim` says until `row` flashes. A chart still settling its layout may have moved under the press, so the
 * point is asked again each time; pressing a second time on a row already shown changes nothing.
 */
async function pressTwiceUntilFlashed(page: Page, host: Locator, aim: () => Promise<ChartPoint>, row: Locator): Promise<void> {
    await expect(async () => {
        await pressTwice(page, host, await aim());
        await expect(row).toHaveAttribute('data-highlighted', 'true', {timeout: 2_000});
    }).toPass({timeout: PAGE_TIMEOUT});
}

/** Before the presses: the row is there, nothing flashes it and its slice is closed. */
async function expectClosedRow(page: Page, row: Locator, slice: AllocationAnswer['slices'][number]): Promise<void> {
    await expect(row).toHaveAttribute('data-highlighted', 'false');
    for (const asset of slice.assets) await expect(tableRow(page, DASH, `detail:${slice.key}:${asset.asset_id}`)).toHaveCount(0);
}

/** After them: the slice is open on its assets and its row is on screen (that the table scrolls to it is pinned in `AllocationTable.test.ts`). */
async function expectOpenedRow(page: Page, row: Locator, slice: AllocationAnswer['slices'][number]): Promise<void> {
    for (const asset of slice.assets) await expect(tableRow(page, DASH, `detail:${slice.key}:${asset.asset_id}`), `the slice ${slice.key} does not show asset ${asset.asset_id} under it`).toBeVisible();
    await expect(row).toBeInViewport();
}

// ---------------------------------------------------------------------------------------------------------------------------------
// The Class × dimension matrix
// ---------------------------------------------------------------------------------------------------------------------------------

/** The matrix of the Dashboard tab's results (`T-results-matrix`). */
const MATRIX = `${DASH}-results-matrix`;
/** What `AllocationMatrix` draws for a cell the backend did not list (or listed at zero). */
const EMPTY_CELL = '·';

/** What the filters keep, for the cells to be framed: the classes that are on (`null` = every class) and the buckets taken out of the 100 %. */
interface MatrixSelection {
    classes: readonly string[] | null;
    excluded: readonly string[];
}

const matrixCellId = (assetClass: string, key: string): string => `${MATRIX}-cell-${assetClass}-${key}`;

/** The matrix the answer carries, or an Error: every dimension but the asset one has one when a class is held. */
function requireMatrix(answer: AllocationAnswer, where: string): AllocationMatrixAnswer {
    const matrix = answer.matrix;
    if (!matrix || matrix.rows.length === 0 || matrix.columns.length === 0) {
        throw new Error(`The ${where} answer carries no matrix (rows: ${matrix?.rows.length ?? 0}, columns: ${matrix?.columns.length ?? 0}): the matrix needs a held class. Check backend/test_scripts/test_db/populate_mock_data.py.`);
    }
    return matrix;
}

/** The backend's promise: the listed cells plus what has no column are the net worth of the view's day. */
function expectMatrixIdentity(answer: AllocationAnswer, matrix: AllocationMatrixAnswer, where: string): void {
    const cells = matrix.cells.reduce((total, cell) => total + parseFloat(cell.amount), 0);
    const unattributed = matrix.unattributed.reduce((total, row) => total + parseFloat(row.amount), 0);
    expect(Math.abs(cells + unattributed - parseFloat(answer.portfolio_total)), `${where}: cells (${cells}) + unattributed (${unattributed}) is not the net worth (${answer.portfolio_total})`).toBeLessThanOrEqual(0.01);
}

/** Every cell on screen, by test id, in one round trip (a one-shot read: always wrapped in `expect.poll`). */
async function readMatrixCells(page: Page): Promise<Map<string, {share: string | null; text: string; selected: string | null}>> {
    const cells = await page
        .locator(`[data-testid^=${cssString(`${MATRIX}-cell-`)}]`)
        .evaluateAll((nodes) => nodes.map((node) => ({id: node.getAttribute('data-testid') ?? '', share: node.getAttribute('data-share'), text: (node.textContent ?? '').trim(), selected: node.getAttribute('data-selected')})));
    return new Map(cells.map((cell) => [cell.id, {share: cell.share, text: cell.text, selected: cell.selected}]));
}

/** The columns on screen, as the bucket keys of their test ids. */
async function readMatrixColumns(page: Page): Promise<string[]> {
    const prefix = `${MATRIX}-col-`;
    const ids = await page.locator(`[data-testid^=${cssString(prefix)}]`).evaluateAll((nodes) => nodes.map((node) => node.getAttribute('data-testid') ?? ''));
    return sorted(ids.map((id) => id.slice(prefix.length)));
}

/**
 * What differs between the cells on screen and the answer's matrix: the number of cells drawn (rows × columns), the share of a listed cell,
 * the dot (and no share) of an unlisted one, and whether it is framed as the filters say. An empty list is a match.
 */
async function matrixMismatches(page: Page, matrix: AllocationMatrixAnswer, selection: MatrixSelection): Promise<string[]> {
    const drawn = await readMatrixCells(page);
    const listed = new Map(matrix.cells.map((cell) => [`${cell.asset_class}\u0000${cell.key}`, cell]));
    const problems: string[] = [];
    const expected = matrix.rows.length * matrix.columns.length;
    if (drawn.size !== expected) problems.push(`${drawn.size} cells drawn, the answer has ${matrix.rows.length} rows × ${matrix.columns.length} columns = ${expected}`);
    for (const assetClass of matrix.rows) {
        for (const key of matrix.columns) {
            const id = matrixCellId(assetClass, key);
            const cell = drawn.get(id);
            if (!cell) {
                problems.push(`${id}: not drawn`);
                continue;
            }
            const answered = listed.get(`${assetClass}\u0000${key}`);
            if (answered && parseFloat(answered.amount) !== 0) {
                const share = answered.share_of_portfolio;
                const same = share === null ? cell.share === '' : Math.abs(parseFloat(cell.share ?? '') - parseFloat(share)) < 1e-9;
                if (!same) problems.push(`${id}: data-share ${JSON.stringify(cell.share)}, the answer says ${JSON.stringify(share)}`);
            } else {
                if (cell.text !== EMPTY_CELL) problems.push(`${id}: the answer lists no amount but the cell shows ${JSON.stringify(cell.text)}`);
                if (!answered && cell.share !== '') problems.push(`${id}: the answer lists no cell but data-share is ${JSON.stringify(cell.share)}`);
            }
            const selected = (selection.classes === null || selection.classes.includes(assetClass)) && !selection.excluded.includes(key);
            if (cell.selected !== String(selected)) problems.push(`${id}: data-selected ${JSON.stringify(cell.selected)}, expected ${selected}`);
        }
    }
    return problems;
}

/** The matrix on screen is the one of `answer`: its dimension, its columns, and every cell as `matrixMismatches` reads them. */
async function expectMatrixDrawn(page: Page, answer: AllocationAnswer, matrix: AllocationMatrixAnswer, selection: MatrixSelection, where: string): Promise<void> {
    const root = page.getByTestId(MATRIX);
    await expect(root, `${where}: the matrix is not on screen`).toBeVisible({timeout: PAGE_TIMEOUT});
    await expect(root, `${where}: the matrix is not in the dimension of the answer`).toHaveAttribute('data-dimension', answer.dimension, {timeout: PAGE_TIMEOUT});
    await expect.poll(() => readMatrixColumns(page), {message: `${where}: the columns on screen are not the answer's`, timeout: PAGE_TIMEOUT}).toEqual(sorted(matrix.columns));
    await expect.poll(() => matrixMismatches(page, matrix, selection), {message: `${where}: the cells on screen do not follow the answer`, timeout: PAGE_TIMEOUT}).toEqual([]);
}

// ---------------------------------------------------------------------------------------------------------------------------------
// Privacy
// ---------------------------------------------------------------------------------------------------------------------------------

/**
 * Flips privacy from the header, asserting the state before and after (`flipPrivacy` of `allocation-negative-cash.spec.ts`).
 * The header slides away on scroll: a header control reached by keyboard pins it, so the click lands on the toggle.
 */
async function flipPrivacy(page: Page, on: boolean): Promise<void> {
    const header = page.getByTestId('app-header');
    const toggle = header.getByTestId('privacy-toggle');
    await expect(toggle, `privacy starts ${on ? 'off' : 'on'}`).toHaveAttribute('aria-pressed', String(!on));
    await focusHeaderControlByKeyboard(page, 'privacy-toggle');
    await expect(header).toHaveAttribute('data-scroll-state', 'pinned');
    await toggle.click();
    await expect(toggle).toHaveAttribute('aria-pressed', String(on));
}

// ---------------------------------------------------------------------------------------------------------------------------------

test.describe('«Allocazione» tab (lane 80, #89)', () => {
    test('the Dashboard asks for the brokers the user owns with the first-opening body, and the base, the outside and the excluded add up to the net worth', async ({page}) => {
        test.setTimeout(120_000);
        const calls = recordAllocations(page);
        await login(page, TEST_USER);
        const keys = await userStorageKeys(page);
        const readings = [await ownedBrokerIds(page)];
        requireOwned(readings[0]);
        await forgetStored(page, [keys.dashboard]);
        try {
            await openDashboardTab(page);
            const first = await answeredAfter(calls, 0, isFirstOpening, 'the tab never asked the first-opening question (sector, no filter)');
            readings.push(await ownedBrokerIds(page));

            // The scope: the owned brokers (never none, which the backend widens), counted at the owner's share.
            expect(isOwnedScope(first.body, readings), `the first body is not over exactly the brokers the user owns (body: ${JSON.stringify(first.body.broker_ids)}; owned: ${readings.map((ids) => `[${ids.join(', ')}]`).join(' or ')})`).toBe(true);
            expect(first.body.apply_ownership_share, 'the Dashboard counts the owner’s share: no apply_ownership_share:false').toBeUndefined();

            // The identity, on the answer the page was given.
            expectNavIdentity(first.answer, 'first opening');
            await expect(page.getByTestId(`${DASH}-tiles-base`)).toBeVisible();
            await expect(page.getByTestId(`${DASH}-tiles-base-amount`)).toBeVisible();
            await expect(page.getByTestId(`${DASH}-tiles-base-bar`), 'the bar draws the share the backend sent').toHaveAttribute('data-share', String(first.answer.base_share_of_portfolio ?? ''));
            await expect(page.getByTestId(`${DASH}-results`)).toHaveAttribute('data-dimension', 'sector');
            await expect(page.getByTestId(`${DASH}-results`)).toHaveAttribute('data-view', 'now');
        } finally {
            await cleanUp(page, [keys.dashboard]);
        }
    });

    test('«Analyze →» on the Overview’s Allocation card opens the Allocation tab', async ({page}) => {
        test.setTimeout(120_000);
        const calls = recordAllocations(page);
        await login(page, TEST_USER);
        const keys = await userStorageKeys(page);
        await forgetStored(page, [keys.dashboard]);
        try {
            await navigateTo(page, '/dashboard');
            await waitForSettled(dashboard(page), PAGE_TIMEOUT);
            await expect(page.getByTestId('dashboard-overview-tab'), 'the Dashboard opens on its Overview').toBeVisible({timeout: PAGE_TIMEOUT});
            expect(calls.length, 'the Overview asks nothing of the allocation endpoint').toBe(0);

            await page.getByTestId('allocation-analyze').click();
            await tabReady(page, DASH);
            await expect(page, 'the tab is in the address, as a click on the tab bar leaves it').toHaveURL(/[?&]tab=allocazione\b/);
            await answeredAfter(calls, 0, isFirstOpening, 'the tab never asked the first-opening question after the link');
        } finally {
            await cleanUp(page, [keys.dashboard]);
        }
    });

    test('a class switched off narrows the question, is remembered, survives a reload, and «Rimuovi filtri» takes it away', async ({page}) => {
        test.setTimeout(120_000);
        const calls = recordAllocations(page);
        await login(page, TEST_USER);
        const keys = await userStorageKeys(page);
        const readings = [await ownedBrokerIds(page)];
        requireOwned(readings[0]);
        await forgetStored(page, [keys.dashboard]);
        try {
            const tab = await openDashboardTab(page);
            const first = await answeredAfter(calls, 0, isFirstOpening, 'the tab never asked the first-opening question');
            const held = first.answer.classes.filter((row) => parseFloat(row.amount) > 0).sort((left, right) => parseFloat(right.amount) - parseFloat(left.amount));
            const dropped = held[0]?.asset_class;
            if (first.answer.classes.length < 2 || dropped === undefined) {
                throw new Error(`The Dashboard answer lists ${first.answer.classes.length} class(es) (${first.answer.classes.map((row) => `${row.asset_class} ${row.amount}`).join(', ')}): a class filter needs two, one with an amount. Check backend/test_scripts/test_db/populate_mock_data.py.`);
            }
            const kept = first.answer.classes.map((row) => row.asset_class).filter((assetClass) => assetClass !== dropped);
            const baseAmount = page.getByTestId(`${DASH}-tiles-base-amount`);
            const baseBefore = (await baseAmount.innerText()).trim();

            // Turn the largest class off.
            await openFilters(page, DASH);
            const since = calls.length;
            await pressClassSwitch(page, DASH, dropped, 'on');
            const narrowed = await answeredAfter(calls, since, (body) => sameSet(body.classes, kept), `turning ${dropped} off never asked the question with the other classes (${kept.join(', ')})`);
            expect(narrowed.body.dimension, 'the filter keeps the dimension').toBe('sector');
            expect(isOwnedScope(narrowed.body, readings), 'the filtered question left the owned scope').toBe(true);
            expect(parseFloat(narrowed.answer.base), 'the base did not shrink with the class taken out').toBeLessThan(parseFloat(first.answer.base));
            expect(
                narrowed.answer.outside.by_class.map((row) => row.asset_class),
                'the class taken out is what the filter leaves out',
            ).toContain(dropped);
            expectNavIdentity(narrowed.answer, `without ${dropped}`);
            await waitForSettled(tab, PAGE_TIMEOUT);
            await expect(baseAmount, 'the base tile still shows the unfiltered base').not.toHaveText(baseBefore);
            await expect(page.getByTestId(`${DASH}-filters-class-${dropped}`)).toHaveAttribute('data-on', 'false');
            await expect(page.getByTestId(`${DASH}-filters-class-${dropped}-switch`)).toHaveAttribute('aria-checked', 'false');
            await closeFilters(page, DASH);
            if (!(await isWide(page))) {
                // Narrow: the choices are chips. One per class kept, none for the class taken out.
                const chip = (assetClass: string) => page.locator(`[data-testid="${DASH}-chips-chip"][data-kind="class"][data-value=${cssString(assetClass)}]`);
                for (const assetClass of kept) await expect(chip(assetClass), `no chip for the class kept: ${assetClass}`).toHaveCount(1);
                await expect(chip(dropped), 'a chip for the class taken out').toHaveCount(0);
            }

            // Remembered under the Dashboard's own key.
            await expect.poll(async () => sorted((await readStored(page, keys.dashboard))?.classes ?? []), {message: 'the class list was not stored under the Dashboard key', timeout: PAGE_TIMEOUT}).toEqual(sorted(kept));

            // A reload: the tab's first question already carries the filter.
            const beforeReload = calls.length;
            await navigateTo(page, '/dashboard?tab=allocazione');
            await expect.poll(() => calls.length, {message: 'the reopened tab asked nothing', timeout: PAGE_TIMEOUT}).toBeGreaterThan(beforeReload);
            const reopened = calls[beforeReload];
            if (!reopened) throw new Error('the reopened tab asked nothing');
            expect(sameSet(reopened.body.classes, kept), `the first question after the reload is not the remembered one (classes: ${JSON.stringify(reopened.body.classes)}; expected: ${kept.join(', ')})`).toBe(true);
            await tabReady(page, DASH);
            await openFilters(page, DASH);
            await expect(page.getByTestId(`${DASH}-filters-class-${dropped}`)).toHaveAttribute('data-on', 'false');

            // «Rimuovi filtri»: the first-opening body again, and the memory emptied. The reload emptied the session's answers, and
            // this document opened on the filtered question: the whole portfolio is a new one for it.
            const sinceClear = calls.length;
            await page.getByTestId(`${DASH}-filters-clear`).click();
            await answeredAfter(calls, sinceClear, isFirstOpening, '«Rimuovi filtri» never asked the first-opening question again');
            await expect.poll(() => readStored(page, keys.dashboard), {message: 'the cleared filters were not stored as the first opening', timeout: PAGE_TIMEOUT}).toEqual({classes: null, types: [], excludeBuckets: [], excludeAssetIds: []});
            await expect(page.getByTestId(`${DASH}-filters-clear`), 'the link goes away with the last filter').toHaveCount(0);
            await expect(page.getByTestId(`${DASH}-filters-class-${dropped}`)).toHaveAttribute('data-on', 'true');
        } finally {
            await cleanUp(page, [keys.dashboard]);
        }
    });

    test('excluding a bucket the dimension has: the question carries it, the excluded box lists it, and switching it back restores the base without asking again', async ({page}) => {
        test.setTimeout(150_000);
        const calls = recordAllocations(page);
        await holdOffLivePrices(page);
        await login(page, TEST_USER);
        const keys = await userStorageKeys(page);
        requireOwned(await ownedBrokerIds(page));
        await forgetStored(page, [keys.dashboard]);
        try {
            const tab = await openDashboardTab(page);
            await answeredAfter(calls, 0, isFirstOpening, 'the tab never asked the first-opening question');

            // A dimension with a bucket the user can exclude AND a slice for it: read from the answer, switching the dimension until one has it.
            let dimension: 'sector' | 'geography' | 'type' | null = null;
            let bucket = '';
            let unfiltered: AllocationAnswer | null = null;
            for (const candidate of ['sector', 'geography', 'type'] as const) {
                const since = calls.length;
                if (candidate !== 'sector') await chooseDimension(page, DASH, candidate);
                const answered = candidate === 'sector' ? await answeredAfter(calls, 0, isFirstOpening, 'no sector answer') : await answeredAfter(calls, since, (body) => body.dimension === candidate, `no ${candidate} answer`);
                const slice = answered.answer.slices.find((row) => answered.answer.applicable_buckets.includes(row.key) && parseFloat(row.amount) !== 0);
                if (slice) {
                    dimension = candidate;
                    bucket = slice.key;
                    unfiltered = answered.answer;
                    break;
                }
            }
            if (dimension === null || unfiltered === null) {
                throw new Error('No dimension (sector, geography, type) has a slice in an excludable bucket (Unknown, Other): the exclusion needs one. Check backend/test_scripts/test_db/populate_mock_data.py (an asset with no sector or country profile).');
            }
            await expect(page.getByTestId(`${DASH}-results`)).toHaveAttribute('data-dimension', dimension);
            await waitForSettled(tab, PAGE_TIMEOUT);
            const bucketRow = page.locator(`[data-testid="${DASH}-tiles-excluded-bucket"][data-key=${cssString(bucket)}]`);
            await expect(bucketRow, 'precondition: the bucket is not excluded yet').toHaveCount(0);

            // Exclude it.
            await openFilters(page, DASH);
            const toggle = page.getByTestId(`${DASH}-filters-bucket-${bucket}-switch`);
            await expect(toggle, `precondition: ${bucket} is in the base: its switch is on (86, D-14)`).toHaveAttribute('aria-checked', 'true');
            const since = calls.length;
            await toggle.click();
            const excluded = await answeredAfter(calls, since, (body) => body.dimension === dimension && sameSet(body.exclude_buckets, [bucket]), `excluding ${bucket} never asked with exclude_buckets`);
            expect(excluded.body.classes, 'an exclusion is no class filter').toBeUndefined();
            expect(
                excluded.answer.excluded.by_bucket.map((row) => row.key),
                'the answer does not list the excluded bucket',
            ).toContain(bucket);
            expect(
                excluded.answer.slices.map((row) => row.key),
                'the excluded bucket is still a slice of the base',
            ).not.toContain(bucket);
            expectNavIdentity(excluded.answer, `without ${bucket}`);
            await waitForSettled(tab, PAGE_TIMEOUT);
            // The excluded box: a row for the bucket in the DOM on every layout, drawn from `md` up (below it the boxes are one line).
            await expect(bucketRow).toHaveCount(1);
            await expect(toggle).toHaveAttribute('aria-checked', 'false');
            if (await hasSideBoxes(page)) await expect(bucketRow).toBeVisible();
            await expect(tableRow(page, DASH, `excluded:bucket:${bucket}`)).toBeVisible();
            await expect(tableRow(page, DASH, `slice:${bucket}`), 'the excluded bucket is still a slice of the table').toHaveCount(0);
            await expect.poll(async () => (await readStored(page, keys.dashboard))?.excludeBuckets ?? [], {message: 'the exclusion was not stored', timeout: PAGE_TIMEOUT}).toEqual([bucket]);

            // Back in: the question of a moment ago, drawn from the answer the session holds.
            const sinceBack = calls.length;
            await toggle.click();
            await expect(toggle).toHaveAttribute('aria-checked', 'true');
            await expect(bucketRow, 'the bucket is still excluded').toHaveCount(0);
            await expect(tableRow(page, DASH, `excluded:bucket:${bucket}`)).toHaveCount(0);
            await expect(tableRow(page, DASH, `slice:${bucket}`), 'the bucket is not back among the slices').toBeVisible();
            await expectBaseOf(page, unfiltered, `${bucket} back in`);
            await expect.poll(async () => (await readStored(page, keys.dashboard))?.excludeBuckets, {message: 'the exclusion was not forgotten', timeout: PAGE_TIMEOUT}).toEqual([]);
            await expectNothingAsked(tab, calls, sinceBack, `switching ${bucket} back`);
        } finally {
            await cleanUp(page, [keys.dashboard]);
        }
    });

    test('each dimension asks its question and the table follows; a slice opens its assets and closes them; History asks with include_history; a question already answered is not asked again', async ({page}) => {
        test.setTimeout(180_000);
        const calls = recordAllocations(page);
        await holdOffLivePrices(page);
        await login(page, TEST_USER);
        const keys = await userStorageKeys(page);
        requireOwned(await ownedBrokerIds(page));
        await forgetStored(page, [keys.dashboard]);
        try {
            const tab = await openDashboardTab(page);
            const sector = await answeredAfter(calls, 0, isFirstOpening, 'the tab never asked the first-opening question');
            const results = page.getByTestId(`${DASH}-results`);

            // A slice that really lists assets (the cash and the asset dimension list none): open, its assets under it, closed.
            const openable = sector.answer.slices.find((slice) => slice.key !== 'Liquidity' && slice.assets.length > 0);
            if (!openable) throw new Error('The sector answer has no slice that lists assets: the slice detail needs one. Check backend/test_scripts/test_db/populate_mock_data.py.');
            const sliceRow = tableRow(page, DASH, `slice:${openable.key}`);
            await expect(sliceRow).toBeVisible({timeout: PAGE_TIMEOUT});
            await sliceRow.click();
            for (const asset of openable.assets) await expect(tableRow(page, DASH, `detail:${openable.key}:${asset.asset_id}`), `the slice ${openable.key} does not show asset ${asset.asset_id} under it`).toBeVisible();
            await sliceRow.click();
            for (const asset of openable.assets) await expect(tableRow(page, DASH, `detail:${openable.key}:${asset.asset_id}`)).toHaveCount(0);

            // Area (geography): asks with the dimension, the map and its caption, the slices in the table.
            const sinceGeography = calls.length;
            await chooseDimension(page, DASH, 'geography');
            const geography = await answeredAfter(calls, sinceGeography, (body) => body.dimension === 'geography' && !('include_history' in body), 'choosing Area never asked with dimension geography');
            await expect(results).toHaveAttribute('data-dimension', 'geography');
            await expect(page.getByTestId(`${DASH}-results-table`)).toHaveAttribute('data-dimension', 'geography');
            await expect(page.getByTestId(`${DASH}-results-chart`)).toBeVisible();
            await expect(page.getByTestId(`${DASH}-results-map-caption`)).toBeVisible();
            for (const slice of geography.answer.slices) await expect(tableRow(page, DASH, `slice:${slice.key}`), `the geography slice ${slice.key} is not in the table`).toBeVisible();

            // Asset: the pie with the base in its middle, one slice row per asset.
            const sinceAsset = calls.length;
            await chooseDimension(page, DASH, 'asset');
            const asset = await answeredAfter(calls, sinceAsset, (body) => body.dimension === 'asset' && !('include_history' in body), 'choosing Asset never asked with dimension asset');
            await expect(results).toHaveAttribute('data-dimension', 'asset');
            await expect(page.getByTestId(`${DASH}-results-center`)).toBeVisible();
            for (const slice of asset.answer.slices) await expect(tableRow(page, DASH, `slice:${slice.key}`), `the asset slice ${slice.key} is not in the table`).toBeVisible();
            await waitForSettled(tab, PAGE_TIMEOUT);

            // History: the same dimension asked with include_history, the history container (or its empty state) in place of the chart.
            const sinceHistory = calls.length;
            await page.getByTestId(`${DASH}-results-view-history`).click();
            const history = await answeredAfter(calls, sinceHistory, (body) => body.dimension === 'asset' && body.include_history === true, 'History never asked with include_history');
            expect(history.answer.history, 'the history answer carries no history').not.toBeNull();
            await expect(results).toHaveAttribute('data-view', 'history');
            await expect(page.getByTestId(`${DASH}-results-history`)).toBeVisible();
            await waitForSettled(tab, PAGE_TIMEOUT);

            // And back to «Now»: its question was answered a moment ago.
            const sinceNow = calls.length;
            await page.getByTestId(`${DASH}-results-view-now`).click();
            await expect(results).toHaveAttribute('data-view', 'now');
            await expect(page.getByTestId(`${DASH}-results-history`)).toBeHidden();
            await expect(page.getByTestId(`${DASH}-results-chart`)).toBeVisible();
            for (const slice of asset.answer.slices) await expect(tableRow(page, DASH, `slice:${slice.key}`)).toBeVisible();
            await expectNothingAsked(tab, calls, sinceNow, 'back to Now');

            // So is a dimension already seen: Area again, drawn from its answer.
            const sinceAgain = calls.length;
            await chooseDimension(page, DASH, 'geography');
            await expect(results).toHaveAttribute('data-dimension', 'geography');
            await expect(page.getByTestId(`${DASH}-results-table`)).toHaveAttribute('data-dimension', 'geography');
            for (const slice of geography.answer.slices) await expect(tableRow(page, DASH, `slice:${slice.key}`), `the geography slice ${slice.key} is not back in the table`).toBeVisible();
            await expectBaseOf(page, geography.answer, 'Area again');
            await expectNothingAsked(tab, calls, sinceAgain, 'Area again');
        } finally {
            await cleanUp(page, [keys.dashboard]);
        }
    });

    test('a class kept in part asks for its type beside the other classes, is mixed and remembered, and one click on it turns all of it on', async ({page}) => {
        test.setTimeout(150_000);
        const calls = recordAllocations(page);
        await holdOffLivePrices(page);
        await login(page, TEST_USER);
        const keys = await userStorageKeys(page);
        await forgetStored(page, [keys.dashboard]);
        // The mock portfolio may hold one type per class: the largest class of the answer also lists a second type, which the backend does not know.
        let added: {assetClass: string; type: string} | null = null;
        await page.route(`**${ALLOCATION_PATH}`, async (route) => {
            const response = await route.fetch();
            const answer = (await response.json()) as AllocationAnswer;
            const item = answer.classes.find((row) => row.types.length > 0);
            if (item) {
                added = {assetClass: item.asset_class, type: item.types[0].asset_type};
                item.types.push({asset_type: 'ETF_TEST', amount: '0.00'});
            }
            await route.fulfill({response, json: answer});
        });
        try {
            const tab = await openDashboardTab(page);
            const first = await answeredAfter(calls, 0, isFirstOpening, 'the tab never asked the first-opening question');
            await expect.poll(() => added, {message: 'no class of the answer lists a type'}).not.toBeNull();
            const {assetClass, type} = added!;
            await openFilters(page, DASH);
            const row = page.getByTestId(`${DASH}-filters-class-${assetClass}`);
            await expect(row).toHaveAttribute('data-state', 'on');
            await page.getByTestId(`${DASH}-filters-class-${assetClass}-toggle`).click();
            await expect(page.getByTestId(`${DASH}-filters-type-${type}`)).toBeVisible();

            const since = calls.length;
            await page.getByTestId(`${DASH}-filters-type-ETF_TEST-switch`).click();
            const others = first.answer.classes.map((item) => item.asset_class).filter((item) => item !== assetClass);
            const part = await answeredAfter(calls, since, (body) => sameSet(body.classes, others) && sameSet(body.types, [type]), 'a type switched off never asked for the others on their own');
            expectNavIdentity(part.answer, 'a class in part');
            await waitForSettled(tab, PAGE_TIMEOUT);
            await expect(row).toHaveAttribute('data-state', 'mixed');
            await expect(page.getByTestId(`${DASH}-filters-class-${assetClass}-switch`)).toHaveAttribute('aria-checked', 'mixed');
            await expect(page.getByTestId(`${DASH}-filters-classes-all`)).toHaveAttribute('aria-checked', 'mixed');
            await expect.poll(async () => (await readStored(page, keys.dashboard))?.types ?? [], {timeout: PAGE_TIMEOUT}).toEqual([type]);

            // Everything again: the first-opening question, which the session has answered.
            const sinceAll = calls.length;
            await page.getByTestId(`${DASH}-filters-class-${assetClass}-switch`).click();
            await expect(row).toHaveAttribute('data-state', 'on');
            await expect(page.getByTestId(`${DASH}-filters-classes-all`)).toHaveAttribute('aria-checked', 'true');
            await expect.poll(() => readStored(page, keys.dashboard), {message: 'the class switch from mixed did not turn everything on', timeout: PAGE_TIMEOUT}).toEqual({classes: null, types: [], excludeBuckets: [], excludeAssetIds: []});
            await expectBaseOf(page, first.answer, 'everything again');
            await expectNothingAsked(tab, calls, sinceAll, 'the class switch from mixed');
        } finally {
            await cleanUp(page, [keys.dashboard]);
        }
    });

    test('from Type to Asset and Sector the pie keeps nothing of the rings; the switches of the filters share one width and one right edge', async ({page}) => {
        test.setTimeout(120_000);
        const calls = recordAllocations(page);
        await holdOffLivePrices(page);
        await login(page, TEST_USER);
        const keys = await userStorageKeys(page);
        await forgetStored(page, [keys.dashboard]);
        try {
            // The mock portfolio holds no subtype, and Type draws its outer ring only for one: the largest typed slice becomes one.
            await page.route(`**${ALLOCATION_PATH}`, async (route) => {
                if ((route.request().postDataJSON() as AllocationBody).dimension !== 'type') return route.fallback();
                const response = await route.fetch();
                const answer = (await response.json()) as AllocationAnswer;
                const slice = answer.slices.find(({key}) => key !== 'Liquidity' && key !== 'Unknown');
                if (slice) slice.key = 'ETF_STOCK';
                await route.fulfill({response, json: answer});
            });
            const tab = await openDashboardTab(page);
            await answeredAfter(calls, 0, isFirstOpening, 'the tab never asked the first-opening question');
            /** What ECharts itself holds: the option on screen, whatever was merged into it. */
            const drawn = () =>
                page.getByTestId(`${DASH}-results-chart`).evaluate((root) => {
                    const host = [...root.querySelectorAll('div')].find((el) => '__lfChart' in el) as (HTMLElement & {__lfChart: {getOption: () => {series: Array<{id?: string; center: unknown}>; legend: Array<{show: boolean}>}}}) | undefined;
                    const option = host?.__lfChart.getOption();
                    return option ? {ids: option.series.map((series) => series.id ?? ''), legend: option.legend[0]?.show ?? false} : null;
                });
            /** A dimension not seen yet: asked, answered, drawn. */
            const go = async (dimension: 'type' | 'asset') => {
                const since = calls.length;
                await chooseDimension(page, DASH, dimension);
                await answeredAfter(calls, since, (body) => body.dimension === dimension, `choosing ${dimension} never asked for it`);
                await expect(page.getByTestId(`${DASH}-results`)).toHaveAttribute('data-dimension', dimension);
                await waitForSettled(tab, PAGE_TIMEOUT);
            };

            await go('type');
            await expect.poll(async () => (await drawn())?.ids ?? [], {message: 'premise: with a subtype, Type draws two rings'}).toEqual(['alloc-base', 'alloc-outer']);
            await go('asset');
            await expect.poll(async () => ((await drawn())?.ids ?? ['none']).filter((id) => id.startsWith('alloc-')).length).toBe(0);
            await expect.poll(async () => (await drawn())?.ids.length).toBe(1);
            // Sector again: the opening's answer, from the session's cache.
            const sinceSector = calls.length;
            await chooseDimension(page, DASH, 'sector');
            await expect(page.getByTestId(`${DASH}-results`)).toHaveAttribute('data-dimension', 'sector');
            await expect.poll(async () => (await drawn())?.legend, {message: 'the legend the asset pie hides is back'}).toBe(true);
            await expect.poll(async () => (await drawn())?.ids.length).toBe(1);
            await expectNothingAsked(tab, calls, sinceSector, 'Sector again');

            const button = page.getByTestId(`${DASH}-filters-button`);
            if (await button.count()) await button.click();
            await page.getByTestId(`${DASH}-filters-assets-toggle`).click();
            const switches = page.getByTestId(`${DASH}-filters`).locator('[data-testid$="-switch"], [data-testid$="-all"]');
            await expect(switches.first()).toBeVisible();
            const boxes = await switches.evaluateAll((nodes) => nodes.map((node) => node.getBoundingClientRect()).map(({width, right}) => ({width, right: Math.round(right)})));
            expect(
                boxes.map(({width}) => width),
                'a switch beside a long name shrinks',
            ).toEqual(boxes.map(() => 44));
            const classEdges = await page
                .getByTestId(`${DASH}-filters-classes`)
                .getByRole('switch')
                .evaluateAll((nodes) => nodes.map((node) => Math.round(node.getBoundingClientRect().right)));
            expect(new Set(classEdges).size).toBe(1);
        } finally {
            await cleanUp(page, [keys.dashboard]);
        }
    });

    test('the broker page asks for its own broker, whole, and keeps its filters apart from the Dashboard’s', async ({page}) => {
        test.setTimeout(150_000);
        const calls = recordAllocations(page);
        await login(page, TEST_USER);
        const keys = await userStorageKeys(page);
        const owned = await ownedBrokerIds(page);
        requireOwned(owned);
        const brokerId = await ownedBrokerWithTwoClasses(page, owned);
        const brokerKey = keys.broker(brokerId);
        await forgetStored(page, [keys.dashboard, brokerKey]);
        try {
            await navigateTo(page, `/brokers/${brokerId}?tab=allocazione`);
            await expect(page.getByTestId('broker-detail-page')).toBeVisible({timeout: PAGE_TIMEOUT});
            const tab = await tabReady(page, BROKER);
            const first = await answeredAfter(calls, 0, (body) => isFirstOpening(body) && sameSet(body.broker_ids?.map(String), [String(brokerId)]), `the broker page never asked the first-opening question for broker ${brokerId}`);
            expect(first.body.apply_ownership_share, 'a broker page counts its broker whole').toBe(false);
            expectNavIdentity(first.answer, `broker ${brokerId}`);

            // Turn a class off here.
            const held = first.answer.classes.filter((row) => parseFloat(row.amount) > 0).sort((left, right) => parseFloat(right.amount) - parseFloat(left.amount));
            const dropped = held[0]?.asset_class;
            if (dropped === undefined || first.answer.classes.length < 2) throw new Error(`Broker ${brokerId} answered ${first.answer.classes.length} class(es): a class filter needs two. Check backend/test_scripts/test_db/populate_mock_data.py.`);
            const kept = first.answer.classes.map((row) => row.asset_class).filter((assetClass) => assetClass !== dropped);
            await openFilters(page, BROKER);
            const since = calls.length;
            await pressClassSwitch(page, BROKER, dropped, 'on');
            const narrowed = await answeredAfter(calls, since, (body) => sameSet(body.classes, kept), `turning ${dropped} off never asked with the other classes`);
            expect(sameSet(narrowed.body.broker_ids?.map(String), [String(brokerId)]), 'the filtered question left the broker').toBe(true);
            expect(narrowed.body.apply_ownership_share).toBe(false);
            await waitForSettled(tab, PAGE_TIMEOUT);

            // Its own key; the Dashboard's untouched.
            await expect.poll(async () => sorted((await readStored(page, brokerKey))?.classes ?? []), {message: `the class list was not stored under the broker's key`, timeout: PAGE_TIMEOUT}).toEqual(sorted(kept));
            expect(await readStored(page, keys.dashboard), 'the broker’s filter was written under the Dashboard’s key').toBeNull();

            // Back on the Dashboard, in the same test: its first question has no filter.
            const beforeDashboard = calls.length;
            await navigateTo(page, '/dashboard?tab=allocazione');
            await expect.poll(() => calls.length, {message: 'the Dashboard tab asked nothing', timeout: PAGE_TIMEOUT}).toBeGreaterThan(beforeDashboard);
            const dashboardFirst = calls[beforeDashboard];
            if (!dashboardFirst) throw new Error('the Dashboard tab asked nothing');
            expect(
                FILTER_KEYS.filter((key) => key in dashboardFirst.body),
                'the Dashboard opened with the broker page’s filter',
            ).toEqual([]);
            expect(dashboardFirst.body.apply_ownership_share, 'the Dashboard counts the owner’s share').toBeUndefined();
            await tabReady(page, DASH);
            await expect(page.getByTestId(`${DASH}-filters-clear`), 'the Dashboard shows a filter it never had').toHaveCount(0);
        } finally {
            await cleanUp(page, [keys.dashboard, brokerKey]);
        }
    });

    test('privacy masks the base amount, and unmasks it, while the percentage stays readable', async ({page}) => {
        test.setTimeout(120_000);
        const calls = recordAllocations(page);
        await login(page, TEST_USER);
        const keys = await userStorageKeys(page);
        requireOwned(await ownedBrokerIds(page));
        await forgetStored(page, [keys.dashboard, PRIVACY_STORAGE_KEY]);
        let flipped = false;
        try {
            await openDashboardTab(page);
            const first = await answeredAfter(calls, 0, isFirstOpening, 'the tab never asked the first-opening question');
            if (first.answer.base_share_of_portfolio === null) throw new Error('The Dashboard answer has no base share (net worth at or below zero): the percentage cannot be compared. Check backend/test_scripts/test_db/populate_mock_data.py.');
            const amount = page.getByTestId(`${DASH}-tiles-base-amount`);
            const share = page.getByTestId(`${DASH}-tiles-base-share`);
            /** The share box reads «42.5 % of the portfolio (€ 1,000)»: the percentage and its words come before the amount, which is the part privacy masks. */
            const shareLead = async () => ((await share.innerText()).split('(')[0] ?? '').trim();

            const amountOpen = (await amount.innerText()).trim();
            expect(amountOpen, 'precondition: the base amount shows digits with privacy off').toMatch(/\d/);
            expect(amountOpen).not.toContain(PRIVACY_PLACEHOLDER);
            const leadOpen = await shareLead();
            expect(leadOpen, 'precondition: the base share shows a percentage').toMatch(/%/);
            expect(leadOpen).toMatch(/\d/);

            await flipPrivacy(page, true);
            flipped = true;
            await expect(amount, 'the base amount is not masked').toContainText(PRIVACY_PLACEHOLDER);
            await expect(amount, 'the masked base amount still shows digits').not.toHaveText(/\d/);
            await expect(share, 'the amount inside the share box is not masked').toContainText(PRIVACY_PLACEHOLDER);
            await expect.poll(shareLead, {message: 'the percentage changed with privacy: it is not an amount', timeout: PAGE_TIMEOUT}).toBe(leadOpen);

            await flipPrivacy(page, false);
            flipped = false;
            await expect(amount).not.toContainText(PRIVACY_PLACEHOLDER);
            // Read as the user sees it (`innerText`: the flag and the code after an amount are hidden by CSS, not removed), as `amountOpen` was.
            await expect.poll(async () => (await amount.innerText()).trim(), {message: 'the base amount did not come back as it was', timeout: PAGE_TIMEOUT}).toBe(amountOpen);
            await expect.poll(shareLead).toBe(leadOpen);
        } finally {
            if (flipped) await flipPrivacy(page, false).catch(() => undefined);
            await cleanUp(page, [keys.dashboard, PRIVACY_STORAGE_KEY]);
        }
    });

    test('the Class × dimension matrix follows the answer, a click on a cell keeps its class alone and a second click gives every class back, it follows the dimension and is gone in Type and Asset', async ({page}) => {
        test.setTimeout(240_000);
        const calls = recordAllocations(page);
        await holdOffLivePrices(page);
        await login(page, TEST_USER);
        const keys = await userStorageKeys(page);
        requireOwned(await ownedBrokerIds(page));
        await forgetStored(page, [keys.dashboard]);
        try {
            const tab = await openDashboardTab(page);
            const results = page.getByTestId(`${DASH}-results`);
            const first = await answeredAfter(calls, 0, isFirstOpening, 'the tab never asked the first-opening question');
            const sectorMatrix = requireMatrix(first.answer, 'sector');
            const everyClass: MatrixSelection = {classes: null, excluded: []};

            // 1. The matrix is the answer's: sector, every cell's share, a dot where the backend lists nothing, and the net worth adds up.
            expectMatrixIdentity(first.answer, sectorMatrix, 'sector');
            await expectMatrixDrawn(page, first.answer, sectorMatrix, everyClass, 'first opening (sector)');
            // 2a. At the first opening every cell is framed (`matrixMismatches` read `data-selected` = true on all of them), with a cell present to say so.
            await expect(page.getByTestId(matrixCellId(sectorMatrix.rows[0] ?? '', sectorMatrix.columns[0] ?? ''))).toHaveAttribute('data-selected', 'true');

            // 2b. A cell of a class the answer holds, with an amount: its class alone, the numbers of the matrix untouched, the choice remembered.
            if (sectorMatrix.rows.length < 2) {
                throw new Error(`The sector matrix has ${sectorMatrix.rows.length} class(es) (${sectorMatrix.rows.join(', ')}): a click on a class needs a second one to see it turned off. Check backend/test_scripts/test_db/populate_mock_data.py.`);
            }
            let target: {assetClass: string; key: string} | null = null;
            for (const assetClass of sectorMatrix.rows) {
                const held = sectorMatrix.cells.filter((cell) => cell.asset_class === assetClass && parseFloat(cell.amount) !== 0).sort((left, right) => Math.abs(parseFloat(right.amount)) - Math.abs(parseFloat(left.amount)));
                if (held[0]) {
                    target = {assetClass, key: held[0].key};
                    break;
                }
            }
            if (!target) throw new Error('No class of the sector matrix has a cell with an amount. Check backend/test_scripts/test_db/populate_mock_data.py.');
            const focused = target.assetClass;
            const other = sectorMatrix.rows.find((assetClass) => assetClass !== focused);
            const otherKey = sectorMatrix.columns[0];
            if (other === undefined || otherKey === undefined) throw new Error('The sector matrix has no second class to compare with.');
            const sample = page.getByTestId(matrixCellId(focused, target.key));
            const shareBefore = await sample.getAttribute('data-share');
            expect(shareBefore, 'the sample cell carries the backend share').not.toBe('');

            const since = calls.length;
            await sample.click();
            const kept = await answeredAfter(calls, since, (body) => body.dimension === 'sector' && sameSet(body.classes, [focused]), `a click on a cell of ${focused} never asked with classes: [${focused}]`);
            expect(kept.body.exclude_buckets, 'a click on a cell is no exclusion').toBeUndefined();
            await waitForSettled(tab, PAGE_TIMEOUT);
            const keptMatrix = requireMatrix(kept.answer, 'sector, one class kept');
            await expectMatrixDrawn(page, kept.answer, keptMatrix, {classes: [focused], excluded: []}, `only ${focused} kept`);
            await expect(page.getByTestId(matrixCellId(focused, target.key)), 'the clicked class is not framed').toHaveAttribute('data-selected', 'true');
            await expect(page.getByTestId(matrixCellId(other, otherKey)), 'another class is still framed').toHaveAttribute('data-selected', 'false');
            await expect(sample, 'the matrix moved with the filter: it counts the whole portfolio').toHaveAttribute('data-share', shareBefore ?? '');
            await expect.poll(async () => (await readStored(page, keys.dashboard))?.classes ?? null, {message: 'the class was not stored under the Dashboard key', timeout: PAGE_TIMEOUT}).toEqual([focused]);

            // The same cell again: no class filter, every class framed. It is the opening's question: nothing is asked.
            const sinceBack = calls.length;
            await sample.click();
            await expectBaseOf(page, first.answer, 'every class back');
            await expectMatrixDrawn(page, first.answer, sectorMatrix, everyClass, 'every class back');
            await expect(page.getByTestId(matrixCellId(other, otherKey)), 'the other class is not framed again').toHaveAttribute('data-selected', 'true');
            await expect.poll(async () => readStored(page, keys.dashboard), {message: 'the class filter was not forgotten, or the second click excluded something', timeout: PAGE_TIMEOUT}).toEqual({classes: null, types: [], excludeBuckets: [], excludeAssetIds: []});
            await expectNothingAsked(tab, calls, sinceBack, 'the second click on the same cell');

            // 4 (as the dimensions come). A column that is an excludable bucket the matrix has: its header excludes it, the frame leaves its cells, a second click restores it.
            const tryExclusion = async (dimension: string, answer: AllocationAnswer, matrix: AllocationMatrixAnswer): Promise<boolean> => {
                const bucket = answer.applicable_buckets.find((candidate) => matrix.columns.includes(candidate));
                if (bucket === undefined) return false;
                const header = page.getByTestId(`${MATRIX}-col-${bucket}`);
                await expect(header, `precondition: the ${bucket} column is not excluded`).toHaveAttribute('data-excluded', 'false');
                const sinceExclude = calls.length;
                await header.click();
                const excluded = await answeredAfter(calls, sinceExclude, (body) => body.dimension === dimension && sameSet(body.exclude_buckets, [bucket]), `a click on the ${bucket} column never asked with exclude_buckets`);
                expect(excluded.body.classes, 'excluding a column is no class filter').toBeUndefined();
                await expect(header).toHaveAttribute('data-excluded', 'true');
                await waitForSettled(tab, PAGE_TIMEOUT);
                await expectMatrixDrawn(page, excluded.answer, requireMatrix(excluded.answer, `${dimension}, ${bucket} excluded`), {classes: null, excluded: [bucket]}, `${bucket} excluded`);
                // A second click: the question of before the exclusion, whose answer the session holds.
                const sinceRestore = calls.length;
                await header.click();
                await expect(header).toHaveAttribute('data-excluded', 'false');
                await expectBaseOf(page, answer, `${bucket} back in`);
                await expectMatrixDrawn(page, answer, matrix, everyClass, `${bucket} back in`);
                await expect.poll(async () => (await readStored(page, keys.dashboard))?.excludeBuckets, {message: `a second click on the ${bucket} column did not forget the exclusion`, timeout: PAGE_TIMEOUT}).toEqual([]);
                await expectNothingAsked(tab, calls, sinceRestore, `a second click on the ${bucket} column`);
                return true;
            };
            let exclusionDone = await tryExclusion('sector', first.answer, sectorMatrix);

            // 3. Area: the matrix is in the dimension of the answer on screen, with its columns; in Type and Asset it is gone (86, D-15).
            for (const dimension of ['geography'] as const) {
                const sinceDimension = calls.length;
                await chooseDimension(page, DASH, dimension);
                const answered = await answeredAfter(calls, sinceDimension, (body) => body.dimension === dimension && !('include_history' in body), `choosing ${dimension} never asked with that dimension`);
                expect(answered.body.classes, `the ${dimension} question kept a class filter the test turned off`).toBeUndefined();
                await expect(results).toHaveAttribute('data-dimension', dimension, {timeout: PAGE_TIMEOUT});
                await waitForSettled(tab, PAGE_TIMEOUT);
                const matrix = requireMatrix(answered.answer, dimension);
                expectMatrixIdentity(answered.answer, matrix, dimension);
                await expectMatrixDrawn(page, answered.answer, matrix, everyClass, dimension);
                if (!exclusionDone) exclusionDone = await tryExclusion(dimension, answered.answer, matrix);
            }
            // Part 4 is required, as the bucket case of the Dashboard test above: the data must offer an excludable bucket (Unknown, Other) as a column.
            if (!exclusionDone) throw new Error('No dimension of the Dashboard answer has an excludable bucket (Unknown, Other) among its matrix columns: seed an asset with no sector, country or type in backend/test_scripts/test_db/populate_mock_data.py.');

            for (const dimension of ['type', 'asset'] as const) {
                const sinceDimension = calls.length;
                await chooseDimension(page, DASH, dimension);
                const answered = await answeredAfter(calls, sinceDimension, (body) => body.dimension === dimension && !('include_history' in body), `choosing ${dimension} never asked with that dimension`);
                expect(answered.answer.matrix ?? null, `the ${dimension} answer carries a matrix`).toBeNull();
                await expect(results).toHaveAttribute('data-dimension', dimension, {timeout: PAGE_TIMEOUT});
                await expect(page.getByTestId(`${DASH}-results-center`), `the ${dimension} pie is not drawn yet`).toBeVisible({timeout: PAGE_TIMEOUT});
                await waitForSettled(tab, PAGE_TIMEOUT);
                await expect(page.getByTestId(MATRIX), `the matrix is still on screen in the ${dimension} dimension`).toHaveCount(0);
            }
        } finally {
            await cleanUp(page, [keys.dashboard]);
        }
    });

    test('the allocation card of Positions opens the tab on the Asset dimension; a row of an asset leads to its page (86, C1, C3)', async ({page}) => {
        test.setTimeout(150_000);
        const calls = recordAllocations(page);
        await login(page, TEST_USER);
        const keys = await userStorageKeys(page);
        await forgetStored(page, [keys.dashboard]);
        try {
            await navigateTo(page, '/dashboard?tab=posizioni');
            await expect(page.getByTestId('positions-panel')).toHaveAttribute('data-busy', 'false', {timeout: PAGE_TIMEOUT});
            const badge = page.getByTestId('allocation-analyze');
            await expect(badge, 'the allocation card of Positions has the «Analyze» badge').toBeVisible({timeout: PAGE_TIMEOUT});
            await badge.click();
            const first = await answeredAfter(calls, 0, (body) => body.dimension === 'asset', 'the tab opened from Positions never asked for the Asset dimension');
            await expect(page.getByTestId(`${DASH}-results`)).toHaveAttribute('data-dimension', 'asset', {timeout: PAGE_TIMEOUT});
            await waitForSettled(page.getByTestId(DASH), PAGE_TIMEOUT);

            const slice = first.answer.slices.find((row) => row.asset_id !== null);
            if (!slice) throw new Error('The asset answer has no asset slice. Check backend/test_scripts/test_db/populate_mock_data.py.');
            const row = tableRow(page, DASH, `slice:${slice.key}`);
            await row.click({button: 'right'});
            await page.getByTestId('context-menu-action-view-asset').click();
            await expect(page).toHaveURL(new RegExp(`/assets/${slice.asset_id}(\\?|$)`), {timeout: PAGE_TIMEOUT});
        } finally {
            await cleanUp(page, [keys.dashboard]);
        }
    });

    test('a column made narrower keeps its names readable: a name that no longer fits scrolls (86, C2)', async ({page}, info) => {
        test.skip(info.project.name !== 'desktop', 'the resize handle is dragged with the mouse');
        test.setTimeout(150_000);
        const calls = recordAllocations(page);
        await login(page, TEST_USER);
        const keys = await userStorageKeys(page);
        await forgetStored(page, [keys.dashboard]);
        const tableKeys = () => page.evaluate(() => Object.keys(localStorage).filter((key) => key.includes('dataTable_allocation-table')));
        try {
            await openDashboardTab(page);
            const sector = await answeredAfter(calls, 0, isFirstOpening, 'the tab never asked the first-opening question');
            const openable = sector.answer.slices.find((slice) => slice.key !== 'Liquidity' && slice.assets.length > 0);
            if (!openable) throw new Error('The sector answer has no slice that lists assets. Check backend/test_scripts/test_db/populate_mock_data.py.');
            const sliceRow = tableRow(page, DASH, `slice:${openable.key}`);
            await expect(sliceRow).toBeVisible({timeout: PAGE_TIMEOUT});
            await sliceRow.click();
            await expect(tableRow(page, DASH, `detail:${openable.key}:${openable.assets[0].asset_id}`)).toBeVisible();

            // The name column down to its least width: the handle is the last pixels of its heading.
            const table = page.getByTestId(`${DASH}-results-table`);
            const handle = table.getByTestId('dt-header-label').locator('.resize-handle');
            const box = await handle.boundingBox();
            if (!box) throw new Error('The name column has no resize handle on screen');
            const from = {x: box.x + box.width / 2, y: box.y + box.height / 2};
            await page.mouse.move(from.x, from.y);
            await page.mouse.down();
            await page.mouse.move(from.x - 150, from.y, {steps: 8});
            await page.mouse.move(from.x - 300, from.y, {steps: 8});
            await page.mouse.up();

            // Every name that overflows its cell says so and scrolls; at this width at least one of the mock portfolio does.
            await expect
                .poll(
                    () =>
                        table.evaluate((root) => {
                            const names = [...root.querySelectorAll<HTMLElement>('tr[data-row-id] .overflow-scroll-marquee')];
                            const overflowing = names.filter((name) => name.scrollWidth - name.clientWidth > 1);
                            return `${overflowing.length > 0} clipped, ${overflowing.filter((name) => name.dataset.overflowing !== 'true').length} not scrolling`;
                        }),
                    {timeout: PAGE_TIMEOUT, message: 'at its least width the name column clips a name, and a clipped name scrolls'},
                )
                .toBe('true clipped, 0 not scrolling');
            expect(await tableKeys(), 'the new width is remembered under the one key of the table').not.toEqual([]);
        } finally {
            await page
                .evaluate(() =>
                    Object.keys(localStorage)
                        .filter((key) => key.includes('dataTable_allocation-table'))
                        .forEach((key) => localStorage.removeItem(key)),
                )
                .catch(() => undefined);
            await cleanUp(page, [keys.dashboard]);
        }
    });

    test('«Analyze» sits at the right: beside the dimensions when they leave it room, otherwise in the header before the buttons; on a phone in a row of its own, the title on one line (86, C4 and C4-375)', async ({page}, info) => {
        test.skip(info.project.name !== 'desktop', 'the widths are set here, one project is enough');
        test.setTimeout(120_000);
        await login(page, TEST_USER);
        type Box = {x: number; y: number; width: number; height: number};
        const box = async (testId: string): Promise<Box> => {
            const found = await page.getByTestId(testId).boundingBox();
            if (!found) throw new Error(`${testId} has no box: it is not on screen`);
            return found;
        };
        const middle = (b: Box) => b.y + b.height / 2;
        const across = (y: number, b: Box) => y >= b.y && y <= b.y + b.height;
        /** Where the badge is: in the row of the dimensions at its right end; in the header right before the view buttons
         *  (one gap from them, 8 px: beside the title, as before C4, is 'elsewhere'); or in a row of its own under the header,
         *  its right edge on the guide's and, where there are dimensions, above them. */
        const place = async (): Promise<string> => {
            const badge = await box('allocation-analyze');
            const now = await box('allocation-view-now');
            const gap = now.x - (badge.x + badge.width);
            if (across(middle(badge), now) && gap >= 0 && gap <= 12) return 'header';
            const docs = await box('allocation-docs');
            const dimensions = (await page.getByTestId('allocation-tab-type').count()) > 0;
            if (badge.y >= now.y + now.height - 1 && Math.abs(badge.x + badge.width - (docs.x + docs.width)) <= 1) {
                if (!dimensions) return 'own-row';
                if (badge.y + badge.height <= (await box('allocation-tab-type')).y + 1) return 'own-row';
            }
            if (!dimensions) return 'elsewhere';
            const first = await box('allocation-tab-type');
            const last = await box('allocation-tab-asset');
            const oneLine = Math.abs(first.y - last.y) < 1;
            const rightEnd = badge.x >= last.x + last.width && Math.abs(badge.x + badge.width - (docs.x + docs.width)) <= 1;
            return oneLine && rightEnd && across(middle(badge), first) ? 'row' : 'elsewhere';
        };

        // A wide card (768: about 690 px of content) leaves the dimensions room for the badge, in every language.
        await page.setViewportSize({width: 768, height: 1000});
        await navigateTo(page, '/dashboard');
        await expect(page.getByTestId('allocation-analyze')).toBeVisible({timeout: PAGE_TIMEOUT});
        await expect.poll(place, {message: 'on a wide card «Analyze» is not at the right end of the dimensions', timeout: PAGE_TIMEOUT}).toBe('row');

        /** The lines the card's title takes. */
        const titleLines = async (): Promise<number> =>
            page
                .getByTestId('allocation-panel')
                .locator('h2')
                .evaluate((title) => Math.round(title.getBoundingClientRect().height / parseFloat(getComputedStyle(title).lineHeight)));

        // On a phone (375: about 290 px of content) the title could not stand beside the badge: the badge takes its own row.
        await page.setViewportSize({width: 375, height: 1000});
        await expect.poll(place, {message: 'on a phone «Analyze» is not in a row of its own, at the right', timeout: PAGE_TIMEOUT}).toBe('own-row');
        expect(await titleLines(), 'the title of the card does not stand on one line at 375 px').toBe(1);

        // A card as narrow on a wider window (1280: about 340 px) keeps the badge in the header.
        await page.setViewportSize({width: 1280, height: 1000});
        await expect.poll(place, {message: 'on a narrow desktop card «Analyze» is not in the header before the buttons', timeout: PAGE_TIMEOUT}).toBe('header');

        // Positions has no row of dimensions: its badge is in the header at any width.
        await page.setViewportSize({width: 768, height: 1000});
        await navigateTo(page, '/dashboard?tab=posizioni');
        await expect(page.getByTestId('allocation-analyze')).toBeVisible({timeout: PAGE_TIMEOUT});
        await expect.poll(place, {message: 'on the Positions card «Analyze» is not in the header before the buttons', timeout: PAGE_TIMEOUT}).toBe('header');
        await page.setViewportSize({width: 375, height: 1000});
        await expect.poll(place, {message: 'on the Positions card at 375 px «Analyze» is not in a row of its own', timeout: PAGE_TIMEOUT}).toBe('own-row');
    });

    test('the dimension names fold to icons only when they do not fit, in the card and in the tab (86 ICONE)', async ({page}, info) => {
        // Developer, 02/12: «solo se il testo non entra … su telefoni grandi potrebbe bastare lo spazio». The names are measured
        // against the room the header gives them, never guessed from the screen: shown ⇔ the row with its names fits the room.
        test.skip(info.project.name !== 'desktop', 'the widths are set here, one project is enough');
        test.setTimeout(120_000);
        await login(page, TEST_USER);
        /** The state the toggle publishes, and both widths it compares: the room, the group with every name (its hidden copy). */
        const fold = (room: string) =>
            page.getByTestId(room).evaluate((element) => {
                const copy = element.querySelector<HTMLElement>('[aria-hidden="true"] > div');
                const group = element.querySelector<HTMLElement>('[role="group"]');
                return {
                    labels: element.getAttribute('data-labels'),
                    room: element.getBoundingClientRect().width,
                    needed: copy?.getBoundingClientRect().width ?? -1,
                    groupRight: group?.getBoundingClientRect().right ?? -1,
                    roomRight: element.getBoundingClientRect().right,
                };
            });
        const noSideScroll = () => page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth);
        const seen: string[] = [];
        for (const width of [1440, 768, 430, 375]) {
            await page.setViewportSize({width, height: 1000});
            for (const [where, room, open] of [
                ['card', 'allocation-tabs-room', () => navigateTo(page, '/dashboard')],
                ['tab', `${DASH}-results-dimension-room`, () => openDashboardTab(page)],
            ] as const) {
                await open();
                await expect(page.getByTestId(room)).toBeVisible({timeout: PAGE_TIMEOUT});
                await expect.poll(async () => (await fold(room)).needed > 0, {message: `${where} at ${width}: the names were measured`, timeout: PAGE_TIMEOUT}).toBe(true);
                const state = await fold(room);
                seen.push(`${where}@${width}: ${state.labels} (room ${Math.round(state.room)}, names ${Math.round(state.needed)})`);
                expect(state.labels, `${where} at ${width}: names shown exactly when they fit (${JSON.stringify(state)})`).toBe(state.needed <= state.room ? 'shown' : 'hidden');
                expect(state.groupRight, `${where} at ${width}: the buttons stay in their room`).toBeLessThanOrEqual(state.roomRight + 1);
                expect(await noSideScroll(), `${where} at ${width}: the measuring copy widens nothing`).toBe(true);
                // A large phone (430 px) keeps the names too, in the card and in the tab: what the developer asked for.
                if (width >= 430) expect(state.labels, `${where} at ${width}: a wide screen or a large phone keeps the names`).toBe('shown');
            }
        }
        info.annotations.push({type: 'fold', description: seen.join(' · ')});
        console.log(`[86 ICONE] ${seen.join(' · ')}`);
    });

    test('a results column of 672 px or more draws Now and History side by side, and asks every question with the history (86 SPLIT)', async ({page}, info) => {
        // Developer, 02/12: the pie and the history next to each other when the column has room for both (2 × 328 + 16 px), one
        // chart and the Now / History buttons below. One measure decides the layout and the question.
        test.skip(info.project.name !== 'desktop', 'the widths are set here, one project is enough');
        test.setTimeout(180_000);
        const calls = recordAllocations(page);
        await login(page, TEST_USER);
        const column = page.getByTestId(`${DASH}-results-column`);
        const results = page.getByTestId(`${DASH}-results`);
        const seen: string[] = [];
        for (const width of [1920, 1440, 1366, 1280, 1024, 768, 430, 375]) {
            await page.setViewportSize({width, height: 1000});
            const since = calls.length;
            await openDashboardTab(page);
            const room = await column.evaluate((element) => element.clientWidth);
            const split = room >= 2 * 328 + 16;
            // The cases the developer approved on the mockup: a large screen side by side, a large phone one chart (1280 is his call).
            if (width === 1440) expect(split, `at 1440 the column (${room} px) has room for both`).toBe(true);
            if (width === 430) expect(split, `at 430 the column (${room} px) keeps one chart`).toBe(false);
            await expect(column, `at ${width}: the column says what it measured (${room} px)`).toHaveAttribute('data-split', String(split));
            await expect(results).toHaveAttribute('data-layout', split ? 'split' : 'single');
            if (split) {
                // The first question could not know the column: the same one follows with the history, and the history is drawn.
                const history = await answeredAfter(calls, since, (body) => body.include_history === true, `at ${width}: a wide column never asked with the history`);
                expect(history.answer.history, `at ${width}: the history answer carries no history`).not.toBeNull();
                await expect(page.getByTestId(`${DASH}-results-history-loading`)).toHaveCount(0, {timeout: PAGE_TIMEOUT});
                await expect(page.getByTestId(`${DASH}-results-chart`)).toBeVisible();
                await expect(page.getByTestId(`${DASH}-results-history`)).toBeVisible();
                await expect(page.getByTestId(`${DASH}-results-view-history`)).toHaveCount(0);
                const pie = await page.getByTestId(`${DASH}-results-chart`).boundingBox();
                const chart = await page.getByTestId(`${DASH}-results-history`).boundingBox();
                expect(pie && chart && pie.x + pie.width <= chart.x + 1, `at ${width}: the pie is left of the history`).toBe(true);
                expect(pie && chart && Math.abs(pie.y - chart.y) <= 1, `at ${width}: both charts start on the same line`).toBe(true);
                // A later question carries the history at once, without a click on «History».
                const sinceType = calls.length;
                await chooseDimension(page, DASH, 'type');
                await answeredAfter(calls, sinceType, (body) => body.dimension === 'type' && body.include_history === true, `at ${width}: choosing Type in the wide column asked without the history`);
                await expect(page.getByTestId(`${DASH}-results-history-loading`)).toHaveCount(0, {timeout: PAGE_TIMEOUT});
                await chooseDimension(page, DASH, 'sector');
                await waitForSettled(page.getByTestId(DASH), PAGE_TIMEOUT);
            } else {
                await expect(page.getByTestId(`${DASH}-results-view-history`)).toBeVisible();
                await expect(page.getByTestId(`${DASH}-results-history`)).toHaveCount(0);
                expect(
                    calls.slice(since).some((call) => call.body.include_history === true),
                    `at ${width}: a narrow column asked for the history unasked`,
                ).toBe(false);
            }
            seen.push(`${width}: ${split ? 'side by side' : 'one chart'} (column ${room})`);
        }
        info.annotations.push({type: 'split', description: seen.join(' · ')});
        console.log(`[86 SPLIT] ${seen.join(' · ')}`);
    });

    test('two presses on a slice of the pie open its row on its assets and flash it', async ({page}) => {
        test.setTimeout(150_000);
        const calls = recordAllocations(page);
        await holdOffLivePrices(page);
        await login(page, TEST_USER);
        const keys = await userStorageKeys(page);
        await forgetStored(page, [keys.dashboard]);
        try {
            await openDashboardTab(page);
            const sector = await answeredAfter(calls, 0, isFirstOpening, 'the tab never asked the first-opening question');
            const openable = sector.answer.slices.filter((slice) => slice.key !== 'Liquidity' && slice.assets.length > 0);
            if (openable.length === 0) throw new Error('The sector answer has no slice that lists assets. Check backend/test_scripts/test_db/populate_mock_data.py.');

            const host = await drawnChart(page);
            const {key} = await longestArc(
                host,
                openable.map((slice) => slice.key),
            );
            const slice = openable.find((candidate) => candidate.key === key)!;
            const row = tableRow(page, DASH, `slice:${key}`);
            await expectClosedRow(page, row, slice);

            await pressTwiceUntilFlashed(page, host, () => longestArc(host, [key]), row);
            await expectOpenedRow(page, row, slice);
        } finally {
            await cleanUp(page, [keys.dashboard]);
        }
    });

    test('two presses on a country of the map open its row on its assets and flash it', async ({page}) => {
        test.setTimeout(150_000);
        const calls = recordAllocations(page);
        await holdOffLivePrices(page);
        await login(page, TEST_USER);
        const keys = await userStorageKeys(page);
        await forgetStored(page, [keys.dashboard]);
        try {
            const tab = await openDashboardTab(page);
            const since = calls.length;
            await chooseDimension(page, DASH, 'geography');
            const geography = await answeredAfter(calls, since, (body) => body.dimension === 'geography', 'choosing Area never asked with dimension geography');
            await expect(page.getByTestId(`${DASH}-results`)).toHaveAttribute('data-dimension', 'geography');
            await waitForSettled(tab, PAGE_TIMEOUT);
            const names = await worldNames(page);
            const openable = geography.answer.slices.filter((slice) => slice.assets.length > 0 && names.has(slice.key));
            if (openable.length === 0) throw new Error('The geography answer has no country that lists assets. Check backend/test_scripts/test_db/populate_mock_data.py.');
            const countries = openable.map((slice) => ({key: slice.key, name: names.get(slice.key)!}));

            const host = await drawnChart(page);
            const {key} = await countryPoint(host, countries);
            const slice = openable.find((candidate) => candidate.key === key)!;
            const row = tableRow(page, DASH, `slice:${key}`);
            await expectClosedRow(page, row, slice);

            await pressTwiceUntilFlashed(
                page,
                host,
                () =>
                    countryPoint(
                        host,
                        countries.filter((country) => country.key === key),
                    ),
                row,
            );
            await expectOpenedRow(page, row, slice);
        } finally {
            await cleanUp(page, [keys.dashboard]);
        }
    });

    test('with the mouse on a row the pie shows that slice’s tooltip, follows to the next row, and takes it away when the mouse leaves', async ({page, hasTouch}) => {
        test.skip(hasTouch, 'a finger never hovers: this needs a pointer that does');
        test.setTimeout(120_000);
        const calls = recordAllocations(page);
        await holdOffLivePrices(page);
        await login(page, TEST_USER);
        const keys = await userStorageKeys(page);
        await forgetStored(page, [keys.dashboard]);
        try {
            await openDashboardTab(page);
            const sector = await answeredAfter(calls, 0, isFirstOpening, 'the tab never asked the first-opening question');
            const host = await drawnChart(page);
            const arcs = await pieArcs(host);
            // The tooltip is the only text of the chart that is in the page: it opens with the name the chart holds for the arc.
            // `getByText` matches a part, whatever the case: the two names must not read inside one another.
            const opening = (arc: PieArc) => `${arc.name}:`.toLowerCase();
            const [one, ...rest] = sector.answer.slices.flatMap((slice) => arcs.filter((arc) => arc.key === slice.key));
            const other = rest.find((arc) => one && !opening(arc).includes(opening(one)) && !opening(one).includes(opening(arc)));
            if (!one || !other) throw new Error('The sector pie draws no two slices whose names can be told apart. Check backend/test_scripts/test_db/populate_mock_data.py.');
            const tooltipOf = (arc: PieArc) => host.getByText(`${arc.name}:`);
            await expect(tooltipOf(one), 'precondition: no tooltip before the mouse is on a row').toBeHidden();

            await tableRow(page, DASH, `slice:${one.key}`).hover();
            await expect(tooltipOf(one)).toBeVisible();

            await tableRow(page, DASH, `slice:${other.key}`).hover();
            await expect(tooltipOf(other)).toBeVisible();
            await expect(tooltipOf(one)).toBeHidden();

            await page.mouse.move(1, 1);
            await expect(tooltipOf(other)).toBeHidden();
        } finally {
            await cleanUp(page, [keys.dashboard]);
        }
    });

    test('an asset switched off under «Included assets»: the question excludes it, the excluded box and the table list it, and it is still off after a reload (ALF-6)', async ({page}) => {
        test.setTimeout(180_000);
        const calls = recordAllocations(page);
        await login(page, TEST_USER);
        const keys = await userStorageKeys(page);
        requireOwned(await ownedBrokerIds(page));
        await forgetStored(page, [keys.dashboard]);
        try {
            const tab = await openDashboardTab(page);
            const first = await answeredAfter(calls, 0, isFirstOpening, 'the tab never asked the first-opening question');

            // One the panel lists and the portfolio still holds: the largest amount (one listed at zero never reaches the excluded box).
            const listed = first.answer.assets;
            const [chosen] = listed.filter((asset) => parseFloat(asset.amount) > 0).sort((left, right) => parseFloat(right.amount) - parseFloat(left.amount));
            if (!chosen || listed.length < 2) {
                throw new Error(`The Dashboard answer lists ${listed.length} asset(s), ${chosen ? 'one' : 'none'} with an amount: the exclusion needs two, one held. Check backend/test_scripts/test_db/populate_mock_data.py.`);
            }
            const assetId = chosen.asset_id;
            const row = page.getByTestId(`${DASH}-filters-asset-${assetId}`);
            const toggle = page.getByTestId(`${DASH}-filters-asset-${assetId}-switch`);
            const boxRow = page.locator(`[data-testid="${DASH}-tiles-excluded-asset"][data-asset-id="${assetId}"]`);
            const excludedRow = tableRow(page, DASH, `excluded:asset:${assetId}`);
            /** The fold open on the chosen asset's row (the list is whole while its search box, drawn above 10 assets, is empty). */
            const findAsset = async () => {
                await openFilters(page, DASH);
                await openAssetsFold(page, DASH);
                await expect(row, `the panel does not list ${chosen.name}`).toBeVisible();
            };
            await expect(boxRow, 'precondition: the asset is not excluded yet').toHaveCount(0);

            // Switch it off.
            await findAsset();
            await expect(toggle, `precondition: ${chosen.name} is included`).toHaveAttribute('aria-checked', 'true');
            const since = calls.length;
            await toggle.click();
            const excluded = await answeredAfter(calls, since, (body) => JSON.stringify(body.exclude_asset_ids) === JSON.stringify([assetId]), `switching ${chosen.name} off never asked with exclude_asset_ids [${assetId}]`);
            expect(excluded.body.classes, 'an exclusion is no class filter').toBeUndefined();
            expect(excluded.body.exclude_buckets, 'an asset is no bucket').toBeUndefined();
            expect(
                excluded.answer.excluded.by_asset.map((item) => item.asset_id),
                'the answer does not list the excluded asset',
            ).toContain(assetId);
            expect(
                excluded.answer.slices.flatMap((slice) => slice.assets.map((asset) => asset.asset_id)),
                'the excluded asset is still part of a slice',
            ).not.toContain(assetId);
            expectNavIdentity(excluded.answer, `without ${chosen.name}`);
            await waitForSettled(tab, PAGE_TIMEOUT);
            await expect(row).toHaveAttribute('data-on', 'false');
            await expect(toggle).toHaveAttribute('aria-checked', 'false');
            // The excluded box: a row for the asset in the DOM on every layout, drawn from `md` up (below it the boxes are one line).
            await expect(boxRow).toHaveCount(1);
            if (await hasSideBoxes(page)) await expect(boxRow).toBeVisible();
            await expect(excludedRow).toBeVisible();
            // The panel's own switch says only some of the assets are on.
            await expect(page.getByTestId(`${DASH}-filters-assets-all`)).toHaveAttribute('aria-checked', 'mixed');
            await expect.poll(async () => (await readStored(page, keys.dashboard))?.excludeAssetIds ?? [], {message: 'the exclusion was not stored under the Dashboard key', timeout: PAGE_TIMEOUT}).toEqual([assetId]);

            // A reload: the tab's first question already leaves the asset out, and the panel shows it off.
            const beforeReload = calls.length;
            await navigateTo(page, '/dashboard?tab=allocazione');
            await expect.poll(() => calls.length, {message: 'the reopened tab asked nothing', timeout: PAGE_TIMEOUT}).toBeGreaterThan(beforeReload);
            expect(calls[beforeReload]?.body.exclude_asset_ids, 'the first question after the reload forgot the excluded asset').toEqual([assetId]);
            await tabReady(page, DASH);
            await expect(boxRow).toHaveCount(1);
            await expect(excludedRow).toBeVisible();
            // Narrow: the choice is a chip.
            if (!(await isWide(page))) await expect(page.locator(`[data-testid="${DASH}-chips-chip"][data-kind="asset"][data-value="${assetId}"]`)).toHaveCount(1);
            await findAsset();
            await expect(row).toHaveAttribute('data-on', 'false');
            await expect(toggle).toHaveAttribute('aria-checked', 'false');
        } finally {
            await cleanUp(page, [keys.dashboard]);
        }
    });

    test('opened straight on the tab under «All», the Dashboard never asks the allocation from "min": every question starts on the first day the report brought (ALF-4)', async ({page}) => {
        test.setTimeout(150_000);
        const calls = recordAllocations(page);
        await login(page, TEST_USER);
        const keys = await userStorageKeys(page);
        requireOwned(await ownedBrokerIds(page));
        await forgetStored(page, [keys.dashboard]);
        const reports = recordReportsFromMin(page);
        try {
            // A document load with «All» in the address: the period still waits for its first day when the tab mounts.
            // Only what this load asks counts: a question of the page the sign-in landed on is another matter.
            const since = calls.length;
            await navigateTo(page, '/dashboard?tab=allocazione&start=min&end=max');
            const tab = await tabReady(page, DASH);
            await answeredAfter(calls, since, isFirstOpening, 'the tab never asked the first-opening question');

            // Premise: «All» really was pending on this load (under any other period every question carries a real day anyway).
            await expect.poll(() => reports.some((report) => report.answered), {message: 'no report was asked from "min": the page did not open under «All»', timeout: PAGE_TIMEOUT}).toBe(true);
            const firstDay = reports.find((report) => report.answered)?.firstDay;
            if (!firstDay) throw new Error('The report asked from "min" holds no history, so «All» has no first day: the Dashboard needs transactions. Check backend/test_scripts/test_db/populate_mock_data.py.');

            // A column wide enough for Now and History side by side asks once more, with the history (86 SPLIT): wait for it too.
            const column = page.getByTestId(`${DASH}-results-column`);
            const split = (await column.evaluate((element) => element.clientWidth)) >= 2 * 328 + 16;
            await expect(column).toHaveAttribute('data-split', String(split));
            if (split) await answeredAfter(calls, since, (body) => body.include_history === true, 'a wide column never asked with the history');
            await waitForSettled(tab, PAGE_TIMEOUT);

            // However many questions the layout needs, none of them left before the day was known.
            expect(
                calls.slice(since).map((call) => call.body.date_range?.start),
                'an allocation question did not start on the first day of «All»',
            ).toEqual(calls.slice(since).map(() => firstDay));
        } finally {
            await cleanUp(page, [keys.dashboard]);
        }
    });
});
