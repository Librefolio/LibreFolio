/**
 * The drafts of the two example plans of the public demo, filled the way a visitor would: one broker and its assets
 * copied, the page's own choices kept, the targets typed. Nothing is saved by hand: when the Tools' contract changes,
 * `./dev.py mkdocs demo tools` writes both again.
 */
import {expect, type Locator} from './playwright';
import {attr, CALCULATION_TIMEOUT_MS, TOOLS_COMPUTE_STREAM_PATH, UI_TIMEOUT_MS} from './plannerCompute';
import {continueTo, PAGE_TIMEOUT_MS, plannerToolCode, READ_TIMEOUT_MS} from './plannerSeed';
import type {DemoRequest, Json} from '$lib/features/demo/demoKey';
import type {Walk} from './demoPages';
import type {DemoVisit} from './demoRecorder';

export const COMPUTE = '/api/v1/tools/compute';

/** The broker the plans work on: it says how it trades, so the draft has its fees and its order modes. */
export const PLAN_BROKER = 'Harbourlane Savings';

export interface PlanDraft {
    /** As the Tools' contracts name it. */
    tool: string;
    component: string;
    prefix: string;
    /** By asset name, in percent: together 100. */
    targets: Record<string, string>;
    /** In this order, when the proof of the plan is not confirmed that day (`plans.mjs`, `firstProven`). */
    spareTargets?: ReadonlyArray<Record<string, string>>;
    sells: boolean;
}

export const PLAN_DRAFTS: PlanDraft[] = [
    {
        tool: 'pac_allocator',
        component: 'pac-allocator',
        prefix: 'pac-planner',
        targets: {'Amundi Core MSCI World UCITS ETF Acc': '70', 'Amundi MSCI Semiconductors UCITS ETF Acc': '30'},
        sells: false,
    },
    {
        tool: 'portfolio_rebalancer',
        component: 'portfolio-rebalancer',
        prefix: 'rebalancer-planner',
        // The semiconductors weigh more than this today: some are sold.
        targets: {'Amundi Core MSCI World UCITS ETF Acc': '65', 'Amundi MSCI Semiconductors UCITS ETF Acc': '10', 'Apple Inc.': '12', 'Microsoft Corporation': '13'},
        spareTargets: [
            {'Amundi Core MSCI World UCITS ETF Acc': '66', 'Amundi MSCI Semiconductors UCITS ETF Acc': '10', 'Apple Inc.': '12', 'Microsoft Corporation': '12'},
            {'Amundi Core MSCI World UCITS ETF Acc': '64', 'Amundi MSCI Semiconductors UCITS ETF Acc': '10', 'Apple Inc.': '13', 'Microsoft Corporation': '13'},
        ],
        sells: true,
    },
];

interface PlanIds {
    broker: number;
    /** By name. */
    assets: ReadonlyMap<string, number>;
}

const READ = {timeout: READ_TIMEOUT_MS};
const plannerOf = ({page}: Walk, {prefix}: PlanDraft) => page.getByTestId('tool-host').getByTestId(prefix);

/** From the first step to «Your assets», with the cash of the broker copied: the window is open and has read them. */
export async function openHeldAssets(visit: Walk, draft: PlanDraft, broker: number): Promise<Locator> {
    const {page} = visit;
    const {prefix} = draft;
    const planner = plannerOf(visit, draft);
    await expect(planner).toHaveAttribute('data-step', 'scenario', {timeout: PAGE_TIMEOUT_MS});
    await continueTo(planner, prefix, 'liquidity');

    await planner.getByTestId(`${prefix}-liquidity-copy-open`).click();
    const cash = page.getByTestId(`${prefix}-liquidity-copy`);
    await expect(cash.getByTestId(`${prefix}-liquidity-copy-body`)).toHaveAttribute('data-state', 'ready', READ);
    await cash.locator(`[data-testid="${prefix}-liquidity-copy-broker"][data-broker-id="${broker}"]`).getByTestId(`${prefix}-liquidity-copy-check`).click();
    await cash.getByTestId(`${prefix}-liquidity-copy-apply`).click();
    await expect(cash).toHaveCount(0, {timeout: UI_TIMEOUT_MS});
    await continueTo(planner, prefix, 'brokers');
    await continueTo(planner, prefix, 'assets');

    await planner.getByTestId(`${prefix}-owned-assets-open`).click();
    const held = page.getByTestId(`${prefix}-owned-assets`);
    await expect(held.getByTestId(`${prefix}-owned-assets-body`)).toHaveAttribute('data-state', 'ready', READ);
    return held;
}

