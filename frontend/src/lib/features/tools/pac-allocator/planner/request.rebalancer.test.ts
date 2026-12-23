// @vitest-environment jsdom
/**
 * The Rebalancer's request (F3a of project 67, step 11, and F3b; contract 2.1.0 §5.2, §5.4; Vitest + jsdom).
 *
 * Subject. Under the Rebalancer's profile `buildRequest` writes the request of `portfolio_rebalancer`, checked by its own
 * compiled codec:
 *   - `policy` as chosen in the draft, and the target fidelity (a level, `custom` with the λ the draft keeps, or
 *     `target_first`; «Balanced» by default);
 *   - the user's positions as `holdings` (custody, share, planning quantity); a copied position the user changed travels
 *     as manual;
 *   - the targets as entries: the Assets and the cash entries (weight, minimum, maximum in both forms);
 *   - **no funding route**, whatever the draft holds (contract §5.4);
 *   - a Broker that only holds positions (not among the scenario's Brokers) travels with its identity and no order mode:
 *     it can hold, it cannot buy (Q-F3a-5b, the consultant's (a)); no route touches it;
 *   - under «Invest only», no sale route, no sale fee schedule and no tax fact but the known average costs, whatever «Sell» says;
 *   - under «Invest and sell», a sale route per position with «Sell» on, its own fee schedule always (even of zeros), its
 *     sale limits, and the `tax` section: baskets, one row per sellable Asset and per selling Broker (regime always written),
 *     carried losses and the known average costs; a missing tax fact stays the backend's to name.
 * The PAC's request is unchanged (its own tests, `request.test.ts`). A holding issue belongs to the Assets step.
 *
 * Drafts are built through the real `PlannerDraft` API and the real copies; nothing reads translated text.
 */
import {describe, expect, it, vi} from 'vitest';

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: () => vi.fn(async () => undefined)}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));

import {toolContractMap} from '$lib/api/tool-contract-map.generated';
import {applyAddedAssetClassifications, applyAddedAssetPrices, applyAwaitingFxRates, applyBrokerCopy, applyOwnedAssets, applyOwnedPositions, newCopyRecord, ownedAssets, refreshCopiedFacts, refreshPlan} from './copies';
import {PlannerDraft, cashEntryKey, routeKey, type DraftAsset} from './draft.svelte';
import {defaultPolicy} from './policies';
import {PAC_PLANNER_PROFILE, REBALANCER_PLANNER_PROFILE} from './profile';
import {buildRequest, localProblems, stepOfWirePath} from './request';
import type {PlannerSource} from './source';

const NOW = new Date('2026-11-14T12:00:00Z');
const AS_OF = '2026-11-14';
const codec = toolContractMap.portfolio_rebalancer['2.1.0'].input;

type Wire = Record<string, unknown>;

function asset(draft: PlannerDraft, key: string, name: string): DraftAsset {
    const item: DraftAsset = {
        key,
        origin: 'manual',
        sourceAssetId: null,
        name,
        ticker: '',
        assetClass: 'etf',
        iconUrl: null,
        active: true,
        price: {amount: '10', currency: 'EUR', quoteBaseQuantity: '1', referenceDate: AS_OF},
        priceManual: false,
        copiedPrice: null,
        priceStamp: null,
        priceSource: null,
        exposures: [],
        copiedExposures: null,
        exposureStamp: null,
        enteredAt: `${AS_OF}T10:00:00.000Z`,
    };
    draft.addAsset(item);
    return item;
}

/** A source answering one held Asset (asset:11) at Broker 9, which is not among the scenario's Brokers. */
function heldSource(): PlannerSource {
    const generatedAt = `${AS_OF}T09:30:00Z`;
    return {
        asOf: AS_OF,
        targetCurrency: 'EUR',
        generatedAt,
        provenance: [
            {provenance_id: 'source:portfolio-ledger', domain: 'portfolio', source_ref: 'transactions', source_label: null, captured_at: generatedAt},
            {provenance_id: 'source:broker-domain', domain: 'broker', source_ref: 'brokers', source_label: null, captured_at: generatedAt},
        ],
        assets: [{asset_id: 'asset:11', source_asset_id: 11, name: 'Held probe', ticker: null, asset_class: 'etf', icon_url: null, active: true, provenance_id: 'source:portfolio-ledger'}],
        brokers: [
            {
                broker_id: 'broker:9',
                source_broker_id: 9,
                name: 'Held broker probe',
                icon_url: null,
                access_role: 'OWNER',
                ownership_share: '1',
                observed_currencies: ['EUR'],
                active: true,
                operating_profile_status: 'not_available',
                operating_profile: null,
                provenance_id: 'source:broker-domain',
            },
        ],
        holdings: [{holding_id: 'holding:asset:11:broker:9', asset_id: 'asset:11', broker_id: 'broker:9', provenance_id: 'source:portfolio-ledger', quantity: {custody: '12', ownershipShare: '0.5', economic: '6'}}],
        cash: [],
        prices: [],
        classifications: [],
        fxQuotes: [],
        currentDistribution: null,
        issues: [],
    };
}

