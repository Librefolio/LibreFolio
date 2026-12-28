/**
 * The portfolio Rebalancer on a phone, 375 px wide — scenario S9 of lots T1a and T1b (project 67).
 *
 * The steps that hold tables (Targets, Strategy with the table «Maximum acceptable cost», Review) and the «Invest only»
 * plan on a phone: the page never scrolls sideways, and a wide table scrolls inside its card, not the page (coordinator's
 * decision for S9, 04/12/2026). Every table's box lies inside the page. The tables that fit today (Targets, Review, the
 * solver stages, any table not named wide) must keep fitting: no sideways scroll inside their card either. The wide ones
 * may be wider than their card, and then their own box scrolls while the page stays put:
 *   - «Maximum acceptable cost» (FidelityTable.svelte, G6d: each column fits its widest cell, «a phone scrolls sideways»);
 *   - the allocation (RebalancerAllocationTable.svelte: on a phone the pinned column is narrower «so the others have room
 *     to scroll»);
 *   - the operational plan's orders and the balances per broker: no phone decision in their code, today they scroll
 *     inside their card; fluid columns on a phone are a product choice left to the developer.
 * Measured, not looked at, as `pac-phone-layout.spec.ts` does for the PAC (Y-9): `scrollWidth` against `clientWidth` of
 * every DataTable wrapper (`dt-scroll`) in the step, or in the result, and of the page; a wide table that overflows is
 * scrolled to its end, and it must move while the page does not. The tables each step must show are named by their
 * container's test id, each must be on screen with a row this test owns: an empty, missing or still loading table cannot
 * pass for one that fits. A full-page screenshot of each is attached for the eye.
 *
 * The sales (S9, lot T1b): the tax step, the plan with its sales, one sale’s detail and «Taxes of the plan», on the seed of
 * the sales spec (fixtures/rebalancerSales.ts). The sales and tax tables may be wider than their card as the orders do.
 *
 * The Assets step on a phone (N6, F3a of project 67, both Tools): the search field and its «?» take the whole row, and
 * «Your Assets» and «Manual Asset» sit under it, side by side, half and half, across the whole row. Measured on the
 * bounding boxes, in the Rebalancer and in the PAC (same `AssetsStep.svelte`, the Tool's profile).
 *
 * The seed is wide on purpose, since a narrow one hides an overflow: a disposable account per test, with two manual Assets
 * named with 60 characters, priced in the thousands (4875 and 1937 EUR), 510 000 EUR in all with the broker's cash; the
 * cash is a target entry of its own, and every entry carries a minimum and a maximum, as amounts of six digits, so every
 * column of the Targets table is filled. The limits are loose — every minimum below what the plan keeps, every maximum
 * above it — so «Invest only» still finds a plan: the answer's `ready_incumbent` is checked first (if not, the seed must
 * be revised), as in S6 (`rebalancer-invest-only.spec.ts`).
 *
 * The viewport is set before the planner mounts, so both Playwright projects run the phone layout.
 *
 * Read through `data-testid`s (prefix `rebalancer-planner-`, `pac-planner-` for the PAC; DataTable's `dt-scroll`) and the
 * states the planner publishes, never a text or a class. Ownership and cleanup: `fixtures/plannerSeed.ts`. Offline:
 * database reads and a local solver.
 */

import type {TestInfo} from '@playwright/test';
import {expect, type Locator, type Page} from '../fixtures/playwright';
import {waitForSettled} from '../fixtures/app-events';
import {daysAgoIso} from '../fixtures/dates';
import {prepareOnboardingAccount, registerDisposableUser} from '../fixtures/onboarding-accounts';
import {uniqueSuffix} from '../fixtures/unique';
import {attr, CALCULATION_TIMEOUT_MS, captureCompute, escapeRegExp, streamFrom, TOOLS_COMPUTE_STREAM_PATH, UI_TIMEOUT_MS} from '../fixtures/plannerCompute';
import {chooseCurrency, commitTransactions, continueTo, createBroker, createManualAsset, type Owned, PAGE_TIMEOUT_MS, plannerTest as test, plannerToolCode, READ_TIMEOUT_MS, seedDailyQuotes} from '../fixtures/plannerSeed';
import {continueToTax, oneBasket, seedSales, walkToTargets} from '../fixtures/rebalancerSales';
import {calculate, openRebalancer, settledOn} from '../fixtures/rebalancerWizard';

const PHONE = {width: 375, height: 812};

/** The Rebalancer's interface key (registry.ts) and test id prefix (planner/profile.ts). */
const COMPONENT_KEY = 'portfolio-rebalancer';
const PREFIX = 'rebalancer-planner';
/** The two Tools drawn by the common planner's Assets step (N6). */
const PLANNERS = [
    {name: 'Rebalancer', componentKey: COMPONENT_KEY, prefix: PREFIX},
    {name: 'PAC', componentKey: 'pac-allocator', prefix: 'pac-planner'},
] as const;

const CURRENCY = 'EUR';
type Limits = {minimum: string; maximum: string};
type Side = keyof Limits;
const SIDES: readonly Side[] = ['minimum', 'maximum'];

