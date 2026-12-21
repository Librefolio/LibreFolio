// @vitest-environment jsdom
/**
 * DataTable — the help of a column head (85 BTN-9): the help sits on the title (`dt-sort-<id>`, `use:pressable`); there
 * is no ⓘ beside it (`dt-header-tooltip-*`) and no Tooltip wrapper around it.
 *
 * - **A sortable head (R2)**: a click sorts and leaves no tooltip open — the regression: the wrapper's click used to pin
 *   the help over the sorted table. A resting mouse and a long press show the help; a long press does not sort.
 * - **A head that does not sort (R1)**: the button is not disabled. A click, a tap, Enter or Space open the help and
 *   close it again; with a guide, a long press opens the guide.
 * - **A guide** (`headerTooltipUrl`): the help ends with a link (`tip-guide-link`) that opens the guide in a new tab, and
 *   the body is a group named by the column's title; Shift+Enter on the title opens it, announced by
 *   `aria-keyshortcuts`.
 * - **The help is the head's description**, never its name. The name line appears in the help only when the title is
 *   cut (its `.header-text` wider than it shows, or past its cell): jsdom has no layout, so the sizes are stubbed.
 * - **A head with no help** that does not sort stays a disabled button, with no description.
 *
 * Pointer events are MouseEvents of that name with `pointerType`, all `pressable` reads; the clock is faked and stepped
 * where a rest or a long press is the subject. Every text asserted is the test's own column definition.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {flushSync} from 'svelte';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {HOVER_DELAY_MS, LONG_PRESS_MS} from '$lib/components/ui/button/pressable.svelte';
import DataTable from './DataTable.svelte';
import type {ColumnDef} from './types';
import {loadKatex} from '$lib/utils/katexLoader.svelte';

interface Row {
    id: string;
    name: string;
}

const DOC_URL = 'https://example.com/yoc-guide';
const HELP = 'Controlled YOC summary';
const storage = new Map<string, string>();
let fakeTimersActive = false;

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    storage.clear();
    vi.stubGlobal('localStorage', {
        getItem: (key: string) => storage.get(key) ?? null,
        setItem: (key: string, value: string) => void storage.set(key, value),
        removeItem: (key: string) => void storage.delete(key),
    });
});

afterEach(() => {
    if (fakeTimersActive) vi.runOnlyPendingTimers();
    cleanup();
    if (fakeTimersActive) {
        vi.clearAllTimers();
        vi.useRealTimers();
        fakeTimersActive = false;
    }
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
});

function column(extra: Partial<ColumnDef<Row>> = {}): ColumnDef<Row> {
    return {
        id: 'name',
        header: 'Name',
        type: 'text',
        cell: (row) => row.name,
        getValue: (row) => row.name,
        headerTooltip: HELP,
        filterable: false,
        resizable: false,
        ...extra,
    };
}

async function mountTable(extra: Partial<ColumnDef<Row>> = {}, props: Record<string, unknown> = {}) {
    render(DataTable, {
        data: [
            {id: 'r1', name: 'Bravo'},
            {id: 'r2', name: 'Alpha'},
        ],
        columns: [column(extra)] as ColumnDef<unknown>[],
        getRowId: ((row: Row) => row.id) as (row: unknown) => string,
        storageKey: `header-help-${Math.random()}`,
        enableSelection: false,
        enableActions: false,
        enableColumnFilters: false,
        enableColumnResize: false,
        ...props,
    });
    await waitFor(() => expect(document.querySelector('tbody tr[data-row-id="r1"]')).not.toBeNull());
    return screen.getByTestId('dt-sort-name');
}

const head = () => screen.getByTestId('dt-header-name');
const body = () => document.querySelector<HTMLElement>('[data-testid="tooltip-content"]');
const rowOrder = () => [...document.querySelectorAll<HTMLElement>('tbody tr[data-row-id]')].map((row) => row.dataset.rowId);

function useFakeTimers() {
    vi.useFakeTimers();
    fakeTimersActive = true;
}

async function advance(ms: number) {
    await vi.advanceTimersByTimeAsync(ms);
    flushSync();
}

function pointer(element: Element, type: string, pointerType: 'touch' | 'mouse') {
    const event = new MouseEvent(type, {bubbles: type !== 'pointerenter' && type !== 'pointerleave', cancelable: true, clientX: 10, clientY: 10});
    Object.defineProperty(event, 'pointerType', {value: pointerType});
    element.dispatchEvent(event);
    flushSync();
}

/** A browser's click with a click count (a tap, a mouse button); `detail` 0 is the keyboard's. `false`: cancelled. */
function clickAt(element: Element, detail = 1): boolean {
    const event = new MouseEvent('click', {bubbles: true, cancelable: true, detail});
    const notCancelled = element.dispatchEvent(event);
    flushSync();
    return notCancelled;
}

