/**
 * The portfolio Rebalancer, «Invest only», end to end on real data — scenario S6 of lot T1a (project 67).
 *
 * A disposable account holds two priced positions and free cash in its own broker. The test opens the Rebalancer from
 * the Tools hub and follows the path a user takes: «copy from LibreFolio» for the broker's cash (Liquidity, which brings
 * the broker with it) and for the positions, their quantities and their stored prices (Assets, «Your Assets»); the
 * targets are typed (Targets); the strategy and the target fidelity are left as the page offers them (Strategy:
 * «Invest only», «Balanced»); «Calculate plan» runs the real engine.
 *
 * What makes «Invest only» observable. Held: A 30 × 100 = 3000 and B 40 × 50 = 2000, plus 1250 of cash: 6250 in all, the
 * cash a fifth of it — far above the threshold under which the plan leaves new cash where it is (specification §14
 * n. 10). The targets are A 40 % and B 60 % of the whole: A is 48 % today, above its target (2500 of 6250), B 32 %, below
 * it. A plan that could sell would reduce A; «Invest only» cannot, so the answer buys and only buys, and A ends at least
 * where it started, above its target: a signed gap the screen prints with a «+».
 *
 * Asserted:
 *   1. the tool's own request, captured on the wire: strategy `invest_only`, the target fidelity «Balanced» (a level,
 *      the default, never touched), the two positions with their quantities and average costs (the only `tax` fact of an
 *      «Invest only» request, for the gains of the Assets step), the broker's whole cash available and used, the targets typed;
 *   2. the answer, on what the seed guarantees only: a plan (`ready_incumbent`), no sell row, at least one order, every
 *      Asset at least where it started, A above its target (checked first: if not, the seed must be revised);
 *   3. the screen against the answer: per row of the allocation table (`RebalancerAllocationTable`) before, target and
 *      after, as weights and as values, and the signed gap; the key figures (`KpiCards`, `data-kpi`); per order the amount
 *      and the fee, and no order on screen beyond the answer's buys. Amounts on sign and digits at the currency's minor
 *      unit, weights at the two decimals of a percentage (planner/format.ts, R14): the format follows the browser's
 *      locale, the value does not.
 *
 * No oracle: whether the engine computes right is the backend tests' business; the proof is not asserted.
 *
 * The planner is read through its `data-testid`s (prefix `rebalancer-planner-`, planner/profile.ts) and the states it
 * publishes (`data-state`, `data-busy`, `data-step`, `data-view`, `data-preview`, …) and DataTable's own
 * `data-row-id`/`data-column-id` — never a text, a layout or a class. The Rebalancer is found in the catalogue by its
 * interface (`ui.component_key`, registry.ts). Ownership and cleanup: `fixtures/plannerSeed.ts`.
 *
 * Offline. No sync, no live price: the copies and the re-read before the calculation are database reads
 * (`POST /portfolio/allocation-source`), the preview and the calculation a local solver (`POST /tools/compute`,
 * `POST /tools/compute/stream`).
 */

import {expect, type Locator} from '../fixtures/playwright';
import {eventSeq, waitForEvent, waitForSettled} from '../fixtures/app-events';
import {daysAgoIso} from '../fixtures/dates';
import {prepareOnboardingAccount, registerDisposableUser} from '../fixtures/onboarding-accounts';
import {uniqueSuffix} from '../fixtures/unique';
import {
    attr,
    CALCULATION_TIMEOUT_MS,
    captureCompute,
    computedAmount,
    computedPercent,
    escapeRegExp,
    minorPlaces,
    PLANNER_PHASES,
    postedAmount,
    ratioOf,
    shows,
    streamFrom,
    TOOLS_COMPUTE_STREAM_PATH,
    UI_TIMEOUT_MS,
    type CurrencyCatalogs,
    type ExactMoney,
    type ExactNumber,
    type WireMoney,
} from '../fixtures/plannerCompute';
import {chooseCurrency, commitTransactions, continueTo, createBroker, createManualAsset, PAGE_TIMEOUT_MS, plannerTest as test, plannerToolCode, READ_TIMEOUT_MS, seedDailyQuotes} from '../fixtures/plannerSeed';