/**
 * One operative manual Broker buying in EUR, a manual account and a contribution (sources the PAC would route), two manual
 * Assets at 60 % + 30 %, a cash entry at 10 % with limits, and the user's position in a held Asset at another Broker.
 */
function scenario() {
    const draft = new PlannerDraft('EUR', defaultPolicy(REBALANCER_PLANNER_PROFILE), REBALANCER_PLANNER_PROFILE);
    draft.data.asOf = AS_OF;
    const broker = draft.addManualBroker('Broker probe');
    draft.addManualAccount({name: 'Bank probe', currency: 'EUR', available: '100', selected: '50'});
    const contribution = draft.addContribution('EUR', 'Salary probe');
    draft.contribution(contribution.key)!.amount = '200';
    const first = asset(draft, 'asset:first', 'First probe');
    const second = asset(draft, 'asset:second', 'Second probe');
    const source = heldSource();
    applyOwnedPositions(draft, source, newCopyRecord(draft, 'positions', source), ownedAssets(source).rows);
    draft.asset('asset:11')!.price = {amount: '20', currency: 'EUR', quoteBaseQuantity: '1', referenceDate: AS_OF};
    const entry = draft.addCashEntry(broker.key, 'EUR');
    draft.data.targets[first.key] = '60';
    draft.data.targets[second.key] = '30';
    draft.data.targets[entry.key] = '10';
    draft.setLimit(entry.key, 'minimum', '500');
    draft.setLimit(entry.key, 'maximum', '20%');
    return {draft, brokerKey: broker.key, entryKey: entry.key, first, second};
}

function build(draft: PlannerDraft): Wire {
    const outcome = buildRequest(draft, NOW);
    expect(outcome.ok ? [] : outcome.problems.map((problem) => `${problem.step}:${problem.id}`)).toEqual([]);
    if (!outcome.ok) throw new Error('unreachable');
    expect(outcome.built.resolved).toEqual(codec.parse(outcome.built.request));
    return outcome.built.request as unknown as Wire;
}

