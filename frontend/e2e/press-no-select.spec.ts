/**
 * Every control with `use:pressable` cannot be selected by a finger (85, testlist 02/12 item 2.6).
 *
 * On a phone a long press on a control selected its words (and on iOS opened the callout) instead of — sometimes as
 * well as — showing its name: the no-selection rules (`-webkit-touch-callout: none`, `-webkit-user-select: none`,
 * `user-select: none`) lived only on `.lf-btn` (`ui/button/button.css`). The table heads got `lf-btn`; the other
 * hand-written controls that take the standard press through `use:pressable` without the recipe kept the defect:
 * `TabBar` tabs, `SearchSelect` options, `FxProviderSelect` route rows, `AssetPickerPanel` rows and the tabs of
 * `AssetPickerModal`. The behaviour now marks its element (`data-lf-press`, pinned by `Button.test.ts`) and the
 * stylesheet gives the mark the rules of `.lf-btn`.
 *
 * Whether headless Chromium runs its own long-press selection is not certain, so the rule itself is read, as
 * `files.spec.ts` › 'at 390 px the title of a head with a help cannot be selected by a finger' does: the computed
 * `user-select` and `-webkit-user-select` of each control must be `none`. Each test first reads a standard `Button` on
 * the same screen — `none` already — as the positive control, so a green cannot come from a property the browser does
 * not report. `-webkit-touch-callout` is not read: Chromium does not compute it.
 *
 * A phone context in any project (the runner runs this file on the desktop one): 390 × 844, a touch screen. Every
 * reading is taken with the control on screen, the list or dialog that holds it open.
 *
 * Data. Nothing is saved: the FX dialog and the broker dialog are left unsaved (the cleanup leaves the page), the
 * benchmark picker is closed without choosing (a choice is stored for the user). The benchmark test creates one EUR ETF
 * of its own, with a name made unique by `uniqueSuffix()`, so its row is found by id, and deletes it afterwards.
 *
 * Stubs, each because the subject is a style and not the engine: the FX provider list and its stored routes (a
 * deterministic direct route, no provider reached); on the Dashboard the risk catalogue and queries
 * (`installRiskMocks`) and `POST /risk/eligibility` admitting every asset, so the owned row is an option and not a
 * line of the read-only section.
 *
 * Selectors are `data-testid`. No translated text is read.
 */
import {expect, test, type Locator, type Page} from './fixtures/playwright';
import {login, navigateTo} from './fixtures/auth-helpers';
import {waitForSettled} from './fixtures/app-events';
import {optionsClosed} from './fixtures/probe';
import {TEST_USER} from './fixtures/test-users';
import {uniqueSuffix} from './fixtures/unique';
import {goToFxPage, openAddPairModal, selectCurrency} from './fx/fx-helpers';
import {showRiskQuestion} from './fixtures/riskQuestion';
import {installRiskMocks, openDashboardRisk} from './portfolio/risk-mocks';
import {API_BASE} from './assets/assets-helpers';
import {deleteOwned, jsonFrom, type Owned} from './assets/asset-events-owned';
import {schemas} from '../src/lib/api/generated';

const UI_TIMEOUT = 10_000;
const NOT_SELECTABLE = {userSelect: 'none', webkitUserSelect: 'none'};
/** The FX provider this spec stubs: one direct route EUR → CAD. */
const FX_PROVIDER = 'PRESS_A';
const BENCHMARK = 'risk-l3-benchmark-select';

/** The selection rules as the browser computed them for this element. */
function userSelect(locator: Locator): Promise<{userSelect: string; webkitUserSelect: string}> {
    return locator.evaluate((el) => {
        const style = getComputedStyle(el);
        return {userSelect: style.getPropertyValue('user-select'), webkitUserSelect: style.getPropertyValue('-webkit-user-select')};
    });
}

/** The positive control: a standard Button on the same screen reads `none` by this very method. */
async function expectControlNotSelectable(control: Locator, what: string): Promise<void> {
    await expect(control, `control: ${what} is on screen`).toBeVisible({timeout: UI_TIMEOUT});
    expect(await userSelect(control), `control: ${what} (a standard Button) is not selectable`).toEqual(NOT_SELECTABLE);
}

/** The subject: on screen, then read. Soft, so every control of one screen reports in one run. */
async function expectNotSelectable(subject: Locator, what: string): Promise<void> {
    await expect(subject, `${what} is on screen`).toBeVisible({timeout: UI_TIMEOUT});
    expect.soft(await userSelect(subject), `${what} cannot be selected by a finger`).toEqual(NOT_SELECTABLE);
}

