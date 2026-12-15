// @vitest-environment jsdom
/**
 * PortfolioCouponsCard — «Calendario delle cedole» at the bottom of the «Panoramica» (plan PF, PF-C6).
 *
 * Pinned (all through `data-*` and test ids, no translated text, no pixel):
 * - it opens on «Per mese» (the bars, no lanes) and the switch brings the lanes («Per obbligazione») and takes the bars away;
 * - one selection: a row of the table chooses its month on the bars (and its tick on the lanes), a month chosen on the bars
 *   chooses all its rows, a second click chooses nothing; the root publishes it (`data-selected`, `data-month`);
 * - the table opens on the page of «next», and what a row says (days, state, parts, net) comes from the route;
 * - the notices under the table, the reference note, the summary;
 * - privacy: the personal amounts and the nominal are masked, the per 100 is public.
 *
 * How it is tested: the real card, the real table, the real chart components; only `echarts` is replaced by a recorder. A click
 * is delivered the way ECharts does: on a bar `{componentType: 'series', dataIndex}` (the position in the bars), on a lanes tick
 * `{componentType: 'series', seriesId: 'ticks', data: {tick: {id}}}`.
 *
 * THE ONE INTENDED RED, until `DataTable` can highlight several rows at once: «a month with two coupons highlights both rows in
 * the table». The other cases are red only because the card is a stub.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

type Listener = (params: unknown) => void;

interface FakeChart {
    dom: HTMLElement;
    isDisposed: () => boolean;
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
            dom,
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

import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {setRoleReader} from '$lib/theme/roleColors';
import {couponRowId} from './couponCalendar';
import {ALPHA, BETA, day, invented} from './portfolioCoupons.fixture';
import type {PortfolioCouponCalendar} from './portfolioCoupons';
import PortfolioCouponsCard from './PortfolioCouponsCard.svelte';

const WAIT = {timeout: 2_000};
const id = (asset: number, payDate: string) => couponRowId(asset, payDate);

/** The section with eight old coupons of Alpha: the table has two pages and «next» (Beta, 2026-12-20) is on the second. */
const long = () => invented({filler: 8});

function mount(calendar: PortfolioCouponCalendar = long()) {
    return render(PortfolioCouponsCard, {calendar});
}

const root = () => screen.getByTestId('portfolio-coupons');
const rowEl = (rowId: string) => document.querySelector(`[data-testid="portfolio-coupons-table"] tbody tr[data-row-id="${rowId}"]`) as HTMLElement | null;
const pageIds = () => Array.from(document.querySelectorAll('[data-testid="portfolio-coupons-table"] tbody tr[data-row-id]')).map((tr) => tr.getAttribute('data-row-id'));
const cell = (name: string, rowId: string) => screen.getByTestId(`portfolio-coupons-${name}-${rowId}`);
const digitsOf = (element: HTMLElement) => (element.textContent ?? '').replace(/\D/g, '');

/** The chart drawn inside the element with this test id, the latest one. */
function chartIn(testId: string): FakeChart {
    const inside = charts.filter((chart) => !chart.isDisposed() && chart.dom.closest(`[data-testid="${testId}"]`));
    if (!inside.length) throw new Error(`no live chart inside ${testId}`);
    return inside[inside.length - 1];
}

async function barsDrawn(): Promise<FakeChart> {
    await waitFor(() => expect(() => chartIn('portfolio-coupons-bars')).not.toThrow(), WAIT);
    return chartIn('portfolio-coupons-bars');
}

/** A click on a month of the bars, as ECharts delivers it: the position of the month among the section's months. */
function clickMonth(chart: FakeChart, calendar: PortfolioCouponCalendar, key: string): void {
    const index = (calendar.months ?? []).findIndex((entry) => `${entry.year}-${String(entry.month).padStart(2, '0')}` === key);
    if (index < 0) throw new Error(`no month ${key} in the section`);
    for (const listener of [...(chart.listeners.get('click') ?? [])]) listener({componentType: 'series', dataIndex: index});
}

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
    setPrivacyEnabled(false);
    setRoleReader(null);
});

