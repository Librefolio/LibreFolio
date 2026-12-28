// @vitest-environment jsdom
/**
 * CouponCalendar — the component of the coupon calendar (plan PF, PF-C4): the summary, the lanes chart and the table of the
 * payment days, with the one selection both read (study §11.3).
 *
 * Pinned:
 * - a click on a table row chooses it: the root and the chart say so (`data-selected`); the second click chooses nothing;
 * - the table opens on the page of the «next» row, and a tick chosen on the chart takes it to the page of that row;
 * - Enter on a focused row chooses it (PF-D24: what the mouse does, the keyboard does);
 * - what a row says comes from the route: days, parts and the «next» pill, as data attributes;
 * - the columns are date, period, days, per 100 (GR-D35), and no order of them is kept in the browser: an old one would hide it;
 * - a row whose day is not after «a» is in the period (GR-D36): its date cell says so (`data-in-period`), the row wears the
 *   state `DataTableRow` paints, and a chosen one stays chosen;
 * - the loyalty bonus explains who has the right to it (plan PF-C8): its name is a help button, on that part only, and asking
 *   for the help does not choose the row;
 * - the table has no state column (every column declares its phone width): the state is said by the chart's tooltip;
 * - a zero coupon has no rows: it says so and keeps the maturity on the chart;
 * - every sign of the chart has its word in the legend, and the period its words on the chart too (GR-7c).
 *
 * How it is tested: the real component, real table, real chart; only `echarts` is replaced by a recorder (as
 * `TimelineLanesChart.test.ts` does), and a click on a tick is delivered the way ECharts does. Pixels and translated text are
 * not asserted.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

type Listener = (params: unknown) => void;

interface FakeChart {
    setOptionCalls: {option: Record<string, unknown>; opts: unknown}[];
    listeners: Map<string, Listener[]>;
    zrListeners: Map<string, Listener[]>;
}

const {charts, echartsModule} = vi.hoisted(() => {
    const charts: FakeChart[] = [];

    function createFakeChart(dom: HTMLElement) {
        let disposed = false;
        let merged: Record<string, unknown> = {};
        const chart = {
            setOptionCalls: [] as FakeChart['setOptionCalls'],
            listeners: new Map<string, Listener[]>(),
            zrListeners: new Map<string, Listener[]>(),
            setOption(option: Record<string, unknown>, opts?: unknown) {
                chart.setOptionCalls.push({option, opts});
                merged = {...merged, ...option};
            },
            getOption: () => merged,
            on(event: string, queryOrListener: unknown, listener?: unknown) {
                const handler = typeof queryOrListener === 'function' ? queryOrListener : listener;
                if (typeof handler !== 'function') throw new Error(`on('${event}') was called without a handler`);
                chart.listeners.set(event, [...(chart.listeners.get(event) ?? []), handler as Listener]);
                return chart;
            },
            off(event: string, listener?: Listener) {
                chart.listeners.set(event, listener ? (chart.listeners.get(event) ?? []).filter((entry) => entry !== listener) : []);
                return chart;
            },
            dispatchAction: () => {},
            getZr: () => ({
                on(event: string, handler: Listener) {
                    chart.zrListeners.set(event, [...(chart.zrListeners.get(event) ?? []), handler]);
                },
                off(event: string, handler?: Listener) {
                    chart.zrListeners.set(event, handler ? (chart.zrListeners.get(event) ?? []).filter((entry) => entry !== handler) : []);
                },
            }),
            resize: () => {},
            getDom: () => dom,
            getWidth: () => 900,
            getHeight: () => 200,
            isDisposed: () => disposed,
            dispose: () => {
                disposed = true;
                chart.listeners.clear();
                chart.zrListeners.clear();
            },
        };
        charts.push(chart);
        return chart;
    }

    return {charts, echartsModule: {init: (dom: HTMLElement) => createFakeChart(dom), graphic: {clipRectByRect: (rect: unknown) => rect}}};
});

vi.mock('echarts', () => echartsModule);

import {get} from 'svelte/store';
import {_} from '$lib/i18n';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {drawCustomSeries, wordsOf} from '$test/customSeries';
import {setRoleReader} from '$lib/theme/roleColors';
import {getUserStorageKey} from '$lib/utils/storage';
import type {CouponCalendarData, CouponOccurrence} from './couponCalendarApi';
import {couponRowId} from './couponCalendar';
import CouponCalendar from './CouponCalendar.svelte';

const WAIT = {timeout: 2_000};
const ASSET = 7;
const TODAY = '2026-12-15';
const id = (payDate: string) => couponRowId(ASSET, payDate);

/** GR-D31: what an expected coupon wears in the HTML, 28 % of its colour on the card, as `expectedBackground` writes it (`expectedTint.test.ts`). */
const EXPECTED_BACKGROUND = 'color-mix(in oklab, var(--lf-cat-stock) 28%, var(--lf-surface-card))';

