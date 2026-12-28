// @vitest-environment jsdom
/**
 * PortfolioCouponsCard — «Calendario delle cedole» at the bottom of the «Panoramica» (plan PF, PF-C6).
 *
 * Pinned (all through `data-*` and test ids, no translated text, no pixel):
 * - it opens on «Per mese» (the bars, no lanes) and the switch brings the lanes («Per obbligazione») and takes the bars away;
 * - a click on a row (or Enter on it) opens the asset on its profile tab (`goto`) and chooses nothing;
 * - the only choice is made on the charts: a month on the bars chooses all its rows, a tick on the lanes its row, a second
 *   click chooses nothing; the chosen rows are highlighted (also when it is one), never «selected»; the root publishes the
 *   choice (`data-selected`, `data-month`);
 * - the table opens on the page of «next», and what a row says (days, state, parts, net) comes from the route;
 * - the state is a table badge (its variant per state), the bond is its icon and name (the icon from the asset catalogue);
 * - every column declares the width it keeps on a phone (real widths: the e2e spec); their order is date, bond, state, days,
 *   per 100, nominal, expected, collected (GR-D35), and none is kept in the browser: an old one would hide it;
 * - a row whose day is not after «a» is in the period, collected or not (GR-D36): its date cell says so (`data-in-period`), the
 *   row wears the state `DataTableRow` paints, a highlighted one stays highlighted; a swatch beside the table's title names
 *   the period, only when a row is in it;
 * - the notices under the table, the reference note, the summary (its bar and its next coupon: `CouponHeader.test.ts`), the
 *   legend of the form shown;
 * - the loyalty bonus says the nominal it is counted on when it is not the day's, zero included, and a bond whose interest
 *   start is missing for it says so in the page's own words (plan PF-C8): alone, that its coupons are counted and the bonus
 *   is not; with other reasons, that its amounts can't be counted, and every reason;
 * - privacy: the personal amounts and the nominals are masked, the per 100 is public.
 *
 * How it is tested: the real card, the real table, the real chart components; only `echarts` is replaced by a recorder. A click
 * is delivered the way ECharts does: on a bar `{componentType: 'series', dataIndex}` (the position in the bars), on a lanes tick
 * `{componentType: 'series', seriesId: 'ticks', data: {tick: {id}}}`.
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

const {gotoMock} = vi.hoisted(() => ({gotoMock: vi.fn(() => Promise.resolve())}));
vi.mock('$app/navigation', async (original) => ({...(await original<Record<string, unknown>>()), goto: gotoMock}));

import {get} from 'svelte/store';
import {_} from '$lib/i18n';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {drawCustomSeries, wordsOf} from '$test/customSeries';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {setRoleReader} from '$lib/theme/roleColors';
import {mergeAssets, resetAssetStore} from '$lib/stores/reference/assetStore';
import {getAssetTypeIconUrl} from '$lib/utils/assetTypes';
import {getUserStorageKey} from '$lib/utils/storage';
import {couponRowId} from './couponCalendar';
import {ALPHA, BETA, day, invented, seenFrom} from './portfolioCoupons.fixture';
import type {PortfolioCouponCalendar} from './portfolioCoupons';
import PortfolioCouponsCard from './PortfolioCouponsCard.svelte';

const WAIT = {timeout: 2_000};
const id = (asset: number, payDate: string) => couponRowId(asset, payDate);

/** GR-D31: what an expected coupon wears in the HTML, 28 % of its colour on the card, as `expectedBackground` writes it (`expectedTint.test.ts`). */
const EXPECTED_BACKGROUND = 'color-mix(in oklab, var(--lf-cat-stock) 28%, var(--lf-surface-card))';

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
/** The figures an element writes, each as its digits: «8,123.40 · 0» → ['812340', '0']. */
const figuresOf = (element: HTMLElement) => (element.textContent?.match(/\d(?:[\d.,\u00a0\u202f]*\d)?/g) ?? []).map((figure) => figure.replace(/\D/g, ''));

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

