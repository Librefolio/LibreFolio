// @vitest-environment jsdom
/**
 * DateRangePicker — component test (Vitest + jsdom).
 *
 * The range picker is the two-headed cousin of SingleDatePicker: a pair of typed
 * fields over a dual calendar, plus a row of "backwards from today" presets. The
 * interesting behaviour is where those three surfaces meet — a typed date has to
 * pass the same ceiling a calendar cell does, driving one field past the other
 * has to *swap* the pair rather than accept an impossible range, and a preset can
 * never reach past today while the future is forbidden.
 *
 * Everything asserted here is either a value the test supplied (`start`, `end`,
 * the onchange payload) or a state the component publishes (`data-open`,
 * `data-invalid`, `data-active`, the `calendar-day` grid's `data-iso`). Never a
 * translated label — the row shows "1W/1M…" but the section headings, the
 * From/To captions and the formatted dates are i18n/locale output — and never a
 * Tailwind class: the field turns red through `text-lf-danger`, and matching on
 * that would test the palette.
 *
 * Dates that must be "in the past whatever today is" are hardcoded in 2024;
 * anything about *now* (preset windows, the future guard) is computed relative to
 * today from the **local** calendar fields, so a literal date can never quietly stop
 * testing the rule the day it slips by — and the oracle cannot agree with the
 * component by making the same mistake.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import type {ComponentProps} from 'svelte';
import {flushSync, tick} from 'svelte';
import {createSubscriber} from 'svelte/reactivity';
import {get} from 'svelte/store';
import {addMessages, waitLocale} from 'svelte-i18n';
import {fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import type {SelectOption} from '$lib/components/ui/select/types';
import {_ as t} from '$lib/i18n';
import {currentLanguage} from '$lib/stores/app/language';
import en from '$lib/i18n/en.json';
import itCatalogue from '$lib/i18n/it.json';
import fr from '$lib/i18n/fr.json';
import es from '$lib/i18n/es.json';
import {buttonClasses} from '$lib/components/ui/button/buttonClasses';
import CompactDurationBadge from './CompactDurationBadge.svelte';
import DateRangePicker, {type QuickPreset} from './DateRangePicker.svelte';

/** A date safely in the past, so no cell is disabled by the future guard. */
const DEF_START = '2024-01-15';
const DEF_END = '2024-02-20';

/**
 * Today, and an offset from it, on the **user's** calendar.
 *
 * These used to be written "exactly like the component does" — `new Date()` read at
 * local time and re-serialised through `toISOString()`, which is UTC. That made the
 * oracle share the component's bug: east of Greenwich both were a day early, they
 * agreed, and the preset tests passed while every preset started on the wrong day.
 * Verified: reverting `1W` to the old arithmetic left all 17 tests green.
 *
 * An oracle has to come from the rule, not from the implementation. `todayIso` is the
 * shared helper the component now uses; `offsetISO` is deliberately written out here
 * rather than calling the shared `addDays`, so a mistake in that helper cannot hide
 * itself by being on both sides of the assertion.
 */
