/**
 * The asset picker's names stay readable under a narrow trigger (lane 85, testlist 03/12).
 *
 * The single-mode dropdown of `AssetPickerPanel` was as wide as its trigger (at least 280 px). On a wide screen under a
 * narrow trigger — Dashboard › Risk › «Compared with», a 256 px box — a row's name got about four letters beside its
 * type badge, flag and currency. From 640 px of viewport the dropdown is now at least `READABLE_PANEL_WIDTH` (32rem)
 * wide (`dropdownPlacement`, pinned by `AssetPickerPanel.test.ts`), and the Risk lab's «+» (multi mode) is 32rem from
 * `lg`. A phone keeps the old rule.
 *
 * What only a browser can show, and what these tests measure: the NAME of a row has room, not only the panel — its
 * marquee span is not cut (`scrollWidth <= clientWidth + 1`) in a row that carries its type badge and its currency,
 * on the benchmark picker at 1440 and 1920, on the lab's «+» at 1440, and on the transaction form's asset field (a
 * picker inside a modal) at 1440; and at 375 px the benchmark dropdown stays inside the screen.
 *
 * Data. Every test creates its own EUR ETF with a ~40-character name made unique by `uniqueSuffix()`, with no ticker
 * (single mode would prefix it to the name), and deletes it afterwards. Nothing else is written: the benchmark picker
 * is closed without choosing (a choice is stored for the user), the transaction form is never saved.
 *
 * Stubs, each because the subject is the layout and not the engine:
 * - `POST /risk/eligibility` admits every asset: a fresh asset with no prices would otherwise be ruled out and listed
 *   in the read-only section, whose rows carry no badge and no currency — a name there fits for the wrong reason;
 * - on the Dashboard the risk catalogue and queries (`installRiskMocks` of `risk-mocks.ts`, whose catalogue declares the
 *   portfolio scope, so the levels panel opens and L3 mounts its picker);
 * - on `/assets` the live price poll is held, as `risk-lab.spec.ts` does, so no provider is reached over the network.
 *
 * Selectors are `data-testid`, plus the marquee marker the name lives in (`OVERFLOW_MARQUEE_SELECTOR`, as
 * `risk-lab.spec.ts` reads it) filtered to this test's own name. No translated text is read.
 */
import {expect, test, type Locator, type Page} from '../fixtures/playwright';
import {login, navigateTo} from '../fixtures/auth-helpers';
import {waitForSettled} from '../fixtures/app-events';
import {optionsClosed} from '../fixtures/probe';
import {TEST_USER} from '../fixtures/test-users';
import {uniqueSuffix} from '../fixtures/unique';
import {API_BASE} from '../assets/assets-helpers';
import {deleteOwned, jsonFrom, type Owned} from '../assets/asset-events-owned';
import {showRiskQuestion} from '../fixtures/riskQuestion';
import {installRiskMocks, openDashboardRisk} from './risk-mocks';
import {schemas} from '../../src/lib/api/generated';
import {OVERFLOW_MARQUEE_SELECTOR} from '../../src/lib/actions/scrollOnOverflow';
import {READABLE_PANEL_WIDTH} from '../../src/lib/components/ui/select/assetPicker';

const PHONE = {width: 375, height: 812};
const LAPTOP = {width: 1440, height: 900};
const WIDE = {width: 1920, height: 1080};
const UI_TIMEOUT = 10_000;
/**
 * Less than any name this spec writes takes, and more than the old 280 px panel left a name beside its badges (about
 * 80 px): a name span this narrow means the row did not get the room, whatever the overflow says.
 */
const OLD_NAME_ROOM = 150;

const BENCHMARK = 'risk-l3-benchmark-select';
const LAB = 'risk-asset-add';
const TX_ASSET = 'tx-form-asset';

type OwnedAsset = {id: number; name: string};

/**
 * An EUR ETF of this test's own, ~40 characters long (29 + the 11 of `uniqueSuffix`): the length the panel's comment
 * promises a readable row (about 45 characters), well past what the old panel showed. No ticker: single mode draws
 * `TICKER · name`. Recorded for the cleanup before its result is checked.
 */
async function createLongNamedAsset(page: Page, owned: Owned): Promise<OwnedAsset> {
    const name = `E2E readable picker row name ${uniqueSuffix()}`;
    const body = await jsonFrom<{results: Array<{asset_id: number | null; display_name: string; success: boolean; message?: string}>}>(await page.request.post(`${API_BASE}/assets`, {data: [{display_name: name, currency: 'EUR', asset_type: 'ETF'}]}), 'create the owned long-named asset');
    const created = body.results.find((item) => item.display_name === name);
    if (typeof created?.asset_id === 'number') owned.assetIds.push(created.asset_id);
    if (!created?.success || typeof created.asset_id !== 'number') throw new Error(`The owned asset ${name} was not created: ${created?.message ?? 'missing result'}`);
    return {id: created.asset_id, name};
}

