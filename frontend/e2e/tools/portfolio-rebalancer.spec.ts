/**
 * The portfolio Rebalancer, «Invest only», end to end on real data — scenarios S10–S13 and S16 of lot T1a (project 67).
 *
 * Each test owns its account, Brokers and manual Assets (fixtures/plannerSeed.ts), copies them from LibreFolio and runs
 * the real engine. No figure is computed here: the screen is compared with the answer, and the answer only on what the
 * seed guarantees (checked first: if it does not, the seed must be revised).
 *
 *   - S10: the cash of a Broker is a target entry with a weight and a maximum — on the wire and on the result's row;
 *   - S11: a purchase on a Broker without the money is funded by a transfer, numbered before it;
 *   - S12: an Asset in dollars bought with euros takes one numbered conversion, at the rate typed in the draft;
 *   - S13: cash too small to pay an order and its fee stays where it is, and the page says «nothing to do»;
 *   - S16: a custom fidelity sends its λ, and an empty or zero field stops «Continue».
 *
 * Offline: database reads and a local solver. No exchange rate is written: the preview reads the mock data's EUR/USD
 * rate (`populate_mock_data.py`), and the plan's conversion uses the rate typed in the draft.
 */

import {expect, type APIRequestContext, type Locator, type Page} from '../fixtures/playwright';
import {daysAgoIso} from '../fixtures/dates';
import {prepareOnboardingAccount, registerDisposableUser} from '../fixtures/onboarding-accounts';
import {attr, computedAmount, computedPercent, minorPlaces, ratioOf, shows, UI_TIMEOUT_MS, type CurrencyCatalogs, type ExactMoney, type ExactNumber, type WireMoney} from '../fixtures/plannerCompute';
import {chooseCurrency, commitTransactions, continueTo, createBroker, createManualAsset, plannerTest as test, READ_TIMEOUT_MS, seedDailyQuotes, type Owned} from '../fixtures/plannerSeed';
import {addCashEntry, assetKey, brokerKey, calculate, copyCash, copyPositions, openRebalancer, PREFIX, saveOperatingProfile, settledOn, targetsReady, typeTarget} from '../fixtures/rebalancerWizard';
import {uniqueSuffix} from '../fixtures/unique';

const EUR = 'EUR';
const USD = 'USD';
const BUY_DAYS_AGO = 10;
const DEPOSIT_DAYS_AGO = 12;

/** The wire, as much of it as these tests read (schemas/pac_allocator/request.py). */
type WireLimit = {kind: 'amount'; amount: WireMoney} | {kind: 'share'; share: string};
type WireTarget = {kind: 'asset' | 'cash'; asset_id?: string; broker_id?: string; currency?: string; weight: string; maximum?: WireLimit | null};
type RebalancerAsk = {
    operation: string;
    policy: string;
    assets: Array<{asset_id: string; identity: {source_asset_id?: string}}>;
    brokers: Array<{broker_id: string; identity: {source_broker_id?: string}}>;
    order_routes: Array<{asset_id: string; broker_id: string; side: string}>;
    target_weights: WireTarget[];
    target_fidelity: {kind: string; level?: string; lambda?: string};
    fx_rates?: Record<string, string> | null;
};

/** The answer (schemas/pac_allocator/rows.py, solutions.py): the fields these tests read. */
type CashRow = {broker_id: string; currency: string; target_weight: ExactNumber; final_weight: ExactNumber; final_value: ExactMoney};
type OrderRow = {kind: string; order_id: string; asset_id: string; broker_id: string; sequence: number};
type Conversion = {conversion_id: string; mode: string; sequence: number | null; broker_id: string; source_debit: WireMoney; destination_credit: WireMoney};
type Transfer = {transfer_id: string; sequence: number; source_broker_id: string; destination_broker_id: string; amount: WireMoney};
type Solution = {cash_rows: CashRow[]; order_rows: OrderRow[]; conversions: Conversion[]; transfers: Transfer[]};
type RebalancerResult = {result_state: string; stop_reason?: string; issues: unknown[]; catalogs?: CurrencyCatalogs; primary_solution?: Solution};

/** A disposable account with every onboarding flow skipped, so no guide competes for the clicks. */
async function signUp(page: Page, request: APIRequestContext, owned: Owned): Promise<void> {
    const user = await registerDisposableUser(request, 'reb');
    owned.user = user;
    await prepareOnboardingAccount(page, user, []);
}

