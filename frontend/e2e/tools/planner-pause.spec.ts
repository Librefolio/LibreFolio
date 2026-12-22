/**
 * The planner's pause: «Keep searching» or «This is fine» (lot PN-P3 of release 1.5), on the portfolio Rebalancer.
 *
 * A search that ends its round with a plan not proven the best shows the plan and waits for an answer. The user searches
 * on, or keeps it. The scenario is the small one of `rebalancer-invest-only.spec.ts` — a disposable account, two priced
 * positions and free cash, copied from LibreFolio, «Invest only» — and the real engine computes it. It proves that plan at
 * once, so the pause itself is staged on the engine's answer: see `fixtures/plannerPause.ts` for what is real and what is not.
 *
 * Asserted, through `data-testid`s and published states, never a text:
 *   1. the pause shows the plan, whole, with its margin; «Keep searching» sends `continue` for that calculation, the panel
 *      of the second round says that the plan stays, and the round's result takes its place with its two rounds;
 *   2. «This is fine» sends `enough`, closes the stream and leaves the plan on screen, with the focus on its title;
 *   3. at 375 px neither the pause nor the panel of a further round scrolls the page sideways, and both buttons are
 *      reached and pressed from the keyboard.
 *
 * Ownership and cleanup: `fixtures/plannerSeed.ts`. Offline: database reads and a local solver.
 */

import {expect, type Locator, type Page} from '../fixtures/playwright';
import {eventSeq, waitForEvent, waitForSettled} from '../fixtures/app-events';
import {daysAgoIso} from '../fixtures/dates';
import {prepareOnboardingAccount, registerDisposableUser} from '../fixtures/onboarding-accounts';
import {measureSidewaysOverflow} from '../fixtures/phone-overflow';
import {attr, CALCULATION_TIMEOUT_MS, escapeRegExp, printed, UI_TIMEOUT_MS} from '../fixtures/plannerCompute';
import {holdCompute, PAUSED_MARGIN, type PausedCompute, type pausedLines} from '../fixtures/plannerPause';
import {chooseCurrency, commitTransactions, continueTo, createBroker, createManualAsset, type Owned, PAGE_TIMEOUT_MS, plannerTest as test, plannerToolCode, READ_TIMEOUT_MS, seedDailyQuotes} from '../fixtures/plannerSeed';
import {uniqueSuffix} from '../fixtures/unique';

const PHONE = {width: 375, height: 812};

/** The Rebalancer's interface key (registry.ts), test id prefix and event (planner/profile.ts). */
const COMPONENT_KEY = 'portfolio-rebalancer';
const PREFIX = 'rebalancer-planner';
const COMPLETED_EVENT = 'tool.rebalancer-plan.completed';

/** The scenario of S6 (`rebalancer-invest-only.spec.ts`): the free cash is a fifth of the whole, so the plan buys. */
const CURRENCY = 'EUR';
const POSITIONS = [
    {tag: 'A', price: 100, units: 30, target: '40'},
    {tag: 'B', price: 50, units: 40, target: '60'},
] as const;
const CASH = 1250;
const DEPOSIT = CASH + POSITIONS.reduce((sum, position) => sum + position.price * position.units, 0);
const BUY_DAYS_AGO = 10;
const DEPOSIT_DAYS_AGO = 12;

/** «4.25» as the screen prints it, whatever the locale's separators. */
const MARGIN_DIGITS = PAUSED_MARGIN.amount.replace(/\D/g, '');

type Paused = {planner: Locator; view: Locator; compute: PausedCompute; lines: ReturnType<typeof pausedLines>; since: number};

