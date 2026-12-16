/**
 * The report's coupon calendar is asked by the main report and by nothing else (plan PF, PF-C6): the section is cheap, but it
 * is the page's own, so the contribution and the candles questions (other cache entries) must not carry it.
 */
import {describe, expect, it} from 'vitest';
import {contributionCall, lightSummaryCall, mainReportCall, pnlCandlesCall, type PortfolioScope} from './portfolioDataScope';

const scope: PortfolioScope = {brokerIds: [3, 1], start: '2026-01-01', end: '2026-10-28', currency: 'EUR', fullShare: false};

describe('the coupon calendar in the three questions of one scope', () => {
    it('the main report asks it', () => {
        expect(mainReportCall(scope, {wantsBrokerPnlHistory: false}).options?.includeCouponCalendar).toBe(true);
        expect(mainReportCall(scope, {wantsBrokerPnlHistory: true}).options?.includeCouponCalendar).toBe(true);
    });

    it('the main report asks it on a whole broker’s page too', () => {
        expect(mainReportCall({...scope, fullShare: true}, {wantsBrokerPnlHistory: false}).options).toMatchObject({includeCouponCalendar: true, fullShare: true});
    });

    it('the contribution does not ask it', () => {
        expect(contributionCall(scope).options?.includeCouponCalendar).toBeFalsy();
        expect(contributionCall(scope, 'asset').options?.includeCouponCalendar).toBeFalsy();
    });

    it('the candles do not ask it', () => {
        expect(pnlCandlesCall(scope).options?.includeCouponCalendar).toBeFalsy();
    });

    it('the light summary does not ask it', () => {
        expect(lightSummaryCall(scope).options?.includeCouponCalendar).toBeFalsy();
    });
});
