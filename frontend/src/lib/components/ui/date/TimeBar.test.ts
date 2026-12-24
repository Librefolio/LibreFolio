// @vitest-environment jsdom
/**
 * TimeBar — component test (Vitest + jsdom).
 *
 * The bar that moves a chart through time. It knows a list of dates and nothing about what they measure. Pinned here:
 * the slider fully right is the exact last instant; ▶ crosses the list in about 16 seconds; the arrows move one instant;
 * with «reduce motion» the head jumps instead of sliding; marks sit where their date is.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, setupI18n} from '$test/component';
import TimeBar from './TimeBar.svelte';

const DATES = ['2026-10-30', '2026-11-06', '2026-11-13', '2026-11-20', '2026-11-27'];
const LAST = DATES.length - 1;

function reducedMotion(reduce: boolean): void {
    vi.spyOn(window, 'matchMedia').mockImplementation((query: string) => ({matches: reduce && query.includes('reduce'), media: query, onchange: null, addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {}, dispatchEvent: () => false}) as MediaQueryList);
}

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date(2026, 10, 27, 12, 0, 0));
});

afterEach(() => {
    cleanup();
    vi.useRealTimers();
    vi.restoreAllMocks();
});

const root = () => screen.getByTestId('bar');
const slider = () => screen.getByTestId('bar-slider') as HTMLInputElement;
const play = () => screen.getByTestId('bar-play');
const today = () => screen.getByTestId('bar-today');

async function frames(ms: number): Promise<void> {
    await vi.advanceTimersByTimeAsync(ms);
}

function mount(props: Record<string, unknown> = {}) {
    const onchange = vi.fn<(position: number) => void>();
    const view = render(TimeBar, {dates: DATES, testId: 'bar', onchange, ...props});
    return {view, onchange};
}

describe('TimeBar — where it starts and where it goes', () => {
    it('starts on the last instant, with «Today» off', () => {
        mount();

        expect(slider().min).toBe('0');
        expect(slider().max).toBe(String(LAST));
        expect(slider().value).toBe(String(LAST));
        expect(root()).toHaveAttribute('data-position', String(LAST));
        expect(root()).toHaveAttribute('data-date', DATES[LAST]);
        expect(today()).toBeDisabled();
    });

    it('gives the exact last instant at the far right, and fractions on the way', async () => {
        const {onchange} = mount();

        await fireEvent.input(slider(), {target: {value: '1.6'}});
        expect(onchange).toHaveBeenLastCalledWith(1.6);
        expect(root()).toHaveAttribute('data-date', DATES[2]);
        expect(today()).toBeEnabled();

        await fireEvent.input(slider(), {target: {value: slider().max}});
        expect(onchange).toHaveBeenLastCalledWith(LAST);
        expect(root()).toHaveAttribute('data-date', DATES[LAST]);
    });

    it('jumps to the last instant with «Today»', async () => {
        const {onchange} = mount({position: 0});

        await fireEvent.click(today());

        expect(onchange).toHaveBeenLastCalledWith(LAST);
        expect(root()).toHaveAttribute('data-position', String(LAST));
    });

    it('moves one instant with the arrows, and to the ends with Home and End', async () => {
        const {onchange} = mount({position: 2.4});

        await fireEvent.keyDown(slider(), {key: 'ArrowRight'});
        expect(onchange).toHaveBeenLastCalledWith(3);
        await fireEvent.keyDown(slider(), {key: 'ArrowLeft'});
        expect(onchange).toHaveBeenLastCalledWith(2);
        await fireEvent.keyDown(slider(), {key: 'Home'});
        expect(onchange).toHaveBeenLastCalledWith(0);
        await fireEvent.keyDown(slider(), {key: 'End'});
        expect(onchange).toHaveBeenLastCalledWith(LAST);
    });

    it('is named, and says the date the head is on', () => {
        mount({position: 0});

        expect(slider()).toHaveAccessibleName();
        expect(slider().getAttribute('aria-valuetext')).toContain('2026');
    });

    it('draws nothing for an empty list, and cannot move on a single date', () => {
        const empty = render(TimeBar, {dates: [], testId: 'bar'});
        expect(screen.queryByTestId('bar')).toBeNull();
        empty.unmount();

        mount({dates: [DATES[0]]});
        expect(slider()).toBeDisabled();
        expect(play()).toBeDisabled();
    });
});

describe('TimeBar — ▶', () => {
    it('crosses the list in about 16 seconds, then stops', async () => {
        const {onchange} = mount({position: 0});

        await fireEvent.click(play());
        expect(root()).toHaveAttribute('data-playing', 'true');

        await frames(8_000);
        expect(Number(root().getAttribute('data-position'))).toBeGreaterThan(1.5);
        expect(Number(root().getAttribute('data-position'))).toBeLessThan(2.5);
        expect(onchange.mock.calls.some(([p]) => !Number.isInteger(p))).toBe(true);

        await frames(9_000);
        expect(root()).toHaveAttribute('data-position', String(LAST));
        expect(root()).toHaveAttribute('data-playing', 'false');
    });

    it('starts over when pressed at the end', async () => {
        mount();

        await fireEvent.click(play());
        await frames(100);

        expect(Number(root().getAttribute('data-position'))).toBeLessThan(1);
        expect(root()).toHaveAttribute('data-playing', 'true');
    });

    it('pauses on the second press, and on a hand on the slider', async () => {
        mount({position: 0});

        await fireEvent.click(play());
        await frames(4_000);
        await fireEvent.click(play());
        const held = root().getAttribute('data-position');
        await frames(4_000);
        expect(root()).toHaveAttribute('data-position', held);
        expect(root()).toHaveAttribute('data-playing', 'false');

        await fireEvent.click(play());
        await fireEvent.input(slider(), {target: {value: '1'}});
        expect(root()).toHaveAttribute('data-playing', 'false');
    });

    it('jumps instant by instant when the system asks for less motion', async () => {
        reducedMotion(true);
        const {onchange} = mount({position: 0});

        await fireEvent.click(play());
        await frames(17_000);

        expect(onchange.mock.calls.length).toBe(LAST);
        expect(onchange.mock.calls.map(([p]) => p)).toEqual([1, 2, 3, 4]);
    });

    it('snaps a drag to an instant when the system asks for less motion', async () => {
        reducedMotion(true);
        const {onchange} = mount();

        await fireEvent.input(slider(), {target: {value: '1.6'}});

        expect(onchange).toHaveBeenLastCalledWith(2);
    });
});

describe('TimeBar — ticks and marks', () => {
    it('writes the quarter ticks, the half-year ones kept for a narrow bar', () => {
        const dates: string[] = [];
        const day = new Date(Date.UTC(2025, 0, 3));
        for (let i = 0; i < 104; i++) {
            dates.push(day.toISOString().slice(0, 10));
            day.setUTCDate(day.getUTCDate() + 7);
        }
        render(TimeBar, {dates, testId: 'bar'});

        const ticks = Array.from(document.querySelectorAll<HTMLElement>('[data-testid="bar-tick"]'));
        expect(ticks.length).toBeGreaterThanOrEqual(6);
        const narrow = ticks.filter((tick) => tick.dataset.narrow === 'true');
        expect(narrow.length).toBeGreaterThan(0);
        expect(narrow.length).toBeLessThan(ticks.length);
    });

    it('places a mark where its date is, named, and leaves out one outside the list', () => {
        mount({
            marks: [
                {id: 'split', date: '2026-11-13', label: 'Split', text: 'Split 4:1'},
                {id: 'old', date: '2020-01-01', label: 'Old', text: 'Old one'},
            ],
        });

        const mark = screen.getByTestId('bar-mark-split');
        expect(mark.style.left).toBe('50%');
        expect(screen.getByRole('button', {name: 'Split'})).toBeInTheDocument();
        expect(screen.queryByTestId('bar-mark-old')).toBeNull();
    });
});

describe('TimeBar — whether time is moving', () => {
    const moving = () => root().getAttribute('data-moving');

    it('says it while ▶ runs, and not once it pauses', async () => {
        mount({position: 0});
        expect(moving()).toBe('false');

        await fireEvent.click(play());
        expect(moving()).toBe('true');

        await fireEvent.click(play());
        expect(moving()).toBe('false');
    });

    it('says it while a hand holds the slider, until it lets go', async () => {
        mount();

        await fireEvent.pointerDown(slider());
        await fireEvent.input(slider(), {target: {value: '1.4'}});
        expect(moving()).toBe('true');

        await fireEvent.pointerUp(slider());
        expect(moving()).toBe('false');

        await fireEvent.pointerDown(slider());
        await fireEvent.pointerCancel(slider());
        expect(moving()).toBe('false');
    });
});
