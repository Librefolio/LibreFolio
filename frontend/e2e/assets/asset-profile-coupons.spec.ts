/**
 * The «Cedole» card of a bond's profile (plan PF, PF-C4): the coupon calendar per 100 of nominal, with its chart, its table
 * and the one selection both read (study §11.3).
 *
 * Each test writes its own bond over the API (a unique name, dates counted from today, never fixed ones) and deletes it by id.
 * The canvas is never clicked: the chart publishes its choice on its root (`data-selected`), and the test acts from the table.
 * Read through test ids and data attributes, never through translated text; no count of anything the test did not create.
 *
 * - a semiannual fixed 4 % bond with an interest start: the card is ready, rows are listed, the «next» pill sits on the
 *   first payment after today, a click on a row chooses it on the chart, the second click chooses nothing;
 * - a loyalty bonus written by hand in «Modifica i dati» appears on the maturity's row, as a second part;
 * - a bond without a frequency: the card says what is missing and its button opens the profile window;
 * - a zero coupon: no rows, only the maturity;
 * - on a phone no header or body cell of the table cuts its content, and the table scrolls sideways inside its card.
 */
import type {Locator, Page} from '@playwright/test';
import {expect, test} from '../fixtures/playwright';
import {login} from '../fixtures/auth-helpers';
import {TEST_USER} from '../fixtures/test-users';
import {uniqueToken} from '../fixtures/unique';
import {daysAgoIso} from '../fixtures/dates';
import {measureTableCells} from '../fixtures/tableCells';
import {API_BASE, goToAssetDetailPage} from './assets-helpers';

/** Creates a bond with `profile` over the API; returns its id. The caller deletes it. */
async function createBond(page: Page, label: string, profile: Record<string, string>): Promise<number> {
    const name = `E2E coupons ${label} ${uniqueToken(8)}`;
    const created = await page.request.post(`${API_BASE}/assets`, {data: [{display_name: name, currency: 'EUR', asset_type: 'BOND', profile}]});
    expect(created.status(), `POST ${API_BASE}/assets: ${await created.text()}`).toBe(201);
    return ((await created.json()) as {results: Array<{asset_id: number}>}).results[0].asset_id;
}

/** Opens the bond's page on the «Profilo» tab and returns the «Cedole» card. */
async function openCard(page: Page, assetId: number): Promise<Locator> {
    await goToAssetDetailPage(page, String(assetId));
    await page.getByTestId('asset-detail-tab-profile').click();
    return page.getByTestId('asset-profile-coupons');
}

/** A semiannual fixed 4 % bond: maturity in two years, interest start a year ago. */
function fixedProfile(): Record<string, string> {
    return {maturity_date: daysAgoIso(-730), interest_start_date: daysAgoIso(365), coupon_frequency: 'semiannual', coupon_type: 'fixed', coupon_rate: '0.04'};
}

