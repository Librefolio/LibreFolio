/**
 * chartTheme.timeline.test.ts — the colours of the lane timeline (PF-T1, plan PF, PF-D42).
 *
 * `PROFILE_TIMELINE_COLORS` and `COUPON_CALENDAR_COLORS` are the two tables PF adds to `chartTheme.ts`, and the
 * `timeline` group of `chartNeutrals()` holds the neutrals the lanes draw. The shape of every table is already walked by
 * `chartTheme.test.ts`; what is pinned here is what the plan asks of these:
 *
 * - **every mark of the chart stands at 3:1 or more on the card, in both themes** (rule 5 of the design system, PF-D42):
 *   a version's mark, the maturity, the edge of the stretch where the bond is yours. A less important mark is smaller or
 *   hollow with an edge, never a transparency that drops it under 3:1. One exception, written with its date and reason
 *   ({@link TRACK_OUTER_EXCEPTION}): the line of the bond's life outside that stretch; and the grey rail under the versions
 *   ({@link RAIL_EXCEPTION});
 * - **a version's mark stands at 3:1 on the tint of its band too**, and on the column of the cursor; **every text on a tint at
 *   4.5:1**: the value, the name of the source, «written by hand», what is written on a value from before the profile; the
 *   pill's words on the cursor's colour as well (GR-8, GR-D14);
 * - **a coupon's capsule stands at 3:1 on the track it lies on**, not only on the card, and its sign at 4.5:1 on its fill
 *   (GR-7c);
 * - the colours come from roles that exist: the coupon is the interest violet (`INCOME_EVENT_COLORS.lotInterest`, PF-D27),
 *   a version written by a source is the colour the history chart gives a source, one written by hand its blue, the
 *   chosen tick the band of the lots' Gantt; the axis and the rail are the grid of every chart (D15);
 * - nothing is a hand-written colour: the tables are walked by `chartTheme.test.ts`, and the entries here are the very
 *   objects of their precedents, not copies of them.
 *
 * No DOM, no reader: the roles answer their stand-ins, which tokens.css keeps equal through the parity gate.
 */
import {describe, expect, it} from 'vitest';

import type {MarkWho} from '$lib/components/charts/timelineLanes';

import {chartNeutrals, COUPON_CALENDAR_COLORS, INCOME_EVENT_COLORS, LOT_GANTT_COLORS, PRICE_SERIES, PROFILE_TIMELINE_COLORS, versionTint} from './chartTheme';
import {mixOklab} from './chartShades';
import {contrastRatio} from './contrast';
import {chartRoles} from './roleColors';
import {rolePair, type SeriesRole} from './seriesRoles';
import {themed} from './themePair';

const THEMES = [
    {name: 'light', dark: false},
    {name: 'dark', dark: true},
] as const;

const MARK_MINIMUM = 3;
const SIGN_MINIMUM = 4.5;

/**
 * GR-D15, 26/12/2026: the line of the bond's life outside the stretch where it is yours stands at 1.9:1 on the card, under the 3:1
 * of a mark. It is the value the designer approved, and nothing is said by the line alone: the capsules and the flag of the
 * maturity say the same thing. Its contrast in each theme, to two decimals: a darker or a lighter line is a new decision.
 */
const TRACK_OUTER_EXCEPTION = {light: 1.92, dark: 1.84} as const;

/**
 * GR-D43 and D15, 28/12/2026: the rail under the versions stands at 1.7:1 on the card, under the 3:1 of a mark. It is the grey of
 * every chart's grid, and it says nothing by itself: the coloured stretches, the marks and the tooltip do. Its contrast in each
 * theme, to two decimals: a darker or a lighter rail is a new decision.
 */
const RAIL_EXCEPTION = {light: 1.68, dark: 1.7} as const;