describe('the Rebalancer request', () => {
    it('invest_only sends positions and buy routes, no tax section without a known cost, and passes its own codec', () => {
        const {draft, first} = scenario();
        const wire = build(draft);

        expect(wire.policy).toBe('invest_only');
        expect(wire).not.toHaveProperty('tax');
        expect(wire.holdings).toEqual([
            {
                holding_id: 'holding:asset:11:broker:9',
                asset_id: 'asset:11',
                broker_id: 'broker:9',
                custody_quantity: '12',
                economic_share: '0.5',
                planning_quantity: '6',
                quantity_unit: 'asset_unit',
                provenance_id: expect.stringMatching(/source:portfolio-ledger$/),
            },
        ]);
        const routes = wire.order_routes as Wire[];
        expect(routes.length).toBeGreaterThan(0);
        expect(routes.every((route) => route.side === 'buy')).toBe(true);
        expect(routes.map((route) => route.asset_id)).toContain(first.key);
    });

    it('the rebalancer request declares no funding routes', () => {
        const {draft} = scenario();
        const wire = build(draft);

        expect(wire).not.toHaveProperty('funding_routes');
        // The sources are still in the request: every cash reaches every Broker.
        expect((wire.existing_cash as Wire[]).length).toBe(1);
        expect((wire.contributions as Wire[]).length).toBe(1);
    });

    it('cash entries carry weight, minimum and maximum', () => {
        const {draft, brokerKey, entryKey} = scenario();
        const wire = build(draft);

        const entries = wire.target_weights as Wire[];
        expect(entries.map((entry) => entry.kind)).toEqual(['asset', 'asset', 'asset', 'cash']);
        expect(entries.find((entry) => entry.kind === 'cash')).toEqual({
            kind: 'cash',
            broker_id: brokerKey,
            currency: 'EUR',
            weight: '0.1',
            minimum: {kind: 'amount', amount: {amount: '500', currency: 'EUR'}},
            maximum: {kind: 'share', share: '0.2'},
        });
        expect(draft.data.limits[entryKey]).toBeDefined();
        // The held Asset has no target typed: it goes with weight 0.
        expect(entries.find((entry) => entry.asset_id === 'asset:11')).toEqual({kind: 'asset', asset_id: 'asset:11', weight: '0'});
    });

    it('targets total counts assets and cash entries', () => {
        const {draft, entryKey} = scenario();
        draft.data.targets[entryKey] = '';

        expect(localProblems(draft).map((problem) => problem.key)).toContain('targetTotalNotHundred');
        draft.data.targets[entryKey] = '10';
        expect(localProblems(draft).map((problem) => problem.key)).not.toContain('targetTotalNotHundred');
    });

    it('fidelity travels as level, custom or target_first; «Balanced» by default', () => {
        const {draft} = scenario();
        expect(build(draft).target_fidelity).toEqual({kind: 'level', level: 'balanced'});

        draft.data.fidelity = {kind: 'level', level: 'cost_aware'};
        expect(build(draft).target_fidelity).toEqual({kind: 'level', level: 'cost_aware'});
        draft.data.fidelity = {kind: 'custom', lambda: '0.0123'};
        expect(build(draft).target_fidelity).toEqual({kind: 'custom', lambda: '0.0123'});
        draft.data.fidelity = {kind: 'target_first'};
        expect(build(draft).target_fidelity).toEqual({kind: 'target_first'});
    });

    it('a copied position edited by the user travels as manual', () => {
        const {draft} = scenario();
        draft.data.positions[0].quantity = '4';
        const wire = build(draft);

        const holding = (wire.holdings as Wire[])[0];
        expect(holding.planning_quantity).toBe('4');
        expect(holding.custody_quantity).toBe('12');
        const provenance = (wire.provenance as Wire[]).find((item) => item.provenance_id === holding.provenance_id);
        expect(provenance?.kind).toBe('manual');
    });

    it('a Broker with positions only travels without order modes, and no route touches it', () => {
        const {draft} = scenario();
        const wire = build(draft);

        const held = (wire.brokers as Wire[]).find((broker) => broker.broker_id === 'broker:9');
        expect(held).toMatchObject({broker_id: 'broker:9', identity: {kind: 'domain_broker', source_broker_id: '9', name: 'Held broker probe', active: true}, conversion_mode: 'automatic'});
        expect(held).not.toHaveProperty('capabilities');
        expect(held).not.toHaveProperty('fee_schedules');
        expect((wire.order_routes as Wire[]).some((route) => route.broker_id === 'broker:9')).toBe(false);
        expect(draft.data.routes[routeKey('asset:11', 'broker:9')]).toBeUndefined();
    });

    it('a position quantity that is not a number stops the request on the Assets step', () => {
        const {draft} = scenario();
        draft.data.positions[0].quantity = 'abc';

        expect(localProblems(draft).map((problem) => `${problem.step}:${problem.key}`)).toContain('assets:positionQuantityInvalid');
    });

    it('holding issues go to Assets', () => {
        expect(stepOfWirePath(['holdings', 0, 'planning_quantity'])).toBe('assets');
    });

    it('the preview sends «Balanced» whatever the fidelity; the plan sends the draft λ and refuses a «Custom» without one', () => {
        const {draft, entryKey} = scenario();
        draft.data.fidelity = {kind: 'custom', lambda: ''};
        // An incomplete total: the preview builds anyway.
        draft.data.targets[entryKey] = '';

        // R1-F (b): no number of the preview depends on the fidelity, and the page keys it without it.
        for (const fidelity of [{kind: 'custom', lambda: ''}, {kind: 'custom', lambda: '0.0123'}, {kind: 'target_first'}, {kind: 'level', level: 'faithful'}] as const) {
            draft.data.fidelity = fidelity;
            const preview = buildRequest(draft, NOW, {operation: 'preview'});
            expect(preview.ok ? [] : preview.problems.map((problem) => problem.key)).toEqual([]);
            if (!preview.ok) return;
            expect(preview.built.request).toMatchObject({operation: 'preview', target_fidelity: {kind: 'level', level: 'balanced'}});
            expect(preview.built.request).not.toHaveProperty('custom_reference_amount');
        }

        draft.data.targets[entryKey] = '10';
        draft.data.fidelity = {kind: 'custom', lambda: ''};
        const plan = buildRequest(draft, NOW);
        // Step 10b: the plan refuses it as a problem of the Strategy step, the field's (no longer a structure error).
        expect(plan.ok ? [] : plan.problems.map((problem) => `${problem.step}:${problem.key}`)).toEqual(['strategy:fidelityCustomMissing']);
        draft.data.fidelity = {kind: 'custom', lambda: '0.0123'};
        const planned = buildRequest(draft, NOW);
        expect(planned.ok && planned.built.request).toMatchObject({target_fidelity: {kind: 'custom', lambda: '0.0123'}});
    });
});