/** The assets the open window lists, with the broker chosen in it. */
const listedIn = (held: Locator, {prefix}: PlanDraft) => held.getByTestId(`${prefix}-owned-assets-asset`).evaluateAll((rows) => rows.map((row) => Number((row as HTMLElement).dataset.assetId)));

/**
 * The sets of assets a visitor finds ready ticked in the open window, read from the app itself: what each broker holds, and
 * all together. The window opens on the broker of the plan, `broker`, and is left there.
 */
export async function readySets(held: Locator, draft: PlanDraft, {broker, brokers}: {broker: number; brokers: number[]}): Promise<number[][]> {
    const page = held.page();
    const name = `${draft.prefix}-owned-assets-broker`;
    const setOf = async (choice: 'all' | number) => {
        await held.getByTestId(`${name}s-button`).click();
        await page.getByTestId(`${name}-option-${choice}`).click();
        await expect(page.getByTestId(`${name}s-dropdown`)).toHaveCount(0, {timeout: UI_TIMEOUT_MS});
        return listedIn(held, draft);
    };
    const opening = await listedIn(held, draft);
    const sets: number[][] = [];
    for (const choice of ['all' as const, ...brokers.filter((id) => id !== broker), broker]) sets.push(await setOf(choice));
    expect(opening, 'the window opens on what the broker of the plan holds').toEqual(sets.at(-1));
    return sets.filter((ids) => ids.length > 0);
}

/** Adds what is ticked in the open window, and goes on to the targets. */
export async function addHeldAssets(visit: Walk, draft: PlanDraft, held: Locator): Promise<void> {
    const {prefix} = draft;
    const planner = plannerOf(visit, draft);
    await held.getByTestId(`${prefix}-owned-assets-apply`).click();
    await expect(held).toHaveCount(0, {timeout: UI_TIMEOUT_MS});
    const added = planner.getByTestId(`${prefix}-asset`);
    await expect(added, 'the assets are in the plan').not.toHaveCount(0);
    await expect(added.and(planner.locator(':not([data-price="set"])')), 'each has a stored price').toHaveCount(0, READ);
    await expect(planner.getByTestId(`${prefix}-assets`)).toHaveAttribute('data-busy', 'false', READ);
    await continueTo(planner, prefix, 'routing');
    await continueTo(planner, prefix, 'targets');
}

/** «Copy current distribution», open and answered: with weights, or with the app's error where the demo leaves them out. */
export async function openWeights(visit: Walk, draft: PlanDraft, state: 'ready' | 'error' = 'ready'): Promise<Locator> {
    const {prefix} = draft;
    const planner = plannerOf(visit, draft);
    // A preview on its way would answer after the weights: which one speaks last must not be chance.
    await expect(planner).not.toHaveAttribute('data-preview', 'waiting', READ);
    await planner.getByTestId(`${prefix}-distribution-open`).click();
    const weights = visit.page.getByTestId(`${prefix}-distribution`);
    await expect(weights.getByTestId(`${prefix}-distribution-body`)).toHaveAttribute('data-state', state, READ);
    return weights;
}

/**
 * Fills the draft of the Tool that is open, and calculates it. With `withoutWeights` the demo has no weights of these assets,
 * by choice: the window shows the app's error, is looked at while it is open, and the plan goes on.
 */
