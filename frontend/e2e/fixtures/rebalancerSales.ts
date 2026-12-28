/**
 * The one seed of the Rebalancer's sales scenarios (S7, S18, S19, and the sales of S9, project 67) and the walk the four
 * share: a disposable account, a Broker with whole units and a fixed fee of 5 EUR on purchases and sales and three manual Assets
 * held, with a little cash beside them or none at all (S7: the user who sells in order to buy). Two maxima make the plan sell one Asset at a gain and one at a loss.
 */

import {type APIRequestContext, type Locator, type Page} from './playwright';
import {daysAgoIso} from './dates';
import {prepareOnboardingAccount, registerDisposableUser} from './onboarding-accounts';
import {chooseCurrency, commitTransactions, continueTo, createBroker, createManualAsset, seedDailyQuotes, type Owned} from './plannerSeed';
import {assetKey, chooseBasket, chooseStrategy, chooseTaxPreset, copyBrokers, copyCash, copyPositions, onlyBasketKey, PREFIX, saveOperatingProfile, targetsReady, typeMaximum, typeTarget} from './rebalancerWizard';
import {uniqueSuffix} from './unique';

export const EUR = 'EUR';
const BUY_DAYS_AGO = 10;
const DEPOSIT_DAYS_AGO = 12;
/** A: above its maximum, at a gain. B: above its maximum, at a loss. C: what the money of the sales may buy. */
export const HELD = {
    a: {units: 20, cost: 80, price: 100, weight: '20', maximum: '1000'},
    b: {units: 20, cost: 112, price: 100, weight: '20', maximum: '1000'},
    c: {units: 20, cost: 50, price: 50, weight: '60', maximum: null},
} as const;
export type Tag = keyof typeof HELD;
export const TAGS = Object.keys(HELD) as Tag[];
const FEE = '5';
/** What the seed leaves beside the purchases, unless a scenario asks for none. */
const LEFT_CASH = 100;

export type Seeded = {brokerId: number; assets: Record<Tag, number>; leftCash: number};

export async function seedSales(page: Page, request: APIRequestContext, owned: Owned, regime: 'administered' | null, leftCash: number = LEFT_CASH): Promise<Seeded> {
    const user = await registerDisposableUser(request, 'reb');
    owned.user = user;
    await prepareOnboardingAccount(page, user, []);
    const suffix = uniqueSuffix();
    const brokerId = await createBroker(page, owned, `reb-sales-broker-${suffix}`);
    const fee = (side: 'buy' | 'sell') => ({fee_schedule_id: `fee:EUR:${side}`, capability_id: 'mode:EUR', side, fixed_fee: {amount: FEE, currency: EUR}});
    await saveOperatingProfile(page, brokerId, {
        profile_version: 1,
        order_modes: [{currency: EUR, capability: {kind: 'whole_quantity', capability_id: 'mode:EUR', quantity_unit: 'asset_unit', quantity_step: '1'}, fees: [fee('buy'), fee('sell')]}],
        // Absent means «declarative», the default.
        ...(regime ? {tax_regime: regime} : {}),
    });
    const assets = {} as Record<Tag, number>;
    for (const tag of TAGS) {
        const id = await createManualAsset(page, owned, `REB sales ${tag.toUpperCase()} ${suffix}`, EUR);
        await seedDailyQuotes(page, id, HELD[tag].price, EUR, BUY_DAYS_AGO);
        assets[tag] = id;
    }
    // What the purchases spend, and the cash left.
    const spent = TAGS.reduce((sum, tag) => sum + HELD[tag].units * HELD[tag].cost, 0);
    await commitTransactions(
        page,
        [
            {broker_id: brokerId, type: 'DEPOSIT', date: daysAgoIso(DEPOSIT_DAYS_AGO), cash: {code: EUR, amount: String(spent + leftCash)}, description: `reb-e2e deposit ${suffix}`},
            ...TAGS.map((tag) => ({
                broker_id: brokerId,
                asset_id: assets[tag],
                type: 'BUY',
                date: daysAgoIso(BUY_DAYS_AGO),
                quantity: String(HELD[tag].units),
                cash: {code: EUR, amount: String(-HELD[tag].units * HELD[tag].cost)},
                description: `reb-e2e purchase ${suffix}`,
            })),
        ],
        'seed the positions',
    );
    return {brokerId, assets, leftCash};
}

/** Scenario to Targets: the Broker, its cash when it has some, and its positions copied from LibreFolio, the targets and the two maxima typed. */
export async function walkToTargets(page: Page, planner: Locator, seeded: Seeded): Promise<void> {
    await chooseCurrency(planner.getByTestId(`${PREFIX}-scenario`), `${PREFIX}-scenario-currency`, EUR);
    await continueTo(planner, PREFIX, 'liquidity');
    // The liquidity copy brings the Broker, and its operating profile, with it; a Broker with no cash enters at «Brokers».
    if (seeded.leftCash > 0) await copyCash(page, planner, [seeded.brokerId]);
    await continueTo(planner, PREFIX, 'brokers');
    if (seeded.leftCash === 0) await copyBrokers(page, planner, [seeded.brokerId]);
    await continueTo(planner, PREFIX, 'assets');
    await copyPositions(
        page,
        planner,
        TAGS.map((tag) => seeded.assets[tag]),
    );
    await continueTo(planner, PREFIX, 'routing');
    await continueTo(planner, PREFIX, 'targets');
    for (const tag of TAGS) await typeTarget(planner, assetKey(seeded.assets[tag]), HELD[tag].weight);
    for (const tag of TAGS) {
        const maximum = HELD[tag].maximum;
        if (maximum) await typeMaximum(planner, assetKey(seeded.assets[tag]), maximum);
    }
    await targetsReady(planner);
}

/** Targets → Strategy «Invest and sell» → Tax. */
export async function continueToTax(planner: Locator): Promise<void> {
    await continueTo(planner, PREFIX, 'strategy');
    await chooseStrategy(planner, 'invest_and_sell');
    await continueTo(planner, PREFIX, 'tax');
}

/** Gains and losses of every Asset in the one basket of «Custom». */
export async function oneBasket(page: Page, planner: Locator, seeded: Seeded): Promise<string> {
    await chooseTaxPreset(planner, 'custom');
    const basket = await onlyBasketKey(planner);
    for (const tag of TAGS) {
        await chooseBasket(page, planner, assetKey(seeded.assets[tag]), 'gain', basket);
        await chooseBasket(page, planner, assetKey(seeded.assets[tag]), 'loss', basket);
    }
    return basket;
}