/** The scenario with a position of the First Asset at the operative Broker: something to sell. */
function selling(policy: 'invest_only' | 'invest_and_sell' = 'invest_and_sell') {
    const made = scenario();
    const {draft, brokerKey, first} = made;
    draft.data.policy = policy;
    draft.data.positions.push({
        key: `holding:${first.key}:${brokerKey}`,
        assetKey: first.key,
        brokerKey,
        sourceBrokerId: 1,
        brokerName: 'Broker probe',
        brokerIconUrl: null,
        custody: '10',
        ownershipShare: '1',
        accessRole: 'OWNER',
        quantity: '10',
        copiedQuantity: '10',
        copiedCostBasis: null,
        typedCostBasis: null,
        costBasisStamp: null,
        stamp: {copyId: draft.data.positions[0].stamp.copyId, provenanceId: draft.data.positions[0].stamp.provenanceId},
        enteredAt: `${AS_OF}T10:00:00.000Z`,
    });
    return made;
}

const list = (wire: Wire, key: string) => (wire[key] ?? []) as Wire[];
const sellRoutes = (wire: Wire) => list(wire, 'order_routes').filter((route) => route.side === 'sell');
const schedules = (wire: Wire, brokerKey: string) => (list(wire, 'brokers').find((broker) => broker.broker_id === brokerKey)?.fee_schedules ?? []) as Wire[];
const tax = (wire: Wire) => wire.tax as Record<string, Wire[] | undefined>;

