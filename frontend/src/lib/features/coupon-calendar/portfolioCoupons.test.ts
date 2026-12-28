/**
 * portfolioCoupons — the model of the holder's coupon calendar (plan PF, PF-C6): the rows of the table, the lanes «per
 * obbligazione», the axis, and the one selection (a month ↔ its rows). Pure: invented figures (`portfolioCoupons.fixture.ts`),
 * no ECharts, no DOM, no translation.
 */
import {beforeEach, describe, expect, it} from 'vitest';
import type {TimelineTip} from '$lib/components/charts/timelineLanes';
import {couponRowId} from './couponCalendar';
import {ALPHA, BETA, day, invented} from './portfolioCoupons.fixture';
import {hasCouponCard, mineAxis, mineLanes, mineRows, monthKey, monthOfRows, rowsOfMonth, tickToneOf, type MineLaneTexts, type PortfolioCouponCalendar} from './portfolioCoupons';

const id = (asset: number, payDate: string) => couponRowId(asset, payDate);

describe('hasCouponCard', () => {
    it('is false for no section', () => {
        expect(hasCouponCard(null)).toBe(false);
        expect(hasCouponCard(undefined)).toBe(false);
    });

    it('is false for a section with no bond and no bond without a calendar', () => {
        expect(hasCouponCard({...invented(), bonds: [], without_calendar: []})).toBe(false);
    });

    it('is true when a bond is in the section', () => {
        expect(hasCouponCard(invented())).toBe(true);
    });

    it('is true when only a bond without a calendar is there', () => {
        expect(hasCouponCard({...invented(), bonds: [], without_calendar: [{asset_id: 3, name: 'Gamma Bond', missing: ['coupon_type']}]})).toBe(true);
    });
});

describe('monthKey', () => {
    it('pads the month to two digits', () => {
        expect(monthKey(2026, 3)).toBe('2026-03');
        expect(monthKey(2027, 12)).toBe('2027-12');
    });
});

describe('mineRows', () => {
    let rows: ReturnType<typeof mineRows>;
    beforeEach(() => {
        rows = mineRows(invented());
    });

    it('has one row per held payment day, by date, then by the bond’s name', () => {
        expect(rows.map((row) => row.id)).toEqual([id(ALPHA, '2026-06-28'), id(BETA, '2026-06-28'), id(ALPHA, '2026-11-28'), id(BETA, '2026-11-28'), id(BETA, '2026-12-20'), id(ALPHA, '2026-12-28'), id(ALPHA, '2027-02-28'), id(BETA, '2027-03-31'), id(BETA, '2027-06-30')]);
    });

    it('leaves the days the bond was not held out of the rows', () => {
        expect(rows.map((row) => row.id)).not.toContain(id(BETA, '2026-02-28'));
    });

    it('carries the bond, its currency, the day and its month', () => {
        const row = rows.find((entry) => entry.id === id(BETA, '2026-12-20'))!;
        expect(row).toMatchObject({assetId: BETA, bondName: 'Beta Bond', currency: 'USD', payDate: '2026-12-20', monthKey: '2026-12', daysFromReference: 5});
    });

    it('keeps the parts of a maturity day separate, coupon first, never summed', () => {
        const row = rows.find((entry) => entry.id === id(ALPHA, '2027-02-28'))!;
        expect(row.parts).toEqual([
            {kind: 'coupon', per100: '2.0000'},
            {kind: 'loyalty_bonus', per100: '1.0000'},
        ]);
        expect(row.per100Known).toBe(true);
    });

    it('says the per 100 is not known when a part has no amount', () => {
        const row = rows.find((entry) => entry.id === id(BETA, '2027-03-31'))!;
        expect(row.parts).toEqual([{kind: 'coupon', per100: null}]);
        expect(row.per100Known).toBe(false);
    });

    it('maps the state on the real day, date-only expected included', () => {
        const stateOf = (rowId: string) => rows.find((entry) => entry.id === rowId)!.state;
        expect(stateOf(id(ALPHA, '2026-06-28'))).toBe('collected');
        expect(stateOf(id(ALPHA, '2026-11-28'))).toBe('notRecorded');
        expect(stateOf(id(ALPHA, '2026-12-28'))).toBe('expected');
        expect(stateOf(id(BETA, '2027-03-31'))).toBe('dateOnly');
    });

    it('takes «next» from the route and from nothing else', () => {
        expect(rows.filter((row) => row.isNext).map((row) => row.id)).toEqual([id(BETA, '2026-12-20')]);
    });

    it('gives the route’s amount strings untouched, nothing computed', () => {
        const collected = rows.find((entry) => entry.id === id(ALPHA, '2026-06-28'))!;
        expect(collected).toMatchObject({nominal: '1000.00', expected: '20.00', collected: '20.00', collectedNet: '14.80'});
        const pending = rows.find((entry) => entry.id === id(ALPHA, '2026-11-28'))!;
        expect(pending.collected).toBeNull();
        expect(pending.collectedNet).toBeNull();
        const dateOnly = rows.find((entry) => entry.id === id(BETA, '2027-03-31'))!;
        expect(dateOnly.expected).toBeNull();
    });

    it('has no row for a section with no bond', () => {
        expect(mineRows({...invented(), bonds: []})).toEqual([]);
    });
});

