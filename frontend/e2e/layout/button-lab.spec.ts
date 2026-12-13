/**
 * The standard button in a real browser (project 85, BTN-0), on the Button Lab: `/button-lab`, a debug-build page with
 * every case of the button and a log of what happened (`lab-log-entry`, its event in `data-event`). The test server
 * always serves a debug build, so the page is there; a release build answers it with a 404.
 *
 * Mobile project (Chromium with touch): a finger is Chromium's DevTools `Input.dispatchTouchEvent` — the browser's own
 * touch input, so the pointer events carry `pointerType` touch and the browser decides whether a click follows.
 *   - a long press on an icon shows its name and does not act; a tap acts;
 *   - a long press on a button inside a table row shows the button's name and opens no row menu (85 D6), while a long
 *     press on a cell of the same row opens the row menu (BTN-0d, the positive control); neither selects the row, and the
 *     release of the finger opens, chooses and closes nothing;
 *   - a tap on a button off with a reason shows the reason and runs nothing;
 *   - a button's name is a compact box (< 288 px, the phone width of an info tooltip); the widths of a name, a name
 *     with its reason and a help are annotated (`tooltip-widths`);
 *   - a finger's row menu opens to the left of the finger and above it near the row's right end, centred (or held at
 *     the viewport's edge) near its left end; it ends with «Select», «Copy cell» and «Copy row» after every row action.
 *     It opens from the table's own 500 ms timer (BTN-0d): whether Chromium also sent its `contextmenu` (Android's path)
 *     during the press is in the annotation `contextmenu-source` (and on stdout); there is one menu either way.
 * Desktop project: a click acts and no name follows it for 700 ms; a mouse rest shows an icon's name; a right click
 * opens a pointer's menu at the click with the same items, and the browser's own when text of the row is selected; the auto buttons' words show in a 900 px box and hide in a
 * 240 px one (`data-labels`, the toolbar's own `showActionLabels`).
 *
 * The clipboard's content is never read (that needs a permission): «Copy row» is proved by its `table.row.copied` event.
 *
 * Absence of an action is read behind a barrier: after the gesture under test, a tap on another icon must land in the
 * log first, so «no `action: edit`» means it never came, not that it had not arrived yet.
 *
 * The texts asserted (`Edit`, `Sync prices`, the reason, the log events) are props the Lab passes in English, a
 * developer's bench never translated: none comes from the catalogue. No API is called, nothing is written.
 */
import {expect, test, type Locator, type Page} from '../fixtures/playwright';
import {eventSeq, waitForEvent} from '../fixtures/app-events';

const DEBUG_ONLY = 'the Button Lab is served by the debug build only';

async function openLab(page: Page): Promise<void> {
    await page.goto('/button-lab');
    await expect(page.getByTestId('button-lab'), `the test server must serve a debug build (dev.py server --test builds one): ${DEBUG_ONLY}`).toBeVisible({timeout: 30_000});
}

const logEntries = (page: Page, event: string) => page.locator(`[data-testid="lab-log-entry"][data-event="${event}"]`);
const tooltip = (page: Page) => page.getByTestId('tooltip-content');

/**
 * The viewport centre of `locator`, brought into the middle of the viewport first: a CDP touch goes to a viewport
 * point, and a point below the fold (or under the sticky log) touches nothing. The point is hit-tested before use.
 */
async function centreOf(locator: Locator): Promise<{x: number; y: number}> {
    await expect(locator).toBeVisible();
    await locator.evaluate((el) => el.scrollIntoView({block: 'center', inline: 'center'}));
    const box = await locator.boundingBox();
    if (!box) throw new Error('the element has no box');
    const point = {x: box.x + box.width / 2, y: box.y + box.height / 2};
    expect(await locator.evaluate((el, p) => el.contains(document.elementFromPoint(p.x, p.y)), point), `the point ${point.x},${point.y} must touch the element itself`).toBe(true);
    return point;
}

/**
 * A finger rests on `locator` until `held` resolves (the condition the long press must produce), then lifts. Chromium's
 * own touch input: one finger, id 0; touchEnd carries no point, as the protocol requires.
 */
async function longPress(page: Page, locator: Locator, held: () => Promise<void>): Promise<void> {
    await pressAt(page, await centreOf(locator), held);
}

