/**
 * The portfolio Rebalancer, «Invest and sell», end to end on real data — scenarios S7, S18 and S19 of lot T1b
 * (project 67).
 *
 * One seed for the three (fixtures/rebalancerSales.ts): a disposable account, a Broker with whole units and a fixed fee of 5 EUR on purchases and
 * sales and three manual Assets held. Two maxima make the plan sell one Asset at a gain and one at a loss.
 * The engine chooses the quantities, so no figure is written here: the screen is compared with the answer, and the
 * answer only on what the seed guarantees (checked first: if it does not, the seed must be revised).
 *
 *   - S7: no cash at all, gains and losses in one basket, the Broker withholds: the Targets step already names the
 *     maxima, the loss is sold first; gain, tax and net on screen are the answer's; the notice about the maximum goes
 *     away once «Invest and sell» is chosen;
 *   - S18: the tax step appears with «Invest and sell», starts at 26 %, «Apply to all…» reaches every Asset; a foreign
 *     withholding and the tax set aside are shown;
 *   - S19: losses of earlier years are sent for the right Broker, and the basket's row shows them used.
 *
 * Offline: database reads and a local solver.
 */

import {expect, type Locator, type Page} from '../fixtures/playwright';
import {attr, computedAmount, minorPlaces, postedAmount, ratioOf, shows, UI_TIMEOUT_MS, type CurrencyCatalogs, type ExactMoney, type WireMoney} from '../fixtures/plannerCompute';
import {continueTo, plannerTest as test} from '../fixtures/plannerSeed';
import {continueToTax, EUR, oneBasket, seedSales, TAGS, walkToTargets, type Tag} from '../fixtures/rebalancerSales';
import {applyTaxRates, assetKey, brokerKey, calculate, chooseStrategy, navSteps, openRebalancer, PREFIX, settledOn, targetsReady, typeCarriedLoss} from '../fixtures/rebalancerWizard';

/** The wire, as much of it as these tests read (schemas/pac_allocator/request.py). */
type LossScope = {kind: 'broker'; broker_id: string} | {kind: 'declared'};
type Ask = {
    operation: string;
    policy: string;
    brokers: Array<{broker_id: string; identity: {source_broker_id?: string}}>;
    assets: Array<{asset_id: string; identity: {source_asset_id?: string}}>;
    tax?: {
        baskets?: Array<{basket_id: string; reference_rate: string}>;
        assets?: Array<{asset_id: string; gain_basket_id: string | null; loss_basket_id: string | null; tax_rate: string; foreign_withholding_rate?: string}>;
        brokers?: Array<{broker_id: string; tax_regime: string}>;
        carried_losses?: Array<{scope: LossScope; basket_id: string; amount: WireMoney}>;
    };
};

/** The answer (rows.py, solutions.py): the fields these tests read. */
type Sale = {
    kind: 'sell';
    order_id: string;
    sequence: number;
    asset_id: string;
    broker_id: string;
    gross_credit: WireMoney;
    fee: WireMoney;
    cost_basis: ExactMoney;
    realized_gain: ExactMoney;
    foreign_withholding_tax: WireMoney;
    tax: WireMoney;
    tax_handling: 'withheld' | 'reserved';
    net_credit: WireMoney;
};
type BasketRow = {scope: LossScope; basket_id: string | null; carried_losses_used: ExactMoney; taxable: ExactMoney; tax: ExactMoney; loss_left: ExactMoney};
type Solution = {
    order_rows: Array<Sale | {kind: 'buy'; order_id: string}>;
    tax_basket_rows: BasketRow[];
    tax_reserves: Array<{broker_id: string; amount: WireMoney}>;
    plan_accounts: {money_lost: {broker_withheld_tax: ExactMoney; self_reserved_tax: ExactMoney; foreign_withholding_tax: ExactMoney}};
};
type Result = {result_state: string; stop_reason?: string; issues: unknown[]; catalogs?: CurrencyCatalogs; primary_solution?: Solution};

function seedMustChange(what: string): never {
    throw new Error(`The seed must be revised: ${what}`);
}

/** -1, 0 or 1: the sign of an exact amount of the answer. */
function signOf(money: ExactMoney): number {
    const [numerator, denominator] = ratioOf(money.value, 'an amount of the answer');
    if (numerator === 0n) return 0;
    return numerator < 0n !== denominator < 0n ? -1 : 1;
}

