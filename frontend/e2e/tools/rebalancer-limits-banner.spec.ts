/**
 * The portfolio Rebalancer, «No solution with these limits», end to end on real data — scenario S8 of lot T1a (project 67).
 *
 * The banner of a proven «no solution» (`ready_infeasible`) says what rules the plan out when the request carries limits:
 * it lists every entry of the request with a minimum or a maximum, and each takes the user back to the Targets step
 * (StateNotice.svelte; the entries are `limitedEntries` of the request the run sent, result/model.ts). Without a limit the
 * same draft has a plan, and no such banner.
 *
 * The seed (as S6, `rebalancer-invest-only.spec.ts`): a disposable account holds A 30 × 100 = 3000 and B 40 × 50 = 2000
 * plus 1250 of cash in one broker, 6250 in all (F, the base of a share limit in the Rebalancer). The broker's cash is a
 * target entry of its own («Add cash»), so all of it is bound by that entry's limits: no cash is left outside the targets.
 * The limits typed, maxima whose sum is below F (3050 + 2020 + 2 % of 6250 = 5195 < 6250):
 *   - A: maximum 3050 — above the 3000 held, so the check «maximum below current» passes; one more unit (100) breaks it;
 *   - B: minimum 1000 and maximum 2020 — the minimum below what is held, the maximum above it; one more unit (50) breaks it;
 *   - the broker's cash: maximum 2 % (125) — far below the 1250 held; cash is spent only by buying, which A and B forbid.
 * None of the three checks before the calculation (normalize/targets.py, `check_limits`) applies — no minimum above its maximum,
 * the minimums (1000) below F, no Asset maximum below what is held — so the engine is reached, and «Invest only» cannot
 * sell: no plan meets every limit, and the do-nothing plan breaks the cash maximum.
 *
 * Asserted:
 *   1. the request, captured on the wire: the limits typed, per entry and side, as an amount in the valuation currency or
 *      as a share of one;
 *   2. the answer first (if not, the seed must be revised): `ready_infeasible`, with one `allocation.bounds_unsatisfiable`
 *      per entry of the request carrying a limit (planner_composition.py, M20);
 *   3. the screen: the state notice `data-state="infeasible"` with `data-limits="true"`; one `state-limit` per limited entry
 *      of the request (`data-kind`, `data-entity`) and no other; on each, the minimum and maximum spans exactly where the
 *      request has them; the per-entry notes the banner already says are not listed again (`notesBesideLimitsBanner`); its
 *      «go to» takes the wizard to the Targets step;
 *   4. the counter-case: the same draft, the limits cleared, recalculated — no limit on the wire, an answer with a plan
 *      (`ready_incumbent`, checked first), and on screen no infeasible notice and no limits list.
 *
 * Read through `data-testid`s (prefix `rebalancer-planner-`) and the states the planner publishes, never a text. Ownership
 * and cleanup: `fixtures/plannerSeed.ts`. Offline: database reads and a local solver.
 */

import {expect, type Locator, type Page} from '../fixtures/playwright';
import {eventSeq, waitForEvent, waitForSettled} from '../fixtures/app-events';
import {daysAgoIso} from '../fixtures/dates';
import {prepareOnboardingAccount, registerDisposableUser} from '../fixtures/onboarding-accounts';
import {uniqueSuffix} from '../fixtures/unique';
import {attr, CALCULATION_TIMEOUT_MS, captureCompute, escapeRegExp, PLANNER_PHASES, streamFrom, TOOLS_COMPUTE_STREAM_PATH, UI_TIMEOUT_MS, type WireMoney} from '../fixtures/plannerCompute';
import {chooseCurrency, commitTransactions, continueTo, createBroker, createManualAsset, PAGE_TIMEOUT_MS, plannerTest as test, plannerToolCode, READ_TIMEOUT_MS, seedDailyQuotes} from '../fixtures/plannerSeed';

