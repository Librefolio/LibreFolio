// @vitest-environment jsdom
/**
 * A chosen badge stays true after midnight: the page is left open, the day changes, and «1Y» is a year back from the
 * new day. Dates picked by hand are not a choice of «until today», even when they ended there: they never move.
 *
 * The real picker over the real controller and store, bound as the pages bind them (`RollingPeriodHarness`), and the
 * browser's clock moved on. The last describe reads the sources: every page that shows the shared period follows the day.
 */
import {readdirSync, readFileSync} from 'node:fs';
import {join} from 'node:path';
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {tick} from 'svelte';
import {fireEvent, render, screen, setupI18n} from '$test/component';
import RollingPeriodHarness from '$test/harness/RollingPeriodHarness.svelte';
import {getEnd, getPeriodChoice, getStart, resetDateRange, setDateRange} from '$lib/stores/dateRangeStore.svelte';
import type {DateRangeController} from './dateRangeController.svelte';

const loads = vi.fn();
let page: DateRangeController;

function open() {
    const view = render(RollingPeriodHarness, {props: {onperiod: loads, onready: (controller: DateRangeController) => (page = controller)}});
    loads.mockClear();
    return view;
}
const at = (day: string, time = '10:00:00') => vi.setSystemTime(new Date(`${day}T${time}`));
/** The user comes back to the tab. */
async function seenAgain() {
    document.dispatchEvent(new Event('visibilitychange'));
    await tick();
}
const badge = (key: string) => screen.getByTestId(`date-preset-${key.toLowerCase()}`);
const lit = (key: string) => badge(key).getAttribute('aria-pressed') === 'true';
const field = (which: 'start' | 'end') => screen.getByTestId<HTMLInputElement>(`date-range-input-${which}`);

beforeAll(() => setupI18n());
beforeEach(() => {
    vi.useFakeTimers({toFake: ['Date', 'setTimeout', 'clearTimeout']});
    at('2026-12-29');
    resetDateRange();
});
afterEach(() => vi.useRealTimers());

describe('a badge, and midnight passes', () => {
    it('1Y: seen again the next day, it ends on the new day and is still lit', async () => {
        open();
        await fireEvent.click(badge('1Y'));
        expect(loads).toHaveBeenLastCalledWith('2025-12-29', '2026-12-29');
        loads.mockClear();

        at('2026-12-30');
        await seenAgain();

        expect([field('start').value, field('end').value]).toEqual(['2025-12-30', '2026-12-30']);
        expect(lit('1Y')).toBe(true);
        expect([page.start, page.end]).toEqual(['2025-12-30', '2026-12-30']);
        expect([getStart(), getEnd()]).toEqual(['2025-12-30', '2026-12-30']);
        expect(loads.mock.calls).toEqual([['2025-12-30', '2026-12-30']]);
    });

    it('the period the page opens on, that nobody touched, moves too', async () => {
        open();
        expect(lit('3M')).toBe(true);
        at('2026-12-30');
        await seenAgain();
        expect(field('end').value).toBe('2026-12-30');
        expect(lit('3M')).toBe(true);
    });

    it('with the page on screen, at midnight by itself', async () => {
        open();
        at('2026-12-29', '23:59:50');
        await fireEvent.click(badge('1W'));
        loads.mockClear();
        vi.advanceTimersByTime(61_000);
        expect(loads.mock.calls).toEqual([['2026-12-23', '2026-12-30']]);
    });

    it('«All» ends on the new day, without looking for its first day again', async () => {
        open();
        await fireEvent.click(badge('MAX'));
        page.markMaxResolved('2019-05-02');
        loads.mockClear();

        at('2026-12-30');
        await seenAgain();

        expect([page.start, page.end, page.isMaxPending]).toEqual(['2019-05-02', '2026-12-30', false]);
        expect(lit('MAX')).toBe(true);
        expect(loads.mock.calls).toEqual([['min', 'max']]);
    });

    it('a period of one’s own keeps its length, and its badge on the page opened next', async () => {
        const first = open();
        page.customWindow = {amount: 45, granularity: 'days'};
        page.activePreset = 'custom';
        page.onDateRangeChange('2026-11-14', '2026-12-29');
        first.unmount();

        at('2026-12-30');
        open();
        expect([page.start, page.end]).toEqual(['2026-11-15', '2026-12-30']);
        expect(page.activePreset).toBe('custom');
        expect(getPeriodChoice()).toEqual({amount: 45, granularity: 'days'});
    });

    it('the picker says which length of one’s own was chosen', async () => {
        open();
        await fireEvent.click(screen.getByTestId('date-preset-custom'));
        await tick();
        expect(getPeriodChoice()).toEqual({amount: 3, granularity: 'years'});
        at('2026-12-30');
        await seenAgain();
        expect([page.start, page.end]).toEqual(['2023-12-30', '2026-12-30']);
    });

    it('nothing is asked again while the day is the same', async () => {
        open();
        await fireEvent.click(badge('1Y'));
        loads.mockClear();
        await seenAgain();
        window.dispatchEvent(new Event('focus'));
        vi.advanceTimersByTime(5 * 60_000);
        expect(loads).not.toHaveBeenCalled();
    });

    it('a page that was left does not follow the day any more', async () => {
        const view = open();
        view.unmount();
        at('2026-12-30');
        await seenAgain();
        expect(loads).not.toHaveBeenCalled();
    });
});