describe('PortfolioCouponsCard — the two forms', () => {
    it('opens on «Per mese»: the bars are there, the lanes are not', async () => {
        mount();
        await waitFor(() => expect(root()).toHaveAttribute('data-form', 'months'), WAIT);
        expect(screen.getByTestId('portfolio-coupons-bars')).toBeInTheDocument();
        expect(screen.queryByTestId('portfolio-coupons-lanes')).toBeNull();
        expect(screen.getByTestId('portfolio-coupons-form-months')).toHaveAttribute('aria-pressed', 'true');
        expect(screen.getByTestId('portfolio-coupons-form-bonds')).toHaveAttribute('aria-pressed', 'false');
    });

    it('the switch brings the lanes and takes the bars away', async () => {
        mount();
        await fireEvent.click(screen.getByTestId('portfolio-coupons-form-bonds'));
        await waitFor(() => expect(root()).toHaveAttribute('data-form', 'bonds'), WAIT);
        expect(screen.getByTestId('portfolio-coupons-lanes')).toBeInTheDocument();
        expect(screen.queryByTestId('portfolio-coupons-bars')).toBeNull();
        expect(screen.getByTestId('portfolio-coupons-form-bonds')).toHaveAttribute('aria-pressed', 'true');
    });

    it('goes back to the bars', async () => {
        mount();
        await fireEvent.click(screen.getByTestId('portfolio-coupons-form-bonds'));
        await fireEvent.click(screen.getByTestId('portfolio-coupons-form-months'));
        await waitFor(() => expect(root()).toHaveAttribute('data-form', 'months'), WAIT);
        expect(screen.queryByTestId('portfolio-coupons-lanes')).toBeNull();
    });
});