/** {@link longPress} at an explicit viewport point. */
async function pressAt(page: Page, {x, y}: {x: number; y: number}, held: () => Promise<void>): Promise<void> {
    const cdp = await page.context().newCDPSession(page);
    try {
        await cdp.send('Input.dispatchTouchEvent', {type: 'touchStart', touchPoints: [{x, y, id: 0}]});
        await held();
        await cdp.send('Input.dispatchTouchEvent', {type: 'touchEnd', touchPoints: []});
    } finally {
        await cdp.detach();
    }
}

type ProbeWindow = Window & {__lfContextMenus?: number};

/**
 * A finger's long press at `point` that opens the row menu, and still shows it once the finger has lifted. Returns
 * whether Chromium sent a `contextmenu` of its own during it (Android does) or the table's timer was alone.
 */
async function fingerRowMenu(page: Page, point: {x: number; y: number}): Promise<'native' | 'timer'> {
    await page.evaluate(() => {
        const w = window as ProbeWindow;
        w.__lfContextMenus = 0;
        window.addEventListener('contextmenu', () => (w.__lfContextMenus = (w.__lfContextMenus ?? 0) + 1), {capture: true});
    });
    await pressAt(page, point, async () => {
        await expect(page.getByTestId('context-menu')).toBeVisible({timeout: 5_000});
    });
    const source = (await page.evaluate(() => (window as ProbeWindow).__lfContextMenus ?? 0)) > 0 ? 'native' : 'timer';
    // The release (its click, a late contextmenu) neither closes the menu nor opens another.
    await expect(page.getByTestId('context-menu')).toHaveCount(1);
    await expect(page.getByTestId('context-menu')).toBeVisible();
    // Every caller's path is on stdout: a run says for each test which of the two served.
    console.log(`row menu by finger at ${point.x},${point.y}: contextmenu ${source}`);
    return source;
}

/** The viewport box of `locator`, which must be on screen. */
async function boxOf(locator: Locator): Promise<{x: number; y: number; width: number; height: number}> {
    await expect(locator).toBeVisible();
    const box = await locator.boundingBox();
    if (!box) throw new Error('the element has no box');
    return box;
}

/** Scrolls the page so that `locator`'s centre sits at `fraction` of the viewport's height (as near as the page allows). */
async function scrollToFraction(locator: Locator, fraction: number): Promise<void> {
    await locator.evaluate((el, f) => {
        const rect = el.getBoundingClientRect();
        window.scrollBy(0, rect.top + rect.height / 2 - window.innerHeight * f);
    }, fraction);
}

/** The menu's entries in DOM order: each item's test id, a separator as `—`. */
async function menuOrder(page: Page): Promise<string[]> {
    return page.getByTestId('context-menu').evaluate((menu) => [...menu.querySelectorAll('[role="menuitem"], hr')].map((el) => (el.tagName === 'HR' ? '—' : (el.getAttribute('data-testid') ?? '?'))));
}

/** The name cell of a lab row, the press target of the row menu (never a control of the row). */
const nameCell = (page: Page, rowId: string) => page.locator(`tr[data-row-id="${rowId}"] td.td-data[data-column-id="name"]`);

const GAP = 12;
const PAD = 8;

type GestureWindow = Window & {__lfGesture?: string[]};

/**
 * Records what the browser sends `locator`'s element during a gesture (pointer, touch, contextmenu, click; with the
 * time since the first one) and marks the node, so a failed long press says why: a `pointercancel` from the browser,
 * or a node the table re-rendered under the finger.
 */
async function recordGesture(locator: Locator): Promise<void> {
    await locator.evaluate((el) => {
        const w = window as GestureWindow;
        w.__lfGesture = [];
        let start = 0;
        (el as HTMLElement & {__lfMark?: boolean}).__lfMark = true;
        for (const type of ['pointerdown', 'pointermove', 'pointerup', 'pointercancel', 'touchstart', 'touchend', 'touchcancel', 'contextmenu', 'click']) {
            el.addEventListener(
                type,
                (event) => {
                    if (!start) start = event.timeStamp;
                    const pointerType = (event as PointerEvent).pointerType ? `/${(event as PointerEvent).pointerType}` : '';
                    w.__lfGesture?.push(`${type}${pointerType}@${Math.round(event.timeStamp - start)}ms`);
                },
                {capture: true},
            );
        }
    });
}