/** The Rebalancer's interface key (registry.ts): how the catalogue names the tool this spec drives. */
const COMPONENT_KEY = 'portfolio-rebalancer';
/** The Rebalancer's test id prefix (planner/profile.ts, `REBALANCER_PLANNER_PROFILE`). */
const PREFIX = 'rebalancer-planner';
const COMPLETED_EVENT = 'tool.rebalancer-plan.completed';

/** One currency for everything — cash, prices, valuation — so the plan needs no exchange rate. */
const CURRENCY = 'EUR';
/**
 * The two positions and their targets, as shares of the whole portfolio (cash included). A is above its target today,
 * B below it.
 */
const POSITIONS = [
    {tag: 'A', price: 100, units: 30, target: '40'},
    {tag: 'B', price: 50, units: 40, target: '60'},
] as const;
/** Free cash after the purchases: a fifth of the whole, 1250 of 6250. */
const CASH = 1250;
const DEPOSIT = CASH + POSITIONS.reduce((sum, position) => sum + position.price * position.units, 0);
const OVERWEIGHT = 'A';
/** The purchases, and the first of the daily quotes stored up to yesterday. */
const BUY_DAYS_AGO = 10;
const DEPOSIT_DAYS_AGO = 12;

type HeldAsset = {id: number; tag: string; name: string; price: number; units: number; target: string};

/** The wire, as much of it as this spec reads (backend schemas/pac_allocator/request.py, `RebalancerPlannerRequest`). */
type RebalancerAsk = {
    operation: string;
    valuation_currency: string;
    assets: Array<{asset_id: string; identity: {kind: string; source_asset_id?: string}; quote: (WireMoney & {quote_base_quantity: string}) | null}>;
    brokers: Array<{broker_id: string; identity: {kind: string; source_broker_id?: string}}>;
    existing_cash?: Array<{broker_id: string; available: WireMoney; selected: WireMoney}>;
    contributions?: unknown[];
    holdings?: Array<{holding_id: string; asset_id: string; broker_id: string; custody_quantity: string; economic_share: string; planning_quantity: string; quantity_unit: string}>;
    target_weights: Array<{kind: string; asset_id?: string; weight: string}>;
    order_routes: Array<{asset_id: string; broker_id: string; side: string}>;
    policy: string;
    target_fidelity: {kind: string; level?: string; lambda?: string};
    tax?: unknown;
};

/** The answer (schemas/pac_allocator/rows.py, solutions.py): the fields the screen prints. */
type ItemRow = {
    before_value: ExactMoney;
    before_weight: ExactNumber;
    target_weight: ExactNumber;
    target_value: ExactMoney;
    final_value: ExactMoney;
    final_weight: ExactNumber;
    residual: ExactMoney;
};
type AssetRow = ItemRow & {asset_id: string; buy_mid_value: ExactMoney};
type CashRow = ItemRow & {broker_id: string; currency: string};
type UninvestedPart = {before_value: ExactMoney; before_weight: ExactNumber; final_value: ExactMoney; final_weight: ExactNumber};
type OrderRow = {kind: string; order_id: string; asset_id: string; broker_id: string; cash_debit?: WireMoney; fee: WireMoney};
type RebalancerSolution = {
    asset_rows: AssetRow[];
    cash_rows: CashRow[];
    uninvested_row: {untargeted_cash: UninvestedPart; costs: UninvestedPart};
    order_rows: OrderRow[];
    plan_accounts: {initial_wealth: ExactMoney; final_wealth: ExactMoney; final_cash: ExactMoney};
    score: {wealth_loss: ExactMoney; largest_deviation_after: ExactNumber};
};
type RebalancerResult = {result_state: string; stop_reason?: string; issues: unknown[]; catalogs?: CurrencyCatalogs; primary_solution?: RebalancerSolution};

/** The sign of an exact amount's difference `left − right` (same currency). */
function compare(left: ExactMoney, right: ExactMoney, what: string): number {
    const [ln, ld] = ratioOf(left.value, what);
    const [rn, rd] = ratioOf(right.value, what);
    const difference = ln * rd - rn * ld;
    const sign = ld < 0n !== rd < 0n ? -1n : 1n;
    return difference * sign > 0n ? 1 : difference === 0n ? 0 : -1;
}

