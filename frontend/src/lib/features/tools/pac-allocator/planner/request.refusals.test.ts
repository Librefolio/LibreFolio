// @vitest-environment jsdom
/**
 * The refused inputs of the planner: one table, what is typed wrong → the local problem it owes.
 *
 * Every row starts from the same sendable draft, spoils one thing and reads the whole list of local problems, so a row
 * also says that nothing else is reported. It reads whether the request is still built too, and whether the scenario
 * preview is: the preview answers a draft still being typed, so a few problems do not stop it (`PREVIEW_TOLERATED`).
 *
 * Elsewhere, and not repeated here: the sign of an amount and of an order step (the C-76 table of `request.test.ts`),
 * the limits of a target (its F2 blocks), the positions and sale limits of the Rebalancer (`request.rebalancer.test.ts`).
 *
 * A problem is read by its step, key, entity and values; no word of a catalogue is read. jsdom is here for the compile
 * target of `draft.svelte.ts`, as in `request.test.ts`.
 */
import {describe, expect, it, vi} from 'vitest';

// source.ts and the tool client import the API client. Nothing here talks to a server.
vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: () => vi.fn(async () => undefined)}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));

import {PlannerDraft, routeKey, type DraftAsset, type DraftExposure} from './draft.svelte';
import {REBALANCER_PLANNER_PROFILE, type PlannerProfile, PAC_PLANNER_PROFILE} from './profile';
import {defaultPolicy} from './policies';
import {buildRequest, localProblems} from './request';
import type {PlannerStep} from './types';

const NOW = new Date('2026-09-16T12:00:00Z');
const AS_OF = '2026-09-16';

interface Scenario {
    draft: PlannerDraft;
    brokerKey: string;
    assetKey: string;
    cashKey: string;
}

function manualAsset(draft: PlannerDraft, name: string): DraftAsset {
    return {
        key: draft.nextId('manual-asset'),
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
        enteredAt: NOW.toISOString(),
    };
}

/** A sendable draft: one Broker (EUR, whole units, no fee), one EUR Asset at 100%, a manual account that funds the Broker. */
function scenario(profile: PlannerProfile = PAC_PLANNER_PROFILE, policy = 'proportional'): Scenario {
    const draft = new PlannerDraft('EUR', policy, profile);
    draft.data.asOf = AS_OF;
    const brokerKey = draft.addManualBroker('Broker probe').key;
    const asset = manualAsset(draft, 'Manual ETF probe');
    draft.addAsset(asset);
    draft.data.targets[asset.key] = '100';
    const cash = draft.addManualAccount({name: 'Bank probe', currency: 'EUR', available: '100', selected: '50'});
    return {draft, brokerKey, assetKey: asset.key, cashKey: cash.key};
}

const broker = ({draft, brokerKey}: Scenario) => draft.broker(brokerKey)!;
const mode = (s: Scenario) => broker(s).modes[0];
const asset = ({draft, assetKey}: Scenario) => draft.asset(assetKey)!;
const route = ({draft, assetKey, brokerKey}: Scenario) => draft.data.routes[routeKey(assetKey, brokerKey)];
const funding = (s: Scenario) => broker(s).funding[0];
const exposure = (extra: Partial<DraftExposure> = {}): DraftExposure => ({dimension: 'sector', categoryId: 'tech', label: 'Tech', weightPercent: '50', provenanceId: null, ...extra}) as DraftExposure;

/** The Asset priced and traded in dollars, paid with euro: a conversion the draft needs a rate and a spread for. */
function inDollars(s: Scenario): string {
    asset(s).price!.currency = 'USD';
    mode(s).currency = 'USD';
    expect(s.draft.conversionPairs, 'control: the draft converts').toHaveLength(1);
    return s.draft.conversionPairs[0];
}

interface Owed {
    step: PlannerStep;
    key: string;
    entity: string | null;
    values?: Record<string, string>;
}

const BROKER = 'Broker probe';
const ASSET = 'Manual ETF probe';
const MODE = `${BROKER} · EUR`;
const ROUTE = `${ASSET} · ${BROKER}`;

interface Row {
    refused: string;
    spoil: (s: Scenario) => void;
    owed: (s: Scenario) => Owed[];
    /** The scenario preview is built all the same. */
    preview?: true;
}

