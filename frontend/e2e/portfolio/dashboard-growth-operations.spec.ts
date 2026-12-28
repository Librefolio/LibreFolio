import {expect, test, type Page} from '../fixtures/playwright';
import {waitForSettled} from '../fixtures/app-events';
import {login} from '../fixtures/auth-helpers';
import {growthMarks, growthOperationsDrawn, type GrowthMark} from '../fixtures/growthOperations';
import {TEST_USER} from '../fixtures/test-users';

/**
 * The user's operations marked on the growth chart (CO-1), in a real browser: what a pointer and a finger open, and that the
 * button really takes the marks and their request away.
 *
 * The operations are TEST_USER's own, whatever they are: the marks are read from the chart, and the list is held to the mark it
 * was opened from. Where a mark stands and what its list says are held by the Vitest files (`growthOperationMarks`,
 * `growthOperationTooltip`, `GrowthChart.operations`).
 *
 * Own browser context (the choices live in its storage), nothing written: parallel by default.
 */

/** Every read of transactions the page sends, as the marks ask them: a GET of the list itself. */
function countTransactionReads(page: Page): {count: number} {
    const reads = {count: 0};
    page.on('request', (request) => {
        if (request.method() === 'GET' && new URL(request.url()).pathname === '/api/v1/transactions') reads.count += 1;
    });
    return reads;
}

async function openDashboard(page: Page) {
    await page.goto('/dashboard');
    await waitForSettled(page.getByTestId('dashboard-page'), 30_000);
    const card = page.getByTestId('growth-chart');
    await expect(card.locator('[data-chart-ready]')).toHaveAttribute('data-chart-ready', 'true', {timeout: 15_000});
    await card.scrollIntoViewIfNeeded();
    return card;
}

/** A mark to open; the mock data must hold one, or the test would prove nothing. */
async function firstMark(card: ReturnType<Page['getByTestId']>): Promise<GrowthMark> {
    await growthOperationsDrawn(card);
    const marks = await growthMarks(card);
    expect(marks.length, 'precondition: TEST_USER has operations of a marked type in the period').toBeGreaterThan(0);
    return marks[0];
}

async function expectListOf(page: Page, mark: GrowthMark): Promise<void> {
    const list = page.locator(`[data-operation-type="${mark.type}"]`);
    await expect(list).toBeVisible();
    await expect(list.locator('[data-operation-row]')).toHaveCount(Math.min(mark.operations, 5));
    await expect(list.locator('[data-operation-more]')).toHaveCount(mark.operations > 5 ? 1 : 0);
    await expect(list.locator('[data-tooltip-from]')).toHaveAttribute('data-tooltip-from', mark.from);
    // `#12` is what stands for a name nobody knows: with the real rows every asset and broker has its own.
    await expect(list.locator('[data-operation-row]').filter({hasText: /#\d+/})).toHaveCount(0);
}

test.describe('the operations on the growth chart, with a mouse', () => {
    test('the pointer on a mark opens its list; beside it, the chart’s own tooltip', async ({page}) => {
        await login(page, TEST_USER);
        const card = await openDashboard(page);
        const mark = await firstMark(card);
        await page.mouse.move(mark.x + 3, mark.y, {steps: 3});
        await expectListOf(page, mark);

        // The same days, low in the plot: no mark there.
        const box = (await card.locator('[data-chart-ready]').boundingBox())!;
        await page.mouse.move(mark.x + 3, box.y + box.height - 75, {steps: 3});
        await expect(page.locator('[data-operation-type]')).toHaveCount(0);
        await expect(card.locator('[data-tooltip-from]')).toBeVisible();
    });

    test('off: no mark and no request, after a reload too; on again: both are back', async ({page}) => {
        await login(page, TEST_USER);
        let card = await openDashboard(page);
        await firstMark(card);
        const button = card.getByTestId('growth-operations-toggle');
        await button.click();
        await expect(card).toHaveAttribute('data-operations', 'off');
        await expect.poll(() => growthMarks(card)).toEqual([]);

        const reads = countTransactionReads(page);
        card = await openDashboard(page);
        await expect(card).toHaveAttribute('data-operations', 'off');
        expect(await growthMarks(card)).toEqual([]);
        expect(reads.count, 'the marks are off: nobody on the overview needs the transactions').toBe(0);

        await card.getByTestId('growth-operations-toggle').click();
        await firstMark(card);
        expect(reads.count).toBeGreaterThan(0);
    });

    test('in Income the button is off and says why', async ({page}) => {
        await login(page, TEST_USER);
        const card = await openDashboard(page);
        await card.getByTestId('growth-toggle-pnl').click();
        await card.getByTestId('growth-pnl-submode-income').click();
        await expect(card.getByTestId('growth-operations-toggle')).toHaveAttribute('data-disabled-reason', 'income');
        await expect(card).toHaveAttribute('data-operations', 'off');
        await expect.poll(() => growthMarks(card)).toEqual([]);
    });
});

test.describe('the operations on the growth chart, on a phone', () => {
    test.use({viewport: {width: 375, height: 812}, isMobile: true, hasTouch: true});

    test('a tap on a mark opens its list, and the header holds its buttons', async ({page}) => {
        await login(page, TEST_USER);
        const card = await openDashboard(page);
        const mark = await firstMark(card);
        await page.touchscreen.tap(mark.x, mark.y);
        await expectListOf(page, mark);

        // The four buttons whole: the last of the group was cut when the group could shrink.
        const cut = await card.getByTestId('growth-toggle-pnl').evaluate((button) => {
            const group = button.parentElement!;
            return group.scrollWidth - group.clientWidth;
        });
        expect(cut).toBeLessThanOrEqual(1);
        const cardBox = (await card.boundingBox())!;
        const docs = (await card.getByTestId('growth-chart-docs').boundingBox())!;
        expect(docs.x + docs.width).toBeLessThanOrEqual(cardBox.x + cardBox.width);
    });
});