/** The Rebalancer's interface key (registry.ts): how the catalogue names the tool this spec drives. */
const COMPONENT_KEY = 'portfolio-rebalancer';
/** The Rebalancer's test id prefix (planner/profile.ts, `REBALANCER_PLANNER_PROFILE`). */
const PREFIX = 'rebalancer-planner';
const COMPLETED_EVENT = 'tool.rebalancer-plan.completed';
const CURRENCY = 'EUR';

type Limits = {minimum?: string; maximum?: string};
type Side = 'minimum' | 'maximum';
const SIDES: readonly Side[] = ['minimum', 'maximum'];

/** The two positions, their targets (of the whole) and their limits, as typed: an amount in EUR. */
const POSITIONS = [
    {tag: 'A', price: 100, units: 30, target: '40', limits: {maximum: '3050'} as Limits},
    {tag: 'B', price: 50, units: 40, target: '60', limits: {minimum: '1000', maximum: '2020'} as Limits},
] as const;
const CASH = 1250;
/** The broker's cash entry: no target (0 %), a maximum as a share of F, 2 % of 6250 = 125. */
const CASH_LIMITS: Limits = {maximum: '2%'};
const DEPOSIT = CASH + POSITIONS.reduce((sum, position) => sum + position.price * position.units, 0);
const BUY_DAYS_AGO = 10;
const DEPOSIT_DAYS_AGO = 12;

type HeldAsset = {id: number; tag: string; name: string; price: number; units: number; target: string; limits: Limits};

/** A limit on the wire (schemas/pac_allocator/request.py, `PlannerEntryLimitInput`). */
type WireLimit = {kind: 'amount'; amount: WireMoney} | {kind: 'share'; share: string};
type WireTarget = ({kind: 'asset'; asset_id: string} | {kind: 'cash'; broker_id: string; currency: string}) & {weight: string; minimum?: WireLimit | null; maximum?: WireLimit | null};
/** The wire, as much of it as this spec reads (`RebalancerPlannerRequest`). */
type RebalancerAsk = {
    operation: string;
    policy: string;
    valuation_currency: string;
    assets: Array<{asset_id: string; identity: {kind: string; source_asset_id?: string}}>;
    brokers: Array<{broker_id: string; identity: {kind: string; source_broker_id?: string}}>;
    target_weights: WireTarget[];
};
type Issue = {code: string; severity: string; path: {kind: string; entity_kind?: string; entity_id?: string}};
type RebalancerResult = {result_state: string; stop_reason?: string; issues: Issue[]};

/** A limit as the test compares it: its form and its number, whatever the decimal canonicalisation. */
type Compared = {kind: 'amount'; value: number; currency: string} | {kind: 'share'; value: number} | null;
/** A target entry of the request, as the banner names it (`limitedEntries`): an Asset's id, or `broker:currency`. */
type Entry = {kind: 'asset' | 'cash'; entity: string; broker: string | null; currency: string | null; minimum: Compared; maximum: Compared};

function typed(text: string | undefined): Compared {
    if (text === undefined) return null;
    return text.endsWith('%') ? {kind: 'share', value: Number(text.slice(0, -1)) / 100} : {kind: 'amount', value: Number(text), currency: CURRENCY};
}

function sent(limit: WireLimit | null | undefined): Compared {
    if (!limit) return null;
    return limit.kind === 'share' ? {kind: 'share', value: Number(limit.share)} : {kind: 'amount', value: Number(limit.amount.amount), currency: limit.amount.currency};
}

function entryOf(target: WireTarget): Entry {
    const limits = {minimum: sent(target.minimum), maximum: sent(target.maximum)};
    if (target.kind === 'asset') return {kind: 'asset', entity: target.asset_id, broker: null, currency: null, ...limits};
    return {kind: 'cash', entity: `${target.broker_id}:${target.currency}`, broker: target.broker_id, currency: target.currency, ...limits};
}

