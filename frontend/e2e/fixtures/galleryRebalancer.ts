/**
 * Gallery, Tools — the Portfolio rebalancer: one draft per language and viewport, then seven shots of its page.
 *
 * It follows galleryPac.ts (the draft lives in the open page only, so each language opens the planner again and builds the
 * same draft there; the language's two themes photograph it) and shares its framing, its Tool batch lock and its currency
 * picker. Read-only: the copies go through `POST /portfolio/allocation-source`, the calculation through the Tools API.
 * Every figure that depends on the day of the mock data is typed by hand: the two prices and the average prices paid; so are
 * the quantities of the Asset the Assets step shows (Microsoft). Apple's stay as copied: its maximum is measured on them.
 *
 * The draft: valuation in USD (no currency exchange); a new contribution; Interactive Brokers with a fixed fee; Apple and
 * Microsoft with their positions, as copied (every Broker the admin owns: the Rebalancer sees the portfolio as it is);
 * a maximum on Apple under what is held, so «Invest and sell» sells Apple and buys Microsoft; the «Custom» tax preset with
 * its one basket.
 *
 * Only Interactive Brokers is in the plan: Apple also sits on Brokers that only hold it («positions only»), which cannot
 * sell. Seeded admin share (read on 28/12/2026): Apple 36.6 units, 7 of them on Interactive Brokers; Microsoft 5.2. The
 * maximum must stay reachable by selling those 7: above the 29.6 units held elsewhere, below the 36.6 held in all.
 */

import {expect, type Locator, type Page} from './playwright';
import type {PacIds} from './galleryPac';
import {chooseCurrency, framePacBlock, withToolBatches} from './galleryPac';
import {assetKey, brokerKey, openRebalancer, PREFIX, typeTarget} from './rebalancerWizard';
import {chooseBasket, chooseStrategy, chooseTaxPreset, copyBrokers, navSteps, onlyBasketKey, typeMaximum} from './rebalancerWizard';

export const REBALANCER_SCENARIO = {
    valuationCurrency: 'USD',
    contribution: {label: 'Savings', amount: '800'},
    ibUsdFixedFee: '1',
    /** Typed by hand, so the shots do not follow the day of the mock data. */
    prices: {apple: '265', microsoft: '430'},
    /** The average price paid, per unit, in the valuation currency, position by position (repeating): Microsoft's two show a gain and a loss. */
    costs: {apple: ['190'], microsoft: ['390', '455']},
    /** The quantities of the positions the Assets shot shows, position by position. */
    microsoftQuantities: ['3', '2'],
    targets: {apple: '60', microsoft: '40'},
    /** A limit to show in the Targets step: the most Apple may be worth after the plan. */
    appleMaximum: '9000',
} as const;

export type RebalancerStep = 'scenario' | 'liquidity' | 'brokers' | 'assets' | 'routing' | 'targets' | 'strategy' | 'tax' | 'review';

export interface RebalancerDraft {
    planner: Locator;
    keys: {ib: string; apple: string; microsoft: string};
}

const READ_TIMEOUT = 20_000;
/** As galleryPac's: past the tool's own client timeout the planner shows its error, which the state assertion names. */
const CALCULATION_TIMEOUT = 75_000;

/** Go to a wizard step from the step list and end on it. */
export async function goToRebalancerStep(page: Page, planner: Locator, step: RebalancerStep): Promise<Locator> {
    await expect(planner, 'the planner is not on its wizard').toHaveAttribute('data-view', 'wizard');
    if ((await planner.getAttribute('data-step')) !== step) {
        const steps = await navSteps(planner);
        await steps.and(page.locator(`[data-step="${step}"]`)).click();
        await expect(planner).toHaveAttribute('data-step', step);
        await expect.poll(() => planner.getByTestId(`${PREFIX}-step`).evaluate((element) => element.contains(document.activeElement)), {message: `the ${step} step never took the focus`}).toBe(true);
    }
    const section = planner.getByTestId(`${PREFIX}-step`);
    await expect(section).toHaveAttribute('data-step', step);
    return section;
}

function assetCard(planner: Locator, key: string): Locator {
    return planner.locator(`[data-testid="${PREFIX}-asset"][data-asset-key="${key}"]`);
}

