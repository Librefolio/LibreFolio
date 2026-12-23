/**
 * The portfolio Rebalancer: a position in another currency has its unrealized gain on the first pass (PN §9.10).
 *
 * A disposable account holds, in its own broker, one manual Asset quoted in US dollars — bought at 80, quoted at 100 —
 * and some free cash in dollars. The plan is valued in euros, so the gain needs the EUR/USD rate. Before PN §9.10 only
 * the FX step read it, so the Assets step showed no gain until the user had been there; the Assets step now reads the
 * pending rates itself. The test copies the cash and the position from LibreFolio and stops on the Assets step: it never
 * opens the FX step.
 *
 * Asserted: the preview the page asked for carries the EUR/USD rate, the gain on screen is that preview's own figure
 * (signed, at the euro's minor unit), and the cell says it has no reason to wait. No oracle: the amount is the server's,
 * whose arithmetic is the backend tests' business. The EUR/USD rates are the mock data's (`populate_mock_data.py`);
 * the test stores none, so a missing rate shows as the cell's reason and fails here.
 */

import {expect, type Page} from '../fixtures/playwright';
import {daysAgoIso} from '../fixtures/dates';
import {prepareOnboardingAccount, registerDisposableUser} from '../fixtures/onboarding-accounts';
import {uniqueSuffix} from '../fixtures/unique';
import {API, attr, computedAmount, escapeRegExp, ratioOf, shows, UI_TIMEOUT_MS, type ExactMoney} from '../fixtures/plannerCompute';
import {chooseCurrency, commitTransactions, continueTo, createBroker, createManualAsset, PAGE_TIMEOUT_MS, plannerTest as test, plannerToolCode, READ_TIMEOUT_MS, seedDailyQuotes} from '../fixtures/plannerSeed';

const COMPONENT_KEY = 'portfolio-rebalancer';
const PREFIX = 'rebalancer-planner';
const VALUATION = 'EUR';
const ASSET_CURRENCY = 'USD';
const BUY_DAYS_AGO = 10;
const DEPOSIT_DAYS_AGO = 12;
/** 30 units bought at 80 and quoted at 100 dollars: a gain that no daily rate move can turn into a loss. */
const UNITS = 30;
const BUY_PRICE = 80;
const QUOTE = 100;
const DEPOSIT = 5000;

type PreviewGain = {kind: 'available'; value: ExactMoney} | {kind: 'unavailable'; reason: string};
type PreviewExchange = {
    parameters: {operation: string; fx_rates?: Record<string, string>};
    positions: Array<{holding_id: string; unrealized_gain: PreviewGain}>;
};

/** Every `preview` the page asks, with its answer: a read of the traffic, nothing is changed. */
function watchPreviews(page: Page): PreviewExchange[] {
    const exchanges: PreviewExchange[] = [];
    page.on('response', (response) => {
        const request = response.request();
        if (request.method() !== 'POST' || new URL(request.url()).pathname !== `${API}/tools/compute`) return;
        const [item] = (request.postDataJSON() as {items: Array<{parameters: PreviewExchange['parameters']}>}).items;
        if (item?.parameters.operation !== 'preview') return;
        void response
            .json()
            .then((body: {results: Array<{result?: {positions?: PreviewExchange['positions']}}>}) => {
                exchanges.push({parameters: item.parameters, positions: body.results[0]?.result?.positions ?? []});
            })
            .catch(() => undefined); // a preview cut short by a newer draft has no body to read
    });
    return exchanges;
}