/** The seed, the wizard, «Calculate plan», then the end of the first round: the plan on screen, the search paused. */
async function pausedPlan(page: Page, request: Parameters<typeof registerDisposableUser>[0], owned: Owned): Promise<Paused> {
    const {brokerId, assets} = await test.step('seed: a disposable account holding two priced positions and a fifth of its wealth in cash', async () => {
        const user = await registerDisposableUser(request, 'reb');
        owned.user = user;
        await prepareOnboardingAccount(page, user, []);
        const suffix = uniqueSuffix();
        const brokerId = await createBroker(page, owned, `reb-pause-broker-${suffix}`);
        const assets: Array<{id: number; name: string; target: string; units: number; price: number}> = [];
        for (const position of POSITIONS) {
            const name = `REB pause ${position.tag} ${suffix}`;
            const id = await createManualAsset(page, owned, name, CURRENCY);
            await seedDailyQuotes(page, id, position.price, CURRENCY, BUY_DAYS_AGO);
            assets.push({id, name, target: position.target, units: position.units, price: position.price});
        }
        await commitTransactions(
            page,
            [
                {broker_id: brokerId, type: 'DEPOSIT', date: daysAgoIso(DEPOSIT_DAYS_AGO), cash: {code: CURRENCY, amount: String(DEPOSIT)}, description: `reb-pause deposit ${suffix}`},
                ...assets.map((asset) => ({
                    broker_id: brokerId,
                    asset_id: asset.id,
                    type: 'BUY',
                    date: daysAgoIso(BUY_DAYS_AGO),
                    quantity: String(asset.units),
                    cash: {code: CURRENCY, amount: String(-asset.units * asset.price)},
                    description: `reb-pause purchase ${suffix}`,
                })),
            ],
            'commit the deposit and the two purchases',
        );
        return {brokerId, assets};
    });

    // Before the full load that opens the hub: the wrapper is there from that navigation on.
    const compute = await holdCompute(page);

    const planner = await test.step('the Tools hub opens the Rebalancer', async () => {
        const code = await plannerToolCode(page, COMPONENT_KEY);
        await page.goto('/tools');
        const hub = page.getByTestId('tools-hub');
        await expect(hub).toBeVisible({timeout: PAGE_TIMEOUT_MS});
        await waitForSettled(hub, PAGE_TIMEOUT_MS);
        const card = hub.getByTestId(`tool-card-${code}`);
        await expect(card).toHaveAttribute('data-interface-state', 'ready');
        await card.getByTestId('tool-open').click();
        await expect(page).toHaveURL(new RegExp(`/tools/${escapeRegExp(encodeURIComponent(code))}(?:[?#]|$)`), {timeout: PAGE_TIMEOUT_MS});
        const host = page.getByTestId('tool-host');
        await expect(host).toHaveAttribute('data-state', 'ready', {timeout: PAGE_TIMEOUT_MS});
        const planner = host.getByTestId(PREFIX);
        await expect(planner).toHaveAttribute('data-step', 'scenario', {timeout: UI_TIMEOUT_MS});
        return planner;
    });

    await test.step('the wizard: everything copied from LibreFolio, the targets typed, «Invest only»', async () => {
        await chooseCurrency(planner.getByTestId(`${PREFIX}-scenario`), `${PREFIX}-scenario-currency`, CURRENCY);
        await continueTo(planner, PREFIX, 'liquidity');

        await planner.getByTestId(`${PREFIX}-liquidity-copy-open`).click();
        const cashDialog = page.getByTestId(`${PREFIX}-liquidity-copy`);
        await expect(cashDialog.getByTestId(`${PREFIX}-liquidity-copy-body`)).toHaveAttribute('data-state', 'ready', {timeout: READ_TIMEOUT_MS});
        const brokerRow = cashDialog.locator(`[data-testid="${PREFIX}-liquidity-copy-broker"][data-broker-id="${brokerId}"]`);
        await brokerRow.getByTestId(`${PREFIX}-liquidity-copy-check`).click();
        await expect(brokerRow).toHaveAttribute('data-selected', 'true');
        await cashDialog.getByTestId(`${PREFIX}-liquidity-copy-apply`).click();
        await expect(cashDialog).toHaveCount(0, {timeout: UI_TIMEOUT_MS});
        await expect(planner.locator(`[data-testid="${PREFIX}-cash"][data-origin="copied"]`)).toHaveCount(1, {timeout: UI_TIMEOUT_MS});
        await continueTo(planner, PREFIX, 'brokers');
        await continueTo(planner, PREFIX, 'assets');

        await planner.getByTestId(`${PREFIX}-owned-assets-open`).click();
        const assetDialog = page.getByTestId(`${PREFIX}-owned-assets`);
        const body = assetDialog.getByTestId(`${PREFIX}-owned-assets-body`);
        await expect(body).toHaveAttribute('data-state', 'ready', {timeout: READ_TIMEOUT_MS});
        for (const asset of assets) await expect(body.locator(`[data-testid="${PREFIX}-owned-assets-asset"][data-asset-id="${asset.id}"]`), `${asset.name} is held: listed, and ticked`).toHaveAttribute('data-selected', 'true');
        await assetDialog.getByTestId(`${PREFIX}-owned-assets-apply`).click();
        await expect(assetDialog).toHaveCount(0, {timeout: UI_TIMEOUT_MS});
        for (const asset of assets) await expect(planner.locator(`[data-testid="${PREFIX}-asset"][data-asset-key="${attr(`asset:${asset.id}`)}"]`)).toHaveAttribute('data-price', 'set', {timeout: READ_TIMEOUT_MS});
        await expect(planner.getByTestId(`${PREFIX}-assets`)).toHaveAttribute('data-busy', 'false', {timeout: READ_TIMEOUT_MS});
        await continueTo(planner, PREFIX, 'routing');
        await continueTo(planner, PREFIX, 'targets');

        const targets = planner.getByTestId(`${PREFIX}-targets`);
        for (const asset of assets) {
            const input = targets.locator(`[data-testid="${PREFIX}-target"][data-asset-key="${attr(`asset:${asset.id}`)}"]`).getByTestId(`${PREFIX}-target-input`);
            await input.fill(asset.target);
            await expect(input).toHaveValue(asset.target);
        }
        await expect(planner.getByTestId(`${PREFIX}-targets-control`)).toHaveAttribute('data-state', 'balanced');
        await continueTo(planner, PREFIX, 'strategy');
        await expect(planner.locator(`[data-testid="${PREFIX}-strategy-card"][data-strategy="invest_only"]`)).toHaveAttribute('data-selected', 'true');
        await continueTo(planner, PREFIX, 'review');
    });

    return test.step('«Calculate plan»: the first round ends on a plan not proven, and the search waits', async () => {
        const calculate = planner.getByTestId(`${PREFIX}-calculate`);
        await expect(calculate).toBeEnabled();
        const since = await eventSeq(page);
        await calculate.click();
        const lines = await compute.answered(CALCULATION_TIMEOUT_MS);
        expect(await compute.state(), 'the page can answer a pause, and says so').toEqual({pausable: true, aborted: false});
        await compute.send([lines.search(1, 3), lines.round]);

        await expect(planner, 'a pause is not a wait').toHaveAttribute('data-busy', 'false', {timeout: UI_TIMEOUT_MS});
        await expect(planner).toHaveAttribute('data-state', 'ready_incumbent');
        const view = planner.getByTestId(`${PREFIX}-result`);
        await expect(view).toHaveAttribute('data-paused', 'true');
        await expect(view).toHaveAttribute('data-round', '1');
        await waitForEvent(page, COMPLETED_EVENT, {since, timeout: UI_TIMEOUT_MS});
        await expect(view.getByTestId(`${PREFIX}-allocation-table`), 'the plan is there, whole').toBeVisible();
        await expect(view.getByTestId(`${PREFIX}-pause`)).toBeVisible();
        expect(printed(await view.getByTestId(`${PREFIX}-pause-margin`).textContent()).digits, 'the margin is the round’s').toBe(MARGIN_DIGITS);
        return {planner, view, compute, lines, since};
    });
}