const one =
    (step: PlannerStep, key: string, entity: string | null = null, values: Record<string, string> = {}) =>
    (): Owed[] => [{step, key, entity, values}];
const fee = (field: string) => one('brokers', 'feeFieldMissing', MODE, {field});

const ROWS: Row[] = [
    {refused: 'no valuation currency', spoil: (s) => (s.draft.data.valuationCurrency = ''), owed: one('scenario', 'valuationCurrencyMissing')},
    {refused: 'no cash and no contribution', spoil: (s) => s.draft.removeCash(s.cashKey), owed: one('liquidity', 'noLiquidity'), preview: true},
    {
        refused: 'a contribution with no label, named by its currency',
        spoil: (s) => (s.draft.contribution(s.draft.addContribution('EUR', '  ').key)!.amount = '10'),
        owed: one('liquidity', 'contributionLabelMissing', 'EUR'),
    },
    {refused: 'no Broker to propose orders on', spoil: (s) => s.draft.removeBroker(s.brokerKey), owed: one('brokers', 'noOperativeBroker')},
    {refused: 'a Broker with no name, named by its key', spoil: (s) => (broker(s).name = '  '), owed: (s) => [{step: 'brokers', key: 'brokerNameMissing', entity: s.brokerKey, values: {}}]},
    {refused: 'a Broker with no order mode', spoil: (s) => (broker(s).modes = []), owed: one('brokers', 'brokerNoMode', BROKER)},
    {refused: 'two order modes in one currency', spoil: (s) => broker(s).modes.push({...mode(s), key: 'second-mode'}), owed: one('brokers', 'modeDuplicateCurrency', MODE)},
    {refused: 'a fraction as the step of whole units', spoil: (s) => (mode(s).step = '1.5'), owed: one('brokers', 'modeStepNotWhole', MODE)},
    {refused: 'a fixed fee that is no number', spoil: (s) => (mode(s).fixedFee = 'x'), owed: fee('fixedFee')},
    {refused: 'an empty percentage fee', spoil: (s) => (mode(s).ratePercent = ''), owed: fee('ratePercent')},
    {refused: 'a minimum fee that is no number', spoil: (s) => (mode(s).floor = 'x'), owed: fee('floor')},
    {refused: 'a maximum fee that is no number', spoil: (s) => (mode(s).cap = 'x'), owed: fee('cap')},
    {refused: 'a funding priority that is no whole number', spoil: (s) => (funding(s).priority = '1.5'), owed: one('brokers', 'fundingPriorityInvalid', BROKER)},
    {refused: 'a transfer cap that is no number', spoil: (s) => (funding(s).cap = 'x'), owed: one('brokers', 'fundingCapInvalid', BROKER)},
    {refused: 'a transfer from a source that is gone', spoil: (s) => (funding(s).source = {kind: 'cash', cashKey: 'gone'}), owed: one('brokers', 'fundingSourceMissing', BROKER)},
    {refused: 'no Asset', spoil: (s) => s.draft.removeAsset(s.assetKey), owed: one('assets', 'noAssets')},
    {refused: 'an Asset with no name, named by its key', spoil: (s) => (asset(s).name = ' '), owed: (s) => [{step: 'assets', key: 'assetNameMissing', entity: s.assetKey, values: {}}]},
    {refused: 'an Asset class that is no lowercase code', spoil: (s) => (asset(s).assetClass = 'Et f'), owed: one('assets', 'assetClassInvalid', ASSET)},
    {refused: 'an Asset class of two letters', spoil: (s) => (asset(s).assetClass = 'et'), owed: one('assets', 'assetClassInvalid', ASSET)},
    {refused: 'a price that is no number', spoil: (s) => (asset(s).price!.amount = 'x'), owed: one('assets', 'priceInvalid', ASSET)},
    {refused: 'empty «units per price»', spoil: (s) => (asset(s).price!.quoteBaseQuantity = ''), owed: one('assets', 'quoteBasisInvalid', ASSET)},
    {refused: 'a price with no currency', spoil: (s) => (asset(s).price!.currency = ''), owed: one('assets', 'priceCurrencyMissing', ASSET)},
    {refused: 'an exposure with no label', spoil: (s) => asset(s).exposures.push(exposure({label: ' '})), owed: one('assets', 'exposureIncomplete', ASSET)},
    {refused: 'an exposure with no category', spoil: (s) => asset(s).exposures.push(exposure({categoryId: ''})), owed: one('assets', 'exposureIncomplete', ASSET)},
    {refused: 'an exposure whose weight is no number', spoil: (s) => asset(s).exposures.push(exposure({weightPercent: 'x'})), owed: one('assets', 'exposureIncomplete', ASSET)},
    {refused: 'an exposure category too long for the planner', spoil: (s) => asset(s).exposures.push(exposure({categoryId: 'x'.repeat(200)})), owed: one('assets', 'exposureIdTooLong', ASSET)},
    {refused: 'every order route switched off', spoil: (s) => (route(s).enabled = false), owed: one('routing', 'noEnabledRoute'), preview: true},
    {refused: 'a Broker with no mode in the Asset’s currency', spoil: (s) => (mode(s).currency = 'USD'), owed: one('routing', 'routeNoMode', ROUTE, {currency: 'EUR'})},
    {refused: 'a route priority below zero', spoil: (s) => (route(s).priority = '-1'), owed: one('routing', 'routePriorityInvalid', ROUTE)},
    {refused: 'a route cap that is no number', spoil: (s) => (route(s).cap = 'x'), owed: one('routing', 'routeCapInvalid', ROUTE)},
    {refused: 'a route minimum that is no number', spoil: (s) => (route(s).minimumIfActive = 'x'), owed: one('routing', 'routeMinimumInvalid', ROUTE)},
    {refused: 'an empty execution margin', spoil: (s) => (route(s).marginPercent = ''), owed: one('routing', 'routeMarginInvalid', ROUTE)},
    {
        refused: 'a target that is no number, which counts as nothing in the total',
        spoil: (s) => (s.draft.data.targets[s.assetKey] = 'x'),
        owed: (): Owed[] => [
            {step: 'targets', key: 'targetInvalid', entity: ASSET, values: {}},
            {step: 'targets', key: 'targetTotalNotHundred', entity: null, values: {total: '0'}},
        ],
    },
    {refused: 'targets that total 40%', spoil: (s) => (s.draft.data.targets[s.assetKey] = '40'), owed: one('targets', 'targetTotalNotHundred', null, {total: '40'}), preview: true},
    {
        refused: 'an exchange rate that is no number',
        spoil: (s) => {
            const pair = inDollars(s);
            s.draft.ensureFx(pair).rate = 'x';
        },
        owed: (s) => [{step: 'fx', key: 'fxRateInvalid', entity: s.draft.conversionPairs[0], values: {}}],
    },
    {
        refused: 'an empty conversion spread',
        spoil: (s) => {
            inDollars(s);
            s.draft.data.fxSpreadPercent = '';
        },
        owed: one('fx', 'fxSpreadInvalid'),
    },
    {refused: '«Custom» fidelity with a λ of zero', spoil: (s) => (s.draft.data.fidelity = {kind: 'custom', lambda: '0'} as PlannerDraft['data']['fidelity']), owed: one('strategy', 'fidelityCustomMissing'), preview: true},
];