test.describe('Portfolio rebalancer — the gain of a position in another currency (PN §9.10)', () => {
    test('the Assets step shows the gain on the first pass, without the FX step', async ({page, request, owned}) => {
        test.setTimeout(120_000);

        const {brokerId, assetId} = await test.step(`seed: a disposable account, a dollar Asset held in its broker and dollar cash`, async () => {
            const user = await registerDisposableUser(request, 'rebg');
            owned.user = user;
            await prepareOnboardingAccount(page, user, []);
            const suffix = uniqueSuffix();
            const brokerId = await createBroker(page, owned, `reb-gain-broker-${suffix}`);
            const assetId = await createManualAsset(page, owned, `REB gain ${suffix}`, ASSET_CURRENCY);
            await seedDailyQuotes(page, assetId, QUOTE, ASSET_CURRENCY, BUY_DAYS_AGO);
            await commitTransactions(
                page,
                [
                    {broker_id: brokerId, type: 'DEPOSIT', date: daysAgoIso(DEPOSIT_DAYS_AGO), cash: {code: ASSET_CURRENCY, amount: String(DEPOSIT)}, description: `reb-gain deposit ${suffix}`},
                    {broker_id: brokerId, asset_id: assetId, type: 'BUY', date: daysAgoIso(BUY_DAYS_AGO), quantity: String(UNITS), cash: {code: ASSET_CURRENCY, amount: String(-UNITS * BUY_PRICE)}, description: `reb-gain purchase ${suffix}`},
                ],
                'commit the deposit and the purchase',
            );
            return {brokerId, assetId};
        });

        const planner = await test.step('the Tools hub opens the Rebalancer', async () => {
            const code = await plannerToolCode(page, COMPONENT_KEY);
            await page.goto('/tools');
            const card = page.getByTestId('tools-hub').getByTestId(`tool-card-${code}`);
            await expect(card).toHaveAttribute('data-interface-state', 'ready', {timeout: PAGE_TIMEOUT_MS});
            await card.getByTestId('tool-open').click();
            await expect(page).toHaveURL(new RegExp(`/tools/${escapeRegExp(encodeURIComponent(code))}(?:[?#]|$)`), {timeout: PAGE_TIMEOUT_MS});
            const host = page.getByTestId('tool-host');
            await expect(host).toHaveAttribute('data-state', 'ready', {timeout: PAGE_TIMEOUT_MS});
            const planner = host.getByTestId(PREFIX);
            await expect(planner).toHaveAttribute('data-step', 'scenario', {timeout: UI_TIMEOUT_MS});
            return planner;
        });

        await test.step(`Scenario: the plan is valued in ${VALUATION}; Liquidity: the dollar cash copied`, async () => {
            await chooseCurrency(planner.getByTestId(`${PREFIX}-scenario`), `${PREFIX}-scenario-currency`, VALUATION);
            await continueTo(planner, PREFIX, 'liquidity');
            await planner.getByTestId(`${PREFIX}-liquidity-copy-open`).click();
            const dialog = page.getByTestId(`${PREFIX}-liquidity-copy`);
            await expect(dialog.getByTestId(`${PREFIX}-liquidity-copy-body`)).toHaveAttribute('data-state', 'ready', {timeout: READ_TIMEOUT_MS});
            const row = dialog.locator(`[data-testid="${PREFIX}-liquidity-copy-broker"][data-broker-id="${brokerId}"]`);
            await row.getByTestId(`${PREFIX}-liquidity-copy-check`).click();
            await expect(row).toHaveAttribute('data-selected', 'true');
            await dialog.getByTestId(`${PREFIX}-liquidity-copy-apply`).click();
            await expect(dialog).toHaveCount(0, {timeout: UI_TIMEOUT_MS});
            await continueTo(planner, PREFIX, 'brokers');
            await continueTo(planner, PREFIX, 'assets');
        });

        const previews = watchPreviews(page);
        const card = planner.locator(`[data-testid="${PREFIX}-asset"][data-asset-key="${attr(`asset:${assetId}`)}"]`);
        const cell = card.getByTestId(`${PREFIX}-position-gain`);

        await test.step('Assets: «Your Assets» brings the position, and its gain arrives by itself', async () => {
            await planner.getByTestId(`${PREFIX}-owned-assets-open`).click();
            const dialog = page.getByTestId(`${PREFIX}-owned-assets`);
            const body = dialog.getByTestId(`${PREFIX}-owned-assets-body`);
            await expect(body).toHaveAttribute('data-state', 'ready', {timeout: READ_TIMEOUT_MS});
            await expect(body.locator(`[data-testid="${PREFIX}-owned-assets-asset"][data-asset-id="${assetId}"]`)).toHaveAttribute('data-selected', 'true');
            await dialog.getByTestId(`${PREFIX}-owned-assets-apply`).click();
            await expect(dialog).toHaveCount(0, {timeout: UI_TIMEOUT_MS});
            await expect(card).toHaveCount(1, {timeout: UI_TIMEOUT_MS});
            await expect(cell).toHaveCount(1, {timeout: UI_TIMEOUT_MS});
        });

        await test.step('the gain on screen is the preview’s own, computed with the EUR/USD rate', async () => {
            const holding = await cell.getAttribute('data-position-key');
            const gainOf = (exchange: PreviewExchange) => exchange.positions.find((row) => row.holding_id === holding)?.unrealized_gain;
            // What the last preview says of this position: the gain counted, or the reason it gives.
            const latest = () => {
                const gain = previews.map(gainOf).filter(Boolean).at(-1);
                return gain ? (gain.kind === 'available' ? 'available' : gain.reason) : 'no preview yet';
            };
            await expect.poll(latest, {message: 'a preview must count the gain, without the FX step', timeout: READ_TIMEOUT_MS}).toBe('available');
            const answered = previews.filter((exchange) => gainOf(exchange)?.kind === 'available').at(-1) as PreviewExchange;
            const gain = gainOf(answered) as Extract<PreviewGain, {kind: 'available'}>;
            expect(gain.value.currency).toBe(VALUATION);
            const [numerator, denominator] = ratioOf(gain.value.value, 'the gain');
            if (numerator < 0n !== denominator < 0n || numerator === 0n) throw new Error(`The seed must be revised: the gain must be positive, got ${JSON.stringify(gain.value)}`);
            expect(Object.keys(answered.parameters.fx_rates ?? {}), 'the preview travelled with the rate, read on this step').toContain('EUR/USD');

            await shows(cell, computedAmount(gain.value, 2, true, 'the gain'), 'the unrealized gain');
            await expect(cell).toHaveAttribute('data-stale', 'false');
            expect(await cell.getAttribute('data-reason'), 'no reason left to show').toBeNull();
            await expect(planner, 'the FX step was never opened').toHaveAttribute('data-step', 'assets');
        });
    });
});