/**
 * Admit every asset the page asks about. The body passes the generated schema, because the client validates every
 * response: a stub that drifted would surface as a failed question and leave the verdicts unknown.
 */
async function admitEveryAsset(page: Page): Promise<void> {
    await page.route('**/api/v1/risk/eligibility', async (route) => {
        const sent = (route.request().postDataJSON() ?? {}) as {asset_ids?: number[]; date_range?: {start?: string; end?: string | null}};
        const assetIds = [...new Set(sent.asset_ids ?? [])];
        const start = sent.date_range?.start ?? '';
        const end = sent.date_range?.end ?? null;
        const body = schemas.RiskEligibilityResponse.parse({
            items: assetIds.map((assetId) => ({asset_id: assetId, level: 'eligible', reasons: [], first_quote: start, last_quote: end ?? start, quotes_in_period: 60})),
            min_quotes: 20,
            stale_days: 7,
        });
        // A question answered after the page closed has nowhere to go: dropped, never thrown at the next test.
        await route.fulfill({status: 200, contentType: 'application/json', body: JSON.stringify(body)}).catch(() => undefined);
    });
}

/** Hold the live price poll of `/assets`, neither fulfilled nor continued: no provider is reached over the network. */
async function holdLivePricePoll(page: Page): Promise<void> {
    await page.route(/\/api\/v1\/assets\/prices\/current(?:\?|$)/, () => {
        // Deliberately unanswered: see above.
    });
}

/**
 * The row is the real one, drawn beside its type badge and its currency: the name's room is measured where the fixed
 * parts of the row take theirs. `eligible` when the page asks the engine (the stub's answer, so the verdict is in).
 */
async function expectFullRow(option: Locator, prefix: string, asset: OwnedAsset, level: 'eligible' | 'unknown'): Promise<void> {
    await expect(option, `the row of ${asset.name} is listed`).toBeVisible({timeout: UI_TIMEOUT});
    await expect(option, `the row of ${asset.name} carries its verdict`).toHaveAttribute('data-level', level, {timeout: UI_TIMEOUT});
    await expect(option.getByTestId(`${prefix}-type-${asset.id}`), 'the row draws its type badge').toBeVisible();
    await expect(option.getByTestId(`${prefix}-currency-${asset.id}`), 'the row draws its currency').toBeVisible();
}

/**
 * The name of `asset` in `option` is not cut: its marquee span (the one element that clips it) shows all of it, and is
 * wider than the old panel ever let it be. Retried: the panel is placed by an effect after it mounts.
 */
async function expectNameReadable(option: Locator, asset: OwnedAsset, where: string): Promise<void> {
    const name = option.locator(OVERFLOW_MARQUEE_SELECTOR).filter({hasText: asset.name});
    await expect(name, `${where}: one marquee span holds the name`).toHaveCount(1);
    await expect(async () => {
        const size = await name.evaluate((element) => ({scroll: element.scrollWidth, client: element.clientWidth}));
        expect(size.client, `${where}: the name span is ${size.client} px wide, the room the old panel left it`).toBeGreaterThan(OLD_NAME_ROOM);
        expect(size.scroll, `${where}: the name is cut — ${size.scroll} px of text in a ${size.client} px span`).toBeLessThanOrEqual(size.client + 1);
    }).toPass({timeout: UI_TIMEOUT});
}

/** The dropdown's box lies inside the viewport, and (from 640 px) is at least as wide as `minWidth`. */
async function expectPanelInside(panel: Locator, where: string, minWidth = 0): Promise<void> {
    await expect(panel, `${where}: the dropdown is open`).toBeVisible({timeout: UI_TIMEOUT});
    await expect(async () => {
        const box = await panel.evaluate((element) => {
            const rect = element.getBoundingClientRect();
            return {left: rect.left, right: rect.right, width: rect.width, viewport: window.innerWidth};
        });
        const text = `${where}: dropdown from ${box.left} to ${box.right} (${box.width} px) in a ${box.viewport} px viewport`;
        expect(box.left, text).toBeGreaterThanOrEqual(0);
        expect(box.right, text).toBeLessThanOrEqual(box.viewport);
        expect(box.width, text).toBeGreaterThanOrEqual(minWidth);
    }).toPass({timeout: UI_TIMEOUT});
}