/** «Your Assets»: untick all, tick Apple and Microsoft, add — their positions come with them. */
async function copyTwoAssets(page: Page, planner: Locator, assetIds: readonly number[]): Promise<void> {
    await planner.getByTestId(`${PREFIX}-owned-assets-open`).click();
    const dialog = page.getByTestId(`${PREFIX}-owned-assets`);
    const body = dialog.getByTestId(`${PREFIX}-owned-assets-body`);
    await expect(body, 'the positions of the admin were not read').toHaveAttribute('data-state', 'ready', {timeout: READ_TIMEOUT});
    await body.getByTestId(`${PREFIX}-owned-assets-none`).click();
    const count = body.getByTestId(`${PREFIX}-owned-assets-count`);
    await expect(count).toHaveAttribute('data-selected', '0');
    for (const assetId of assetIds) {
        const row = body.locator(`[data-testid="${PREFIX}-owned-assets-asset"][data-asset-id="${assetId}"]`);
        await expect(row, `Asset ${assetId} is not held in a Broker the admin owns: check populate_mock_data.py`).toBeVisible();
        await row.getByTestId(`${PREFIX}-owned-assets-check`).check();
        await expect(row).toHaveAttribute('data-selected', 'true');
    }
    await expect(count).toHaveAttribute('data-selected', String(assetIds.length));
    await dialog.getByTestId(`${PREFIX}-owned-assets-apply`).click();
    await expect(dialog).toHaveCount(0);
}

/** The price by hand, the average price paid on every position of the Asset and, when given, each position's quantity. */
async function typePriceAndCost(planner: Locator, key: string, price: string, costs: readonly string[], quantities?: readonly string[]): Promise<void> {
    const card = assetCard(planner, key);
    await card.getByTestId(`${PREFIX}-asset-price-mode-manual`).click();
    const priceInput = card.getByTestId(`${PREFIX}-asset-price-input`);
    await priceInput.fill(price);
    await expect(priceInput).toHaveValue(price);
    const cells = card.getByTestId(`${PREFIX}-position-cost-cell`);
    await expect(cells, 'the Asset came without a position').not.toHaveCount(0);
    const positionKeys = await cells.evaluateAll((items) => items.map((item) => item.getAttribute('data-position-key') ?? ''));
    for (const [index, positionKey] of positionKeys.entries()) {
        const cost = costs[index % costs.length];
        const cell = cells.and(planner.page().locator(`[data-position-key="${positionKey}"]`));
        if ((await cell.getAttribute('data-mode')) !== 'manual') await cell.getByTestId(`${PREFIX}-position-cost-mode-manual`).click();
        await expect(cell).toHaveAttribute('data-mode', 'manual');
        const input = cell.getByTestId(`${PREFIX}-position-cost`);
        await input.fill(cost);
        await expect(input).toHaveValue(cost);
        if (!quantities) continue;
        const quantity = quantities[index % quantities.length];
        const field = card.locator(`[data-testid="${PREFIX}-position-quantity-cell"][data-position-key="${positionKey}"]`).getByTestId(`${PREFIX}-position-quantity`);
        await field.fill(quantity);
        await expect(field).toHaveValue(quantity);
    }
}