/** An EUR ETF of this test's own, recorded for the cleanup before its result is checked. No ticker: the row draws the name. */
async function createOwnedAsset(page: Page, owned: Owned): Promise<{id: number; name: string}> {
    const name = `E2E press row ${uniqueSuffix()}`;
    const body = await jsonFrom<{results: Array<{asset_id: number | null; display_name: string; success: boolean; message?: string}>}>(await page.request.post(`${API_BASE}/assets`, {data: [{display_name: name, currency: 'EUR', asset_type: 'ETF'}]}), 'create the owned asset');
    const created = body.results.find((item) => item.display_name === name);
    if (typeof created?.asset_id === 'number') owned.assetIds.push(created.asset_id);
    if (!created?.success || typeof created.asset_id !== 'number') throw new Error(`The owned asset ${name} was not created: ${created?.message ?? 'missing result'}`);
    return {id: created.asset_id, name};
}

/** Admit every asset the page asks about; the body passes the generated schema, as the client validates every answer. */
async function admitEveryAsset(page: Page): Promise<void> {
    await page.route('**/api/v1/risk/eligibility', async (route) => {
        const sent = (route.request().postDataJSON() ?? {}) as {asset_ids?: number[]; date_range?: {start?: string; end?: string | null}};
        const start = sent.date_range?.start ?? '';
        const end = sent.date_range?.end ?? null;
        const body = schemas.RiskEligibilityResponse.parse({
            items: [...new Set(sent.asset_ids ?? [])].map((assetId) => ({asset_id: assetId, level: 'eligible', reasons: [], first_quote: start, last_quote: end ?? start, quotes_in_period: 60})),
            min_quotes: 20,
            stale_days: 7,
        });
        // A question answered after the page closed has nowhere to go: dropped, never thrown at the next test.
        await route.fulfill({status: 200, contentType: 'application/json', body: JSON.stringify(body)}).catch(() => undefined);
    });
}

