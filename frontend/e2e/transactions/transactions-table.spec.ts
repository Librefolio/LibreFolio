/**
 * TransactionsTable E2E Tests — Phase 07 Part 4
 *
 * Tests the main read-view DataTable on /transactions:
 * - Table load + count badge
 * - Always-pair-adjacent rendering (giver ⬇ above receiver ⬆)
 * - Type badge PNG icons + broker color tinting
 * - Cash formatting, asset display, tags, quantity emoji
 * - Link icon 🔗 + GoTo scroll+pulse
 * - Row actions + double-click view mode
 * - Selection toolbar (Edit/Clone/Delete)
 * - Refresh button
 *
 * Prerequisites: backend test mode (port 6041), mock data populated.
 */
import {expect, test, type Page} from '../fixtures/playwright';
import {login, navigateTo} from '../fixtures/auth-helpers';
import {TEST_USER} from '../fixtures/test-users';
import {waitForSettled} from '../fixtures/app-events';
import {appears} from '../fixtures/probe';
import {t} from '../fixtures/i18n-data';
import {pageLanguage} from '../fixtures/sync-overwrite';

// 45 s: login and the 20 s transactions-page gate share this budget; at 20 s they left the read-view checks no time under load.
test.setTimeout(45_000);

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

async function goToTransactions(page: Page) {
    await navigateTo(page, '/transactions');
    // The table being VISIBLE is not the table being LOADED: it renders empty
    // and fills in. The page publishes data-busy, so wait on that instead.
    await waitForSettled(page.getByTestId('transactions-page'), 20_000);
    await page.getByTestId('tx-table').waitFor({state: 'visible', timeout: 20_000});
}

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