describe('the Rebalancer request, «Invest and sell»', () => {
    it('«Sell» says nothing under «Invest only»: no sale route, sale fee, tax fact of a sale or exchange rate of its own', () => {
        const {draft, brokerKey, first} = selling('invest_only');
        draft.broker(brokerKey)!.modes[0].sale = {fixedFee: '3', ratePercent: '0', floor: '0', cap: ''};
        draft.setSale(first.key, brokerKey, {minimum: '2'});
        expect(draft.sellChosen(first.key, brokerKey)).toBe(true);

        const wire = build(draft);

        expect(wire.policy).toBe('invest_only');
        expect(sellRoutes(wire)).toEqual([]);
        expect(schedules(wire, brokerKey).filter((schedule) => schedule.side === 'sell')).toEqual([]);
        expect(wire).not.toHaveProperty('tax');
    });

    it('sends a sale route per position with «Sell» on, with its limits and its own fee schedule, even of zeros', () => {
        const {draft, brokerKey, first} = selling();
        draft.setSale(first.key, brokerKey, {minimum: '2', maximum: '5'});

        const wire = build(draft);

        expect(wire.policy).toBe('invest_and_sell');
        const [route] = sellRoutes(wire);
        expect(sellRoutes(wire)).toHaveLength(1);
        expect(route).toMatchObject({
            asset_id: first.key,
            broker_id: brokerKey,
            side: 'sell',
            minimum_if_active: {kind: 'whole_quantity', quantity: '2', unit: 'asset_unit'},
            cap: {kind: 'quantity', quantity: '5', unit: 'asset_unit'},
        });
        // The Broker charges nothing: the schedule travels all the same, the route requires one.
        expect(schedules(wire, brokerKey)).toEqual([{fee_schedule_id: route.fee_schedule_id, capability_id: route.capability_id, side: 'sell'}]);
    });

    it('a sale fee of its own goes on the sale schedule; «same as the purchase» copies the purchase fee', () => {
        const {draft, brokerKey} = selling();
        const mode = draft.broker(brokerKey)!.modes[0];
        mode.fixedFee = '1';
        const sent = () => schedules(build(draft), brokerKey).map((schedule) => ({side: schedule.side, fixed: (schedule.fixed_fee as Wire | undefined)?.amount}));

        expect(sent()).toEqual([
            {side: 'buy', fixed: '1'},
            {side: 'sell', fixed: '1'},
        ]);
        mode.sale = {fixedFee: '5', ratePercent: '0', floor: '0', cap: ''};
        expect(sent()).toEqual([
            {side: 'buy', fixed: '1'},
            {side: 'sell', fixed: '5'},
        ]);
    });

    it('the tax facts: no baskets by default, 26% on the Asset, the regime «declarative» when not said, the known cost', () => {
        const {draft, brokerKey, first} = selling();
        const position = draft.data.positions.find((item) => item.brokerKey === brokerKey)!;
        position.typedCostBasis = {amount: '7', currency: 'EUR'};

        const facts = tax(build(draft));

        expect(facts.baskets ?? []).toEqual([]);
        expect(facts.assets).toEqual([expect.objectContaining({asset_id: first.key, gain_basket_id: null, loss_basket_id: null, tax_rate: '0.26'})]);
        expect(facts.brokers).toEqual([expect.objectContaining({broker_id: brokerKey, tax_regime: 'declarative'})]);
        expect(facts.cost_bases).toEqual([expect.objectContaining({holding_id: position.key, average_unit_cost: {amount: '7', currency: 'EUR'}})]);
        expect(facts.carried_losses ?? []).toEqual([]);
    });

    it('an unknown cost is left to the backend, not a problem of the page', () => {
        const {draft} = selling();

        expect(tax(build(draft)).cost_bases ?? []).toEqual([]);
    });

    it('«Custom»: the baskets, the choices per Asset, the losses carried in each scope', () => {
        const {draft, brokerKey, first} = selling();
        draft.setTaxPreset('custom', 'Other income');
        const [basket] = draft.data.tax.baskets;
        expect(basket).toMatchObject({name: 'Other income', ratePercent: '26'});
        draft.setAssetTax(first.key, {lossBasket: basket.key, ratePercent: '12.5', withholdingPercent: '15'});
        draft.setCarriedLoss('declared', basket.key, '400');

        const facts = tax(build(draft));

        expect(facts.baskets).toEqual([{basket_id: basket.key, name: 'Other income', reference_rate: '0.26'}]);
        expect(facts.assets).toEqual([expect.objectContaining({gain_basket_id: null, loss_basket_id: basket.key, tax_rate: '0.125', foreign_withholding_rate: '0.15'})]);
        expect(facts.carried_losses).toEqual([expect.objectContaining({scope: {kind: 'declared'}, basket_id: basket.key, amount: {amount: '400', currency: 'EUR'}})]);

        draft.broker(brokerKey)!.taxRegime = 'administered';
        draft.setCarriedLoss(brokerKey, basket.key, '10');
        expect(tax(build(draft)).carried_losses).toEqual([expect.objectContaining({scope: {kind: 'broker', broker_id: brokerKey}, amount: {amount: '10', currency: 'EUR'}})]);

        // «No offsetting» leaves the baskets and the losses out, and keeps them in the draft.
        draft.setTaxPreset('none');
        const none = tax(build(draft));
        expect(none.baskets ?? []).toEqual([]);
        expect(none.carried_losses ?? []).toEqual([]);
        expect(draft.data.tax.baskets).toHaveLength(1);
    });

    it('a Broker that goes back to «declarative» sends no loss of its own: the engine would refuse the request', () => {
        const {draft, brokerKey} = selling();
        draft.setTaxPreset('custom', 'Other income');
        const [basket] = draft.data.tax.baskets;
        const regime = (taxRegime: 'administered' | 'declarative') => draft.replaceBroker({...draft.broker(brokerKey)!, taxRegime});
        regime('administered');
        draft.setCarriedLoss(brokerKey, basket.key, '10');
        expect(tax(build(draft)).carried_losses).toEqual([expect.objectContaining({scope: {kind: 'broker', broker_id: brokerKey}})]);

        regime('declarative');

        const facts = tax(build(draft));
        expect(facts.brokers).toEqual([expect.objectContaining({broker_id: brokerKey, tax_regime: 'declarative'})]);
        expect(facts.carried_losses ?? []).toEqual([]);
        // A figure the page no longer shows stops nothing either (`build` fails on any local problem).
        draft.setCarriedLoss(brokerKey, basket.key, '-1');
        expect(tax(build(draft)).carried_losses ?? []).toEqual([]);
    });

    it('a basket removed takes its choices and its losses with it', () => {
        const {draft, first} = selling();
        draft.setTaxPreset('custom', 'Other income');
        const [basket] = draft.data.tax.baskets;
        draft.setAssetTax(first.key, {gainBasket: basket.key});
        draft.setCarriedLoss('declared', basket.key, '400');

        draft.removeBasket(basket.key);

        expect(draft.assetTax(first.key).gainBasket).toBeNull();
        expect(draft.data.tax.carried).toEqual({});
    });

    it('with no money to invest, only «Invest only» stops, and at the Strategy step, never at Cash (PN §9.8)', () => {
        const {draft} = selling();
        draft.data.cash = [];
        draft.data.contributions = [];
        const noMoney = () => localProblems(draft).filter((problem) => problem.key.startsWith('noLiquidity'));

        expect(noMoney()).toEqual([]);
        expect(build(draft).policy).toBe('invest_and_sell');

        draft.data.policy = 'invest_only';
        expect(noMoney()).toMatchObject([{key: 'noLiquidityInvestOnly', step: 'strategy', otherSteps: ['liquidity']}]);
        // The Targets step's preview still goes: the strategy is chosen after it.
        expect(buildRequest(draft, NOW, {operation: 'preview'}).ok).toBe(true);
        expect(buildRequest(draft, NOW).ok).toBe(false);

        // With no policy chosen, only «policyMissing» speaks.
        draft.data.policy = '';
        expect(noMoney()).toEqual([]);
    });

    it('the PAC still asks for money at the Cash step', () => {
        const draft = new PlannerDraft('EUR', 'proportional', PAC_PLANNER_PROFILE);

        expect(localProblems(draft)).toContainEqual(expect.objectContaining({key: 'noLiquidity', step: 'liquidity'}));
    });

    it('the known average costs travel with both strategies, for the gains of the Assets step; «Invest only» sends no other tax fact (PN-PL)', () => {
        const {draft, brokerKey} = selling('invest_only');
        const position = draft.data.positions.find((item) => item.brokerKey === brokerKey)!;
        position.typedCostBasis = {amount: '7', currency: 'EUR'};
        const cost = [expect.objectContaining({holding_id: position.key, average_unit_cost: {amount: '7', currency: 'EUR'}})];

        expect(build(draft).tax).toEqual({cost_bases: cost});
        const previewed = buildRequest(draft, NOW, {operation: 'preview'});
        expect(previewed.ok && (previewed.built.request as unknown as Wire).tax).toEqual({cost_bases: cost});

        // No route sells: the cost still travels.
        draft.data.policy = 'invest_and_sell';
        draft.setSale(position.assetKey, brokerKey, {enabled: false});
        expect(build(draft).tax).toEqual({cost_bases: cost});
    });

    it('«Invest only»: the re-read before «Calculate» asks no cost, and the copied one still travels with its source (PN-PL)', () => {
        const {draft} = scenario();
        const costed = {...heldSource(), wacContexts: [{holding_id: 'holding:asset:11:broker:9', unit_cost: '12.5', currency: 'EUR', provenance_id: 'source:portfolio-ledger'}]};
        applyOwnedPositions(draft, costed, newCopyRecord(draft, 'positions', costed), ownedAssets(costed).rows);
        // Read again later, with another quantity and no costs: «Invest only» does not ask for them.
        const later = {...heldSource(), generatedAt: `${AS_OF}T11:00:00Z`};
        later.holdings = [{...later.holdings[0], quantity: {custody: '14', ownershipShare: '0.5', economic: '7'}}];
        refreshCopiedFacts(draft, later, refreshPlan(draft)!);

        const wire = build(draft);
        const [cost] = tax(wire).cost_bases!;

        expect(list(wire, 'holdings')[0].planning_quantity).toBe('7');
        expect(cost.average_unit_cost).toEqual({amount: '12.5', currency: 'EUR'});
        expect(list(wire, 'provenance').map((record) => record.provenance_id)).toContain(cost.provenance_id);
    });

    it('a rate read on the Assets step travels in the preview, so a foreign position can have its gain (PN §9.10)', () => {
        const {draft, brokerKey} = scenario();
        draft.asset('asset:11')!.price!.currency = 'USD';
        const broker = draft.broker(brokerKey)!;
        broker.modes.push({...broker.modes[0], key: 'mode:usd', currency: 'USD'});
        const held = heldSource();
        const rates: PlannerSource = {
            ...held,
            provenance: [...held.provenance, {provenance_id: 'source:saved-fx', domain: 'fx', source_ref: 'fx_rates', source_label: null, captured_at: `${AS_OF}T09:00:00Z`}],
            fxQuotes: [{fx_quote_id: 'fx:EUR/USD:probe', pair: 'EUR/USD', rate: '1.1', reference_date: AS_OF, source: 'ECB', days_before_requested: 0, provenance_id: 'source:saved-fx'}],
        };
        const preview = () => {
            const outcome = buildRequest(draft, NOW, {operation: 'preview'});
            if (!outcome.ok) throw new Error(outcome.problems.map((problem) => problem.key).join());
            return outcome.built.request as unknown as Wire;
        };
        const before = draft.previewFingerprint;
        expect(preview()).not.toHaveProperty('fx_rates');

        applyAwaitingFxRates(draft, rates, newCopyRecord(draft, 'fx', rates), ['EUR/USD']);

        expect(JSON.stringify(preview().fx_rates)).toContain('1.1');
        expect(draft.previewFingerprint, 'the shell asks the preview again').not.toBe(before);
    });

    it('a negative cost of a position the plan does not sell is a problem only when the plan sells: the server then reads every cost', () => {
        const {draft, brokerKey} = selling();
        const held = draft.data.positions.find((item) => item.brokerKey !== brokerKey)!;
        held.typedCostBasis = {amount: '-1', currency: 'EUR'};
        const asked = () => localProblems(draft).map((problem) => problem.key);

        expect(asked()).toContain('costBasisNegative');
        draft.data.policy = 'invest_only';
        expect(asked()).not.toContain('costBasisNegative');
    });

    it('a sale leaves its money at that Broker: the buys there need its currency converted', () => {
        const {draft, brokerKey, first} = selling('invest_only');
        draft.broker(brokerKey)!.modes.push(...draft.defaultModes(['USD']));
        draft.asset(first.key)!.price!.currency = 'USD';
        expect(draft.conversionPairs).toEqual([]);

        draft.data.policy = 'invest_and_sell';

        expect(draft.conversionPairs).toEqual(['EUR/USD']);
    });

    it('the page stops what it can see while typing: rates, losses, costs, baskets, sale limits', () => {
        const {draft, brokerKey, first} = selling();
        const position = draft.data.positions.find((item) => item.brokerKey === brokerKey)!;
        draft.setTaxPreset('custom', 'Other income');
        const [basket] = draft.data.tax.baskets;
        basket.name = '';
        draft.setAssetTax(first.key, {ratePercent: '120', withholdingPercent: '-1'});
        draft.setCarriedLoss('declared', basket.key, '-5');
        position.typedCostBasis = {amount: '-1', currency: 'EUR'};
        draft.setSale(first.key, brokerKey, {maximum: 'abc'});

        const found = localProblems(draft).map((problem) => `${problem.step}:${problem.key}`);

        expect(found).toEqual(expect.arrayContaining(['tax:basketIncomplete', 'tax:taxRateOutOfRange', 'tax:withholdingOutOfRange', 'tax:carriedLossNegative', 'assets:costBasisNegative', 'routing:saleLimitInvalid']));

        // Under «Invest only» none of them travels, so none stops the plan.
        draft.data.policy = 'invest_only';
        expect(
            localProblems(draft)
                .map((problem) => problem.step)
                .filter((step) => step === 'tax'),
        ).toEqual([]);
        expect(localProblems(draft).map((problem) => problem.key)).not.toContain('saleLimitInvalid');
    });

    it('the Tax step shows only when the plan sells', () => {
        const {draft} = selling('invest_only');
        expect(draft.visibleSteps).not.toContain('tax');

        draft.data.policy = 'invest_and_sell';
        expect(draft.visibleSteps).toContain('tax');
        expect(draft.visibleSteps.indexOf('tax')).toBe(draft.visibleSteps.indexOf('strategy') + 1);
    });
});

