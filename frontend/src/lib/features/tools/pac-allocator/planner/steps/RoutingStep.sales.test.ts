// @vitest-environment jsdom
/**
 * RoutingStep in the Rebalancer: the sale routes (F3b of project 67; Vitest + jsdom).
 *
 * Subject. A route card of the Rebalancer has two switches, «Buy» and «Sell» (PN, pnf-D1): «Sell» only where the scenario
 * has a position to sell, on by default (pnf-D4). Its sale limits, minimum and maximum, travel only if the plan sells. Both
 * strategies show them, with a line under «Invest only» saying «Sell» counts with «Invest and sell». The PAC's card stays
 * one switch.
 *
 * Scenario. Two Assets and two Brokers typed in the draft; the only position is Alpha at the first Broker. Driven through
 * test ids; nothing talks to a server and nothing reads translated text.
 */
import {flushSync} from 'svelte';
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: () => vi.fn(async () => undefined)}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));

import {cleanup, fireEvent, render, screen, setupI18n, within} from '$test/component';
import {hasTint, mutedOnTint} from '$test/mutedOnTint';
import ProfileHarness from '../../__tests__/ProfileHarness.svelte';
import {PlannerDraft, type DraftAsset, type DraftPosition} from '../draft.svelte';
import {PAC_PLANNER_PROFILE, REBALANCER_PLANNER_PROFILE, type PlannerProfile} from '../profile';
import RoutingStep from './RoutingStep.svelte';

beforeAll(async () => {
    await setupI18n();
});

afterEach(cleanup);

function asset(key: string, name: string): DraftAsset {
    return {
        key,
        origin: 'manual',
        sourceAssetId: null,
        name,
        ticker: '',
        assetClass: 'etf',
        iconUrl: null,
        active: true,
        price: {amount: '10', currency: 'EUR', quoteBaseQuantity: '1', referenceDate: '2026-12-22'},
        priceManual: false,
        copiedPrice: null,
        priceStamp: null,
        priceSource: null,
        exposures: [],
        copiedExposures: null,
        exposureStamp: null,
        enteredAt: '2026-12-22T10:00:00.000Z',
    };
}

function position(assetKey: string, brokerKey: string, quantity: string): DraftPosition {
    return {
        key: `holding:${assetKey}:${brokerKey}`,
        assetKey,
        brokerKey,
        sourceBrokerId: 1,
        brokerName: 'Broker',
        brokerIconUrl: null,
        custody: quantity,
        ownershipShare: '1',
        accessRole: 'OWNER',
        quantity,
        copiedQuantity: quantity,
        copiedCostBasis: null,
        typedCostBasis: null,
        costBasisStamp: null,
        stamp: {copyId: 'copy:1', provenanceId: 'p'},
        enteredAt: '2026-12-22T10:00:00.000Z',
    };
}

function scenario(profile: PlannerProfile, policy: string) {
    const draft = new PlannerDraft('EUR', policy, profile);
    draft.addAsset(asset('asset:1', 'Alpha'));
    draft.addAsset(asset('asset:2', 'Beta'));
    const first = draft.addManualBroker('First').key;
    const second = draft.addManualBroker('Second').key;
    draft.data.positions.push(position('asset:1', first, '3'), position('asset:2', second, '0'));
    render(ProfileHarness, {props: {profile, child: RoutingStep, childProps: {draft}}});
    flushSync();
    const card = (assetKey: string, brokerKey: string) => screen.getAllByTestId(`${profile.testIdPrefix}-route`).find((item) => item.getAttribute('data-asset-key') === assetKey && item.getAttribute('data-broker-key') === brokerKey) as HTMLElement;
    return {draft, first, second, card};
}

const R = 'rebalancer-planner';