describe('PortfolioCouponsCard — one selection', () => {
    it('starts with nothing chosen', async () => {
        mount();
        await barsDrawn();
        expect(root()).toHaveAttribute('data-selected', '');
        expect(root()).toHaveAttribute('data-month', '');
        expect(screen.getByTestId('portfolio-coupons-bars')).toHaveAttribute('data-selected', '');
    });

    it('a click on a row chooses it and its month on the bars; the second click chooses nothing', async () => {
        mount();
        await barsDrawn();
        const target = id(ALPHA, '2026-12-28');
        await waitFor(() => expect(rowEl(target)).not.toBeNull(), WAIT);

        await fireEvent.click(rowEl(target)!);

        await waitFor(() => expect(root()).toHaveAttribute('data-selected', target), WAIT);
        expect(root()).toHaveAttribute('data-month', '2026-12');
        expect(screen.getByTestId('portfolio-coupons-bars')).toHaveAttribute('data-selected', '2026-12');
        expect(rowEl(target)).toHaveAttribute('data-selected', 'true');

        await fireEvent.click(rowEl(target)!);

        await waitFor(() => expect(root()).toHaveAttribute('data-selected', ''), WAIT);
        expect(root()).toHaveAttribute('data-month', '');
        expect(screen.getByTestId('portfolio-coupons-bars')).toHaveAttribute('data-selected', '');
    });

    it('a month chosen on the bars chooses all its rows', async () => {
        const calendar = long();
        mount(calendar);
        const bars = await barsDrawn();

        clickMonth(bars, calendar, '2026-12');

        await waitFor(() => expect(root()).toHaveAttribute('data-month', '2026-12'), WAIT);
        expect(root()).toHaveAttribute('data-selected', [id(BETA, '2026-12-20'), id(ALPHA, '2026-12-28')].join(','));
        expect(screen.getByTestId('portfolio-coupons-bars')).toHaveAttribute('data-selected', '2026-12');
    });

    it('the second click on the chosen month chooses nothing', async () => {
        const calendar = long();
        mount(calendar);
        const bars = await barsDrawn();

        clickMonth(bars, calendar, '2026-12');
        await waitFor(() => expect(root()).toHaveAttribute('data-month', '2026-12'), WAIT);
        clickMonth(chartIn('portfolio-coupons-bars'), calendar, '2026-12');

        await waitFor(() => expect(root()).toHaveAttribute('data-month', ''), WAIT);
        expect(root()).toHaveAttribute('data-selected', '');
    });

    it('a month chosen on the bars chooses all its rows, in table order', async () => {
        const calendar = long();
        mount(calendar);
        const bars = await barsDrawn();

        clickMonth(bars, calendar, '2026-12');

        // The several rows are the card's choice; the table draws them as highlighted rows (the test below).
        await waitFor(() => expect(root()).toHaveAttribute('data-selected', `${id(BETA, '2026-12-20')},${id(ALPHA, '2026-12-28')}`), WAIT);
        expect(root()).toHaveAttribute('data-month', '2026-12');
    });

    it('a month with two coupons highlights both rows in the table', async () => {
        const calendar = long();
        mount(calendar);
        const bars = await barsDrawn();

        clickMonth(bars, calendar, '2026-11');

        await waitFor(() => expect(root()).toHaveAttribute('data-month', '2026-11'), WAIT);
        const one = id(ALPHA, '2026-11-28');
        const other = id(BETA, '2026-11-28');
        await waitFor(() => expect(rowEl(one)).not.toBeNull(), WAIT);
        expect(rowEl(one), 'the first coupon of the month').toHaveAttribute('data-highlighted', 'true');
        expect(rowEl(other), 'the second coupon of the month').toHaveAttribute('data-highlighted', 'true');
    });

    it('a row chosen with Enter chooses its month, as a click does (PF-D24)', async () => {
        mount();
        const target = id(ALPHA, '2026-12-28');
        await waitFor(() => expect(rowEl(target)).not.toBeNull(), WAIT);
        const entry = rowEl(target)!;

        expect(entry.tabIndex, 'a row is reached with Tab').toBe(0);
        entry.focus();
        await fireEvent.keyDown(entry, {key: 'Enter'});

        await waitFor(() => expect(root()).toHaveAttribute('data-selected', target), WAIT);
        expect(root()).toHaveAttribute('data-month', '2026-12');
    });

    /** Rows of the table marked selected, and rows marked highlighted: the table must agree with the card's choice. */
    const marked = (state: 'selected' | 'highlighted') => Array.from(document.querySelectorAll(`[data-testid="portfolio-coupons-table"] tbody tr[data-${state}="true"]`)).map((tr) => tr.getAttribute('data-row-id'));

    for (const how of ['click', 'Enter'] as const) {
        it(`a month of two coupons chosen, then one of its rows by ${how}: only that row stays, selected and not highlighted`, async () => {
            const calendar = long();
            mount(calendar);
            const bars = await barsDrawn();
            const one = id(ALPHA, '2026-11-28');
            const other = id(BETA, '2026-11-28');
            clickMonth(bars, calendar, '2026-11');
            await waitFor(() => expect(marked('highlighted').sort()).toEqual([one, other].sort()), WAIT);
            expect(marked('selected'), 'no single selection while a month is chosen').toEqual([]);

            if (how === 'click') await fireEvent.click(rowEl(one)!);
            else await fireEvent.keyDown(rowEl(one)!, {key: 'Enter'});

            await waitFor(() => expect(root()).toHaveAttribute('data-selected', one), WAIT);
            expect(root()).toHaveAttribute('data-month', '2026-11');
            await waitFor(() => expect(marked('selected')).toEqual([one]), WAIT);
            expect(marked('highlighted')).toEqual([]);
        });
    }

    it('a row chosen, then another month on the bars: its two rows highlighted, none left selected', async () => {
        // The row's own month is already the chosen bar, and a second click on it chooses nothing (the bars' rule).
        const calendar = long();
        mount(calendar);
        const bars = await barsDrawn();
        const chosen = id(ALPHA, '2026-12-28');
        const one = id(ALPHA, '2026-11-28');
        const other = id(BETA, '2026-11-28');
        await waitFor(() => expect(rowEl(chosen)).not.toBeNull(), WAIT);
        await fireEvent.click(rowEl(chosen)!);
        await waitFor(() => expect(marked('selected')).toEqual([chosen]), WAIT);

        clickMonth(bars, calendar, '2026-11');

        await waitFor(() => expect(root()).toHaveAttribute('data-month', '2026-11'), WAIT);
        expect(root().getAttribute('data-selected')?.split(',').sort()).toEqual([one, other].sort());
        await waitFor(() => expect(marked('selected')).toEqual([]), WAIT);
        expect(marked('highlighted').sort()).toEqual([one, other].sort());
    });

    it('a single chosen row is selected, not highlighted', async () => {
        mount();
        const target = id(ALPHA, '2026-12-28');
        await waitFor(() => expect(rowEl(target)).not.toBeNull(), WAIT);

        await fireEvent.click(rowEl(target)!);

        await waitFor(() => expect(rowEl(target)).toHaveAttribute('data-selected', 'true'), WAIT);
        expect(rowEl(target)).toHaveAttribute('data-highlighted', 'false');
    });

    it('on the lanes a row chosen in the table is the chosen tick', async () => {
        mount();
        await fireEvent.click(screen.getByTestId('portfolio-coupons-form-bonds'));
        const target = id(ALPHA, '2026-12-28');
        await waitFor(() => expect(rowEl(target)).not.toBeNull(), WAIT);

        await fireEvent.click(rowEl(target)!);

        await waitFor(() => expect(screen.getByTestId('portfolio-coupons-lanes')).toHaveAttribute('data-selected', target), WAIT);
        expect(root()).toHaveAttribute('data-selected', target);
    });

    it('on the lanes a tick chosen on the chart chooses its row and takes the table to its page', async () => {
        mount();
        await fireEvent.click(screen.getByTestId('portfolio-coupons-form-bonds'));
        await waitFor(() => expect(() => chartIn('portfolio-coupons-lanes')).not.toThrow(), WAIT);
        const far = id(ALPHA, '2025-08-10');
        expect(pageIds(), 'precondition: the table opened on the second page').not.toContain(far);

        clickTick(chartIn('portfolio-coupons-lanes'), far);

        await waitFor(() => expect(root()).toHaveAttribute('data-selected', far), WAIT);
        await waitFor(() => expect(pageIds()).toContain(far), WAIT);
        expect(root()).toHaveAttribute('data-month', '2025-08');
    });
});