describe.each(THEMES)('the lane timeline marks, $name theme', ({name, dark}) => {
    const card = chartRoles(dark).color('--lf-surface-card');
    const neutrals = chartNeutrals(dark).timeline;

    const marks: Record<string, string> = {
        'version written by a source': themed(PROFILE_TIMELINE_COLORS.source, dark),
        'version written by hand': themed(PROFILE_TIMELINE_COLORS.hand, dark),
        'value from before the profile': themed(PROFILE_TIMELINE_COLORS.before, dark),
        'the edge of the cursor’s column, and its pill': themed(PROFILE_TIMELINE_COLORS.cursor, dark),
        'chosen tick, its edge': themed(PROFILE_TIMELINE_COLORS.selectedBand.stroke, dark),
        'the edge of the stretch where the bond is yours': neutrals.trackLine,
        'the maturity': neutrals.endTick,
        'the today line': neutrals.todayLine,
    };

    it.each(Object.entries(marks))('%s stands at 3:1 or more on the card', (_name, colour) => {
        expect(colour, 'the entry is there').toBeDefined();
        expect(contrastRatio(colour, card)).toBeGreaterThanOrEqual(MARK_MINIMUM);
    });

    const coupon = themed(COUPON_CALENDAR_COLORS.coupon, dark);
    const notRecorded = themed(COUPON_CALENDAR_COLORS.notRecorded, dark);
    /** What tells a capsule from what is under it: its fill, or its edge when its fill is a tint or the card. */
    const capsules: Record<string, string> = {
        'a collected coupon, its fill': coupon,
        'an expected or a still to be fixed coupon, its edge': coupon,
        'a coupon not recorded, its fill': notRecorded,
        'a paid coupon, in the profile, its fill; the dot of a day the bond was not yours': neutrals.pastTick,
        'the maturity': neutrals.endTick,
    };

    it.each(Object.entries(capsules))('%s stands at 3:1 or more on the track', (_name, colour) => {
        expect(neutrals.track, 'the track has a colour').toBeDefined();
        expect(contrastRatio(colour, neutrals.track)).toBeGreaterThanOrEqual(MARK_MINIMUM);
        expect(contrastRatio(colour, card), 'and on the card: a day the bond was not yours is outside the track').toBeGreaterThanOrEqual(MARK_MINIMUM);
    });

    it.each([
        ['a collected coupon', coupon],
        ['a coupon not recorded', notRecorded],
    ])('the sign of %s stands at 4.5:1 or more on it', (_name, fill) => {
        expect(neutrals.capsuleSign, 'the sign has a colour').toBeDefined();
        expect(contrastRatio(neutrals.capsuleSign, fill)).toBeGreaterThanOrEqual(SIGN_MINIMUM);
    });

    it('the line of the bond’s life is the one exception, at the contrast that was decided (GR-D15)', () => {
        expect(neutrals.trackOuter, 'the line has a colour').toBeDefined();
        const ratio = contrastRatio(neutrals.trackOuter, card);
        expect(ratio).toBeCloseTo(TRACK_OUTER_EXCEPTION[name], 2);
        expect(ratio, 'at 3:1 it would be no exception: remove it').toBeLessThan(MARK_MINIMUM);
    });
});

describe.each(THEMES)('the colours of who wrote a version, $name theme (GR-8)', ({name, dark}) => {
    const card = chartRoles(dark).color('--lf-surface-card');
    const neutrals = chartNeutrals(dark).timeline;
    const tint = (who: MarkWho) => versionTint(who, dark, card);
    /** What each author's name, or what he left, is written in. */
    const textOf = (who: MarkWho) => themed({source: PROFILE_TIMELINE_COLORS.sourceText, hand: PROFILE_TIMELINE_COLORS.handText, before: PROFILE_TIMELINE_COLORS.beforeText}[who], dark);

    it.each([
        ['source', {light: 0.16, dark: 0.24}],
        ['hand', {light: 0.15, dark: 0.24}],
        ['before', {light: 0.14, dark: 0.2}],
    ] as const)('the band of «%s» is its mark on the card, at the share that was decided', (who, share) => {
        const mark = themed(PROFILE_TIMELINE_COLORS[who], dark);
        expect(tint(who)).toBe(mixOklab(card, mark, share[name]));
        expect(tint(who), 'a tint, not the mark nor the card').not.toBe(mark);
        expect(tint(who)).not.toBe(card);
    });

    it.each(['source', 'hand', 'before'] as const)('the text of «%s» stands at 4.5:1 or more on its band (GR-D14)', (who) => {
        expect(contrastRatio(textOf(who), tint(who))).toBeGreaterThanOrEqual(SIGN_MINIMUM);
    });

    it.each(['source', 'hand'] as const)('a value stands at 4.5:1 or more on the band of «%s»', (who) => {
        expect(contrastRatio(neutrals.segmentText, tint(who))).toBeGreaterThanOrEqual(SIGN_MINIMUM);
    });

    it.each(['source', 'hand', 'before'] as const)('the mark of «%s» stands at 3:1 or more on its band, and on the column of the cursor', (who) => {
        const mark = themed(PROFILE_TIMELINE_COLORS[who], dark);
        expect(contrastRatio(mark, tint(who))).toBeGreaterThanOrEqual(MARK_MINIMUM);
        expect(contrastRatio(mark, tint('source')), 'the column has the tint of a source (GR-D44)').toBeGreaterThanOrEqual(MARK_MINIMUM);
    });

    it('the words of the pill stand at 4.5:1 or more on the colour of the cursor', () => {
        expect(contrastRatio(neutrals.todayPillText, themed(PROFILE_TIMELINE_COLORS.cursor, dark))).toBeGreaterThanOrEqual(SIGN_MINIMUM);
    });

    it('the rail is an exception to the 3:1, at the contrast that was decided (GR-D43, D15)', () => {
        expect(neutrals.rail, 'the rail has a colour').toBeDefined();
        const ratio = contrastRatio(neutrals.rail, card);
        expect(ratio).toBeCloseTo(RAIL_EXCEPTION[name], 2);
        expect(ratio, 'at 3:1 it would be no exception: remove it').toBeLessThan(MARK_MINIMUM);
    });
});