/**
 * Held: Alpha 50 × 4875 = 243 750, Bravo 100 × 1937 = 193 700, cash 72 550: 510 000 in all. Targets Alpha 40 % (204 000,
 * below what is held), Bravo 60 % (306 000, above): «Invest only» buys Bravo with the cash (37 units, 71 669). The limits,
 * amounts in EUR, contain both what is held today and what the plan can reach.
 */
const POSITIONS = [
    {tag: 'Alpha', price: 4875, units: 50, target: '40', limits: {minimum: '125000', maximum: '387500'}},
    {tag: 'Bravo', price: 1937, units: 100, target: '60', limits: {minimum: '150000', maximum: '412500'}},
] as const;
const CASH = 72550;
/** The broker's cash entry: no target (0 %), a small minimum, a maximum above the cash held. */
const CASH_LIMITS: Limits = {minimum: '250', maximum: '95000'};
const DEPOSIT = CASH + POSITIONS.reduce((sum, position) => sum + position.price * position.units, 0);
const BUY_DAYS_AGO = 10;
const DEPOSIT_DAYS_AGO = 12;

type HeldAsset = {id: number; tag: string; name: string; price: number; units: number; target: string; limits: Limits};

/** The wire and the answer, as much of them as this spec reads. */
type RebalancerAsk = {operation: string; policy: string};
type RebalancerResult = {
    result_state: string;
    stop_reason?: string;
    issues: unknown[];
    primary_solution?: {asset_rows: Array<{asset_id: string}>; order_rows: Array<{order_id: string; broker_id: string}>; ledger_rows: Array<{broker_id: string; currency: string}>};
};

/** A table the step must show: its container, by test id, and rows this test owns that it must draw. */
type Named = {label: string; selector: string; rows: (container: Locator) => Locator[]};

function byTestId(testId: string, extra = ''): string {
    return `[data-testid="${attr(testId)}"]${extra}`;
}

/** Any row DataTable drew in the container: for the tables whose row ids the test does not choose. */
const anyRow = (container: Locator): Locator[] => [container.locator('tbody tr[data-row-id]').first()];

/**
 * A wrapper as measured: its sideways overflow, its box's edges in the page, and — when it overflows — how far it moved
 * once scrolled to its end (`scrolled`) and how far the page moved meanwhile (`pageMoved`); both are put back after.
 */
type Measured = {label: string; overflow: number; box: number; content: number; left: number; right: number; scrolled: number; pageMoved: number; columns: string[]};
type Measurement = {page: number; pageWidth: number; tables: Record<string, number>; details: Measured[]};

/** The tables that may be wider than their card on a phone, and scroll inside it (see the header). */
const WIDE = (label: string): boolean => ['fidelity', 'allocation', 'ledger', 'tax-assets', 'taxes'].includes(label) || label.startsWith('plan-orders ') || label.startsWith('plan-sales ');

/**
 * How much the page, and each DataTable wrapper in `scope`, overflow their box sideways (pixels, 0 = fits). Every named
 * table must be on screen first, drawn, with the rows given; every wrapper in the scope is measured, named or not.
 */
async function measure(page: Page, scope: Locator, named: readonly Named[]): Promise<Measurement> {
    for (const table of named) {
        const container = scope.locator(table.selector);
        await expect(container, `${table.label}: the table's container is on screen`).toHaveCount(1, {timeout: UI_TIMEOUT_MS});
        const wrapper = container.getByTestId('dt-scroll');
        await expect(wrapper, `${table.label}: one table, drawn`).toHaveCount(1, {timeout: UI_TIMEOUT_MS});
        await expect(wrapper).toBeVisible();
        for (const row of table.rows(container)) await expect(row, `${table.label}: shows a row of this test's draft`).toBeVisible({timeout: UI_TIMEOUT_MS});
    }
    // The widths of the columns follow the text in the page's font: measured once the fonts are in.
    await page.evaluate(async () => {
        await document.fonts.ready;
    });
    const details = await scope.getByTestId('dt-scroll').evaluateAll(
        (wrappers, tables) =>
            wrappers.map((wrapper, index) => {
                const hit = tables.find((table) => wrapper.closest(table.selector) !== null);
                const owner = wrapper.parentElement?.closest('[data-testid]')?.getAttribute('data-testid') ?? 'none';
                const rect = wrapper.getBoundingClientRect();
                const overflow = Math.max(0, wrapper.scrollWidth - wrapper.clientWidth);
                // Scrolled to its end, then put back: the box must move, the page must not.
                let scrolled = 0;
                let pageMoved = 0;
                if (overflow > 0) {
                    const [before, pageBefore] = [wrapper.scrollLeft, window.scrollX];
                    wrapper.scrollLeft = wrapper.scrollWidth;
                    scrolled = wrapper.scrollLeft - before;
                    pageMoved = window.scrollX - pageBefore;
                    wrapper.scrollLeft = before;
                    window.scrollTo(pageBefore, window.scrollY);
                }
                return {
                    label: hit ? hit.label : `unnamed #${index} in ${owner}`,
                    overflow,
                    box: wrapper.clientWidth,
                    content: wrapper.scrollWidth,
                    left: rect.left + window.scrollX,
                    right: rect.right + window.scrollX,
                    scrolled,
                    pageMoved,
                    columns: [...wrapper.querySelectorAll<HTMLElement>('thead th')].map((th) => `${th.dataset.testid ?? 'th'}:${Math.round(th.getBoundingClientRect().width)}`),
                };
            }),
        named.map(({label, selector}) => ({label, selector})),
    );
    const {pageOverflow, pageWidth} = await page.evaluate(() => ({pageOverflow: Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth), pageWidth: document.documentElement.clientWidth}));
    const tables: Record<string, number> = {};
    for (const item of details) {
        expect(tables[item.label], `${item.label}: one wrapper per label`).toBeUndefined();
        tables[item.label] = item.overflow;
    }
    expect(Object.keys(tables), 'every named table is measured').toEqual(expect.arrayContaining(named.map((table) => table.label)));
    return {page: pageOverflow, pageWidth, tables, details};
}

