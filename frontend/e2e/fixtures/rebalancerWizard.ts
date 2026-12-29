/**
 * The portfolio Rebalancer's wizard, as several scenarios of lot T1a drive it (project 67): open the Tool, copy from
 * LibreFolio, type the targets, calculate, and read the run it ends on.
 *
 * The rows are the spec's own (fixtures/plannerSeed.ts). Everything is read through the planner's `data-testid`s (prefix
 * `rebalancer-planner-`, planner/profile.ts) and the states it publishes, never a text, a layout or a class.
 */

import {expect, type Locator, type Page} from './playwright';
import {eventSeq, waitForEvent} from './app-events';
import {API, attr, CALCULATION_TIMEOUT_MS, captureCompute, jsonFrom, PLANNER_PHASES, streamFrom, TOOLS_COMPUTE_STREAM_PATH, UI_TIMEOUT_MS} from './plannerCompute';
import {PAGE_TIMEOUT_MS, plannerToolCode, READ_TIMEOUT_MS} from './plannerSeed';

/** The Rebalancer's interface key (registry.ts): how the catalogue names the tool. */
const COMPONENT_KEY = 'portfolio-rebalancer';
/** The Rebalancer's test id prefix (planner/profile.ts, `REBALANCER_PLANNER_PROFILE`). */
export const PREFIX = 'rebalancer-planner';
const COMPLETED_EVENT = 'tool.rebalancer-plan.completed';

/** The draft's keys of copied rows (planner/copies.ts) and of a cash entry (draft.svelte.ts, `cashEntryKey`). */
export const assetKey = (assetId: number): string => `asset:${assetId}`;
export const brokerKey = (brokerId: number): string => `broker:${brokerId}`;
export const cashEntryKey = (brokerId: number, currency: string): string => `cash-entry:${brokerKey(brokerId)}:${currency}`;

/** Write the operating profile of a Broker this test owns (the Broker's own, never a seeded one). */
export async function saveOperatingProfile(page: Page, brokerId: number, profile: Record<string, unknown>): Promise<void> {
    const response = await page.request.patch(`${API}/brokers/${brokerId}`, {data: {operating_profile: profile}});
    const body = await jsonFrom<{results?: Array<{success: boolean}>}>(response, 'write the operating profile');
    expect(
        body.results?.every((item) => item.success),
        `the profile is stored: ${JSON.stringify(body)}`,
    ).not.toBe(false);
}

export type StoredProfile = {
    order_modes: Array<{currency: string; capability: Record<string, unknown>; fees: Array<{side: string; fixed_fee?: {amount: string; currency: string} | null}>}>;
    conversion_mode?: string;
};

export async function readOperatingProfile(page: Page, brokerId: number): Promise<StoredProfile | null> {
    const broker = await jsonFrom<{operating_profile: StoredProfile | null}>(await page.request.get(`${API}/brokers/${brokerId}`), 'read the Broker');
    return broker.operating_profile;
}

/** The Tool's page, settled on its first step. Called after the seed: a full load reads the Broker and the Assets. */
export async function openRebalancer(page: Page): Promise<{code: string; planner: Locator}> {
    const code = await plannerToolCode(page, COMPONENT_KEY);
    await page.goto(`/tools/${encodeURIComponent(code)}`);
    const host = page.getByTestId('tool-host');
    await expect(host, 'the tool page settles on its interface').toHaveAttribute('data-state', 'ready', {timeout: PAGE_TIMEOUT_MS});
    await expect(host).toHaveAttribute('data-busy', 'false');
    const planner = host.getByTestId(PREFIX);
    await expect(planner).toHaveAttribute('data-step', 'scenario', {timeout: UI_TIMEOUT_MS});
    return {code, planner};
}