/**
 * The nominal the loyalty bonus is counted on (plan PF-C8): the route's, said only when it is not the day's. The figures are
 * compared as numbers (the route may write the same one with other decimals) and never computed.
 */
describe('mineRows — the nominal of the loyalty bonus', () => {
    const maturity = id(ALPHA, '2027-02-28');

    /** Alpha's maturity day with this nominal, and this one on its bonus part (`undefined`: the field is not there). */
    function maturityRow(dayNominal: string | null, bonusNominal: string | null | undefined) {
        const calendar = invented();
        calendar.bonds = calendar.bonds!.map((bond) => ({
            ...bond,
            payment_days: bond.payment_days!.map((entry) => {
                if (couponRowId(bond.asset_id, entry.pay_date) !== maturity) return entry;
                const parts = entry.parts!.map((part) => {
                    if (part.kind !== 'loyalty_bonus') return part;
                    const {nominal: _written, ...rest} = part as typeof part & {nominal?: unknown};
                    return bonusNominal === undefined ? rest : {...rest, nominal: bonusNominal};
                });
                return {...entry, nominal: dayNominal, parts} as typeof entry;
            }),
        }));
        return mineRows(calendar).find((row) => row.id === maturity)!;
    }

    it('is the route’s string when it is not the day’s nominal', () => {
        expect(maturityRow('10000.00', '4000.00')).toMatchObject({nominal: '10000.00', loyaltyNominal: '4000.00'});
    });

    it('a zero is a nominal too: no right to the bonus is said, not hidden', () => {
        expect(maturityRow('10000.00', '0').loyaltyNominal).toBe('0');
    });

    for (const [dayNominal, bonusNominal] of [
        ['10000.00', '10000.00'],
        ['10000.00', '10000'],
        ['10000', '10000.00'],
    ]) {
        it(`is nothing when it is the day’s nominal: ${bonusNominal} on ${dayNominal}`, () => {
            expect(maturityRow(dayNominal, bonusNominal).loyaltyNominal).toBeNull();
        });
    }

    it('is nothing when the bonus has no nominal: not counted, or the field not there', () => {
        expect(maturityRow('10000.00', null).loyaltyNominal).toBeNull();
        expect(maturityRow('10000.00', undefined).loyaltyNominal).toBeNull();
        expect(maturityRow(null, null).loyaltyNominal).toBeNull();
    });

    it('is nothing on a day without a bonus', () => {
        const withoutBonus = mineRows(invented()).filter((row) => row.id !== maturity);
        expect(withoutBonus.length).toBeGreaterThan(0);
        expect(withoutBonus.map((row) => row.loyaltyNominal)).toEqual(withoutBonus.map(() => null));
    });

    it('the parts keep their shape: the nominal is the row’s, not theirs', () => {
        expect(maturityRow('10000.00', '4000.00').parts).toEqual([
            {kind: 'coupon', per100: '2.0000'},
            {kind: 'loyalty_bonus', per100: '1.0000'},
        ]);
    });
});