/** Runs `check`; on failure, rethrows with the gesture {@link recordGesture} recorded and whether the node survived. */
async function withGestureReport(locator: Locator, check: () => Promise<void>): Promise<void> {
    try {
        await check();
    } catch (error) {
        const report = await locator.evaluate((el) => ({
            events: (window as GestureWindow).__lfGesture ?? [],
            sameNode: !!(el as HTMLElement & {__lfMark?: boolean}).__lfMark,
            classes: el.className,
        }));
        throw new Error(`${(error as Error).message}\n--- gesture on the element: ${report.events.join(', ') || 'nothing'}; same node: ${report.sameNode}; class: ${report.classes}`);
    }
}

/** Barrier: a tap on Sync lands in the log, so every event of the gesture before it has been written. */
async function syncBarrier(page: Page): Promise<void> {
    const before = await logEntries(page, 'action: sync').count();
    await page.getByTestId('lab-icon-sync').tap();
    await expect(logEntries(page, 'action: sync')).toHaveCount(before + 1);
}

test.describe('Button Lab — a finger (mobile)', () => {
    test.beforeEach(async ({}, testInfo) => {
        test.skip(testInfo.project.name !== 'mobile', 'touch gestures: the mobile project (Chromium with touch)');
    });

    test('a long press on an icon shows its name and does not act; a tap acts', async ({page}) => {
        await openLab(page);
        const edit = page.getByTestId('lab-icon-edit');
        await longPress(page, edit, async () => {
            // The name appears at 500 ms of rest: this is the wait, on the condition itself.
            await expect(tooltip(page)).toBeVisible({timeout: 5_000});
            await expect(tooltip(page)).toHaveText('Edit');
        });
        await syncBarrier(page);
        await expect(logEntries(page, 'action: edit'), 'a long press shows the name and never acts').toHaveCount(0);

        await edit.tap();
        await expect(logEntries(page, 'action: edit'), 'a tap acts').toHaveCount(1);
    });

    test('a long press on a button of a table row opens no row menu; a long press on its cell does, and selects nothing', async ({page}) => {
        await openLab(page);
        const selection = page.getByTestId('lab-selection');
        await expect(selection).toHaveText('selected: none');

        const open = page.getByTestId('lab-row-open-r1');
        await recordGesture(open);
        await longPress(page, open, async () => {
            await withGestureReport(open, async () => {
                await expect(tooltip(page)).toBeVisible({timeout: 5_000});
                await expect(tooltip(page)).toHaveText('Open First row');
            });
            // With the finger still down: the name is there (500 ms have passed), the menu is not.
            await expect(page.getByTestId('context-menu'), 'the button’s long press is the button’s (85 D6)').toHaveCount(0);
        });
        await expect(page.getByTestId('context-menu')).toHaveCount(0);
        await syncBarrier(page);
        await expect(selection, 'the button’s long press is the button’s (85 D6)').toHaveText('selected: none');
        await expect(logEntries(page, 'action: open r1')).toHaveCount(0);

        // Positive control: the same gesture on a cell of the row opens its menu.
        const cell = nameCell(page, 'r1');
        await expect(cell).toHaveCount(1);
        await longPress(page, cell, async () => {
            await expect(page.getByTestId('context-menu')).toBeVisible({timeout: 5_000});
        });
        await expect(page.getByTestId('context-menu')).toHaveAttribute('data-origin', 'finger');

        // «Select» of the menu is what selects the row, and closes the menu; until then nothing did.
        await expect(selection).toHaveText('selected: none');
        await page.getByTestId('context-menu-select').tap();
        await expect(selection).toHaveText('selected: r1');
        await expect(page.getByTestId('context-menu')).toBeHidden();
    });

    test('a tap on a button off with a reason shows the reason and runs nothing', async ({page}) => {
        await openLab(page);
        const off = page.getByTestId('lab-reason');
        await expect(off).toHaveAttribute('aria-disabled', 'true');
        await expect(off).toHaveAttribute('data-disabled-reason', 'no_selection');
        await expect(off).toBeVisible();
        // Playwright's actionability counts aria-disabled as «not enabled» and would wait forever; a finger can tap this
        // button by design (it stays reachable to show its reason), so the check is skipped, the touch stays real.
        await off.tap({force: true});
        await expect(tooltip(page)).toBeVisible();
        await expect(tooltip(page)).toContainText('Select at least one row first.');
        await syncBarrier(page);
        await expect(page.locator('[data-testid="lab-log-entry"][data-event^="ERROR"]'), 'the action of an off button never runs').toHaveCount(0);
    });
});