/** Liquidity: the whole cash of these Brokers, copied from LibreFolio. */
export async function copyCash(page: Page, planner: Locator, brokerIds: readonly number[]): Promise<void> {
    await planner.getByTestId(`${PREFIX}-liquidity-copy-open`).click();
    const dialog = page.getByTestId(`${PREFIX}-liquidity-copy`);
    await expect(dialog.getByTestId(`${PREFIX}-liquidity-copy-body`), 'the Brokers the account owns were not read').toHaveAttribute('data-state', 'ready', {timeout: READ_TIMEOUT_MS});
    for (const brokerId of brokerIds) {
        const row = dialog.locator(`[data-testid="${PREFIX}-liquidity-copy-broker"][data-broker-id="${brokerId}"]`);
        await expect(row, 'the account owns its Broker: it may be copied').toHaveAttribute('data-selectable', 'true');
        await row.getByTestId(`${PREFIX}-liquidity-copy-check`).click();
        await expect(row).toHaveAttribute('data-selected', 'true');
    }
    await dialog.getByTestId(`${PREFIX}-liquidity-copy-apply`).click();
    await expect(dialog).toHaveCount(0, {timeout: UI_TIMEOUT_MS});
}

/** Assets: «Your Assets» brings the positions, ticked, with their stored prices. */
export async function copyPositions(page: Page, planner: Locator, assetIds: readonly number[]): Promise<void> {
    await planner.getByTestId(`${PREFIX}-owned-assets-open`).click();
    const dialog = page.getByTestId(`${PREFIX}-owned-assets`);
    const body = dialog.getByTestId(`${PREFIX}-owned-assets-body`);
    await expect(body, 'the positions of the account were not read').toHaveAttribute('data-state', 'ready', {timeout: READ_TIMEOUT_MS});
    for (const assetId of assetIds) {
        await expect(body.locator(`[data-testid="${PREFIX}-owned-assets-asset"][data-asset-id="${assetId}"]`), 'a held Asset is listed, and ticked').toHaveAttribute('data-selected', 'true');
    }
    await dialog.getByTestId(`${PREFIX}-owned-assets-apply`).click();
    await expect(dialog).toHaveCount(0, {timeout: UI_TIMEOUT_MS});
    for (const assetId of assetIds) {
        const card = planner.locator(`[data-testid="${PREFIX}-asset"][data-asset-key="${attr(assetKey(assetId))}"]`);
        await expect(card, 'its stored price was copied').toHaveAttribute('data-price', 'set', {timeout: READ_TIMEOUT_MS});
    }
    await expect(planner.getByTestId(`${PREFIX}-assets`)).toHaveAttribute('data-busy', 'false', {timeout: READ_TIMEOUT_MS});
}

/** Targets: add the cash of one Broker in one currency as an entry of its own. */
export async function addCashEntry(page: Page, planner: Locator, brokerId: number, currency: string): Promise<string> {
    await planner.getByTestId(`${PREFIX}-targets`).getByTestId(`${PREFIX}-cash-entry-add`).click();
    const dialog = page.getByTestId(`${PREFIX}-cash-entry-dialog`);
    const choice = dialog.locator(`[data-testid="${PREFIX}-cash-entry-choice"][data-currency="${currency}"][data-broker-key="${attr(brokerKey(brokerId))}"]`);
    await choice.click();
    await expect(dialog).toHaveCount(0, {timeout: UI_TIMEOUT_MS});
    return cashEntryKey(brokerId, currency);
}

export async function typeTarget(planner: Locator, key: string, weight: string): Promise<void> {
    const input = planner
        .getByTestId(`${PREFIX}-targets`)
        .locator(`[data-testid="${PREFIX}-target"][data-asset-key="${attr(key)}"]`)
        .getByTestId(`${PREFIX}-target-input`);
    await input.fill(weight);
    await expect(input).toHaveValue(weight);
}

/** The targets add up, and the preview answers the draft typed. */
export async function targetsReady(planner: Locator): Promise<void> {
    const targets = planner.getByTestId(`${PREFIX}-targets`);
    await expect(planner.getByTestId(`${PREFIX}-targets-control`), 'the targets typed add up to 100%').toHaveAttribute('data-state', 'balanced');
    await expect(targets, 'the preview answers the targets typed').toHaveAttribute('data-preview', 'ready', {timeout: READ_TIMEOUT_MS});
    await expect(targets).toHaveAttribute('data-stale', 'false');
}

export type Calculation<P, R> = {since: number; ask: P; result: R};