/**
 * The page never scrolls sideways; every table's box lies inside the page; a table not named wide fits its card; a wide
 * one that is wider than its card scrolls inside it, not the page. One assertion, so a red lists every figure.
 */
function expectFits(measured: Measurement, where: string): void {
    const seen = (item: Measured) => ({
        inside: item.left >= -0.5 && item.right <= measured.pageWidth + 0.5,
        fits: WIDE(item.label) || item.overflow === 0,
        scrollsItself: item.overflow === 0 || (item.scrolled > 0 && item.pageMoved === 0),
    });
    const expected = {inside: true, fits: true, scrollsItself: true};
    expect(
        {page: measured.page, tables: Object.fromEntries(measured.details.map((item) => [item.label, seen(item)]))},
        `at ${PHONE.width} px, ${where}: the page's sideways overflow, then each table (box inside the page; fits its card unless wide; a wide one scrolls itself, not the page); page ${measured.pageWidth} px wide; boxes ${JSON.stringify(measured.details)}`,
    ).toEqual({page: 0, tables: Object.fromEntries(measured.details.map((item) => [item.label, expected]))});
}

async function attachScreen(page: Page, testInfo: TestInfo, name: string): Promise<void> {
    await testInfo.attach(name, {body: await page.screenshot({fullPage: true}), contentType: 'image/png'});
}

/** The Tools hub opens the Tool drawn by `componentKey`, on its wizard's first step. */
async function openPlanner(page: Page, componentKey: string, prefix: string): Promise<{code: string; planner: Locator}> {
    const code = await plannerToolCode(page, componentKey);
    // A full load: the stores of the session read the broker and the Assets created after the sign-in.
    await page.goto('/tools');
    const hub = page.getByTestId('tools-hub');
    await expect(hub).toBeVisible({timeout: PAGE_TIMEOUT_MS});
    await waitForSettled(hub, PAGE_TIMEOUT_MS);
    const card = hub.getByTestId(`tool-card-${code}`);
    await expect(card, 'the hub offers the Tool with its interface loaded').toHaveAttribute('data-interface-state', 'ready');
    await card.getByTestId('tool-open').click();
    await expect(page).toHaveURL(new RegExp(`/tools/${escapeRegExp(encodeURIComponent(code))}(?:[?#]|$)`), {timeout: PAGE_TIMEOUT_MS});
    const host = page.getByTestId('tool-host');
    await expect(host, 'the tool page settles on its interface').toHaveAttribute('data-state', 'ready', {timeout: PAGE_TIMEOUT_MS});
    await expect(host).toHaveAttribute('data-busy', 'false');
    const planner = host.getByTestId(prefix);
    await expect(planner).toHaveAttribute('data-view', 'wizard', {timeout: UI_TIMEOUT_MS});
    await expect(planner).toHaveAttribute('data-step', 'scenario');
    return {code, planner};
}

/** A disposable account, signed in on a phone screen, with every onboarding flow skipped. */
async function phoneAccount(page: Page, request: Parameters<typeof registerDisposableUser>[0], owned: Owned): Promise<void> {
    // Before anything mounts: the planner reads the screen's width when it is created.
    await page.setViewportSize(PHONE);
    const user = await registerDisposableUser(request, 'reb');
    owned.user = user;
    await prepareOnboardingAccount(page, user, []);
}

/** The draft's key of a copied Asset (planner/copies.ts, `domainAssetKey`). */
const draftKey = (asset: HeldAsset): string => `asset:${asset.id}`;

/**
 * The seed, then the wizard up to the Targets step, everything copied from LibreFolio: the targets typed, the broker's cash
 * as a target entry, a minimum and a maximum on every entry; ends on the preview answering the draft on screen.
 */