// -- exposures on the wire (PN §9.42) ----------------------------------------------------------

/** The Tool platform refuses a larger request (`ToolPlatformPolicy.max_parameter_bytes`). */
const REQUEST_BYTE_LIMIT = 131_072;
const SECTORS = ['Technology', 'Financials', 'Health Care', 'Industrials', 'Consumer Discretionary', 'Communication Services', 'Consumer Staples', 'Energy', 'Utilities', 'Real Estate', 'Materials'];
const COUNTRIES = ['USA', 'JPN', 'GBR', 'CHN', 'CAN', 'FRA', 'CHE', 'DEU', 'IND', 'AUS', 'TWN', 'NLD', 'KOR', 'SWE', 'DNK', 'ITA', 'ESP', 'HKG', 'BRA', 'ZAF'];

type Classified = [dimension: 'asset_type' | 'sector' | 'geography', category: string, weight: string, provenance?: string];

/** Invented ETFs held at invented Brokers, priced, each classified with `rows`: what the copies of a real page read. */
function etfSource(assets: number, brokers: number, rows: Classified[]): PlannerSource {
    const capturedAt = `${AS_OF}T09:30:00.123456Z`;
    const ids = Array.from({length: assets}, (_, index) => 101 + index);
    const holdingId = (id: number, index: number) => `holding:asset:${id}:broker:${(index % brokers) + 1}`;
    const records = [
        ['source:portfolio', 'portfolio', 'transactions'],
        ['source:market-data', 'market_data', 'assets+price_history'],
        ['source:other-data', 'market_data', 'assets'],
        ['source:broker', 'broker', 'brokers'],
        ['source:wac', 'wac', 'wac'],
    ].map(([provenance_id, domain, source_ref]) => ({provenance_id, domain, source_ref, source_label: null, captured_at: capturedAt}));
    return {
        asOf: AS_OF,
        targetCurrency: 'EUR',
        generatedAt: capturedAt,
        provenance: records,
        assets: ids.map((id) => ({asset_id: `asset:${id}`, source_asset_id: id, name: `Invented Global Equity UCITS ETF (Acc) ${id}`, ticker: `INV${id}`, asset_class: 'ETF', icon_url: null, active: true, provenance_id: 'source:market-data'})),
        brokers: Array.from({length: brokers}, (_, index) => ({
            broker_id: `broker:${index + 1}`,
            source_broker_id: index + 1,
            name: `Invented Broker ${index + 1}`,
            icon_url: null,
            access_role: 'OWNER',
            ownership_share: '1',
            observed_currencies: ['EUR'],
            active: true,
            operating_profile_status: 'not_available',
            operating_profile: null,
            provenance_id: 'source:broker',
        })),
        holdings: ids.map((id, index) => ({holding_id: holdingId(id, index), asset_id: `asset:${id}`, broker_id: `broker:${(index % brokers) + 1}`, provenance_id: 'source:portfolio', quantity: {custody: '123.456', ownershipShare: '1', economic: '123.456'}})),
        wacContexts: ids.map((id, index) => ({holding_id: holdingId(id, index), unit_cost: '87.654321', currency: 'EUR', provenance_id: 'source:wac'})),
        cash: [],
        prices: ids.map((id) => ({price_id: `price:asset:${id}`, asset_id: `asset:${id}`, amount: '101.234567', currency: 'EUR', quote_base_quantity: '1', reference_date: AS_OF, source: 'justetf', provenance_id: 'source:market-data'})),
        classifications: ids.flatMap((id) =>
            rows.map(([dimension, category, weight, provenance]) => ({classification_id: `classification:asset:${id}:${dimension}:${category}`, asset_id: `asset:${id}`, dimension, category_id: category, label: category, weight, provenance_id: provenance ?? 'source:market-data'})),
        ),
        fxQuotes: [],
        currentDistribution: null,
        issues: [],
    } as unknown as PlannerSource;
}