function occ(payDate: string, extra: Partial<CouponOccurrence> = {}): CouponOccurrence {
    return {pay_date: payDate, certainty: 'certain', kind: 'coupon', is_past: false, days_from_reference: 0, amount_per_100: '0.3300', annual_rate: '0.04', ...extra} as CouponOccurrence;
}

/**
 * Fourteen monthly coupons of invented dates, the 28th of each: the first eleven are paid, so «next» (2026-12-28) is the
 * twelfth row, on the second page of ten. The last one is the maturity, with a loyalty bonus and the redemption. With another
 * «a» the days and «next» are counted from it, as the route does; what is paid stays paid.
 */
function monthly(to = TODAY): CouponCalendarData {
    const pays: string[] = [];
    for (let month = 1; month <= 12; month++) pays.push(`2026-${String(month).padStart(2, '0')}-28`);
    pays.push('2027-01-28', '2027-02-28');
    const dayNumber = (day: string) => Math.round((Date.parse(`${day}T00:00:00Z`) - Date.parse(`${to}T00:00:00Z`)) / 86_400_000);
    const occurrences: CouponOccurrence[] = pays.map((payDate, index) => {
        const start = index === 0 ? '2026-01-01' : `${pays[index - 1]}`;
        return occ(payDate, {period_start: start, period_end: payDate, is_past: payDate < TODAY, days_from_reference: dayNumber(payDate)});
    });
    const last = pays[pays.length - 1];
    occurrences.push(occ(last, {kind: 'loyalty_bonus', amount_per_100: '1.0000', annual_rate: null, days_from_reference: dayNumber(last)}));
    occurrences.push(occ(last, {kind: 'redemption', amount_per_100: '100.0000', annual_rate: null, days_from_reference: dayNumber(last)}));
    return {
        occurrences,
        next_payment: pays.find((payDate) => payDate >= to) ?? null,
        remaining: 3,
        past_known: true,
        amounts_missing: [],
        rule: {maturity_date: last, coupon_frequency: 'monthly', coupon_type: 'fixed', interest_start_date: '2026-01-01', day_count: null},
    } as CouponCalendarData;
}

function zeroCoupon(): CouponCalendarData {
    return {
        occurrences: [occ('2027-02-28', {kind: 'redemption', amount_per_100: '100.0000', annual_rate: null, days_from_reference: 75})],
        next_payment: '2027-02-28',
        remaining: 1,
        past_known: false,
        amounts_missing: [],
        rule: {maturity_date: '2027-02-28', coupon_frequency: null, coupon_type: 'zero_coupon', interest_start_date: null, day_count: null},
    } as CouponCalendarData;
}

function mount(calendar: CouponCalendarData = monthly(), view = {from: null as string | null, to: TODAY}) {
    return render(CouponCalendar, {assetId: ASSET, calendar, view, today: TODAY});
}

const root = () => screen.getByTestId('coupon-calendar');
const chartRoot = () => screen.getByTestId('coupon-calendar-chart');
const rowEl = (rowId: string) => document.querySelector(`[data-testid="coupon-calendar-table"] tbody tr[data-row-id="${rowId}"]`) as HTMLElement | null;
const pageIds = () => Array.from(document.querySelectorAll('[data-testid="coupon-calendar-table"] tbody tr[data-row-id]')).map((tr) => tr.getAttribute('data-row-id'));

async function firstDraw(): Promise<FakeChart> {
    await waitFor(() => expect(charts[0]?.setOptionCalls.length ?? 0, 'the coupon chart never called setOption').toBeGreaterThan(0), WAIT);
    return charts[0];
}

/** A click on a tick, as ECharts delivers it. */
function clickTick(chart: FakeChart, rowId: string | null): void {
    for (const listener of [...(chart.listeners.get('click') ?? [])]) listener({componentType: 'series', seriesId: 'ticks', data: {tick: {id: rowId}}});
}

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    charts.length = 0;
    setRoleReader(null);
    Element.prototype.scrollIntoView = vi.fn() as unknown as Element['scrollIntoView'];
});

