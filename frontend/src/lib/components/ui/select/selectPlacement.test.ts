// @vitest-environment jsdom
/**
 * Where the three selects put their list (FS-P2: moved onto the placement engine, `utils/layout/anchoredPlacement.ts`).
 *
 * Written against each select's own hand-made placement before the move, over a grid of trigger positions in a
 * 1000 × 800 viewport, ties included: the snapshots are what the old code answered, so a difference after the move is
 * either a parameter missing or a change declared in the lot. jsdom lays nothing out, so the trigger's box is stubbed
 * (200 × 36 at each grid point) and so is the list's (`PANEL_HEIGHT` high), and the geometry is read from the list's
 * inline style. What is recorded is the geometry seen on screen, not the CSS that produces it: a list anchored by its
 * `bottom` edge is reported with the `top` its height gives.
 *
 * - `SimpleSelect`: 20 px from every edge; `auto` opens above when below is under 200 px and above is larger; the
 *   height between 120 and 240 px.
 * - `SearchSelect`: 80 px from the top and bottom edges (a modal's footer, Bugfix-3 §U15) but 8 px from the sides; the
 *   side and the height counted in whole 44 px rows, at most `maxVisibleItems`.
 * - `TreeSelect`: 16 px kept below; above when below is under 360 px and larger above; 8 px from the sides.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {createRawSnippet} from 'svelte';
import {cleanup, fireEvent, render, screen, setupI18n} from '$test/component';
import type {SelectOption} from './types';
import type {TreeSelectGroup, TreeSelectItem} from './treeSelect';
import SimpleSelect from './SimpleSelect.svelte';
import SearchSelect from './SearchSelect.svelte';
import TreeSelect from './TreeSelect.svelte';

const VIEWPORT = {width: 1000, height: 800};
const TRIGGER = {width: 200, height: 36};
const PANEL_HEIGHT = 180;
const TEST_ID = 'probe';

/** Trigger tops of the grid: the top edge, the middle, the bands where each select changes side, the bottom edge. */
const TOPS = [20, 150, 300, 420, 470, 500, 530, 560, 600, 640, 700, 760];
/** Trigger lefts: against the left edge, the middle, against the right edge. */
const LEFTS = [4, 300, 900];

let triggerAt = {left: 0, top: 0};

function rect(left: number, top: number, width: number, height: number): DOMRect {
    return {left, top, width, height, right: left + width, bottom: top + height, x: left, y: top, toJSON: () => ({})} as DOMRect;
}

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    vi.stubGlobal('innerWidth', VIEWPORT.width);
    vi.stubGlobal('innerHeight', VIEWPORT.height);
    vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockImplementation(function (this: HTMLElement) {
        // The select's own container is the anchor of every one of them.
        if (this.dataset.testid === TEST_ID) return rect(triggerAt.left, triggerAt.top, TRIGGER.width, TRIGGER.height);
        return rect(0, 0, 300, PANEL_HEIGHT);
    });
});

afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
});

const px = (value: string): number | null => (value === '' ? null : Number.parseFloat(value));

/** The list's geometry on screen, as one line: side, top, left, width (min-width for SimpleSelect), max-height. */
function geometry(panel: HTMLElement, heightHolder: HTMLElement = panel): string {
    const top = px(panel.style.top);
    const bottom = px(panel.style.bottom);
    const panelTop = top ?? window.innerHeight - (bottom ?? 0) - PANEL_HEIGHT;
    const side = panelTop < triggerAt.top ? 'above' : 'below';
    const width = panel.style.width.endsWith('px') ? panel.style.width : panel.style.minWidth;
    return `${triggerAt.left},${triggerAt.top} → ${side} top=${panelTop} left=${panel.style.left} w=${width} maxH=${heightHolder.style.maxHeight || '-'}`;
}

const SIMPLE_OPTIONS: SelectOption[] = [
    {value: 'a', label: 'Alpha'},
    {value: 'b', label: 'Beta'},
];

async function simpleSelect(position: 'top' | 'bottom' | 'auto'): Promise<string> {
    render(SimpleSelect, {value: '', options: SIMPLE_OPTIONS, testId: TEST_ID, dropdownPosition: position});
    await fireEvent.click(screen.getByTestId(`${TEST_ID}-button`));
    return geometry(screen.getByTestId(`${TEST_ID}-dropdown`));
}