/** A manual Asset with a flat price, stored for the days up to yesterday. */
async function quotedAsset(page: Page, owned: Owned, name: string, price: number, currency: string): Promise<number> {
    const id = await createManualAsset(page, owned, name, currency);
    await seedDailyQuotes(page, id, price, currency, BUY_DAYS_AGO);
    return id;
}

const deposit = (brokerId: number, currency: string, amount: number, suffix: string) => ({broker_id: brokerId, type: 'DEPOSIT', date: daysAgoIso(DEPOSIT_DAYS_AGO), cash: {code: currency, amount: String(amount)}, description: `reb-e2e deposit ${suffix}`});
const purchase = (brokerId: number, assetId: number, units: number, price: number, currency: string, suffix: string) => ({
    broker_id: brokerId,
    asset_id: assetId,
    type: 'BUY',
    date: daysAgoIso(BUY_DAYS_AGO),
    quantity: String(units),
    cash: {code: currency, amount: String(-units * price)},
    description: `reb-e2e purchase ${suffix}`,
});

/** The ready plan of an answer; anything else means the seed no longer meets the scenario. */
function planOf(result: RebalancerResult): Solution {
    if (result.result_state !== 'ready_incumbent' || !result.primary_solution) throw new Error(`The seed must be revised: a plan was expected, the answer is ${result.result_state} (stop ${result.stop_reason}), issues ${JSON.stringify(result.issues)}`);
    return result.primary_solution;
}

/** The planner's ids of what the test seeded, by the id LibreFolio gave it. */
function plannerIds(ask: RebalancerAsk) {
    const brokers = new Map(ask.brokers.map((broker) => [Number(broker.identity.source_broker_id), broker.broker_id]));
    const assets = new Map(ask.assets.map((asset) => [Number(asset.identity.source_asset_id), asset.asset_id]));
    return {broker: (id: number) => brokers.get(id) ?? `unsent broker ${id}`, asset: (id: number) => assets.get(id) ?? `unsent asset ${id}`};
}

/** The numbered step of the plan of one kind. */
function planSteps(view: Locator, kind: string): Locator {
    return view.locator(`[data-testid="${PREFIX}-plan-step"][data-kind="${kind}"]`);
}

/** The row of one order, in the orders of its Broker. */
function orderRow(view: Locator, order: OrderRow): Locator {
    return view.locator(`[data-testid="${PREFIX}-plan-orders"][data-broker="${attr(order.broker_id)}"] [data-row-id="${attr(order.order_id)}"]`);
}

/** Liquidity, Brokers, Assets and Routing: everything copied from LibreFolio, the routes as the page offers them. */
async function walkToRouting(page: Page, planner: Locator, brokerIds: readonly number[], assetIds: readonly number[]): Promise<void> {
    await chooseCurrency(planner.getByTestId(`${PREFIX}-scenario`), `${PREFIX}-scenario-currency`, EUR);
    await continueTo(planner, PREFIX, 'liquidity');
    await copyCash(page, planner, brokerIds);
    await continueTo(planner, PREFIX, 'brokers');
    await continueTo(planner, PREFIX, 'assets');
    await copyPositions(page, planner, assetIds);
    await continueTo(planner, PREFIX, 'routing');
}