afterEach(() => {
    cleanup();
    setRoleReader(null);
});

describe('CouponCalendar — one selection', () => {
    it('starts with nothing chosen, on the root and on the chart', async () => {
        mount();
        await firstDraw();
        expect(root()).toHaveAttribute('data-selected', '');
        expect(chartRoot()).toHaveAttribute('data-selected', '');
    });

    it('a click on a row chooses it: the root and the chart say so', async () => {
        mount();
        await firstDraw();
        const target = id('2026-12-28');
        await waitFor(() => expect(rowEl(target)).not.toBeNull(), WAIT);

        await fireEvent.click(rowEl(target)!);

        await waitFor(() => expect(root()).toHaveAttribute('data-selected', target), WAIT);
        expect(chartRoot()).toHaveAttribute('data-selected', target);
        expect(rowEl(target)).toHaveAttribute('data-selected', 'true');
    });

    it('a second click on the same row chooses nothing', async () => {
        mount();
        await firstDraw();
        const target = id('2026-12-28');
        await waitFor(() => expect(rowEl(target)).not.toBeNull(), WAIT);

        await fireEvent.click(rowEl(target)!);
        await waitFor(() => expect(root()).toHaveAttribute('data-selected', target), WAIT);
        await fireEvent.click(rowEl(target)!);

        await waitFor(() => expect(root()).toHaveAttribute('data-selected', ''), WAIT);
        expect(chartRoot()).toHaveAttribute('data-selected', '');
    });

    it('a click on another row moves the choice to it', async () => {
        mount();
        await firstDraw();
        const next = id('2026-12-28');
        const other = id('2027-01-28');
        await waitFor(() => expect(rowEl(other)).not.toBeNull(), WAIT);

        await fireEvent.click(rowEl(next)!);
        await fireEvent.click(rowEl(other)!);

        await waitFor(() => expect(root()).toHaveAttribute('data-selected', other), WAIT);
        expect(chartRoot()).toHaveAttribute('data-selected', other);
    });

    it('Enter on a focused row chooses it (PF-D24)', async () => {
        mount();
        await firstDraw();
        const target = id('2026-12-28');
        await waitFor(() => expect(rowEl(target)).not.toBeNull(), WAIT);
        const entry = rowEl(target)!;

        expect(entry.tabIndex, 'a row is reached with Tab').toBeGreaterThanOrEqual(0);
        entry.focus();
        await fireEvent.keyDown(entry, {key: 'Enter'});

        await waitFor(() => expect(root()).toHaveAttribute('data-selected', target), WAIT);
        expect(chartRoot()).toHaveAttribute('data-selected', target);
    });
});

describe('CouponCalendar — the table’s page', () => {
    it('opens on the page of the «next» row, not on the first', async () => {
        mount();
        await waitFor(() => expect(pageIds()).toContain(id('2026-12-28')), WAIT);
        expect(pageIds()).not.toContain(id('2026-01-28'));
    });

    it('a tick chosen on the chart on another page takes the table to that page', async () => {
        mount();
        const chart = await firstDraw();
        await waitFor(() => expect(pageIds()).toContain(id('2026-12-28')), WAIT);
        const far = id('2026-01-28');
        expect(pageIds(), 'the first coupon is on the first page, the table opened on the second').not.toContain(far);

        clickTick(chart, far);

        await waitFor(() => expect(pageIds()).toContain(far), WAIT);
        expect(root()).toHaveAttribute('data-selected', far);
        expect(chartRoot()).toHaveAttribute('data-selected', far);
        expect(rowEl(far)).toHaveAttribute('data-selected', 'true');
    });

    it('the second click on the chosen tick chooses nothing', async () => {
        mount();
        const chart = await firstDraw();
        const target = id('2026-12-28');

        clickTick(chart, target);
        await waitFor(() => expect(root()).toHaveAttribute('data-selected', target), WAIT);
        clickTick(chart, target);

        await waitFor(() => expect(root()).toHaveAttribute('data-selected', ''), WAIT);
    });
});