/**
 * The Dashboard's Risk tab with L3's benchmark picker ready to be asked: its eligibility question answered, so the rows
 * are in the section they will stay in.
 */
async function openDashboardBenchmark(page: Page): Promise<Locator> {
    await openDashboardRisk(page);
    await showRiskQuestion(page, 'l3');
    await expect(page.getByTestId(`${BENCHMARK}-control`), 'the picker asked the engine and has its answer').toHaveAttribute('data-eligibility', 'ready', {timeout: 20_000});
    const trigger = page.getByTestId(`${BENCHMARK}-trigger`);
    await expect(trigger).toBeVisible({timeout: UI_TIMEOUT});
    return trigger;
}

/**
 * Open a single-mode picker from its trigger — asked, never toggled blind — and search `asset`'s unique name.
 *
 * Retried rather than clicked twice: a click right after a close is ignored by the select family (a guard against
 * touch double-fire), and nothing says when the guard is armed. Ends on the search holding the name.
 */
async function searchSingle(page: Page, prefix: string, trigger: Locator, asset: OwnedAsset): Promise<Locator> {
    await expect(async () => {
        if ((await trigger.getAttribute('aria-expanded')) !== 'true') await trigger.click();
        await expect(trigger).toHaveAttribute('aria-expanded', 'true', {timeout: 1_000});
    }, `the ${prefix} picker never opened`).toPass({timeout: 8_000});
    const search = page.getByTestId(`${prefix}-search`);
    await expect(search).toBeVisible({timeout: UI_TIMEOUT});
    await search.fill(asset.name);
    await expect(search).toHaveValue(asset.name);
    return page.getByTestId(prefix).getByTestId(`search-select-option-${asset.id}`);
}

/** Close the benchmark picker without choosing (a choice is stored for the user), ending on the dropdown gone. */
async function closeBenchmarkPicker(page: Page): Promise<void> {
    await page.getByTestId(`${BENCHMARK}-search`).press('Escape');
    await expect(page.getByTestId(`${BENCHMARK}-panel`)).toHaveCount(0);
    await expect(page.getByTestId(`${BENCHMARK}-trigger`)).toBeVisible();
}

