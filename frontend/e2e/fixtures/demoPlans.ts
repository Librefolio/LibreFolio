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
        sells: true,
    },
];

interface PlanIds {
    broker: number;
    /** By name. */
    assets: ReadonlyMap<string, number>;
}

/** Fills the draft of the Tool that is open, and calculates it. */
export async function fillExample(visit: Walk, draft: PlanDraft, ids: PlanIds): Promise<void> {
    const {page} = visit;
    const {prefix} = draft;
    const targets = Object.entries(draft.targets).map(([name, target]) => {
        const id = ids.assets.get(name);
        if (id === undefined) throw new Error(`«Demo» does not hold ${name}: check backend/test_scripts/test_db/demo_year.py`);
        return {name, target, id, key: `asset:${id}`};
    });
    const settled = (dialog: Locator, body: string) => expect(dialog.getByTestId(body)).toHaveAttribute('data-state', 'ready', {timeout: READ_TIMEOUT_MS});

    const planner = page.getByTestId('tool-host').getByTestId(prefix);
    await expect(planner).toHaveAttribute('data-step', 'scenario', {timeout: PAGE_TIMEOUT_MS});
    await continueTo(planner, prefix, 'liquidity');

    await planner.getByTestId(`${prefix}-liquidity-copy-open`).click();
    const cash = page.getByTestId(`${prefix}-liquidity-copy`);
    await settled(cash, `${prefix}-liquidity-copy-body`);
    await cash.locator(`[data-testid="${prefix}-liquidity-copy-broker"][data-broker-id="${ids.broker}"]`).getByTestId(`${prefix}-liquidity-copy-check`).click();
    await cash.getByTestId(`${prefix}-liquidity-copy-apply`).click();
    await expect(cash).toHaveCount(0, {timeout: UI_TIMEOUT_MS});
    await continueTo(planner, prefix, 'brokers');
    await continueTo(planner, prefix, 'assets');

    await planner.getByTestId(`${prefix}-owned-assets-open`).click();
    const owned = page.getByTestId(`${prefix}-owned-assets`);
    await settled(owned, `${prefix}-owned-assets-body`);
    await owned.getByTestId(`${prefix}-owned-assets-none`).click();
    for (const {id} of targets) {
        const row = owned.locator(`[data-testid="${prefix}-owned-assets-asset"][data-asset-id="${id}"]`);
        await row.getByTestId(`${prefix}-owned-assets-check`).check();
        await expect(row).toHaveAttribute('data-selected', 'true');
    }
    await owned.getByTestId(`${prefix}-owned-assets-apply`).click();
    await expect(owned).toHaveCount(0, {timeout: UI_TIMEOUT_MS});
    for (const {name, key} of targets) await expect(planner.locator(`[data-testid="${prefix}-asset"][data-asset-key="${attr(key)}"]`), `${name} has a stored price`).toHaveAttribute('data-price', 'set', {timeout: READ_TIMEOUT_MS});
    await expect(planner.getByTestId(`${prefix}-assets`)).toHaveAttribute('data-busy', 'false', {timeout: READ_TIMEOUT_MS});
    await continueTo(planner, prefix, 'routing');
    await continueTo(planner, prefix, 'targets');

    // «Copy current distribution»: a visitor may open it, and its answer is of these assets alone.
    await planner.getByTestId(`${prefix}-distribution-open`).click();
    const distribution = page.getByTestId(`${prefix}-distribution`);
    await settled(distribution, `${prefix}-distribution-body`);
    await visit.settle();
    await page.keyboard.press('Escape');
    await expect(distribution).toHaveCount(0, {timeout: UI_TIMEOUT_MS});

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