describe('CouponCalendar — what the rows say, from the route', () => {
    it('summarises the next coupon: its day and the days from «a»', async () => {
        mount();
        await waitFor(() => expect(screen.getByTestId('coupon-calendar-next')).toHaveAttribute('data-day', '2026-12-28'), WAIT);
        expect(screen.getByTestId('coupon-calendar-next-days')).toHaveAttribute('data-days', '13');
    });

    it('a row carries its days (negative once paid) and its parts', async () => {
        mount();
        const paid = id('2026-11-28');
        const next = id('2026-12-28');
        const maturity = id('2027-02-28');
        await waitFor(() => expect(rowEl(maturity)).not.toBeNull(), WAIT);

        expect(screen.getByTestId(`coupon-calendar-days-${paid}`)).toHaveAttribute('data-days', '-17');
        expect(screen.getByTestId(`coupon-calendar-days-${next}`)).toHaveAttribute('data-days', '13');
        expect(screen.getByTestId(`coupon-calendar-per100-${next}`)).toHaveAttribute('data-parts', 'coupon');
        expect(screen.getByTestId(`coupon-calendar-per100-${maturity}`)).toHaveAttribute('data-parts', 'coupon,loyalty_bonus');
        expect(screen.getByTestId(`coupon-calendar-per100-${maturity}`)).toHaveAttribute('data-known', 'true');
    });

    it('a floating coupon after «next» has only its date: amount not known', async () => {
        const floating = monthly();
        const toBeFixed = id('2027-01-28');
        floating.occurrences = floating.occurrences.map((entry) => (entry.pay_date === '2027-01-28' ? {...entry, certainty: 'date_only', amount_per_100: null, annual_rate: null} : entry)) as CouponOccurrence[];
        mount(floating);
        await waitFor(() => expect(rowEl(toBeFixed)).not.toBeNull(), WAIT);

        expect(screen.getByTestId(`coupon-calendar-per100-${toBeFixed}`)).toHaveAttribute('data-known', 'false');
    });

    it('has no state column, and every column declares the width it keeps on a phone', async () => {
        mount();
        await waitFor(() => expect(rowEl(id('2026-12-28'))).not.toBeNull(), WAIT);
        for (const column of ['date', 'days', 'period', 'per100']) {
            // 60 px is the table's default for a column that declares none
            expect(parseInt(screen.getByTestId(`dt-header-${column}`).style.minWidth, 10), column).toBeGreaterThan(60);
        }
        expect(screen.queryByTestId('dt-header-state')).toBeNull();
        expect(document.querySelectorAll('[data-testid^="coupon-calendar-state-"]')).toHaveLength(0);
    });

    it('the chart’s tooltip still says the state of a payment day', async () => {
        mount();
        const chart = await firstDraw();
        const option = chart.setOptionCalls[chart.setOptionCalls.length - 1].option as {series: {id?: string; data: {tick?: {id: string | null}}[]}[]; tooltip: {formatter: (params: unknown) => string}};
        const ticks = option.series.find((series) => series.id === 'ticks')!.data;
        // The catalogue's own words for the two states: no text is written here
        const paid = get(_)('couponCalendar.state.paid');
        const expected = get(_)('couponCalendar.state.expected');
        const tip = (rowId: string) => option.tooltip.formatter({data: ticks.find((datum) => datum.tick?.id === rowId)});

        expect(paid).not.toBe(expected);
        expect(tip(id('2026-11-28'))).toContain(paid);
        expect(tip(id('2026-12-28'))).toContain(expected);
    });

    it('the loyalty bonus explains who has the right to it; the coupons explain nothing', async () => {
        mount();
        const maturity = id('2027-02-28');
        await waitFor(() => expect(rowEl(maturity)).not.toBeNull(), WAIT);
        const hint = get(_)('couponCalendar.loyaltyHint');
        expect(hint, 'the key is in the catalogue').not.toBe('couponCalendar.loyaltyHint');

        const help = screen.getByTestId(`coupon-calendar-loyalty-help-${maturity}`);

        expect(help.tagName).toBe('BUTTON');
        expect(help).toHaveAccessibleDescription(hint);
        expect(help).toHaveAccessibleName(get(_)('couponCalendar.parts.loyalty_bonus'));
        expect(screen.getByTestId(`coupon-calendar-per100-${maturity}`)).toContainElement(help);
        expect(document.querySelectorAll('[data-testid^="coupon-calendar-loyalty-help-"]'), 'one bonus, one help').toHaveLength(1);
        expect(screen.getByTestId(`coupon-calendar-per100-${id('2026-12-28')}`).querySelector('button'), 'a coupon has none').toBeNull();
    });

    it('asking for the help of the loyalty bonus does not choose its row', async () => {
        mount();
        const maturity = id('2027-02-28');
        await waitFor(() => expect(rowEl(maturity)).not.toBeNull(), WAIT);

        await fireEvent.click(screen.getByTestId(`coupon-calendar-loyalty-help-${maturity}`));

        // The help is open: the click arrived, and stopped there
        await waitFor(() => expect(document.querySelector('[data-testid="tooltip-content"]')).toHaveTextContent(get(_)('couponCalendar.loyaltyHint')), WAIT);
        expect(root()).toHaveAttribute('data-selected', '');
        expect(rowEl(maturity)).toHaveAttribute('data-selected', 'false');

        // The rest of the row still chooses it
        await fireEvent.click(rowEl(maturity)!);
        await waitFor(() => expect(root()).toHaveAttribute('data-selected', maturity), WAIT);
    });

    it('draws the «next» pill on one row only: the next', async () => {
        mount();
        await waitFor(() => expect(screen.getByTestId(`coupon-calendar-next-pill-${id('2026-12-28')}`)).toBeInTheDocument(), WAIT);
        expect(document.querySelectorAll('[data-testid^="coupon-calendar-next-pill-"]')).toHaveLength(1);
    });
});