/** The copies of `data` into a new «Invest and sell» draft, every position sellable, the whole target on the first Asset. */
function sellingDraft(data: PlannerSource): PlannerDraft {
    const draft = new PlannerDraft('EUR', defaultPolicy(REBALANCER_PLANNER_PROFILE), REBALANCER_PLANNER_PROFILE);
    draft.data.asOf = AS_OF;
    applyBrokerCopy(
        draft,
        data,
        newCopyRecord(draft, 'brokers', data),
        data.brokers.map((row) => row.source_broker_id),
    );
    applyOwnedPositions(draft, data, newCopyRecord(draft, 'positions', data), ownedAssets(data).rows);
    const ids = data.assets.map((row) => row.source_asset_id);
    applyAddedAssetPrices(draft, data, newCopyRecord(draft, 'prices', data), ids);
    applyAddedAssetClassifications(draft, data, newCopyRecord(draft, 'classifications', data), ids);
    const contribution = draft.addContribution('EUR', 'Invented salary');
    draft.contribution(contribution.key)!.amount = '1500';
    draft.data.assets.forEach((item, index) => (draft.data.targets[item.key] = index === 0 ? String(101 - draft.data.assets.length) : '1'));
    draft.data.policy = 'invest_and_sell';
    for (const position of draft.data.positions) draft.setSale(position.assetKey, position.brokerKey, {enabled: true});
    return draft;
}