/** `calendar` with Alpha's maturity day (a coupon and a loyalty bonus) on this nominal, its bonus counted on this other. */
function withBonusOn(calendar: PortfolioCouponCalendar, dayNominal: string, bonusNominal: string | null): PortfolioCouponCalendar {
    return {
        ...calendar,
        bonds: calendar.bonds!.map((bond) => ({
            ...bond,
            payment_days: bond.payment_days!.map((entry) => {
                if (bond.asset_id !== ALPHA || entry.pay_date !== '2027-02-28') return entry;
                const parts = entry.parts!.map((part) => (part.kind === 'loyalty_bonus' ? {...part, nominal: bonusNominal} : part));
                return day({...entry, nominal: dayNominal, parts});
            }),
        })),
    };
}

/** The words of a key, never the key itself: a key the catalogue lacks is a failure here, not a text. */
function words(key: string): string {
    const text = get(_)(key);
    expect(text, `${key} is not in the catalogue`).not.toBe(key);
    return text;
}

/** What «your amounts can't be counted» says before its list of reasons. */
function amountsMissingLead(): string {
    const [lead] = get(_)('couponCalendar.mine.amountsMissing', {values: {missing: '§'}}).split('§');
    expect(lead.trim(), 'the sentence has words before its reasons').not.toBe('');
    expect(lead, 'not the raw key').not.toContain('couponCalendar.');
    return lead.trim();
}

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    charts.length = 0;
    gotoMock.mockClear();
    setRoleReader(null);
    Element.prototype.scrollIntoView = vi.fn() as unknown as Element['scrollIntoView'];
});

afterEach(() => {
    cleanup();
    setPrivacyEnabled(false);
    setRoleReader(null);
    resetAssetStore();
});

/** Ids of the rows the table marks selected, or highlighted. */
const marked = (state: 'selected' | 'highlighted') => Array.from(document.querySelectorAll(`[data-testid="portfolio-coupons-table"] tbody tr[data-${state}="true"]`)).map((tr) => tr.getAttribute('data-row-id'));

/** The lanes drawn, ready to take a click on a tick. */
async function lanesDrawn(): Promise<FakeChart> {
    await fireEvent.click(screen.getByTestId('portfolio-coupons-form-bonds'));
    await waitFor(() => expect(() => chartIn('portfolio-coupons-lanes')).not.toThrow(), WAIT);
    return chartIn('portfolio-coupons-lanes');
}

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

describe('PortfolioCouponsCard — the legend', () => {
    const ENTRY = 'portfolio-coupons-legend-';
    const entries = () => Array.from(screen.getByTestId('portfolio-coupons-legend').querySelectorAll(`[data-testid^="${ENTRY}"]`)).map((entry) => entry.getAttribute('data-testid')!.slice(ENTRY.length));

    it('names every piece of the bars, in their order', async () => {
        mount();
        await barsDrawn();
        expect(screen.getByTestId('portfolio-coupons-legend')).toHaveAttribute('data-form', 'months');
        expect(entries()).toEqual(['collected', 'notRecorded', 'expected', 'unknown']);
        for (const name of entries()) expect(screen.getByTestId(`${ENTRY}${name}`), name).toHaveTextContent(words(`couponCalendar.mine.legend.${name}`));
    });

    it('names every sign of the lanes, in their order', async () => {
        mount();
        await lanesDrawn();
        await waitFor(() => expect(screen.getByTestId('portfolio-coupons-legend')).toHaveAttribute('data-form', 'bonds'), WAIT);
        const KEYS = {
            collected: 'couponCalendar.mine.state.collected',
            expected: 'couponCalendar.mine.state.expected',
            notRecorded: 'couponCalendar.mine.state.notRecorded',
            unknown: 'couponCalendar.toBeFixed',
            maturity: 'couponCalendar.legend.maturity',
            held: 'couponCalendar.mine.legend.held',
            notHeld: 'couponCalendar.mine.legend.notHeld',
        };
        expect(entries()).toEqual(Object.keys(KEYS));
        for (const [name, key] of Object.entries(KEYS)) expect(screen.getByTestId(`${ENTRY}${name}`), name).toHaveTextContent(words(key));
    });

    it('the lanes name the period, in the words of the page', async () => {
        mount();
        const {option} = (await lanesDrawn()).setOptionCalls.at(-1)!;
        expect(drawCustomSeries(option, 'period', 900, 44).flatMap(({elements}) => wordsOf(elements))).toContain(words('couponCalendar.legend.period'));
    });

    it('follows the form shown', async () => {
        mount();
        await lanesDrawn();
        await waitFor(() => expect(screen.getByTestId('portfolio-coupons-legend')).toHaveAttribute('data-form', 'bonds'), WAIT);
        await fireEvent.click(screen.getByTestId('portfolio-coupons-form-months'));
        await waitFor(() => expect(screen.getByTestId('portfolio-coupons-legend')).toHaveAttribute('data-form', 'months'), WAIT);
    });
});

