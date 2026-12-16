/**
 * The portfolio data controller carries the report's `coupon_calendar` section into its state (plan PF, PF-C6): the Overview
 * tab reads `snapshot.couponCalendar`. Same fake requests and clock as `portfolioData.test.ts`.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {get} from 'svelte/store';
import type {PortfolioReport} from '$lib/stores/portfolio/portfolioStore.svelte';
import {invented} from '$lib/features/coupon-calendar/portfolioCoupons.fixture';
import {createPortfolioData, type PortfolioDataDeps, type PortfolioDataInputs} from './portfolioData';
import type {PortfolioScope, ReportCall} from './portfolioDataScope';

const scope: PortfolioScope = {brokerIds: [1, 2], start: '2026-01-01', end: '2026-10-28', currency: 'EUR', fullShare: false};

function report(fields: Record<string, unknown> = {}): PortfolioReport {
    return {summary: {net_worth: 1}, history: [{date: '2026-01-02'}], range: {start: '2026-01-02', end: '2026-10-28'}, ...fields} as unknown as PortfolioReport;
}

function setup(answer: PortfolioReport) {
    const calls: ReportCall[] = [];
    const deps: PortfolioDataDeps = {
        fetchReport: (call) => {
            calls.push(call);
            return Promise.resolve(answer);
        },
        peekReport: () => null,
        session: {generation: () => 1, isCurrent: (generation) => generation === 1},
        fetchPrices: () => Promise.resolve([]),
        startPolling: (options) => {
            options.onstatechange?.('stopped');
            return {state: 'stopped', pollNow: () => undefined, stop: () => undefined};
        },
        today: () => '2026-10-28',
    };
    const inputs: PortfolioDataInputs = {
        scope: () => scope,
        canAsk: () => true,
        brokersKnown: () => true,
        alive: () => true,
        wantsBrokerPnlHistory: () => true,
        onFirstDay: () => undefined,
        onRefreshFailed: () => undefined,
        livePrices: () => false,
        grouping: () => 'broker',
    };
    return {data: createPortfolioData(inputs, deps), calls};
}

beforeEach(() => {
    vi.useFakeTimers();
});
afterEach(() => {
    vi.useRealTimers();
});

describe('the coupon calendar in the state', () => {
    it('is the report’s section', async () => {
        const calendar = invented();
        const {data, calls} = setup(report({coupon_calendar: calendar}));
        await data.loadAll();
        expect(calls[0].options?.includeCouponCalendar, 'the main question asks for it').toBe(true);
        expect(get(data).couponCalendar).toEqual(calendar);
    });

    it('is null when the report has none', async () => {
        const {data} = setup(report());
        await data.loadAll();
        expect(get(data).couponCalendar).toBeNull();
    });

    it('is null when the report says null', async () => {
        const {data} = setup(report({coupon_calendar: null}));
        await data.loadAll();
        expect(get(data).couponCalendar).toBeNull();
    });
});