describe('PortfolioCouponsCard — a new answer of the report', () => {
    it('keeps the table on the page the user moved to when «next» is the same row', async () => {
        const view = mount();
        await fireEvent.click(screen.getByTestId('portfolio-coupons-form-bonds'));
        await waitFor(() => expect(() => chartIn('portfolio-coupons-lanes')).not.toThrow(), WAIT);
        const far = id(ALPHA, '2025-08-10');
        clickTick(chartIn('portfolio-coupons-lanes'), far);
        await waitFor(() => expect(pageIds()).toContain(far), WAIT);

        // The same report, answered again (a refresh in the background): a new object, the same «next»
        await view.rerender({calendar: long()});

        await waitFor(() => expect(root()).toHaveAttribute('data-selected', far), WAIT);
        expect(pageIds(), 'the table stays where the user took it').toContain(far);
    });

    it('drops from the choice a row the new answer no longer has', async () => {
        const view = mount();
        const alpha = id(ALPHA, '2026-12-28');
        await waitFor(() => expect(rowEl(alpha)).not.toBeNull(), WAIT);
        await fireEvent.click(rowEl(alpha)!);
        await waitFor(() => expect(root()).toHaveAttribute('data-selected', alpha), WAIT);

        // A broker left out of the filter: its bond leaves the section
        const calendar = long();
        await view.rerender({calendar: {...calendar, bonds: (calendar.bonds ?? []).filter((bond) => bond.asset_id !== ALPHA)}});

        await waitFor(() => expect(root()).toHaveAttribute('data-selected', ''), WAIT);
        expect(root()).toHaveAttribute('data-month', '');
    });
});