test.describe('Button Lab — a finger: the name’s size and the row menu (mobile)', () => {
    test.beforeEach(async ({}, testInfo) => {
        test.skip(testInfo.project.name !== 'mobile', 'touch gestures: the mobile project (Chromium with touch)');
    });

    test('a button’s name is a compact box on a phone, not the 288 px of an info tooltip', async ({page}, testInfo) => {
        await openLab(page);
        const widths: Record<string, number> = {};

        await longPress(page, page.getByTestId('lab-icon-edit'), async () => {
            await expect(tooltip(page)).toHaveText('Edit', {timeout: 5_000});
        });
        widths.name = (await boxOf(tooltip(page))).width;

        await syncBarrier(page);
        const off = page.getByTestId('lab-reason');
        await expect(off).toBeVisible();
        // aria-disabled reads «not enabled» to Playwright's actionability; a finger can tap it by design.
        await off.tap({force: true});
        await expect(tooltip(page)).toContainText('Select at least one row first.');
        widths.nameAndReason = (await boxOf(tooltip(page))).width;

        await syncBarrier(page);
        await longPress(page, page.getByTestId('lab-help'), async () => {
            await expect(tooltip(page)).toContainText('Shows the two providers', {timeout: 5_000});
        });
        widths.help = (await boxOf(tooltip(page))).width;

        testInfo.annotations.push({type: 'tooltip-widths', description: JSON.stringify(widths)});
        console.log(`tooltip widths on ${testInfo.project.name}: ${JSON.stringify(widths)}`);
        expect(widths.name, 'a short name gets a box of its own size').toBeGreaterThan(0);
        expect(widths.name, 'the phone rule of info tooltips (min 18 rem = 288 px) does not apply to a button’s name').toBeLessThan(288);
    });

    test('a finger’s row menu near the right edge opens to the left of the finger and above it', async ({page}, testInfo) => {
        await openLab(page);
        const cell = nameCell(page, 'r2');
        await scrollToFraction(cell, 0.7);
        const box = await boxOf(cell);
        // Towards the right end of the name cell, but 40 px from it: the cell further right holds the Open button, whose long
        // press is its own (D6), and Chromium moves a finger's touch onto a control that close (touch adjustment): 6 px
        // from the edge the press was the button's, measured on 26/11. The room-on-the-left barrier below says whether
        // this is far enough right.
        const point = {x: Math.round(box.x + box.width - 40), y: Math.round(box.y + box.height / 2)};
        expect(await cell.evaluate((el, p) => el.contains(document.elementFromPoint(p.x, p.y)), point), `the press at ${point.x},${point.y} lands on the name cell`).toBe(true);

        const source = await fingerRowMenu(page, point);
        testInfo.annotations.push({type: 'contextmenu-source', description: source});

        const menu = page.getByTestId('context-menu');
        await expect(menu).toHaveAttribute('data-origin', 'finger');
        const m = await boxOf(menu);
        const viewport = page.viewportSize()!;
        // Barriers: there is room on the left of the finger and above it for this menu.
        expect(point.x - GAP - m.width, `room on the left (x ${point.x}, menu ${m.width} px)`).toBeGreaterThanOrEqual(PAD);
        expect(point.y - GAP - m.height, `room above (y ${point.y}, menu ${m.height} px, viewport ${viewport.height})`).toBeGreaterThanOrEqual(PAD);

        await expect(menu).toHaveAttribute('data-placement', 'left-above');
        expect(m.x + m.width, 'the right edge a gap short of the finger').toBeLessThanOrEqual(point.x - GAP + 1);
        expect(m.y + m.height, 'the bottom edge a gap short of the finger').toBeLessThanOrEqual(point.y - GAP + 1);
    });

    test('a finger’s row menu near the left edge is centred on the finger (or held at the edge)', async ({page}, testInfo) => {
        await openLab(page);
        const cell = nameCell(page, 'r2');
        await scrollToFraction(cell, 0.7);
        const box = await boxOf(cell);
        const point = {x: Math.round(box.x + 6), y: Math.round(box.y + box.height / 2)};
        expect(await cell.evaluate((el, p) => el.contains(document.elementFromPoint(p.x, p.y)), point), `the press at ${point.x},${point.y} lands on the name cell`).toBe(true);

        const source = await fingerRowMenu(page, point);
        testInfo.annotations.push({type: 'contextmenu-source', description: source});

        const menu = page.getByTestId('context-menu');
        const m = await boxOf(menu);
        // Barrier: on the left of the finger there is no room for this menu.
        expect(point.x - GAP - m.width, `no room on the left (x ${point.x}, menu ${m.width} px)`).toBeLessThan(PAD);
        await expect(menu).toHaveAttribute('data-placement', /^centre-/);
        const centred = point.x - m.width / 2;
        if (centred >= PAD) expect(Math.abs(m.x + m.width / 2 - point.x), 'centred on the finger').toBeLessThanOrEqual(1);
        else expect(Math.abs(m.x - PAD), 'held at the viewport’s edge').toBeLessThanOrEqual(1);
    });

    test('a finger’s row menu ends with select, copy-cell and copy-row, after every row action; copy-row copies', async ({page}) => {
        await openLab(page);
        const cell = nameCell(page, 'r1');
        await scrollToFraction(cell, 0.7);
        const box = await boxOf(cell);
        await fingerRowMenu(page, {x: Math.round(box.x + box.width / 2), y: Math.round(box.y + box.height / 2)});

        const order = await menuOrder(page);
        expect(order).toEqual(['context-menu-action-menu-edit', '—', 'context-menu-select', 'context-menu-copy-cell', 'context-menu-copy-row']);

        const since = await eventSeq(page);
        await page.getByTestId('context-menu-copy-row').tap();
        const event = await waitForEvent(page, 'table.row.copied', {since});
        expect(Number(event.detail?.chars)).toBeGreaterThan(0);
        await expect(page.getByTestId('context-menu')).toBeHidden();
    });
});

