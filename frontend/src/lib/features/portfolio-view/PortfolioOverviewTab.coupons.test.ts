// @vitest-environment jsdom
/**
 * PortfolioOverviewTab — the «Calendario delle cedole» card at the bottom of the tab (plan PF, PF-C6).
 *
 * The tab mounts the card when the report's `coupon_calendar` section holds a bond (or a bond without a calendar) and mounts
 * nothing otherwise: a report without the section is still valid (PF-D19). The card has its own specs, so here it is a
 * recorder that draws a marker and notes the props it was given; the other sections are no-op components, as in
 * `PortfolioOverviewTab.test.ts`.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {cleanup, render, screen, setupI18n} from '$test/component';
import {invented} from '$lib/features/coupon-calendar/portfolioCoupons.fixture';

const mocks = vi.hoisted(() => ({
    noop: () => {},
    card: vi.fn(),
    // A Svelte 5 component is a function of an anchor node and its props
    cardComponent: (anchor: Node, props: unknown) => {
        mocks.card(props);
        const marker = document.createElement('div');
        marker.setAttribute('data-testid', 'portfolio-coupons');
        (anchor as ChildNode).before(marker);
    },
}));
vi.mock('$lib/features/dashboard/KpiSection.svelte', () => ({default: mocks.noop}));
vi.mock('$lib/features/dashboard/GrowthChart.svelte', () => ({default: mocks.noop}));
vi.mock('$lib/features/dashboard/AllocationPanel.svelte', () => ({default: mocks.noop}));
vi.mock('$lib/features/coupon-calendar/PortfolioCouponsCard.svelte', () => ({default: mocks.cardComponent}));

import PortfolioOverviewTab from './PortfolioOverviewTab.svelte';
import type {PortfolioDataState} from './portfolioData';

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => {
    cleanup();
    mocks.card.mockClear();
});

function snapshot(couponCalendar: PortfolioDataState['couponCalendar']): PortfolioDataState {
    return {
        summary: {cash_balances: []} as unknown as PortfolioDataState['summary'],
        history: [],
        range: null,
        mwrrLine: [],
        brokerPnlHistory: [],
        incomeHistory: undefined,
        costHistory: undefined,
        depositHistory: undefined,
        acquisitionFunding: undefined,
        couponCalendar,
        allocationHistory: null,
        positionsContribution: null,
        groupedSummary: null,
        pnlCandles: null,
        appliedCurrency: 'EUR',
        appliedBrokerIds: null,
        reportLoading: false,
        reportFailed: false,
        contributionLoading: false,
        contributionRefreshing: false,
        contributionInBackground: false,
        pnlCandlesLoading: false,
        liveState: 'stopped',
    };
}

const testIds = {overviewTab: 'dashboard-overview-tab', cashBalances: 'dashboard-cash-balances', cashBalance: 'dashboard-cash-balance'};
const mount = (state: PortfolioDataState) => render(PortfolioOverviewTab, {props: {snapshot: state, displayCurrency: 'EUR', brokerIds: [1], onRequestPnlCandles: () => {}, testIds}});

describe('PortfolioOverviewTab — the coupons card', () => {
    it('is mounted when the section holds a bond, with the section', () => {
        const calendar = invented();
        mount(snapshot(calendar));
        expect(screen.getByTestId('portfolio-coupons')).toBeInTheDocument();
        expect(mocks.card).toHaveBeenCalledWith(expect.objectContaining({calendar}));
    });

    it('is mounted inside the tab, after the cash balances (at the bottom)', () => {
        mount(snapshot(invented()));
        const tab = screen.getByTestId('dashboard-overview-tab');
        const card = screen.getByTestId('portfolio-coupons');
        expect(tab).toContainElement(card);
        expect(screen.getByTestId('dashboard-cash-balances').compareDocumentPosition(card) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    });

    it('is mounted when only a bond without a calendar is in the section', () => {
        mount(snapshot({...invented(), bonds: [], without_calendar: [{asset_id: 3, name: 'Gamma Bond', missing: ['coupon_type']}]}));
        expect(screen.getByTestId('portfolio-coupons')).toBeInTheDocument();
    });

    it('is absent when the report has no section (null)', () => {
        mount(snapshot(null));
        expect(screen.queryByTestId('portfolio-coupons')).toBeNull();
    });

    it('is absent when the state has no section at all (undefined)', () => {
        mount(snapshot(undefined));
        expect(screen.queryByTestId('portfolio-coupons')).toBeNull();
    });

    it('is absent when the section holds no bond and no bond without a calendar', () => {
        mount(snapshot({...invented(), bonds: [], without_calendar: []}));
        expect(screen.queryByTestId('portfolio-coupons')).toBeNull();
    });
});