describe('CouponCalendar — the order of the columns (GR-D35)', () => {
    afterEach(() => vi.unstubAllGlobals());

    const headers = () => Array.from(document.querySelectorAll('[data-testid="coupon-calendar-table"] th[data-testid^="dt-header-"]')).map((th) => th.getAttribute('data-testid')!.slice('dt-header-'.length));
    const ORDER_KEY = 'dataTable_coupon-calendar-table_columnOrder';

    it('is date, period, days, per 100, in the head and in the rows', async () => {
        mount();
        const target = id('2026-12-28');
        await waitFor(() => expect(rowEl(target)).not.toBeNull(), WAIT);
        const columns = ['date', 'period', 'days', 'per100'];
        expect(headers()).toEqual(columns);
        expect(Array.from(rowEl(target)!.querySelectorAll('td[data-column-id]')).map((td) => td.getAttribute('data-column-id'))).toEqual(columns);
    });

    it('is not kept in the browser by opening the table: a saved one would win over the next', async () => {
        // The tests' jsdom has no `localStorage` (see `L4WhatIf.test.ts`), and the table goes on without one: a stand-in, for this case
        const stored = new Map<string, string>();
        vi.stubGlobal('localStorage', {getItem: (key: string) => stored.get(key) ?? null, setItem: (key: string, value: string) => void stored.set(key, value), removeItem: (key: string) => void stored.delete(key)});
        mount();
        await waitFor(() => expect(rowEl(id('2026-12-28'))).not.toBeNull(), WAIT);
        expect([...stored.keys()].filter((key) => key.includes('columnOrder'))).toEqual([]);

        // Control: that is the key a saved order is read from, and it does win
        cleanup();
        stored.set(getUserStorageKey(ORDER_KEY), JSON.stringify(['per100', 'days', 'period', 'date']));
        mount();
        await waitFor(() => expect(headers()).toEqual(['per100', 'days', 'period', 'date']), WAIT);
    });
});