function mouseClick(element: Element) {
    pointer(element, 'pointerdown', 'mouse');
    pointer(element, 'pointerup', 'mouse');
    clickAt(element);
}

function tap(element: Element) {
    pointer(element, 'pointerdown', 'touch');
    pointer(element, 'pointerup', 'touch');
    clickAt(element);
}

async function longPress(element: Element) {
    pointer(element, 'pointerdown', 'touch');
    await advance(LONG_PRESS_MS);
}

function openSpy() {
    return vi.spyOn(window, 'open').mockImplementation(() => null);
}

describe('DataTable — no ⓘ and no wrapper: the help is on the title', () => {
    it.each([
        {name: 'with a guide', extra: {headerTooltipUrl: DOC_URL}},
        {name: 'without a guide', extra: {}},
    ])('$name: no dt-header-tooltip-*, no link in the head', async ({extra}) => {
        const title = await mountTable(extra);
        expect(head().querySelectorAll('[data-testid^="dt-header-tooltip-"]')).toHaveLength(0);
        expect(head().querySelectorAll('a')).toHaveLength(0);
        expect(title.closest('.tooltip-wrapper'), 'the title is not inside a Tooltip wrapper').toBeNull();
    });

    it('the help is the head’s description, never its name', async () => {
        const title = await mountTable();
        expect(title).toHaveAccessibleDescription(HELP);
        expect(title).toHaveAccessibleName('Name');
        expect(title.textContent).not.toContain(HELP);
        expect(title).not.toHaveAttribute('title');
    });
});

describe('DataTable — a sortable head with a help (R2)', () => {
    it('a mouse click sorts, and no tooltip stays open (the regression)', async () => {
        const title = await mountTable();
        expect(rowOrder()).toEqual(['r1', 'r2']);
        mouseClick(title);
        await waitFor(() => expect(head()).toHaveAttribute('data-sort', 'asc'));
        expect(rowOrder()).toEqual(['r2', 'r1']);
        expect(body(), 'a click on the title sorts and pins nothing').toBeNull();
        mouseClick(title);
        await waitFor(() => expect(head()).toHaveAttribute('data-sort', 'desc'));
        expect(body()).toBeNull();
    });

    it('a plain click (a test, a screen reader) sorts and shows nothing', async () => {
        const title = await mountTable();
        await fireEvent.click(title);
        await waitFor(() => expect(head()).toHaveAttribute('data-sort', 'asc'));
        expect(body()).toBeNull();
    });

    it('a resting mouse shows the help; the click then sorts and closes it, and the rest does not reopen it', async () => {
        const title = await mountTable();
        useFakeTimers();
        pointer(title, 'pointerenter', 'mouse');
        await advance(HOVER_DELAY_MS);
        expect(body()?.textContent).toBe(HELP);
        expect(body()).toHaveAttribute('role', 'tooltip');
        mouseClick(title);
        expect(head()).toHaveAttribute('data-sort', 'asc');
        expect(body()).toBeNull();
        await advance(HOVER_DELAY_MS * 2);
        expect(body(), 'quiet until the pointer leaves').toBeNull();
    });

    it('a long press shows the help and does not sort; its release’s click is dropped', async () => {
        const title = await mountTable();
        useFakeTimers();
        await longPress(title);
        expect(body()?.textContent).toBe(HELP);
        pointer(title, 'pointerup', 'touch');
        expect(clickAt(title), 'the release’s click is dropped').toBe(false);
        expect(head()).toHaveAttribute('data-sort', 'none');
        expect(rowOrder()).toEqual(['r1', 'r2']);
        expect(body(), 'the help stays').not.toBeNull();
    });

    it('a tap sorts', async () => {
        const title = await mountTable();
        useFakeTimers();
        tap(title);
        expect(head()).toHaveAttribute('data-sort', 'asc');
        expect(body()).toBeNull();
    });

    it('with a guide a long press shows the help and its link, and opens no guide', async () => {
        const open = openSpy();
        const title = await mountTable({headerTooltipUrl: DOC_URL});
        useFakeTimers();
        await longPress(title);
        expect(within(body()!).getByTestId('tip-guide-link')).toBeInTheDocument();
        expect(open).not.toHaveBeenCalled();
        expect(head()).toHaveAttribute('data-sort', 'none');
    });

    it('a formula in the help is typeset, never shown raw', async () => {
        await loadKatex(); // KaTeX comes with the first formula (FS-A2): here it has arrived
        const title = await mountTable({headerTooltip: '$\\frac{365}{d}$'});
        useFakeTimers();
        await longPress(title);
        expect(body()?.querySelector('.katex')).not.toBeNull();
        expect(body()?.textContent).not.toContain('$');
    });
});