describe('RoutingStep: the sale routes of the Rebalancer', () => {
    it('«Sell» is there only where there is something to sell, on by default', () => {
        const {card, first, second} = scenario(REBALANCER_PLANNER_PROFILE, 'invest_and_sell');

        expect(within(card('asset:1', first)).getByTestId(`${R}-route-sell`).getAttribute('aria-checked')).toBe('true');
        expect(card('asset:1', first).getAttribute('data-sell')).toBe('true');
        expect(within(card('asset:1', second)).queryByTestId(`${R}-route-sell`)).toBeNull();
        // A position with nothing planned has nothing to sell.
        expect(within(card('asset:2', second)).queryByTestId(`${R}-route-sell`)).toBeNull();
        expect(within(card('asset:2', second)).getByTestId(`${R}-route-enabled`).getAttribute('aria-checked')).toBe('true');
    });

    it('the switches write the draft apart; the sale limits show while «Sell» is on', async () => {
        const {draft, card, first} = scenario(REBALANCER_PLANNER_PROFILE, 'invest_and_sell');
        const alpha = () => card('asset:1', first);

        await fireEvent.input(within(alpha()).getByTestId(`${R}-route-minimum-sale`), {target: {value: '1'}});
        await fireEvent.input(within(alpha()).getByTestId(`${R}-route-maximum-sale`), {target: {value: '2'}});
        expect(draft.sale('asset:1', first)).toEqual({enabled: true, minimum: '1', maximum: '2'});

        // Buying off: the sale stays, and so do its limits.
        await fireEvent.click(within(alpha()).getByTestId(`${R}-route-enabled`));
        flushSync();
        expect(within(alpha()).queryByTestId(`${R}-route-minimum-if-active`)).toBeNull();
        expect(within(alpha()).getByTestId(`${R}-route-maximum-sale`)).toBeTruthy();

        await fireEvent.click(within(alpha()).getByTestId(`${R}-route-sell`));
        flushSync();
        expect(draft.sale('asset:1', first).enabled).toBe(false);
        expect(draft.sellsOn('asset:1', first)).toBe(false);
        expect(within(alpha()).queryByTestId(`${R}-route-fields`)).toBeNull();
    });

    it('«Invest only» shows them too, with the line saying when «Sell» counts', () => {
        const {draft, first} = scenario(REBALANCER_PLANNER_PROFILE, 'invest_only');

        expect(screen.getByTestId(`${R}-routing-sell-note`)).toBeTruthy();
        expect(draft.sellsOn('asset:1', first)).toBe(false);
    });

    it('«Invest and sell» needs no line', () => {
        scenario(REBALANCER_PLANNER_PROFILE, 'invest_and_sell');

        expect(screen.queryByTestId(`${R}-routing-sell-note`)).toBeNull();
    });

    it('the type of the Asset is in the secondary text while its card is on, in the muted one while it is off', async () => {
        // A route with no position: nothing to sell keeps its card on.
        const {card, second} = scenario(PAC_PLANNER_PROFILE, 'proportional');
        const on = card('asset:1', second);
        expect(hasTint(on), 'premise: an allowed route is tinted').toBe(true);
        expect(mutedOnTint(on)).toEqual([]);

        await fireEvent.click(within(on).getByTestId('pac-planner-route-enabled'));
        flushSync();
        expect(card('asset:1', second).getAttribute('data-enabled'), 'premise: the route is excluded').toBe('false');
        expect(card('asset:1', second).querySelector('.text-lf-muted')).not.toBeNull();
    });

    it('the PAC card stays one switch', () => {
        const {card, first} = scenario(PAC_PLANNER_PROFILE, 'proportional');

        expect(within(card('asset:1', first)).queryByTestId('pac-planner-route-sell')).toBeNull();
        expect(card('asset:1', first).hasAttribute('data-sell')).toBe(false);
        expect(screen.queryByTestId('pac-planner-routing-sell-note')).toBeNull();
        expect(within(card('asset:1', first)).getByTestId('pac-planner-route-enabled').getAttribute('role')).toBe('switch');
    });

    it('with no mode for the price currency, «Sell» asks for one only when the plan sells', () => {
        for (const [policy, asked] of [
            ['invest_only', false],
            ['invest_and_sell', true],
        ] as const) {
            const {draft, card, first} = scenario(REBALANCER_PLANNER_PROFILE, policy);
            draft.asset('asset:1')!.price!.currency = 'USD';
            draft.data.routes[`asset:1|${first}`].enabled = false;
            flushSync();

            expect(within(card('asset:1', first)).queryByTestId(`${R}-route-exclude`) !== null).toBe(asked);
            expect(within(card('asset:1', first)).queryByTestId(`${R}-route-fields`)).toBeNull();
            cleanup();
        }
    });
});