describe('GR-D31 — the tint of an expected coupon in the card’s legend', () => {
    it('is the drawing’s own, on the bars and on the lanes', async () => {
        mount();
        await barsDrawn();
        /** The backgrounds of the entry's sign. */
        const backgrounds = () => Array.from(screen.getByTestId('portfolio-coupons-legend-expected').querySelectorAll<HTMLElement>('[aria-hidden="true"]')).map((sign) => sign.style.background);
        expect(backgrounds(), 'by month').toContain(EXPECTED_BACKGROUND);

        await lanesDrawn();
        await waitFor(() => expect(screen.getByTestId('portfolio-coupons-legend')).toHaveAttribute('data-form', 'bonds'), WAIT);
        expect(backgrounds(), 'by bond').toContain(EXPECTED_BACKGROUND);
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

    for (const how of ['click', 'Enter'] as const) {
        it(`a row activated by ${how} opens the asset on its profile and chooses nothing`, async () => {
            mount();
            await barsDrawn();
            const target = id(ALPHA, '2026-12-28');
            await waitFor(() => expect(rowEl(target)).not.toBeNull(), WAIT);
            const entry = rowEl(target)!;
            expect(entry.tabIndex, 'a row is reached with Tab').toBe(0);

            if (how === 'click') await fireEvent.click(entry);
            else {
                entry.focus();
                await fireEvent.keyDown(entry, {key: 'Enter'});
            }

            await waitFor(() => expect(gotoMock).toHaveBeenCalledWith(`/assets/${ALPHA}?tab=profile`), WAIT);
            expect(gotoMock).toHaveBeenCalledTimes(1);
            expect(root()).toHaveAttribute('data-selected', '');
            expect(root()).toHaveAttribute('data-month', '');
            expect(screen.getByTestId('portfolio-coupons-bars')).toHaveAttribute('data-selected', '');
            expect(marked('selected')).toEqual([]);
            expect(marked('highlighted')).toEqual([]);
        });

        it(`a month chosen, then one of its rows activated by ${how}: the choice stays as it was`, async () => {
            const calendar = long();
            mount(calendar);
            const bars = await barsDrawn();
            const one = id(ALPHA, '2026-11-28');
            const other = id(BETA, '2026-11-28');
            clickMonth(bars, calendar, '2026-11');
            await waitFor(() => expect(marked('highlighted').sort()).toEqual([one, other].sort()), WAIT);
            const chosen = root().getAttribute('data-selected')!;

            if (how === 'click') await fireEvent.click(rowEl(other)!);
            else await fireEvent.keyDown(rowEl(other)!, {key: 'Enter'});

            await waitFor(() => expect(gotoMock).toHaveBeenCalledWith(`/assets/${BETA}?tab=profile`), WAIT);
            expect(root()).toHaveAttribute('data-selected', chosen);
            expect(root()).toHaveAttribute('data-month', '2026-11');
            expect(marked('highlighted').sort()).toEqual([one, other].sort());
            expect(marked('selected')).toEqual([]);
        });
    }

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

    it('a month with two coupons highlights both rows in the table, neither selected', async () => {
        const calendar = long();
        mount(calendar);
        const bars = await barsDrawn();

        clickMonth(bars, calendar, '2026-11');

        await waitFor(() => expect(root()).toHaveAttribute('data-month', '2026-11'), WAIT);
        const both = [id(ALPHA, '2026-11-28'), id(BETA, '2026-11-28')].sort();
        await waitFor(() => expect(marked('highlighted').sort()).toEqual(both), WAIT);
        expect(marked('selected')).toEqual([]);
    });

    it('a month with one coupon highlights its row, it does not select it', async () => {
        const calendar = long();
        mount(calendar);
        const bars = await barsDrawn();

        clickMonth(bars, calendar, '2027-02');

        const only = id(ALPHA, '2027-02-28');
        await waitFor(() => expect(marked('highlighted')).toEqual([only]), WAIT);
        expect(root()).toHaveAttribute('data-selected', only);
        expect(marked('selected')).toEqual([]);
    });

    it('a month chosen on the bars is the chosen ticks on the lanes', async () => {
        const calendar = long();
        mount(calendar);
        const bars = await barsDrawn();
        clickMonth(bars, calendar, '2026-12');
        const both = `${id(BETA, '2026-12-20')},${id(ALPHA, '2026-12-28')}`;
        await waitFor(() => expect(root()).toHaveAttribute('data-selected', both), WAIT);

        await fireEvent.click(screen.getByTestId('portfolio-coupons-form-bonds'));

        await waitFor(() => expect(screen.getByTestId('portfolio-coupons-lanes')).toHaveAttribute('data-selected', both), WAIT);
    });

    it('a tick chosen on the lanes highlights its row, takes the table to its page, and a second click clears it', async () => {
        mount();
        const lanes = await lanesDrawn();
        const far = id(ALPHA, '2025-08-10');
        expect(pageIds(), 'precondition: the table opened on the second page').not.toContain(far);

        clickTick(lanes, far);

        await waitFor(() => expect(marked('highlighted')).toEqual([far]), WAIT);
        expect(marked('selected')).toEqual([]);
        expect(root()).toHaveAttribute('data-selected', far);
        expect(root()).toHaveAttribute('data-month', '2025-08');
        expect(screen.getByTestId('portfolio-coupons-lanes')).toHaveAttribute('data-selected', far);

        clickTick(chartIn('portfolio-coupons-lanes'), far);

        await waitFor(() => expect(root()).toHaveAttribute('data-selected', ''), WAIT);
        expect(root()).toHaveAttribute('data-month', '');
        expect(marked('highlighted')).toEqual([]);
        expect(gotoMock, 'the charts never navigate').not.toHaveBeenCalled();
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
        clickTick(await lanesDrawn(), alpha);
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

    for (const [name, bonusNominal, digits] of [
        ['a part of the nominal', '4321.00', '4321'],
        ['no nominal at all: a zero is said', '0', '0'],
    ] as const) {
        it(`the loyalty bonus says the nominal it is counted on when it is not the day’s: ${name}`, async () => {
            mount(withBonusOn(long(), '9876.00', bonusNominal));
            const maturity = id(ALPHA, '2027-02-28');
            await waitFor(() => expect(rowEl(maturity)).not.toBeNull(), WAIT);

            expect(figuresOf(cell('loyalty-nominal', maturity))).toContain(digits);
            expect(cell('per100', maturity)).toContainElement(cell('loyalty-nominal', maturity));
            expect(digitsOf(cell('nominal', maturity)), 'the day’s own nominal stays in its column').toBe('9876');
            expect(document.querySelectorAll('[data-testid^="portfolio-coupons-loyalty-nominal-"]'), 'on no other row').toHaveLength(1);
        });
    }

    for (const [name, bonusNominal] of [
        ['it is the day’s', '9876'],
        ['the bonus has none', null],
    ] as const) {
        it(`the loyalty bonus names no nominal when ${name}`, async () => {
            mount(withBonusOn(long(), '9876.00', bonusNominal));
            const maturity = id(ALPHA, '2027-02-28');
            await waitFor(() => expect(rowEl(maturity)).not.toBeNull(), WAIT);

            expect(cell('per100', maturity), 'precondition: the bonus is on the row').toHaveAttribute('data-parts', 'coupon,loyalty_bonus');
            expect(document.querySelectorAll('[data-testid^="portfolio-coupons-loyalty-nominal-"]')).toHaveLength(0);
        });
    }

    it('the collected amount says when a net is shown under it', async () => {
        mount();
        const withNet = id(BETA, '2026-11-28');
        const withoutNet = id(ALPHA, '2026-11-28');
        await waitFor(() => expect(rowEl(withNet)).not.toBeNull(), WAIT);
        expect(cell('collected', withNet)).toHaveAttribute('data-net', 'true');
        expect(cell('collected', withoutNet)).not.toHaveAttribute('data-net', 'true');
    });

    it('draws the state as a table badge, its variant saying how good the news is', async () => {
        mount();
        const cases = [
            [id(BETA, '2026-11-28'), 'collected', 'success'],
            [id(ALPHA, '2026-11-28'), 'notRecorded', 'warning'],
            [id(BETA, '2026-12-20'), 'expected', 'info'],
            [id(BETA, '2027-03-31'), 'dateOnly', 'default'],
        ] as const;
        await waitFor(() => expect(rowEl(cases[3][0])).not.toBeNull(), WAIT);
        for (const [rowId, state, variant] of cases) {
            expect(cell('state', rowId)).toHaveAttribute('data-state', state);
            expect(cell('state', rowId).querySelector('[data-badge-variant]'), state).toHaveAttribute('data-badge-variant', variant);
        }
    });

    it('draws the bond with its icon and name: the catalogue’s icon, the bond type’s when the catalogue has none', async () => {
        mount();
        const alpha = id(ALPHA, '2026-12-28');
        const beta = id(BETA, '2026-12-20');
        await waitFor(() => expect(rowEl(alpha)).not.toBeNull(), WAIT);
        const icon = (rowId: string) => cell('asset', rowId).querySelector('img')?.getAttribute('src');
        expect(icon(alpha), 'not in the catalogue yet').toBe(getAssetTypeIconUrl('BOND'));
        expect(cell('asset', alpha)).toHaveTextContent('Alpha Bond');

        // The catalogue arrives after the table is drawn: the icon follows it
        mergeAssets([{id: ALPHA, display_name: 'Alpha Bond', currency: 'EUR', asset_type: 'BOND', icon_url: '/invented/alpha.png'}]);

        await waitFor(() => expect(icon(alpha)).toBe('/invented/alpha.png'), WAIT);
        expect(icon(beta), 'another bond keeps the type’s icon').toBe(getAssetTypeIconUrl('BOND'));
    });

    it('takes the icon of the catalogue’s asset type when the asset has no icon of its own', async () => {
        mergeAssets([{id: ALPHA, display_name: 'Alpha Bond', currency: 'EUR', asset_type: 'ETF', icon_url: null}]);
        mount();
        const alpha = id(ALPHA, '2026-12-28');
        await waitFor(() => expect(rowEl(alpha)).not.toBeNull(), WAIT);
        expect(getAssetTypeIconUrl('ETF'), 'precondition: the two types have different icons').not.toBe(getAssetTypeIconUrl('BOND'));
        expect(cell('asset', alpha).querySelector('img')).toHaveAttribute('src', getAssetTypeIconUrl('ETF'));
    });

    it('every column declares the width it keeps on a phone', async () => {
        mount();
        await waitFor(() => expect(rowEl(id(ALPHA, '2026-12-28'))).not.toBeNull(), WAIT);
        for (const column of ['date', 'days', 'bond', 'per100', 'nominal', 'expected', 'collected', 'state']) {
            // 60 px is the table's default for a column that declares none
            expect(parseInt(screen.getByTestId(`dt-header-${column}`).style.minWidth, 10), column).toBeGreaterThan(60);
        }
    });

    it('has no row for a day the bond was not held', async () => {
        mount(invented());
        await waitFor(() => expect(rowEl(id(ALPHA, '2026-12-28'))).not.toBeNull(), WAIT);
        expect(pageIds()).not.toContain(id(BETA, '2026-02-28'));
        expect(pageIds(), 'every held day of the two bonds, all on one page').toHaveLength(9);
    });
});

describe('PortfolioCouponsCard — the order of the columns (GR-D35)', () => {
    afterEach(() => vi.unstubAllGlobals());

    const COLUMNS = ['date', 'bond', 'state', 'days', 'per100', 'nominal', 'expected', 'collected'];
    const ORDER_KEY = 'dataTable_portfolio-coupons-table_columnOrder';
    const headers = () => Array.from(document.querySelectorAll('[data-testid="portfolio-coupons-table"] th[data-testid^="dt-header-"]')).map((th) => th.getAttribute('data-testid')!.slice('dt-header-'.length));

    it('is which coupon and how it went, then the days and the amounts, in the head and in the rows', async () => {
        mount();
        const target = id(ALPHA, '2026-12-28');
        await waitFor(() => expect(rowEl(target)).not.toBeNull(), WAIT);
        expect(headers()).toEqual(COLUMNS);
        expect(Array.from(rowEl(target)!.querySelectorAll('td[data-column-id]')).map((td) => td.getAttribute('data-column-id'))).toEqual(COLUMNS);
    });

    it('is not kept in the browser by opening the table: a saved one would win over the next', async () => {
        // The tests' jsdom has no `localStorage` (see `L4WhatIf.test.ts`), and the table goes on without one: a stand-in, for this case
        const stored = new Map<string, string>();
        vi.stubGlobal('localStorage', {getItem: (key: string) => stored.get(key) ?? null, setItem: (key: string, value: string) => void stored.set(key, value), removeItem: (key: string) => void stored.delete(key)});
        mount();
        await waitFor(() => expect(rowEl(id(ALPHA, '2026-12-28'))).not.toBeNull(), WAIT);
        expect([...stored.keys()].filter((key) => key.includes('columnOrder'))).toEqual([]);

        // Control: that is the key a saved order is read from, and it does win
        cleanup();
        const old = [...COLUMNS].sort();
        stored.set(getUserStorageKey(ORDER_KEY), JSON.stringify(old));
        mount();
        await waitFor(() => expect(headers()).toEqual(old), WAIT);
    });
});

describe('PortfolioCouponsCard — the rows of the period (GR-D36, GR-D37)', () => {
    /** The section with «a» on this day: nine rows, all on one page. */
    async function seen(calendar: PortfolioCouponCalendar): Promise<void> {
        mount(calendar);
        await waitFor(() => expect(pageIds()).toHaveLength(9), WAIT);
    }
    const saysInPeriod = (rowId: string) => rowEl(rowId)!.querySelector('td[data-column-id="date"] [data-in-period]')?.getAttribute('data-in-period') ?? null;

    it.each([
        {name: 'the day before it', to: '2026-11-27', inside: 'false', next: true},
        {name: 'that same day', to: '2026-11-28', inside: 'true', next: true},
        {name: 'the day after it', to: '2026-11-29', inside: 'true', next: false},
    ])('a coupon collected before today, «a» $name: in the period $inside, «next» $next', async ({to, inside, next}) => {
        await seen(seenFrom(invented(), to));
        const row = id(BETA, '2026-11-28');
        expect(cell('state', row), 'precondition: collected, whatever «a» is').toHaveAttribute('data-state', 'collected');
        expect(saysInPeriod(row)).toBe(inside);
        expect(screen.queryByTestId(`portfolio-coupons-next-pill-${row}`) !== null, 'the pill of «next»').toBe(next);
        expect(saysInPeriod(id(BETA, '2026-06-28')), 'the one before').toBe('true');
        expect(saysInPeriod(id(BETA, '2026-12-20')), 'the one after').toBe('false');
    });

    it('are the ones whose days are not after «a», and the row wears the state the table paints', async () => {
        await seen(seenFrom(invented(), '2026-11-28'));
        const ids = pageIds() as string[];
        const said = Object.fromEntries(ids.map((rowId) => [rowId, saysInPeriod(rowId)]));
        expect(new Set(Object.values(said)), 'both kinds are on the page').toEqual(new Set(['true', 'false']));
        expect(said).toEqual(Object.fromEntries(ids.map((rowId) => [rowId, String(Number(cell('days', rowId).getAttribute('data-days')) <= 0)])));
        // The class is the contract with the stylesheet of `DataTableRow` (`DataTable.rowInPeriod.test.ts`)
        for (const rowId of ids) expect(rowEl(rowId)!.classList.contains('row-in-period'), rowId).toBe(said[rowId] === 'true');
    });

    it('a month chosen on the bars highlights its rows inside the period too', async () => {
        const calendar = invented();
        await seen(calendar);
        clickMonth(await barsDrawn(), calendar, '2026-11');

        const both = [id(ALPHA, '2026-11-28'), id(BETA, '2026-11-28')];
        await waitFor(() => expect(marked('highlighted').sort()).toEqual([...both].sort()), WAIT);
        for (const rowId of both) {
            expect(saysInPeriod(rowId), rowId).toBe('true');
            expect(rowEl(rowId), rowId).toHaveClass('row-in-period');
        }
    });

    describe('the swatch beside the title', () => {
        const swatch = () => screen.queryByTestId('portfolio-coupons-table-period');

        it('names the period in the words of the chart, whatever form is shown', async () => {
            await seen(invented());
            expect(swatch(), 'by month, a form that does not draw the period').not.toBeNull();
            expect(swatch()).toHaveTextContent(words('couponCalendar.legend.period'));
            expect(swatch(), 'a label by itself keeps its capital').not.toHaveClass('lowercase');
            await lanesDrawn();
            expect(swatch(), 'by bond').not.toBeNull();
        });

        it('is there with one row alone in the period, the one on «a»', async () => {
            const calendar = {...seenFrom(invented(), '2026-12-20'), period_from: '2026-12-20'};
            mount(calendar);
            await waitFor(() => expect(rowEl(id(BETA, '2026-12-20'))).not.toBeNull(), WAIT);
            expect((pageIds() as string[]).filter((rowId) => Number(cell('days', rowId).getAttribute('data-days')) <= 0)).toEqual([id(BETA, '2026-12-20')]);
            expect(swatch()).not.toBeNull();
        });

        it('is not there when no row is in the period, and comes and goes with the answer', async () => {
            const none = {...invented(), period_from: '2026-12-01'};
            const view = mount(none);
            await waitFor(() => expect(pageIds().length).toBeGreaterThan(0), WAIT);
            for (const rowId of pageIds() as string[]) expect(saysInPeriod(rowId), rowId).toBe('false');
            expect(swatch()).toBeNull();

            await view.rerender({calendar: invented()});
            await waitFor(() => expect(swatch()).not.toBeNull(), WAIT);
            await view.rerender({calendar: none});
            await waitFor(() => expect(swatch()).toBeNull(), WAIT);
        });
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

    it('draws the header’s bar and the next coupon’s amount from the section it is given', async () => {
        const calendar = long();
        mount({...calendar, next_12_months: {expected: '120.00', collected: '60.00', unknown: 0}});
        await waitFor(() => expect(screen.getByTestId('portfolio-coupons-bar-already')).toHaveAttribute('data-share', '0.500'), WAIT);
        expect(root()).toContainElement(screen.getByTestId('portfolio-coupons-bar'));
        expect(screen.getByTestId('portfolio-coupons-next-amount')).toHaveAttribute('data-amount', 'known');
        expect(screen.getByTestId('portfolio-coupons-not-recorded')).toHaveAttribute('data-count', '1');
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

    it('says in its own words that the interest start is missing for the loyalty bonus, with a link to the profile', async () => {
        const calendar = long();
        calendar.bonds = calendar.bonds!.map((bond) => (bond.asset_id === ALPHA ? {...bond, amounts_missing: ['nominal', 'loyalty_interest_start']} : bond));
        mount(calendar);
        await waitFor(() => expect(screen.getByTestId(`portfolio-coupons-amounts-missing-${ALPHA}`)).toBeInTheDocument(), WAIT);
        const notice = screen.getByTestId(`portfolio-coupons-amounts-missing-${ALPHA}`);

        expect(notice).toHaveAttribute('data-missing', 'nominal,loyalty_interest_start');
        expect(notice.textContent, 'no profile voice has this name: its raw key would show').not.toContain('assets.profile.voices.');
        expect(notice).toHaveTextContent(words('couponCalendar.mine.loyaltyStartVoice'));
        expect(notice, 'the other reasons keep their words').toHaveTextContent(words('couponCalendar.mine.nominalVoice'));
        expect(screen.getByTestId(`portfolio-coupons-profile-link-${ALPHA}`)).toHaveAttribute('href', `/assets/${ALPHA}?tab=profile`);
        expect(notice, 'its amounts cannot be counted').toHaveTextContent(amountsMissingLead());
        expect(notice, 'not only the bonus').not.toHaveTextContent(words('couponCalendar.mine.loyaltyNotCounted'));
    });

    it('says that only the loyalty bonus is not counted when the interest start is all that is missing', async () => {
        const calendar = long();
        calendar.bonds = calendar.bonds!.map((bond) => (bond.asset_id === ALPHA ? {...bond, amounts_missing: ['loyalty_interest_start']} : bond));
        mount(calendar);
        await waitFor(() => expect(screen.getByTestId(`portfolio-coupons-amounts-missing-${ALPHA}`)).toBeInTheDocument(), WAIT);
        const notice = screen.getByTestId(`portfolio-coupons-amounts-missing-${ALPHA}`);

        expect(notice).toHaveAttribute('data-missing', 'loyalty_interest_start');
        expect(screen.getByTestId(`portfolio-coupons-profile-link-${ALPHA}`)).toHaveAttribute('href', `/assets/${ALPHA}?tab=profile`);
        expect(notice, 'its coupons are counted').not.toHaveTextContent(amountsMissingLead());
        expect(notice).not.toHaveTextContent(words('couponCalendar.mine.loyaltyStartVoice'));
        expect(notice.textContent, 'no raw key').not.toMatch(/couponCalendar\.|assets\.profile\.voices\./);
        expect(notice).toHaveTextContent(words('couponCalendar.mine.loyaltyNotCounted'));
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
 * Privacy: what the holder owns is hidden (the nominal, the loyalty bonus's too, the amounts expected and collected), what
 * the bond is is not (the per 100). Distinctive invented figures: no other number on screen shares their digits.
 */
describe('PortfolioCouponsCard — privacy', () => {
    function withAmounts(): PortfolioCouponCalendar {
        const calendar = withBonusOn(long(), '9876.50', '3456.70');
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
    const bonusRow = id(ALPHA, '2027-02-28');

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

    it('shows the nominal the loyalty bonus is counted on with privacy off', async () => {
        mount(withAmounts());
        await waitFor(() => expect(rowEl(bonusRow)).not.toBeNull(), WAIT);
        expect(digitsOf(cell('loyalty-nominal', bonusRow))).toContain('3456');
    });

    it('hides the nominal the loyalty bonus is counted on with privacy on: its place stays, the figure goes', async () => {
        setPrivacyEnabled(true);
        mount(withAmounts());
        await waitFor(() => expect(rowEl(bonusRow)).not.toBeNull(), WAIT);
        expect(digitsOf(cell('loyalty-nominal', bonusRow))).not.toContain('3456');
        expect(digitsOf(cell('nominal', bonusRow))).not.toContain('9876');
        expect(cell('per100', bonusRow).textContent, 'nowhere else in the cell').not.toMatch(/3\D?456/);
    });

    it('hides it on a table already drawn, when privacy is switched on', async () => {
        mount(withAmounts());
        await waitFor(() => expect(rowEl(bonusRow)).not.toBeNull(), WAIT);
        expect(digitsOf(cell('loyalty-nominal', bonusRow))).toContain('3456');

        setPrivacyEnabled(true);

        await waitFor(() => expect(digitsOf(cell('loyalty-nominal', bonusRow))).not.toContain('3456'), WAIT);
    });
});