test.describe('Button Lab — a mouse (desktop)', () => {
    test.beforeEach(async ({}, testInfo) => {
        test.skip(testInfo.project.name !== 'desktop', 'mouse gestures: the desktop project');
    });

    test('a click acts and no name follows it for 700 ms; leaving and coming back shows it again', async ({page}) => {
        await openLab(page);
        const edit = page.getByTestId('lab-icon-edit');
        await expect(edit).toBeVisible();
        // Armed before the click: records any tooltip that appears from now on, however briefly.
        await page.evaluate(() => {
            const w = window as Window & {__lfTipSeen?: boolean};
            w.__lfTipSeen = document.querySelector('[role="tooltip"]') !== null;
            new MutationObserver(() => {
                if (document.querySelector('[role="tooltip"]')) w.__lfTipSeen = true;
            }).observe(document.body, {childList: true, subtree: true});
        });
        await edit.click();
        await expect(logEntries(page, 'action: edit')).toHaveCount(1);
        // The window is the subject (the mouse rests 500 ms before a name): waited on the page's own clock.
        const seen = await page.evaluate(() => new Promise<boolean>((resolve) => setTimeout(() => resolve(!!(window as Window & {__lfTipSeen?: boolean}).__lfTipSeen), 700)));
        expect(seen, 'no name after a click while the pointer stays').toBe(false);

        // The negative's teeth: the same pointer, after leaving and coming back, does get the name.
        await page.mouse.move(1, 1);
        await edit.hover();
        await expect(tooltip(page)).toBeVisible({timeout: 3_000});
        await expect(tooltip(page)).toHaveText('Edit');
    });

    test('a mouse rest on an icon shows its name', async ({page}) => {
        await openLab(page);
        await page.getByTestId('lab-icon-sync').hover();
        await expect(tooltip(page)).toBeVisible({timeout: 3_000});
        await expect(tooltip(page)).toHaveText('Sync prices');
        await expect(logEntries(page, 'action: sync'), 'a rest never acts').toHaveCount(0);
    });
    test('a mouse right click on a row opens a pointer’s menu, its top-left at the click', async ({page}) => {
        await openLab(page);
        const cell = nameCell(page, 'r1');
        await scrollToFraction(cell, 0.3);
        const box = await boxOf(cell);
        const point = {x: Math.round(box.x + 20), y: Math.round(box.y + box.height / 2)};
        await cell.click({button: 'right', position: {x: point.x - box.x, y: point.y - box.y}});
        const menu = page.getByTestId('context-menu');
        await expect(menu).toHaveAttribute('data-origin', 'pointer');
        await expect(menu).not.toHaveAttribute('data-placement');
        const m = await boxOf(menu);
        const viewport = page.viewportSize()!;
        // Barrier: the menu fits to the right of and below the click, so no flip applies.
        expect(point.x + m.width, 'room on the right').toBeLessThanOrEqual(viewport.width);
        expect(point.y + m.height, 'room below').toBeLessThanOrEqual(viewport.height);
        expect(Math.abs(m.x - point.x), 'left at the click').toBeLessThanOrEqual(1);
        expect(Math.abs(m.y - point.y), 'top at the click').toBeLessThanOrEqual(1);
        // The same menu as a finger's (BTN-0d).
        expect(await menuOrder(page)).toEqual(['context-menu-action-menu-edit', '—', 'context-menu-select', 'context-menu-copy-cell', 'context-menu-copy-row']);
    });

    test('a mouse right click on selected text of a row is the browser’s; elsewhere it is the row’s', async ({page}) => {
        await openLab(page);
        const cell = nameCell(page, 'r1');
        await scrollToFraction(cell, 0.3);
        const menu = page.getByTestId('context-menu');
        const native = async (target: Locator) => {
            // Recorded before the click, read after it: whether the last contextmenu was left to the browser.
            await page.evaluate(() => {
                const w = window as Window & {__lfNative?: boolean | null};
                w.__lfNative = null;
                window.addEventListener('contextmenu', (event) => (w.__lfNative = !event.defaultPrevented), {once: true});
            });
            await target.click({button: 'right'});
            await expect.poll(() => page.evaluate(() => (window as Window & {__lfNative?: boolean | null}).__lfNative)).not.toBeNull();
            return page.evaluate(() => (window as Window & {__lfNative?: boolean | null}).__lfNative);
        };

        // The text of the cell selected, as a mouse drag leaves it (a double click may land on the cell's blank part).
        await cell.evaluate((element) => {
            const range = document.createRange();
            range.selectNodeContents(element);
            const selection = window.getSelection()!;
            selection.removeAllRanges();
            selection.addRange(range);
        });
        const selected = await page.evaluate(() => window.getSelection()?.toString().trim() ?? '');
        expect(selected, 'barrier: a word of the cell is selected').not.toBe('');
        expect(await cell.textContent()).toContain(selected);
        // On the word itself: a right click elsewhere would first drop the selection, in some browsers.
        expect(await native(cell), 'selected text of the row: the browser’s menu').toBe(true);
        await expect(menu).toHaveCount(0);

        // The same press on another row, which no selected text touches, opens its menu.
        expect(await native(nameCell(page, 'r2')), 'the row’s menu').toBe(false);
        await expect(menu).toBeVisible();
    });

    test('the words of the auto buttons follow the toolbar mechanism: shown at 900 px, hidden at 240 px', async ({page}) => {
        await openLab(page);
        const width = page.getByTestId('lab-width');
        const box = page.getByTestId('lab-auto-box');
        const word = page.getByTestId('lab-auto-add').locator('[data-lf-word]');

        await width.fill('900');
        await expect(box).toHaveAttribute('data-labels', 'shown');
        await expect(word).toBeVisible();

        await width.fill('240');
        await expect(box).toHaveAttribute('data-labels', 'hidden');
        await expect(word).toBeHidden();
        // The name stays the button's: an icon with its accessible name.
        await expect(page.getByTestId('lab-auto-add')).toHaveAttribute('aria-label', 'Add goal');

        await width.fill('900');
        await expect(box).toHaveAttribute('data-labels', 'shown');
        await expect(word).toBeVisible();
    });
    test('BTN-2·0: a cut name shows on a mouse rest; a chip and a coloured ghost act; a group segment and a disclosure toggle', async ({page}) => {
        await openLab(page);

        // C7: the word of «lab-truncate» is cut by its 10 rem box, so the name opens on a rest.
        const truncated = page.getByTestId('lab-truncate');
        const word = truncated.locator('[data-lf-word]');
        await expect(word).toBeVisible();
        expect(await word.evaluate((el) => el.scrollWidth > el.clientWidth), 'barrier: the word is cut by its box').toBe(true);
        await truncated.hover();
        await expect(tooltip(page)).toBeVisible({timeout: 3_000});
        await expect(tooltip(page)).toHaveText('A very long asset name that never fits');
        await page.mouse.move(1, 1);
        await expect(tooltip(page)).toBeHidden();

        // C4, C5: a chip and a ghost in a state's colour are live buttons.
        await page.getByTestId('lab-chip').click();
        await expect(logEntries(page, 'action: chip')).toHaveCount(1);
        await page.getByTestId('lab-tone-ghost').click();
        await expect(logEntries(page, 'action: retry')).toHaveCount(1);

        // C2: a segment of the group is a toggle.
        const grid = page.getByTestId('lab-group-grid');
        const list = page.getByTestId('lab-group-list');
        await expect(page.getByTestId('lab-group')).toHaveAttribute('role', 'group');
        await expect(grid).toHaveAttribute('aria-pressed', 'true');
        await expect(list).toHaveAttribute('aria-pressed', 'false');
        await list.click();
        await expect(list).toHaveAttribute('aria-pressed', 'true');
        await expect(grid).toHaveAttribute('aria-pressed', 'false');
        await grid.click();
        await expect(grid).toHaveAttribute('aria-pressed', 'true');

        // C6: a disclosure says it is open, and opens what it names.
        const disclosure = page.getByTestId('lab-expanded');
        await expect(disclosure).toHaveAttribute('aria-expanded', 'false');
        await expect(page.getByTestId('lab-details')).toHaveCount(0);
        await disclosure.click();
        await expect(disclosure).toHaveAttribute('aria-expanded', 'true');
        await expect(page.getByTestId('lab-details')).toBeVisible();
        await disclosure.click();
        await expect(disclosure).toHaveAttribute('aria-expanded', 'false');
        await expect(page.getByTestId('lab-details')).toHaveCount(0);
    });
});