/** Build the draft, step by step, and end on the Review with nothing left to complete. */
export async function buildRebalancerDraft(page: Page, ids: PacIds): Promise<RebalancerDraft> {
    const s = REBALANCER_SCENARIO;
    const {planner} = await openRebalancer(page);
    const keys = {ib: brokerKey(ids.brokers.ib), apple: assetKey(ids.assets.apple), microsoft: assetKey(ids.assets.microsoft)};

    await withToolBatches(
        page,
        async () => {
            await chooseCurrency(planner.getByTestId(`${PREFIX}-scenario`), `${PREFIX}-scenario-currency`, s.valuationCurrency);

            await goToRebalancerStep(page, planner, 'liquidity');
            await planner.getByTestId(`${PREFIX}-contribution-add`).click();
            const contribution = planner.getByTestId(`${PREFIX}-contribution`);
            await expect(contribution).toHaveCount(1);
            // A label of the user's own stays the same in every language.
            await contribution.getByTestId(`${PREFIX}-contribution-label`).fill(s.contribution.label);
            await contribution.getByTestId(`${PREFIX}-contribution-amount`).fill(s.contribution.amount);

            await goToRebalancerStep(page, planner, 'brokers');
            await copyBrokers(page, planner, [ids.brokers.ib]);
            await planner.locator(`[data-testid="${PREFIX}-broker"][data-broker-key="${keys.ib}"]`).getByTestId(`${PREFIX}-broker-edit`).click();
            const editor = page.getByTestId(`${PREFIX}-broker-editor`);
            await expect(editor.getByTestId(`${PREFIX}-broker-editor-panel`)).toBeVisible();
            await editor.locator(`[data-testid="${PREFIX}-mode"][data-currency="USD"]`).getByTestId(`${PREFIX}-mode-fee-fixed`).fill(s.ibUsdFixedFee);
            await editor.getByTestId(`${PREFIX}-broker-editor-apply`).click();
            await expect(editor).toHaveCount(0);

            await goToRebalancerStep(page, planner, 'assets');
            await copyTwoAssets(page, planner, [ids.assets.apple, ids.assets.microsoft]);
            await typePriceAndCost(planner, keys.apple, s.prices.apple, s.costs.apple);
            await typePriceAndCost(planner, keys.microsoft, s.prices.microsoft, s.costs.microsoft, s.microsoftQuantities);

            await goToRebalancerStep(page, planner, 'routing');

            await goToRebalancerStep(page, planner, 'targets');
            await typeTarget(planner, keys.apple, s.targets.apple);
            await typeTarget(planner, keys.microsoft, s.targets.microsoft);
            await typeMaximum(planner, keys.apple, s.appleMaximum);

            // Selling: the tax step appears, and a maximum under what is held is no longer a problem.
            await goToRebalancerStep(page, planner, 'strategy');
            await chooseStrategy(planner, 'invest_and_sell');

            await goToRebalancerStep(page, planner, 'tax');
            await chooseTaxPreset(planner, 'custom');
            const basket = await onlyBasketKey(planner);
            for (const key of [keys.apple, keys.microsoft]) {
                await chooseBasket(page, planner, key, 'gain', basket);
                await chooseBasket(page, planner, key, 'loss', basket);
            }

            await goToRebalancerStep(page, planner, 'review');
        },
        PREFIX,
    );
    return {planner, keys};
}

/** Calculate the draft and end on a plan that sells and buys. */
export async function calculateRebalancerPlan(page: Page, draft: RebalancerDraft): Promise<void> {
    const {planner} = draft;
    await goToRebalancerStep(page, planner, 'review');
    await withToolBatches(
        page,
        async () => {
            const review = planner.getByTestId(`${PREFIX}-review`);
            await expect(review.getByTestId(`${PREFIX}-review-problems`)).toHaveCount(0);
            await review.getByTestId(`${PREFIX}-calculate`).click();
            // The result view replaces the wizard once the run has an answer to show.
            await expect(planner).toHaveAttribute('data-view', 'result', {timeout: CALCULATION_TIMEOUT});
            await expect(planner, 'the calculation is still running').toHaveAttribute('data-busy', 'false', {timeout: CALCULATION_TIMEOUT});
            await expect(planner, 'the calculation did not end on a plan').toHaveAttribute('data-state', 'ready_incumbent');
        },
        PREFIX,
    );
    const plan = resultSection(planner, 'plan');
    await expect(plan).toHaveAttribute('data-open', 'true');
    await expect(plan.getByTestId(`${PREFIX}-plan-sales`), 'the plan sells nothing: change the targets or the prices').not.toHaveCount(0);
    await expect(plan.getByTestId(`${PREFIX}-plan-orders`), 'the plan buys nothing: change the targets or the prices').not.toHaveCount(0);
}

function resultSection(planner: Locator, id: 'allocation' | 'plan' | 'taxes'): Locator {
    return planner.getByTestId(`${PREFIX}-result`).locator(`[data-testid="${PREFIX}-result-section"][data-section="${id}"]`);
}

// ---------------------------------------------------------------------------
// The shots: each function frames its block and returns the region the shot settles. A table wider than its card is
// scrolled inside it (design system, rule 14) to the columns the shot is about, and each frame ends asserting its subject
// is in view: a subject cut away is a red, not a quiet photo.
// ---------------------------------------------------------------------------

/** The mobile project emulates a touch phone. */
async function isPhone(page: Page): Promise<boolean> {
    return page.evaluate(() => navigator.maxTouchPoints > 0);
}

/** Scroll the table so that the column of `cell` starts, or ends, at the card's edge; the page does not move vertically. */
async function alignColumn(cell: Locator, inline: 'start' | 'end'): Promise<void> {
    await cell.evaluate((element, edge) => element.closest('td')?.scrollIntoView({behavior: 'instant', block: 'nearest', inline: edge}), inline);
}

