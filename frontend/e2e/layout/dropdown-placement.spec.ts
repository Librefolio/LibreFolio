/**
 * The toolbars' fixed dropdowns, placed by the one placement engine (lot FS-P1), measured in a real browser.
 *
 * `FIXED_DROPDOWN` (`src/lib/utils/layout/dropdownPosition.ts`, engine `anchoredPlacement.ts`, DOM glue
 * `anchoredPanel.ts`) promises: the panel is `position:fixed`, 4 px under its trigger, at least 8 px from every edge
 * of the viewport, ABOVE the trigger when it does not fit below, and clamped inside the viewport on both axes. jsdom has
 * no layout, so the unit tests check the engine with numbers; this spec checks that the components really end up
 * there, with `boundingBox()` and `page.viewportSize()`, on the desktop AND the mobile project (the runner passes
 * `project=""`).
 *
 *   (1) Near the BOTTOM edge — the table pager's page-size menu on /transactions. The pager is `position: sticky` at the
 *       bottom of the window while its table runs on below it (`DataTablePagination.svelte`), so with a page of rows it
 *       sits right on the window's bottom edge: the natural «does not fit below» case. The menu opens above the trigger
 *       (its bottom 4 px over the trigger's top, ±1 px) and stays ≥ 8 px inside every edge of the viewport.
 *   (2) Near the TOP — the dashboard's broker filter. Its panel opens below (top = trigger bottom + 4, ±1 px) and stays
 *       ≥ 8 px inside every edge, the narrow phone's width included.
 *   (3) A click on one of the broker filter's options does not close it (the option's `aria-selected` flips, proof the
 *       click landed; it is flipped back at once), and a click on a neutral area closes each of the two menus.
 *
 * Preconditions are verified, not inferred (rule 7): «opens above» means something only when the panel does NOT fit
 * below and DOES fit above, so both are asserted with the panel's measured height before the placement is read; for the
 * broker filter, that it fits below. If the pager is not stuck near the bottom when the page loads (a short table, a
 * tall window), the window is made shorter — same width, so the project's layout is unchanged — until the pager's
 * bottom is near the window's bottom (see `bringPagerNearBottom`).
 *
 * Settling without a sleep: both panels render first at a placeholder (`{0,0}` for the pager, `{8,8}` for the broker
 * filter) and are placed by an effect right after, so the geometry is POLLED until every rule holds
 * (`expect.poll(violations).toEqual([])`); a red lists each broken rule with its numbers.
 *
 * Ownership: reads only. TEST_USER's seeded book is read (≥ 1 transaction for the pager, ≥ 1 broker for the filter);
 * the page size is never changed (the menu is closed by an outside click, not by an option); the broker toggle is kept
 * in this tab's session storage, nothing on the server, and is put back before the panel is closed.
 *
 * testids relied on: transactions-page[data-busy] · tx-table · data-table-pagination · pagination-size-trigger ·
 * pagination-size-menu · pagination-total · dashboard-page[data-busy] · dashboard-filter-bar · broker-filter-trigger ·
 * [data-broker-filter-panel] · broker-filter-item-<id>. Never the translated words.
 *
 * Registered as `./dev.py test front-utility dropdown-placement` (both projects).
 */
import {expect, test, type Locator, type Page} from '../fixtures/playwright';
import {waitForSettled} from '../fixtures/app-events';
import {login, navigateTo} from '../fixtures/auth-helpers';
import {TEST_USER} from '../fixtures/test-users';

test.setTimeout(90_000);

/** `DROPDOWN_TRIGGER_GAP`: between the trigger and the panel. */
const GAP_PX = 4;
/** `DROPDOWN_VIEWPORT_MARGIN`: kept between the panel and every viewport edge. */
const MARGIN_PX = 8;
/** Layout boxes are fractional: 1 px is rounding, more is a misplaced panel. */
const TOLERANCE_PX = 1;
/** The pager counts as «near the bottom edge» when its trigger ends within this of the window's bottom. */
const NEAR_BOTTOM_PX = 120;
/** When the window has to be shortened: the trigger's bottom ends this far above the new bottom edge. */
const SHORTENED_CLEARANCE_PX = 40;
const PLACEMENT_TIMEOUT_MS = 5_000;

type Box = {x: number; y: number; width: number; height: number};
type Viewport = {width: number; height: number};

function viewportOf(page: Page): Viewport {
    const viewport = page.viewportSize();
    if (!viewport) throw new Error('The page has no viewport size: nothing to measure against.');
    return viewport;
}

async function boxOf(locator: Locator, what: string): Promise<Box> {
    const box = await locator.boundingBox();
    if (!box) throw new Error(`${what} has no box: it must be on screen to be measured.`);
    return box;
}

const fmt = (n: number): string => n.toFixed(1);