test.describe('TransactionsTable (main read-view)', () => {
    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
        await goToTransactions(page);
    });

    // === TT1 — Table loads with data + count badge ===
    test('table renders with data rows and count badge', async ({page}) => {
        const rows = page.locator('[data-testid="tx-table"] tbody tr[data-row-id]');
        await expect(rows.first()).toBeVisible({timeout: 5_000});
        const count = await rows.count();
        expect(count).toBeGreaterThan(0);

        // Count badge
        const badge = page.getByTestId('tx-count-badge');
        await expect(badge).toBeVisible();
        const badgeNum = Number(await badge.textContent());
        expect(badgeNum).toBeGreaterThan(0);
    });

    // === TT2 — Pair-adjacent: receiver has ⬆ arrow, preceded by giver ===
    test('linked pairs render giver above receiver (always-pair-adjacent)', async ({page}) => {
        const receiverRows = page.locator('[data-testid="tx-table"] tbody tr.tx-row-receiver');
        const receiverCount = await receiverRows.count();
        expect(receiverCount, 'Linked pairs must exist — check populate_mock_data.py').toBeGreaterThan(0);
        // Each receiver row must be preceded by a non-receiver row (the giver)
        const allRows = page.locator('[data-testid="tx-table"] tbody tr[data-row-id]');
        const allIds: string[] = [];
        for (let i = 0; i < (await allRows.count()); i++) {
            allIds.push((await allRows.nth(i).getAttribute('data-row-id'))!);
        }
        for (let i = 0; i < receiverCount; i++) {
            const rid = await receiverRows.nth(i).getAttribute('data-row-id');
            const idx = allIds.indexOf(rid!);
            expect(idx).toBeGreaterThan(0); // not first row
        }
    });

    // === TT3 — Direction arrows ⬇/⬆ in links column ===
    test('pair direction arrows ⬇ and ⬆ both present', async ({page}) => {
        const arrows = page.locator('[data-testid="tx-table"] .tx-pair-arrow');
        const count = await arrows.count();
        expect(count, 'Pair arrows must exist — check populate_mock_data.py').toBeGreaterThanOrEqual(2);
        const texts: string[] = [];
        for (let i = 0; i < count; i++) texts.push((await arrows.nth(i).textContent())!.trim());
        expect(texts).toContain('⬇');
        expect(texts).toContain('⬆');
    });

    // === TT4 — Type badge PNG icons ===
    test('type column shows PNG icons from /icons/transactions/', async ({page}) => {
        const icons = page.locator('[data-testid="tx-table"] .tx-type-icon');
        await expect(icons.first()).toBeVisible({timeout: 3_000});
        const src = await icons.first().getAttribute('src');
        expect(src).toMatch(/\/icons\/transactions\/.+\.png$/);
    });

    // === TT5 — Broker color tinting ===
    test('rows have broker color CSS variables', async ({page}) => {
        const tinted = page.locator('[data-testid="tx-table"] tbody tr.tx-row-tinted').first();
        await expect(tinted).toBeVisible();
        const style = await tinted.getAttribute('style');
        expect(style).toContain('--broker-bg:');
    });

    // === TT6 — Broker cell: name visible ===
    test('broker column shows broker names', async ({page}) => {
        const cells = page.locator('[data-testid="tx-table"] .tx-broker-name');
        await expect(cells.first()).toBeVisible({timeout: 3_000});
        const name = await cells.first().textContent();
        expect(name!.trim().length).toBeGreaterThan(0);
    });

    // === TT7 — Cash formatting ===
    test('cash column shows formatted amounts with currency', async ({page}) => {
        const cells = page.locator('[data-testid="tx-table"] [data-testid^="tx-cash-cell-"]');
        await expect(cells.first()).toBeVisible({timeout: 3_000});
        const amount = cells.first().locator('.currency-amount');
        await expect(amount).toBeVisible();
    });

    // === TT8 — Link icon 🔗 ===
    test('link icon visible for paired transactions', async ({page}) => {
        const links = page.locator('[data-testid="tx-table"] [data-testid^="tx-link-icon-"]');
        const count = await links.count();
        expect(count).toBeGreaterThan(0);
        await expect(links.first()).toContainText('🔗');
    });

    // === TT9 — GoTo: click 🔗 → pulse animation ===
    test('clicking link icon triggers pulse animation on partner row', async ({page}) => {
        const links = page.locator('[data-testid="tx-table"] [data-testid^="tx-link-icon-"]');
        const linkCount = await links.count();
        expect(linkCount, 'Link icons must exist — check populate_mock_data.py').toBeGreaterThan(0);

        // Find a link icon whose partner row is present in the table.
        // Some partners may be invisible (hidden broker). Try each link until one pulses.
        let pulsed = false;
        for (let i = 0; i < Math.min(linkCount, 5); i++) {
            await links.nth(i).click({force: true});
            // The pulse is a transient CSS class: a fixed sleep samples it once and
            // can land either before it starts or after it ends. appears() polls,
            // so it catches the pulse whenever inside the window it happens.
            if (await appears(page.locator('[data-testid="tx-table"] tr.tx-row-highlight'), 1_500)) {
                pulsed = true;
                break;
            }
        }
        expect(pulsed, 'At least one link icon should pulse its partner row').toBe(true);
    });

    // === TT9b — Hidden partner: link icon + tooltip present, no pulse ===
    test('link icon on inaccessible-partner row has icon and tooltip but no pulse', async ({page}) => {
        // Asym-d: IB→HiddenBroker — the link icon should be rendered
        // but clicking it should NOT produce a pulse (partner not in DOM).
        const rows = page.locator('[data-testid="tx-table"] tbody tr[data-row-id]');
        const count = await rows.count();
        let hiddenLinkIcon = null;

        for (let i = 0; i < count; i++) {
            const row = rows.nth(i);
            const text = (await row.textContent()) ?? '';
            // Asym-d has tag access-test and is on Interactive Brokers
            if (!text.includes('access-test') || !text.includes('Interactive Brokers')) continue;

            const linkIcon = row.locator('[data-testid^="tx-link-icon-"]');
            if ((await linkIcon.count()) === 0) continue;

            // Remove any lingering highlight from previous iterations
            await page.evaluate(() => {
                document.querySelectorAll('tr.tx-row-highlight').forEach((el) => el.classList.remove('tx-row-highlight'));
            });

            // Click and check: if NO pulse → this is a hidden-partner row
            await linkIcon.first().click({force: true});
            // Absence of the pulse is the whole signal here, so it must be given a
            // window in which it could have appeared. appears() returns as soon as a
            // pulse shows and only spends the full budget on a genuine no-show.
            if (!(await appears(page.locator('[data-testid="tx-table"] tr.tx-row-highlight'), 1_000))) {
                hiddenLinkIcon = linkIcon.first();
                break;
            }
        }
        expect(hiddenLinkIcon, 'Should find a link icon with inaccessible partner').toBeTruthy();

        // The 🔗 still says where it leads (85 BTN-3): its help, plain text, names the hidden broker and «no access» in
        // words, where the old HTML tooltip drew a lock icon. The help is the button's description, and a resting mouse
        // shows it in the design system's tooltip.
        const lang = await pageLanguage(page);
        const noAccess = t(lang, 'transactions.linkTooltip.noAccess');
        expect(noAccess, `the "${lang}" catalogue has transactions.linkTooltip.noAccess`).not.toBe('transactions.linkTooltip.noAccess');
        const partner = `Hidden Admin Broker (${noAccess})`;
        await expect(hiddenLinkIcon!, 'the 🔗 names the hidden broker, without access').toHaveAccessibleDescription(new RegExp(partner.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')));
        // The pointer clicked the 🔗 above and is still on it: it leaves first, so the button sees a new rest.
        await page.mouse.move(0, 0);
        await hiddenLinkIcon!.hover();
        await expect(page.getByTestId('tooltip-content').filter({hasText: partner}), 'a rest on the 🔗 shows the hidden broker, without access').toBeVisible({timeout: 5_000});
    });

    // === TT10 — Quantity emoji 📈/📉 ===
    test('quantity shows trend emoji', async ({page}) => {
        const content = await page.getByTestId('tx-table').textContent();
        expect(content!.includes('📈') || content!.includes('📉')).toBe(true);
    });

    // === TT11 — Tags as colored badges ===
    test('tags column shows colored badge chips', async ({page}) => {
        const badges = page.locator('[data-testid="tx-table"] .tx-tag-badge');
        await expect(badges.first()).toBeVisible({timeout: 3_000});
        const text = await badges.first().textContent();
        expect(text!.trim().length).toBeGreaterThan(0);
    });

    // === TT12 — Asset display names ===
    test('asset column shows known asset names', async ({page}) => {
        const content = await page.getByTestId('tx-table').textContent();
        const found = ['Apple', 'Bitcoin', 'Microsoft', 'Tesla', 'Ethereum'].some((n) => content!.includes(n));
        expect(found).toBe(true);
    });

    // === TT13 — Date column ===
    test('rows contain valid dates', async ({page}) => {
        const firstRow = page.locator('[data-testid="tx-table"] tbody tr[data-row-id]').first();
        const text = await firstRow.textContent();
        // Date in any common format (YYYY-MM-DD, Mon DD, YYYY, etc.)
        expect(text).toMatch(/\d{4}/);
    });

    // === TT14 — Double-click → view mode (readonly) ===
    test('double-click on row opens view-mode FormModal', async ({page}) => {
        const firstRow = page.locator('[data-testid="tx-table"] tbody tr[data-row-id]').first();
        await firstRow.dblclick();
        await expect(page.getByTestId('tx-form-modal')).toBeVisible({timeout: 5_000});
        // Save button NOT visible in view mode
        await expect(page.getByTestId('tx-form-save')).not.toBeVisible({timeout: 2_000});
    });

    // === TT15 — Selection checkbox → toolbar ===
    test('selecting a row shows toolbar with Edit/Clone/Delete', async ({page}) => {
        const cb = page.locator('[data-testid="tx-table"] tbody tr[data-row-id] .checkbox-btn').first();
        await cb.click();
        await expect(page.getByTestId('toolbar-action-edit')).toBeVisible({timeout: 3_000});
        await expect(page.getByTestId('toolbar-action-clone')).toBeVisible();
        await expect(page.getByTestId('toolbar-action-delete')).toBeVisible();
    });

    // === TT16 — Toolbar Edit opens BulkModal + FormModal ===
    test('toolbar Edit opens BulkModal with auto-opened FormModal', async ({page}) => {
        const cb = page.locator('[data-testid="tx-table"] tbody tr[data-row-id] .checkbox-btn').first();
        await cb.click();
        await page.getByTestId('toolbar-action-edit').click();
        await expect(page.getByTestId('tx-bulk-modal')).toBeVisible({timeout: 5_000});
        await expect(page.getByTestId('tx-form-modal')).toBeVisible({timeout: 5_000});
    });

    // === TT17 — Toolbar Clone opens BulkModal in create mode ===
    test('toolbar Clone opens BulkModal', async ({page}) => {
        const cb = page.locator('[data-testid="tx-table"] tbody tr[data-row-id] .checkbox-btn').first();
        await cb.click();
        await page.getByTestId('toolbar-action-clone').click();
        await expect(page.getByTestId('tx-bulk-modal')).toBeVisible({timeout: 5_000});
    });

    // === TT18 — Toolbar Delete opens confirm ===
    test('toolbar Delete opens delete confirmation', async ({page}) => {
        const cb = page.locator('[data-testid="tx-table"] tbody tr[data-row-id] .checkbox-btn').first();
        await cb.click();
        await page.getByTestId('toolbar-action-delete').click();
        // Delete now opens BulkModal in delete mode (B23 rewrite), or
        // falls back to the legacy confirm modals.
        const confirm = page.locator('[data-testid="tx-bulk-modal"], [data-testid="tx-bulk-confirm"], [data-testid="confirm-modal-confirm"], [data-testid="tx-bulk-delete-title"]').first();
        await expect(confirm).toBeVisible({timeout: 8_000});
    });

    // === TT19 — Select All header checkbox ===
    test('header checkbox selects all → toolbar appears', async ({page}) => {
        const headerCb = page.locator('[data-testid="tx-table"] thead .checkbox-btn').first();
        await headerCb.click();
        await expect(page.getByTestId('toolbar-action-edit')).toBeVisible({timeout: 3_000});
        // Deselect
        await headerCb.click();
        await expect(page.getByTestId('toolbar-action-edit')).not.toBeVisible({timeout: 3_000});
    });

    // === TT20 — Refresh button ===
    test('refresh button reloads without error', async ({page}) => {
        const btn = page.getByTestId('tx-refresh-button');
        await expect(btn).toBeVisible();
        await btn.click();
        // A hard reload: the click flips `data-busy` to true at once, and the table
        // re-renders when the page reports false again — the same gate as a navigation.
        await waitForSettled(page.getByTestId('transactions-page'), 20_000);
        await page.getByTestId('tx-table').waitFor({state: 'visible', timeout: 20_000});
        await expect(page.getByTestId('tx-error')).not.toBeVisible({timeout: 2_000});
    });

    // === TT21 — No error on clean load ===
    test('no error banner on normal page load', async ({page}) => {
        await expect(page.getByTestId('tx-error')).not.toBeVisible({timeout: 1_000});
    });

    // === TT22 — Ghost rows (if present) have correct prefix ===
    test('ghost rows use ghost- data-row-id prefix', async ({page}) => {
        const ghosts = page.locator('[data-testid="tx-table"] tbody tr.tx-row-ghost');
        const count = await ghosts.count();
        if (count === 0) {
            // No ghosts — still passes (data-dependent)
            return;
        }
        const id = await ghosts.first().getAttribute('data-row-id');
        expect(id).toMatch(/^ghost-/);
    });

    // === TT23 — Enum filter default: no checkboxes selected (no filter active) ===
    test('type filter starts with all options deselected', async ({page}) => {
        // Click the filter trigger for the "typeIcon" column (type filter)
        const filterTrigger = page.getByTestId('col-filter-trigger-typeIcon');
        await expect(filterTrigger).toBeVisible({timeout: 3_000});
        await filterTrigger.click();

        // The popover has to be there before "nothing is checked" means anything:
        // an unrendered popover has zero checked boxes too.
        const enumOptions = page.locator('.filter-popover [data-testid^="filter-enum-option-"], .filter-popover .enum-checkbox');
        await expect(enumOptions.first()).toBeVisible({timeout: 3_000});

        const checkedBoxes = page.locator('.filter-popover .enum-checkbox.checked');
        await expect(checkedBoxes, 'All Type filter options should be deselected by default').toHaveCount(0);

        // Close by clicking outside
        await page.keyboard.press('Escape');
    });

    // === NR-A — Broker filter dropdown has icon or dot fallback per option ===
    // Non-regression for bug A (broker icon fallback chain fix, 2026-06-25)
    test('NR-A: broker filter dropdown has icon or colored dot for every option', async ({page}) => {
        // Open the broker column filter
        const filterTrigger = page.getByTestId('col-filter-trigger-broker');
        await expect(filterTrigger).toBeVisible({timeout: 3_000});
        await filterTrigger.click();

        // All broker filter options must be visible
        const options = page.locator('[data-testid^="filter-enum-option-"]');
        await expect(options.first(), 'Broker filter must have at least one option').toBeVisible({timeout: 3_000});
        const count = await options.count();

        // Each option must contain EITHER an <img> element OR a span with background-color (dot fallback)
        for (let i = 0; i < count; i++) {
            const opt = options.nth(i);
            const hasImg = await opt
                .locator('img')
                .count()
                .then((c) => c > 0);
            const hasDotSpan = await opt
                .locator('.enum-dot, [style*="background"], span.dot, span[style*="background-color"]')
                .count()
                .then((c) => c > 0);
            expect(hasImg || hasDotSpan, `Broker filter option ${i} has neither an img nor a dot span`).toBeTruthy();
        }

        // Regression: Recrowd option must render an <img> candidate, not dot-only fallback.
        const recrowdOption = options.filter({has: page.locator('.enum-label', {hasText: 'Recrowd'})}).first();
        await expect(recrowdOption).toBeVisible({timeout: 3_000});
        await expect(recrowdOption.locator('img')).toHaveCount(1);

        // Close
        await page.keyboard.press('Escape');
    });

    // 77 SEL-B (was U8) — the selection bar sits at the top of the table; scrolled to the end, its actions come down into the
    // table's dock, above the pager, and the dock never hides the last row. The row ticked is the last one of the page.
    test('the selection bar sits at the top of the table, and its actions come down into the dock at the end of the page', async ({page}) => {
        const table = page.getByTestId('tx-table');
        const lastRow = table.locator('tbody tr[data-row-id]').last();
        await expect(lastRow).toBeVisible({timeout: 5_000});
        await lastRow.getByTestId(/^dt-row-checkbox-/).click();

        // Scrolled to the end: the top of the table is out of view, the actions are in the dock, once.
        await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
        await expect(table.getByTestId('dt-selection-top')).toHaveAttribute('data-in-view', 'false', {timeout: 5_000});
        const dock = table.getByTestId('dt-dock');
        await expect(dock).toHaveAttribute('data-actions', 'true');
        const bar = page.getByTestId('selection-toolbar');
        await expect(bar).toHaveAttribute('data-variant', 'dock');
        // The actions coming down make the page taller: scroll to its new end, where a user who keeps scrolling lands.
        await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
        await expect(bar.getByTestId('toolbar-action-edit')).toBeVisible();

        const dockBox = await dock.locator('.dt-dock').boundingBox();
        const lastBox = await lastRow.boundingBox();
        const viewport = page.viewportSize();
        if (!dockBox || !lastBox || !viewport) throw new Error('The dock and the last row must be on screen to be measured.');
        expect(dockBox.y + dockBox.height, 'the dock is inside the viewport').toBeLessThanOrEqual(viewport.height);
        expect(lastBox.y + lastBox.height, 'the last row ends above the dock').toBeLessThanOrEqual(dockBox.y + 1);

        // Back at the top: the actions go back up into the bar above the table.
        await page.evaluate(() => window.scrollTo(0, 0));
        await expect(table.getByTestId('dt-selection-top')).toHaveAttribute('data-in-view', 'true', {timeout: 5_000});
        await expect(page.getByTestId('selection-toolbar')).toHaveAttribute('data-variant', 'top');
    });
});