async function searchSelect(position: 'top' | 'bottom' | 'auto', maxVisibleItems = 6): Promise<string> {
    const options: SelectOption[] = Array.from({length: 30}, (_, i) => ({value: `o${i}`, label: `Option ${i}`}));
    render(SearchSelect, {value: '', options, testId: TEST_ID, dropdownPosition: position, dropdownMinWidth: 280, maxVisibleItems});
    await fireEvent.click(screen.getByTestId(`${TEST_ID}-trigger`));
    const list = screen.getByRole('listbox');
    return geometry(list.parentElement as HTMLElement, list);
}

const itemSnippet = createRawSnippet<[TreeSelectItem]>((item) => ({render: () => `<span>${item().value}</span>`}));
const TREE: TreeSelectGroup[] = [{key: 'g', label: 'Group', subtitle: 'Sub', items: [{value: 'x', searchText: 'x'}]}];

async function treeSelect(): Promise<string> {
    render(TreeSelect, {groups: TREE, testId: TEST_ID, item: itemSnippet});
    await fireEvent.click(screen.getByTestId(`${TEST_ID}-button`));
    return geometry(document.querySelector<HTMLElement>('[role="tree"], [role="listbox"]') as HTMLElement);
}

async function grid(open: () => Promise<string>): Promise<string[]> {
    const lines: string[] = [];
    for (const left of LEFTS) {
        for (const top of TOPS) {
            triggerAt = {left, top};
            lines.push(await open());
            cleanup();
        }
    }
    return lines;
}

describe('SimpleSelect — where the list goes', () => {
    it('auto', async () => {
        expect(await grid(() => simpleSelect('auto'))).toMatchInlineSnapshot(`
          [
            "4,20 → below top=60 left=20px w=200px maxH=240px",
            "4,150 → below top=190 left=20px w=200px maxH=240px",
            "4,300 → below top=340 left=20px w=200px maxH=240px",
            "4,420 → below top=460 left=20px w=200px maxH=240px",
            "4,470 → below top=510 left=20px w=200px maxH=240px",
            "4,500 → below top=540 left=20px w=200px maxH=240px",
            "4,530 → below top=570 left=20px w=200px maxH=214px",
            "4,560 → above top=376 left=20px w=200px maxH=240px",
            "4,600 → above top=416 left=20px w=200px maxH=240px",
            "4,640 → above top=456 left=20px w=200px maxH=240px",
            "4,700 → above top=516 left=20px w=200px maxH=240px",
            "4,760 → above top=576 left=20px w=200px maxH=240px",
            "300,20 → below top=60 left=300px w=200px maxH=240px",
            "300,150 → below top=190 left=300px w=200px maxH=240px",
            "300,300 → below top=340 left=300px w=200px maxH=240px",
            "300,420 → below top=460 left=300px w=200px maxH=240px",
            "300,470 → below top=510 left=300px w=200px maxH=240px",
            "300,500 → below top=540 left=300px w=200px maxH=240px",
            "300,530 → below top=570 left=300px w=200px maxH=214px",
            "300,560 → above top=376 left=300px w=200px maxH=240px",
            "300,600 → above top=416 left=300px w=200px maxH=240px",
            "300,640 → above top=456 left=300px w=200px maxH=240px",
            "300,700 → above top=516 left=300px w=200px maxH=240px",
            "300,760 → above top=576 left=300px w=200px maxH=240px",
            "900,20 → below top=60 left=780px w=200px maxH=240px",
            "900,150 → below top=190 left=780px w=200px maxH=240px",
            "900,300 → below top=340 left=780px w=200px maxH=240px",
            "900,420 → below top=460 left=780px w=200px maxH=240px",
            "900,470 → below top=510 left=780px w=200px maxH=240px",
            "900,500 → below top=540 left=780px w=200px maxH=240px",
            "900,530 → below top=570 left=780px w=200px maxH=214px",
            "900,560 → above top=376 left=780px w=200px maxH=240px",
            "900,600 → above top=416 left=780px w=200px maxH=240px",
            "900,640 → above top=456 left=780px w=200px maxH=240px",
            "900,700 → above top=516 left=780px w=200px maxH=240px",
            "900,760 → above top=576 left=780px w=200px maxH=240px",
          ]
        `);
    });

    it('a fixed side', async () => {
        triggerAt = {left: 300, top: 700};
        expect(await simpleSelect('bottom')).toMatchInlineSnapshot(`"300,700 → below top=740 left=300px w=200px maxH=120px"`);
        cleanup();
        triggerAt = {left: 300, top: 20};
        expect(await simpleSelect('top')).toMatchInlineSnapshot(`"300,20 → above top=-164 left=300px w=200px maxH=120px"`);
    });
});