async function draftThroughTargets(page: Page, request: Parameters<typeof registerDisposableUser>[0], owned: Owned): Promise<{code: string; planner: Locator; assets: HeldAsset[]; cashKey: string}> {
    const {brokerId, assets} = await test.step('seed: a disposable account, two Assets with long names priced in the thousands, 510 000 EUR in all', async () => {
        await phoneAccount(page, request, owned);
        const suffix = uniqueSuffix();
        const brokerId = await createBroker(page, owned, `reb-phone-layout-broker-with-a-long-name-${suffix}`);
        const assets: HeldAsset[] = [];
        for (const position of POSITIONS) {
            const name = `REB phone layout deliberately long Asset name ${position.tag} ${suffix}`;
            const id = await createManualAsset(page, owned, name, CURRENCY);
            await seedDailyQuotes(page, id, position.price, CURRENCY, BUY_DAYS_AGO);
            assets.push({id, tag: position.tag, name, price: position.price, units: position.units, target: position.target, limits: position.limits});
        }
        await commitTransactions(
            page,
            [
                {broker_id: brokerId, type: 'DEPOSIT', date: daysAgoIso(DEPOSIT_DAYS_AGO), cash: {code: CURRENCY, amount: String(DEPOSIT)}, description: `reb-phone deposit ${suffix}`},
                ...assets.map((asset) => ({
                    broker_id: brokerId,
                    asset_id: asset.id,
                    type: 'BUY',
                    date: daysAgoIso(BUY_DAYS_AGO),
                    quantity: String(asset.units),
                    cash: {code: CURRENCY, amount: String(-asset.units * asset.price)},
                    description: `reb-phone purchase ${suffix}`,
                })),
            ],
            'commit the deposit and the two purchases',
        );
        return {brokerId, assets};
    });

    const {code, planner} = await test.step('the Tools hub opens the Rebalancer', async () => openPlanner(page, COMPONENT_KEY, PREFIX));

    await test.step('Scenario → Liquidity → Brokers → Assets → Routing: everything copied from LibreFolio', async () => {
        await chooseCurrency(planner.getByTestId(`${PREFIX}-scenario`), `${PREFIX}-scenario-currency`, CURRENCY);
        await continueTo(planner, PREFIX, 'liquidity');

        await planner.getByTestId(`${PREFIX}-liquidity-copy-open`).click();
        const cashDialog = page.getByTestId(`${PREFIX}-liquidity-copy`);
        await expect(cashDialog.getByTestId(`${PREFIX}-liquidity-copy-body`), 'the brokers the account owns were not read').toHaveAttribute('data-state', 'ready', {timeout: READ_TIMEOUT_MS});
        const brokerRow = cashDialog.locator(`[data-testid="${PREFIX}-liquidity-copy-broker"][data-broker-id="${brokerId}"]`);
        await expect(brokerRow, 'the account owns its broker: it may be copied').toHaveAttribute('data-selectable', 'true');
        await brokerRow.getByTestId(`${PREFIX}-liquidity-copy-check`).click();
        await expect(brokerRow).toHaveAttribute('data-selected', 'true');
        await cashDialog.getByTestId(`${PREFIX}-liquidity-copy-apply`).click();
        await expect(cashDialog).toHaveCount(0, {timeout: UI_TIMEOUT_MS});
        await expect(planner.locator(`[data-testid="${PREFIX}-cash"][data-origin="copied"]`), `the broker moved ${CURRENCY} only: one copied cash row`).toHaveCount(1, {timeout: UI_TIMEOUT_MS});
        await continueTo(planner, PREFIX, 'brokers');
        await continueTo(planner, PREFIX, 'assets');

        await planner.getByTestId(`${PREFIX}-owned-assets-open`).click();
        const assetDialog = page.getByTestId(`${PREFIX}-owned-assets`);
        const body = assetDialog.getByTestId(`${PREFIX}-owned-assets-body`);
        await expect(body, 'the positions of the account were not read').toHaveAttribute('data-state', 'ready', {timeout: READ_TIMEOUT_MS});
        for (const asset of assets) {
            await expect(body.locator(`[data-testid="${PREFIX}-owned-assets-asset"][data-asset-id="${asset.id}"]`), `${asset.name} is held: listed, and ticked`).toHaveAttribute('data-selected', 'true');
        }
        await assetDialog.getByTestId(`${PREFIX}-owned-assets-apply`).click();
        await expect(assetDialog).toHaveCount(0, {timeout: UI_TIMEOUT_MS});
        for (const asset of assets) {
            const card = planner.locator(`[data-testid="${PREFIX}-asset"][data-asset-key="${attr(draftKey(asset))}"]`);
            await expect(card, `${asset.name}: one card, keyed by its Asset`).toHaveCount(1, {timeout: UI_TIMEOUT_MS});
            await expect(card, 'its stored price was copied').toHaveAttribute('data-price', 'set', {timeout: READ_TIMEOUT_MS});
        }
        await expect(planner.getByTestId(`${PREFIX}-assets`)).toHaveAttribute('data-busy', 'false', {timeout: READ_TIMEOUT_MS});
        await continueTo(planner, PREFIX, 'routing');
        for (const asset of assets) {
            await expect(planner.locator(`[data-testid="${PREFIX}-route"][data-asset-key="${attr(draftKey(asset))}"]`), `${asset.name}: one route, ready`).toHaveAttribute('data-ready', 'true');
        }
        await continueTo(planner, PREFIX, 'targets');
    });

    const cashKey = await test.step('Targets: the targets, the broker’s cash as an entry of its own, a minimum and a maximum on every entry', async () => {
        const targets = planner.getByTestId(`${PREFIX}-targets`);
        for (const asset of assets) {
            const input = targets.locator(`[data-testid="${PREFIX}-target"][data-asset-key="${attr(draftKey(asset))}"]`).getByTestId(`${PREFIX}-target-input`);
            await input.fill(asset.target);
            await expect(input).toHaveValue(asset.target);
        }

        await targets.getByTestId(`${PREFIX}-cash-entry-add`).click();
        const dialog = page.getByTestId(`${PREFIX}-cash-entry-dialog`);
        const choice = dialog.locator(`[data-testid="${PREFIX}-cash-entry-choice"][data-currency="${CURRENCY}"]`);
        await expect(choice, `the account's one broker moved ${CURRENCY}: one choice`).toHaveCount(1, {timeout: UI_TIMEOUT_MS});
        const brokerKey = await choice.getAttribute('data-broker-key');
        if (!brokerKey) throw new Error('The cash entry choice names no broker key');
        await choice.click();
        await expect(dialog).toHaveCount(0, {timeout: UI_TIMEOUT_MS});
        // The draft's key of a cash entry (draft.svelte.ts, `cashEntryKey`).
        const cashKey = `cash-entry:${brokerKey}:${CURRENCY}`;

        for (const [key, limits] of [...assets.map((asset) => [draftKey(asset), asset.limits] as const), [cashKey, CASH_LIMITS] as const]) {
            const cell = targets.locator(`[data-testid="${PREFIX}-limit"][data-asset-key="${attr(key)}"]`);
            await expect(cell, `${key}: its row, with its limits`).toHaveCount(1, {timeout: UI_TIMEOUT_MS});
            for (const side of SIDES) {
                const input = cell.getByTestId(`${PREFIX}-limit-${side}`);
                await input.fill(limits[side]);
                await expect(input).toHaveValue(limits[side]);
            }
        }
        await expect(planner.getByTestId(`${PREFIX}-targets-control`), 'the targets add up to 100% (the cash entry counts 0)').toHaveAttribute('data-state', 'balanced');
        await expect(targets, 'the preview answers the draft typed').toHaveAttribute('data-preview', 'ready', {timeout: READ_TIMEOUT_MS});
        await expect(targets).toHaveAttribute('data-stale', 'false');
        await expect(targets.getByTestId(`${PREFIX}-targets-limits-problems`), 'the limits are loose: no check before the calculation applies').toHaveCount(0);
        return cashKey;
    });
    return {code, planner, assets, cashKey};
}