describe('PortfolioCouponsCard — the table', () => {
    it('opens on the page of «next», not on the first', async () => {
        mount();
        const next = id(BETA, '2026-12-20');
        await waitFor(() => expect(pageIds()).toContain(next), WAIT);
        expect(pageIds()).not.toContain(id(ALPHA, '2025-08-10'));
    });

    it('draws the «next» pill on one row only: the next', async () => {
        mount();
        await waitFor(() => expect(screen.getByTestId(`portfolio-coupons-next-pill-${id(BETA, '2026-12-20')}`)).toBeInTheDocument(), WAIT);
        expect(document.querySelectorAll('[data-testid^="portfolio-coupons-next-pill-"]')).toHaveLength(1);
    });

    it('a row carries its days (negative once paid) and its state', async () => {
        mount();
        const notRecorded = id(ALPHA, '2026-11-28');
        const collected = id(BETA, '2026-11-28');
        const next = id(BETA, '2026-12-20');
        const expected = id(ALPHA, '2026-12-28');
        await waitFor(() => expect(rowEl(expected)).not.toBeNull(), WAIT);

        expect(cell('days', notRecorded)).toHaveAttribute('data-days', '-17');
        expect(cell('state', notRecorded)).toHaveAttribute('data-state', 'notRecorded');
        expect(cell('state', collected)).toHaveAttribute('data-state', 'collected');
        expect(cell('days', next)).toHaveAttribute('data-days', '5');
        expect(cell('state', next)).toHaveAttribute('data-state', 'expected');
        expect(cell('state', expected)).toHaveAttribute('data-state', 'expected');
    });

    it('a floating coupon with only its date: state dateOnly, per 100 not known', async () => {
        mount();
        const floating = id(BETA, '2027-03-31');
        await waitFor(() => expect(rowEl(floating)).not.toBeNull(), WAIT);
        expect(cell('state', floating)).toHaveAttribute('data-state', 'dateOnly');
        expect(cell('per100', floating)).toHaveAttribute('data-known', 'false');
    });

    it('a maturity day shows its coupon and its loyalty bonus apart', async () => {
        mount();
        const maturity = id(ALPHA, '2027-02-28');
        await waitFor(() => expect(rowEl(maturity)).not.toBeNull(), WAIT);
        expect(cell('per100', maturity)).toHaveAttribute('data-parts', 'coupon,loyalty_bonus');
        expect(cell('per100', maturity)).toHaveAttribute('data-known', 'true');
        expect(cell('per100', id(ALPHA, '2026-12-28'))).toHaveAttribute('data-parts', 'coupon');
    });

    it('the collected amount says when a net is shown under it', async () => {
        mount();
        const withNet = id(BETA, '2026-11-28');
        const withoutNet = id(ALPHA, '2026-11-28');
        await waitFor(() => expect(rowEl(withNet)).not.toBeNull(), WAIT);
        expect(cell('collected', withNet)).toHaveAttribute('data-net', 'true');
        expect(cell('collected', withoutNet)).not.toHaveAttribute('data-net', 'true');
    });

    it('has no row for a day the bond was not held', async () => {
        mount(invented());
        await waitFor(() => expect(rowEl(id(ALPHA, '2026-12-28'))).not.toBeNull(), WAIT);
        expect(pageIds()).not.toContain(id(BETA, '2026-02-28'));
        expect(pageIds(), 'every held day of the two bonds, all on one page').toHaveLength(9);
    });
});

describe('PortfolioCouponsCard — the summary', () => {
    it('names the next coupon: its day and its bond', async () => {
        mount();
        await waitFor(() => expect(screen.getByTestId('portfolio-coupons-next')).toHaveAttribute('data-day', '2026-12-20'), WAIT);
        expect(screen.getByTestId('portfolio-coupons-next')).toHaveAttribute('data-asset', String(BETA));
    });

    it('says how many coupons of the next 12 months are still to be fixed', async () => {
        mount();
        await waitFor(() => expect(screen.getByTestId('portfolio-coupons-next12')).toHaveAttribute('data-unknown', '1'), WAIT);
        expect(screen.getByTestId('portfolio-coupons-collected')).toBeInTheDocument();
    });

    it('has no reference note when «a» is today', async () => {
        mount();
        await barsDrawn();
        expect(screen.queryByTestId('portfolio-coupons-ref-note')).toBeNull();
    });

    it('has a reference note when «a» is not today', async () => {
        mount({...long(), period_to: '2026-06-15'});
        await waitFor(() => expect(screen.getByTestId('portfolio-coupons-ref-note')).toBeInTheDocument(), WAIT);
    });
});