describe('DataTable — a head with a help that does not sort (R1)', () => {
    it.each([
        {name: 'sortable: false', extra: {sortable: false}, props: {}},
        {name: 'a table without sorting', extra: {}, props: {enableSorting: false}},
    ])('$name: not disabled; a click opens the help, the next closes it; nothing sorts', async ({extra, props}) => {
        const title = await mountTable(extra, props);
        expect(title).not.toBeDisabled();
        expect(title).not.toHaveAttribute('disabled');
        mouseClick(title);
        expect(body()?.textContent).toBe(HELP);
        mouseClick(title);
        expect(body()).toBeNull();
        expect(head()).toHaveAttribute('data-sort', 'none');
        expect(rowOrder()).toEqual(['r1', 'r2']);
    });

    it('a tap opens it, the next tap closes it', async () => {
        const title = await mountTable({sortable: false});
        tap(title);
        expect(body()?.textContent).toBe(HELP);
        tap(title);
        expect(body()).toBeNull();
    });

    it('Enter or Space (a click with detail 0) open it and close it again', async () => {
        const title = await mountTable({sortable: false});
        clickAt(title, 0);
        expect(body()?.textContent).toBe(HELP);
        clickAt(title, 0);
        expect(body()).toBeNull();
    });

    it('with a guide, a long press opens the guide and no help; the release’s click is dropped', async () => {
        const open = openSpy();
        const title = await mountTable({sortable: false, headerTooltipUrl: DOC_URL});
        useFakeTimers();
        pointer(title, 'pointerdown', 'touch');
        await advance(LONG_PRESS_MS - 1);
        expect(open).not.toHaveBeenCalled();
        await advance(1);
        expect(open).toHaveBeenCalledExactlyOnceWith(DOC_URL, '_blank', 'noopener,noreferrer');
        pointer(title, 'pointerup', 'touch');
        expect(clickAt(title)).toBe(false);
        expect(body()).toBeNull();
    });

    it('without a guide, a long press shows the help', async () => {
        const open = openSpy();
        const title = await mountTable({sortable: false});
        useFakeTimers();
        await longPress(title);
        expect(body()?.textContent).toBe(HELP);
        expect(open).not.toHaveBeenCalled();
    });
});

describe('DataTable — the guide of a head', () => {
    it('the help ends with the link; the body is a group named by the title; the link opens the guide and closes the help', async () => {
        const open = openSpy();
        const title = await mountTable({sortable: false, headerTooltipUrl: DOC_URL});
        mouseClick(title);
        const tip = body()!;
        expect(tip).toHaveAttribute('role', 'group');
        expect(tip).toHaveAttribute('aria-label', 'Name');
        const link = within(tip).getByTestId('tip-guide-link');
        expect(link).toHaveAttribute('href', DOC_URL);
        expect(tip.textContent?.startsWith(HELP)).toBe(true);
        pointer(link, 'pointerdown', 'mouse');
        expect(body(), 'a press on the link keeps the help').not.toBeNull();
        expect(clickAt(link)).toBe(false);
        expect(open).toHaveBeenCalledExactlyOnceWith(DOC_URL, '_blank', 'noopener,noreferrer');
        expect(body()).toBeNull();
    });

    it.each([
        {name: 'sortable', extra: {}},
        {name: 'not sortable', extra: {sortable: false}},
    ])('$name: Shift+Enter on the title opens the guide, announced; Enter alone does not', async ({extra}) => {
        const open = openSpy();
        const title = await mountTable({headerTooltipUrl: DOC_URL, ...extra});
        expect(title).toHaveAttribute('aria-keyshortcuts', 'Shift+Enter');
        const plain = new KeyboardEvent('keydown', {key: 'Enter', bubbles: true, cancelable: true});
        title.dispatchEvent(plain);
        expect(plain.defaultPrevented).toBe(false);
        expect(open).not.toHaveBeenCalled();
        const shifted = new KeyboardEvent('keydown', {key: 'Enter', shiftKey: true, bubbles: true, cancelable: true});
        title.dispatchEvent(shifted);
        expect(shifted.defaultPrevented).toBe(true);
        expect(open).toHaveBeenCalledExactlyOnceWith(DOC_URL, '_blank', 'noopener,noreferrer');
        expect(head()).toHaveAttribute('data-sort', 'none');
    });

    it('without a guide: no shortcut, no link, and the body is a tooltip', async () => {
        const open = openSpy();
        const title = await mountTable({sortable: false});
        expect(title).not.toHaveAttribute('aria-keyshortcuts');
        title.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', shiftKey: true, bubbles: true, cancelable: true}));
        expect(open).not.toHaveBeenCalled();
        mouseClick(title);
        expect(body()).toHaveAttribute('role', 'tooltip');
        expect(screen.queryByTestId('tip-guide-link')).toBeNull();
    });
});