describe('the exposures of a copied Asset on the wire', () => {
    it('keeps each source apart: two sources in one dimension are two groups', () => {
        const draft = sellingDraft(
            etfSource(1, 1, [
                ['sector', 'Technology', '0.5'],
                ['sector', 'Energy', '0.3', 'source:other-data'],
                ['sector', 'Utilities', '0.2'],
            ]),
        );
        const [sent] = build(draft).assets as {exposures: {dimension: string; provenance_id: string; category_ids: string[]; weights: string[]}[]}[];

        expect(sent.exposures.map((group) => [group.dimension, group.provenance_id.replace(/^copy:\d+\//, ''), group.category_ids, group.weights])).toEqual([
            ['sector', 'source:market-data', ['Technology', 'Utilities'], ['0.5', '0.2']],
            ['sector', 'source:other-data', ['Energy'], ['0.3']],
        ]);
    });

    it('fits thirty fully classified ETFs at three Brokers, selling with tax, in one request', () => {
        const rows: Classified[] = [['asset_type', 'ETF', '1'], ...SECTORS.map((name): Classified => ['sector', name, '0.0909']), ...COUNTRIES.map((code): Classified => ['geography', code, '0.05'])];
        const wire = build(sellingDraft(etfSource(30, 3, rows)));
        const bytes = new TextEncoder().encode(JSON.stringify(wire)).length;
        process.stdout.write(`\n30 ETFs, 32 categories each, 3 Brokers: ${bytes} bytes\n`);

        // The shape is the whole one: thirty Assets with every category, sale routes and a tax row for each.
        const assets = wire.assets as {exposures: {category_ids: string[]}[]}[];
        expect(assets.map((item) => item.exposures.flatMap((group) => group.category_ids).length)).toEqual(Array(30).fill(32));
        expect((wire.exposure_labels as unknown[]).length).toBe(32);
        const tax = wire.tax as {assets: unknown[]; cost_bases: unknown[]};
        expect([tax.assets.length, tax.cost_bases.length]).toEqual([30, 30]);
        expect(bytes).toBeLessThan(REQUEST_BYTE_LIMIT);
    }, 60_000);
});