describe('where the colours come from', () => {
    it('a source and its name are the price line, the cursor too; a hand and before the profile have a text of their own (GR-D14)', () => {
        expect(PROFILE_TIMELINE_COLORS.source).toBe(PRICE_SERIES.line);
        expect(PROFILE_TIMELINE_COLORS.cursor).toBe(PRICE_SERIES.line);
        expect(PROFILE_TIMELINE_COLORS.sourceText).toEqual(PROFILE_TIMELINE_COLORS.source);
        expect(PROFILE_TIMELINE_COLORS.beforeText).toEqual(rolePair('--lf-text-secondary'));
        // A row `seriesRoles.ts` has not until GR-8; its values are held to tokens.css by the gate there
        expect(PROFILE_TIMELINE_COLORS.handText).toEqual(rolePair('--lf-info-on-soft' as SeriesRole));
    });

    it.each(THEMES)('the axis and the rail are the grid of every chart, $name theme (D15)', ({dark}) => {
        const {axisLine, rail} = chartNeutrals(dark).timeline;
        const grid = chartRoles(dark).color('--lf-chart-grid');
        expect({axisLine, rail}).toEqual({axisLine: grid, rail: grid});
    });

    it('the neutrals of the old look are gone: a grey span, the ring of a chosen mark', () => {
        expect(Object.keys(chartNeutrals(false).timeline).filter((field) => ['thinSegment', 'markSelectedRing'].includes(field))).toEqual([]);
    });

    it('the coupon is the interest violet of the income charts', () => {
        expect(COUPON_CALENDAR_COLORS.coupon).toBe(INCOME_EVENT_COLORS.lotInterest);
    });

    it('the chosen tick is the band of the lots Gantt: one signal for «this is chosen» in a lane chart', () => {
        expect(PROFILE_TIMELINE_COLORS.selectedBand).toBe(LOT_GANTT_COLORS.highlightBand);
    });

    it.each(THEMES)('the track and the period read the roles made for them, $name theme', ({dark}) => {
        const {track, trackLine, trackOuter, period, periodLine} = chartNeutrals(dark).timeline;
        const roles = chartRoles(dark);
        expect({track, trackLine, trackOuter, period, periodLine}).toEqual({
            track: roles.color('--lf-track'),
            trackLine: roles.color('--lf-track-line'),
            trackOuter: roles.color('--lf-track-outer'),
            period: roles.color('--lf-period'),
            periodLine: roles.color('--lf-period-line'),
        });
    });

    it('the period of a chart without coupons is a tint, not a mark: it never carries information alone', () => {
        // a band behind everything; the mark on «to» says where it ends. Pinned so nobody gives it a series colour.
        expect(chartNeutrals(false).timeline.periodBand).toMatch(/^rgba\(/);
        expect(chartNeutrals(true).timeline.periodBand).toMatch(/^rgba\(/);
    });
});