test.describe('A pressable control cannot be selected by a finger (85, testlist 02/12 item 2.6)', () => {
    test.use({viewport: {width: 390, height: 844}, isMobile: true, hasTouch: true});
    // Sign-in, the page's own loads and a dialog or a list opened: past the 30 s default on a busy machine, so a slow run
    // names the barrier that failed rather than the test.
    test.setTimeout(60_000);

    let owned: Owned = {assetIds: [], brokerIds: []};

    test.beforeEach(async ({page}) => {
        owned = {assetIds: [], brokerIds: []};
        await login(page, TEST_USER);
    });

    test.afterEach(async ({page}) => {
        // Leave first: the unsaved dialogs go with the page, and no stub is asked again once it is gone. Only this
        // page's own stubs are dropped (the fixture's routes live on the context).
        await page.goto('about:blank');
        await page.unrouteAll({behavior: 'ignoreErrors'});
        await deleteOwned(page, owned);
    });

    test('at 390 px a TabBar tab (Files) cannot be selected', async ({page}) => {
        await navigateTo(page, '/files');
        await waitForSettled(page.getByTestId('files-page'), 20_000);

        await expectControlNotSelectable(page.getByTestId('files-refresh-button'), 'the Files refresh button');
        await expectNotSelectable(page.getByTestId('files-tab-static'), 'the Files tab «static resources» (TabBar)');
        await expectNotSelectable(page.getByTestId('files-tab-brim'), 'the Files tab «broker reports» (TabBar)');
    });

    test('at 390 px a SearchSelect option and a FxProviderSelect route row (FX › add a pair) cannot be selected', async ({page}) => {
        // A direct route EUR → CAD from one stubbed provider, and no stored route: the route list is known in advance.
        await page.route('**/api/v1/fx/providers', async (route) => {
            await route.fulfill({json: [{code: FX_PROVIDER, name: `Route ${FX_PROVIDER}`, base_currency: 'EUR', base_currencies: ['EUR'], target_currencies: ['CAD'], description: 'Browser-local deterministic fixture'}]});
        });
        await page.route('**/api/v1/fx/providers/routes', async (route) => {
            await route.fulfill({json: {items: []}});
        });

        await goToFxPage(page);
        await openAddPairModal(page);
        const modal = page.getByTestId('fx-add-pair-modal');
        await expectControlNotSelectable(modal.getByTestId('fx-add-pair-save'), "the dialog's save button");

        // The quote's list, open on its own CAD option: read while it is there, then chosen (quote first: the base
        // selector's "open the empty quote" shortcut would otherwise overlap two lists).
        const quote = modal.getByTestId('fx-add-pair-quote');
        await expect(quote).toBeVisible({timeout: UI_TIMEOUT});
        await quote.locator('[role="combobox"]').click();
        await quote.locator('input[type="text"]').fill('CAD');
        const listbox = quote.locator('[role="listbox"]');
        await expect(listbox).toBeVisible({timeout: UI_TIMEOUT});
        await expect(listbox).toHaveAttribute('aria-busy', 'false', {timeout: UI_TIMEOUT});
        const option = listbox.getByTestId('search-select-option-CAD');
        await expectNotSelectable(option, 'a SearchSelect option (the quote currency CAD)');
        await option.click();
        await optionsClosed(page);

        await selectCurrency(page, modal.getByTestId('fx-add-pair-base'), 'EUR');

        // The route picker, asked open — never toggled blind — on the stubbed provider's direct route.
        const toggle = modal.getByTestId('fx-route-picker-toggle');
        await expect(toggle).toBeVisible({timeout: UI_TIMEOUT});
        if ((await toggle.getAttribute('data-open')) !== 'true') await toggle.click();
        const picker = modal.getByTestId('fx-route-picker');
        await expectNotSelectable(picker.getByTestId(`fx-route-direct-${FX_PROVIDER}`), 'a FxProviderSelect route row (the direct route)');
        // Nothing is saved: the cleanup leaves the page, the dialog with it.
    });

    test('at 390 px an AssetPickerPanel row (Dashboard › Risk › «Compared with») cannot be selected', async ({page}) => {
        const asset = await createOwnedAsset(page, owned);
        await installRiskMocks(page);
        await admitEveryAsset(page);

        await openDashboardRisk(page);
        await showRiskQuestion(page, 'l3');
        await expect(page.getByTestId(`${BENCHMARK}-control`), 'the picker asked the engine and has its answer').toHaveAttribute('data-eligibility', 'ready', {timeout: 20_000});
        await expectControlNotSelectable(page.getByTestId('mobile-menu-toggle'), "the header's menu button");

        // Opened from its trigger — asked, never toggled blind. Retried rather than clicked twice: a click right after a
        // close is ignored by the select family (a guard against touch double-fire).
        const trigger = page.getByTestId(`${BENCHMARK}-trigger`);
        await expect(trigger).toBeVisible({timeout: UI_TIMEOUT});
        await expect(async () => {
            if ((await trigger.getAttribute('aria-expanded')) !== 'true') await trigger.click();
            await expect(trigger).toHaveAttribute('aria-expanded', 'true', {timeout: 1_000});
        }, 'the benchmark picker never opened').toPass({timeout: 8_000});
        const search = page.getByTestId(`${BENCHMARK}-search`);
        await expect(search).toBeVisible({timeout: UI_TIMEOUT});
        await search.fill(asset.name);
        await expect(search).toHaveValue(asset.name);

        // The owned row, by its id, inside this picker's own panel; an option (eligible), not a read-only line.
        const row = page.getByTestId(`${BENCHMARK}-panel`).getByTestId(`search-select-option-${asset.id}`);
        await expect(row, 'the owned row is an option of the list').toHaveAttribute('data-level', 'eligible', {timeout: UI_TIMEOUT});
        await expectNotSelectable(row, 'an AssetPickerPanel row (single mode)');

        // Closed without choosing: a choice is stored for the user.
        await search.press('Escape');
        await expect(page.getByTestId(`${BENCHMARK}-panel`)).toHaveCount(0);
    });

    test('at 390 px an AssetPickerModal tab (Brokers › new broker › icon) cannot be selected', async ({page}) => {
        await navigateTo(page, '/brokers');
        const add = page.getByTestId('add-broker-button');
        await expect(add).toBeVisible({timeout: UI_TIMEOUT});
        await add.click();
        const iconTrigger = page.getByTestId('broker-icon-trigger');
        await expect(iconTrigger).toBeVisible({timeout: UI_TIMEOUT});
        await iconTrigger.click();
        const picker = page.getByTestId('asset-picker-modal');
        await expect(picker).toBeVisible({timeout: UI_TIMEOUT});

        // The control is the tabs' own neighbour: «Upload» is a standard Button in the same row.
        await expectControlNotSelectable(picker.getByTestId('asset-picker-upload-tab'), "the picker's «Upload» button");
        await expectNotSelectable(picker.getByTestId('asset-picker-existing-tab'), 'the picker tab «existing files»');
        await expectNotSelectable(picker.getByTestId('asset-picker-url-tab'), 'the picker tab «from URL»');
        // Nothing is saved: the cleanup leaves the page, both dialogs with it.
    });
});