describe('SimpleSelect — a list opened above, after a scroll (FS-P2)', () => {
    it('stays above its trigger: it used to jump onto the trigger, its top at the trigger top', async () => {
        triggerAt = {left: 300, top: 700};
        const before = await simpleSelect('auto');
        expect(before).toContain('above top=516');
        // The page scrolls by 100 px: the trigger moves up with it, and the list follows.
        triggerAt = {left: 300, top: 600};
        await fireEvent.scroll(window);
        expect(geometry(screen.getByTestId(`${TEST_ID}-dropdown`))).toBe('300,600 → above top=416 left=300px w=200px maxH=240px');
    });
});

describe('SearchSelect — where the list goes', () => {
    it('auto', async () => {
        expect(await grid(() => searchSelect('auto'))).toMatchInlineSnapshot(`
          [
            "4,20 → below top=60 left=8px w=280px maxH=264px",
            "4,150 → below top=190 left=8px w=280px maxH=264px",
            "4,300 → below top=340 left=8px w=280px maxH=264px",
            "4,420 → below top=460 left=8px w=280px maxH=264px",
            "4,470 → above top=286 left=8px w=280px maxH=264px",
            "4,500 → above top=316 left=8px w=280px maxH=264px",
            "4,530 → above top=346 left=8px w=280px maxH=264px",
            "4,560 → above top=376 left=8px w=280px maxH=264px",
            "4,600 → above top=416 left=8px w=280px maxH=264px",
            "4,640 → above top=456 left=8px w=280px maxH=264px",
            "4,700 → above top=516 left=8px w=280px maxH=264px",
            "4,760 → above top=576 left=8px w=280px maxH=264px",
            "300,20 → below top=60 left=300px w=280px maxH=264px",
            "300,150 → below top=190 left=300px w=280px maxH=264px",
            "300,300 → below top=340 left=300px w=280px maxH=264px",
            "300,420 → below top=460 left=300px w=280px maxH=264px",
            "300,470 → above top=286 left=300px w=280px maxH=264px",
            "300,500 → above top=316 left=300px w=280px maxH=264px",
            "300,530 → above top=346 left=300px w=280px maxH=264px",
            "300,560 → above top=376 left=300px w=280px maxH=264px",
            "300,600 → above top=416 left=300px w=280px maxH=264px",
            "300,640 → above top=456 left=300px w=280px maxH=264px",
            "300,700 → above top=516 left=300px w=280px maxH=264px",
            "300,760 → above top=576 left=300px w=280px maxH=264px",
            "900,20 → below top=60 left=712px w=280px maxH=264px",
            "900,150 → below top=190 left=712px w=280px maxH=264px",
            "900,300 → below top=340 left=712px w=280px maxH=264px",
            "900,420 → below top=460 left=712px w=280px maxH=264px",
            "900,470 → above top=286 left=712px w=280px maxH=264px",
            "900,500 → above top=316 left=712px w=280px maxH=264px",
            "900,530 → above top=346 left=712px w=280px maxH=264px",
            "900,560 → above top=376 left=712px w=280px maxH=264px",
            "900,600 → above top=416 left=712px w=280px maxH=264px",
            "900,640 → above top=456 left=712px w=280px maxH=264px",
            "900,700 → above top=516 left=712px w=280px maxH=264px",
            "900,760 → above top=576 left=712px w=280px maxH=264px",
          ]
        `);
    });

    it('a fixed side', async () => {
        triggerAt = {left: 300, top: 700};
        expect(await searchSelect('bottom')).toMatchInlineSnapshot(`"300,700 → below top=740 left=300px w=280px maxH=88px"`);
        cleanup();
        triggerAt = {left: 300, top: 20};
        expect(await searchSelect('top')).toMatchInlineSnapshot(`"300,20 → above top=-164 left=300px w=280px maxH=88px"`);
    });

    it('counts whole rows: the same rows on both sides stays below, even with more pixels above', async () => {
        // 20 rows of 44 px, so the cap never decides. below = 800 − 80 − (y + 36), above = y − 80.
        // y = 376: below 308 px (7 rows), above 296 px (6) → below.
        // y = 384: below 300 px (6 rows), above 304 px (6) → below: same rows, although above has 4 px more.
        // y = 392: below 292 px (6 rows), above 312 px (7) → above.
        const lines: string[] = [];
        for (const top of [376, 384, 392]) {
            triggerAt = {left: 300, top};
            lines.push(await searchSelect('auto', 20));
            cleanup();
        }
        expect(lines).toMatchInlineSnapshot(`
          [
            "300,376 → below top=416 left=300px w=280px maxH=308px",
            "300,384 → below top=424 left=300px w=280px maxH=264px",
            "300,392 → above top=208 left=300px w=280px maxH=308px",
          ]
        `);
    });
});