/** Every rule of «inside the viewport, ≥ 8 px from each edge» the panel breaks, with its numbers. */
function insideViolations(panel: Box, viewport: Viewport): string[] {
    const out: string[] = [];
    const right = panel.x + panel.width;
    const bottom = panel.y + panel.height;
    if (panel.x < MARGIN_PX - TOLERANCE_PX) out.push(`left ${fmt(panel.x)} < ${MARGIN_PX}`);
    if (panel.y < MARGIN_PX - TOLERANCE_PX) out.push(`top ${fmt(panel.y)} < ${MARGIN_PX}`);
    if (right > viewport.width - MARGIN_PX + TOLERANCE_PX) out.push(`right ${fmt(right)} > ${viewport.width} − ${MARGIN_PX}`);
    if (bottom > viewport.height - MARGIN_PX + TOLERANCE_PX) out.push(`bottom ${fmt(bottom)} > ${viewport.height} − ${MARGIN_PX}`);
    return out;
}

/**
 * The rules of the placement the panel breaks right now; empty when it is placed on `side` of the trigger, 4 px away
 * (±1 px), and inside the viewport. A panel not on screen is a violation too, so a poll never passes on a missing box.
 */
async function placementViolations(page: Page, trigger: Locator, panel: Locator, side: 'above' | 'below'): Promise<string[]> {
    const viewport = viewportOf(page);
    const t = await trigger.boundingBox();
    const p = await panel.boundingBox();
    if (!t) return ['the trigger has no box'];
    if (!p) return ['the panel has no box'];
    const out = insideViolations(p, viewport);
    const triggerBottom = t.y + t.height;
    const panelBottom = p.y + p.height;
    if (side === 'above') {
        if (panelBottom > t.y + TOLERANCE_PX) out.push(`not above: panel bottom ${fmt(panelBottom)} > trigger top ${fmt(t.y)}`);
        else if (Math.abs(t.y - panelBottom - GAP_PX) > TOLERANCE_PX) out.push(`gap above ${fmt(t.y - panelBottom)} ≠ ${GAP_PX}`);
    } else {
        if (p.y < triggerBottom - TOLERANCE_PX) out.push(`not below: panel top ${fmt(p.y)} < trigger bottom ${fmt(triggerBottom)}`);
        else if (Math.abs(p.y - triggerBottom - GAP_PX) > TOLERANCE_PX) out.push(`gap below ${fmt(p.y - triggerBottom)} ≠ ${GAP_PX}`);
    }
    return out;
}

/** The transactions page, settled, with its pager's page-size trigger on screen. */
async function openTransactionsPager(page: Page): Promise<{pager: Locator; trigger: Locator}> {
    await navigateTo(page, '/transactions');
    await waitForSettled(page.getByTestId('transactions-page'), 30_000);
    const table = page.getByTestId('tx-table');
    await expect(table, 'precondition: the transactions table is on screen').toBeVisible({timeout: 20_000});
    const pager = table.getByTestId('data-table-pagination');
    await expect(pager, 'precondition: the table has one pager (TEST_USER has seeded transactions)').toHaveCount(1, {timeout: 20_000});
    const trigger = pager.getByTestId('pagination-size-trigger');
    await expect(trigger, 'precondition: the pager offers a page-size choice').toBeVisible({timeout: 10_000});
    return {pager, trigger};
}

/**
 * Make sure the pager's trigger sits near the window's bottom edge. With a page of rows the sticky pager is already
 * there; otherwise (a table shorter than the window) the window is shortened, its width kept, so that the trigger ends
 * `SHORTENED_CLEARANCE_PX` above the new bottom — at scroll 0 the content above the pager does not move, and a pager
 * that becomes sticky in the shorter window sticks to its bottom all the same. Ends once the trigger is measured there.
 */
async function bringPagerNearBottom(page: Page, trigger: Locator): Promise<void> {
    const viewport = viewportOf(page);
    const box = await boxOf(trigger, 'The page-size trigger');
    const bottom = box.y + box.height;
    if (bottom < viewport.height - NEAR_BOTTOM_PX) {
        await page.setViewportSize({width: viewport.width, height: Math.ceil(bottom + SHORTENED_CLEARANCE_PX)});
    }
    await expect
        .poll(
            async () => {
                const vp = viewportOf(page);
                const b = await trigger.boundingBox();
                return b !== null && b.y + b.height <= vp.height && b.y + b.height >= vp.height - NEAR_BOTTOM_PX;
            },
            {message: `precondition: the page-size trigger ends within ${NEAR_BOTTOM_PX} px of the window's bottom edge`, timeout: PLACEMENT_TIMEOUT_MS},
        )
        .toBe(true);
}

/** The dashboard, settled, with its broker filter's trigger on screen. */
async function openDashboardBrokerFilter(page: Page): Promise<Locator> {
    await navigateTo(page, '/dashboard');
    await waitForSettled(page.getByTestId('dashboard-page'), 30_000);
    const trigger = page.getByTestId('broker-filter-trigger');
    await expect(trigger, 'precondition: the dashboard shows the broker filter').toBeVisible({timeout: 20_000});
    return trigger;
}

