/**
 * couponHeader — the header of the holder's coupon calendar as numbers (plan PF, GR-7b, GR-D21): which coupon is the next
 * one when every bond has its own, with the amount it can say, and the pieces of the bar «period and next 12 months», read
 * from the route and never summed. Pure; invented figures.
 */
import {describe, expect, it} from 'vitest';
import {invented, TODAY} from './portfolioCoupons.fixture';
import type {MineRow, PortfolioCouponCalendar} from './portfolioCoupons';
import {headerBar, nextPayment} from './couponHeader';

/** A row of the table, the next one of its bond unless the case says otherwise. */
function row(bondName: string, payDate: string, extra: Partial<MineRow> = {}): MineRow {
    return {
        id: `${bondName}:${payDate}`,
        assetId: bondName.charCodeAt(0),
        bondName,
        currency: 'EUR',
        payDate,
        monthKey: payDate.slice(0, 7),
        daysFromReference: 0,
        parts: [],
        per100Known: true,
        nominal: '1000.00',
        loyaltyNominal: null,
        expected: '20.00',
        collected: null,
        collectedNet: null,
        state: 'expected',
        isNext: true,
        ...extra,
    };
}

describe('nextPayment', () => {
    it('takes the earliest day among the bonds’ own next ones, whatever the order of the rows', () => {
        const rows = [row('Alpha', '2027-02-28'), row('Beta', '2026-12-20'), row('Gamma', '2027-01-05')];
        for (const given of [rows, [...rows].reverse(), [rows[1], rows[2], rows[0]]]) {
            expect(nextPayment(given, TODAY)).toMatchObject({row: {bondName: 'Beta', payDate: '2026-12-20'}, others: 0});
        }
    });

    it('looks only at the rows that are the next of their bond', () => {
        const rows = [row('Alpha', '2026-06-28', {isNext: false}), row('Beta', '2026-12-20')];
        expect(nextPayment(rows, TODAY)?.row.payDate).toBe('2026-12-20');
        expect(nextPayment([row('Alpha', '2026-06-28', {isNext: false})], TODAY)).toBeNull();
        expect(nextPayment([], TODAY)).toBeNull();
    });

    it('names the first bond by name when two pay on the same day, and counts the other', () => {
        const later = row('Aaa', '2027-03-01');
        for (const given of [
            [row('Beta', '2026-12-20', {expected: '16.00'}), later, row('Alpha', '2026-12-20', {expected: '31.50'})],
            [row('Alpha', '2026-12-20', {expected: '31.50'}), row('Beta', '2026-12-20', {expected: '16.00'}), later],
        ]) {
            // Its own amount: no sum of the day
            expect(nextPayment(given, TODAY)).toMatchObject({row: {bondName: 'Alpha'}, others: 1, amount: '31.50', unknown: null});
        }
    });

    it('counts two others when three pay on the same day', () => {
        const rows = [row('Gamma', '2026-12-20'), row('Alpha', '2026-12-20'), row('Beta', '2026-12-20')];
        expect(nextPayment(rows, TODAY)).toMatchObject({row: {bondName: 'Alpha'}, others: 2});
    });

    it('says the expected amount, also when some of it is already collected', () => {
        expect(nextPayment([row('Alpha', '2026-12-20', {expected: '20.00', collected: '19.00'})], TODAY)).toMatchObject({amount: '20.00', unknown: null});
    });

    it('says what was collected when nothing was expected', () => {
        expect(nextPayment([row('Alpha', '2026-11-20', {expected: null, collected: '19.00', state: 'collected'})], TODAY)).toMatchObject({amount: '19.00', unknown: null});
    });

    it('with no amount at all, is to be fixed from today on and not known before today', () => {
        const unknownOn = (day: string) => nextPayment([row('Alpha', day, {expected: null})], TODAY);
        expect(unknownOn('2026-12-20')).toMatchObject({amount: null, unknown: 'toBeFixed'});
        expect(unknownOn(TODAY), 'a payment of today is still to come').toMatchObject({amount: null, unknown: 'toBeFixed'});
        expect(unknownOn('2026-12-14')).toMatchObject({amount: null, unknown: 'notKnown'});
    });
});

describe('headerBar', () => {
    function calendar(gross: string, next: PortfolioCouponCalendar['next_12_months']): PortfolioCouponCalendar {
        return {...invented(), period_collected: {gross, net: gross}, next_12_months: next};
    }

    it('reads the route’s figures, and what of the expected is already collected as a share', () => {
        expect(headerBar(calendar('297.00', {expected: '120.00', collected: '30.00', unknown: 1}))).toEqual({collected: 297, expected: 120, already: 0.25, unknown: 1});
        expect(headerBar(calendar('297.00', {expected: '120.00', collected: '0.00', unknown: 0}))).toEqual({collected: 297, expected: 120, already: 0, unknown: 0});
    });

    it('never fills more than the expected piece', () => {
        expect(headerBar(calendar('297.00', {expected: '120.00', collected: '150.00', unknown: 0}))?.already).toBe(1);
    });

    it('has no share of nothing', () => {
        expect(headerBar(calendar('297.00', {expected: '0.00', collected: '0.00', unknown: 2}))).toEqual({collected: 297, expected: 0, already: 0, unknown: 2});
        expect(headerBar(calendar('297.00', {expected: '0.00', collected: '10.00', unknown: 0}))?.already).toBe(0);
    });

    it('is there as soon as one figure is above zero, and is not when all are zero', () => {
        expect(headerBar(calendar('0.00', {expected: '0.00', collected: '0.00', unknown: 1})), 'a coupon to be fixed is enough').toEqual({collected: 0, expected: 0, already: 0, unknown: 1});
        expect(headerBar(calendar('0.00', {expected: '0.00', collected: '0.00', unknown: 0}))).toBeNull();
    });
});