const read = (draft: PlannerDraft) => localProblems(draft).map(({step, key, entity, values}) => ({step, key, entity, values}));
const keys = (outcome: ReturnType<typeof buildRequest>) => (outcome.ok ? [] : outcome.problems.map((problem) => problem.key));

describe('localProblems: the refused inputs', () => {
    it('control: the draft every row starts from is sendable, in euro and in dollars with its rate', () => {
        expect(defaultPolicy(), 'the PAC starts with its only strategy').toBe('proportional');

        const euro = scenario();
        expect(read(euro.draft)).toEqual([]);
        expect(keys(buildRequest(euro.draft, NOW))).toEqual([]);

        const dollar = scenario();
        dollar.draft.ensureFx(inDollars(dollar)).rate = '1.1';
        expect(read(dollar.draft)).toEqual([]);
        expect(keys(buildRequest(dollar.draft, NOW))).toEqual([]);
    });

    it.each(ROWS.map((row) => [row.refused, row] as const))('%s', (_refused, {spoil, owed, preview = false}) => {
        const s = scenario();
        spoil(s);
        const expected = owed(s);

        expect(read(s.draft)).toEqual(expected);
        expect(buildRequest(s.draft, NOW).ok, 'the request is not sent').toBe(false);
        expect(buildRequest(s.draft, NOW, {operation: 'preview'}).ok, 'the preview').toBe(preview);
    });

    it('refuses a copied fact that lost its source record, when the request is written', () => {
        const s = scenario();
        Object.assign(asset(s), {priceStamp: {copyId: 'copy:gone', provenanceId: 'price'}, copiedPrice: {...asset(s).price!}, priceManual: false});

        expect(read(s.draft), 'nothing typed is wrong').toEqual([]);
        const outcome = buildRequest(s.draft, NOW);

        expect(outcome.ok ? [] : outcome.problems.map(({step, key, entity}) => ({step, key, entity}))).toEqual([{step: 'assets', key: 'provenanceUnavailable', entity: s.assetKey}]);
    });

    it('says each thing once: two bad fee fields are two problems, two bad exposures of one Asset are one', () => {
        const fees = scenario();
        mode(fees).fixedFee = 'x';
        mode(fees).floor = 'x';
        expect(read(fees.draft)).toEqual([...fee('fixedFee')(), ...fee('floor')()]);

        const exposures = scenario();
        asset(exposures).exposures.push(exposure({label: ''}), exposure({weightPercent: 'x'}));
        expect(read(exposures.draft)).toEqual(one('assets', 'exposureIncomplete', ASSET)());
    });

    it('does not read the fields of a transfer switched off', () => {
        const s = scenario();
        Object.assign(funding(s), {enabled: false, priority: 'x', cap: 'x'});

        expect(read(s.draft)).toEqual([]);
    });

    it('does not read the fields of a route switched off', () => {
        const s = scenario();
        Object.assign(route(s), {enabled: false, cap: 'x', minimumIfActive: 'x', priority: 'x', marginPercent: ''});

        expect(read(s.draft).map((problem) => problem.key)).toEqual(['noEnabledRoute']);
    });
});