function todayISO(): string {
    const d = new Date();
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}
function offsetISO(days: number): string {
    const d = new Date();
    d.setDate(d.getDate() + days);
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

function setup(overrides: Record<string, unknown> = {}) {
    const onchange = vi.fn();
    render(DateRangePicker, {props: {start: DEF_START, end: DEF_END, onchange, ...overrides}});
    return {
        onchange,
        startInput: screen.getByTestId('date-range-input-start') as HTMLInputElement,
        endInput: screen.getByTestId('date-range-input-end') as HTMLInputElement,
        root: screen.getByTestId('date-range-picker-root'),
    };
}

const DURATION_CASES = [
    {unit: 'days', label: 'D'},
    {unit: 'weeks', label: 'W'},
    {unit: 'months', label: 'M'},
    {unit: 'years', label: 'Y'},
] as const;

const DURATION_OPTIONS: SelectOption[] = DURATION_CASES.map(({unit, label}) => ({
    value: unit,
    label,
}));

type DurationUnit = (typeof DURATION_CASES)[number]['unit'];

/**
 * A tiny reactive cell for props passed through Testing Library's direct-render
 * harness. Accessor props are the parent-side half of `bind:`; the subscriber
 * makes their setters invalidate the child exactly as a real Svelte parent would.
 */
function boundState<T>(initial: T) {
    let current = initial;
    let update = () => {};
    const subscribe = createSubscriber((notify) => {
        update = notify;
        return () => {
            update = () => {};
        };
    });
    return {
        get value(): T {
            subscribe();
            return current;
        },
        set value(next: T) {
            if (Object.is(current, next)) return;
            current = next;
            update();
        },
    };
}

function setupCompactDurationBadge(overrides: Partial<ComponentProps<typeof CompactDurationBadge>> = {}) {
    const onapply = vi.fn();
    const boundAmount = boundState(overrides.amount ?? 3);
    const boundUnit = boundState<DurationUnit>(overrides.unit ?? 'years');
    const boundEditing = boundState(overrides.editing ?? false);
    const props: ComponentProps<typeof CompactDurationBadge> & {amount: number; unit: DurationUnit; editing: boolean} = {
        options: DURATION_OPTIONS,
        customLabel: 'Test custom',
        buttonTestId: 'compact-duration',
        amountTestId: 'compact-duration-amount',
        unitTestId: 'compact-duration-unit',
        ...overrides,
        onapply,
        get amount() {
            return boundAmount.value;
        },
        set amount(next: number) {
            boundAmount.value = next;
        },
        get unit() {
            return boundUnit.value;
        },
        set unit(next: DurationUnit) {
            boundUnit.value = next;
        },
        get editing() {
            return boundEditing.value;
        },
        set editing(next: boolean) {
            boundEditing.value = next;
        },
    };
    const utils = render(CompactDurationBadge, props);
    const state = {
        get amount() {
            return boundAmount.value;
        },
        get unit() {
            return boundUnit.value;
        },
        get editing() {
            return boundEditing.value;
        },
    };
    return {onapply, state, ...utils};
}

/** Enters the invalid zero draft without publishing it to the bound state. */
async function enterInvalidZeroDurationDraft(): Promise<HTMLInputElement> {
    const amount = screen.getByTestId('compact-duration-amount') as HTMLInputElement;
    await fireEvent.input(amount, {target: {value: '0'}});
    await tick();

    expect(amount).toHaveAttribute('aria-invalid', 'true');
    return amount;
}

async function selectYearsDurationDraft(): Promise<void> {
    const unit = screen.getByTestId('compact-duration-unit-button');
    await fireEvent.click(unit);
    expect(unit).toHaveAttribute('aria-expanded', 'true');

    await fireEvent.keyDown(unit, {key: 'End'});
    expect(unit.getAttribute('aria-activedescendant')).toMatch(/-option-years$/);

    await fireEvent.keyDown(unit, {key: 'Enter'});
    expect(unit).toHaveAttribute('aria-expanded', 'false');
}

function addOutsideDurationTarget(container: HTMLElement): HTMLElement {
    const outside = document.createElement('button');
    outside.type = 'button';
    outside.dataset.testid = 'compact-duration-outside';
    container.append(outside);
    return screen.getByTestId('compact-duration-outside');
}

/** Types into a field without committing — commit is blur, Enter or an arrow, deliberately. */
async function type(input: HTMLInputElement, text: string) {
    await fireEvent.input(input, {target: {value: text}});
}

/** The two calendar grids (left, right) once the popover is open. */
function grids(): HTMLElement[] {
    return screen.getAllByTestId('calendar-month');
}

/** A specific day cell inside one of the two grids, addressed by ISO (unique per grid). */
function dayIn(gridIndex: number, iso: string): HTMLButtonElement {
    const el = grids()[gridIndex].querySelector<HTMLButtonElement>(`[data-testid="calendar-day"][data-iso="${iso}"]`);
    if (!el) throw new Error(`no day cell for ${iso} in grid ${gridIndex}`);
    return el;
}

beforeAll(async () => {
    const {setupI18n} = await import('$test/component');
    await setupI18n();
});

describe('DateRangePicker — presets', () => {
    it('a preset sets the end to today and the start a window before it', () => {
        const {onchange} = setup();
        fireEvent.click(screen.getByTestId('date-preset-1w'));
        // 1W is "seven days back to today" — end is today, start is exactly a week earlier.
        expect(onchange).toHaveBeenCalledWith(offsetISO(-7), todayISO());
    });

    it('computes a preset from the calendar day the user is on, not from UTC', () => {
        // 22:30 UTC on 14 June is 00:30 on the 15th in Rome. That two-hour window after
        // midnight is the *only* time the two readings disagree, which is why this test
        // freezes the clock: run at any other hour it passes whatever the component does,
        // and means nothing. Verified — reverting `1W` to the old `toISOString()` form
        // left all 17 tests green until this one existed.
        //
        // The expected values are derived from the frozen instant's LOCAL fields, so the
        // assertion states the rule ("a preset counts from the user's today") in every
        // timezone, rather than hardcoding what Rome happens to see.
        vi.useFakeTimers();
        vi.setSystemTime(new Date('2024-06-14T22:30:00Z'));
        try {
            const {onchange} = setup();
            fireEvent.click(screen.getByTestId('date-preset-1w'));
            expect(onchange).toHaveBeenCalledWith(offsetISO(-7), todayISO());
        } finally {
            vi.useRealTimers();
        }
    });

    it('marks the chosen preset active and no other', async () => {
        setup();
        await fireEvent.click(screen.getByTestId('date-preset-1m'));
        expect(screen.getByTestId('date-preset-1m')).toHaveAttribute('data-active', 'true');
        expect(screen.getByTestId('date-preset-1w')).toHaveAttribute('data-active', 'false');
        expect(screen.getByTestId('date-preset-1y')).toHaveAttribute('data-active', 'false');
    });

    it('never lets a preset reach past today while the future is forbidden', () => {
        const {onchange} = setup();
        const today = todayISO();
        // Every "backwards from today" preset: end pinned to today, start no later than today.
        for (const key of ['1w', '1m', '3m', '6m', '1y', '2y', 'ytd']) {
            onchange.mockClear();
            fireEvent.click(screen.getByTestId(`date-preset-${key}`));
            expect(onchange, `preset ${key} must fire onchange`).toHaveBeenCalledTimes(1);
            const [gotStart, gotEnd] = onchange.mock.calls[0];
            expect(gotEnd, `preset ${key} end must be today`).toBe(today);
            expect(gotStart <= today, `preset ${key} start must not be in the future`).toBe(true);
        }
    });

    it('MAX resolves to the min/max sentinels the controller expands later', () => {
        const {onchange} = setup();
        fireEvent.click(screen.getByTestId('date-preset-max'));
        expect(onchange).toHaveBeenCalledWith('min', 'max');
        expect(screen.getByTestId('date-preset-max')).toHaveAttribute('data-active', 'true');
    });
});

/**
 * The presets are standard segments (85 BTN-2d, C16), and the picker measures how many of its extra presets fit with
 * hidden copies (`aria-hidden`, only in the `align="start"` layout). A copy with classes of its own measured another
 * width once: here the two class strings are read off the DOM and compared, so neither side can drift. Since 85 BTN-8c
 * the copies are inert `aria-hidden` spans styled with the same recipe, no longer buttons: nothing to press, nothing in
 * the tab order, nothing a screen reader or the button gate counts.
 */
describe('DateRangePicker — the presets are segments, and the hidden copies measure the same button (85 BTN-2d)', () => {
    it('the chosen preset is the one pressed, the others are not', async () => {
        setup();
        const keys = ['1w', '1m', '1y'];
        await fireEvent.click(screen.getByTestId('date-preset-1m'));
        expect(keys.map((key) => screen.getByTestId(`date-preset-${key}`).getAttribute('aria-pressed'))).toEqual(['false', 'true', 'false']);
        await fireEvent.click(screen.getByTestId('date-preset-1y'));
        expect(keys.map((key) => screen.getByTestId(`date-preset-${key}`).getAttribute('aria-pressed'))).toEqual(['false', 'false', 'true']);
    });

    it('the hidden copies carry the very classes of an idle preset', () => {
        // The default range (2024) matches no preset window: every preset is idle.
        const {root} = setup({align: 'start', compact: true});
        const preset = screen.getByTestId('date-preset-1y');
        expect(preset, 'premise: an idle preset').toHaveAttribute('aria-pressed', 'false');
        const copies = [...root.querySelectorAll<HTMLElement>('[aria-hidden="true"] [inert]')];
        expect(copies.length, 'premise: the measuring copies are drawn').toBeGreaterThan(0);
        expect([...new Set(copies.map((copy) => copy.className.trim()))]).toEqual([preset.className.trim()]);
        expect(
            copies.map((copy) => [copy.tagName, copy.getAttribute('aria-hidden')]),
            'a copy is an inert span, hidden from a screen reader: not a button',
        ).toEqual(copies.map(() => ['SPAN', 'true']));
        expect(root.querySelectorAll('[aria-hidden="true"] button'), 'no button is left among the measuring copies').toHaveLength(0);
        expect(
            copies.every((copy) => copy.tabIndex === -1),
            'a copy is never reached by the keyboard',
        ).toBe(true);
    });

    it('pressed or idle, a preset has the same box: only its colours change', async () => {
        setup();
        const preset = screen.getByTestId('date-preset-1y');
        const colours = /(^|:)(bg|text)-lf-/;
        const box = () => [...preset.classList].filter((token) => !colours.test(token)).sort();
        const idle = box();
        const idleClasses = preset.className;
        await fireEvent.click(preset);
        expect(preset).toHaveAttribute('aria-pressed', 'true');
        expect(box()).toEqual(idle);
        expect(preset.className, 'control: the colours did change').not.toBe(idleClasses);
    });
});

describe('DateRangePicker — the range invariant is a swap, never an impossible range', () => {
    it('typing a start past the end swaps the pair instead of refusing it', async () => {
        const {startInput, onchange} = setup({start: '2024-02-01', end: '2024-02-10'});
        await fireEvent.focus(startInput);
        // The user drives "start" to a date after the current end. That is not a range;
        // the picker reads it as "I want that date" and swaps, so it becomes the end.
        await type(startInput, '2024-02-20');
        await fireEvent.blur(startInput);
        await waitFor(() => expect(onchange).toHaveBeenCalledWith('2024-02-10', '2024-02-20'));
    });

    it('clicking a later day then an earlier one yields start=earlier, end=later', async () => {
        const {startInput, onchange, root} = setup({start: '2024-01-15', end: '2024-02-20'});
        await fireEvent.focus(startInput); // opens the dual calendar (left=Jan, right=Feb)
        await fireEvent.click(dayIn(1, '2024-02-25')); // first click, the later date
        await fireEvent.click(dayIn(0, '2024-01-10')); // second click, the earlier date
        expect(onchange).toHaveBeenCalledWith('2024-01-10', '2024-02-25');
        expect(root).toHaveAttribute('data-open', 'false'); // a completed pick closes it
    });
});

describe('DateRangePicker — the two fields are independent', () => {
    it('editing the end field leaves the start value untouched', async () => {
        const {startInput, endInput, onchange} = setup({start: '2024-02-05', end: '2024-02-20'});
        await fireEvent.focus(endInput);
        await type(endInput, '2024-02-15');
        await fireEvent.blur(endInput);
        // The published range keeps the original start; only the end moved.
        await waitFor(() => expect(onchange).toHaveBeenCalledWith('2024-02-05', '2024-02-15'));
    });
});

describe('DateRangePicker — arrow stepping', () => {
    it('ArrowDown steps the focused field back one day and opens the calendar', async () => {
        const {startInput, root} = setup({start: '2024-01-15', end: '2024-02-20'});
        await fireEvent.focus(startInput);
        await fireEvent.keyDown(startInput, {key: 'ArrowDown'});
        await fireEvent.keyUp(startInput, {key: 'ArrowDown'});
        await tick();
        expect(startInput).toHaveValue('2024-01-14');
        expect(root).toHaveAttribute('data-open', 'true');
    });
});

describe('DateRangePicker — opening, closing and what each commits', () => {
    it('focusing a field opens the calendar and publishes that it is open', async () => {
        const {startInput, root} = setup();
        expect(root).toHaveAttribute('data-open', 'false');
        await fireEvent.focus(startInput);
        expect(root).toHaveAttribute('data-open', 'true');
        expect(screen.getByTestId('date-range-popover')).toBeInTheDocument();
    });

    it('Escape closes the calendar and abandons the typed edit, publishing nothing', async () => {
        const {startInput, root, onchange} = setup();
        await fireEvent.focus(startInput);
        await type(startInput, '2024-01-10');
        await fireEvent.keyDown(startInput, {key: 'Escape'});
        expect(root).toHaveAttribute('data-open', 'false');
        expect(onchange).not.toHaveBeenCalled();
    });

    it('clicking outside closes the calendar', async () => {
        const {startInput, root} = setup();
        await fireEvent.focus(startInput);
        expect(root).toHaveAttribute('data-open', 'true');
        await fireEvent.click(document.body);
        expect(root).toHaveAttribute('data-open', 'false');
    });

    it('Enter commits the typed date and closes the calendar', async () => {
        const {startInput, root, onchange} = setup({start: '2024-01-15', end: '2024-02-20'});
        await fireEvent.focus(startInput);
        await type(startInput, '2024-01-10');
        await fireEvent.keyDown(startInput, {key: 'Enter'});
        await waitFor(() => expect(onchange).toHaveBeenCalledWith('2024-01-10', '2024-02-20'));
        expect(root).toHaveAttribute('data-open', 'false');
    });
});

/**
 * The typed-field seam. These four encode the two decisions already taken for
 * SingleDatePicker and — since this picker carried the very same pre-fix logic
 * (continuous validation; refused text discarded on blur) — brought here to keep
 * the two pickers answering a mistyped date the same way.
 */
describe('DateRangePicker — a mistyped date is armed, and stays on screen', () => {
    it('stays quiet while a date is half typed, and complains only on the way out', async () => {
        const {startInput} = setup();
        await fireEvent.focus(startInput);
        // `2024-` fails to parse for exactly as long as it takes to press one more key.
        // Mid-edit is not a mistake, so the field must not be red yet.
        await type(startInput, '2024-');
        expect(startInput).toHaveAttribute('data-invalid', 'false');
        await fireEvent.blur(startInput);
        expect(startInput).toHaveAttribute('data-invalid', 'true');
    });

    it('keeps unreadable text on screen after blur instead of silently reverting', async () => {
        const {startInput, onchange} = setup();
        await fireEvent.focus(startInput);
        await type(startInput, 'not a date');
        expect(startInput).toHaveValue('not a date');
        await fireEvent.blur(startInput);
        // The text survives the blur — that is what makes the refusal visible. It used to
        // be thrown away here, putting the previous value back with nothing to explain why.
        expect(startInput).toHaveValue('not a date');
        expect(startInput).toHaveAttribute('data-invalid', 'true');
        expect(onchange).not.toHaveBeenCalled();
    });

    it('drops the complaint as soon as the user resumes editing', async () => {
        const {startInput} = setup();
        await fireEvent.focus(startInput);
        await type(startInput, '2024-');
        await fireEvent.blur(startInput);
        expect(startInput).toHaveAttribute('data-invalid', 'true');
        await type(startInput, '2024-0'); // still in progress, but editing again
        expect(startInput).toHaveAttribute('data-invalid', 'false');
    });

    it('reads an emptied field as an abandoned edit and publishes nothing', async () => {
        const {startInput, onchange} = setup();
        await fireEvent.focus(startInput);
        await type(startInput, '');
        await fireEvent.blur(startInput);
        expect(startInput.value).not.toBe(''); // the stored value came back
        expect(startInput).toHaveAttribute('data-invalid', 'false');
        expect(onchange).not.toHaveBeenCalled();
    });

    it('arms each field independently — a bad start does not light up the end', async () => {
        const {startInput, endInput} = setup();
        await fireEvent.focus(startInput);
        await type(startInput, 'nonsense');
        await fireEvent.blur(startInput);
        expect(startInput).toHaveAttribute('data-invalid', 'true');
        expect(endInput).toHaveAttribute('data-invalid', 'false');
    });
});

// ---------------------------------------------------------------------------
// The two calendar columns. Each has its own prev/next/year/today controls, but
// neither may cross the other: driving one past its neighbour SWAPS the pair so
// the left month is never after the right. jsdom has no layout, so nothing here
// touches position — only the data-year/data-month the grids publish. There are
// two of every control (one per column); getAll…[0] is the left, [1] the right.
// ---------------------------------------------------------------------------

/** A calendar nav control on the given side (0 = left column, 1 = right column). */
function navBtn(testid: string, side: 0 | 1): HTMLButtonElement {
    return screen.getAllByTestId(testid)[side] as HTMLButtonElement;
}
/** The year <input> of the given column. */
function yearField(side: 0 | 1): HTMLInputElement {
    return screen.getAllByTestId('calendar-year-input')[side] as HTMLInputElement;
}
/** What a grid publishes about the month it is showing — a state, never a label. */
function ym(gridIndex: 0 | 1): {year: string | null; month: string | null} {
    const g = grids()[gridIndex];
    return {year: g.getAttribute('data-year'), month: g.getAttribute('data-month')};
}

describe('DateRangePicker — the two calendar columns step without crossing', () => {
    it('the left column steps back across a year boundary', async () => {
        const {startInput} = setup({start: '2024-01-15', end: '2024-02-20'});
        await fireEvent.focus(startInput); // left = Jan 2024, right = Feb 2024
        await fireEvent.click(navBtn('calendar-prev-month', 0));
        await tick();
        // January rolls back to the previous December, pulling the year with it.
        expect(ym(0)).toEqual({year: '2023', month: '11'});
    });

    it('the right column steps forward across a year boundary', async () => {
        const {startInput} = setup({start: '2024-11-10', end: '2024-12-20'});
        await fireEvent.focus(startInput); // left = Nov, right = Dec 2024
        await fireEvent.click(navBtn('calendar-next-month', 1));
        await tick();
        expect(ym(1)).toEqual({year: '2025', month: '0'});
    });

    it('advancing the left column past the right swaps the pair', async () => {
        const {startInput} = setup({start: '2024-01-15', end: '2024-02-20'});
        await fireEvent.focus(startInput); // left = Jan (0), right = Feb (1)
        await fireEvent.click(navBtn('calendar-next-month', 0)); // left → Feb, ties the right, no swap
        await fireEvent.click(navBtn('calendar-next-month', 0)); // left → Mar, past the right → swap
        await tick();
        // The swap keeps left ≤ right, so the columns read Feb then Mar — not Mar then Feb.
        expect(ym(0)).toEqual({year: '2024', month: '1'});
        expect(ym(1)).toEqual({year: '2024', month: '2'});
    });

    it('moving the right column before the left swaps the pair', async () => {
        const {startInput} = setup({start: '2024-01-15', end: '2024-02-20'});
        await fireEvent.focus(startInput); // left = Jan (0), right = Feb (1)
        await fireEvent.click(navBtn('calendar-prev-month', 1)); // right → Jan, ties the left, no swap
        await fireEvent.click(navBtn('calendar-prev-month', 1)); // right → Dec 2023, before the left → swap
        await tick();
        expect(ym(0)).toEqual({year: '2023', month: '11'});
        expect(ym(1)).toEqual({year: '2024', month: '0'});
    });

    it('typing a left year past the right swaps the pair', async () => {
        const {startInput} = setup({start: '2024-01-15', end: '2024-02-20'});
        await fireEvent.focus(startInput);
        await fireEvent.change(yearField(0), {target: {value: '2025'}});
        await tick();
        // Left jumped to Jan 2025, past the right's Feb 2024 → swap restores left ≤ right.
        expect(ym(0)).toEqual({year: '2024', month: '1'});
        expect(ym(1)).toEqual({year: '2025', month: '0'});
    });

    it('typing a right year before the left swaps the pair', async () => {
        const {startInput} = setup({start: '2024-06-10', end: '2024-07-20'});
        await fireEvent.focus(startInput); // left = Jun (5), right = Jul (6)
        await fireEvent.change(yearField(1), {target: {value: '2020'}});
        await tick();
        expect(ym(0)).toEqual({year: '2020', month: '6'});
        expect(ym(1)).toEqual({year: '2024', month: '5'});
    });

    it('the today button snaps a column to the current month, each side on its own', async () => {
        // Noon UTC on the 14th is the 14th in every test timezone, so the expected month is
        // stable wherever this runs; the frozen clock also makes goToToday deterministic.
        vi.useFakeTimers();
        vi.setSystemTime(new Date('2024-06-14T12:00:00Z'));
        try {
            const {startInput} = setup({start: '2024-01-15', end: '2024-02-20'});
            await fireEvent.focus(startInput);
            await fireEvent.click(navBtn('calendar-go-today', 0));
            await tick();
            expect(ym(0)).toEqual({year: '2024', month: '5'}); // June, from the left button alone
            await fireEvent.click(navBtn('calendar-go-today', 1));
            await tick();
            expect(ym(1)).toEqual({year: '2024', month: '5'});
        } finally {
            vi.useRealTimers();
        }
    });
});

// ---------------------------------------------------------------------------
// Preset auto-detection. When the range wasn't chosen through the row but the
// props happen to match a "N back from today" window (end === today), the picker
// lights that preset on its own. The detection loop walks EVERY preset — the six
// hidden jolly windows included — so a range matching none is the one case that
// exercises all of computeStartDate's arms.
// ---------------------------------------------------------------------------

describe('DateRangePicker — a range that matches a preset window lights it up', () => {
    it('a week-wide range back from today activates 1W without a click', () => {
        vi.useFakeTimers();
        vi.setSystemTime(new Date('2024-06-14T12:00:00Z'));
        try {
            setup({start: offsetISO(-7), end: todayISO()});
            expect(screen.getByTestId('date-preset-1w')).toHaveAttribute('data-active', 'true');
        } finally {
            vi.useRealTimers();
        }
    });

    it('a range matching no window leaves every preset inactive', () => {
        // 2020-03-03 is not a whole number of weeks/months/years before the frozen today, and
        // none of YTD/MTD/QTD/WTD reach that far — so the detection loop runs to the end,
        // computing (and rejecting) every arm of computeStartDate, and settles on none.
        vi.useFakeTimers();
        vi.setSystemTime(new Date('2024-06-14T12:00:00Z'));
        try {
            setup({start: '2020-03-03', end: todayISO()});
            for (const key of ['1w', '1m', '3m', '6m', '1y', '2y', 'ytd', 'max', 'custom']) {
                expect(screen.getByTestId(`date-preset-${key}`), `preset ${key}`).toHaveAttribute('data-active', 'false');
            }
        } finally {
            vi.useRealTimers();
        }
    });
});

// ---------------------------------------------------------------------------
// The custom "N units back" window. Opening it applies a range immediately, and
// the range is the contract: it always ends today and starts strictly before —
// asserting the shared date arithmetic to the day here would just re-run the
// implementation, so the rule is what's checked.
// ---------------------------------------------------------------------------

describe('DateRangePicker — the custom "N units back" window', () => {
    it('keeps the custom trigger and amount selectors stable across editor mode', async () => {
        setup();
        const trigger = screen.getByTestId('date-preset-custom');

        await fireEvent.click(trigger);

        expect(screen.queryByTestId('date-preset-custom')).toBeNull();
        expect(screen.getByTestId('date-range-custom-amount')).toBeInTheDocument();
    });

    it('applies the initial 3-year window as soon as the editor opens', async () => {
        vi.useFakeTimers();
        vi.setSystemTime(new Date(2024, 5, 14, 12));
        try {
            const {onchange} = setup();

            await fireEvent.click(screen.getByTestId('date-preset-custom'));

            expect(onchange).toHaveBeenCalledExactlyOnceWith('2021-06-14', '2024-06-14');
        } finally {
            vi.useRealTimers();
        }
    });

    it('opening the custom window publishes a range that ends today and starts in the past', async () => {
        const {onchange} = setup();
        await fireEvent.click(screen.getByTestId('date-preset-custom'));
        const today = todayISO();
        expect(onchange).toHaveBeenCalledTimes(1);
        const [gotStart, gotEnd] = onchange.mock.calls[0];
        expect(gotEnd).toBe(today);
        expect(gotStart < today).toBe(true);
        // The plain button is gone, replaced by the amount editor — the state changed, visibly.
        expect(screen.queryByTestId('date-preset-custom')).toBeNull();
        expect(screen.getByTestId('date-range-custom-amount')).toBeInTheDocument();
    });

    it('changing the amount republishes a fresh window without leaving edit mode', async () => {
        const {onchange} = setup();
        await fireEvent.click(screen.getByTestId('date-preset-custom'));
        onchange.mockClear();
        const amount = screen.getByTestId('date-range-custom-amount') as HTMLInputElement;
        await fireEvent.input(amount, {target: {value: '5'}});
        // The amount effect re-applies on a microtask; whatever the number, the window ends today.
        await waitFor(() => expect(onchange).toHaveBeenCalled());
        const [gotStart, gotEnd] = onchange.mock.calls.at(-1)!;
        expect(gotEnd).toBe(todayISO());
        expect(gotStart < todayISO()).toBe(true);
        expect(screen.getByTestId('date-range-custom-amount')).toBeInTheDocument(); // still editing
    });

    it('accepts 999 as the maximum and refuses a larger amount', async () => {
        const {onchange} = setup();
        await fireEvent.click(screen.getByTestId('date-preset-custom'));
        onchange.mockClear();
        const amount = screen.getByTestId('date-range-custom-amount');

        expect(amount).toHaveAttribute('min', '1');
        expect(amount).toHaveAttribute('max', '999');

        await fireEvent.input(amount, {target: {value: '1000'}});
        await tick();
        expect(amount).toHaveAttribute('aria-invalid', 'true');
        expect(onchange).not.toHaveBeenCalled();

        await fireEvent.input(amount, {target: {value: '999'}});
        await waitFor(() => expect(onchange).toHaveBeenCalled());
        expect(amount).toHaveAttribute('aria-invalid', 'false');
    });

    it('clicking outside leaves the custom editor and restores its trigger', async () => {
        setup();
        await fireEvent.click(screen.getByTestId('date-preset-custom'));

        await fireEvent.click(document.body);
        await tick();

        expect(screen.queryByTestId('date-range-custom-amount')).toBeNull();
        expect(screen.getByTestId('date-preset-custom')).toBeInTheDocument();
    });

    it('Escape leaves the custom editor and restores the plain button', async () => {
        setup();
        await fireEvent.click(screen.getByTestId('date-preset-custom'));
        await fireEvent.keyDown(screen.getByTestId('date-range-custom-amount'), {key: 'Escape'});
        await tick();
        expect(screen.queryByTestId('date-range-custom-amount')).toBeNull();
        expect(screen.getByTestId('date-preset-custom')).toBeInTheDocument();
    });
});

describe('CompactDurationBadge', () => {
    // 85 BTN-2d, C4 + C16: a toggle of the presets' size; chosen by hand it is amber, like its editor.
    it.each([true, false])('active %s: the warning fill when chosen, the idle segment otherwise; a toggle, with the pickers’ marker', (active) => {
        setupCompactDurationBadge({active});
        const badge = screen.getByTestId('compact-duration');
        expect(badge).toHaveAttribute('aria-pressed', String(active));
        expect(badge).toHaveAttribute('data-active', String(active));
        expect(badge.classList.contains('drp-trigger'), 'the pickers’ click-outside reads this marker').toBe(true);
        const recipe = buttonClasses({size: 'sm', compact: true, segment: true, pressed: active, tone: 'warning'});
        expect(badge.className).toBe(`${recipe} drp-trigger`);
        expect(badge.classList.contains('bg-lf-warning')).toBe(active);
    });

    it.each(DURATION_CASES)('applies positive integer amounts in $label units', async ({unit, label}) => {
        const {onapply} = setupCompactDurationBadge({amount: 2, unit});

        await fireEvent.click(screen.getByTestId('compact-duration'));

        expect(onapply).toHaveBeenCalledExactlyOnceWith(2, unit);
        expect(screen.getByTestId('compact-duration-unit-button')).toHaveTextContent(label);
    });

    it('renders only the configured allowed unit subset', async () => {
        const allowed = DURATION_OPTIONS.filter((option) => option.value !== 'days');
        setupCompactDurationBadge({options: allowed});
        await fireEvent.click(screen.getByTestId('compact-duration'));

        await fireEvent.click(screen.getByTestId('compact-duration-unit-button'));
        const dropdown = screen.getByTestId('compact-duration-unit-dropdown');

        expect(within(dropdown).queryByRole('option', {name: 'D'})).toBeNull();
        for (const label of ['W', 'M', 'Y']) {
            expect(within(dropdown).getByRole('option', {name: label})).toBeInTheDocument();
        }
    });

    it('has no implicit maximum when the caller does not provide one', async () => {
        const {onapply} = setupCompactDurationBadge({amount: 1000});

        await fireEvent.click(screen.getByTestId('compact-duration'));

        const amount = screen.getByTestId('compact-duration-amount');
        expect(amount).not.toHaveAttribute('max');
        expect(amount).toHaveAttribute('aria-invalid', 'false');
        expect(onapply).toHaveBeenCalledExactlyOnceWith(1000, 'years');
    });

    it('applies only positive safe integers', async () => {
        const {onapply} = setupCompactDurationBadge({editing: true});
        const amount = screen.getByTestId('compact-duration-amount');

        for (const invalid of ['0', '-2', '1.5', String(Number.MAX_SAFE_INTEGER + 1)]) {
            await fireEvent.input(amount, {target: {value: invalid}});
            await tick();
            expect(amount).toHaveAttribute('aria-invalid', 'true');
            expect(onapply).not.toHaveBeenCalled();
        }

        await fireEvent.input(amount, {target: {value: '2'}});
        await waitFor(() => expect(onapply).toHaveBeenCalledExactlyOnceWith(2, 'years'));
        expect(amount).toHaveAttribute('aria-invalid', 'false');
    });

    it('keeps the committed amount and unit when draft zero is invalid', async () => {
        const {onapply, state} = setupCompactDurationBadge({amount: 8, unit: 'months', editing: true});

        await enterInvalidZeroDurationDraft();
        await selectYearsDurationDraft();

        expect(state.amount).toBe(8);
        expect(state.unit).toBe('months');
        expect(state.editing).toBe(true);
        expect(onapply).not.toHaveBeenCalled();
    });

    it('lets the caller reject a safe amount whose converted product overflows without committing it', async () => {
        const overflowAmount = Math.floor(Number.MAX_SAFE_INTEGER / 12) + 1;
        const isAllowed = vi.fn((amount: number, unit: DurationUnit) => unit !== 'years' || Number.isSafeInteger(amount * 12));
        const {onapply, state} = setupCompactDurationBadge({amount: 8, unit: 'months', editing: true, isAllowed});
        const amount = screen.getByTestId('compact-duration-amount');

        expect(Number.isSafeInteger(overflowAmount)).toBe(true);
        expect(Number.isSafeInteger(overflowAmount * 12)).toBe(false);
        expect(amount).not.toHaveAttribute('max');

        await enterInvalidZeroDurationDraft();
        await selectYearsDurationDraft();
        await fireEvent.input(amount, {target: {value: String(overflowAmount)}});
        await tick();

        expect(amount).toHaveAttribute('aria-invalid', 'true');
        expect(isAllowed).toHaveBeenLastCalledWith(overflowAmount, 'years');
        expect(state.amount).toBe(8);
        expect(state.unit).toBe('months');
        expect(state.editing).toBe(true);
        expect(onapply).not.toHaveBeenCalled();
    });

    it('Escape restores the last committed compact label and bound state after an invalid draft', async () => {
        const {onapply, state} = setupCompactDurationBadge({active: true, amount: 8, unit: 'months'});
        await fireEvent.click(screen.getByTestId('compact-duration'));
        onapply.mockClear();
        const amount = await enterInvalidZeroDurationDraft();
        await selectYearsDurationDraft();

        await fireEvent.keyDown(amount, {key: 'Escape'});
        await tick();

        expect(screen.queryByTestId('compact-duration-amount')).toBeNull();
        const trigger = screen.getByTestId('compact-duration');
        expect(trigger).toHaveAttribute('data-active', 'true');
        expect(trigger).toHaveTextContent('8M');
        expect(state.amount).toBe(8);
        expect(state.unit).toBe('months');
        expect(state.editing).toBe(false);
        expect(onapply).not.toHaveBeenCalled();
    });

    it('an outside click restores the last committed compact label and bound state after an invalid draft', async () => {
        const {container, onapply, state} = setupCompactDurationBadge({active: true, amount: 8, unit: 'months'});
        await fireEvent.click(screen.getByTestId('compact-duration'));
        onapply.mockClear();
        await enterInvalidZeroDurationDraft();
        await selectYearsDurationDraft();

        await fireEvent.click(addOutsideDurationTarget(container));
        await tick();

        expect(screen.queryByTestId('compact-duration-amount')).toBeNull();
        const trigger = screen.getByTestId('compact-duration');
        expect(trigger).toHaveAttribute('data-active', 'true');
        expect(trigger).toHaveTextContent('8M');
        expect(state.amount).toBe(8);
        expect(state.unit).toBe('months');
        expect(state.editing).toBe(false);
        expect(onapply).not.toHaveBeenCalled();
    });

    it('shows the compact amount and caller-provided unit label when active', () => {
        setupCompactDurationBadge({active: true, amount: 12, unit: 'weeks'});

        const trigger = screen.getByTestId('compact-duration');
        expect(trigger).toHaveAttribute('data-active', 'true');
        expect(trigger).toHaveTextContent('12W');
    });
});

describe('DateRangePicker — compact fields show the raw ISO', () => {
    it('renders the stored dates as YYYY-MM-DD when compact, not a localised label', () => {
        // compact is the narrow-cell variant: the field text is the ISO the test supplied,
        // which is exactly what makes it safe to assert on (a wide field would be i18n output).
        const {startInput, endInput} = setup({compact: true, start: '2024-01-15', end: '2024-02-20'});
        expect(startInput).toHaveValue('2024-01-15');
        expect(endInput).toHaveValue('2024-02-20');
    });
});

/**
 * M-17, M-18 CP2 — a blurred field writes its date in the interface language.
 *
 * Blurred, each field shows its date formatted for reading (`displayDate`), and that format was pinned to
 * English — `toLocaleDateString('en', {day: '2-digit', month: 'short', year: 'numeric'})` — so an Italian UI
 * read `Jan 15, 2024` in every range field (M-17). Every figure follows the UI language (the developer's
 * rule of 2026-10-12): the cure writes it in `uiLocale()`. Two things do not move, and are guarded here: a
 * compact picker shows the ISO date, which fits narrow cells, and a focused field shows the ISO date,
 * because that is what can be edited.
 *
 * Expectations are Intl's output for the locale with the component's options, never typed; jsdom's browser
 * is en-US, so the English UI writes en-US — the text `'en'` wrote. The language is switched as
 * LanguageSelector does (`currentLanguage.set`, which also moves svelte-i18n) and put back after each test.
 * DateRangePicker is a runes component: the in-place test proves the fields read the language reactively.
 */
describe('DateRangePicker — a blurred field writes its date in the interface language (M-17, M-18 CP2)', () => {
    const FIELD_DATE: Intl.DateTimeFormatOptions = {day: '2-digit', month: 'short', year: 'numeric'};
    /** An ISO day as a blurred field writes it in `locale`. */
    const fieldDateIn = (iso: string, locale: string): string => new Date(iso + 'T00:00:00').toLocaleDateString(locale, FIELD_DATE);
    /** Both fields of the default range in `locale`. */
    const fieldsIn = (locale: string) => ({start: fieldDateIn(DEF_START, locale), end: fieldDateIn(DEF_END, locale)});

    /** Change the UI language as LanguageSelector does, then flush. */
    async function switchLanguage(lang: 'en' | 'it'): Promise<void> {
        currentLanguage.set(lang);
        await waitLocale(lang);
        flushSync();
        await tick();
    }

    afterEach(async () => {
        // The language is module-level state shared by every test of the file.
        await switchLanguage('en');
    });

    it('English UI on an en-US browser (control): today’s text', () => {
        const {startInput, endInput} = setup();

        expect({start: startInput.value, end: endInput.value}).toEqual(fieldsIn('en-US'));
    });

    it('mounted with the UI in Italian: both fields write the Italian date', async () => {
        await switchLanguage('it');
        const italian = fieldsIn('it');
        expect(italian, 'control: the Italian dates differ from the English ones').not.toEqual(fieldsIn('en-US'));

        const {startInput, endInput} = setup();

        expect({start: startInput.value, end: endInput.value}).toEqual(italian);
    });

    it('follows an in-place switch of the UI language, en → it → en', async () => {
        const {startInput, endInput} = setup();
        const read = () => ({start: startInput.value, end: endInput.value});
        expect(read(), 'en, mount — today’s text').toEqual(fieldsIn('en-US'));

        await switchLanguage('it');
        expect(read(), 'en → it in place — the Italian dates').toEqual(fieldsIn('it'));

        await switchLanguage('en');
        expect(read(), 'it → en in place — today’s text again').toEqual(fieldsIn('en-US'));
    });

    it('a compact picker still shows the ISO dates in an Italian UI (control)', async () => {
        await switchLanguage('it');

        const {startInput, endInput} = setup({compact: true});

        expect({start: startInput.value, end: endInput.value}).toEqual({start: DEF_START, end: DEF_END});
    });

    it('a focused field still shows its ISO date in an Italian UI (control)', async () => {
        await switchLanguage('it');
        const {startInput} = setup();

        await fireEvent.focus(startInput);

        expect(startInput).toHaveValue(DEF_START);
    });
});

// ---------------------------------------------------------------------------
// F17 — iOS zoom-guard exemption. app.css forces font-size:16px on every
// input/select/textarea below 768px to stop iOS auto-zoom-on-focus; that rule
// breaks dense toolbar fields, which therefore carry `.zoom-guard-exempt`. The
// contract has two halves and both are pinned: the class on the component's
// three compact inputs, and the `:not(.zoom-guard-exempt)` carve-out in the
// stylesheet itself (read as a file — a rule deleted from app.css while the
// classes stay would otherwise look green here).
// ---------------------------------------------------------------------------

describe('DateRangePicker — zoom-guard exemption (F17)', () => {
    it('marks the start and end fields zoom-guard-exempt', () => {
        const {startInput, endInput} = setup();
        expect(startInput.className).toContain('zoom-guard-exempt');
        expect(endInput.className).toContain('zoom-guard-exempt');
    });

    it('marks the compact custom-window amount input zoom-guard-exempt', async () => {
        setup();
        await fireEvent.click(screen.getByTestId('date-preset-custom'));
        const amount = screen.getByTestId('date-range-custom-amount');
        expect(amount.className).toContain('zoom-guard-exempt');
    });

    it('the stylesheet exempts that class from the mobile 16px rule', async () => {
        const {readFileSync} = await import('node:fs');
        const {resolve} = await import('node:path');
        const css = readFileSync(resolve(process.cwd(), 'src/app.css'), 'utf8');

        // The mobile guard exists and every selector in it excludes the class.
        const guard = css.match(/@media\s*\(max-width:\s*768px\)\s*\{([\s\S]*?)\n\}/);
        expect(guard, 'no max-width:768px media block found in app.css').not.toBeNull();
        const block = guard![1];
        expect(block).toContain('font-size: 16px');
        const selectors = block.split('{')[0];
        expect(selectors).toContain('input:not(.zoom-guard-exempt)');
        expect(selectors).toContain('select:not(.zoom-guard-exempt)');
        expect(selectors).toContain('textarea:not(.zoom-guard-exempt)');
    });
});

// ---------------------------------------------------------------------------
// k5a (D376): two additive props, for the historical replay's period.
//
// `fieldsClass` adds a class to the frame around the two date fields — L4Replay
// gives it the declared height of the crisis menu beside it — and
// `excludePresets` leaves quick ranges out of the row: the replay cannot ask
// about "all of history", so it drops MAX, whose min/max sentinels it has no
// way to resolve. Both are additive. Every existing caller passes neither and
// must keep exactly the picker it renders today, so the default paths are
// pinned: the frame token by token (`FRAME`, transcribed from the template on
// the colour roles) in each state its classes depend on, and the row button by
// button in each layout a caller mounts.
//
// The roles brought one rule of their own, pinned here as well: an open frame
// draws the focus border instead of its closed one, never beside it (`FRAME`
// says why).
//
// As in the F17 block above, the class is the contract here, so it is read;
// elements are still found by testid and by their place in the render. Date is
// frozen (Date alone, the timers stay real) wherever two renders are compared,
// so "today" is the same day for both.
// ---------------------------------------------------------------------------

/** The k5a contract, typed here so this file compiles before the props exist. */
type K5aProps = {fieldsClass?: string; excludePresets?: readonly QuickPreset[]};

/**
 * Today's frame around the two fields, token by token, as the template composes it on the colour
 * roles of `$lib/theme/tokens.css`: what every existing caller renders. A role utility follows the
 * theme through its variable, so no token has a `dark:` half. The border follows the calendar:
 * `closedBorder` while it is closed, `open` while it is open — instead of the closed one, never
 * beside it.
 *
 * Tailwind 4 emits two utilities that set the same property under the same variants in the
 * alphabetical order of their names, so on an element carrying both the later name wins; a `hover:`
 * utility comes after every base one. `border-lf-focus` sorts before `border-lf-input`: an open
 * frame that kept its closed border would draw that one, and under the pointer its hover border.
 * So the template puts the two borders in the two branches of one ternary, and every open state
 * below pins it.
 */
const FRAME = {
    base: ['w-full', 'flex', 'items-center', 'gap-0', 'bg-lf-field', 'rounded-xl', 'border', 'overflow-hidden', 'transition-colors'],
    /** Every size but compact. */
    shadow: ['shadow-sm'],
    stacked: ['flex-col'],
    /** While the calendar is closed. */
    closedBorder: ['border-lf-input', 'hover:border-lf-input-hover'],
    /** While the calendar is open, in place of `closedBorder`. */
    open: ['ring-1', 'ring-lf-focus', 'border-lf-focus'],
};

/** The frame in each state its classes depend on: size, stacking, and whether the calendar is open. */
const FRAME_STATES: {state: string; props: Record<string, unknown>; open: boolean; classes: string[]}[] = [
    {state: 'regular', props: {}, open: false, classes: [...FRAME.base, ...FRAME.shadow, ...FRAME.closedBorder]},
    {state: 'compact', props: {compact: true}, open: false, classes: [...FRAME.base, ...FRAME.closedBorder]},
    {state: 'stacked', props: {stacked: true}, open: false, classes: [...FRAME.base, ...FRAME.stacked, ...FRAME.shadow, ...FRAME.closedBorder]},
    {state: 'calendar open', props: {}, open: true, classes: [...FRAME.base, ...FRAME.shadow, ...FRAME.open]},
];

/** Every state in which the calendar is open: where `FRAME.closedBorder` must be absent. */
const OPEN_FRAME_STATES = FRAME_STATES.filter(({open}) => open);

/** Today's quick-range row, in drawing order: the centred row and the toolbar's alike, since jsdom measures no room for the "jolly" fill. */
const QUICK_ROW = ['1w', '1m', '3m', '6m', '1y', '2y', 'ytd', 'max', 'custom'].map((key) => `date-preset-${key}`);

/** The layouts the existing callers mount: centred (the default), the page toolbars', and the one without the custom window. */
const QUICK_LAYOUTS: {layout: string; props: Record<string, unknown>; row: string[]}[] = [
    {layout: 'centred, by default', props: {}, row: QUICK_ROW},
    {layout: 'a page toolbar', props: {align: 'start', compact: true}, row: QUICK_ROW},
    {layout: 'without the custom window', props: {showCustomWindow: false}, row: QUICK_ROW.filter((id) => id !== 'date-preset-custom')},
];

/** A day far from either midnight, for the cases that compare two renders. */
const FROZEN_NOW = new Date(2024, 5, 14, 12);

/** An element's classes as a sorted set: the order of tokens in `class` changes nothing on screen. */
function classesOf(element: Element): string[] {
    return [...element.classList].sort();
}

/** Every element's classes, in document order: a whole render as a list of class lists. */
function classMap(root: Element): string[][] {
    return [root, ...root.querySelectorAll('*')].map(classesOf);
}

/** Like `setup`, but scoped to its own container, so two renders can be compared within one case. */
function mountPicker(overrides: Record<string, unknown> & K5aProps = {}) {
    const onchange = vi.fn();
    const {container, unmount} = render(DateRangePicker, {props: {start: DEF_START, end: DEF_END, onchange, ...overrides}});
    const view = within(container);
    return {onchange, container, unmount, view, startInput: view.getByTestId('date-range-input-start'), endInput: view.getByTestId('date-range-input-end'), root: view.getByTestId('date-range-picker-root')};
}

/** The frame around the two date fields: their nearest common ancestor. */
function fieldsFrame(startInput: HTMLElement, endInput: HTMLElement): HTMLElement {
    for (let node = startInput.parentElement; node; node = node.parentElement) if (node.contains(endInput)) return node;
    throw new Error('the two date fields share no frame');
}

/** Mount in one state: the frame, the whole render's classes, and where the frame sits in them. */
async function frameInState(props: Record<string, unknown> & K5aProps, open: boolean) {
    const picker = mountPicker(props);
    if (open) {
        await fireEvent.focus(picker.startInput);
        expect(picker.root, 'the calendar did not open: the state under test was never reached').toHaveAttribute('data-open', 'true');
    }
    const frame = fieldsFrame(picker.startInput, picker.endInput);
    return {...picker, frame, classes: classMap(picker.container), frameIndex: [picker.container, ...picker.container.querySelectorAll('*')].indexOf(frame)};
}

/** The quick-range buttons on the row, in drawing order. */
function quickRow(container: HTMLElement): string[] {
    return [...container.querySelectorAll('[data-testid^="date-preset-"]')].map((node) => node.getAttribute('data-testid') ?? '');
}

/** Mount, click each quick range on the row once — the custom window aside, which opens an editor — and note what each published, and how the row groups them. */
async function quickRanges(props: Record<string, unknown> & K5aProps) {
    const {onchange, container, unmount, view} = mountPicker(props);
    const row = quickRow(container);
    // The row's groups, in drawing order: the buttons that share a parent. The toolbar draws its
    // groups as lines, so a button that changes group changes line.
    const parents = [...new Set(row.map((testId) => view.getByTestId(testId).parentElement))];
    const groups = parents.map((parent) => row.filter((testId) => view.getByTestId(testId).parentElement === parent));
    const published: Record<string, unknown[][]> = {};
    for (const testId of row.filter((id) => id !== 'date-preset-custom')) {
        onchange.mockClear();
        await fireEvent.click(view.getByTestId(testId));
        published[testId] = onchange.mock.calls.map((call) => [...call]);
    }
    unmount();
    return {row, groups, published};
}

describe('DateRangePicker — the caller’s class for the fields’ frame (k5a)', () => {
    it.each(FRAME_STATES)('frames the fields exactly as today without it: $state', async ({props, open, classes}) => {
        const {frame, root} = await frameInState(props, open);

        expect(classesOf(frame), 'the frame every existing caller renders has changed').toEqual([...classes].sort());
        // The frame is still the box right inside the trigger wrapper, as today.
        expect(frame.parentElement?.classList.contains('drp-trigger'), 'the frame moved').toBe(true);
        expect(root.contains(frame)).toBe(true);
    });

    it.each(FRAME_STATES)('appends fieldsClass to the frame, and to nothing else: $state', async ({props, open, classes}) => {
        vi.setSystemTime(FROZEN_NOW);
        try {
            const today = await frameInState(props, open);
            const baseline = today.classes;
            today.unmount();

            const {frame, classes: rendered, frameIndex} = await frameInState({...props, fieldsClass: 'h-7'}, open);

            expect(classesOf(frame), 'fieldsClass did not reach the frame, or replaced classes it should have joined').toEqual([...classes, 'h-7'].sort());
            // Nowhere else: the same render, element by element, with the one token on the frame.
            expect(rendered, 'the render does not have the same elements with the class as without it').toHaveLength(baseline.length);
            const changed = rendered.flatMap((tokens, index) => (tokens.join(' ') === baseline[index].join(' ') ? [] : [index]));
            expect(changed, 'fieldsClass changed an element other than the frame').toEqual([frameIndex]);
        } finally {
            vi.useRealTimers();
        }
    });

    it.each(OPEN_FRAME_STATES)('draws the focus border instead of the closed one, never beside it: $state', async ({props, open}) => {
        const {frame} = await frameInState(props, open);
        const tokens = classesOf(frame);

        // Presence first: on a frame that lost its border colour altogether, the absence below would hold as well. And the
        // closed states above carry `FRAME.closedBorder`, so the absence is checked for names the template really writes.
        expect(tokens, 'the open frame does not draw the focus border').toContain('border-lf-focus');
        expect(
            tokens.filter((token) => FRAME.closedBorder.includes(token)),
            'the open frame keeps a closed border beside the focus one, and Tailwind emits it later: that is the border drawn',
        ).toEqual([]);
    });
});

describe('DateRangePicker — quick ranges a caller leaves out (k5a)', () => {
    it.each(QUICK_LAYOUTS)('draws every quick range it draws today when none is left out: $layout', ({props, row}) => {
        const {container} = mountPicker(props);

        expect(quickRow(container), 'the quick ranges every existing caller draws have changed').toEqual(row);
    });

    it.each(QUICK_LAYOUTS)('leaves MAX out when asked, and every other range publishes the window it publishes today: $layout', async ({props, row}) => {
        vi.setSystemTime(FROZEN_NOW);
        try {
            const today = await quickRanges(props);
            // The premise: today the row is whole, and MAX publishes the sentinels the replay cannot resolve.
            expect(today.row).toEqual(row);
            expect(today.published['date-preset-max']).toEqual([['min', 'max']]);

            const excludePresets: readonly QuickPreset[] = ['MAX'];
            const withoutMax = await quickRanges({...props, excludePresets});

            expect(withoutMax.row, 'MAX is still drawn, or another range went with it').toEqual(row.filter((id) => id !== 'date-preset-max'));
            expect(withoutMax.groups, 'a range that stayed changed group').toEqual(today.groups.map((group) => group.filter((id) => id !== 'date-preset-max')).filter((group) => group.length > 0));
            const others = Object.fromEntries(Object.entries(today.published).filter(([id]) => id !== 'date-preset-max'));
            expect(withoutMax.published, 'a range that stayed publishes another window than it does today').toEqual(others);
        } finally {
            vi.useRealTimers();
        }
    });

    it('leaves out every range it is given, from the leading group and the trailing one alike, and moves none of the others', async () => {
        // 1W leads the row and MAX trails it: the two are drawn by different parts of the
        // template, so a list that reaches only one of them fails here. YTD stays, beside where
        // MAX was: leaving a range out must not pull another into the group before it — in the
        // toolbar a group is a line.
        vi.setSystemTime(FROZEN_NOW);
        try {
            const today = await quickRanges({});
            const excludePresets: readonly QuickPreset[] = ['1W', 'MAX'];
            const gone = new Set(['date-preset-1w', 'date-preset-max']);

            const trimmed = await quickRanges({excludePresets});

            expect(trimmed.row, 'the row does not leave out exactly the ranges it was given').toEqual(QUICK_ROW.filter((id) => !gone.has(id)));
            expect(trimmed.groups, 'a range that stayed changed group').toEqual(today.groups.map((group) => group.filter((id) => !gone.has(id))).filter((group) => group.length > 0));
            expect(trimmed.published, 'a range that stayed publishes another window than it does today').toEqual(Object.fromEntries(Object.entries(today.published).filter(([id]) => !gone.has(id))));
        } finally {
            vi.useRealTimers();
        }
    });
});

// ---------------------------------------------------------------------------
// P, mini-lot after train 37, item 8. The count presets are English written in
// the code — '1W', '1M', '3M', '6M', '1Y', '2Y' on the row, '3Y', '5Y', '10Y'
// among the jolly presets the toolbar adds when it has room — while YTD and MAX
// beside them come from the catalogue; Italian, French and Spanish write a week
// S and a year A. The contract: a count preset reads `datePicker.presets.weeks`,
// `.months` or `.years`, a message with an `{n}` placeholder, called with
// `{values: {n}}` — on the row and on the jolly presets alike. The preset KEYS
// do not change: they name the testids, and a click hands the key to
// `activePreset`, which the pages bind into their URL state.
//
// Observed without reading a language, in a marker locale: every key of the
// English catalogue, and each key the cure adds, reads as a marker of itself —
// `⟦datePicker.presets.weeks n=1⟧` for the weeks message given n = 1 — so a
// label taken from the catalogue reads its marker and a literal reads as
// itself. The locale is set before mounting: the picker reads its preset labels
// once, when it is created. YTD and MAX (MTD, QTD and WTD among the jolly
// presets) are the control: they already come from the catalogue, and must read
// their markers. Red today: every count preset reads its key, and no catalogue
// has `datePicker.presets.weeks`, `.months` or `.years`.
// ---------------------------------------------------------------------------

describe('DateRangePicker — the count presets are labelled from the catalogues (P, item 8)', () => {
    /** A private-use language (BCP 47 reserves qaa–qtz): Intl accepts it, and it is none of the app's catalogues. */
    const MARKER_LOCALE = 'qaa';
    const CATALOGUES: Record<string, unknown> = {en, it: itCatalogue, fr, es};

    /** How a label reads in the marker locale: `⟦key⟧`, or `⟦key n=3⟧` for a message given values. */
    const marked = (key: string, values: Record<string, string | number> = {}): string => `⟦${[key, ...Object.entries(values).map(([name, value]) => `${name}=${value}`)].join(' ')}⟧`;

    /** The value behind a dotted key of a catalogue, if any. */
    const leafOf = (catalogue: unknown, key: string): unknown => key.split('.').reduce<unknown>((node, part) => (node !== null && typeof node === 'object' ? (node as Record<string, unknown>)[part] : undefined), catalogue);

    /** Every dotted key of a catalogue that holds a string. */
    function stringKeysOf(node: unknown, prefix = ''): string[] {
        if (typeof node === 'string') return [prefix];
        if (node === null || typeof node !== 'object') return [];
        return Object.entries(node).flatMap(([part, child]) => stringKeysOf(child, prefix ? `${prefix}.${part}` : part));
    }

    /** Each of `keys` that some catalogue has no string for, with those catalogues: `{}` when all four have all of them. */
    function catalogueGaps(keys: readonly string[]): Record<string, string[]> {
        const gaps = keys.map((key) => [key, Object.entries(CATALOGUES).flatMap(([lang, catalogue]) => (typeof leafOf(catalogue, key) === 'string' ? [] : [lang]))] as const);
        return Object.fromEntries(gaps.filter(([, langs]) => langs.length > 0));
    }

    /** Switch svelte-i18n to the marker locale: every key of the English catalogue reads as its marker, and so does every key of `added` — a key the cure adds, with the names of its values. */
    async function useMarkerLocale(added: Record<string, readonly string[]>): Promise<void> {
        const messages: Record<string, string> = Object.fromEntries(stringKeysOf(en).map((key) => [key, marked(key)]));
        for (const [key, names] of Object.entries(added)) messages[key] = marked(key, Object.fromEntries(names.map((name) => [name, `{${name}}`])));
        addMessages(MARKER_LOCALE, messages);
        await setupI18n(MARKER_LOCALE);
    }

    type CountPreset = {key: QuickPreset; unit: 'weeks' | 'months' | 'years'; n: number};
    /** The count presets of the row: the key — the testid's name, and what `activePreset` carries — its unit and its count. */
    const ROW_COUNTS: readonly CountPreset[] = [
        {key: '1W', unit: 'weeks', n: 1},
        {key: '1M', unit: 'months', n: 1},
        {key: '3M', unit: 'months', n: 3},
        {key: '6M', unit: 'months', n: 6},
        {key: '1Y', unit: 'years', n: 1},
        {key: '2Y', unit: 'years', n: 2},
    ];
    /** The count presets among the jolly ones. */
    const JOLLY_COUNTS: readonly CountPreset[] = [
        {key: '3Y', unit: 'years', n: 3},
        {key: '5Y', unit: 'years', n: 5},
        {key: '10Y', unit: 'years', n: 10},
    ];
    /** The other jolly presets, already labelled from the catalogue. */
    const PERIOD_JOLLIES: readonly QuickPreset[] = ['MTD', 'QTD', 'WTD'];
    const UNIT_KEYS = ['datePicker.presets.weeks', 'datePicker.presets.months', 'datePicker.presets.years'];

    /** A preset's testid: its key, lowercased. */
    const testIdOf = (key: QuickPreset): string => `date-preset-${key.toLowerCase()}`;
    /** How a count preset reads in the marker locale. */
    const countLabel = ({unit, n}: CountPreset): string => marked(`datePicker.presets.${unit}`, {n});

    beforeEach(async () => {
        await useMarkerLocale(Object.fromEntries(UNIT_KEYS.map((key) => [key, ['n']])));
    });

    afterEach(async () => {
        await setupI18n('en');
    });

    /** Mount with `activePreset` bound, as the pages do: `preset.value` is what they would write to their URL. */
    function mountBound(props: Record<string, unknown> = {}) {
        const preset = boundState<QuickPreset | 'custom' | null>(null);
        const view = render(DateRangePicker, {
            props: {
                start: DEF_START,
                end: DEF_END,
                onchange: vi.fn(),
                ...props,
                get activePreset() {
                    return preset.value;
                },
                set activePreset(next: QuickPreset | 'custom' | null) {
                    preset.value = next;
                },
            },
        });
        return {preset, ...view};
    }

    /** Click each preset in turn, noting the key it hands to `activePreset`. */
    async function keysCarried(presets: readonly CountPreset[], preset: {value: QuickPreset | 'custom' | null}): Promise<Record<string, unknown>> {
        const carried: Record<string, unknown> = {};
        for (const {key} of presets) {
            await fireEvent.click(screen.getByTestId(testIdOf(key)));
            carried[key] = preset.value;
        }
        return carried;
    }

    it('the four catalogues have weeks, months and years, each showing its count through {n}', () => {
        expect(catalogueGaps(UNIT_KEYS), 'key → the catalogues with no string for it').toEqual({});
        const countless = UNIT_KEYS.flatMap((key) => Object.entries(CATALOGUES).flatMap(([lang, catalogue]) => (String(leafOf(catalogue, key)).includes('{n}') ? [] : [`${lang}: ${key}`])));
        expect(countless, 'a count message without its {n}').toEqual([]);
    });

    it('labels each count preset of the row from the catalogue, its count as n, beside YTD and MAX — testids and keys unchanged', async () => {
        expect(get(t)('datePicker.presets.weeks', {values: {n: 1}}), 'control: the marker locale reads a count message called as the contract says').toBe(marked('datePicker.presets.weeks', {n: 1}));
        const {preset, container} = mountBound();
        const labels = Object.fromEntries(quickRow(container).flatMap((id) => (id === 'date-preset-custom' ? [] : [[id, screen.getByTestId(id).textContent?.trim()]])));

        expect(await keysCarried(ROW_COUNTS, preset), 'a count preset no longer hands its own key to activePreset').toEqual(Object.fromEntries(ROW_COUNTS.map(({key}) => [key, key])));
        expect(labels).toEqual({
            ...Object.fromEntries(ROW_COUNTS.map((count) => [testIdOf(count.key), countLabel(count)])),
            'date-preset-ytd': marked('datePicker.presets.ytd'),
            'date-preset-max': marked('datePicker.presets.max'),
        });
    });

    it('labels the jolly year presets the toolbar adds the same way, and measures the labels it draws', async () => {
        // jsdom has no layout: every box measures zero, the toolbar finds no room and draws no jolly
        // preset. Here a preset is 40px wide and anything else 2000px: room for all six. A preset is a drawn button or
        // one of its measuring copies, an inert span drawn with the same `lf-btn` recipe.
        const room = vi.spyOn(Element.prototype, 'getBoundingClientRect').mockImplementation(function (this: Element) {
            const width = this.tagName === 'BUTTON' || this.classList.contains('lf-btn') ? 40 : 2000;
            return {x: 0, y: 0, top: 0, left: 0, right: width, bottom: 20, width, height: 20, toJSON: () => ({})} as DOMRect;
        });
        try {
            const {preset, container} = mountBound({align: 'start', compact: true});
            const jollies = [...JOLLY_COUNTS.map(({key}) => key), ...PERIOD_JOLLIES].map(testIdOf);
            await waitFor(() => expect(quickRow(container), 'premise: given room, the toolbar draws every jolly preset').toEqual(expect.arrayContaining(jollies)));
            const drawn = Object.fromEntries(jollies.map((id) => [id, screen.getByTestId(id).textContent?.trim() ?? '']));

            // The toolbar sizes its jolly presets from a hidden copy of them: it must measure what it draws.
            const measured = [...container.querySelectorAll('[aria-hidden="true"] [inert]')].map((copy) => copy.textContent?.trim() ?? '');
            expect(measured.sort(), 'the toolbar measures other labels than the jolly presets it draws').toEqual(Object.values(drawn).sort());
            expect(await keysCarried(JOLLY_COUNTS, preset), 'a jolly preset no longer hands its own key to activePreset').toEqual(Object.fromEntries(JOLLY_COUNTS.map(({key}) => [key, key])));
            expect(drawn).toEqual({
                ...Object.fromEntries(JOLLY_COUNTS.map((count) => [testIdOf(count.key), countLabel(count)])),
                ...Object.fromEntries(PERIOD_JOLLIES.map((key) => [testIdOf(key), marked(`datePicker.presets.${key.toLowerCase()}`)])),
            });
        } finally {
            room.mockRestore();
        }
    });
});

// ---------------------------------------------------------------------------
// Y-N65 — no range of a single day (decision of the developer, 19/10).
//
// «In every date-range picker of the app the same day cannot be chosen twice: a
// second click on the same date is ignored, and the day shows the same "you can't
// go there" cursor as the future days.» For each way into the range:
//   - the calendar: after a first click on X (pending), a second click on X is
//     ignored — nothing published, the calendar stays open, X stays pending, and
//     the next day clicked closes the range — and hovering X previews nothing;
//   - a typed date equal to the other end's date is refused like a typed future
//     date: it stays in its field, red once armed (blur/Enter), nothing published;
//     it is applied once the other end moves away from it;
//   - an arrow step landing on the other end's date goes one day further in the
//     same direction (the swap still applies), and does nothing when that day is a
//     future the picker refuses;
//   - a typed date with the other end empty, or on a min/max sentinel, leaves that
//     end as it is: the swap is between two real dates only.
// A range of one day already saved stays as it is (no code, nothing to pin here).
// The cursor itself is CalendarMonth's (`disabled`, its Y-N65 describe).
//
// Read through what the picker publishes: the onchange payload, `data-open`, the
// fields' value and `data-invalid`, the grids' `data-state`. Dates are in 2024,
// past whatever today is, except the arrow case at the ceiling, which freezes the
// clock (`FROZEN_NOW`: today is Friday 14 June 2024 there).
// ---------------------------------------------------------------------------

describe('DateRangePicker — no range of a single day (Y-N65)', () => {
    /** The day clicked first: after the committed range's end (2024-02-20), so its published state is `pending`, not `in-range`. */
    const X = '2024-02-25';
    /** The date typed where the other end is empty or a sentinel. */
    const TYPED = '2024-02-10';

    /** A hover over a day: the grid hears it on the day's <td> (`mouseenter`, which does not bubble), not on the button. */
    async function hover(cell: HTMLButtonElement): Promise<void> {
        const td = cell.closest('td');
        if (!td) throw new Error(`the day ${cell.dataset.iso} sits in no table cell`);
        await fireEvent.mouseEnter(td);
    }

    /** What both grids publish, day by day: `grid:iso` → `data-state`. */
    function dayStates(): Record<string, string> {
        return Object.fromEntries(grids().flatMap((grid, index) => [...grid.querySelectorAll<HTMLButtonElement>('[data-testid="calendar-day"]')].map((cell) => [`${index}:${cell.dataset.iso}`, cell.dataset.state ?? ''])));
    }

    it('a second click on the pending day is ignored — nothing published, the calendar stays open, the day stays pending — and the next day clicked closes the range', async () => {
        // Today: the second click on X closes the range X–X — onchange('2024-02-25', '2024-02-25') — and the calendar.
        const {startInput, onchange, root} = setup({start: '2024-01-15', end: '2024-02-20'});
        await fireEvent.focus(startInput); // left = Jan, right = Feb 2024
        await fireEvent.click(dayIn(1, X));
        expect(dayIn(1, X), 'precondition: the first click left X pending').toHaveAttribute('data-state', 'pending');

        await fireEvent.click(dayIn(1, X));

        expect(onchange, 'the second click on the pending day published a range of one day').not.toHaveBeenCalled();
        expect(root, 'the second click on the pending day closed the calendar').toHaveAttribute('data-open', 'true');
        expect(dayIn(1, X), 'the pending day was dropped').toHaveAttribute('data-state', 'pending');

        await fireEvent.click(dayIn(0, '2024-01-10'));
        expect(onchange, 'the next day clicked does not close the range from the pending one, once and sorted').toHaveBeenCalledExactlyOnceWith('2024-01-10', X);
        expect(root).toHaveAttribute('data-open', 'false');
    });

    it('hovering the pending day previews no range of one day — every day keeps its state — while hovering another day previews as today', async () => {
        // Today: hovering X while X is pending previews the range X–X: X turns `range-start`, and the committed range's
        // days drop their `range-start`/`in-range`/`range-end`, as under any preview.
        const {startInput} = setup({start: '2024-01-15', end: '2024-02-20'});
        await fireEvent.focus(startInput);
        await fireEvent.click(dayIn(1, X));
        const pendingOnly = dayStates();
        expect(pendingOnly[`1:${X}`], 'precondition: X is pending').toBe('pending');

        await hover(dayIn(1, X));

        const hovered = dayStates();
        expect({x: hovered[`1:${X}`], changed: Object.keys(hovered).filter((key) => hovered[key] !== pendingOnly[key])}, 'hovering the pending day previewed a range of one day').toEqual({x: 'pending', changed: []});

        // Control: another day is previewed as today — it and X are the ends, the days between them in range.
        await hover(dayIn(1, '2024-02-22'));
        expect(['2024-02-22', '2024-02-23', '2024-02-24', X].map((iso) => dayIn(1, iso).getAttribute('data-state'))).toEqual(['range-start', 'in-range', 'in-range', 'range-end']);
    });

    it.each([
        {field: 'start', typed: DEF_END, arm: 'blur'},
        {field: 'end', typed: DEF_START, arm: 'Enter'},
    ] as const)('a date typed in «$field» equal to the other end’s is refused like a future date — kept in the field, red once armed by $arm, nothing published', async ({field, typed, arm}) => {
        // Today: it is accepted — the range collapses on that day, onchange(typed, typed) — and the field is not red.
        const {startInput, endInput, onchange} = setup();
        const input = field === 'start' ? startInput : endInput;
        await fireEvent.focus(input);
        await type(input, typed);
        if (arm === 'blur') await fireEvent.blur(input);
        else await fireEvent.keyDown(input, {key: 'Enter'});
        await tick();

        expect({shown: input.value, invalid: input.getAttribute('data-invalid'), published: onchange.mock.calls}, 'the day of the other end was accepted: a range of one day').toEqual({shown: typed, invalid: 'true', published: []});
    });

    it('GUARD: «Da» typed as the old «A», then a new «A» — the range is published once, from the typed «Da» to the new «A»', async () => {
        // Green today, by another road: today the typed «Da» is accepted at once, as the one-day draft 02-20–02-20, and
        // the new «A» moves that draft's end — one onchange('2024-02-20', '2024-03-05') once focus leaves the picker.
        // After the cure the typed «Da» is refused (the case above) and must be applied once the new «A» differs from it:
        // the same single publish, both fields on it, neither red.
        const {startInput, endInput, onchange} = setup({compact: true, start: '2024-01-15', end: '2024-02-20'});
        await fireEvent.focus(startInput);
        await type(startInput, '2024-02-20');
        await fireEvent.blur(startInput, {relatedTarget: endInput}); // on to «A»: still inside the picker, nothing published
        await fireEvent.focus(endInput);
        await type(endInput, '2024-03-05');
        await fireEvent.blur(endInput); // out of the picker

        await waitFor(() => expect(onchange).toHaveBeenCalled());
        expect(onchange).toHaveBeenCalledExactlyOnceWith('2024-02-20', '2024-03-05');
        expect({start: startInput.value, end: endInput.value, startInvalid: startInput.getAttribute('data-invalid'), endInvalid: endInput.getAttribute('data-invalid')}).toEqual({start: '2024-02-20', end: '2024-03-05', startInvalid: 'false', endInvalid: 'false'});
    });

    it('an arrow step landing on the other end’s date goes one day further, and the swap still applies: «A» 03-11 ArrowDown, «Da» 03-10 → (03-09, 03-10)', async () => {
        // Today: the step lands on 03-10, the start's date, and stays there — leaving the picker publishes
        // onchange('2024-03-10', '2024-03-10').
        const {endInput, onchange} = setup({start: '2024-03-10', end: '2024-03-11'});
        await fireEvent.focus(endInput);
        await fireEvent.keyDown(endInput, {key: 'ArrowDown'});
        await fireEvent.keyUp(endInput, {key: 'ArrowDown'});
        await tick();

        await fireEvent.click(document.body); // leaving the picker publishes the stepped range
        expect(onchange, 'the step stopped on the other end’s date: a range of one day').toHaveBeenCalledExactlyOnceWith('2024-03-09', '2024-03-10');
    });

    it('an arrow step whose day further on would be a refused future does nothing: «Da» yesterday ArrowUp, «A» today', async () => {
        // Today: the step lands on today, the end's date, and stays there — the start field reads today, and leaving the
        // picker publishes onchange(today, today).
        vi.setSystemTime(FROZEN_NOW);
        try {
            const {startInput, onchange} = setup({start: offsetISO(-1), end: todayISO()});
            await fireEvent.focus(startInput);
            await fireEvent.keyDown(startInput, {key: 'ArrowUp'});
            await fireEvent.keyUp(startInput, {key: 'ArrowUp'});
            await tick();
            const shown = startInput.value; // focused: the ISO date the field holds

            await fireEvent.click(document.body);
            expect({shown, published: onchange.mock.calls}, 'the step collapsed the range on today').toEqual({shown: offsetISO(-1), published: []});
        } finally {
            vi.useRealTimers();
        }
    });

    it.each([
        {range: 'an empty', start: '', end: '', field: 'start', published: [TYPED, '']},
        {range: 'an empty', start: '', end: '', field: 'end', published: ['', TYPED]},
        {range: 'a MAX (min–max)', start: 'min', end: 'max', field: 'start', published: [TYPED, 'max']},
        {range: 'a MAX (min–max)', start: 'min', end: 'max', field: 'end', published: ['min', TYPED]},
    ] as const)('$range range: a date typed in «$field» leaves the other end as it is', async ({start, end, field, published}) => {
        // Today: the other end is filled with the typed date — onchange(TYPED, TYPED), a range of one day.
        const {startInput, endInput, onchange} = setup({start, end});
        const input = field === 'start' ? startInput : endInput;
        await fireEvent.focus(input);
        await type(input, TYPED);
        await fireEvent.blur(input);

        await waitFor(() => expect(onchange).toHaveBeenCalled());
        expect(onchange.mock.calls, 'the other end was filled with the typed date').toEqual([published]);
    });

    it('GUARD: two adjacent days still make a range — published once, sorted, and the calendar closes', async () => {
        // Green today and after: the refusal is of one day, not of a short range.
        const {startInput, onchange, root} = setup({start: '2024-01-15', end: '2024-02-20'});
        await fireEvent.focus(startInput);
        await fireEvent.click(dayIn(1, X));
        await fireEvent.click(dayIn(1, '2024-02-24'));

        expect(onchange).toHaveBeenCalledExactlyOnceWith('2024-02-24', X);
        expect(root).toHaveAttribute('data-open', 'false');
    });
});