describe('TreeSelect — where the list goes', () => {
    it('the 16 px band: the room above is compared with the room below as the engine measures both', async () => {
        // A 700 px high viewport, the trigger at y = 330: below 700 − 366 = 334 px, less the 16 px margin = 318 (under
        // 360, so the side is in question); above 330 px. The hand-made code compared 330 (no margin) with 318 (margin)
        // and opened above; the engine keeps 16 px on both sides, 314 against 318, and opens below (FS-P2, declared).
        // The band is 16 px wide, where the two rooms differ by less than 16 px; outside it nothing changes.
        vi.stubGlobal('innerHeight', 700);
        triggerAt = {left: 300, top: 330};
        expect(await treeSelect()).toMatchInlineSnapshot(`"300,330 → below top=370 left=300px w=390px maxH=-"`);
    });

    it('auto', async () => {
        expect(await grid(treeSelect)).toMatchInlineSnapshot(`
          [
            "4,20 → below top=60 left=8px w=390px maxH=-",
            "4,150 → below top=190 left=8px w=390px maxH=-",
            "4,300 → below top=340 left=8px w=390px maxH=-",
            "4,420 → above top=236 left=8px w=390px maxH=-",
            "4,470 → above top=286 left=8px w=390px maxH=-",
            "4,500 → above top=316 left=8px w=390px maxH=-",
            "4,530 → above top=346 left=8px w=390px maxH=-",
            "4,560 → above top=376 left=8px w=390px maxH=-",
            "4,600 → above top=416 left=8px w=390px maxH=-",
            "4,640 → above top=456 left=8px w=390px maxH=-",
            "4,700 → above top=516 left=8px w=390px maxH=-",
            "4,760 → above top=576 left=8px w=390px maxH=-",
            "300,20 → below top=60 left=300px w=390px maxH=-",
            "300,150 → below top=190 left=300px w=390px maxH=-",
            "300,300 → below top=340 left=300px w=390px maxH=-",
            "300,420 → above top=236 left=300px w=390px maxH=-",
            "300,470 → above top=286 left=300px w=390px maxH=-",
            "300,500 → above top=316 left=300px w=390px maxH=-",
            "300,530 → above top=346 left=300px w=390px maxH=-",
            "300,560 → above top=376 left=300px w=390px maxH=-",
            "300,600 → above top=416 left=300px w=390px maxH=-",
            "300,640 → above top=456 left=300px w=390px maxH=-",
            "300,700 → above top=516 left=300px w=390px maxH=-",
            "300,760 → above top=576 left=300px w=390px maxH=-",
            "900,20 → below top=60 left=602px w=390px maxH=-",
            "900,150 → below top=190 left=602px w=390px maxH=-",
            "900,300 → below top=340 left=602px w=390px maxH=-",
            "900,420 → above top=236 left=602px w=390px maxH=-",
            "900,470 → above top=286 left=602px w=390px maxH=-",
            "900,500 → above top=316 left=602px w=390px maxH=-",
            "900,530 → above top=346 left=602px w=390px maxH=-",
            "900,560 → above top=376 left=602px w=390px maxH=-",
            "900,600 → above top=416 left=602px w=390px maxH=-",
            "900,640 → above top=456 left=602px w=390px maxH=-",
            "900,700 → above top=516 left=602px w=390px maxH=-",
            "900,760 → above top=576 left=602px w=390px maxH=-",
          ]
        `);
    });
});