describe('rowsOfMonth and monthOfRows', () => {
    let rows: ReturnType<typeof mineRows>;
    beforeEach(() => {
        rows = mineRows(invented());
    });

    it('lists the ids of a month in table order', () => {
        expect(rowsOfMonth(rows, '2026-12')).toEqual([id(BETA, '2026-12-20'), id(ALPHA, '2026-12-28')]);
        expect(rowsOfMonth(rows, '2026-06')).toEqual([id(ALPHA, '2026-06-28'), id(BETA, '2026-06-28')]);
    });

    it('lists nothing for a month with no row', () => {
        expect(rowsOfMonth(rows, '2026-09')).toEqual([]);
    });

    it('gives the month when every chosen row belongs to it', () => {
        expect(monthOfRows(rows, [id(ALPHA, '2026-12-28')])).toBe('2026-12');
        expect(monthOfRows(rows, rowsOfMonth(rows, '2026-12'))).toBe('2026-12');
    });

    it('gives nothing for rows of two months, for no row, and for an id it does not know', () => {
        expect(monthOfRows(rows, [id(ALPHA, '2026-12-28'), id(ALPHA, '2027-02-28')])).toBeNull();
        expect(monthOfRows(rows, [])).toBeNull();
        expect(monthOfRows(rows, ['1:2020-01-01'])).toBeNull();
    });
});

describe('mineAxis', () => {
    it('starts at the earliest interest start, ends at the last maturity', () => {
        const axis = mineAxis(invented());
        expect(axis.start).toBe('2025-06-28');
        expect(axis.end).toBe('2027-06-30');
    });

    it('starts at the first payment of a bond with no interest start', () => {
        const calendar = invented();
        calendar.bonds = calendar.bonds!.map((bond) => ({...bond, interest_start_date: null, payment_days: bond.payment_days!.filter((entry) => entry.status !== 'not_held')}));
        expect(mineAxis(calendar).start).toBe('2026-06-28');
    });

    it('opens on «da» … «a» + 24 months, clamped to the last maturity', () => {
        const axis = mineAxis(invented());
        expect(axis.open).toEqual({from: '2026-01-01', to: '2027-06-30'});
    });

    it('does not clamp when the maturity is further than «a» + 24 months', () => {
        const calendar = invented();
        calendar.bonds = calendar.bonds!.map((bond) => ({...bond, maturity_date: '2035-01-31'}));
        expect(mineAxis(calendar).open.to).toBe('2028-12-15');
    });

    it('opens on the start of the axis when «da» is not set (whole history)', () => {
        const axis = mineAxis({...invented(), period_from: null});
        expect(axis.open.from).toBe(axis.start);
        expect(axis.period.from).toBe(axis.start);
    });

    it('marks the period as «da» … «a»', () => {
        expect(mineAxis(invented()).period).toEqual({from: '2026-01-01', to: '2026-12-15'});
    });
});

describe('tickToneOf', () => {
    it('maps each state to its tick', () => {
        expect(tickToneOf('collected')).toBe('collected');
        expect(tickToneOf('notRecorded')).toBe('notRecorded');
        expect(tickToneOf('expected')).toBe('expected');
        expect(tickToneOf('dateOnly')).toBe('unknown');
    });
});