/**
 * 85 BTN-9 R1: a text that explains (`ExplainLabel`), on the Lab's own labels (`lab-explain*`, their texts the Lab's
 * English props). The bubble is the help's `tooltip-content`, found by the help's text the Lab passes.
 * - Desktop: a rest opens it; a click pins it and a second closes; Escape closes it.
 * - Phone (390 × 844, Chromium touch through CDP): a tap opens at the release and the second tap closes; a finger that
 *   moves more than 10 px opens nothing; a long press on the label with a guide opens the guide (the page's
 *   `window.open`, recorded, never followed) and no help; the bubble of a cut label opens with its name, a label in view
 *   without it; the touch target is at least 24 px high around the text.
 */
const EXPLAIN_HELP = 'Physical pixels per CSS pixel on this screen.';
const helpBubble = (page: Page, help: string) => page.getByTestId('tooltip-content').filter({hasText: help});

test.describe('Button Lab — a text that explains: the mouse (desktop)', () => {
    test.beforeEach(async ({}, testInfo) => {
        test.skip(testInfo.project.name !== 'desktop', 'mouse gestures: the desktop project');
    });

    test('a rest opens the help; a click pins it, a second closes it; Escape closes it', async ({page}) => {
        await openLab(page);
        const label = page.getByTestId('lab-explain');
        const bubble = helpBubble(page, EXPLAIN_HELP);
        await expect(label).toHaveAccessibleName('Device pixel ratio');
        await expect(label).toHaveAccessibleDescription(EXPLAIN_HELP);

        await label.hover();
        await expect(bubble).toBeVisible({timeout: 3_000});
        await label.click();
        await page.mouse.move(1, 1);
        // Pinned: the pointer is gone and the help stays. A rest's help would go 150 ms after the leave: the window is the
        // subject, waited on the page's own clock.
        await page.evaluate(() => new Promise((resolve) => setTimeout(resolve, 400)));
        await expect(bubble).toBeVisible();
        await label.click();
        await expect(bubble).toHaveCount(0);

        await label.click();
        await expect(bubble).toBeVisible();
        await page.keyboard.press('Escape');
        await expect(bubble).toHaveCount(0);
    });
});