/** The planner's ids of what the test seeded, by the id LibreFolio gave it. */
function plannerIds(ask: Ask) {
    const brokers = new Map(ask.brokers.map((broker) => [Number(broker.identity.source_broker_id), broker.broker_id]));
    const assets = new Map(ask.assets.map((asset) => [Number(asset.identity.source_asset_id), asset.asset_id]));
    return {broker: (id: number) => brokers.get(id) ?? `unsent broker ${id}`, asset: (id: number) => assets.get(id) ?? `unsent asset ${id}`};
}

/** The plan with its two sales, one at a gain and one at a loss; anything else means the seed no longer fits. */
function salesOf(result: Result): {solution: Solution; sales: Sale[]; gain: Sale; loss: Sale} {
    if (result.result_state !== 'ready_incumbent' || !result.primary_solution) seedMustChange(`a plan was expected, the answer is ${result.result_state} (stop ${result.stop_reason}), issues ${JSON.stringify(result.issues)}`);
    const solution = result.primary_solution;
    const sales = solution.order_rows.filter((order): order is Sale => order.kind === 'sell').sort((left, right) => left.sequence - right.sequence);
    const gain = sales.find((sale) => signOf(sale.realized_gain) > 0);
    const loss = sales.find((sale) => signOf(sale.realized_gain) < 0);
    if (!gain || !loss) seedMustChange(`a sale at a gain and one at a loss were expected: ${JSON.stringify(sales)}`);
    return {solution, sales, gain, loss};
}

const resultSection = (view: Locator, id: string): Locator => view.locator(`[data-testid="${PREFIX}-result-section"][data-section="${id}"]`);
const taxTotal = (view: Locator, field: string): Locator => view.locator(`[data-testid="${PREFIX}-taxes-total"][data-total="${field}"]`);

/** The sales of one Broker in the numbered plan. */
function salesAt(view: Locator, brokerId: string): Locator {
    return view.locator(`[data-testid="${PREFIX}-plan-sales"][data-broker="${attr(brokerId)}"]`);
}

/** Open one sale's detail from its row, check it against the answer, close it. */
async function checkSaleDetail(page: Page, view: Locator, sale: Sale, places: number): Promise<void> {
    await salesAt(view, sale.broker_id)
        .locator(`tr[data-row-id="${attr(sale.order_id)}"]`)
        .getByTestId(`${PREFIX}-plan-sale-gain`)
        .click();
    const detail = page.getByTestId(`${PREFIX}-order-detail`);
    const fact = (name: string) => detail.getByTestId(`${PREFIX}-order-detail-${name}`);
    await expect(fact('facts')).toHaveAttribute('data-kind', 'sell', {timeout: UI_TIMEOUT_MS});
    await shows(fact('gross'), postedAmount(sale.gross_credit, places, 'gross proceeds'), 'the gross proceeds');
    await shows(fact('sale-fee'), postedAmount(sale.fee, places, 'sale fee'), 'the fee');
    await shows(fact('cost-basis'), computedAmount(sale.cost_basis, places, false, 'cost basis'), 'the cost of what is sold');
    await shows(fact('gain'), computedAmount(sale.realized_gain, places, true, 'realized gain'), 'the gain');
    await expect(fact('gain')).toHaveAttribute('data-gain', signOf(sale.realized_gain) > 0 ? 'plus' : signOf(sale.realized_gain) < 0 ? 'minus' : 'zero');
    await shows(fact('withholding'), postedAmount(sale.foreign_withholding_tax, places, 'foreign withholding'), 'the foreign withholding');
    await expect(fact('tax')).toHaveAttribute('data-handling', sale.tax_handling);
    await shows(fact('tax'), postedAmount(sale.tax, places, 'tax'), 'the tax');
    await shows(fact('net'), postedAmount(sale.net_credit, places, 'net proceeds'), 'the net proceeds');
    await fact('done').click();
    await expect(detail).toHaveCount(0, {timeout: UI_TIMEOUT_MS});
}