test.describe('Fixed dropdowns: placement against the viewport', () => {
    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
    });

    test('the pager page-size menu near the bottom edge opens above its trigger, inside the viewport, and an outside click closes it', async ({page}) => {
        const {pager, trigger} = await openTransactionsPager(page);
        await bringPagerNearBottom(page, trigger);

        const menu = pager.getByTestId('pagination-size-menu');
        await expect(menu, 'the menu is closed before the click').toHaveCount(0);
        await trigger.click();
        await expect(menu, 'the trigger opens the menu').toBeVisible({timeout: PLACEMENT_TIMEOUT_MS});

        // Precondition (rule 7): the flip is forced — the menu does not fit below the trigger, and it fits above.
        const viewport = viewportOf(page);
        const menuBox = await boxOf(menu, 'The page-size menu');
        const triggerBox = await boxOf(trigger, 'The page-size trigger');
        const roomBelow = viewport.height - (triggerBox.y + triggerBox.height) - MARGIN_PX;
        const roomAbove = triggerBox.y - MARGIN_PX;
        expect(roomBelow, `precondition: the ${fmt(menuBox.height)} px menu does not fit below (room ${fmt(roomBelow)} px)`).toBeLessThan(GAP_PX + menuBox.height);
        expect(roomAbove, `precondition: the ${fmt(menuBox.height)} px menu fits above (room ${fmt(roomAbove)} px)`).toBeGreaterThanOrEqual(GAP_PX + menuBox.height);

        await expect.poll(() => placementViolations(page, trigger, menu, 'above'), {message: `the menu opens ${GAP_PX} px above its trigger, ≥ ${MARGIN_PX} px inside the ${viewport.width}×${viewport.height} viewport`, timeout: PLACEMENT_TIMEOUT_MS}).toEqual([]);

        // A neutral area: the pager's item count, plain text outside the page-size selector (and not under the menu, which is above the row).
        await pager.getByTestId('pagination-total').click();
        await expect(menu, 'an outside click closes the menu').toHaveCount(0);
    });

    test('the dashboard broker filter near the top opens below its trigger, inside the viewport; an option click keeps it open, an outside click closes it', async ({page}) => {
        const trigger = await openDashboardBrokerFilter(page);
        const panel = page.locator('[data-broker-filter-panel]');
        await expect(panel, 'the panel is closed before the click').toHaveCount(0);
        await trigger.click();
        await expect(panel, 'the trigger opens the panel').toBeVisible({timeout: PLACEMENT_TIMEOUT_MS});
        await expect(panel).toHaveCount(1);

        // Precondition (rule 7): the panel fits below the trigger, so the engine must keep it there.
        const viewport = viewportOf(page);
        const panelBox = await boxOf(panel, 'The broker filter panel');
        const triggerBox = await boxOf(trigger, 'The broker filter trigger');
        const roomBelow = viewport.height - (triggerBox.y + triggerBox.height) - MARGIN_PX;
        expect(roomBelow, `precondition: the ${fmt(panelBox.height)} px panel fits below the trigger (room ${fmt(roomBelow)} px)`).toBeGreaterThanOrEqual(GAP_PX + panelBox.height);

        await expect.poll(() => placementViolations(page, trigger, panel, 'below'), {message: `the panel opens ${GAP_PX} px below its trigger, ≥ ${MARGIN_PX} px inside the ${viewport.width}×${viewport.height} viewport`, timeout: PLACEMENT_TIMEOUT_MS}).toEqual([]);

        // An option of this panel, by its id: the smallest one listed, a seeded broker (a broker a neighbour creates gets a later id).
        const optionIds = await panel.locator('[data-testid^="broker-filter-item-"]').evaluateAll((els) => els.map((el) => Number(el.getAttribute('data-testid')?.replace('broker-filter-item-', ''))));
        const ids = optionIds.filter((id) => Number.isInteger(id));
        expect(ids.length, 'precondition: the broker filter lists at least one broker of TEST_USER').toBeGreaterThan(0);
        const option = page.getByTestId(`broker-filter-item-${Math.min(...ids)}`);
        const before = await option.getAttribute('aria-selected');
        expect(before === 'true' || before === 'false', `precondition: the option publishes aria-selected (got ${before})`).toBe(true);
        const flipped = before === 'true' ? 'false' : 'true';

        await option.click();
        await expect(option, 'the option click landed: its selection flipped').toHaveAttribute('aria-selected', flipped);
        await expect(panel, 'an option click keeps the panel open').toBeVisible();
        await expect.poll(async () => insideViolations(await boxOf(panel, 'The broker filter panel'), viewportOf(page)), {message: 'after the option click the panel is still inside the viewport', timeout: PLACEMENT_TIMEOUT_MS}).toEqual([]);

        // Put the selection back (rule 14: the end state is asserted), with the panel still open.
        await option.click();
        await expect(option, 'the selection is back as it was').toHaveAttribute('aria-selected', before!);
        await expect(panel, 'a second option click keeps the panel open too').toBeVisible();

        // A neutral area: the filter row's own padding (p-4), top-left corner — no control there, and the panel is below the trigger.
        await page.getByTestId('dashboard-filter-bar').click({position: {x: 4, y: 4}});
        await expect(panel, 'an outside click closes the panel').toHaveCount(0);
    });
});