test.describe('Button Lab — a text that explains: a finger (mobile)', () => {
    test.beforeEach(async ({page}, testInfo) => {
        test.skip(testInfo.project.name !== 'mobile', 'touch gestures: the mobile project (Chromium with touch)');
        await page.setViewportSize({width: 390, height: 844});
    });

    /** One finger down at `point`, then up: a tap, through Chromium's own touch input. */
    async function tapAt(page: Page, point: {x: number; y: number}): Promise<void> {
        const cdp = await page.context().newCDPSession(page);
        try {
            await cdp.send('Input.dispatchTouchEvent', {type: 'touchStart', touchPoints: [{...point, id: 0}]});
            await cdp.send('Input.dispatchTouchEvent', {type: 'touchEnd', touchPoints: []});
        } finally {
            await cdp.detach();
        }
    }

    test('a tap opens the help at its release; a second tap closes it', async ({page}) => {
        await openLab(page);
        const label = page.getByTestId('lab-explain');
        const bubble = helpBubble(page, EXPLAIN_HELP);
        const point = await centreOf(label);
        await pressAt(page, point, async () => {
            await expect(bubble, 'nothing while the finger is down').toHaveCount(0);
        });
        await expect(bubble, 'the release opens it').toBeVisible();
        await tapAt(page, point);
        await expect(bubble, 'the second tap closes it').toHaveCount(0);
    });

    test('a finger that moves more than 10 px opens nothing; a tap then does (the control)', async ({page}) => {
        await openLab(page);
        const label = page.getByTestId('lab-explain');
        const bubble = helpBubble(page, EXPLAIN_HELP);
        const point = await centreOf(label);
        const cdp = await page.context().newCDPSession(page);
        try {
            await cdp.send('Input.dispatchTouchEvent', {type: 'touchStart', touchPoints: [{...point, id: 0}]});
            await cdp.send('Input.dispatchTouchEvent', {type: 'touchMove', touchPoints: [{x: point.x + 30, y: point.y, id: 0}]});
            await cdp.send('Input.dispatchTouchEvent', {type: 'touchEnd', touchPoints: []});
        } finally {
            await cdp.detach();
        }
        await expect(bubble).toHaveCount(0);
        await tapAt(page, await centreOf(label));
        await expect(bubble).toBeVisible();
    });

    test('a long press on a label with a guide opens the guide in a new tab, once, and no help', async ({page}) => {
        await openLab(page);
        // The guide is recorded, never followed: a popup would depend on the browser's own policy, the call does not.
        await page.evaluate(() => {
            const w = window as Window & {__lfOpened?: unknown[][]};
            w.__lfOpened = [];
            window.open = (...args: unknown[]) => {
                w.__lfOpened?.push(args);
                return null;
            };
        });
        const opened = () => page.evaluate(() => (window as Window & {__lfOpened?: unknown[][]}).__lfOpened ?? []);
        const label = page.getByTestId('lab-explain-guide');
        await longPress(page, label, async () => {
            await expect.poll(opened, {timeout: 5_000}).toHaveLength(1);
        });
        expect(await opened()).toEqual([['#lab-anchor', '_blank', 'noopener,noreferrer']]);
        await expect(helpBubble(page, 'Simple: interest on the capital only.'), 'the long press opened no help').toHaveCount(0);
        // A tap on the same label still explains, and its bubble ends with the guide link.
        await tapAt(page, await centreOf(label));
        const bubble = helpBubble(page, 'Simple: interest on the capital only.');
        await expect(bubble).toBeVisible();
        await expect(bubble.getByTestId('tip-guide-link')).toHaveAttribute('href', '#lab-anchor');
        expect(await opened(), 'the tap opened no guide').toHaveLength(1);
    });

    test('the bubble of a cut label opens with its name; a label in view, without it', async ({page}) => {
        await openLab(page);
        const cut = page.getByTestId('lab-explain-truncated');
        // Barrier: the label is cut by its 96 px box.
        expect(await cut.locator('[data-explain-text]').evaluate((el) => el.scrollWidth > el.clientWidth + 1), 'the label is cut').toBe(true);
        await tapAt(page, await centreOf(cut));
        const cutBubble = helpBubble(page, 'The yearly rate, applied day by day.');
        await expect(cutBubble).toBeVisible();
        await expect(cutBubble.locator('strong')).toHaveText('Annual interest rate of the plan');

        const whole = page.getByTestId('lab-explain');
        await tapAt(page, await centreOf(whole));
        const wholeBubble = helpBubble(page, EXPLAIN_HELP);
        await expect(wholeBubble).toBeVisible();
        await expect(cutBubble, 'one bubble at a time').toHaveCount(0);
        await expect(wholeBubble.locator('strong')).toHaveCount(0);
    });

    test('the touch target is at least 24 px high around the text', async ({page}) => {
        await openLab(page);
        const label = page.getByTestId('lab-explain');
        // The text's own box; the button's target (its ::after) lies over it, so the hit test is on the button.
        const box = await boxOf(label.locator('[data-explain-text]'));
        const centre = await centreOf(label);
        // 11 px above and below the centre: outside a 20 px text, inside a 24 px target.
        const hits = await label.evaluate((el, {x, y}) => [y - 11, y + 11].map((py) => el.contains(document.elementFromPoint(x, py))), centre);
        expect(hits, `the points 11 px above and below the centre (text ${box.height} px high) touch the label`).toEqual([true, true]);
    });
});