/** Review → «Calculate plan»: the request and the answer as the server read and wrote them. */
export async function calculate<P extends {operation: string}, R>(page: Page, planner: Locator, code: string): Promise<Calculation<P, R>> {
    const review = planner.getByTestId(`${PREFIX}-review`);
    await expect(review.getByTestId(`${PREFIX}-review-problems`), 'the draft is complete').toHaveCount(0);
    const button = review.getByTestId(`${PREFIX}-calculate`);
    await expect(button).toBeEnabled();
    const computed = await captureCompute<P>(page);
    const since = await eventSeq(page);
    await button.click();
    const asked = await computed.ask();
    const {phases, answer} = streamFrom<R>(await computed.answer(), `POST ${TOOLS_COMPUTE_STREAM_PATH}`);
    expect([...new Set(phases)], 'the plan reports its phases, in order, before its answer').toEqual(PLANNER_PHASES);
    expect(
        asked.items.map((item) => item.tool_code),
        'one calculation, by the tool opened',
    ).toEqual([code]);
    const [item] = asked.items;
    expect(item.parameters.operation, 'a plan, not a preview').toBe('plan');
    const outcome = answer.results.find((result) => result.correlation_id === item.correlation_id);
    if (outcome?.status !== 'success' || !outcome.result) throw new Error(`The tool did not answer the calculation with a result: ${JSON.stringify(outcome ?? answer)}`);
    return {since, ask: item.parameters, result: outcome.result};
}

/** The run ended on the answer's state, and its result describes the draft on screen. */
export async function settledOn(page: Page, planner: Locator, since: number, state: string): Promise<Locator> {
    await expect(planner, 'the calculation must end').toHaveAttribute('data-busy', 'false', {timeout: CALCULATION_TIMEOUT_MS});
    await expect(planner).toHaveAttribute('data-view', 'result');
    await expect(planner, 'the run state is the answer’s').toHaveAttribute('data-state', state);
    const completed = await waitForEvent(page, COMPLETED_EVENT, {since, timeout: UI_TIMEOUT_MS});
    expect(completed.detail, 'the planner reports the answer it received').toMatchObject({resultState: state});
    const view = planner.getByTestId(`${PREFIX}-result`);
    await expect(view).toHaveAttribute('data-state', state);
    await expect(view, 'the result describes the draft on screen').toHaveAttribute('data-stale', 'false');
    return view;
}

// ---------------------------------------------------------------------------
// «Invest and sell» and the tax step (scenarios of lot T1b)
// ---------------------------------------------------------------------------

/** Brokers: «Choose existing Broker», the way a Broker with no cash enters the plan. */
export async function copyBrokers(page: Page, planner: Locator, brokerIds: readonly number[]): Promise<void> {
    await planner.getByTestId(`${PREFIX}-broker-copy-open`).click();
    const dialog = page.getByTestId(`${PREFIX}-broker-copy`);
    await expect(dialog.getByTestId(`${PREFIX}-broker-copy-body`), 'the Brokers the account owns were not read').toHaveAttribute('data-state', 'ready', {timeout: READ_TIMEOUT_MS});
    for (const brokerId of brokerIds) {
        const row = dialog.locator(`[data-testid="${PREFIX}-broker-copy-broker"][data-broker-id="${brokerId}"]`);
        await expect(row, 'the account owns its Broker: it may be copied').toHaveAttribute('data-selectable', 'true');
        await row.getByTestId(`${PREFIX}-broker-copy-check`).click();
        await expect(row).toHaveAttribute('data-selected', 'true');
    }
    await dialog.getByTestId(`${PREFIX}-broker-copy-apply`).click();
    await expect(dialog).toHaveCount(0, {timeout: UI_TIMEOUT_MS});
    for (const brokerId of brokerIds) {
        await expect(planner.locator(`[data-testid="${PREFIX}-broker"][data-broker-key="${attr(brokerKey(brokerId))}"]`), 'the Broker is in the plan').toHaveCount(1, {timeout: UI_TIMEOUT_MS});
    }
}

/** Targets: the maximum of one entry, an amount in the valuation currency. */
export async function typeMaximum(planner: Locator, key: string, amount: string): Promise<void> {
    const input = planner
        .getByTestId(`${PREFIX}-targets`)
        .locator(`[data-testid="${PREFIX}-limit"][data-asset-key="${attr(key)}"]`)
        .getByTestId(`${PREFIX}-limit-maximum`);
    await input.fill(amount);
    await expect(input).toHaveValue(amount);
}

