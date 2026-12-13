/**
 * The rows a planner spec owns, and the planner's own wizard: shared by the specs that drive a Tool on the common planner
 * on real data (the PAC allocator, `pac-allocator-real.spec.ts`; the portfolio Rebalancer,
 * `tools/rebalancer-invest-only.spec.ts`).
 *
 * Ownership. A disposable account owns everything the spec reads: its broker(s), with their transactions, and manual
 * Assets (no provider: only the quotes stored here price them) — global rows, uniquely named, deleted by id. The
 * planner's draft lives in the page and nothing is saved; the calculation writes nothing. Brokers (with their
 * transactions), Assets (with their prices) and the account are deleted in the fixture's teardown (`plannerTest`).
 *
 * Tools are plugins: a spec finds its Tool in the catalogue (`GET /tools/catalog`) by the interface that draws it
 * (`ui.component_key`, registered in src/lib/features/tools/registry.ts), never by a code written here. The planner's test
 * ids start with the Tool's prefix (planner/profile.ts: `pac-planner`, `rebalancer-planner`).
 */

import {expect, test as base, type APIRequestContext, type Locator, type Page} from './playwright';
import {daysAgoIso} from './dates';
import {deleteDisposableUser, type DisposableUser} from './onboarding-accounts';
import {optionsClosed} from './probe';
import {API, jsonFrom, TOOLS_CATALOG_PATH, UI_TIMEOUT_MS} from './plannerCompute';

export type Owned = {user: DisposableUser | null; brokerIds: number[]; assetIds: number[]};

type CatalogItem = {tool_code: string; ui: {component_key: string}};

/** Full loads, the hub's catalogue and the planner's chunk on a cold lane. */
export const PAGE_TIMEOUT_MS = 30_000;
/** One `POST /portfolio/allocation-source`: a database read. */
export const READ_TIMEOUT_MS = 20_000;

// ---------------------------------------------------------------------------
// Owned rows: seeding and cleanup
// ---------------------------------------------------------------------------

/** Every id is recorded for cleanup before it is checked. */
export async function createBroker(page: Page, owned: Owned, name: string): Promise<number> {
    const brokers = await jsonFrom<{results: Array<{name: string; success: boolean; broker_id: number | null; message?: string}>}>(await page.request.post(`${API}/brokers`, {data: [{name, opened_at: daysAgoIso(400)}]}), 'create the owned broker');
    const broker = brokers.results.find((item) => item.name === name);
    if (typeof broker?.broker_id === 'number') owned.brokerIds.push(broker.broker_id);
    if (!broker?.success || typeof broker.broker_id !== 'number') throw new Error(`Broker creation failed: ${JSON.stringify(brokers)}`);
    return broker.broker_id;
}

/** A manual Asset: no provider, so nothing ever prices it but the quotes this test stores. */
export async function createManualAsset(page: Page, owned: Owned, name: string, currency: string): Promise<number> {
    const item = {display_name: name, currency, asset_type: 'ETF', quote_base_quantity: 1, active: true};
    const assets = await jsonFrom<{results: Array<{asset_id: number | null; display_name: string; success: boolean; message?: string}>}>(await page.request.post(`${API}/assets`, {data: [item]}), 'create an owned Asset');
    const asset = assets.results.find((result) => result.display_name === name);
    if (typeof asset?.asset_id === 'number') owned.assetIds.push(asset.asset_id);
    if (!asset?.success || typeof asset.asset_id !== 'number') throw new Error(`Asset creation failed: ${JSON.stringify(assets)}`);
    return asset.asset_id;
}

/** One quote a day from `fromDaysAgo` up to yesterday: never today, which the backend may still see as tomorrow. */
export async function seedDailyQuotes(page: Page, assetId: number, close: number, currency: string, fromDaysAgo: number): Promise<void> {
    const prices: Array<{date: string; close: number; currency: string}> = [];
    for (let days = fromDaysAgo; days >= 1; days -= 1) prices.push({date: daysAgoIso(days), close, currency});
    const seeded = await jsonFrom<{results: Array<{asset_id: number; count: number}>}>(await page.request.post(`${API}/assets/prices`, {data: [{asset_id: assetId, prices}]}), 'store the Asset quotes');
    expect(seeded.results.find((item) => item.asset_id === assetId)?.count, 'every quote is stored').toBe(prices.length);
}

export async function commitTransactions(page: Page, creates: unknown[], purpose: string): Promise<void> {
    const committed = await jsonFrom<{committed: boolean; issues?: unknown[]}>(await page.request.post(`${API}/transactions/commit`, {data: {creates}}), purpose);
    expect(committed.committed, `${purpose}: rolled back — ${JSON.stringify(committed.issues ?? [])}`).toBe(true);
}