test.describe('The «Cedole» card of a bond’s profile (plan PF, PF-C4)', () => {
    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
    });

    test('a fixed bond: rows, «next» on the first payment after today, one selection for the table and the chart', async ({page}) => {
        test.setTimeout(60_000);
        const assetId = await createBond(page, 'fixed', fixedProfile());
        try {
            const card = await openCard(page, assetId);
            await expect(card).toHaveAttribute('data-status', 'ready', {timeout: 15_000});
            await expect(card).toHaveAttribute('data-busy', 'false');

            const calendar = card.getByTestId('coupon-calendar');
            const table = calendar.getByTestId('coupon-calendar-table');
            await expect(table.locator('tbody tr[data-row-id]').first()).toBeVisible();

            // «Next» is one row, the first payment on or after today: the summary, the pill and the row agree
            const pill = table.locator('[data-testid^="coupon-calendar-next-pill-"]');
            await expect(pill).toHaveCount(1);
            const nextId = (await pill.getAttribute('data-testid'))!.replace('coupon-calendar-next-pill-', '');
            expect(nextId.startsWith(`${assetId}:`), 'the row belongs to this bond').toBe(true);
            await expect(calendar.getByTestId('coupon-calendar-next')).toHaveAttribute('data-day', nextId.split(':')[1]);
            const nextDays = Number(await table.getByTestId(`coupon-calendar-days-${nextId}`).getAttribute('data-days'));
            expect(nextDays, 'the next payment is today or later').toBeGreaterThanOrEqual(0);
            await expect(calendar.getByTestId('coupon-calendar-next-days')).toHaveAttribute('data-days', String(nextDays));
            await expect(table.getByTestId(`coupon-calendar-per100-${nextId}`)).toHaveAttribute('data-known', 'true');

            // A click on a row chooses it on the chart; the second click chooses nothing
            const chart = calendar.getByTestId('coupon-calendar-chart');
            const nextRow = table.locator(`tr[data-row-id="${nextId}"]`);
            await expect(chart).toHaveAttribute('data-selected', '');
            await nextRow.click();
            await expect(calendar).toHaveAttribute('data-selected', nextId);
            await expect(chart).toHaveAttribute('data-selected', nextId);
            await nextRow.click();
            await expect(calendar).toHaveAttribute('data-selected', '');
            await expect(chart).toHaveAttribute('data-selected', '');
        } finally {
            await page.request.delete(`${API_BASE}/assets?asset_ids=${assetId}`);
        }
    });

    test('a loyalty bonus written by hand appears on the maturity’s row as a second part', async ({page}) => {
        test.setTimeout(90_000);
        const profile = fixedProfile();
        const assetId = await createBond(page, 'bonus', profile);
        const maturityId = `${assetId}:${profile.maturity_date}`;
        try {
            const card = await openCard(page, assetId);
            await expect(card).toHaveAttribute('data-status', 'ready', {timeout: 15_000});
            const maturity = card.getByTestId(`coupon-calendar-per100-${maturityId}`);
            await expect(maturity).toHaveAttribute('data-parts', 'coupon');

            // «Modifica i dati»: a row for the loyalty bonus, typed in percent (1 % is the fraction 0.01)
            await page.getByTestId('asset-profile-edit').click();
            const window = page.getByTestId('profile-edit-modal');
            await expect(window).toBeVisible({timeout: 10_000});
            await window.getByTestId('profile-edit-add-row').click();
            const voice = window.getByTestId('profile-row-voice-row-1');
            await voice.getByTestId('profile-row-voice-row-1-trigger').click();
            await voice.getByTestId('search-select-option-loyalty_bonus').click();
            const value = window.locator('tr[data-row-id="row-1"] td[data-column-id="value"] input');
            await value.fill('1');
            await value.blur();
            await expect(window.getByTestId('profile-edit-validity')).toHaveAttribute('data-valid', 'true');
            await window.getByTestId('profile-edit-save').click();
            await expect(window).toBeHidden({timeout: 15_000});

            // The card reads again: the maturity day holds the coupon and the bonus
            await expect(card).toHaveAttribute('data-status', 'ready');
            await expect(card).toHaveAttribute('data-busy', 'false');
            await expect(maturity).toHaveAttribute('data-parts', 'coupon,loyalty_bonus');
            await expect(maturity).toHaveAttribute('data-known', 'true');
        } finally {
            await page.request.delete(`${API_BASE}/assets?asset_ids=${assetId}`);
        }
    });

    test('a bond without a frequency: the card says what is missing and opens the profile window', async ({page}) => {
        test.setTimeout(60_000);
        const assetId = await createBond(page, 'missing', {maturity_date: daysAgoIso(-730), coupon_type: 'fixed', coupon_rate: '0.04'});
        try {
            const card = await openCard(page, assetId);
            await expect(card).toHaveAttribute('data-status', 'missing', {timeout: 15_000});
            await expect(card.getByTestId('asset-profile-coupons-missing')).toHaveAttribute('data-missing', /coupon_frequency/);
            await expect(card.getByTestId('coupon-calendar')).toHaveCount(0);

            await card.getByTestId('asset-profile-coupons-edit').click();
            await expect(page.getByTestId('profile-edit-modal')).toBeVisible({timeout: 10_000});
        } finally {
            await page.request.delete(`${API_BASE}/assets?asset_ids=${assetId}`);
        }
    });

    test('a zero coupon lists no payment day, only its maturity', async ({page}) => {
        test.setTimeout(60_000);
        const assetId = await createBond(page, 'zero', {maturity_date: daysAgoIso(-365), coupon_type: 'zero_coupon'});
        try {
            const card = await openCard(page, assetId);
            await expect(card).toHaveAttribute('data-status', 'ready', {timeout: 15_000});
            const calendar = card.getByTestId('coupon-calendar');
            await expect(calendar.getByTestId('coupon-calendar-zero')).toBeVisible();
            await expect(calendar.locator('tr[data-row-id]')).toHaveCount(0);
            await expect(calendar.getByTestId('coupon-calendar-chart')).toBeVisible();
        } finally {
            await page.request.delete(`${API_BASE}/assets?asset_ids=${assetId}`);
        }
    });

    test('on a phone no cell of the table cuts its content, and the table scrolls inside its card', async ({page}) => {
        test.setTimeout(60_000);
        const assetId = await createBond(page, 'phone', fixedProfile());
        try {
            // Before the bond's page mounts: it lays itself out for the phone
            await page.setViewportSize({width: 375, height: 800});
            const card = await openCard(page, assetId);
            await expect(card).toHaveAttribute('data-status', 'ready', {timeout: 15_000});
            await expect(card).toHaveAttribute('data-busy', 'false');
            const table = card.getByTestId('coupon-calendar-table');
            await expect(table.locator(`tbody tr[data-row-id^="${assetId}:"]`).first()).toBeVisible();

            const measured = await measureTableCells(table);

            const columns = ['date', 'days', 'period', 'per100'];
            expect(measured.headers).toEqual(columns);
            expect(Object.keys(measured.cells).sort()).toEqual([...columns].sort());
            expect(measured.cut).toEqual([]);
            expect(measured.scrollerOverflow, 'the table is wider than its card and scrolls').toBeGreaterThan(0);
        } finally {
            await page.request.delete(`${API_BASE}/assets?asset_ids=${assetId}`);
        }
    });
});