export async function chooseStrategy(planner: Locator, strategy: 'invest_only' | 'invest_and_sell'): Promise<void> {
    const card = planner.getByTestId(`${PREFIX}-strategy`).locator(`[data-testid="${PREFIX}-strategy-card"][data-strategy="${strategy}"]`);
    await card.click();
    await expect(card).toHaveAttribute('data-selected', 'true');
}

/** The steps the wizard offers, as its navigation lists them; on a phone the list opens from its button. */
export async function navSteps(planner: Locator): Promise<Locator> {
    const nav = planner.getByTestId(`${PREFIX}-nav`);
    await expect(nav).toHaveAttribute('data-variant', /^(vertical|horizontal|compact)$/);
    if ((await nav.getAttribute('data-variant')) === 'compact') {
        const toggle = nav.getByTestId(`${PREFIX}-nav-toggle`);
        if ((await toggle.getAttribute('aria-expanded')) !== 'true') await toggle.click();
        await expect(nav.getByTestId(`${PREFIX}-nav-list`)).toBeVisible();
    }
    return nav.getByTestId(`${PREFIX}-nav-step`);
}

export async function chooseTaxPreset(planner: Locator, preset: 'none' | 'custom'): Promise<void> {
    const card = planner.getByTestId(`${PREFIX}-tax`).locator(`[data-testid="${PREFIX}-tax-preset-card"][data-value="${preset}"]`);
    await card.click();
    await expect(card).toHaveAttribute('data-selected', 'true');
}

/** The key of the one basket the draft has: the one «Custom» starts with. */
export async function onlyBasketKey(planner: Locator): Promise<string> {
    const basket = planner.getByTestId(`${PREFIX}-tax-basket`);
    await expect(basket, '«Custom» starts with one basket').toHaveCount(1);
    const key = await basket.getAttribute('data-basket-key');
    if (!key) throw new Error('The basket publishes no data-basket-key');
    return key;
}

/** The basket an Asset's gains or losses go to. The list of the select may sit outside the row. */
export async function chooseBasket(page: Page, planner: Locator, assetRowKey: string, side: 'gain' | 'loss', basketKey: string): Promise<void> {
    const button = planner
        .getByTestId(`${PREFIX}-tax-assets`)
        .locator(`tr[data-row-id="${attr(assetRowKey)}"]`)
        .getByTestId(`${PREFIX}-tax-${side}-basket-button`);
    await button.click();
    const option = page.getByTestId(`${PREFIX}-tax-${side}-basket-option-${basketKey}`);
    await option.click();
    await expect(option, 'the list closes on the choice').toHaveCount(0);
}

/** «Apply to all…»: one tax rate and one foreign withholding on every Asset sold. */
export async function applyTaxRates(page: Page, planner: Locator, rate: string, withholding: string): Promise<void> {
    await planner.getByTestId(`${PREFIX}-tax-apply-all`).click();
    const dialog = page.getByTestId(`${PREFIX}-tax-apply-dialog`);
    await dialog.getByTestId(`${PREFIX}-tax-apply-rate`).fill(rate);
    await dialog.getByTestId(`${PREFIX}-tax-apply-withholding`).fill(withholding);
    const confirm = dialog.getByTestId(`${PREFIX}-tax-apply-confirm`);
    await expect(confirm).toBeEnabled();
    await confirm.click();
    await expect(dialog).toHaveCount(0, {timeout: UI_TIMEOUT_MS});
}

/** Losses of earlier years, in one tax scope (the draft key of a Broker that withholds) and one basket. */
export async function typeCarriedLoss(planner: Locator, scope: string, basketKey: string, amount: string): Promise<void> {
    const input = planner
        .getByTestId(`${PREFIX}-tax-carried`)
        .locator(`[data-testid="${PREFIX}-tax-carried-row"][data-scope="${attr(scope)}"][data-basket-key="${attr(basketKey)}"]`)
        .getByTestId(`${PREFIX}-tax-carried-amount`);
    await input.fill(amount);
    await expect(input).toHaveValue(amount);
}