test.describe('Portfolio rebalancer on a phone (S9)', () => {
    test(`the targets step: no table and no page scrolls sideways at ${PHONE.width} px`, async ({page, request, owned}, testInfo) => {
        test.setTimeout(180_000);
        const {planner, assets, cashKey} = await draftThroughTargets(page, request, owned);
        const step = planner.getByTestId(`${PREFIX}-step`);
        await expect(step).toHaveAttribute('data-step', 'targets');
        const named: Named[] = [
            {
                label: 'targets',
                selector: byTestId(`${PREFIX}-targets-table`),
                rows: (container) => [...assets.map((asset) => container.locator(`[data-testid="${PREFIX}-limit"][data-asset-key="${attr(draftKey(asset))}"]`)), container.locator(`[data-testid="${PREFIX}-limit"][data-asset-key="${attr(cashKey)}"]`)],
            },
        ];
        const measured = await measure(page, step, named);
        await attachScreen(page, testInfo, 'rebalancer-targets-phone');
        expectFits(measured, 'the targets step');
    });

    test(`the strategy step: the page does not scroll sideways at ${PHONE.width} px, «Maximum acceptable cost» scrolls inside its card`, async ({page, request, owned}, testInfo) => {
        test.setTimeout(180_000);
        const {planner} = await draftThroughTargets(page, request, owned);
        const step = await continueTo(planner, PREFIX, 'strategy');
        await expect(planner.locator(`[data-testid="${PREFIX}-strategy-card"][data-strategy="invest_only"]`), '«Invest only»').toHaveAttribute('data-selected', 'true');
        // «Maximum acceptable cost» is drawn from the preview's total: measured once the preview answers the draft on screen.
        const fidelity = step.getByTestId(`${PREFIX}-fidelity`);
        await expect(fidelity, 'the preview answers the draft').toHaveAttribute('data-preview', 'ready', {timeout: READ_TIMEOUT_MS});
        await expect(fidelity).toHaveAttribute('data-stale', 'false');
        await expect(fidelity.getByTestId(`${PREFIX}-fidelity-reason`), 'the table is drawn, not a line saying why it is not').toHaveCount(0);
        await expect(fidelity.getByTestId(`${PREFIX}-fidelity-total`), 'the line above the table names the total').toBeVisible();
        const named: Named[] = [
            {
                label: 'fidelity',
                selector: byTestId(`${PREFIX}-fidelity`),
                rows: (container) => ['misplaced', 'cost_aware', 'balanced', 'faithful'].map((level) => container.locator(`[data-testid="${PREFIX}-fidelity-cell"][data-level="${level}"][data-row="0"]`)),
            },
        ];
        const measured = await measure(page, step, named);
        await attachScreen(page, testInfo, 'rebalancer-strategy-phone');
        expectFits(measured, 'the strategy step');
    });

    test(`the review step: no table and no page scrolls sideways at ${PHONE.width} px`, async ({page, request, owned}, testInfo) => {
        test.setTimeout(180_000);
        const {planner} = await draftThroughTargets(page, request, owned);
        await continueTo(planner, PREFIX, 'strategy');
        const step = await continueTo(planner, PREFIX, 'review');
        const review = step.getByTestId(`${PREFIX}-review`);
        await expect(review.getByTestId(`${PREFIX}-review-problems`), 'the draft is complete').toHaveCount(0);
        // «Calculation data» is folded: opened, so its table is measured too.
        const toggle = review.getByTestId(`${PREFIX}-review-facts-toggle`);
        if ((await toggle.getAttribute('aria-expanded')) !== 'true') await toggle.click();
        await expect(toggle).toHaveAttribute('aria-expanded', 'true');
        const named: Named[] = [
            {label: 'review-sections', selector: byTestId(`${PREFIX}-review-sections`), rows: (container) => [container.locator('tbody tr[data-row-id="targets"]')]},
            {label: 'review-facts', selector: byTestId(`${PREFIX}-review-facts`), rows: anyRow},
        ];
        const measured = await measure(page, step, named);
        await attachScreen(page, testInfo, 'rebalancer-review-phone');
        expectFits(measured, 'the review step');
    });

    test(`the «Invest only» plan: the page does not scroll sideways at ${PHONE.width} px, the wide tables scroll inside their card`, async ({page, request, owned}, testInfo) => {
        test.setTimeout(240_000);
        const {code, planner} = await draftThroughTargets(page, request, owned);
        await continueTo(planner, PREFIX, 'strategy');
        await continueTo(planner, PREFIX, 'review');

        const result = await test.step('Review → «Calculate plan»: the answer is a plan', async () => {
            const review = planner.getByTestId(`${PREFIX}-review`);
            await expect(review.getByTestId(`${PREFIX}-review-problems`), 'the draft is complete').toHaveCount(0);
            const calculate = review.getByTestId(`${PREFIX}-calculate`);
            await expect(calculate).toBeEnabled();
            const computed = await captureCompute<RebalancerAsk>(page);
            await calculate.click();
            const ask = await computed.ask();
            const {answer} = streamFrom<RebalancerResult>(await computed.answer(), `POST ${TOOLS_COMPUTE_STREAM_PATH}`);
            expect(
                ask.items.map((item) => item.tool_code),
                'one calculation, by the tool the hub opened',
            ).toEqual([code]);
            const [item] = ask.items;
            expect(item.parameters.operation, 'a plan, not a preview').toBe('plan');
            expect(item.parameters.policy, '«Invest only»').toBe('invest_only');
            const outcome = answer.results.find((candidate) => candidate.correlation_id === item.correlation_id);
            if (outcome?.status !== 'success' || !outcome.result) throw new Error(`The tool did not answer the calculation with a result: ${JSON.stringify(outcome ?? answer)}`);
            // The precondition, on the answer first: a plan with orders, or the tables measured are not the plan's.
            const found = outcome.result;
            if (found.result_state !== 'ready_incumbent' || !found.primary_solution || found.primary_solution.order_rows.length === 0) {
                throw new Error(`The seed must be revised: the loose limits must leave a plan with orders (ready_incumbent); the answer is ${found.result_state} (stop ${found.stop_reason}), issues ${JSON.stringify(found.issues)}`);
            }
            return {...found, primary_solution: found.primary_solution};
        });
        const solution = result.primary_solution;

        const view = planner.getByTestId(`${PREFIX}-result`);
        await expect(planner, 'the calculation must end').toHaveAttribute('data-busy', 'false', {timeout: CALCULATION_TIMEOUT_MS});
        await expect(planner).toHaveAttribute('data-view', 'result');
        await expect(view).toHaveAttribute('data-state', result.result_state);
        await expect(view, 'the result describes the draft on screen').toHaveAttribute('data-stale', 'false');
        const section = (id: string): Locator => view.locator(`[data-testid="${PREFIX}-result-section"][data-section="${id}"]`);

        const allocation: Named = {
            label: 'allocation',
            selector: byTestId(`${PREFIX}-allocation-table`),
            rows: (container) => solution.asset_rows.map((row) => container.locator(`tbody tr[data-row-id="${attr(row.asset_id)}"]`)),
        };
        const brokers = [...new Set(solution.order_rows.map((order) => order.broker_id))];
        const orders: Named[] = brokers.map((broker) => ({
            label: `plan-orders ${broker}`,
            selector: byTestId(`${PREFIX}-plan-orders`, `[data-broker="${attr(broker)}"]`),
            rows: (container) => solution.order_rows.filter((order) => order.broker_id === broker).map((order) => container.locator(`tbody tr[data-row-id="${attr(order.order_id)}"]`)),
        }));

        await test.step('as it opens: the allocation and the operational plan', async () => {
            for (const id of ['allocation', 'plan']) await expect(section(id), `${id} opens by default`).toHaveAttribute('data-open', 'true');
            const measured = await measure(page, view, [allocation, ...orders]);
            await attachScreen(page, testInfo, 'rebalancer-plan-phone');
            expectFits(measured, 'the plan as it opens');
        });

        await test.step('every section open: the balances per broker and the solver stages too', async () => {
            const toggleAll = view.getByTestId(`${PREFIX}-result-toggle-all`);
            const ids = ['allocation', 'plan', 'exposures', 'ledger', 'proof'];
            // «Expand all» opens every section while one is closed; it closes them all once every one is open.
            const allOpen = async () => (await Promise.all(ids.map((id) => section(id).getAttribute('data-open')))).every((open) => open === 'true');
            if (!(await allOpen())) await toggleAll.click();
            for (const id of ids) await expect(section(id), `${id} is open`).toHaveAttribute('data-open', 'true');
            const named: Named[] = [
                allocation,
                ...orders,
                {label: 'ledger', selector: byTestId(`${PREFIX}-ledger`), rows: (container) => solution.ledger_rows.map((row) => container.locator(`tbody tr[data-row-id="${attr(`${row.broker_id}|${row.currency}`)}"]`))},
                {label: 'solver-stages', selector: byTestId(`${PREFIX}-solver-stages`), rows: anyRow},
            ];
            const measured = await measure(page, view, named);
            await attachScreen(page, testInfo, 'rebalancer-plan-expanded-phone');
            expectFits(measured, 'the plan with every section open');
        });
    });

    test(`the sales: the tax step, the plan, one sale’s detail and «Taxes of the plan» fit ${PHONE.width} px, the wide tables scroll inside their card`, async ({page, request, owned}, testInfo) => {
        test.setTimeout(240_000);
        // Before anything mounts: the planner reads the screen's width when it is created.
        await page.setViewportSize(PHONE);
        const seeded = await seedSales(page, request, owned, 'administered');
        const {code, planner} = await openRebalancer(page);
        await walkToTargets(page, planner, seeded);
        await continueToTax(planner);
        await oneBasket(page, planner, seeded);

        await test.step('the tax step, with «Custom»', async () => {
            const taxAssets: Named = {label: 'tax-assets', selector: byTestId(`${PREFIX}-tax-assets`), rows: anyRow};
            const measured = await measure(page, planner, [taxAssets]);
            await attachScreen(page, testInfo, 'rebalancer-tax-phone');
            expectFits(measured, 'the tax step');
        });

        await continueTo(planner, PREFIX, 'review');
        type Sales = {result_state: string; issues: unknown[]; primary_solution?: {asset_rows: Array<{asset_id: string}>; order_rows: Array<{kind: string; order_id: string; broker_id: string}>}};
        const {since, result} = await calculate<{operation: string}, Sales>(page, planner, code);
        const sales = result.primary_solution?.order_rows.filter((order) => order.kind === 'sell') ?? [];
        if (result.result_state !== 'ready_incumbent' || sales.length === 0) throw new Error(`The seed must be revised: a plan with sales was expected, the answer is ${result.result_state}, issues ${JSON.stringify(result.issues)}`);
        const view = await settledOn(page, planner, since, result.result_state);
        const [sale] = sales;
        const salesBlocks: Named[] = [...new Set(sales.map((order) => order.broker_id))].map((broker) => ({
            label: `plan-sales ${broker}`,
            selector: byTestId(`${PREFIX}-plan-sales`, `[data-broker="${attr(broker)}"]`),
            rows: (container) => sales.filter((order) => order.broker_id === broker).map((order) => container.locator(`tbody tr[data-row-id="${attr(order.order_id)}"]`)),
        }));
        const taxes: Named = {label: 'taxes', selector: byTestId(`${PREFIX}-taxes`), rows: anyRow};
        // Every table on screen is measured, so each is named: the allocation and, per Broker, the purchases the sales pay for.
        const allocation: Named = {
            label: 'allocation',
            selector: byTestId(`${PREFIX}-allocation-table`),
            rows: (container) => (result.primary_solution?.asset_rows ?? []).map((row) => container.locator(`tbody tr[data-row-id="${attr(row.asset_id)}"]`)),
        };
        const buys = result.primary_solution?.order_rows.filter((order) => order.kind !== 'sell') ?? [];
        const buyBlocks: Named[] = [...new Set(buys.map((order) => order.broker_id))].map((broker) => ({
            label: `plan-orders ${broker}`,
            selector: byTestId(`${PREFIX}-plan-orders`, `[data-broker="${attr(broker)}"]`),
            rows: (container) => buys.filter((order) => order.broker_id === broker).map((order) => container.locator(`tbody tr[data-row-id="${attr(order.order_id)}"]`)),
        }));

        await test.step('the plan with its sales, and «Taxes of the plan»', async () => {
            for (const id of ['plan', 'taxes']) await expect(view.locator(`[data-testid="${PREFIX}-result-section"][data-section="${id}"]`), `${id} opens by default`).toHaveAttribute('data-open', 'true');
            const measured = await measure(page, view, [allocation, ...salesBlocks, ...buyBlocks, taxes]);
            await attachScreen(page, testInfo, 'rebalancer-sales-phone');
            expectFits(measured, 'the plan with sales');
        });

        await test.step('one sale’s detail', async () => {
            await view
                .locator(`[data-testid="${PREFIX}-plan-sales"][data-broker="${attr(sale.broker_id)}"] tr[data-row-id="${attr(sale.order_id)}"]`)
                .getByTestId(`${PREFIX}-plan-sale-gain`)
                .click();
            const detail = page.getByTestId(`${PREFIX}-order-detail`);
            await expect(detail.getByTestId(`${PREFIX}-order-detail-facts`)).toHaveAttribute('data-kind', 'sell', {timeout: UI_TIMEOUT_MS});
            const box = await detail.evaluate((element) => {
                const rect = element.getBoundingClientRect();
                return {left: rect.left, right: rect.right, page: document.documentElement.scrollWidth - document.documentElement.clientWidth};
            });
            await attachScreen(page, testInfo, 'rebalancer-sale-detail-phone');
            expect(box.page, 'the page does not scroll sideways under the dialog').toBeLessThanOrEqual(0);
            expect(box.left, 'the dialog starts inside the screen').toBeGreaterThanOrEqual(-0.5);
            expect(box.right, 'the dialog ends inside the screen').toBeLessThanOrEqual(PHONE.width + 0.5);
        });
    });

    for (const tool of PLANNERS) {
        test(`the Assets step of the ${tool.name}: the search and its «?» take the row, «Your Assets» and «Manual Asset» half and half under it (N6)`, async ({page, request, owned}, testInfo) => {
            test.setTimeout(120_000);
            await phoneAccount(page, request, owned);
            const {planner} = await openPlanner(page, tool.componentKey, tool.prefix);

            // Straight to the Assets step from the «Steps» list (StepNav.svelte: every step may be chosen).
            const nav = planner.getByTestId(`${tool.prefix}-nav`);
            await expect(nav, 'a phone shows the compact step list').toHaveAttribute('data-variant', 'compact');
            const navToggle = nav.getByTestId(`${tool.prefix}-nav-toggle`);
            if ((await navToggle.getAttribute('aria-expanded')) !== 'true') await navToggle.click();
            await expect(navToggle).toHaveAttribute('aria-expanded', 'true');
            await nav.locator(`[data-testid="${tool.prefix}-nav-step"][data-step="assets"]`).click();
            await expect(planner).toHaveAttribute('data-step', 'assets');
            await expect(navToggle, 'the list closes on a choice').toHaveAttribute('aria-expanded', 'false');

            const assets = planner.getByTestId(`${tool.prefix}-assets`);
            const ids = {search: `${tool.prefix}-asset-search`, help: `${tool.prefix}-assets-auto-help`, owned: `${tool.prefix}-owned-assets-open`, manual: `${tool.prefix}-asset-add`};
            for (const id of Object.values(ids)) await expect(assets.getByTestId(id), `${id} is on screen`).toBeVisible({timeout: UI_TIMEOUT_MS});
            await page.evaluate(async () => {
                await document.fonts.ready;
            });

            type Box = {left: number; right: number; top: number; bottom: number; width: number};
            const boxes = await assets.evaluate((root, testIds) => {
                const box = (element: Element | null | undefined): Box | null => {
                    if (!element) return null;
                    const rect = element.getBoundingClientRect();
                    return {left: rect.left, right: rect.right, top: rect.top, bottom: rect.bottom, width: rect.width};
                };
                const one = (testId: string) => root.querySelector(`[data-testid="${testId}"]`);
                const owned = one(testIds.owned);
                return {
                    step: box(root),
                    search: box(one(testIds.search)),
                    help: box(one(testIds.help)),
                    owned: box(owned),
                    manual: box(one(testIds.manual)),
                    buttonRow: box(owned?.parentElement),
                };
            }, ids);
            const report = JSON.stringify({project: testInfo.project.name, tool: tool.name, viewport: page.viewportSize(), boxes});
            console.log(`N6 boxes ${report}`);
            await testInfo.attach(`${tool.prefix}-assets-search-row`, {body: report, contentType: 'application/json'});
            await attachScreen(page, testInfo, `${tool.prefix}-assets-phone`);

            const {step, search, help, owned: yours, manual, buttonRow} = boxes;
            if (!step || !search || !help || !yours || !manual || !buttonRow) throw new Error(`An element of the Assets row is missing: ${report}`);
            const near = (value: number, expected: number, what: string) => expect(Math.abs(value - expected), `${what}: ${value} against ${expected}; ${report}`).toBeLessThanOrEqual(1);

            // The search field and its «?» take the whole row: the field from the left edge, the «?» at the right one.
            near(search.left, step.left, 'the search starts at the left edge of the step');
            near(help.right, step.right, 'the «?» of the search ends at the right edge of the step');
            expect(help.top < search.bottom && help.bottom > search.top, `the «?» sits on the search's line; ${report}`).toBe(true);
            expect(help.left, `the «?» follows the search; ${report}`).toBeGreaterThanOrEqual(search.right);
            // The two buttons under it, side by side, half and half, across the whole row.
            expect(Math.min(yours.top, manual.top), `the buttons go under the search; ${report}`).toBeGreaterThanOrEqual(Math.max(search.bottom, help.bottom));
            near(yours.top, manual.top, 'the two buttons on one line');
            expect(manual.left, `«Manual Asset» to the right of «Your Assets»; ${report}`).toBeGreaterThan(yours.right);
            near(yours.width, manual.width, 'half and half: the two widths');
            near(yours.left, step.left, '«Your Assets» starts at the left edge');
            near(manual.right, step.right, '«Manual Asset» ends at the right edge');
        });
    }
});
