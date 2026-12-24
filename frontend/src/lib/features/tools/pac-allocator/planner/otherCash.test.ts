/**
 * «All the cash» (release 1.5, PN-CASSA-G): one target entry for the cash with no target of its own. The page sends it,
 * sums its limits as the backend reads them (the cash entries at 0 % are inside it), names it and shows its result row.
 */
import {get} from 'svelte/store';
import {beforeAll, describe, expect, it} from 'vitest';
import {setupI18n} from '$test/component';
import {t} from '$lib/i18n';
import {OTHER_CASH_KEY, PlannerDraft, type DraftAsset} from './draft.svelte';
import {OTHER_CASH_UNREACHABLE_KEY, presentIssues} from './issues';
import {formatLimitSum, limitSum} from './limitSums';
import {hasOwnCashTarget, isInsideOtherCash} from './otherCash';
import {PAC_PLANNER_PROFILE, REBALANCER_PLANNER_PROFILE} from './profile';
import {limitProblems, previewLimitProblems, type PreviewLimitProblem} from './request';
import {cashTargetEntries} from './request.rebalancer';
import {allocationRows, limitedEntries} from './result/model';
import type {PlannerExactMoney, PlannerIssue, PlannerOtherCashRow, PlannerResolvedRequest} from './types';

beforeAll(async () => {
    await setupI18n();
});

const EUR_KEY = 'tools.portfolioRebalancer.planner.targets.otherCash';
const REST_KEY = 'tools.portfolioRebalancer.planner.targets.otherCashRest';

/** A Broker buying in EUR with its cash entry at 0 %, a manual account in CHF, one Asset, and «All the cash». */
function scenario() {
    const draft = new PlannerDraft('EUR', 'proportional', REBALANCER_PLANNER_PROFILE);
    const broker = draft.addManualBroker('Broker probe');
    draft.addManualAccount({name: 'Bank probe', currency: 'CHF', available: '100', selected: '50'});
    draft.addAsset({
        key: 'asset:a',
        origin: 'manual',
        sourceAssetId: null,
        name: 'Alpha',
        ticker: null,
        assetClass: 'etf',
        iconUrl: null,
        active: true,
        price: {amount: '10', currency: 'EUR', quoteBaseQuantity: '1', referenceDate: '2026-11-14'},
        priceManual: false,
        copiedPrice: null,
        priceStamp: null,
        priceSource: null,
        exposures: [],
        copiedExposures: null,
        exposureStamp: null,
        enteredAt: '2026-11-14T10:00:00Z',
    } as unknown as DraftAsset);
    const cash = draft.addCashEntry(broker.key, 'EUR').key;
    draft.addOtherCash();
    return {draft, brokerKey: broker.key, cash};
}

const money = (value: string) => ({value: {kind: 'finite_decimal', value}, currency: 'EUR'}) as PlannerExactMoney;

describe('«All the cash» in the draft and the request', () => {
    it('is a target row with its own total, sent once and last', () => {
        const {draft, brokerKey, cash} = scenario();
        draft.data.targets['asset:a'] = '90';
        draft.data.targets[OTHER_CASH_KEY] = '10';

        expect(draft.targetRows.map((row) => [row.kind, row.key])).toEqual([
            ['asset', 'asset:a'],
            ['cash', cash],
            ['other_cash', OTHER_CASH_KEY],
        ]);
        expect(draft.targetTotal).toBe('100');
        expect(cashTargetEntries(draft)).toEqual([
            {kind: 'cash', broker_id: brokerKey, currency: 'EUR', weight: '0'},
            {kind: 'other_cash', weight: '0.1'},
        ]);
    });

    it('leaves with its target and its limits', () => {
        const {draft} = scenario();
        draft.data.targets[OTHER_CASH_KEY] = '10';
        draft.setLimit(OTHER_CASH_KEY, 'minimum', '5');

        draft.removeCashEntry(OTHER_CASH_KEY);

        expect(draft.data.otherCash).toBe(false);
        expect(draft.data.targets[OTHER_CASH_KEY]).toBeUndefined();
        expect(draft.data.limits[OTHER_CASH_KEY]).toBeUndefined();
        expect(cashTargetEntries(draft).map((entry) => entry.kind)).toEqual(['cash']);
    });

    it('stays when the cash entries go with their Broker', () => {
        const {draft, brokerKey} = scenario();
        draft.data.targets[OTHER_CASH_KEY] = '10';

        draft.removeBroker(brokerKey);

        expect(draft.data.cashEntries).toEqual([]);
        expect([draft.data.otherCash, draft.data.targets[OTHER_CASH_KEY]]).toEqual([true, '10']);
    });

    it('holds the cash entries at 0 %, and is what is left of it once another has a target', () => {
        const {draft, cash} = scenario();
        const row = () => draft.targetRows.find((candidate) => candidate.key === cash)!;
        expect(isInsideOtherCash(draft, row())).toBe(true);
        expect(hasOwnCashTarget(draft)).toBe(false);

        draft.data.targets[cash] = '5';
        expect(isInsideOtherCash(draft, row())).toBe(false);
        expect(hasOwnCashTarget(draft)).toBe(true);
    });
});