describe('dates that are nobody’s badge', () => {
    it('picked by hand, a year up to that day: they stay', async () => {
        setDateRange('2025-12-29', '2026-12-29');
        open();
        at('2026-12-30');
        await seenAgain();
        expect([field('start').value, field('end').value]).toEqual(['2025-12-29', '2026-12-29']);
        expect(loads).not.toHaveBeenCalled();
    });

    it('typed over a badge: they stay', async () => {
        open();
        await fireEvent.click(badge('1Y'));
        await fireEvent.focus(field('start'));
        await fireEvent.input(field('start'), {target: {value: '2026-02-03'}});
        await fireEvent.keyDown(field('start'), {key: 'Enter'});
        expect([page.start, page.end]).toEqual(['2026-02-03', '2026-12-29']);
        at('2026-12-30');
        await seenAgain();
        expect([page.start, page.end]).toEqual(['2026-02-03', '2026-12-29']);
    });

    it('set by the page over a badge (the laboratory’s common period, a save that widened it): they stay', async () => {
        open();
        await fireEvent.click(badge('1Y'));
        page.activePreset = null;
        page.onDateRangeChange('2026-01-01', '2026-12-29');
        await tick();
        at('2026-12-30');
        await seenAgain();
        expect([page.start, page.end]).toEqual(['2026-01-01', '2026-12-29']);

        await fireEvent.click(badge('1Y'));
        page.widen('2020-01-01', '2026-12-30');
        page.activePreset = null;
        at('2026-12-31');
        await seenAgain();
        expect([page.start, page.end]).toEqual(['2020-01-01', '2026-12-30']);
    });

    it('a date half typed is not taken away; left as it was, the badge moves at the next look at the clock', async () => {
        open();
        await fireEvent.click(badge('1Y'));
        loads.mockClear();
        await fireEvent.focus(field('start'));
        await fireEvent.input(field('start'), {target: {value: '2026-0'}});
        at('2026-12-30');
        await seenAgain();
        expect(field('start').value).toBe('2026-0');
        expect(loads).not.toHaveBeenCalled();

        await fireEvent.keyDown(field('start'), {key: 'Escape'});
        vi.advanceTimersByTime(60_000);
        await tick();
        expect(loads.mock.calls).toEqual([['2025-12-30', '2026-12-30']]);
    });
});

describe('every page with the shared period follows the day', () => {
    const files = readdirSync('src', {recursive: true, encoding: 'utf8'}).filter((file) => file.endsWith('.svelte') && !file.startsWith('__tests__'));
    const pages = files.map((file) => ({file, source: readFileSync(join('src', file), 'utf8')})).filter(({source}) => source.includes('= createDateRangeController('));
    const pickers = files.map((file) => ({file, source: readFileSync(join('src', file), 'utf8')})).filter(({source}) => /bind:activePreset=\{dateRange/.test(source));

    it('finds the pages and their pickers', () => {
        expect(pages.length).toBeGreaterThanOrEqual(5);
        expect(pickers.length).toBe(pages.length);
    });
    it.each(pages)('$file listens to the day, and its Refresh reads the day first', ({source}) => {
        expect({follows: /onMount\(\(\) => \w+\.followToday\(\)\)/.test(source), refresh: /\.rollToToday\(\)/.test(source)}).toEqual({follows: true, refresh: true});
    });
    it.each(pickers)('$file: the picker tells its own length and a draft', ({source}) => {
        expect({length: source.includes('bind:customWindow={'), draft: source.includes('bind:drafting={')}).toEqual({length: true, draft: true});
    });
});