describe('DataTable — where the help opens', () => {
    it('above the title (F10), placed against the title’s own box', async () => {
        const frames = new Map<number, FrameRequestCallback>();
        let nextFrame = 0;
        vi.stubGlobal('requestAnimationFrame', (callback: FrameRequestCallback) => {
            const id = ++nextFrame;
            frames.set(id, callback);
            return id;
        });
        vi.stubGlobal('cancelAnimationFrame', (id: number) => void frames.delete(id));
        const box = (top: number, left: number, width: number, height: number) => ({x: left, y: top, top, left, right: left + width, bottom: top + height, width, height, toJSON: () => ({})}) as DOMRect;
        const original = HTMLElement.prototype.getBoundingClientRect;
        vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockImplementation(function (this: HTMLElement) {
            if (this.dataset.testid === 'tooltip-content') return box(0, 0, 80, 20);
            if (this.dataset.testid === 'dt-sort-name') return box(100, 100, 40, 20);
            return original.call(this);
        });

        const title = await mountTable({sortable: false});
        mouseClick(title);
        const tip = body()!;
        const pending = [...frames.values()];
        frames.clear();
        pending.forEach((callback) => callback(0));
        // 100 (the title's top) − 20 (the help's height) − 8 (the gap).
        await waitFor(() => expect(tip).toHaveStyle({top: '72px'}));
    });
});

describe('DataTable — the name line of a cut title', () => {
    function cutTitle(title: HTMLElement) {
        const text = title.querySelector<HTMLElement>('.header-text')!;
        Object.defineProperty(text, 'scrollWidth', {configurable: true, value: 120});
        Object.defineProperty(text, 'clientWidth', {configurable: true, value: 60});
    }

    it('a title in view: the help alone', async () => {
        const title = await mountTable({sortable: false});
        mouseClick(title);
        expect(body()?.querySelector('strong')).toBeNull();
        expect(body()?.textContent).toBe(HELP);
    });

    it('a title cut by its width: the name in bold first, then the help', async () => {
        const title = await mountTable({sortable: false});
        cutTitle(title);
        mouseClick(title);
        expect(body()?.querySelector('strong')?.textContent).toBe('Name');
        expect(body()?.textContent).toBe(`Name\n${HELP}`);
    });

    it('a title past the end of its cell: the name too', async () => {
        const title = await mountTable({sortable: false});
        const text = title.querySelector<HTMLElement>('.header-text')!;
        const box = (left: number, width: number) => ({x: left, y: 0, left, top: 0, right: left + width, bottom: 20, width, height: 20, toJSON: () => ({})}) as DOMRect;
        text.getBoundingClientRect = () => box(0, 200);
        head().getBoundingClientRect = () => box(0, 120);
        mouseClick(title);
        expect(body()?.querySelector('strong')?.textContent).toBe('Name');
    });

    it('on a sortable head, by a long press', async () => {
        const title = await mountTable();
        cutTitle(title);
        useFakeTimers();
        await longPress(title);
        expect(body()?.textContent).toBe(`Name\n${HELP}`);
    });
});

describe('DataTable — a head with no help', () => {
    // 85 BTN-3: no longer a disabled button (it would be dimmed): plain text, with the same test id.
    it('that does not sort is plain text, not a control, with no description, no sort state and no tooltip', async () => {
        const title = await mountTable({headerTooltip: undefined, sortable: false});
        expect(title.tagName, 'the title of a head that cannot sort is not a control').not.toBe('BUTTON');
        expect(title).not.toHaveAttribute('role');
        expect(title).not.toHaveAttribute('tabindex');
        expect(title).not.toHaveAccessibleDescription();
        expect(title).not.toHaveAttribute('aria-keyshortcuts');
        expect(head()).not.toHaveAttribute('aria-sort');
        const order = [...document.querySelectorAll('tbody tr[data-row-id]')].map((row) => row.getAttribute('data-row-id'));
        expect(order, 'premise: the rows are not in name order, so a sort would move them').toEqual(['r1', 'r2']);
        await fireEvent.click(title);
        expect(
            [...document.querySelectorAll('tbody tr[data-row-id]')].map((row) => row.getAttribute('data-row-id')),
            'a click sorted the rows',
        ).toEqual(order);
        expect(body()).toBeNull();
    });

    it('that sorts: a click sorts, and there is no description', async () => {
        const title = await mountTable({headerTooltip: undefined});
        expect(title).not.toHaveAccessibleDescription();
        expect(head(), 'a sortable head says how it is sorted').toHaveAttribute('aria-sort', 'none');
        await fireEvent.click(title);
        await waitFor(() => expect(head()).toHaveAttribute('data-sort', 'asc'));
        expect(head()).toHaveAttribute('aria-sort', 'ascending');
        expect(body()).toBeNull();
    });
});