/** Scroll the box that scrolls sideways around `element` to its end. */
async function scrollTableToEnd(element: Locator): Promise<void> {
    await element.evaluate((start) => {
        for (let node = start.parentElement; node; node = node.parentElement) {
            if (node.scrollWidth > node.clientWidth && ['auto', 'scroll'].includes(getComputedStyle(node).overflowX)) {
                node.scrollLeft = node.scrollWidth;
                return;
            }
        }
    });
}

/**
 * Desktop, Targets: at 1280 px the table is a little wider than its card, and scrolled to its end it loses the names. The
 * distribution bars step aside for this shot, as they do by default on a phone («Columns» brings them back), and the table
 * fits: names, «Now», targets and limits whole. The choice is kept for the next theme and language, so ask before clicking.
 */
async function hideDistributionColumn(page: Page, step: Locator, targets: Locator): Promise<void> {
    await expect(targets.getByTestId('dt-header-asset')).toBeVisible();
    const header = targets.getByTestId('dt-header-bar');
    if ((await header.count()) === 0) return;
    await step.getByTestId(`${PREFIX}-targets-columns`).getByTestId('column-visibility-toggle').click();
    const dropdown = page.getByTestId('column-visibility-dropdown');
    await dropdown.getByTestId('column-visibility-item-bar').click();
    await expect(header, 'the distribution column is still shown').toHaveCount(0);
    // Closed by a click outside, which goes no further; then no control keeps the focus in the shot.
    await page.mouse.click(2, 2);
    await expect(dropdown, 'the column selector is still open').toBeHidden();
    await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
}

/**
 * The Targets table from its first column and whole in its card. A sideways scroll slides the names under the pinned
 * selection column, which `toBeInViewport` does not see: the two boxes are compared.
 */
async function expectNamesColumnWhole(targets: Locator): Promise<void> {
    await expect
        .poll(
            async () => {
                const pinned = await targets.getByTestId('dt-select-header').boundingBox();
                const names = await targets.getByTestId('dt-header-asset').boundingBox();
                return pinned && names ? Math.round(names.x - (pinned.x + pinned.width)) : Number.NaN;
            },
            {message: 'the names column is under the pinned selection column: the table is scrolled sideways'},
        )
        .toBeGreaterThanOrEqual(-1);
    const scroller = targets.getByTestId('dt-scroll');
    await expect.poll(() => scroller.evaluate((box) => ({left: box.scrollLeft, hidden: box.scrollWidth - box.clientWidth})), {message: 'the Targets table does not fit its card'}).toEqual({left: 0, hidden: 0});
}

/** The blocks a 720 px desktop screen cuts: their shots take a taller one (galleryTallShots.ts). */
export function rebalancerTallBlocks(draft: RebalancerDraft): {strategy: Locator; tax: Locator; result: Locator} {
    return {
        strategy: draft.planner.getByTestId(`${PREFIX}-fidelity`),
        tax: draft.planner.getByTestId(`${PREFIX}-tax-assets`),
        result: resultSection(draft.planner, 'allocation'),
    };
}

export async function frameRebalancerAssets(page: Page, draft: RebalancerDraft): Promise<Locator> {
    const step = await goToRebalancerStep(page, draft.planner, 'assets');
    const card = assetCard(draft.planner, draft.keys.microsoft);
    const positions = card.getByTestId(`${PREFIX}-positions`);
    await expect(positions).toBeVisible();
    await framePacBlock(page, {first: card, last: positions}, PREFIX);
    // Desktop: quantity, average cost, value and unrealized gain. A phone's card holds quantity and average cost, and its
    // table offers no value or gain column.
    const quantities = positions.getByTestId(`${PREFIX}-position-quantity`);
    const costs = positions.getByTestId(`${PREFIX}-position-cost`);
    await expect(quantities).toHaveCount(REBALANCER_SCENARIO.microsoftQuantities.length);
    if (await isPhone(page)) {
        await alignColumn(quantities.first(), 'start');
        for (const quantity of await quantities.all()) await expect(quantity, 'the quantity is cut away').toBeInViewport({ratio: 1});
        for (const cost of await costs.all()) await expect(cost, 'the average cost is out of view').toBeInViewport();
    } else {
        const values = positions.getByTestId(`${PREFIX}-position-value`);
        const gains = positions.getByTestId(`${PREFIX}-position-gain`);
        await expect(values).toHaveCount(REBALANCER_SCENARIO.microsoftQuantities.length);
        await expect(gains).toHaveCount(REBALANCER_SCENARIO.microsoftQuantities.length);
        await alignColumn(gains.first(), 'end');
        for (const subject of [...(await quantities.all()), ...(await costs.all())]) await expect(subject, 'quantity or average cost is out of view').toBeInViewport();
        for (const subject of [...(await values.all()), ...(await gains.all())]) await expect(subject, 'value or gain is cut away').toBeInViewport({ratio: 1});
    }
    return step;
}