describe('PortfolioCouponsCard — the notices under the table', () => {
    it('says which voices a bond without a calendar lacks, with a link to its profile', async () => {
        mount({...long(), without_calendar: [{asset_id: 3, name: 'Gamma Bond', missing: ['coupon_type', 'coupon_rate']}]});
        await waitFor(() => expect(screen.getByTestId('portfolio-coupons-without-3')).toBeInTheDocument(), WAIT);
        expect(screen.getByTestId('portfolio-coupons-without-3')).toHaveAttribute('data-missing', 'coupon_type,coupon_rate');
        expect(screen.getByTestId('portfolio-coupons-profile-link-3')).toHaveAttribute('href', '/assets/3?tab=profile');
    });

    it('says which bond’s amounts cannot be counted, the nominal among the reasons', async () => {
        const calendar = long();
        calendar.bonds = calendar.bonds!.map((bond) => (bond.asset_id === ALPHA ? {...bond, amounts_missing: ['nominal', 'coupon_rate']} : bond));
        mount(calendar);
        await waitFor(() => expect(screen.getByTestId(`portfolio-coupons-amounts-missing-${ALPHA}`)).toBeInTheDocument(), WAIT);
        expect(screen.getByTestId(`portfolio-coupons-amounts-missing-${ALPHA}`).getAttribute('data-missing')?.split(',')).toContain('nominal');
        expect(screen.queryByTestId(`portfolio-coupons-amounts-missing-${BETA}`)).toBeNull();
    });

    it('counts the incomes that found no coupon, and says nothing when none', async () => {
        const {unmount} = mount({...long(), unmatched_income: 4});
        await waitFor(() => expect(screen.getByTestId('portfolio-coupons-unmatched')).toHaveAttribute('data-count', '4'), WAIT);
        unmount();
        mount({...long(), unmatched_income: 0});
        await barsDrawn();
        expect(screen.queryByTestId('portfolio-coupons-unmatched')).toBeNull();
    });

    it('names the exchange rates that are missing, and says nothing when none', async () => {
        const {unmount} = mount({...long(), missing_fx_pairs: ['USD/EUR']});
        await waitFor(() => expect(screen.getByTestId('portfolio-coupons-fx-missing')).toBeInTheDocument(), WAIT);
        expect(screen.getByTestId('portfolio-coupons-fx-missing').getAttribute('data-pairs')?.split(',')).toContain('USD/EUR');
        unmount();
        mount({...long(), missing_fx_pairs: []});
        await barsDrawn();
        expect(screen.queryByTestId('portfolio-coupons-fx-missing')).toBeNull();
    });
});

/**
 * Privacy: what the holder owns is hidden (the nominal, the amounts expected and collected), what the bond is is not (the
 * per 100). Distinctive invented figures: no other number on screen shares their digits.
 */
describe('PortfolioCouponsCard — privacy', () => {
    function withAmounts(): PortfolioCouponCalendar {
        const calendar = long();
        calendar.bonds = calendar.bonds!.map((bond) => ({
            ...bond,
            payment_days: bond.payment_days!.map((entry) => {
                if (bond.asset_id === ALPHA && entry.pay_date === '2026-12-28') return day({...entry, nominal: '7654.30', expected: '8123.40', expected_report: '8123.40'});
                if (bond.asset_id === BETA && entry.pay_date === '2026-11-28') return day({...entry, collected: '6543.21', collected_net: '5432.10', collected_report: '6543.21', collected_net_report: '5432.10'});
                return entry;
            }),
        }));
        return calendar;
    }
    const expectedRow = id(ALPHA, '2026-12-28');
    const collectedRow = id(BETA, '2026-11-28');

    it('shows the amounts and the nominal with privacy off', async () => {
        mount(withAmounts());
        await waitFor(() => expect(rowEl(expectedRow)).not.toBeNull(), WAIT);
        expect(digitsOf(cell('expected', expectedRow))).toContain('8123');
        expect(digitsOf(cell('nominal', expectedRow))).toContain('7654');
        expect(digitsOf(cell('collected', collectedRow))).toContain('6543');
    });

    it('hides the amounts expected and collected, and the nominal, with privacy on; the per 100 stays', async () => {
        setPrivacyEnabled(true);
        mount(withAmounts());
        await waitFor(() => expect(rowEl(expectedRow)).not.toBeNull(), WAIT);
        expect(digitsOf(cell('expected', expectedRow))).not.toContain('8123');
        expect(digitsOf(cell('nominal', expectedRow))).not.toContain('7654');
        expect(digitsOf(cell('collected', collectedRow))).not.toContain('6543');
        expect(digitsOf(cell('collected', collectedRow)), 'the net under it is personal too').not.toContain('5432');
        expect(digitsOf(cell('per100', expectedRow)), 'the rate of the bond is public').toMatch(/2/);
    });
});