describe('RoutingStep: «Allow all» and «Exclude all» act on both sides (PN, pnf-a)', () => {
    const bulk = (brokerKey: string) => screen.getAllByTestId(`${R}-routing-broker`).find((item) => item.getAttribute('data-broker-key') === brokerKey) as HTMLElement;
    const button = (brokerKey: string, side: 'all' | 'none') => within(bulk(brokerKey)).getByTestId(`${R}-routing-${side}`);
    const allowed = (brokerKey: string) => within(bulk(brokerKey)).getByTestId(`${R}-routing-count`).getAttribute('data-allowed');

    it('«Exclude all» stops buying and selling on that Broker; «Allow all» brings both back, a sale only where there is a position', async () => {
        const {draft, first, second} = scenario(REBALANCER_PLANNER_PROFILE, 'invest_and_sell');

        await fireEvent.click(button(first, 'none'));
        flushSync();
        expect([draft.data.routes[`asset:1|${first}`].enabled, draft.sellsOn('asset:1', first), draft.data.routes[`asset:2|${first}`].enabled]).toEqual([false, false, false]);
        expect(allowed(first)).toBe('0');
        expect(button(first, 'none')).toBeDisabled();
        // The other Broker is untouched.
        expect(draft.data.routes[`asset:1|${second}`].enabled).toBe(true);

        await fireEvent.click(button(first, 'all'));
        flushSync();
        expect([draft.data.routes[`asset:1|${first}`].enabled, draft.sellsOn('asset:1', first), draft.data.routes[`asset:2|${first}`].enabled]).toEqual([true, true, true]);
        expect(allowed(first)).toBe('2');
        // Nothing to sell there: no choice is written for it.
        expect(draft.data.sales[`asset:2|${first}`]).toBeUndefined();
    });

    it('«Allow all» stays on while a route sells without buying: pressing it turns the buy on (PN §9.9)', async () => {
        const {draft, first} = scenario(REBALANCER_PLANNER_PROFILE, 'invest_and_sell');
        draft.data.routes[`asset:1|${first}`].enabled = false;
        flushSync();
        expect(allowed(first)).toBe('2');
        expect(button(first, 'all')).not.toBeDisabled();

        await fireEvent.click(button(first, 'all'));
        flushSync();
        expect(draft.data.routes[`asset:1|${first}`].enabled).toBe(true);
        expect(button(first, 'all')).toBeDisabled();
    });

    it('«Invest only»: «Exclude all» stays on while a «Sell» switch is on, though no route counts as allowed', async () => {
        const {draft, first} = scenario(REBALANCER_PLANNER_PROFILE, 'invest_only');
        draft.data.routes[`asset:1|${first}`].enabled = false;
        draft.data.routes[`asset:2|${first}`].enabled = false;
        flushSync();
        expect(allowed(first)).toBe('0');
        expect(button(first, 'none')).not.toBeDisabled();

        await fireEvent.click(button(first, 'none'));
        flushSync();
        expect(draft.sellChosen('asset:1', first)).toBe(false);
        expect(button(first, 'none')).toBeDisabled();
    });

    it('a route the plan only sells on counts as allowed, so «Exclude all» is still there for it', async () => {
        const {draft, first} = scenario(REBALANCER_PLANNER_PROFILE, 'invest_and_sell');
        draft.data.routes[`asset:1|${first}`].enabled = false;
        draft.data.routes[`asset:2|${first}`].enabled = false;
        flushSync();
        expect(allowed(first)).toBe('1');
        expect(button(first, 'none')).not.toBeDisabled();

        await fireEvent.click(button(first, 'none'));
        flushSync();
        expect(draft.sellChosen('asset:1', first)).toBe(false);
        expect(allowed(first)).toBe('0');
    });
});