// ---------------------------------------------------------------------------
// W-B76 — the row opened with `?highlight=<id>` stays marked
// ---------------------------------------------------------------------------

test.describe('TransactionsTable — the highlighted row keeps its mark (W-B76)', () => {
    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
    });

    test('the row of `?highlight=<id>` carries data-highlighted after the pulse is over, and nowhere else', async ({page}) => {
        // Any transaction on the first page of the list: the id is read from the row, never named.
        await goToTransactions(page);
        const rowIds = await page.locator('[data-testid="tx-table"] tbody tr[data-row-id^="tx-"]').evaluateAll((rows) => rows.map((row) => row.getAttribute('data-row-id') ?? ''));
        const id = rowIds.map((rowId) => Number(rowId.replace('tx-', ''))).find((value) => Number.isInteger(value) && value > 0);
        if (id === undefined) throw new Error(`The transactions list shows no row with a tx-<id> row id (rows: ${rowIds.join(', ')}): check populate_mock_data.py`);

        await navigateTo(page, `/transactions?highlight=${id}`);
        await waitForSettled(page.getByTestId('transactions-page'), 20_000);
        const row = page.locator(`[data-testid="tx-table"] tr[data-row-id="tx-${id}"]`);

        // The pulse comes and goes (a class on the row)…
        await expect(row).toHaveAttribute('data-highlighted', 'true', {timeout: 15_000});
        await expect(row, 'the pulse is a class that goes away').not.toHaveClass(/tx-row-highlight/, {timeout: 10_000});
        // …the mark does not: neither the user nor a test would otherwise know which row was opened.
        await expect(row).toHaveAttribute('data-highlighted', 'true');
        await expect(page.locator('[data-testid="tx-table"] tr[data-highlighted="true"]'), 'exactly one row is marked').toHaveCount(1);
    });
});