describe('mineLanes', () => {
    const tip = (title: string): TimelineTip => ({title});
    const texts: MineLaneTexts = {
        heldTip: (bond, span) => tip(`held ${bond.asset_id} ${span.start}`),
        dayTip: (bond, payDay) => tip(`day ${bond.asset_id} ${payDay.pay_date}`),
        maturityTip: (bond) => tip(`maturity ${bond.asset_id}`),
    };
    let calendar: PortfolioCouponCalendar;
    let all: Set<string>;
    let lanes: ReturnType<typeof mineLanes>;
    beforeEach(() => {
        calendar = invented();
        all = new Set(mineRows(calendar).map((row) => row.id));
        lanes = mineLanes(calendar, all, texts);
    });
    const laneOf = (name: string) => lanes.find((lane) => lane.label === name)!;

    it('has a lane per bond, named after it', () => {
        expect(lanes.map((lane) => lane.label).sort()).toEqual(['Alpha Bond', 'Beta Bond']);
    });

    it('draws the life of a bond from its interest start to its maturity', () => {
        const life = laneOf('Alpha Bond').segments!.filter((segment) => segment.kind === 'life');
        expect(life).toHaveLength(1);
        expect(life[0]).toMatchObject({from: '2025-06-28', to: '2027-02-28'});
    });

    it('starts the life at the first payment day when there is no interest start', () => {
        const noStart = invented();
        noStart.bonds = noStart.bonds!.map((bond) => (bond.asset_id === BETA ? {...bond, interest_start_date: null, payment_days: bond.payment_days!.filter((entry) => entry.status !== 'not_held')} : bond));
        const life = mineLanes(noStart, all, texts)
            .find((lane) => lane.label === 'Beta Bond')!
            .segments!.find((segment) => segment.kind === 'life')!;
        expect(life.from).toBe('2026-06-28');
    });

    it('draws a held band per held span, an open one up to the maturity', () => {
        const alphaHeld = laneOf('Alpha Bond').segments!.filter((segment) => segment.kind === 'held');
        expect(alphaHeld).toHaveLength(1);
        expect(alphaHeld[0]).toMatchObject({from: '2025-06-28', to: '2027-02-28'});
        const betaHeld = laneOf('Beta Bond').segments!.filter((segment) => segment.kind === 'held');
        expect(betaHeld.map((segment) => [segment.from, segment.to])).toEqual([
            ['2026-03-10', '2026-09-01'],
            ['2026-10-01', '2027-06-30'],
        ]);
    });

    it('asks the caller for the tip of a held span', () => {
        const held = laneOf('Alpha Bond').segments!.find((segment) => segment.kind === 'held')!;
        expect(held.tip?.title).toBe(`held ${ALPHA} 2025-06-28`);
    });

    it('has a tick per payment day, by state', () => {
        const ticks = laneOf('Alpha Bond').ticks!;
        const tone = (payDate: string) => ticks.find((entry) => entry.day === payDate)!.tone;
        expect(tone('2026-06-28')).toBe('collected');
        expect(tone('2026-11-28')).toBe('notRecorded');
        expect(tone('2026-12-28')).toBe('expected');
        expect(laneOf('Beta Bond').ticks!.find((entry) => entry.day === '2027-03-31')!.tone).toBe('unknown');
    });

    it('draws a day the bond was not held as `pre`, with no id', () => {
        const pre = laneOf('Beta Bond').ticks!.find((entry) => entry.day === '2026-02-28')!;
        expect(pre).toMatchObject({tone: 'pre', id: null});
    });

    it('gives a tick the id of its row; «next» looks like any other expected day', () => {
        const ticks = laneOf('Beta Bond').ticks!;
        const next = ticks.find((entry) => entry.day === '2026-12-20')!;
        expect(next).toMatchObject({id: id(BETA, '2026-12-20'), tone: 'expected'});
        for (const tick of lanes.flatMap((lane) => lane.ticks!)) expect(tick, tick.day).not.toHaveProperty('big');
    });

    describe('a day whose amount is not known', () => {
        /** `calendar` with Alpha's day on `payDate` without a nominal of its own: its date is certain, its amount is not. */
        const withoutAmount = (given: PortfolioCouponCalendar, payDate: string): PortfolioCouponCalendar => ({
            ...given,
            bonds: given.bonds!.map((bond) => ({
                ...bond,
                payment_days: bond.payment_days!.map((entry) => (bond.asset_id === ALPHA && entry.pay_date === payDate ? day({pay_date: payDate, status: entry.status, nominal: null, expected: null, expected_report: null}) : entry)),
            })),
        });
        /** How many ticks `unknown` stand in each month, over every lane. */
        function unknownTicks(given: PortfolioCouponCalendar): Record<string, number> {
            const ticks = mineLanes(given, new Set(), texts).flatMap((lane) => lane.ticks!);
            return Object.fromEntries(given.months!.map(({year, month}) => [monthKey(year, month), ticks.filter((tick) => tick.tone === 'unknown' && tick.day.startsWith(monthKey(year, month))).length]));
        }
        /** How many the route counts in each month. */
        const unknownOf = (given: PortfolioCouponCalendar) => Object.fromEntries(given.months!.map((month) => [monthKey(month.year, month.month), month.unknown]));

        it('is `unknown` when it is to come, also when its date is certain', () => {
            const given = withoutAmount(calendar, '2026-12-28');
            const tick = mineLanes(given, all, texts)
                .find((lane) => lane.label === 'Alpha Bond')!
                .ticks!.find((entry) => entry.day === '2026-12-28')!;
            expect(tick).toMatchObject({tone: 'unknown', id: id(ALPHA, '2026-12-28')});
        });

        it('stays `notRecorded` when it is past: a sign for what is missing, not for what is to come', () => {
            const tick = mineLanes(withoutAmount(calendar, '2026-11-28'), all, texts)
                .find((lane) => lane.label === 'Alpha Bond')!
                .ticks!.find((entry) => entry.day === '2026-11-28')!;
            expect(tick.tone).toBe('notRecorded');
        });

        it('says «to be fixed» as many times as the bar of its month does', () => {
            const inFixture = unknownOf(calendar);
            expect(
                Object.values(inFixture).some((count) => count > 0),
                'premise: a month has one',
            ).toBe(true);
            expect(unknownTicks(calendar)).toEqual(inFixture);

            // The route counts a day with a certain date and no amount too
            const given = withoutAmount(calendar, '2026-12-28');
            given.months = given.months!.map((month) => (month.year === 2026 && month.month === 12 ? {...month, unknown: 1} : month));
            expect(unknownTicks(given)).toEqual(unknownOf(given));
        });
    });

    it('leaves the id null when the row is not in the ids it was given', () => {
        const some = mineLanes(calendar, new Set([id(ALPHA, '2026-12-28')]), texts);
        const alpha = some.find((lane) => lane.label === 'Alpha Bond')!.ticks!;
        expect(alpha.find((entry) => entry.day === '2026-12-28')!.id).toBe(id(ALPHA, '2026-12-28'));
        expect(alpha.find((entry) => entry.day === '2026-06-28')!.id).toBeNull();
    });

    it('closes the lane with the maturity tick, `end`, which cannot be chosen', () => {
        const end = laneOf('Alpha Bond').ticks!.filter((entry) => entry.tone === 'end');
        expect(end).toHaveLength(1);
        expect(end[0]).toMatchObject({day: '2027-02-28', id: null});
        expect(end[0].tip?.title).toBe(`maturity ${ALPHA}`);
    });

    it('asks the caller for the tip of a day', () => {
        const next = laneOf('Alpha Bond').ticks!.find((entry) => entry.day === '2026-12-28')!;
        expect(next.tip?.title).toBe(`day ${ALPHA} 2026-12-28`);
    });

    it('draws no tick for a bond with no payment day but its maturity', () => {
        const bare = invented();
        bare.bonds = [{...bare.bonds![0], payment_days: []}];
        const only = mineLanes(bare, new Set(), texts)[0].ticks!;
        expect(only.map((entry) => entry.tone)).toEqual(['end']);
    });
});