/** The request's entries with at least one limit, in a stable order. */
function limitedOf(targets: readonly WireTarget[]): Entry[] {
    return targets
        .map(entryOf)
        .filter((entry) => entry.minimum !== null || entry.maximum !== null)
        .sort((left, right) => `${left.kind}:${left.entity}`.localeCompare(`${right.kind}:${right.entity}`));
}

/** The limit cell of a row of the targets table (LimitInputCell.svelte), keyed by the row's draft key. */
function limitCell(targets: Locator, key: string): Locator {
    return targets.locator(`[data-testid="${PREFIX}-limit"][data-asset-key="${attr(key)}"]`);
}

/** Types (or clears, with `''`) one side of a row's limits, and checks the field holds it. */
async function typeLimit(targets: Locator, key: string, side: Side, text: string): Promise<void> {
    const input = limitCell(targets, key).getByTestId(`${PREFIX}-limit-${side}`);
    await input.fill(text);
    await expect(input).toHaveValue(text);
}

/** The preview answers the draft on screen, and names no limit problem. */
async function previewAgrees(targets: Locator): Promise<void> {
    await expect(targets, 'the preview answers the draft typed').toHaveAttribute('data-preview', 'ready', {timeout: READ_TIMEOUT_MS});
    await expect(targets).toHaveAttribute('data-stale', 'false');
    await expect(targets.getByTestId(`${PREFIX}-targets-limits-problems`), 'no check before the calculation applies: the engine must be reached').toHaveCount(0);
}

/** Review → «Calculate plan»: the request and the answer as the server read and wrote them. */
async function calculate(page: Page, planner: Locator, code: string): Promise<{since: number; ask: RebalancerAsk; result: RebalancerResult}> {
    const review = planner.getByTestId(`${PREFIX}-review`);
    await expect(review.getByTestId(`${PREFIX}-review-problems`), 'the draft is complete').toHaveCount(0);
    const button = review.getByTestId(`${PREFIX}-calculate`);
    await expect(button).toBeEnabled();
    const computed = await captureCompute<RebalancerAsk>(page);
    const since = await eventSeq(page);
    await button.click();
    const asked = await computed.ask();
    const {phases, answer} = streamFrom<RebalancerResult>(await computed.answer(), `POST ${TOOLS_COMPUTE_STREAM_PATH}`);
    expect([...new Set(phases)], 'the plan reports its phases, in order, before its answer').toEqual(PLANNER_PHASES);
    expect(
        asked.items.map((item) => item.tool_code),
        'one calculation, by the tool the hub opened',
    ).toEqual([code]);
    const [item] = asked.items;
    expect(item.parameters.operation, 'a plan, not a preview').toBe('plan');
    expect(item.parameters.policy).toBe('invest_only');
    const outcome = answer.results.find((result) => result.correlation_id === item.correlation_id);
    if (outcome?.status !== 'success' || !outcome.result) throw new Error(`The tool did not answer the calculation with a result: ${JSON.stringify(outcome ?? answer)}`);
    return {since, ask: item.parameters, result: outcome.result};
}

/** The run ended on the answer's state, the planner says so, and its result describes the draft on screen. */
async function settledOn(page: Page, planner: Locator, since: number, result: RebalancerResult): Promise<Locator> {
    await expect(planner, 'the calculation must end').toHaveAttribute('data-busy', 'false', {timeout: CALCULATION_TIMEOUT_MS});
    await expect(planner).toHaveAttribute('data-view', 'result');
    await expect(planner, 'the run state is the answer’s').toHaveAttribute('data-state', result.result_state);
    const completed = await waitForEvent(page, COMPLETED_EVENT, {since, timeout: UI_TIMEOUT_MS});
    expect(completed.detail, 'the planner reports the answer it received').toMatchObject({resultState: result.result_state, issues: result.issues.length});
    const view = planner.getByTestId(`${PREFIX}-result`);
    await expect(view).toHaveAttribute('data-state', result.result_state);
    await expect(view, 'the result describes the draft on screen').toHaveAttribute('data-stale', 'false');
    return view;
}