test.describe('Portfolio rebalancer — sales and taxes on real data (S7, S18, S19)', () => {
    test('invest and sell: the loss is sold first, gain, loss and tax are the answer’s', async ({page, request, owned}) => {
        test.setTimeout(180_000);
        const seeded = await test.step('seed: three positions, no cash, a Broker that withholds the tax', async () => seedSales(page, request, owned, 'administered', 0));
        const {code, planner} = await openRebalancer(page);
        const notice = planner.locator(`[data-testid="${PREFIX}-targets-limits-problem"][data-key="bound_max_below_current"]`);

        await test.step('Targets: the two maxima are announced as impossible without selling', async () => {
            await walkToTargets(page, planner, seeded);
            await expect(notice, 'one line for each of the two maxima').toHaveCount(2);
        });

        await test.step('once «Invest and sell» is chosen, Targets has nothing to announce', async () => {
            await continueTo(planner, PREFIX, 'strategy');
            await chooseStrategy(planner, 'invest_and_sell');
            await planner.getByTestId(`${PREFIX}-back`).click();
            await expect(planner).toHaveAttribute('data-step', 'targets', {timeout: UI_TIMEOUT_MS});
            await targetsReady(planner);
            await expect(notice).toHaveCount(0);
        });

        const basket = await test.step('Tax: «Custom», every gain and loss in one basket', async () => {
            await continueTo(planner, PREFIX, 'strategy');
            await continueTo(planner, PREFIX, 'tax');
            await expect(planner.locator(`[data-testid="${PREFIX}-tax-broker"][data-broker-key="${attr(brokerKey(seeded.brokerId))}"]`)).toHaveAttribute('data-regime', 'administered');
            return oneBasket(page, planner, seeded);
        });

        await continueTo(planner, PREFIX, 'review');
        const {since, ask, result} = await calculate<Ask, Result>(page, planner, code);
        const {solution, sales, gain, loss} = salesOf(result);
        const places = minorPlaces(result, EUR);
        const ids = plannerIds(ask);

        await test.step('the request: the strategy, the basket, the regime', async () => {
            expect(ask.policy).toBe('invest_and_sell');
            expect(ask.tax?.baskets?.map((row) => ({id: row.basket_id, rate: Number(row.reference_rate)}))).toEqual([{id: basket, rate: 0.26}]);
            for (const tag of TAGS) {
                const sent = ask.tax?.assets?.find((row) => row.asset_id === ids.asset(seeded.assets[tag]));
                expect(sent, `the tax facts of ${tag}`).toMatchObject({gain_basket_id: basket, loss_basket_id: basket});
            }
            expect(ask.tax?.brokers?.map((row) => [row.broker_id, row.tax_regime])).toEqual([[ids.broker(seeded.brokerId), 'administered']]);
        });

        const view = await settledOn(page, planner, since, result.result_state);

        await test.step('the plan: the sale at a loss comes before the sale at a gain, on the answer and on screen', async () => {
            expect(loss.sequence, 'the loss is sold first').toBeLessThan(gain.sequence);
            await expect(view.getByTestId(`${PREFIX}-plan-losses-first`)).toBeVisible();
            const block = salesAt(view, ids.broker(seeded.brokerId));
            await expect(block).toHaveCount(1);
            await expect.poll(async () => block.locator('tbody tr[data-row-id]').evaluateAll((rows) => rows.map((row) => row.getAttribute('data-row-id')))).toEqual(sales.map((sale) => sale.order_id));
            for (const sale of sales) {
                await shows(block.locator(`tr[data-row-id="${attr(sale.order_id)}"]`).getByTestId(`${PREFIX}-plan-sale-gain`), computedAmount(sale.realized_gain, places, true, 'realized gain'), 'the gain of the row');
            }
            // On a desktop the sales fit their card and no amount is cut; on a phone the table scrolls inside it.
            if ((page.viewportSize()?.width ?? 0) >= 1280) {
                await page.evaluate(async () => {
                    await document.fonts.ready;
                });
                for (const sale of sales) {
                    for (const column of ['proceeds', 'gain']) {
                        const cell = block.locator(`tr[data-row-id="${attr(sale.order_id)}"] [data-column-id="${column}"]`);
                        await expect.poll(async () => cell.evaluate((node) => node.scrollWidth - node.clientWidth), {message: `the ${column} of a sale is whole`}).toBeLessThanOrEqual(0);
                    }
                }
                expect(await block.getByTestId('dt-scroll').evaluate((node) => node.scrollWidth - node.clientWidth), 'the sales do not scroll sideways').toBeLessThanOrEqual(0);
            }
            await checkSaleDetail(page, view, gain, places);
        });

        await test.step('the taxes of the plan: what the Broker withholds, and nothing to set aside', async () => {
            const withheld = solution.plan_accounts.money_lost.broker_withheld_tax;
            if (signOf(withheld) <= 0) seedMustChange(`a tax was expected on the gain left after the loss: ${JSON.stringify(withheld)}`);
            await expect(resultSection(view, 'taxes')).toHaveAttribute('data-open', 'true');
            await shows(taxTotal(view, 'broker_withheld_tax'), computedAmount(withheld, places, false, 'tax withheld'), 'the tax the Broker withholds');
            expect(solution.tax_reserves, 'a Broker that withholds leaves nothing to set aside').toEqual([]);
            await expect(view.getByTestId(`${PREFIX}-taxes-no-reserves`)).toBeVisible();
        });
    });

    test('the tax step starts at 26 percent, is editable and sends the broker’s tax regime', async ({page, request, owned}) => {
        test.setTimeout(180_000);
        const seeded = await test.step('seed: three positions, a Broker that says nothing about taxes', async () => seedSales(page, request, owned, null));
        const {code, planner} = await openRebalancer(page);
        await walkToTargets(page, planner, seeded);
        await continueTo(planner, PREFIX, 'strategy');

        await test.step('the tax step exists only with «Invest and sell»', async () => {
            const listed = async (step: string) => (await navSteps(planner)).and(planner.locator(`[data-step="${step}"]`));
            await chooseStrategy(planner, 'invest_only');
            await expect(await listed('strategy'), 'the navigation lists its steps').toHaveCount(1);
            await expect(await listed('tax')).toHaveCount(0);
            await chooseStrategy(planner, 'invest_and_sell');
            await expect(await listed('tax')).toHaveCount(1);
            await continueTo(planner, PREFIX, 'tax');
        });

        const rows = planner.getByTestId(`${PREFIX}-tax-assets`);
        const inputOf = (tag: Tag, name: 'tax-rate' | 'tax-withholding') => rows.locator(`tr[data-row-id="${attr(assetKey(seeded.assets[tag]))}"]`).getByTestId(`${PREFIX}-${name}`);

        await test.step('it starts from the defaults: declarative, no offsetting, 26 %', async () => {
            const broker = planner.locator(`[data-testid="${PREFIX}-tax-broker"][data-broker-key="${attr(brokerKey(seeded.brokerId))}"]`);
            await expect(broker).toHaveAttribute('data-regime', 'declarative');
            await expect(broker.getByTestId(`${PREFIX}-tax-regime-default`)).toBeVisible();
            await expect(planner.locator(`[data-testid="${PREFIX}-tax-preset-card"][data-value="none"]`)).toHaveAttribute('data-selected', 'true');
            for (const tag of TAGS) await expect(inputOf(tag, 'tax-rate')).toHaveValue('26');
        });

        await test.step('«Apply to all…»: 20 % of tax and 10 % of foreign withholding on every Asset', async () => {
            await applyTaxRates(page, planner, '20', '10');
            for (const tag of TAGS) {
                await expect(inputOf(tag, 'tax-rate')).toHaveValue('20');
                await expect(inputOf(tag, 'tax-withholding')).toHaveValue('10');
            }
        });

        await continueTo(planner, PREFIX, 'review');
        const {since, ask, result} = await calculate<Ask, Result>(page, planner, code);
        const {solution, gain} = salesOf(result);
        const places = minorPlaces(result, EUR);
        const ids = plannerIds(ask);

        await test.step('the request carries the rates on every Asset and the Broker’s regime', async () => {
            for (const tag of TAGS) {
                const sent = ask.tax?.assets?.find((row) => row.asset_id === ids.asset(seeded.assets[tag]));
                expect([Number(sent?.tax_rate), Number(sent?.foreign_withholding_rate)], `the rates of ${tag}`).toEqual([0.2, 0.1]);
            }
            expect(ask.tax?.brokers?.map((row) => [row.broker_id, row.tax_regime])).toEqual([[ids.broker(seeded.brokerId), 'declarative']]);
        });

        const view = await settledOn(page, planner, since, result.result_state);

        await test.step('the result: the foreign withholding, the tax set aside, the estimates said to be prudent', async () => {
            const {foreign_withholding_tax: abroad, self_reserved_tax: reserved} = solution.plan_accounts.money_lost;
            if (signOf(abroad) <= 0 || signOf(reserved) <= 0 || solution.tax_reserves.length === 0) seedMustChange(`a foreign withholding and a tax to set aside were expected: ${JSON.stringify(solution.plan_accounts.money_lost)}`);
            await checkSaleDetail(page, view, gain, places);
            await expect(view.getByTestId(`${PREFIX}-taxes-disclaimer`)).toBeVisible();
            await expect(view.getByTestId(`${PREFIX}-taxes-withholding-note`)).toBeVisible();
            await shows(taxTotal(view, 'foreign_withholding_tax'), computedAmount(abroad, places, false, 'withheld abroad'), 'the foreign withholding');
            await shows(taxTotal(view, 'self_reserved_tax'), computedAmount(reserved, places, false, 'set aside'), 'the tax to set aside');
            for (const reserve of solution.tax_reserves) {
                const row = view.locator(`[data-testid="${PREFIX}-taxes-reserve"][data-broker="${attr(reserve.broker_id)}"][data-currency="${reserve.amount.currency}"]`);
                // The amount alone: the row also names the Broker, and a name may hold digits and hyphens.
                await shows(row.getByTestId(`${PREFIX}-taxes-reserve-amount`), postedAmount(reserve.amount, places, 'reserve'), 'what to set aside on the Broker');
            }
        });
    });

    test('plan taxes: one row per basket, earlier losses used first', async ({page, request, owned}) => {
        test.setTimeout(180_000);
        const CARRIED = '100';
        const seeded = await test.step('seed: three positions, a Broker that withholds the tax', async () => seedSales(page, request, owned, 'administered'));
        const {code, planner} = await openRebalancer(page);
        await walkToTargets(page, planner, seeded);

        const basket = await test.step('Tax: one basket, with 100 of losses of earlier years', async () => {
            await continueToTax(planner);
            const key = await oneBasket(page, planner, seeded);
            await typeCarriedLoss(planner, brokerKey(seeded.brokerId), key, CARRIED);
            return key;
        });

        await continueTo(planner, PREFIX, 'review');
        const {since, ask, result} = await calculate<Ask, Result>(page, planner, code);
        const {solution} = salesOf(result);
        const places = minorPlaces(result, EUR);
        const broker = plannerIds(ask).broker(seeded.brokerId);

        await test.step('the request: the earlier losses, on the Broker’s scope and the basket', async () => {
            expect(ask.tax?.carried_losses?.map((row) => ({scope: row.scope, basket: row.basket_id, amount: Number(row.amount.amount), currency: row.amount.currency}))).toEqual([{scope: {kind: 'broker', broker_id: broker}, basket, amount: Number(CARRIED), currency: EUR}]);
        });

        const view = await settledOn(page, planner, since, result.result_state);

        await test.step('the basket’s row: the earlier losses all used, and the answer’s taxable, tax and remainder', async () => {
            const row = solution.tax_basket_rows.find((item) => item.basket_id === basket && item.scope.kind === 'broker' && item.scope.broker_id === broker);
            if (!row) seedMustChange(`no row for the Broker and its basket: ${JSON.stringify(solution.tax_basket_rows)}`);
            const [used, unit] = ratioOf(row.carried_losses_used.value, 'earlier losses used');
            if (used !== BigInt(CARRIED) * unit) seedMustChange(`the gain must use all the earlier losses: ${JSON.stringify(row.carried_losses_used)}`);
            const line = view.getByTestId(`${PREFIX}-taxes`).locator(`tr[data-row-id="${attr(`${broker}|${basket}`)}"]`);
            await shows(line.getByTestId(`${PREFIX}-taxes-carried`), computedAmount(row.carried_losses_used, places, false, 'earlier losses used'), 'the earlier losses used');
            await shows(line.getByTestId(`${PREFIX}-taxes-taxable`), computedAmount(row.taxable, places, false, 'taxable'), 'the taxable amount');
            await shows(line.getByTestId(`${PREFIX}-taxes-tax`), computedAmount(row.tax, places, false, 'tax'), 'the tax');
            await shows(line.getByTestId(`${PREFIX}-taxes-left`), computedAmount(row.loss_left, places, false, 'loss left'), 'the loss left for later');
        });
    });
});