test.describe('Asset picker: the names stay readable under a narrow trigger (85, testlist 03/12)', () => {
    // Sign-in, the page's own loads, the picker's eligibility question and the measures: past the 30 s default on a busy
    // machine, so a slow run names the barrier that failed rather than the test.
    test.setTimeout(90_000);

    let owned: Owned = {assetIds: [], brokerIds: []};

    test.beforeEach(() => {
        owned = {assetIds: [], brokerIds: []};
    });

    test.afterEach(async ({page}) => {
        await deleteOwned(page, owned);
    });

    for (const viewport of [LAPTOP, WIDE]) {
        test(`Dashboard › Risk › «Compared with» at ${viewport.width}: a long name is not cut beside its badges`, async ({page}) => {
            await page.setViewportSize(viewport);
            await login(page, TEST_USER);
            const asset = await createLongNamedAsset(page, owned);
            await installRiskMocks(page);
            await admitEveryAsset(page);

            const trigger = await openDashboardBenchmark(page);
            // Premise: the trigger is the narrow box the report was about, narrower than the readable width.
            const triggerWidth = await trigger.evaluate((element) => element.getBoundingClientRect().width);
            expect(triggerWidth, `premise: the benchmark trigger (${triggerWidth} px) is narrower than ${READABLE_PANEL_WIDTH} px`).toBeLessThan(READABLE_PANEL_WIDTH);

            const option = await searchSingle(page, BENCHMARK, trigger, asset);
            await expectFullRow(option, BENCHMARK, asset, 'eligible');
            await expectPanelInside(page.getByTestId(`${BENCHMARK}-panel`), `benchmark at ${viewport.width}`, READABLE_PANEL_WIDTH);
            await expectNameReadable(option, asset, `benchmark at ${viewport.width}`);

            await closeBenchmarkPicker(page);
        });
    }

    test('Dashboard › Risk › «Compared with» at 375: the dropdown stays inside the screen', async ({page}) => {
        // Before anything renders: the runner's desktop project is 1280 px wide.
        await page.setViewportSize(PHONE);
        await login(page, TEST_USER);
        const asset = await createLongNamedAsset(page, owned);
        await installRiskMocks(page);
        await admitEveryAsset(page);

        const trigger = await openDashboardBenchmark(page);
        const option = await searchSingle(page, BENCHMARK, trigger, asset);
        // The presence barrier: the dropdown is open on its list, not on the loading line.
        await expect(option).toBeVisible({timeout: UI_TIMEOUT});
        await expectPanelInside(page.getByTestId(`${BENCHMARK}-panel`), 'benchmark at 375');

        await closeBenchmarkPicker(page);
    });

    test('Risk lab «+» at 1440: the panel is inside the screen and a long name is not cut', async ({page}) => {
        await page.setViewportSize(LAPTOP);
        await login(page, TEST_USER);
        const asset = await createLongNamedAsset(page, owned);
        await holdLivePricePoll(page);
        await admitEveryAsset(page);

        await navigateTo(page, '/assets?tab=correlation');
        await expect(page.getByTestId('asset-global-risk-panel')).toBeVisible({timeout: 20_000});
        await expect(page.getByTestId('risk-asset-set-controls')).toBeVisible({timeout: 15_000});

        // The opening selection, landed and judged: the «+» counts its room from it, and the chips carry the stub's verdict
        // once the eligibility answer is in. Read before the button, so "not full" is a statement about a known selection.
        await expect.poll(() => page.getByTestId(/^risk-selected-asset-\d+$/).count(), {timeout: 15_000, message: 'the lab opened on an empty selection: it needs a held asset of the seed (populate_mock_data.py)'}).toBeGreaterThan(0);
        await expect(page.locator('[data-testid^="risk-selected-asset-"][data-level="unknown"]'), 'every chip carries its verdict').toHaveCount(0, {timeout: 15_000});

        const button = page.getByTestId(`${LAB}-button`);
        await expect(button).toBeVisible({timeout: UI_TIMEOUT});
        // Precondition, checked: a full selection turns the «+» off with its reason, and opens nothing.
        await expect(button, 'the selection has room for one more asset').not.toHaveAttribute('data-disabled-reason', 'full');
        const panel = page.getByTestId(`${LAB}-panel`);
        if (!(await panel.isVisible())) await button.click();
        await expect(panel).toBeVisible({timeout: UI_TIMEOUT});

        const search = panel.getByTestId(`${LAB}-search`);
        await search.fill(asset.name);
        await expect(search).toHaveValue(asset.name);
        const option = panel.getByTestId(`${LAB}-option-${asset.id}`);
        await expectFullRow(option, LAB, asset, 'eligible');
        await expectPanelInside(panel, 'lab «+» at 1440', READABLE_PANEL_WIDTH);
        await expectNameReadable(option, asset, 'lab «+» at 1440');

        await panel.getByTestId(`${LAB}-cancel`).click();
        await expect(panel).toHaveCount(0);
    });

    test('Transaction form asset field at 1440: a picker inside a modal keeps a long name whole', async ({page}) => {
        await page.setViewportSize(LAPTOP);
        await login(page, TEST_USER);
        const asset = await createLongNamedAsset(page, owned);

        await navigateTo(page, '/transactions');
        const transactionsPage = page.getByTestId('transactions-page');
        await expect(transactionsPage).toBeVisible({timeout: UI_TIMEOUT});
        await waitForSettled(transactionsPage, 20_000);
        await page.getByTestId('tx-add-button').click();
        await expect(page.getByTestId('tx-bulk-modal'), 'the editor opens').toBeVisible({timeout: UI_TIMEOUT});
        const form = page.getByTestId('tx-form-modal');
        await expect(form, 'with the form of a new row on top of it').toBeVisible({timeout: UI_TIMEOUT});

        // A BUY, so the asset field is drawn whatever type a new row starts on.
        const typeSelect = form.getByTestId('tx-form-type');
        const typeTrigger = typeSelect.locator('[role="combobox"][aria-haspopup="listbox"]');
        await expect(typeTrigger).toBeVisible({timeout: UI_TIMEOUT});
        if ((await typeTrigger.getAttribute('aria-expanded')) !== 'true') await typeTrigger.click();
        await expect(typeTrigger).toHaveAttribute('aria-expanded', 'true');
        const buy = typeSelect.getByTestId('search-select-option-BUY');
        await expect(buy).toBeVisible({timeout: UI_TIMEOUT});
        await buy.click();
        await optionsClosed(page);

        const trigger = form.getByTestId(`${TX_ASSET}-trigger`);
        await expect(trigger).toBeVisible({timeout: UI_TIMEOUT});
        // The form asks no engine: the row has no verdict.
        const option = await searchSingle(page, TX_ASSET, trigger, asset);
        await expectFullRow(option, TX_ASSET, asset, 'unknown');
        await expectPanelInside(page.getByTestId(`${TX_ASSET}-panel`), 'transaction form at 1440', READABLE_PANEL_WIDTH);
        await expectNameReadable(option, asset, 'transaction form at 1440');
        // Nothing is saved: the cleanup leaves the page, the unsaved form with it.
    });
});
