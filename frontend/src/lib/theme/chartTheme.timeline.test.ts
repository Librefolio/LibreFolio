/**
 * chartTheme.timeline.test.ts — the colours of the lane timeline (PF-T1, plan PF, PF-D42).
 *
 * `PROFILE_TIMELINE_COLORS` and `COUPON_CALENDAR_COLORS` are the two tables PF adds to `chartTheme.ts`, and the
 * `timeline` group of `chartNeutrals()` holds the neutrals the lanes draw. The shape of every table is already walked by
 * `chartTheme.test.ts`; what is pinned here is what the plan asks of these:
 *
 * - **every mark of the chart stands at 3:1 or more on the card, in both themes** (rule 5 of the design system, PF-D42):
 *   a version's mark, a coupon's tick, the «not recorded» tick, the stretch where the bond is yours, the edge of a
 *   hollow tick. A less important mark is smaller or hollow with an edge, never a transparency that drops it under 3:1;
 * - the colours come from roles that exist: the coupon is the interest violet (`INCOME_EVENT_COLORS.lotInterest`, PF-D27),
 *   a version written by a source is the colour the history chart gives a source, one written by hand its blue, the
 *   chosen tick the band of the lots' Gantt;
 * - nothing is a hand-written colour: the tables are walked by `chartTheme.test.ts`, and the entries here are the very
 *   objects of their precedents, not copies of them.
 *
 * No DOM, no reader: the roles answer their stand-ins, which tokens.css keeps equal through the parity gate.
 */
import {describe, expect, it} from 'vitest';

import {chartNeutrals, COUPON_CALENDAR_COLORS, INCOME_EVENT_COLORS, LOT_GANTT_COLORS, PROFILE_TIMELINE_COLORS} from './chartTheme';
import {contrastRatio} from './contrast';
import {chartRoles} from './roleColors';
import {themed} from './themePair';

const THEMES = [
    {name: 'light', dark: false},
    {name: 'dark', dark: true},
] as const;

const MARK_MINIMUM = 3;

describe.each(THEMES)('the lane timeline marks, $name theme', ({dark}) => {
    const card = chartRoles(dark).color('--lf-surface-card');
    const neutrals = chartNeutrals(dark).timeline;

    const marks: Record<string, string> = {
        'version written by a source': themed(PROFILE_TIMELINE_COLORS.source, dark),
        'version written by hand': themed(PROFILE_TIMELINE_COLORS.hand, dark),
        'value from before the profile': themed(PROFILE_TIMELINE_COLORS.before, dark),
        'the cursor line': themed(PROFILE_TIMELINE_COLORS.cursor, dark),
        'chosen tick, its edge': themed(PROFILE_TIMELINE_COLORS.selectedBand.stroke, dark),
        'collected coupon': themed(COUPON_CALENDAR_COLORS.coupon, dark),
        'expected coupon, the edge of the hollow tick': themed(COUPON_CALENDAR_COLORS.coupon, dark),
        'coupon not recorded': themed(COUPON_CALENDAR_COLORS.notRecorded, dark),
        'the stretch where the bond is yours': neutrals.heldSegment,
        'the life of the bond': neutrals.lifeLine,
        'a paid coupon, in the profile': neutrals.pastTick,
        'a coupon of a day the bond was not yours': neutrals.preTick,
        'a coupon still to be fixed': neutrals.unknownTick,
        'the maturity': neutrals.endTick,
        'the today line': neutrals.todayLine,
    };

    it.each(Object.entries(marks))('%s stands at 3:1 or more on the card', (_name, colour) => {
        expect(contrastRatio(colour, card)).toBeGreaterThanOrEqual(MARK_MINIMUM);
    });
});

describe('where the colours come from', () => {
    it('the coupon is the interest violet of the income charts', () => {
        expect(COUPON_CALENDAR_COLORS.coupon).toBe(INCOME_EVENT_COLORS.lotInterest);
    });

    it('the chosen tick is the band of the lots Gantt: one signal for «this is chosen» in a lane chart', () => {
        expect(PROFILE_TIMELINE_COLORS.selectedBand).toBe(LOT_GANTT_COLORS.highlightBand);
    });

    it('the stretch where the bond is yours is neutral: no green on a large surface', () => {
        const held = chartNeutrals(false).timeline.heldSegment;
        const roles = chartRoles(false);
        expect(held).toBe(roles.color('--lf-border-input'));
    });

    it('the period of the page is a tint, not a mark: it never carries information alone', () => {
        // a band behind everything; the mark on «to» says where it ends. Pinned so nobody gives it a series colour.
        expect(chartNeutrals(false).timeline.periodBand).toMatch(/^rgba\(/);
        expect(chartNeutrals(true).timeline.periodBand).toMatch(/^rgba\(/);
    });
});