test.describe('Portfolio rebalancer — «No solution with these limits» (S8)', () => {
    test('limits that no plan meets: the banner lists the request’s limited entries and leads to Targets; cleared, no banner', async ({page, request, owned}) => {
        // Two calculations, each up to the tool's own limit.
        test.setTimeout(240_000);

        const {brokerId, assets} = await test.step('seed: a disposable account holding two priced positions and cash', async () => {
            const user = await registerDisposableUser(request, 'reb');
            owned.user = user;
            await prepareOnboardingAccount(page, user, []);
            const suffix = uniqueSuffix();
            const brokerId = await createBroker(page, owned, `reb-limits-broker-${suffix}`);
            const assets: HeldAsset[] = [];
            for (const position of POSITIONS) {
                const name = `REB limits ${position.tag} ${suffix}`;
                const id = await createManualAsset(page, owned, name, CURRENCY);
                await seedDailyQuotes(page, id, position.price, CURRENCY, BUY_DAYS_AGO);
                assets.push({id, tag: position.tag, name, price: position.price, units: position.units, target: position.target, limits: position.limits});
            }
            await commitTransactions(
                page,
                [
                    {broker_id: brokerId, type: 'DEPOSIT', date: daysAgoIso(DEPOSIT_DAYS_AGO), cash: {code: CURRENCY, amount: String(DEPOSIT)}, description: `reb-limits deposit ${suffix}`},
                    ...assets.map((asset) => ({
                        broker_id: brokerId,
                        asset_id: asset.id,
                        type: 'BUY',
                        date: daysAgoIso(BUY_DAYS_AGO),
                        quantity: String(asset.units),
                        cash: {code: CURRENCY, amount: String(-asset.units * asset.price)},
                        description: `reb-limits purchase ${suffix}`,
                    })),
                ],
                'commit the deposit and the two purchases',
            );
            return {brokerId, assets};
        });
        /** The draft's key of a copied Asset (planner/copies.ts, `domainAssetKey`). */
        const draftKey = (asset: HeldAsset) => `asset:${asset.id}`;

        const {code, planner} = await test.step('the Tools hub opens the Rebalancer', async () => {
            const code = await plannerToolCode(page, COMPONENT_KEY);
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
            return {code, planner};
        });

        await test.step('Scenario → Liquidity → Brokers → Assets → Routing: everything copied from LibreFolio', async () => {
            await chooseCurrency(planner.getByTestId(`${PREFIX}-scenario`), `${PREFIX}-scenario-currency`, CURRENCY);
            await continueTo(planner, PREFIX, 'liquidity');

            await planner.getByTestId(`${PREFIX}-liquidity-copy-open`).click();
            const cashDialog = page.getByTestId(`${PREFIX}-liquidity-copy`);
            await expect(cashDialog.getByTestId(`${PREFIX}-liquidity-copy-body`), 'the brokers the account owns were not read').toHaveAttribute('data-state', 'ready', {timeout: READ_TIMEOUT_MS});
            const brokerRow = cashDialog.locator(`[data-testid="${PREFIX}-liquidity-copy-broker"][data-broker-id="${brokerId}"]`);
            await expect(brokerRow, 'the account owns its broker: it may be copied').toHaveAttribute('data-selectable', 'true');
            await brokerRow.getByTestId(`${PREFIX}-liquidity-copy-check`).click();
            await expect(brokerRow).toHaveAttribute('data-selected', 'true');
            await cashDialog.getByTestId(`${PREFIX}-liquidity-copy-apply`).click();
            await expect(cashDialog).toHaveCount(0, {timeout: UI_TIMEOUT_MS});
            await expect(planner.locator(`[data-testid="${PREFIX}-cash"][data-origin="copied"]`), `the broker moved ${CURRENCY} only: one copied cash row`).toHaveCount(1, {timeout: UI_TIMEOUT_MS});
            await continueTo(planner, PREFIX, 'brokers');
            await continueTo(planner, PREFIX, 'assets');

            await planner.getByTestId(`${PREFIX}-owned-assets-open`).click();
            const assetDialog = page.getByTestId(`${PREFIX}-owned-assets`);
            const body = assetDialog.getByTestId(`${PREFIX}-owned-assets-body`);
            await expect(body, 'the positions of the account were not read').toHaveAttribute('data-state', 'ready', {timeout: READ_TIMEOUT_MS});
            for (const asset of assets) {
                await expect(body.locator(`[data-testid="${PREFIX}-owned-assets-asset"][data-asset-id="${asset.id}"]`), `${asset.name} is held: listed, and ticked`).toHaveAttribute('data-selected', 'true');
            }
            await assetDialog.getByTestId(`${PREFIX}-owned-assets-apply`).click();
            await expect(assetDialog).toHaveCount(0, {timeout: UI_TIMEOUT_MS});
            for (const asset of assets) {
                const card = planner.locator(`[data-testid="${PREFIX}-asset"][data-asset-key="${attr(draftKey(asset))}"]`);
                await expect(card, `${asset.name}: one card, keyed by its Asset`).toHaveCount(1, {timeout: UI_TIMEOUT_MS});
                await expect(card, 'its stored price was copied').toHaveAttribute('data-price', 'set', {timeout: READ_TIMEOUT_MS});
            }
            await expect(planner.getByTestId(`${PREFIX}-assets`)).toHaveAttribute('data-busy', 'false', {timeout: READ_TIMEOUT_MS});
            await continueTo(planner, PREFIX, 'routing');
            for (const asset of assets) {
                await expect(planner.locator(`[data-testid="${PREFIX}-route"][data-asset-key="${attr(draftKey(asset))}"]`), `${asset.name}: one route, ready`).toHaveAttribute('data-ready', 'true');
            }
            await continueTo(planner, PREFIX, 'targets');
        });

        const cashKey = await test.step('Targets: the targets, the broker’s cash as an entry of its own, and limits that no plan meets', async () => {
            const targets = planner.getByTestId(`${PREFIX}-targets`);
            for (const asset of assets) {
                const input = targets.locator(`[data-testid="${PREFIX}-target"][data-asset-key="${attr(draftKey(asset))}"]`).getByTestId(`${PREFIX}-target-input`);
                await input.fill(asset.target);
                await expect(input).toHaveValue(asset.target);
            }

            await targets.getByTestId(`${PREFIX}-cash-entry-add`).click();
            const dialog = page.getByTestId(`${PREFIX}-cash-entry-dialog`);
            const choice = dialog.locator(`[data-testid="${PREFIX}-cash-entry-choice"][data-currency="${CURRENCY}"]`);
            await expect(choice, `the account's one broker moved ${CURRENCY}: one choice`).toHaveCount(1, {timeout: UI_TIMEOUT_MS});
            const brokerKey = await choice.getAttribute('data-broker-key');
            if (!brokerKey) throw new Error('The cash entry choice names no broker key');
            await choice.click();
            await expect(dialog).toHaveCount(0, {timeout: UI_TIMEOUT_MS});
            // The draft's key of a cash entry (draft.svelte.ts, `cashEntryKey`).
            const cashKey = `cash-entry:${brokerKey}:${CURRENCY}`;
            await expect(limitCell(targets, cashKey), 'the cash entry has its row, with its limits').toHaveCount(1, {timeout: UI_TIMEOUT_MS});

            for (const [key, limits] of [...assets.map((asset) => [draftKey(asset), asset.limits] as const), [cashKey, CASH_LIMITS] as const]) {
                for (const side of SIDES) {
                    const text = limits[side];
                    if (text !== undefined) await typeLimit(targets, key, side, text);
                }
            }
            await expect(planner.getByTestId(`${PREFIX}-targets-control`), 'the targets add up to 100% (the cash entry counts 0)').toHaveAttribute('data-state', 'balanced');
            await previewAgrees(targets);
            await continueTo(planner, PREFIX, 'strategy');
            await expect(planner.locator(`[data-testid="${PREFIX}-strategy-card"][data-strategy="invest_only"]`), '«Invest only»: nothing is sold').toHaveAttribute('data-selected', 'true');
            await continueTo(planner, PREFIX, 'review');
            return cashKey;
        });

        const first = await test.step('Review → «Calculate plan»: the limits on the wire; the answer is a proven «no solution» naming them', async () => {
            const run = await calculate(page, planner, code);
            const {ask, result} = run;
            const sourceOf = new Map(ask.assets.map((asset) => [asset.asset_id, asset.identity.source_asset_id ?? null]));
            const brokerOf = new Map(ask.brokers.map((broker) => [broker.broker_id, broker.identity.source_broker_id ?? null]));
            const limited = limitedOf(ask.target_weights);
            // The wire, by what the user typed: per Asset of the account, and the cash of its broker in EUR.
            const onWire = limited.map((entry) => {
                if (entry.kind === 'asset') return {who: `asset ${sourceOf.get(entry.entity) ?? entry.entity}`, minimum: entry.minimum, maximum: entry.maximum};
                return {who: `cash ${brokerOf.get(entry.broker ?? '') ?? entry.broker} ${entry.currency}`, minimum: entry.minimum, maximum: entry.maximum};
            });
            const expected = [...assets.map((asset) => ({who: `asset ${asset.id}`, limits: asset.limits})), {who: `cash ${brokerId} ${CURRENCY}`, limits: CASH_LIMITS}].map((item) => ({who: item.who, minimum: typed(item.limits.minimum), maximum: typed(item.limits.maximum)}));
            const byWho = <T extends {who: string}>(rows: T[]) => [...rows].sort((left, right) => left.who.localeCompare(right.who));
            expect(byWho(onWire), 'the limits typed, each on its entry and side, as an amount in EUR or a share of one').toEqual(byWho(expected));

            // The precondition of the scenario, on the answer first: without it the banner is not observable here.
            if (result.result_state !== 'ready_infeasible') {
                throw new Error(`The seed must be revised: the limits must leave no plan (ready_infeasible); the answer is ${result.result_state} (stop ${result.stop_reason}), issues ${JSON.stringify(result.issues)}`);
            }
            const unsatisfiable = result.issues.filter((issue) => issue.code === 'allocation.bounds_unsatisfiable');
            expect(unsatisfiable.map((issue) => `${issue.path.entity_kind}:${issue.path.entity_id}`).sort(), 'a proven «no solution» with limits names every entry that carries one (planner_composition.py, M20)').toEqual(limited.map((entry) => `${entry.kind}:${entry.entity}`).sort());
            return {...run, limited};
        });

        const view = await test.step('the run ends on «no solution», and says so', async () => settledOn(page, planner, first.since, first.result));

        await test.step('the banner: «no solution with these limits», one line per limited entry of the request, with its sides', async () => {
            const notice = view.getByTestId(`${PREFIX}-state`);
            await expect(notice, 'a proven «no solution»').toHaveAttribute('data-state', 'infeasible', {timeout: UI_TIMEOUT_MS});
            await expect(notice, 'the request carries limits: they are named as the cause').toHaveAttribute('data-limits', 'true');
            const list = notice.getByTestId(`${PREFIX}-state-limits`);
            await expect(list).toBeVisible();
            const lines = list.getByTestId(`${PREFIX}-state-limit`);
            await expect(lines, 'one line per entry of the request with a limit, and no other').toHaveCount(first.limited.length);
            for (const entry of first.limited) {
                const line = list.locator(`[data-testid="${PREFIX}-state-limit"][data-kind="${entry.kind}"][data-entity="${attr(entry.entity)}"]`);
                await expect(line, `${entry.kind} ${entry.entity}: one line`).toHaveCount(1);
                for (const side of SIDES) {
                    await expect(line.locator(`[data-side="${side}"]`), `${entry.kind} ${entry.entity}: its ${side} ${entry[side] ? 'is' : 'is not'} in the request`).toHaveCount(entry[side] ? 1 : 0);
                }
                await expect(line.getByTestId(`${PREFIX}-state-limit-goto`), `${entry.kind} ${entry.entity}: leads to its limits`).toBeVisible();
            }
            // The banner says it: the per-entry notes are not listed again beside it (`notesBesideLimitsBanner`).
            await expect(view.locator(`[data-testid="${PREFIX}-notes-list-item"][data-code="allocation.bounds_unsatisfiable"]`)).toHaveCount(0);
        });

        await test.step('«go to» leads to the Targets step', async () => {
            const a = assets.find((asset) => asset.tag === 'A') as HeldAsset;
            const entity = first.limited.find((entry) => entry.kind === 'asset' && first.ask.assets.some((asset) => asset.asset_id === entry.entity && asset.identity.source_asset_id === String(a.id)));
            if (!entity) throw new Error(`${a.name} carries a limit, but no limited entry of the request names it: ${JSON.stringify(first.limited)}`);
            await view
                .locator(`[data-testid="${PREFIX}-state-limit"][data-kind="asset"][data-entity="${attr(entity.entity)}"]`)
                .getByTestId(`${PREFIX}-state-limit-goto`)
                .click();
            await expect(planner, 'back to the wizard').toHaveAttribute('data-view', 'wizard', {timeout: UI_TIMEOUT_MS});
            await expect(planner).toHaveAttribute('data-step', 'targets');
            await expect(planner.getByTestId(`${PREFIX}-step`)).toHaveAttribute('data-step', 'targets');
            await expect(limitCell(planner.getByTestId(`${PREFIX}-targets`), draftKey(a)).getByTestId(`${PREFIX}-limit-maximum`), 'the limit the user is sent to review').toHaveValue(a.limits.maximum ?? '');
        });

        await test.step('counter-case: the same draft with the limits cleared has a plan, and no limits banner', async () => {
            const targets = planner.getByTestId(`${PREFIX}-targets`);
            for (const [key, limits] of [...assets.map((asset) => [draftKey(asset), asset.limits] as const), [cashKey, CASH_LIMITS] as const]) {
                for (const side of SIDES) if (limits[side] !== undefined) await typeLimit(targets, key, side, '');
            }
            await previewAgrees(targets);
            await continueTo(planner, PREFIX, 'strategy');
            await continueTo(planner, PREFIX, 'review');

            const second = await calculate(page, planner, code);
            expect(limitedOf(second.ask.target_weights), 'no limit left on the wire').toEqual([]);
            expect(second.ask.target_weights.map((target) => entryOf(target).entity).sort(), 'the same entries as before: only the limits went').toEqual(first.ask.target_weights.map((target) => entryOf(target).entity).sort());
            // A plan found is `ready_incumbent` (schemas/pac_allocator/results.py): not merely «not infeasible», which `ready_no_op` also is.
            if (second.result.result_state !== 'ready_incumbent') {
                throw new Error(`The seed must be revised: without the limits the draft must have a plan (ready_incumbent); the answer is ${second.result.result_state} (stop ${second.result.stop_reason}), issues ${JSON.stringify(second.result.issues)}`);
            }

            const again = await settledOn(page, planner, second.since, second.result);
            await expect(again.locator(`[data-testid="${PREFIX}-state"][data-state="infeasible"]`), 'no «no solution» notice').toHaveCount(0);
            await expect(again.getByTestId(`${PREFIX}-state-limits`), 'no limits banner').toHaveCount(0);
        });
    });
});
