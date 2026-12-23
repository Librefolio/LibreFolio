// @vitest-environment jsdom
/**
 * The Cash step with no money (PN §9.8 of project 67; Vitest + jsdom).
 *
 * Subject. A Rebalancer plan may only sell to buy, so having no cash row and no contribution is not a problem of the Cash
 * step: the step says it in an information line and lets the user go on. The PAC always invests money and shows no such line.
 */
import {flushSync} from 'svelte';
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: () => vi.fn(async () => undefined)}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));

import {cleanup, render, screen, setupI18n} from '$test/component';
import ProfileHarness from '../../__tests__/ProfileHarness.svelte';
import {PlannerDraft} from '../draft.svelte';
import {PAC_PLANNER_PROFILE, REBALANCER_PLANNER_PROFILE, type PlannerProfile} from '../profile';
import LiquidityStep from './LiquidityStep.svelte';

beforeAll(async () => {
    await setupI18n();
});

afterEach(cleanup);

function mount(profile: PlannerProfile): PlannerDraft {
    const draft = new PlannerDraft('EUR', profile === PAC_PLANNER_PROFILE ? 'proportional' : 'invest_only', profile);
    render(ProfileHarness, {props: {profile, child: LiquidityStep, childProps: {draft, accountGeneration: 0}}});
    flushSync();
    return draft;
}

describe('LiquidityStep with no money', () => {
    it('the Rebalancer says the plan can only sell to buy, until a contribution or a cash row is there', () => {
        const draft = mount(REBALANCER_PLANNER_PROFILE);
        const line = () => screen.queryByTestId('rebalancer-planner-liquidity-no-money');

        expect(line()).toBeTruthy();
        draft.addContribution('EUR', 'Salary probe');
        flushSync();
        expect(line()).toBeNull();
    });

    it('the PAC shows no such line', () => {
        mount(PAC_PLANNER_PROFILE);

        expect(screen.queryByTestId('pac-planner-liquidity-no-money')).toBeNull();
        expect(screen.getByTestId('pac-planner-liquidity-empty')).toBeTruthy();
    });
});