/** Moves the focus with Tab until it is on `target`; at most `most` presses, then fails. */
async function tabTo(page: Page, target: Locator, most = 8): Promise<void> {
    for (let press = 0; press < most; press += 1) {
        await page.keyboard.press('Tab');
        if (await target.evaluate((element) => element === document.activeElement)) return;
    }
    await expect(target, `not reached with ${most} presses of Tab`).toBeFocused();
}

/** The page fits the screen, and the whole button is inside it. */
async function fits(page: Page, button: Locator, what: string): Promise<void> {
    await page.evaluate(async () => {
        await document.fonts.ready;
    });
    const measured = await measureSidewaysOverflow(page);
    expect(measured.over, `${what}: the page's sideways overflow at ${PHONE.width} px; ${JSON.stringify(measured.offenders)}`).toBeLessThanOrEqual(1);
    const box = await button.boundingBox();
    if (!box) throw new Error(`${what}: the button has no box`);
    expect(box.x, `${what}: the button starts on screen`).toBeGreaterThanOrEqual(0);
    expect(box.x + box.width, `${what}: the button ends on screen`).toBeLessThanOrEqual(PHONE.width);
}

test.describe('Planner — a search that pauses', () => {
    test('keep searching: the second round keeps the plan on hand, then its result takes its place', async ({page, request, owned}) => {
        test.setTimeout(180_000);
        const {planner, view, compute, lines} = await pausedPlan(page, request, owned);

        await view.getByTestId(`${PREFIX}-pause-continue`).click();
        const busy = planner.getByTestId(`${PREFIX}-busy`);
        await expect(busy, 'the search goes on').toHaveAttribute('data-round', '2', {timeout: UI_TIMEOUT_MS});
        expect(compute.answers).toEqual([{executionId: lines.executionId, answer: 'continue'}]);
        await expect(planner).toHaveAttribute('data-busy', 'true');
        await expect.poll(async () => printed(await busy.getByTestId(`${PREFIX}-busy-kept`).textContent()).digits, {message: 'the plan already found stays, with its margin'}).toBe(MARGIN_DIGITS);

        const since = await eventSeq(page);
        await compute.send([lines.search(2, 3)]);
        await expect(busy.getByTestId(`${PREFIX}-busy-phase`)).toHaveAttribute('data-progress-phase', 'search');
        await compute.send([lines.result(2)], {last: true});

        await expect(planner).toHaveAttribute('data-busy', 'false', {timeout: UI_TIMEOUT_MS});
        await waitForEvent(page, COMPLETED_EVENT, {since, timeout: UI_TIMEOUT_MS});
        await expect(view).toHaveAttribute('data-round', '2');
        await expect(view).toHaveAttribute('data-paused', 'false');
        await expect(view.locator(`[data-testid="${PREFIX}-kpi-compute-row"][data-row="rounds"] dd`)).toHaveText('2');
        await expect(view.getByTestId(`${PREFIX}-pause`)).toHaveCount(0);
        await expect(view.getByTestId(`${PREFIX}-pause-closed`), 'it ended by itself: there is no reason to give').toHaveCount(0);
        expect(compute.answers, 'one question, one answer').toHaveLength(1);
    });

    test('this is fine: the plan stays, the calculation is closed', async ({page, request, owned}) => {
        test.setTimeout(180_000);
        const {planner, view, compute, lines} = await pausedPlan(page, request, owned);

        await view.getByTestId(`${PREFIX}-pause-accept`).click();
        await expect(view.getByTestId(`${PREFIX}-pause`)).toHaveCount(0, {timeout: UI_TIMEOUT_MS});
        await expect.poll(async () => (await compute.state()).aborted, {message: 'nobody reads the stream any more: it is closed', timeout: UI_TIMEOUT_MS}).toBe(true);
        expect(compute.answers).toEqual([{executionId: lines.executionId, answer: 'enough'}]);

        await expect(planner).toHaveAttribute('data-busy', 'false');
        await expect(planner, 'the plan, not a stopped calculation').toHaveAttribute('data-state', 'ready_incumbent');
        await expect(view).toHaveAttribute('data-paused', 'false');
        await expect(view.getByTestId(`${PREFIX}-allocation-table`)).toBeVisible();
        await expect(view.getByTestId(`${PREFIX}-pause-closed`), 'the user knows why: no line says it').toHaveCount(0);
        await expect(page.locator(`#${PREFIX}-result-title`), 'the buttons are gone: the focus is on the plan').toBeFocused();
    });

    test(`at ${PHONE.width} px nothing scrolls the page sideways, and the keyboard reaches both buttons`, async ({page, request, owned}) => {
        test.setTimeout(180_000);
        // Before anything mounts: the planner reads the screen's width when it is created.
        await page.setViewportSize(PHONE);
        const {planner, view, compute} = await pausedPlan(page, request, owned);

        const [proceed, accept] = [view.getByTestId(`${PREFIX}-pause-continue`), view.getByTestId(`${PREFIX}-pause-accept`)];
        await fits(page, proceed, '«Keep searching»');
        await fits(page, accept, '«This is fine»');
        // From the header's last button, the way a user of the keyboard comes down the page.
        await view.getByTestId(`${PREFIX}-recalculate`).focus();
        await tabTo(page, proceed);
        await tabTo(page, accept);
        await page.keyboard.press('Shift+Tab');
        await expect(proceed).toBeFocused();
        await page.keyboard.press('Enter');

        const busy = planner.getByTestId(`${PREFIX}-busy`);
        await expect(busy).toHaveAttribute('data-round', '2', {timeout: UI_TIMEOUT_MS});
        const enough = busy.getByTestId(`${PREFIX}-busy-stop`);
        await fits(page, enough, '«This is fine» of a further round');
        await expect(page.locator(`#${PREFIX}-busy-title`), 'the focus follows the page').toBeFocused();
        await tabTo(page, enough);
        await page.keyboard.press('Enter');

        await expect(planner).toHaveAttribute('data-busy', 'false', {timeout: UI_TIMEOUT_MS});
        await expect(planner, 'the plan of the first round is the answer').toHaveAttribute('data-state', 'ready_incumbent');
        await expect(view.getByTestId(`${PREFIX}-pause`)).toHaveCount(0);
        await expect.poll(async () => (await compute.state()).aborted, {timeout: UI_TIMEOUT_MS}).toBe(true);
        expect(
            compute.answers.map((item) => item.answer),
            'a search in progress is closed, not answered',
        ).toEqual(['continue']);
    });
});