describe('CouponCalendar — the rows of the period (GR-D36, GR-D37)', () => {
    /** The rows from June on, all on one page, with «a» on this day; the coupons up to 2026-11-28 are paid. */
    async function seen(to: string): Promise<void> {
        mount(monthly(to), {from: '2026-06-01', to});
        await waitFor(() => expect(pageIds()).toHaveLength(9), WAIT);
    }
    const saysInPeriod = (rowId: string) => rowEl(rowId)!.querySelector('td[data-column-id="date"] [data-in-period]')?.getAttribute('data-in-period') ?? null;
    const daysOf = (rowId: string) => Number(screen.getByTestId(`coupon-calendar-days-${rowId}`).getAttribute('data-days'));

    it.each([
        {name: 'the day before it', to: '2026-11-27', inside: 'false', next: true},
        {name: 'that same day', to: '2026-11-28', inside: 'true', next: true},
        {name: 'the day after it', to: '2026-11-29', inside: 'true', next: false},
    ])('a paid coupon, «a» $name: in the period $inside, «next» $next', async ({to, inside, next}) => {
        await seen(to);
        const row = id('2026-11-28');
        expect(saysInPeriod(row)).toBe(inside);
        expect(screen.queryByTestId(`coupon-calendar-next-pill-${row}`) !== null, 'the pill of «next»').toBe(next);
        expect(saysInPeriod(id('2026-10-28')), 'the one before').toBe('true');
        expect(saysInPeriod(id('2026-12-28')), 'the one after').toBe('false');
    });

    it('are the ones whose days are not after «a», and the row wears the state the table paints', async () => {
        await seen('2026-11-28');
        const said = Object.fromEntries(pageIds().map((rowId) => [rowId, saysInPeriod(rowId!)]));
        expect(new Set(Object.values(said)), 'both kinds are on the page').toEqual(new Set(['true', 'false']));
        expect(said).toEqual(Object.fromEntries(pageIds().map((rowId) => [rowId, String(daysOf(rowId!) <= 0)])));
        // The class is the contract with the stylesheet of `DataTableRow` (`DataTable.rowInPeriod.test.ts`)
        for (const rowId of pageIds()) expect(rowEl(rowId!)!.classList.contains('row-in-period'), rowId!).toBe(said[rowId!] === 'true');
    });

    it('a chosen one stays chosen, and in the period', async () => {
        await seen('2026-11-28');
        const target = id('2026-10-28');

        await fireEvent.click(rowEl(target)!);

        await waitFor(() => expect(rowEl(target)).toHaveAttribute('data-selected', 'true'), WAIT);
        expect(rowEl(target)).toHaveClass('row-in-period');
        expect(saysInPeriod(target)).toBe('true');
        expect(root()).toHaveAttribute('data-selected', target);
    });
});

describe('CouponCalendar — a zero coupon', () => {
    it('says it pays no coupon and lists no row', async () => {
        mount(zeroCoupon());
        await waitFor(() => expect(screen.getByTestId('coupon-calendar-zero')).toBeInTheDocument(), WAIT);
        expect(pageIds()).toEqual([]);
    });

    it('keeps the maturity on the chart: the chart is still drawn', async () => {
        mount(zeroCoupon());
        await firstDraw();
        expect(chartRoot()).toBeInTheDocument();
    });
});

describe('CouponCalendar — the legend', () => {
    const ENTRY = 'coupon-calendar-legend-';
    const entries = () => Array.from(screen.getByTestId('coupon-calendar-legend').querySelectorAll(`[data-testid^="${ENTRY}"]`)).map((entry) => entry.getAttribute('data-testid')!.slice(ENTRY.length));

    /** The words of a key, never the key itself: a key the catalogue lacks is a failure here, not a text. */
    function words(key: string): string {
        const text = get(_)(key);
        expect(text, `${key} is not in the catalogue`).not.toBe(key);
        return text;
    }

    it('names every sign of the chart, in their order', async () => {
        mount();
        await firstDraw();
        const KEYS = {
            paid: 'couponCalendar.legend.paid',
            expected: 'couponCalendar.state.expected',
            unknown: 'couponCalendar.toBeFixed',
            maturity: 'couponCalendar.legend.maturity',
            period: 'couponCalendar.legend.period',
        };
        expect(entries()).toEqual(Object.keys(KEYS));
        for (const [name, key] of Object.entries(KEYS)) expect(screen.getByTestId(`${ENTRY}${name}`), name).toHaveTextContent(words(key));
    });

    it('writes the period in lower case, as the words beside it: the class is the subject, no key of its own', async () => {
        mount();
        await firstDraw();
        const cased = entries().filter((name) => screen.getByTestId(`${ENTRY}${name}`).classList.contains('lowercase'));
        expect(cased).toEqual(['period']);
    });

    it('the chart names the period in the same words', async () => {
        mount(monthly(), {from: '2026-02-01', to: TODAY});
        const {option} = (await firstDraw()).setOptionCalls.at(-1)!;
        expect(drawCustomSeries(option, 'period', 900, 44).flatMap(({elements}) => wordsOf(elements))).toContain(words('couponCalendar.legend.period'));
    });
});

describe('GR-D31 — the tint of an expected coupon in the profile’s legend', () => {
    it('is the drawing’s own', async () => {
        mount();
        await firstDraw();
        const entry = screen.queryByTestId('coupon-calendar-legend-expected');
        expect(entry, 'the entry of the expected coupons').not.toBeNull();
        expect(Array.from(entry!.querySelectorAll<HTMLElement>('[aria-hidden="true"]')).map((sign) => sign.style.background)).toContain(EXPECTED_BACKGROUND);
    });
});
