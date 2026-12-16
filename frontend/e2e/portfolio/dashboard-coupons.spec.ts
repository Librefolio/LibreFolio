import {expect, test, type Page} from '../fixtures/playwright';
import {waitForSettled} from '../fixtures/app-events';
import {login} from '../fixtures/auth-helpers';
import {TEST_USER} from '../fixtures/test-users';
import {ALPHA_ID, BETA_ID, couponRowKey, dayFromToday, serveDashboardCoupons, type ServeDashboardCouponsOptions} from '../fixtures/portfolioCoupons';

/**
 * The Dashboard's «Calendario delle cedole» card (PF-C6, plan PF), over an invented section served on the real report.
 *
 * - the card opens on «Per mese», remembers the form the user chose, and goes away when the section holds no bond;
 * - a row chosen in the table is the chosen month on the bars (and the chosen tick on the lanes): the test acts from the table and
 *   reads `data-selected`, it never clicks a canvas;
 * - on a phone the card does not widen the page;
 * - with «a» six months ago, the card says so and «next» is the first coupon after it.
 *
 * Nothing here reads a number or a translated word. Own browser context and an intercepted response, nothing shared: parallel
 * by default. The section is invented and dated from today (`e2e/fixtures/portfolioCoupons.ts`).
 */

const NAV = 20_000;

async function openDashboard(page: Page, options: ServeDashboardCouponsOptions = {}) {
    await serveDashboardCoupons(page, options);
    await page.goto('/dashboard');
    await waitForSettled(page.getByTestId('dashboard-page'), NAV);
}

const card = (page: Page) => page.getByTestId('portfolio-coupons');
const row = (page: Page, rowKey: string) => page.getByTestId('portfolio-coupons-table').locator(`tbody tr[data-row-id="${rowKey}"]`);

test.describe('the Dashboard’s coupon calendar card', () => {
    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
    });

    test('opens on «Per mese», with the bars and no lanes', async ({page}) => {
        await openDashboard(page);
        await expect(card(page)).toBeVisible({timeout: NAV});
        await expect(card(page)).toHaveAttribute('data-form', 'months');
        await expect(page.getByTestId('portfolio-coupons-bars')).toBeVisible();
        await expect(page.getByTestId('portfolio-coupons-lanes')).toHaveCount(0);
    });

    test('remembers the form the user chose across a reload', async ({page}) => {
        await openDashboard(page);
        await expect(card(page)).toBeVisible({timeout: NAV});
        await page.getByTestId('portfolio-coupons-form-bonds').click();
        await expect(card(page)).toHaveAttribute('data-form', 'bonds');
        await expect(page.getByTestId('portfolio-coupons-lanes')).toBeVisible();

        await page.reload();
        await waitForSettled(page.getByTestId('dashboard-page'), NAV);

        await expect(card(page)).toBeVisible({timeout: NAV});
        await expect(card(page)).toHaveAttribute('data-form', 'bonds');
        await expect(page.getByTestId('portfolio-coupons-lanes')).toBeVisible();
        await expect(page.getByTestId('portfolio-coupons-bars')).toHaveCount(0);

        // Leaves the browser as it found it: the next spec of this user opens on the bars
        await page.getByTestId('portfolio-coupons-form-months').click();
        await expect(card(page)).toHaveAttribute('data-form', 'months');
    });

    test('a row chosen in the table is the chosen month on the bars, and nothing after the second click', async ({page}) => {
        await openDashboard(page);
        await expect(card(page)).toBeVisible({timeout: NAV});
        const target = couponRowKey(ALPHA_ID, dayFromToday(40));
        const month = dayFromToday(40).slice(0, 7);

        await row(page, target).click();

        await expect(card(page)).toHaveAttribute('data-selected', target);
        await expect(card(page)).toHaveAttribute('data-month', month);
        await expect(page.getByTestId('portfolio-coupons-bars')).toHaveAttribute('data-selected', month);

        await row(page, target).click();

        await expect(card(page)).toHaveAttribute('data-selected', '');
        await expect(page.getByTestId('portfolio-coupons-bars')).toHaveAttribute('data-selected', '');
    });

    test('on the lanes a row chosen in the table is the chosen tick', async ({page}) => {
        await openDashboard(page);
        await expect(card(page)).toBeVisible({timeout: NAV});
        await page.getByTestId('portfolio-coupons-form-bonds').click();
        await expect(page.getByTestId('portfolio-coupons-lanes')).toBeVisible();
        const target = couponRowKey(BETA_ID, dayFromToday(160));

        await row(page, target).click();

        await expect(page.getByTestId('portfolio-coupons-lanes')).toHaveAttribute('data-selected', target);
        await expect(card(page)).toHaveAttribute('data-selected', target);

        await page.getByTestId('portfolio-coupons-form-months').click();
        await expect(card(page)).toHaveAttribute('data-form', 'months');
    });

    test('shows the bond without a calendar, with a link to its profile', async ({page}) => {
        await openDashboard(page);
        await expect(card(page)).toBeVisible({timeout: NAV});
        const link = page.getByTestId('portfolio-coupons-profile-link-9003');
        await expect(link).toBeVisible();
        await expect(link).toHaveAttribute('href', '/assets/9003?tab=profile');
    });

    test('shows no card when the section holds no bond', async ({page}) => {
        await openDashboard(page, {section: 'empty'});
        await expect(page.getByTestId('dashboard-overview-tab')).toBeVisible({timeout: NAV});
        await expect(card(page)).toHaveCount(0);
    });

    test('shows no card when the report has no section', async ({page}) => {
        await openDashboard(page, {section: 'absent'});
        await expect(page.getByTestId('dashboard-overview-tab')).toBeVisible({timeout: NAV});
        await expect(card(page)).toHaveCount(0);
    });

    test('on a phone the page has no horizontal overflow', async ({page}) => {
        await page.setViewportSize({width: 375, height: 800});
        await openDashboard(page);
        await expect(card(page)).toBeVisible({timeout: NAV});
        await expect(page.getByTestId('portfolio-coupons-bars')).toBeVisible();
        await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(true);

        await page.getByTestId('portfolio-coupons-form-bonds').click();
        await expect(page.getByTestId('portfolio-coupons-lanes')).toBeVisible();
        await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(true);

        await page.getByTestId('portfolio-coupons-form-months').click();
        await expect(card(page)).toHaveAttribute('data-form', 'months');
    });

    test('with «a» six months ago it says so, and «next» is the first coupon after «a»', async ({page}) => {
        await openDashboard(page, {periodToDaysAgo: 182});
        await expect(card(page)).toBeVisible({timeout: NAV});
        await expect(page.getByTestId('portfolio-coupons-ref-note')).toBeVisible();

        // The first held day on or after «a» (today - 182) is Beta's, 120 days ago: 62 days after «a»
        const next = couponRowKey(BETA_ID, dayFromToday(-120));
        await expect(row(page, next).getByTestId(`portfolio-coupons-next-pill-${next}`)).toBeVisible();
        const days = await page.getByTestId(`portfolio-coupons-days-${next}`).getAttribute('data-days');
        expect(Number(days)).toBeGreaterThan(0);
        await expect(page.getByTestId('portfolio-coupons-next')).toHaveAttribute('data-day', dayFromToday(-120));
    });

    test('with «a» today there is no reference note', async ({page}) => {
        await openDashboard(page);
        await expect(card(page)).toBeVisible({timeout: NAV});
        await expect(page.getByTestId('portfolio-coupons-ref-note')).toHaveCount(0);
    });
});