describe('localProblems: what only the Rebalancer asks', () => {
    const rebalancer = () => scenario(REBALANCER_PLANNER_PROFILE, 'invest_only');

    it('control: its draft is sendable', () => {
        expect(read(rebalancer().draft)).toEqual([]);
    });

    it('with no money, «Invest only» is a problem of the Strategy step, which offers the Cash step too', () => {
        const s = rebalancer();
        s.draft.removeCash(s.cashKey);

        expect(localProblems(s.draft).map(({step, key, otherSteps}) => ({step, key, otherSteps}))).toEqual([{step: 'strategy', key: 'noLiquidityInvestOnly', otherSteps: ['liquidity']}]);
    });

    it('with no money, «Invest and sell» is no problem: it can sell to buy', () => {
        const s = rebalancer();
        s.draft.removeCash(s.cashKey);
        s.draft.data.policy = 'invest_and_sell';

        expect(read(s.draft)).toEqual([]);
    });

    it('with no strategy the request is not sent, but the preview is built', () => {
        const s = rebalancer();
        s.draft.data.policy = '';

        expect(read(s.draft)).toEqual(one('strategy', 'policyMissing')());
        expect(buildRequest(s.draft, NOW).ok).toBe(false);
        expect(keys(buildRequest(s.draft, NOW, {operation: 'preview'}))).toEqual([]);
    });

    it('on a route that only sells, the sale limit is read and the purchase cap and minimum are not', () => {
        const s = rebalancer();
        s.draft.data.policy = 'invest_and_sell';
        s.draft.data.positions.push({key: 'position:1', assetKey: s.assetKey, brokerKey: s.brokerKey, sourceBrokerId: 1, brokerName: BROKER, quantity: '10'} as never);
        s.draft.setSale(s.assetKey, s.brokerKey, {enabled: true, maximum: 'x'});
        Object.assign(route(s), {enabled: false, cap: 'x', minimumIfActive: 'x'});

        expect(read(s.draft).filter((problem) => problem.step === 'routing')).toEqual(one('routing', 'saleLimitInvalid', ROUTE)());
    });

    it.each(['fixedFee', 'ratePercent', 'floor', 'cap'] as const)('a sale fee of its own is read too: %s that is no number', (field) => {
        const s = rebalancer();
        mode(s).sale = {fixedFee: '1', ratePercent: '0', floor: '0', cap: '', [field]: 'x'};

        expect(read(s.draft)).toEqual(fee('sale')());
    });
});