describe('the limits with «All the cash»', () => {
    it('of the minimums inside it and its own, only the larger counts', () => {
        const {draft, cash} = scenario();
        draft.setLimit('asset:a', 'minimum', '50%');
        draft.setLimit(cash, 'minimum', '20%');
        draft.setLimit(OTHER_CASH_KEY, 'minimum', '40%');
        // 50 + max(40, 20) = 90: adding the three would wrongly say 110.
        expect(limitProblems(draft)).toEqual([]);

        draft.setLimit(cash, 'minimum', '60%');
        // 50 + max(40, 60) = 110: the line names the cash entry that weighs, not «All the cash».
        expect(limitProblems(draft)).toEqual([expect.objectContaining({key: 'limitShareMinimumsAboveHundred', values: {assets: 'Alpha, Broker probe · EUR'}})]);
    });

    it('the summary row sums them the same way, and its maximum stands for theirs', () => {
        const {draft, cash} = scenario();
        const total = money('1000');
        const sum = (side: 'minimum' | 'maximum') => {
            const found = limitSum(draft, side, total);
            return found.kind === 'sum' ? formatLimitSum(found.value, 'EUR') : found.kind;
        };
        const expected = (amount: string) => formatLimitSum({numerator: BigInt(amount), denominator: 1n}, 'EUR');
        draft.setLimit(cash, 'minimum', '300');
        expect(sum('minimum')).toBe(expected('300'));
        draft.setLimit(OTHER_CASH_KEY, 'minimum', '200');
        expect(sum('minimum')).toBe(expected('300'));
        draft.setLimit(cash, 'minimum', '100');
        expect(sum('minimum')).toBe(expected('200'));

        draft.setLimit(cash, 'maximum', '150');
        expect(sum('maximum')).toBe(expected('150'));
        draft.setLimit(OTHER_CASH_KEY, 'maximum', '500');
        expect(sum('maximum')).toBe(expected('500'));
    });

    it('a problem the preview says on it lands on its row, with its name', () => {
        const {draft} = scenario();
        const problem = {code: 'allocation.bound_min_above_max', path: {kind: 'field', section: 'targets', entity_kind: 'other_cash', entity_id: 'other_cash', field: 'minimum'}, params: []} as unknown as PreviewLimitProblem;
        expect(previewLimitProblems(draft, [problem])).toEqual([expect.objectContaining({assetKey: OTHER_CASH_KEY, entity: get(t)(EUR_KEY)})]);
    });
});

describe('«All the cash» said by the page', () => {
    it('a weight no cash can take has its own sentence, naming the entry as it is named now', () => {
        const {draft, cash} = scenario();
        draft.data.targets[cash] = '5';
        const issue = {code: 'pac_allocator.cash_weight_unreachable', severity: 'error', kind: 'blocking', path: {kind: 'field', section: 'targets', entity_kind: 'other_cash', entity_id: 'other_cash', field: 'weight'}, params: []} as unknown as PlannerIssue;

        expect(presentIssues([issue], draft)).toEqual([expect.objectContaining({messageKey: OTHER_CASH_UNREACHABLE_KEY, entity: get(t)(REST_KEY), step: 'targets'})]);
    });

    it('the banner of a plan with no solution lists its limits, and whether it is the rest', () => {
        const request = {
            target_weights: [
                {kind: 'cash', broker_id: 'broker:1', currency: 'EUR', weight: '0.05'},
                {kind: 'other_cash', weight: '0', minimum: {kind: 'share', share: '0.1'}},
            ],
        } as unknown as PlannerResolvedRequest;

        expect(limitedEntries(request)).toEqual([expect.objectContaining({kind: 'other_cash', rest: true})]);
    });
});

describe('the result row of «All the cash»', () => {
    const solution = {
        asset_rows: [{asset_id: 'asset:a'}],
        cash_rows: [],
        uninvested_row: {untargeted_cash: {}, costs: {}},
    } as unknown as Parameters<typeof allocationRows>[0];
    const kinds = (row: PlannerOtherCashRow | null) => allocationRows({...solution, other_cash_row: row}).map((entry) => entry.kind);

    it('with a target it takes the place of the cash with no target: the same money, shown once', () => {
        expect(kinds({target_weight: {kind: 'finite_decimal', value: '0.1'}} as unknown as PlannerOtherCashRow)).toEqual(['asset', 'other_cash', 'costs']);
    });

    it('with limits alone it stands beside it, and without the entry there is no row', () => {
        expect(kinds({final_value: money('10')} as unknown as PlannerOtherCashRow)).toEqual(['asset', 'other_cash', 'untargeted_cash', 'costs']);
        expect(kinds(null)).toEqual(['asset', 'untargeted_cash', 'costs']);
    });

    it('the PAC profile keeps the same draft rows', () => {
        const draft = new PlannerDraft('EUR', 'proportional', PAC_PLANNER_PROFILE);
        draft.addOtherCash();
        expect(draft.targetRows.map((row) => row.kind)).toEqual(['other_cash']);
    });
});