/**
 * Delete in dependency order, each step scoped to an id this test recorded.
 *
 * The page is unmounted first. The planner holds a draft that was never saved, so leaving raises the browser's
 * leave-page dialog (PlannerShell.svelte, `beforeNavigate`), which Playwright accepts when no dialog listener is
 * registered — none is. The broker goes before the Assets (an Asset with transactions cannot be deleted; `force` takes
 * the broker's transactions with it); the Assets take their quotes with them; the account goes last, through the
 * standalone `request` context it was registered with, which signs in on its own.
 */
export async function cleanupOwned(page: Page, request: APIRequestContext, owned: Owned): Promise<void> {
    const failures: string[] = [];
    const attempt = async (label: string, action: () => Promise<void>) => {
        try {
            await action();
        } catch (error) {
            failures.push(`${label}: ${String(error)}`);
        }
    };
    await attempt('unmount the planner', async () => {
        await page.goto('about:blank');
    });
    for (const brokerId of owned.brokerIds) {
        await attempt(`broker ${brokerId}`, async () => {
            const result = await jsonFrom<{results: Array<{id: number; success: boolean}>}>(await page.request.delete(`${API}/brokers?ids=${brokerId}&force=true`), 'delete the owned broker and its transactions');
            expect(result.results.find((item) => item.id === brokerId)?.success).toBe(true);
        });
    }
    for (const assetId of owned.assetIds) {
        await attempt(`asset ${assetId}`, async () => {
            const result = await jsonFrom<{results: Array<{asset_id: number; success: boolean}>}>(await page.request.delete(`${API}/assets?asset_ids=${assetId}`), 'delete an owned Asset and its quotes');
            expect(result.results.find((item) => item.asset_id === assetId)?.success).toBe(true);
        });
    }
    const user = owned.user;
    if (user) {
        await attempt(`account ${user.username}`, async () => {
            await deleteDisposableUser(request, user);
        });
    }
    expect(failures, 'every cleanup step is scoped to rows this test created').toEqual([]);
}

/** The project's `test`, with the rows the test owns, deleted by id in the teardown whatever the test's outcome. */
export const plannerTest = base.extend<{owned: Owned}>({
    owned: async ({page, request}, use) => {
        const owned: Owned = {user: null, brokerIds: [], assetIds: []};
        try {
            await use(owned);
        } finally {
            await cleanupOwned(page, request, owned);
        }
    },
});

// ---------------------------------------------------------------------------
// The planner
// ---------------------------------------------------------------------------

/** The code of the tool whose interface is `componentKey`, read from the catalogue: tools are plugins. */
export async function plannerToolCode(page: Page, componentKey: string): Promise<string> {
    const catalog = await jsonFrom<{items: CatalogItem[]}>(await page.request.get(TOOLS_CATALOG_PATH), 'GET /tools/catalog');
    const planners = catalog.items.filter((item) => item.ui.component_key === componentKey);
    expect(
        planners.map((item) => item.tool_code),
        `the catalogue must list exactly one tool drawn by «${componentKey}»; it lists ${JSON.stringify(catalog.items.map((item) => [item.tool_code, item.ui.component_key]))}`,
    ).toHaveLength(1);
    return planners[0].tool_code;
}

/** Pick a currency in a CurrencySearchSelect: its search, then the option. Ends on the list closed. */
export async function chooseCurrency(scope: Locator, testId: string, code: string): Promise<void> {
    const select = scope.getByTestId(testId);
    const trigger = select.getByTestId(`${testId}-trigger`);
    await trigger.click();
    await expect(trigger).toHaveAttribute('aria-expanded', 'true', {timeout: UI_TIMEOUT_MS});
    await select.getByTestId(`${testId}-search`).fill(code);
    // The currency catalogue is read once per language: the first open of a session waits for it.
    const option = select.getByTestId(`search-select-option-${code}`);
    await expect(option, `${code} is not offered`).toBeVisible({timeout: READ_TIMEOUT_MS});
    await option.click();
    await expect(trigger).toHaveAttribute('aria-expanded', 'false', {timeout: UI_TIMEOUT_MS});
    await optionsClosed(scope.page());
}

/**
 * «Continue», and the step it must lead to: a problem left on the step it leaves holds the wizard there, with its alert.
 * `prefix` is the Tool's test id prefix (planner/profile.ts).
 */
export async function continueTo(planner: Locator, prefix: string, step: string): Promise<Locator> {
    await planner.getByTestId(`${prefix}-continue`).click();
    await expect(planner, `«Continue» must reach the ${step} step; a step with a problem stays, showing ${prefix}-step-alert`).toHaveAttribute('data-step', step, {timeout: UI_TIMEOUT_MS});
    const section = planner.getByTestId(`${prefix}-step`);
    await expect(section).toHaveAttribute('data-step', step);
    return section;
}