export async function fillExample(visit: Walk, draft: PlanDraft, ids: PlanIds, withoutWeights?: (window: Locator) => Promise<void>): Promise<void> {
    const {page} = visit;
    const {prefix} = draft;
    const planner = plannerOf(visit, draft);
    const targets = Object.entries(draft.targets).map(([name, target]) => {
        const id = ids.assets.get(name);
        if (id === undefined) throw new Error(`«Demo» does not hold ${name}: check backend/test_scripts/test_db/demo_year.py`);
        return {name, target, id, key: `asset:${id}`};
    });

    const held = await openHeldAssets(visit, draft, ids.broker);
    await held.getByTestId(`${prefix}-owned-assets-none`).click();
    for (const {id} of targets) {
        const row = held.locator(`[data-testid="${prefix}-owned-assets-asset"][data-asset-id="${id}"]`);
        await row.getByTestId(`${prefix}-owned-assets-check`).check();
        await expect(row).toHaveAttribute('data-selected', 'true');
    }
    await addHeldAssets(visit, draft, held);

    // «Copy current distribution»: a visitor may open it, and its answer is of these assets alone.
    const weights = await openWeights(visit, draft, withoutWeights ? 'error' : 'ready');
    if (withoutWeights) await withoutWeights(weights);
    else await visit.settle();
    await page.keyboard.press('Escape');
    await expect(weights).toHaveCount(0, {timeout: UI_TIMEOUT_MS});

    const step = planner.getByTestId(`${prefix}-targets`);
    for (const {target, key} of targets)
        await step
            .locator(`[data-testid="${prefix}-target"][data-asset-key="${attr(key)}"]`)
            .getByTestId(`${prefix}-target-input`)
            .fill(target);
    await expect(planner.getByTestId(`${prefix}-targets-control`), 'the targets add up to 100%').toHaveAttribute('data-state', 'balanced');

    // The steps left depend on the draft: rates only with two currencies, taxes only with sales.
    for (let left = 5; (await planner.getAttribute('data-step')) !== 'review'; left--) {
        const at = (await planner.getAttribute('data-step'))!;
        if (left === 0) throw new Error(`${prefix}: the review is still not there, on the step ${at}`);
        if (at === 'fx') await expect(planner.getByTestId(`${prefix}-fx`)).toHaveAttribute('data-busy', 'false', {timeout: READ_TIMEOUT_MS});
        if (at === 'strategy' && draft.sells) await planner.locator(`[data-testid="${prefix}-strategy-card"][data-strategy="invest_and_sell"]`).click();
        await visit.settle();
        await planner.getByTestId(`${prefix}-continue`).click();
        await expect(planner, `«Continue» leaves the step ${at}`).not.toHaveAttribute('data-step', at, {timeout: UI_TIMEOUT_MS});
    }

    const review = planner.getByTestId(`${prefix}-review`);
    await expect(review.getByTestId(`${prefix}-review-problems`), 'the draft is complete').toHaveCount(0);
    // Only here: the PAC reads the rates on its step of the rates, after the targets, and has no preview before.
    await expect(planner, 'the preview answers the whole draft').toHaveAttribute('data-preview', 'ready', {timeout: READ_TIMEOUT_MS});
    await review.getByTestId(`${prefix}-calculate`).click();
    await expect(planner).toHaveAttribute('data-view', 'result', {timeout: CALCULATION_TIMEOUT_MS});
    await expect(planner, 'the calculation ends').toHaveAttribute('data-busy', 'false', {timeout: CALCULATION_TIMEOUT_MS});
    await visit.settle();
}

/** Opens the Tool, fills the draft and calculates it: the requests of its last preview and of the plan, as `/tools/compute` hears them. */
export async function calculateExample(visit: DemoVisit, draft: PlanDraft, ids: PlanIds): Promise<DemoRequest[]> {
    const {prefix} = draft;
    await visit.go(draft.component, `/tools/${await plannerToolCode(visit.page, draft.component)}`, prefix);
    await fillExample(visit, draft, ids);

    const operationOf = ({request}: {request: DemoRequest}) => ((request.body as {items: Array<{parameters: Json}>}).items[0].parameters as {operation?: string}).operation;
    const asked = visit.seen.filter(({step: at, request}) => at.startsWith(draft.component) && request.url.startsWith(COMPUTE));
    const plan = asked.filter((one) => operationOf(one) === 'plan').at(-1);
    const preview = asked.filter((one) => operationOf(one) === 'preview' && one.request.url === COMPUTE).at(-1);
    if (!plan || !preview) throw new Error(`${prefix}: the page asked no ${plan ? 'preview' : 'plan'} (${TOOLS_COMPUTE_STREAM_PATH})`);
    return [{...plan.request, url: COMPUTE}, preview.request];
}