test.describe('Portfolio rebalancer — plans on real data (S10–S13, S16)', () => {
    test('cash with a target is an entry of the plan', async ({page, request, owned}) => {
        test.setTimeout(180_000);
        const seeded = await test.step('seed: two positions and 1250 of cash in one Broker', async () => {
            await signUp(page, request, owned);
            const suffix = uniqueSuffix();
            const brokerId = await createBroker(page, owned, `reb-cash-broker-${suffix}`);
            const a = await quotedAsset(page, owned, `REB cash A ${suffix}`, 100, EUR);
            const b = await quotedAsset(page, owned, `REB cash B ${suffix}`, 50, EUR);
            await commitTransactions(page, [deposit(brokerId, EUR, 6250, suffix), purchase(brokerId, a, 30, 100, EUR, suffix), purchase(brokerId, b, 40, 50, EUR, suffix)], 'seed the positions and the cash');
            return {brokerId, a, b};
        });
        const {code, planner} = await openRebalancer(page);

        await test.step('Targets: A 40 %, B 50 %, the cash 10 % with at most 800', async () => {
            await walkToRouting(page, planner, [seeded.brokerId], [seeded.a, seeded.b]);
            await continueTo(planner, PREFIX, 'targets');
            const cash = await addCashEntry(page, planner, seeded.brokerId, EUR);
            await typeTarget(planner, assetKey(seeded.a), '40');
            await typeTarget(planner, assetKey(seeded.b), '50');
            await typeTarget(planner, cash, '10');
            const maximum = planner
                .getByTestId(`${PREFIX}-targets`)
                .locator(`[data-testid="${PREFIX}-limit"][data-asset-key="${attr(cash)}"]`)
                .getByTestId(`${PREFIX}-limit-maximum`);
            await maximum.fill('800');
            await expect(maximum).toHaveValue('800');
            await targetsReady(planner);
            await continueTo(planner, PREFIX, 'strategy');
            await continueTo(planner, PREFIX, 'review');
        });

        const {since, ask, result} = await calculate<RebalancerAsk, RebalancerResult>(page, planner, code);
        const ids = plannerIds(ask);
        const broker = ids.broker(seeded.brokerId);

        await test.step('the request carries the cash entry, with its weight and its maximum', async () => {
            const [entry, ...others] = ask.target_weights.filter((target) => target.kind === 'cash');
            expect(others, 'one cash entry').toEqual([]);
            expect({broker: entry?.broker_id, currency: entry?.currency, weight: Number(entry?.weight)}).toEqual({broker, currency: EUR, weight: 0.1});
            const limit = entry?.maximum;
            expect(limit?.kind, 'the maximum typed is an amount').toBe('amount');
            if (limit?.kind === 'amount') expect({amount: Number(limit.amount.amount), currency: limit.amount.currency}).toEqual({amount: 800, currency: EUR});
        });

        const solution = planOf(result);
        const [row, ...rest] = solution.cash_rows;
        if (!row || rest.length > 0) throw new Error(`One cash row was expected, got ${JSON.stringify(solution.cash_rows)}`);
        const [numerator, denominator] = ratioOf(row.final_value.value, 'the cash left');
        expect(Number(numerator) / Number(denominator), 'the cash left is within its maximum').toBeLessThanOrEqual(800);

        await test.step('the result: the cash has its own row, with the answer’s target, share and value', async () => {
            const view = await settledOn(page, planner, since, result.result_state);
            const places = minorPlaces(result, EUR);
            const table = view.getByTestId(`${PREFIX}-allocation-table`);
            const shown = table.locator(`[data-row-id="${attr(`cash:${broker}:${EUR}`)}"]`);
            await expect(shown, 'one row for the cash entry').toHaveCount(1, {timeout: UI_TIMEOUT_MS});
            const cell = (column: string) => shown.locator(`[data-column-id="${column}"]`);
            await shows(cell('target'), computedPercent(row.target_weight, 2, 'target share'), 'the cash target');
            await shows(cell('final'), computedPercent(row.final_weight, 2, 'share after'), 'the cash share after');
            await shows(cell('finalValue'), computedAmount(row.final_value, places, false, 'value after'), 'the cash left');
            for (const part of ['untargeted_cash', 'costs']) await expect(table.locator(`[data-row-id="${part}"]`), `the «not invested» row: ${part}`).toHaveCount(1);
        });
    });

    test('cash moves between two brokers before the purchase it funds', async ({page, request, owned}) => {
        test.setTimeout(180_000);
        const seeded = await test.step('seed: the money on Broker X, the positions on Broker Y', async () => {
            await signUp(page, request, owned);
            const suffix = uniqueSuffix();
            const x = await createBroker(page, owned, `reb-transfer-x-${suffix}`);
            const y = await createBroker(page, owned, `reb-transfer-y-${suffix}`);
            const a = await quotedAsset(page, owned, `REB transfer A ${suffix}`, 100, EUR);
            const b = await quotedAsset(page, owned, `REB transfer B ${suffix}`, 50, EUR);
            // Y keeps 10 of cash, less than one unit of B: every purchase needs money from X.
            await commitTransactions(page, [deposit(x, EUR, 1000, suffix), deposit(y, EUR, 5010, suffix), purchase(y, a, 30, 100, EUR, suffix), purchase(y, b, 40, 50, EUR, suffix)], 'seed two Brokers');
            return {x, y, a, b};
        });
        const {code, planner} = await openRebalancer(page);

        await test.step('Routing: nothing may be bought on X; B is under its target', async () => {
            await walkToRouting(page, planner, [seeded.x, seeded.y], [seeded.a, seeded.b]);
            const section = planner.locator(`[data-testid="${PREFIX}-routing-broker"][data-broker-key="${attr(brokerKey(seeded.x))}"]`);
            await section.getByTestId(`${PREFIX}-routing-none`).click();
            const routesOfX = planner.locator(`[data-testid="${PREFIX}-route"][data-broker-key="${attr(brokerKey(seeded.x))}"]`);
            await expect(routesOfX.and(planner.locator('[data-enabled="false"]')), 'both Assets are excluded on X').toHaveCount(2);
            await continueTo(planner, PREFIX, 'targets');
            await typeTarget(planner, assetKey(seeded.a), '40');
            await typeTarget(planner, assetKey(seeded.b), '60');
            await targetsReady(planner);
            await continueTo(planner, PREFIX, 'strategy');
            await continueTo(planner, PREFIX, 'review');
        });

        const {since, ask, result} = await calculate<RebalancerAsk, RebalancerResult>(page, planner, code);
        const ids = plannerIds(ask);
        const solution = planOf(result);

        await test.step('the answer: one transfer from X to Y, numbered before every purchase', async () => {
            expect(
                ask.order_routes.map((route) => route.broker_id),
                'routes on Y only',
            ).toEqual(ask.order_routes.map(() => ids.broker(seeded.y)));
            expect(solution.transfers.map((transfer) => [transfer.source_broker_id, transfer.destination_broker_id])).toEqual([[ids.broker(seeded.x), ids.broker(seeded.y)]]);
            expect(solution.order_rows.length, 'the transfer funds a purchase').toBeGreaterThan(0);
            for (const order of solution.order_rows) expect(order.sequence, `order ${order.order_id} comes after the transfer`).toBeGreaterThan(solution.transfers[0].sequence);
        });

        await test.step('the screen: the transfer is a step of its own, with the answer’s number and Brokers', async () => {
            const view = await settledOn(page, planner, since, result.result_state);
            const [transfer] = solution.transfers;
            const step = planSteps(view, 'transfer');
            await expect(step).toHaveCount(1, {timeout: UI_TIMEOUT_MS});
            await expect(step).toHaveAttribute('data-sequence', String(transfer.sequence));
            const sentence = step.getByTestId(`${PREFIX}-plan-sentence`);
            await expect(sentence).toHaveAttribute('data-source-broker', transfer.source_broker_id);
            await expect(sentence).toHaveAttribute('data-broker', transfer.destination_broker_id);
            for (const order of solution.order_rows) await expect(orderRow(view, order), `order ${order.order_id} is listed under Y`).toHaveCount(1);
        });
    });

    test('one conversion, one direction, at the planned rate', async ({page, request, owned}) => {
        test.setTimeout(180_000);
        const RATE = '1.25';
        const seeded = await test.step('seed: a dollar Asset held, euro cash, a Broker the user converts on by hand', async () => {
            await signUp(page, request, owned);
            const suffix = uniqueSuffix();
            const brokerId = await createBroker(page, owned, `reb-fx-broker-${suffix}`);
            // A manual conversion is a numbered step of the plan; an automatic one is not (rows.py, `PlannerConversion`).
            await saveOperatingProfile(page, brokerId, {profile_version: 1, order_modes: [], conversion_mode: 'manual'});
            const assetId = await quotedAsset(page, owned, `REB fx ${suffix}`, 100, USD);
            // 50 dollars stay: too little for a unit, enough for the Broker to have an order mode in the Asset's currency.
            await commitTransactions(page, [deposit(brokerId, USD, 1050, suffix), deposit(brokerId, EUR, 1000, suffix), purchase(brokerId, assetId, 10, 100, USD, suffix)], 'seed the position and the cash');
            return {brokerId, assetId};
        });
        const {code, planner} = await openRebalancer(page);

        const pair = await test.step('FX: the rate typed by hand in the draft', async () => {
            await walkToRouting(page, planner, [seeded.brokerId], [seeded.assetId]);
            await continueTo(planner, PREFIX, 'targets');
            await typeTarget(planner, assetKey(seeded.assetId), '100');
            await targetsReady(planner);
            await continueTo(planner, PREFIX, 'fx');
            await expect(planner.getByTestId(`${PREFIX}-fx`)).toHaveAttribute('data-busy', 'false', {timeout: READ_TIMEOUT_MS});
            const card = planner.getByTestId(`${PREFIX}-fx-pair`);
            await expect(card, 'euros and dollars: one pair').toHaveCount(1);
            await card.getByTestId(`${PREFIX}-fx-mode-manual`).click();
            await expect(card).toHaveAttribute('data-mode', 'manual');
            const rate = card.getByTestId(`${PREFIX}-fx-rate`);
            await rate.fill(RATE);
            await expect(rate).toHaveValue(RATE);
            await expect(card).toHaveAttribute('data-rate', 'set');
            const pair = await card.getAttribute('data-pair');
            if (!pair) throw new Error('The pair card names no pair');
            await continueTo(planner, PREFIX, 'strategy');
            await continueTo(planner, PREFIX, 'review');
            return pair;
        });

        const {since, ask, result} = await calculate<RebalancerAsk, RebalancerResult>(page, planner, code);
        const solution = planOf(result);

        await test.step('the request carries the typed rate; the answer converts euros into dollars, once', async () => {
            expect(Number(ask.fx_rates?.[pair]), `the rate of ${pair}, as typed`).toBe(Number(RATE));
            expect(solution.conversions.map((conversion) => [conversion.mode, conversion.source_debit.currency, conversion.destination_credit.currency])).toEqual([['manual', EUR, USD]]);
            const [conversion] = solution.conversions;
            expect(solution.order_rows.length, 'the dollars are spent').toBeGreaterThan(0);
            for (const order of solution.order_rows) expect(order.sequence, `order ${order.order_id} comes after the conversion`).toBeGreaterThan(conversion.sequence ?? Number.POSITIVE_INFINITY);
        });

        await test.step('the screen: one conversion step, with the answer’s number', async () => {
            const view = await settledOn(page, planner, since, result.result_state);
            const step = planSteps(view, 'conversion');
            await expect(step).toHaveCount(1, {timeout: UI_TIMEOUT_MS});
            await expect(step).toHaveAttribute('data-sequence', String(solution.conversions[0].sequence));
            await expect(view.getByTestId(`${PREFIX}-plan-auto-conversion-note`), 'no conversion is left to the Broker').toHaveCount(0);
        });
    });

    test('cash under the threshold stays where it is', async ({page, request, owned}) => {
        test.setTimeout(180_000);
        const seeded = await test.step('seed: two positions already on target, 4 of cash, a purchase fee of 5 per order', async () => {
            await signUp(page, request, owned);
            const suffix = uniqueSuffix();
            const brokerId = await createBroker(page, owned, `reb-idle-broker-${suffix}`);
            await saveOperatingProfile(page, brokerId, {
                profile_version: 1,
                order_modes: [
                    {
                        currency: EUR,
                        capability: {kind: 'whole_quantity', capability_id: 'mode:EUR', quantity_unit: 'asset_unit', quantity_step: '1'},
                        fees: [{fee_schedule_id: 'fee:EUR:buy', capability_id: 'mode:EUR', side: 'buy', fixed_fee: {amount: '5', currency: EUR}}],
                    },
                ],
            });
            const a = await quotedAsset(page, owned, `REB idle A ${suffix}`, 100, EUR);
            // One unit of B costs 2, which the 4 of cash could pay; with the fee of 5 it cannot: no order is possible.
            const b = await quotedAsset(page, owned, `REB idle B ${suffix}`, 2, EUR);
            await commitTransactions(page, [deposit(brokerId, EUR, 5004, suffix), purchase(brokerId, a, 30, 100, EUR, suffix), purchase(brokerId, b, 1000, 2, EUR, suffix)], 'seed the positions and the small cash');
            return {brokerId, a, b};
        });
        const {code, planner} = await openRebalancer(page);

        await test.step('Targets: the positions as they are, 60 % and 40 %', async () => {
            await walkToRouting(page, planner, [seeded.brokerId], [seeded.a, seeded.b]);
            await continueTo(planner, PREFIX, 'targets');
            await typeTarget(planner, assetKey(seeded.a), '60');
            await typeTarget(planner, assetKey(seeded.b), '40');
            await targetsReady(planner);
            await continueTo(planner, PREFIX, 'strategy');
            await continueTo(planner, PREFIX, 'review');
        });

        const {since, result} = await calculate<RebalancerAsk, RebalancerResult>(page, planner, code);
        expect(result.result_state, `no order can be paid for: the answer must be «nothing to do»; issues ${JSON.stringify(result.issues)}`).toBe('ready_no_op');

        const solution = result.primary_solution;
        if (!solution) throw new Error('A «nothing to do» answer carries its solution');
        expect({orders: solution.order_rows, transfers: solution.transfers, conversions: solution.conversions}, 'the answer moves nothing').toEqual({orders: [], transfers: [], conversions: []});

        await test.step('the screen says there is nothing to do, and lists no order or step', async () => {
            const view = await settledOn(page, planner, since, result.result_state);
            await expect(view.locator(`[data-testid="${PREFIX}-state"][data-state="no_op"]`)).toHaveCount(1, {timeout: UI_TIMEOUT_MS});
            await expect(view.getByTestId(`${PREFIX}-plan-order`)).toHaveCount(0);
            await expect(view.getByTestId(`${PREFIX}-plan-step`)).toHaveCount(0);
        });
    });

    test('a custom fidelity sends its lambda, and an empty or zero field stops Continue', async ({page, request, owned}) => {
        test.setTimeout(180_000);
        const seeded = await test.step('seed: two positions and 1250 of cash in one Broker', async () => {
            await signUp(page, request, owned);
            const suffix = uniqueSuffix();
            const brokerId = await createBroker(page, owned, `reb-fidelity-broker-${suffix}`);
            const a = await quotedAsset(page, owned, `REB fidelity A ${suffix}`, 100, EUR);
            const b = await quotedAsset(page, owned, `REB fidelity B ${suffix}`, 50, EUR);
            await commitTransactions(page, [deposit(brokerId, EUR, 6250, suffix), purchase(brokerId, a, 30, 100, EUR, suffix), purchase(brokerId, b, 40, 50, EUR, suffix)], 'seed the positions and the cash');
            return {brokerId, a, b};
        });
        const {code, planner} = await openRebalancer(page);

        await test.step('Strategy: «Custom» with zero or nothing is refused; with a figure it goes on', async () => {
            await walkToRouting(page, planner, [seeded.brokerId], [seeded.a, seeded.b]);
            await continueTo(planner, PREFIX, 'targets');
            await typeTarget(planner, assetKey(seeded.a), '40');
            await typeTarget(planner, assetKey(seeded.b), '60');
            await targetsReady(planner);
            await continueTo(planner, PREFIX, 'strategy');

            const table = planner.getByTestId(`${PREFIX}-fidelity`);
            await expect(table, 'the table is counted on the preview’s total').toHaveAttribute('data-preview', 'ready', {timeout: READ_TIMEOUT_MS});
            await expect(table).toHaveAttribute('data-stale', 'false');
            const custom = planner.locator(`[data-testid="${PREFIX}-fidelity-choice"][data-choice="custom"]`);
            await custom.click();
            await expect(custom).toHaveAttribute('data-selected', 'true');
            const input = planner.getByTestId(`${PREFIX}-fidelity-custom-input`);
            await expect(input).toBeEnabled();
            const error = planner.getByTestId(`${PREFIX}-fidelity-custom-error`);
            for (const refused of ['0', '']) {
                await input.fill(refused);
                await expect(error, `«${refused}» is refused on the field`).toBeVisible();
                await planner.getByTestId(`${PREFIX}-continue`).click();
                await expect(planner.getByTestId(`${PREFIX}-step-alert`), 'the step holds the wizard').toBeVisible();
                await expect(planner).toHaveAttribute('data-step', 'strategy');
            }
            await input.fill('20');
            await expect(error).toHaveCount(0);
            await continueTo(planner, PREFIX, 'review');
        });

        const {since, ask, result} = await calculate<RebalancerAsk, RebalancerResult>(page, planner, code);
        expect(ask.target_fidelity.kind).toBe('custom');
        expect(ask.target_fidelity.level, 'a custom fidelity names no level').toBeUndefined();
        expect(ask.target_fidelity.lambda, 'λ travels as a plain decimal').toMatch(/^\d+(\.\d+)?$/);
        expect(Number(ask.target_fidelity.lambda)).toBeGreaterThan(0);
        await settledOn(page, planner, since, result.result_state);
    });
});