/** A section of the result: allocation, plan, exposures, ledger or proof (ResultSection.svelte). */
function resultSection(view: Locator, id: string): Locator {
    return view.locator(`[data-testid="${PREFIX}-result-section"][data-section="${attr(id)}"]`);
}

test.describe('Portfolio rebalancer — «Invest only» on real data (S6)', () => {
    test('copied from LibreFolio, targets typed, «Invest only» buys and never sells, printed as the engine answered', async ({page, request, owned}) => {
        test.setTimeout(180_000);

        const {brokerId, assets} = await test.step('seed: a disposable account holding two priced positions and a fifth of its wealth in cash', async () => {
            const user = await registerDisposableUser(request, 'reb');
            owned.user = user;
            // Every onboarding flow skipped over the API, so no guide or tour overlay competes for the clicks.
            await prepareOnboardingAccount(page, user, []);
            const suffix = uniqueSuffix();
            const brokerId = await createBroker(page, owned, `reb-invest-broker-${suffix}`);
            const assets: HeldAsset[] = [];
            for (const position of POSITIONS) {
                const name = `REB invest ${position.tag} ${suffix}`;
                const id = await createManualAsset(page, owned, name, CURRENCY);
                await seedDailyQuotes(page, id, position.price, CURRENCY, BUY_DAYS_AGO);
                assets.push({id, tag: position.tag, name, price: position.price, units: position.units, target: position.target});
            }
            await commitTransactions(
                page,
                [
                    {broker_id: brokerId, type: 'DEPOSIT', date: daysAgoIso(DEPOSIT_DAYS_AGO), cash: {code: CURRENCY, amount: String(DEPOSIT)}, description: `reb-invest deposit ${suffix}`},
                    ...assets.map((asset) => ({
                        broker_id: brokerId,
                        asset_id: asset.id,
                        type: 'BUY',
                        date: daysAgoIso(BUY_DAYS_AGO),
                        quantity: String(asset.units),
                        cash: {code: CURRENCY, amount: String(-asset.units * asset.price)},
                        description: `reb-invest purchase ${suffix}`,
                    })),
                ],
                'commit the deposit and the two purchases',
            );
            return {brokerId, assets};
        });
        const assetBySource = new Map(assets.map((asset) => [String(asset.id), asset]));
        /** The draft's key of a copied Asset (planner/copies.ts, `domainAssetKey`): checked on the Assets step's cards. */
        const draftKey = (asset: HeldAsset) => `asset:${asset.id}`;

        const {code, planner} = await test.step('the Tools hub opens the Rebalancer', async () => {
            const code = await plannerToolCode(page, COMPONENT_KEY);
            // A full load: the stores of the session read the broker and the Assets created after the sign-in.
            await page.goto('/tools');
            const hub = page.getByTestId('tools-hub');
            await expect(hub).toBeVisible({timeout: PAGE_TIMEOUT_MS});
            await waitForSettled(hub, PAGE_TIMEOUT_MS);
            const card = hub.getByTestId(`tool-card-${code}`);
            await expect(card, 'the hub offers the Rebalancer with its interface loaded').toHaveAttribute('data-interface-state', 'ready');
            await card.getByTestId('tool-open').click();
            await expect(page).toHaveURL(new RegExp(`/tools/${escapeRegExp(encodeURIComponent(code))}(?:[?#]|$)`), {timeout: PAGE_TIMEOUT_MS});
            const host = page.getByTestId('tool-host');
            await expect(host, 'the tool page settles on its interface').toHaveAttribute('data-state', 'ready', {timeout: PAGE_TIMEOUT_MS});
            await expect(host).toHaveAttribute('data-busy', 'false');
            const planner = host.getByTestId(PREFIX);
            await expect(planner).toHaveAttribute('data-view', 'wizard', {timeout: UI_TIMEOUT_MS});
            await expect(planner).toHaveAttribute('data-step', 'scenario');
            await expect(planner).toHaveAttribute('data-state', 'idle');
            return {code, planner};
        });

        await test.step(`Scenario: the plan is valued in ${CURRENCY}, the currency of every amount here`, async () => {
            await chooseCurrency(planner.getByTestId(`${PREFIX}-scenario`), `${PREFIX}-scenario-currency`, CURRENCY);
            await continueTo(planner, PREFIX, 'liquidity');
        });

        await test.step("Liquidity: the broker's cash copied from LibreFolio, all of it to use", async () => {
            await planner.getByTestId(`${PREFIX}-liquidity-copy-open`).click();
            const dialog = page.getByTestId(`${PREFIX}-liquidity-copy`);
            await expect(dialog.getByTestId(`${PREFIX}-liquidity-copy-body`), 'the brokers the account owns were not read').toHaveAttribute('data-state', 'ready', {timeout: READ_TIMEOUT_MS});
            const row = dialog.locator(`[data-testid="${PREFIX}-liquidity-copy-broker"][data-broker-id="${brokerId}"]`);
            await expect(row, 'the account owns its broker: it may be copied').toHaveAttribute('data-selectable', 'true');
            await row.getByTestId(`${PREFIX}-liquidity-copy-check`).click();
            await expect(row.getByTestId(`${PREFIX}-liquidity-copy-check`)).toHaveAttribute('aria-checked', 'true');
            await expect(row).toHaveAttribute('data-selected', 'true');
            await dialog.getByTestId(`${PREFIX}-liquidity-copy-apply`).click();
            await expect(dialog).toHaveCount(0, {timeout: UI_TIMEOUT_MS});

            const copied = planner.locator(`[data-testid="${PREFIX}-cash"][data-origin="copied"]`);
            await expect(copied, `the broker moved ${CURRENCY} only: one copied cash row`).toHaveCount(1, {timeout: UI_TIMEOUT_MS});
            await expect(copied.getByTestId(`${PREFIX}-cash-currency`)).toHaveAttribute('data-currency', CURRENCY);
            await expect(copied.getByTestId(`${PREFIX}-cash-exceeds`)).toHaveCount(0);
            await continueTo(planner, PREFIX, 'brokers');
        });

        await test.step('Brokers: the broker came with its cash, with one order mode in the currency it moved', async () => {
            const broker = planner.locator(`[data-testid="${PREFIX}-broker"][data-origin="copied"]`);
            await expect(broker).toHaveCount(1);
            await expect(broker.getByTestId(`${PREFIX}-broker-mode`)).toHaveCount(1);
            await expect(broker.getByTestId(`${PREFIX}-broker-mode`)).toHaveAttribute('data-currency', CURRENCY);
            await continueTo(planner, PREFIX, 'assets');
        });

        await test.step('Assets: «Your Assets» brings the two positions, their quantities and their stored prices', async () => {
            await planner.getByTestId(`${PREFIX}-owned-assets-open`).click();
            const dialog = page.getByTestId(`${PREFIX}-owned-assets`);
            const body = dialog.getByTestId(`${PREFIX}-owned-assets-body`);
            await expect(body, 'the positions of the account were not read').toHaveAttribute('data-state', 'ready', {timeout: READ_TIMEOUT_MS});
            for (const asset of assets) {
                await expect(body.locator(`[data-testid="${PREFIX}-owned-assets-asset"][data-asset-id="${asset.id}"]`), `${asset.name} is held in the account's broker: listed, and ticked`).toHaveAttribute('data-selected', 'true');
            }
            const count = body.getByTestId(`${PREFIX}-owned-assets-count`);
            await expect(count, 'the account holds these two Assets and nothing else').toHaveAttribute('data-total', String(assets.length));
            await expect(count).toHaveAttribute('data-selected', String(assets.length));
            await dialog.getByTestId(`${PREFIX}-owned-assets-apply`).click();
            await expect(dialog).toHaveCount(0, {timeout: UI_TIMEOUT_MS});

            for (const asset of assets) {
                const card = planner.locator(`[data-testid="${PREFIX}-asset"][data-asset-key="${attr(draftKey(asset))}"]`);
                await expect(card, `${asset.name}: one card, keyed by its Asset`).toHaveCount(1, {timeout: UI_TIMEOUT_MS});
                await expect(card, 'its stored price was copied').toHaveAttribute('data-price', 'set', {timeout: READ_TIMEOUT_MS});
                await expect(card, 'the price stays LibreFolio’s («Auto»)').toHaveAttribute('data-price-mode', 'auto');
                await expect(card.locator(`[data-testid="${PREFIX}-positions"][data-asset-key="${attr(draftKey(asset))}"]`), 'the Rebalancer shows the position it copied').toBeVisible();
            }
            await expect(planner.getByTestId(`${PREFIX}-assets`)).toHaveAttribute('data-busy', 'false', {timeout: READ_TIMEOUT_MS});
            await continueTo(planner, PREFIX, 'routing');
        });

        await test.step('Routing: each Asset may be bought on the broker', async () => {
            for (const asset of assets) {
                const route = planner.locator(`[data-testid="${PREFIX}-route"][data-asset-key="${attr(draftKey(asset))}"]`);
                await expect(route, `${asset.name}: one route on the one broker`).toHaveCount(1);
                await expect(route, 'a new route starts allowed').toHaveAttribute('data-enabled', 'true');
                await expect(route, `the broker has an order mode in ${CURRENCY}`).toHaveAttribute('data-ready', 'true');
            }
            await continueTo(planner, PREFIX, 'targets');
        });

        await test.step(`Targets: ${POSITIONS.map((position) => `${position.tag} ${position.target}%`).join(', ')} of the whole, typed`, async () => {
            const targets = planner.getByTestId(`${PREFIX}-targets`);
            for (const asset of assets) {
                const input = targets.locator(`[data-testid="${PREFIX}-target"][data-asset-key="${attr(draftKey(asset))}"]`).getByTestId(`${PREFIX}-target-input`);
                await input.fill(asset.target);
                await expect(input).toHaveValue(asset.target);
            }
            await expect(planner.getByTestId(`${PREFIX}-targets-control`), 'the targets typed add up to 100%').toHaveAttribute('data-state', 'balanced');
            // The figures of the step («Now», the total) are the preview's: the page says when they belong to the draft on screen.
            await expect(targets, 'the preview answers the targets typed').toHaveAttribute('data-preview', 'ready', {timeout: READ_TIMEOUT_MS});
            await expect(targets).toHaveAttribute('data-stale', 'false');
            // Every amount is in one currency: no rate is needed, so the FX step is not on the way (draft, `visibleSteps`).
            await continueTo(planner, PREFIX, 'strategy');
        });

        await test.step('Strategy: «Invest only» and the fidelity «Balanced», as the page offers them', async () => {
            const strategy = planner.getByTestId(`${PREFIX}-strategy`);
            await expect(strategy.locator(`[data-testid="${PREFIX}-strategy-card"][data-strategy="invest_only"]`)).toHaveAttribute('data-selected', 'true');
            await expect(strategy.locator(`[data-testid="${PREFIX}-fidelity-choice"][data-choice="balanced"]`), '«Balanced» is the default fidelity').toHaveAttribute('data-selected', 'true');
            await continueTo(planner, PREFIX, 'review');
        });

        const calculation = await test.step('Review → «Calculate plan»: the request carries «Invest only», the positions and «Balanced»; the answer buys only', async () => {
            const review = planner.getByTestId(`${PREFIX}-review`);
            await expect(review.getByTestId(`${PREFIX}-review-problems`), 'the draft is complete').toHaveCount(0);
            const calculate = review.getByTestId(`${PREFIX}-calculate`);
            await expect(calculate).toBeEnabled();

            const computed = await captureCompute<RebalancerAsk>(page);
            const since = await eventSeq(page);
            await calculate.click();
            const ask = await computed.ask();
            const {phases, answer} = streamFrom<RebalancerResult>(await computed.answer(), `POST ${TOOLS_COMPUTE_STREAM_PATH}`);
            expect([...new Set(phases)], 'the plan reports its phases, in order, before its answer').toEqual(PLANNER_PHASES);

            expect(
                ask.items.map((item) => item.tool_code),
                'one calculation, by the tool the hub opened',
            ).toEqual([code]);
            const [item] = ask.items;
            const sent = item.parameters;
            expect(sent.operation, 'a plan, not a preview').toBe('plan');
            expect(sent.valuation_currency).toBe(CURRENCY);
            expect(sent.policy, 'the strategy is «Invest only»').toBe('invest_only');
            expect(sent.target_fidelity, 'the default fidelity, «Balanced», as a level').toEqual({kind: 'level', level: 'balanced'});
            expect(
                sent.order_routes.map((route) => route.side),
                'buy routes only',
            ).toEqual(sent.order_routes.map(() => 'buy'));
            const sourceOf = new Map(sent.assets.map((asset) => [asset.asset_id, asset.identity.source_asset_id ?? null]));
            const brokerOf = new Map(sent.brokers.map((broker) => [broker.broker_id, broker.identity.source_broker_id ?? null]));
            const bySource = <T extends {source: string | null}>(rows: T[]): T[] => [...rows].sort((left, right) => String(left.source).localeCompare(String(right.source)));
            expect(bySource(sent.assets.map((asset) => ({source: asset.identity.source_asset_id ?? null, price: asset.quote ? Number(asset.quote.amount) : null, currency: asset.quote?.currency ?? null}))), 'the two Assets held, each with the price LibreFolio stores').toEqual(
                bySource(assets.map((asset) => ({source: String(asset.id), price: asset.price, currency: CURRENCY}))),
            );
            expect(
                bySource(
                    (sent.holdings ?? []).map((holding) => ({
                        source: sourceOf.get(holding.asset_id) ?? null,
                        broker: brokerOf.get(holding.broker_id) ?? null,
                        custody: Number(holding.custody_quantity),
                        share: Number(holding.economic_share),
                        planning: Number(holding.planning_quantity),
                        unit: holding.quantity_unit,
                    })),
                ),
                'the two positions, with their quantities, at the broker that holds them',
            ).toEqual(bySource(assets.map((asset) => ({source: String(asset.id), broker: String(brokerId), custody: asset.units, share: 1, planning: asset.units, unit: 'asset_unit'}))));
            const tax = (sent.tax ?? {}) as {cost_bases?: Array<{holding_id: string; average_unit_cost: WireMoney}>};
            expect(Object.keys(tax), '«Invest only» sells nothing: no tax fact beyond the average costs').toEqual(['cost_bases']);
            const heldBy = new Map((sent.holdings ?? []).map((holding) => [holding.holding_id, sourceOf.get(holding.asset_id) ?? null]));
            expect(bySource((tax.cost_bases ?? []).map((row) => ({source: heldBy.get(row.holding_id) ?? null, cost: Number(row.average_unit_cost.amount), currency: row.average_unit_cost.currency}))), 'the average cost of each position, as it was bought').toEqual(
                bySource(assets.map((asset) => ({source: String(asset.id), cost: asset.price, currency: CURRENCY}))),
            );
            expect(
                (sent.existing_cash ?? []).map((cash) => ({broker: brokerOf.get(cash.broker_id) ?? null, available: [Number(cash.available.amount), cash.available.currency], selected: [Number(cash.selected.amount), cash.selected.currency]})),
                "the broker's cash: its whole balance available, and all of it to use",
            ).toEqual([{broker: String(brokerId), available: [CASH, CURRENCY], selected: [CASH, CURRENCY]}]);
            expect(sent.contributions ?? [], 'no money but the copied cash').toEqual([]);
            expect(bySource(sent.target_weights.map((target) => ({kind: target.kind, source: target.asset_id ? (sourceOf.get(target.asset_id) ?? null) : null, weight: Number(target.weight)}))), 'the targets typed, as shares of one; no cash entry').toEqual(
                bySource(assets.map((asset) => ({kind: 'asset', source: String(asset.id), weight: Number(asset.target) / 100}))),
            );

            const outcome = answer.results.find((result) => result.correlation_id === item.correlation_id);
            if (outcome?.status !== 'success' || !outcome.result) throw new Error(`The tool did not answer the calculation with a result: ${JSON.stringify(outcome ?? answer)}`);
            const result = outcome.result;
            expect(result.result_state, `the engine must find a plan: cash a fifth of the wealth is well above the threshold; its issues: ${JSON.stringify(result.issues)}`).toBe('ready_incumbent');
            const solution = result.primary_solution;
            if (!solution) throw new Error(`A ready plan without its solution: ${JSON.stringify(result)}`);
            expect(solution.asset_rows.map((row) => row.asset_id).sort(), 'one result row per Asset sent').toEqual([...sourceOf.keys()].sort());

            // The precondition of the scenario, on the answer first: without it «Invest only» is not observable here.
            const overweight = assets.find((asset) => asset.tag === OVERWEIGHT) as HeldAsset;
            const overweightRow = solution.asset_rows.find((row) => sourceOf.get(row.asset_id) === String(overweight.id));
            if (!overweightRow || compare(overweightRow.before_value, overweightRow.target_value, 'A before vs target') <= 0) {
                throw new Error(`The seed must be revised: ${overweight.name} must start above its target value; the answer's row is ${JSON.stringify(overweightRow ?? null)}`);
            }

            expect(
                solution.order_rows.map((order) => order.kind),
                '«Invest only»: no sell row, only buys',
            ).toEqual(solution.order_rows.map(() => 'buy'));
            expect(solution.order_rows.length, 'the plan invests the free cash').toBeGreaterThan(0);
            for (const row of solution.asset_rows) {
                const name = assetBySource.get(sourceOf.get(row.asset_id) ?? '')?.name ?? row.asset_id;
                expect(compare(row.final_value, row.before_value, name), `${name}: «Invest only» reduces no position`).toBeGreaterThanOrEqual(0);
            }
            expect(compare(overweightRow.residual, {value: {kind: 'finite_decimal', value: '0'}, currency: CURRENCY}, 'A gap'), `${overweight.name} stays above its target: its gap is positive`).toBe(1);
            return {since, result, solution, sourceOf};
        });
        const {result, solution, sourceOf} = calculation;
        const places = minorPlaces(result, CURRENCY);
        const nameOf = (plannerAssetId: string): string => assetBySource.get(sourceOf.get(plannerAssetId) ?? '')?.name ?? plannerAssetId;
        const view = planner.getByTestId(`${PREFIX}-result`);

        await test.step('the run ends on the answer’s state, and says so', async () => {
            await expect(planner, 'the calculation must end').toHaveAttribute('data-busy', 'false', {timeout: CALCULATION_TIMEOUT_MS});
            await expect(planner).toHaveAttribute('data-view', 'result');
            await expect(planner, 'the run state is the answer’s').toHaveAttribute('data-state', result.result_state);
            const completed = await waitForEvent(page, COMPLETED_EVENT, {since: calculation.since, timeout: UI_TIMEOUT_MS});
            expect(completed.detail, 'the planner reports the plan it received').toMatchObject({resultState: result.result_state, issues: result.issues.length});
            await expect(view).toHaveAttribute('data-state', result.result_state);
            await expect(view, 'the result describes the draft on screen').toHaveAttribute('data-stale', 'false');
            await expect(planner.getByTestId(`${PREFIX}-refresh-notice`), 'every copied fact was found again in LibreFolio before the calculation').toHaveAttribute('data-missing', '0');
        });

        await test.step('key figures: worth today and after, costs, largest gap, cash left and orders are the answer’s', async () => {
            const tile = (kpi: string) => view.locator(`[data-testid="${PREFIX}-kpi-item"][data-kpi="${kpi}"] [data-testid="${PREFIX}-kpi-value"]`);
            const accounts = solution.plan_accounts;
            await shows(tile('value_today'), computedAmount(accounts.initial_wealth, places, false, 'worth today'), 'worth today');
            await shows(tile('value_after'), computedAmount(accounts.final_wealth, places, false, 'worth after'), 'worth after');
            await shows(tile('money_lost'), computedAmount(solution.score.wealth_loss, places, false, 'costs and fees'), 'costs and fees');
            await shows(tile('largest_deviation'), computedPercent(solution.score.largest_deviation_after, 1, 'largest gap after'), 'largest gap after, in points');
            await shows(tile('final_cash'), computedAmount(accounts.final_cash, places, false, 'cash left'), 'cash left');
            await expect.poll(async () => (await tile('orders').textContent())?.replace(/\D/g, ''), {message: 'the number of orders is the answer’s', timeout: UI_TIMEOUT_MS}).toBe(String(solution.order_rows.length));
        });

        await test.step('allocation: per row before, target and after, as weights and values, and the signed gap, are the answer’s', async () => {
            const allocation = resultSection(view, 'allocation');
            await expect(allocation, 'the allocation opens by default').toHaveAttribute('data-open', 'true');
            const table = allocation.getByTestId(`${PREFIX}-allocation-table`);
            const row = (id: string, what: string) => {
                const shown = table.locator(`[data-row-id="${attr(id)}"]`);
                return {shown, cell: (column: string) => shown.locator(`[data-column-id="${column}"]`), what};
            };
            const items: Array<{id: string; what: string; row: ItemRow; bought?: ExactMoney}> = [
                ...solution.asset_rows.map((item) => ({id: item.asset_id, what: nameOf(item.asset_id), row: item as ItemRow, bought: item.buy_mid_value})),
                ...solution.cash_rows.map((item) => ({id: `cash:${item.broker_id}:${item.currency}`, what: `cash ${item.broker_id} ${item.currency}`, row: item as ItemRow})),
            ];
            for (const item of items) {
                const {shown, cell, what} = row(item.id, item.what);
                await expect(shown, `${what}: one row`).toHaveCount(1, {timeout: UI_TIMEOUT_MS});
                await shows(cell('beforeShare'), computedPercent(item.row.before_weight, 2, `${what}, share before`), `${what}, share before`);
                await shows(cell('target'), computedPercent(item.row.target_weight, 2, `${what}, target share`), `${what}, target share`);
                await shows(cell('final'), computedPercent(item.row.final_weight, 2, `${what}, share after`), `${what}, share after`);
                await shows(cell('beforeValue'), computedAmount(item.row.before_value, places, false, `${what}, value before`), `${what}, value before`);
                await shows(cell('targetValue'), computedAmount(item.row.target_value, places, false, `${what}, target value`), `${what}, target value`);
                await shows(cell('finalValue'), computedAmount(item.row.final_value, places, false, `${what}, value after`), `${what}, value after`);
                await shows(cell('residual'), computedAmount(item.row.residual, places, true, `${what}, gap from the target`), `${what}, gap from the target`);
                if (item.bought) await shows(cell('bought'), computedAmount(item.bought, places, false, `${what}, value bought`), `${what}, value bought`);
            }
            for (const part of ['untargeted_cash', 'costs'] as const) {
                const values = solution.uninvested_row[part];
                const {shown, cell, what} = row(part, `uninvested, ${part}`);
                await expect(shown, `${what}: one row`).toHaveCount(1, {timeout: UI_TIMEOUT_MS});
                await shows(cell('beforeShare'), computedPercent(values.before_weight, 2, `${what}, share before`), `${what}, share before`);
                await shows(cell('final'), computedPercent(values.final_weight, 2, `${what}, share after`), `${what}, share after`);
                await shows(cell('beforeValue'), computedAmount(values.before_value, places, false, `${what}, value before`), `${what}, value before`);
                await shows(cell('finalValue'), computedAmount(values.final_value, places, false, `${what}, value after`), `${what}, value after`);
            }
        });

        await test.step('orders: the answer’s buys, each with its amount and fee, and no other order on screen', async () => {
            const plan = resultSection(view, 'plan');
            await expect(plan, 'the operational plan opens by default').toHaveAttribute('data-open', 'true');
            for (const order of solution.order_rows) {
                const what = `order ${order.order_id} (${nameOf(order.asset_id)})`;
                if (!order.cash_debit) throw new Error(`${what}: a buy without its amount: ${JSON.stringify(order)}`);
                const shown = plan.locator(`[data-testid="${PREFIX}-plan-orders"][data-broker="${attr(order.broker_id)}"] [data-row-id="${attr(order.order_id)}"]`);
                await expect(shown, `${what}: one row in the orders of its broker`).toHaveCount(1, {timeout: UI_TIMEOUT_MS});
                await expect(shown.getByTestId(`${PREFIX}-plan-order`), `${what}: for the Asset the answer names`).toHaveAttribute('data-asset', order.asset_id);
                await shows(shown.locator('[data-column-id="cashDebit"]'), postedAmount(order.cash_debit, places, `${what}, amount`), `${what}, amount`);
                await shows(shown.locator('[data-column-id="fee"]'), postedAmount(order.fee, places, `${what}, fee`), `${what}, fee`);
            }
            // The buys are on screen (above): the page shows those orders and no other — a sale would be one more row.
            const onScreen = plan.getByTestId(`${PREFIX}-plan-order`);
            await expect(onScreen, 'the page shows the answer’s orders and no other').toHaveCount(solution.order_rows.length);
            expect((await onScreen.evaluateAll((cells) => cells.map((cell) => cell.getAttribute('data-order')))).sort(), 'every order on screen is one of the answer’s buys').toEqual(solution.order_rows.map((order) => order.order_id).sort());
        });
    });
});