export async function frameRebalancerTargets(page: Page, draft: RebalancerDraft): Promise<Locator> {
    const step = await goToRebalancerStep(page, draft.planner, 'targets');
    const targets = step.getByTestId(`${PREFIX}-targets`);
    const phone = await isPhone(page);
    if (!phone) await hideDistributionColumn(page, step, targets);
    await framePacBlock(page, {first: step, last: targets, fallback: targets}, PREFIX);
    const maximum = targets.locator(`[data-testid="${PREFIX}-limit"][data-asset-key="${draft.keys.apple}"]`).getByTestId(`${PREFIX}-limit-maximum`);
    // A phone's table cannot hold both ends: it shows the limits. The desktop's is shown from its names.
    if (phone) await scrollTableToEnd(maximum);
    else await expectNamesColumnWhole(targets);
    await expect(maximum, 'the limit is cut away').toBeInViewport({ratio: 1});
    await expect(targets.locator(`[data-testid="${PREFIX}-target-input"]`).first()).toBeInViewport();
    return step;
}

export async function frameRebalancerStrategy(page: Page, draft: RebalancerDraft): Promise<Locator> {
    const step = await goToRebalancerStep(page, draft.planner, 'strategy');
    const fidelity = step.getByTestId(`${PREFIX}-fidelity`);
    await expect(fidelity).toBeVisible();
    await framePacBlock(page, {first: step, last: fidelity, fallback: step.getByTestId(`${PREFIX}-strategy`)}, PREFIX);
    return step;
}

export async function frameRebalancerTax(page: Page, draft: RebalancerDraft): Promise<Locator> {
    const step = await goToRebalancerStep(page, draft.planner, 'tax');
    const assets = step.getByTestId(`${PREFIX}-tax-assets`);
    await expect(assets).toBeVisible();
    if (await isPhone(page)) {
        // The preset and its basket: the phone's screen cannot hold the Brokers above them too.
        const baskets = step.getByTestId(`${PREFIX}-tax-baskets`);
        await framePacBlock(page, {first: step.getByTestId(`${PREFIX}-tax-preset`), last: baskets}, PREFIX);
    } else {
        await framePacBlock(page, {first: step, last: assets, fallback: step}, PREFIX);
    }
    await expect(step.getByTestId(`${PREFIX}-tax-basket-rate`), 'the basket’s rate is out of view').toBeInViewport({ratio: 1});
    return step;
}

export async function frameRebalancerResult(page: Page, draft: RebalancerDraft): Promise<Locator> {
    const result = draft.planner.getByTestId(`${PREFIX}-result`);
    await expect(result).toHaveAttribute('data-stale', 'false');
    const outcome = result.getByTestId(`${PREFIX}-outcome`);
    await expect(outcome).toHaveAttribute('data-state', 'ready_incumbent');
    // An unproven plan would document a degraded state.
    await expect(outcome.locator(`[data-testid="${PREFIX}-outcome-badge"][data-badge="proof"]`)).toHaveAttribute('data-tone', 'success');
    const allocation = resultSection(draft.planner, 'allocation');
    await expect(allocation).toHaveAttribute('data-open', 'true');
    await framePacBlock(page, {first: outcome, last: allocation, fallback: outcome}, PREFIX);
    return result;
}

export async function frameRebalancerPlan(page: Page, draft: RebalancerDraft): Promise<Locator> {
    const plan = resultSection(draft.planner, 'plan');
    await expect(plan).toHaveAttribute('data-open', 'true');
    const ibSales = plan.locator(`[data-testid="${PREFIX}-plan-sales"][data-broker="${draft.keys.ib}"]`);
    await expect(ibSales, 'Interactive Brokers sells nothing').toBeVisible();
    await framePacBlock(page, {first: plan, last: ibSales, fallback: plan}, PREFIX);
    return plan;
}

export async function frameRebalancerTaxes(page: Page, draft: RebalancerDraft): Promise<Locator> {
    const taxes = resultSection(draft.planner, 'taxes');
    await expect(taxes).toHaveAttribute('data-open', 'true');
    await framePacBlock(page, {first: taxes, last: taxes}, PREFIX);
    return taxes;
}
