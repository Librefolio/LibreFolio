/**
 * «Ultime variazioni» on the «Profilo» tab (plan 68, E6a): the panel is folded and closed; opened, it lists the asset's
 * latest changes — each with its kind of sentence and who wrote it — and «Dimentica» takes one out of the history after
 * a confirmation, as if it had never been written: «now» goes back to the value before, and the card shows it.
 *
 * «Correggi» of the «Storia del dato» window (PF-M2) moves the day a value written by hand is true from: the request
 * carries only what changed, and the profile reads the value from that day.
 *
 * On a phone the tab reads in full: one page of changes draws no page selector over the rows, a figure's label wraps
 * inside its card and an enricher's name keeps its line, in the four languages (measured on the boxes, not on the words).
 *
 * The asset is the test's own (a unique name), created over the API with two values of the TER written by hand, and
 * deleted by id. Read through test ids, data attributes and the API, never through translated text.
 */
import {expect, test} from '../fixtures/playwright';
import {login, setLanguage} from '../fixtures/auth-helpers';
import {TEST_USER} from '../fixtures/test-users';
import {uniqueToken} from '../fixtures/unique';
import {daysAgoIso, todayIso} from '../fixtures/dates';
import {API_BASE, goToAssetDetailPage} from './assets-helpers';

type Change = {id: number; key: string; source: string};

test.describe('«Ultime variazioni» on the Profilo tab (plan 68, E6a)', () => {
    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
    });

    test('lists the changes by hand with their author, and «Dimentica» puts the TER back to the value before', async ({page}) => {
        // The detail page loads cold, then the tab, then the panel's read
        test.setTimeout(60_000);
        const name = `E2E profile changes ${uniqueToken(8)}`;
        const created = await page.request.post(`${API_BASE}/assets`, {data: [{display_name: name, currency: 'EUR', asset_type: 'ETF', profile: {ter: '0.0022'}}]});
        expect(created.status(), `POST ${API_BASE}/assets: ${await created.text()}`).toBe(201);
        const assetId = ((await created.json()) as {results: Array<{asset_id: number}>}).results[0].asset_id;
        try {
            const patched = await page.request.patch(`${API_BASE}/assets`, {data: [{asset_id: assetId, profile: {ter: '0.0019'}}]});
            expect(patched.status(), `PATCH ${API_BASE}/assets: ${await patched.text()}`).toBe(200);
            const read = await page.request.post(`${API_BASE}/assets/profile/query`, {data: [{asset_id: assetId, date_range: {start: todayIso()}, keys: [], changes: {}}]});
            const changes = ((await read.json()) as {items: Array<{changes: {items: Change[]}}>}).items[0].changes.items.filter((change) => change.key === 'ter');
            expect(
                changes.map((change) => change.source),
                'two TER rows by hand',
            ).toEqual(['user', 'user']);
            const [latest, first] = changes;

            await goToAssetDetailPage(page, String(assetId));
            await page.getByTestId('asset-detail-tab-profile').click();
            const tab = page.getByTestId('asset-profile-tab');
            await expect(tab).toHaveAttribute('data-status', 'ready', {timeout: 15_000});
            const value = page.getByTestId('profile-key-figure-ter-value');
            const shownBefore = (await value.textContent())?.trim() ?? '';
            expect(shownBefore, 'barrier: the card shows the TER').not.toBe('');

            const panel = page.getByTestId('profile-changes-panel');
            await expect(panel).toHaveAttribute('data-open', 'false');
            await page.getByTestId('profile-changes-toggle').click();
            await expect(panel).toHaveAttribute('data-status', 'ready', {timeout: 10_000});
            await expect(page.getByTestId(`profile-change-what-${latest.id}`)).toHaveAttribute('data-kind', 'byHand');
            await expect(page.getByTestId(`profile-change-what-${first.id}`)).toHaveAttribute('data-kind', 'firstByHand');
            // «Prima» and «Dopo» in two columns (87 A3): the value before of the latest is the value after of the first
            await expect(page.getByTestId(`profile-change-before-${first.id}`)).toHaveAttribute('data-empty', 'true');
            const firstValue = ((await page.getByTestId(`profile-change-after-${first.id}`).textContent()) ?? '').trim();
            expect(firstValue).not.toBe('');
            await expect(page.getByTestId(`profile-change-before-${latest.id}`)).toHaveText(firstValue);
            const who = page.getByTestId(`profile-change-who-${latest.id}`);
            await expect(who).toHaveAttribute('data-source', 'user');
            // «Chi» stays in sight beside the two values: the columns fit the table, nothing scrolls sideways (87 A3)
            const hidden = await page
                .getByTestId('profile-changes-table')
                .locator('table')
                .evaluate((table) => {
                    let scroller: HTMLElement | null = table.parentElement;
                    while (scroller && !/auto|scroll/.test(getComputedStyle(scroller).overflowX)) scroller = scroller.parentElement;
                    return scroller ? scroller.scrollWidth - scroller.clientWidth : 0;
                });
            expect(hidden, 'the table scrolls sideways').toBeLessThanOrEqual(1);
            await expect(who).toContainText(TEST_USER.username);

            // «Dimentica» on the latest row: it asks first
            await page.getByTestId(`row-actions-${latest.id}`).click();
            await page.getByTestId(`profile-change-forget-${latest.id}`).click();
            await expect(page.getByTestId('profile-changes-confirm')).toBeVisible();
            const [forget] = await Promise.all([page.waitForRequest((request) => request.method() === 'DELETE' && new URL(request.url()).pathname === `${API_BASE}/assets/profile`), page.getByTestId('confirm-modal-confirm').click()]);
            expect((forget.postDataJSON() as Array<{update_ids: number[]}>)[0].update_ids).toEqual([latest.id]);

            // The row is gone, and «now» is the value before: the API says so, and the card shows another value
            await expect(page.getByTestId(`profile-change-what-${latest.id}`)).toHaveCount(0, {timeout: 10_000});
            await expect
                .poll(
                    async () => {
                        const now = await page.request.post(`${API_BASE}/assets/profile/query`, {data: [{asset_id: assetId, date_range: {start: todayIso()}, keys: ['ter']}]});
                        return String(((await now.json()) as {items: Array<{voices?: Record<string, Array<{value: unknown}>>}>}).items[0]?.voices?.ter?.at(-1)?.value ?? '');
                    },
                    {timeout: 10_000, message: 'the TER goes back to the value before'},
                )
                .toBe('0.0022');
            await expect(tab).toHaveAttribute('data-busy', 'false', {timeout: 10_000});
            await expect(value).not.toHaveText(shownBefore, {timeout: 10_000});
        } finally {
            await page.request.delete(`${API_BASE}/assets?asset_ids=${assetId}`);
        }
    });

    test('at phone width the open panel stays inside the page: only its table scrolls sideways', async ({page}) => {
        test.setTimeout(60_000);
        await page.setViewportSize({width: 390, height: 844});
        const name = `E2E profile changes phone ${uniqueToken(8)}`;
        const created = await page.request.post(`${API_BASE}/assets`, {data: [{display_name: name, currency: 'EUR', asset_type: 'ETF', profile: {ter: '0.0022', description: 'A fund of the test, with a description long enough to wrap on a phone.'}}]});
        expect(created.status(), `POST ${API_BASE}/assets: ${await created.text()}`).toBe(201);
        const assetId = ((await created.json()) as {results: Array<{asset_id: number}>}).results[0].asset_id;
        try {
            const patched = await page.request.patch(`${API_BASE}/assets`, {data: [{asset_id: assetId, profile: {ter: '0.0019'}}]});
            expect(patched.status(), `PATCH ${API_BASE}/assets: ${await patched.text()}`).toBe(200);
            await goToAssetDetailPage(page, String(assetId));
            await page.getByTestId('asset-detail-tab-profile').click();
            await expect(page.getByTestId('asset-profile-tab')).toHaveAttribute('data-status', 'ready', {timeout: 15_000});
            await page.getByTestId('profile-changes-toggle').click();
            const panel = page.getByTestId('profile-changes-panel');
            await expect(panel).toHaveAttribute('data-status', 'ready', {timeout: 10_000});
            await expect(panel.locator('[data-testid^="profile-change-what-"]')).toHaveCount(3);
            // On a phone the values carry their day and their author under them (one column, the mock's shot 14)
            await expect(panel.locator('[data-testid^="profile-change-detail-"]')).toHaveCount(3);
            // Three changes, one page: no page selector, which would float over the rows
            await expect(panel.getByTestId('profile-changes-pager')).toHaveCount(0);
            await panel.scrollIntoViewIfNeeded();

            const sizes = await page.evaluate(() => ({page: document.scrollingElement?.scrollWidth ?? 0, viewport: window.innerWidth}));
            expect(sizes.page, `the page must not scroll sideways: ${JSON.stringify(sizes)}`).toBeLessThanOrEqual(sizes.viewport);
            const box = await panel.boundingBox();
            expect(box && box.x >= 0 && box.x + box.width <= 390, `the panel inside the screen: ${JSON.stringify(box)}`).toBe(true);
        } finally {
            await page.request.delete(`${API_BASE}/assets?asset_ids=${assetId}`);
        }
    });

    test('at phone width a figure’s label wraps inside its card and an enricher’s name is read in full, in the four languages', async ({page}) => {
        test.setTimeout(90_000);
        await page.setViewportSize({width: 360, height: 780});
        const isin = `ZZ${uniqueToken(9)}0`.toUpperCase();
        // An enricher this instance does not serve: its row shows the code, and «no page for this asset» after it
        const code = 'notinstalled';
        const created = await page.request.post(`${API_BASE}/assets`, {data: [{display_name: `E2E profile labels ${uniqueToken(8)}`, currency: 'EUR', asset_type: 'ETF', identifier_isin: isin, enrichers: {[code]: {identifier_type: 'ISIN', identifier: isin}}}]});
        expect(created.status(), `POST ${API_BASE}/assets: ${await created.text()}`).toBe(201);
        const assetId = ((await created.json()) as {results: Array<{asset_id: number}>}).results[0].asset_id;
        try {
            await goToAssetDetailPage(page, String(assetId));
            await page.getByTestId('asset-detail-tab-profile').click();
            await expect(page.getByTestId('asset-profile-tab')).toHaveAttribute('data-status', 'ready', {timeout: 15_000});
            const labels = page.locator('[data-testid^="profile-key-figure-"][data-testid$="-label"]');
            const name = page.getByTestId(`asset-enricher-name-${code}`);
            for (const language of ['en', 'it', 'fr', 'es'] as const) {
                await setLanguage(page, language);
                await expect(page.getByTestId('profile-key-figure-market_cap-label'), 'barrier: the cards are drawn').toBeVisible();
                const cut = await labels.evaluateAll((all) => all.filter((label) => label.scrollWidth > label.clientWidth + 1 || label.scrollHeight > label.clientHeight + 1).map((label) => label.textContent?.trim()));
                expect(cut, `${language}: labels cut inside their card`).toEqual([]);

                await expect(name).toHaveText(code);
                const box = await name.evaluate((element) => ({cut: element.scrollWidth - element.clientWidth, height: element.clientHeight, line: parseFloat(getComputedStyle(element).lineHeight)}));
                expect(box.cut, `${language}: the enricher's name is cut ${JSON.stringify(box)}`).toBeLessThanOrEqual(1);
                expect(box.height, `${language}: the enricher's name is broken ${JSON.stringify(box)}`).toBeLessThan(box.line * 1.5);
            }
            const sizes = await page.evaluate(() => ({page: document.scrollingElement?.scrollWidth ?? 0, viewport: window.innerWidth}));
            expect(sizes.page, `the page must not scroll sideways: ${JSON.stringify(sizes)}`).toBeLessThanOrEqual(sizes.viewport);
        } finally {
            await page.request.delete(`${API_BASE}/assets?asset_ids=${assetId}`);
        }
    });

    test('«Correggi» of «Storia del dato» moves the day a value written by hand is true from (PF-M2)', async ({page}) => {
        test.setTimeout(60_000);
        const name = `E2E profile correct ${uniqueToken(8)}`;
        const day = daysAgoIso(10);
        const created = await page.request.post(`${API_BASE}/assets`, {data: [{display_name: name, currency: 'EUR', asset_type: 'ETF', profile: {ter: '0.0022'}}]});
        expect(created.status(), `POST ${API_BASE}/assets: ${await created.text()}`).toBe(201);
        const assetId = ((await created.json()) as {results: Array<{asset_id: number}>}).results[0].asset_id;
        try {
            const read = await page.request.post(`${API_BASE}/assets/profile/query`, {data: [{asset_id: assetId, date_range: {start: todayIso()}, keys: [], changes: {key: 'ter'}}]});
            const [row] = ((await read.json()) as {items: Array<{changes: {items: Change[]}}>}).items[0].changes.items;

            await goToAssetDetailPage(page, String(assetId));
            await page.getByTestId('asset-detail-tab-profile').click();
            await expect(page.getByTestId('asset-profile-tab')).toHaveAttribute('data-status', 'ready', {timeout: 15_000});
            await page.getByTestId('profile-key-figure-ter-history').click();
            const history = page.getByTestId('profile-history');
            await expect(history).toHaveAttribute('data-status', 'ready', {timeout: 10_000});

            await history.getByTestId(`row-actions-${row.id}`).click();
            await page.getByTestId(`profile-change-correct-${row.id}`).click();
            const correct = page.getByTestId('profile-correct');
            await expect(correct).toHaveAttribute('data-source', 'user');
            await expect(page.getByTestId('profile-correct-source-note')).toHaveCount(0);
            const save = page.getByTestId('profile-correct-save');
            await expect(save, 'nothing changed yet').toBeDisabled();
            const since = page.getByTestId('profile-correct-since');
            await since.fill(day);
            await since.blur();
            await expect(save).toBeEnabled();

            const [patch] = await Promise.all([page.waitForRequest((request) => request.method() === 'PATCH' && new URL(request.url()).pathname === `${API_BASE}/assets/profile`), save.click()]);
            expect(patch.postDataJSON()).toEqual([{asset_id: assetId, update_id: row.id, since: day, as_of: expect.any(String)}]);
            await expect(correct).toHaveCount(0, {timeout: 10_000});
            await expect(history).toHaveAttribute('data-status', 'ready', {timeout: 10_000});
            // Written today, true from ten days ago: the table says both
            await expect(history.locator('[data-testid^="profile-change-written-"]')).toHaveCount(1);
            // PF-T3: a click on the row puts the lane's cursor on the day it is true from, not on the day it was written
            const lane = history.getByTestId('profile-history-timeline');
            await history.locator('[data-testid^="profile-change-written-"]').click();
            await expect(lane).toHaveAttribute('data-cursor', day);
            const after = await page.request.post(`${API_BASE}/assets/profile/query`, {data: [{asset_id: assetId, date_range: {start: day}, keys: ['ter']}]});
            const [step] = ((await after.json()) as {items: Array<{voices: Record<string, Array<{date: string; value: string; source: string}>>}>}).items[0].voices.ter;
            expect([step.date, step.value, step.source]).toEqual([day, '0.0022', 'user']);
        } finally {
            await page.request.delete(`${API_BASE}/assets?asset_ids=${assetId}`);
        }
    });

    test('the TER card opens its «Storia del dato»: the chart and every row of the voice, and «Dimentica» there puts the card back (E6b)', async ({page}) => {
        test.setTimeout(60_000);
        const name = `E2E profile history ${uniqueToken(8)}`;
        const created = await page.request.post(`${API_BASE}/assets`, {data: [{display_name: name, currency: 'EUR', asset_type: 'ETF', profile: {ter: '0.0022'}}]});
        expect(created.status(), `POST ${API_BASE}/assets: ${await created.text()}`).toBe(201);
        const assetId = ((await created.json()) as {results: Array<{asset_id: number}>}).results[0].asset_id;
        try {
            const patched = await page.request.patch(`${API_BASE}/assets`, {data: [{asset_id: assetId, profile: {ter: '0.0019'}}]});
            expect(patched.status(), `PATCH ${API_BASE}/assets: ${await patched.text()}`).toBe(200);
            const read = await page.request.post(`${API_BASE}/assets/profile/query`, {data: [{asset_id: assetId, date_range: {start: todayIso()}, keys: [], changes: {key: 'ter'}}]});
            const [latest] = ((await read.json()) as {items: Array<{changes: {items: Change[]}}>}).items[0].changes.items;

            await goToAssetDetailPage(page, String(assetId));
            await page.getByTestId('asset-detail-tab-profile').click();
            const tab = page.getByTestId('asset-profile-tab');
            await expect(tab).toHaveAttribute('data-status', 'ready', {timeout: 15_000});
            const value = page.getByTestId('profile-key-figure-ter-value');
            const shownBefore = (await value.textContent())?.trim() ?? '';

            await page.getByTestId('profile-key-figure-ter-history').click();
            const history = page.getByTestId('profile-history');
            await expect(history).toHaveAttribute('data-status', 'ready', {timeout: 10_000});
            await expect(history).toHaveAttribute('data-voice', 'ter');
            // Two values of the same day: one step, the later; the voice's rows are both in the table, without «Dato»
            await expect(page.getByTestId('profile-history-chart')).toHaveAttribute('data-hand-count', '1');
            await expect(history.locator('[data-testid^="profile-change-what-"]')).toHaveCount(2);
            await expect(history.getByTestId('dt-header-voice')).toHaveCount(0);

            await history.getByTestId(`row-actions-${latest.id}`).click();
            await page.getByTestId(`profile-change-forget-${latest.id}`).click();
            await expect(page.getByTestId('profile-changes-confirm')).toBeVisible();
            await page.getByTestId('confirm-modal-confirm').click();

            await expect(history.getByTestId(`profile-change-what-${latest.id}`)).toHaveCount(0, {timeout: 10_000});
            await expect(history).toHaveAttribute('data-status', 'ready', {timeout: 10_000});
            await page.getByTestId('profile-history-close').click();
            await expect(history).toHaveCount(0);
            await expect(tab).toHaveAttribute('data-busy', 'false', {timeout: 10_000});
            await expect(value).not.toHaveText(shownBefore, {timeout: 10_000});
        } finally {
            await page.request.delete(`${API_BASE}/assets?asset_ids=${assetId}`);
        }
    });

    test('a detail row of a text voice opens its history: the window, no chart, its rows (E6b)', async ({page}) => {
        test.setTimeout(60_000);
        const name = `E2E profile history text ${uniqueToken(8)}`;
        const created = await page.request.post(`${API_BASE}/assets`, {data: [{display_name: name, currency: 'EUR', asset_type: 'ETF', profile: {index_name: 'FTSE All-World'}}]});
        expect(created.status(), `POST ${API_BASE}/assets: ${await created.text()}`).toBe(201);
        const assetId = ((await created.json()) as {results: Array<{asset_id: number}>}).results[0].asset_id;
        try {
            await goToAssetDetailPage(page, String(assetId));
            await page.getByTestId('asset-detail-tab-profile').click();
            await expect(page.getByTestId('asset-profile-tab')).toHaveAttribute('data-status', 'ready', {timeout: 15_000});

            await page.getByTestId('profile-detail-index_name-history').click();
            const history = page.getByTestId('profile-history');
            await expect(history).toHaveAttribute('data-status', 'ready', {timeout: 10_000});
            await expect(history).toHaveAttribute('data-voice', 'index_name');
            await expect(page.getByTestId('profile-history-chart'), 'a text has no line chart').toHaveCount(0);
            // PF-T3: every voice has its lane above the table
            await expect(history.getByTestId('profile-history-timeline').locator('[data-chart-ready="true"]')).toHaveCount(1);
            await expect(history.locator('[data-testid^="profile-change-what-"]')).toHaveCount(1);
            // The identifiers (ISIN, ticker) are no voices of the profile: their rows open no history
            await expect(page.getByTestId('profile-detail-isin')).toBeVisible();
            await expect(page.getByTestId('profile-detail-isin-history')).toHaveCount(0);
            await expect(page.getByTestId('profile-detail-ticker-history')).toHaveCount(0);
        } finally {
            await page.request.delete(`${API_BASE}/assets?asset_ids=${assetId}`);
        }
    });

    test('the clocks beside the countries and «Descrizione» open their history: the window with the lane and the table, no line chart (E6b2, PF-T3)', async ({page}) => {
        test.setTimeout(60_000);
        const name = `E2E profile history map ${uniqueToken(8)}`;
        const created = await page.request.post(`${API_BASE}/assets`, {data: [{display_name: name, currency: 'EUR', asset_type: 'ETF', profile: {geography: {USA: '0.6', JPN: '0.4'}, description: 'A fund of the test.'}}]});
        expect(created.status(), `POST ${API_BASE}/assets: ${await created.text()}`).toBe(201);
        const assetId = ((await created.json()) as {results: Array<{asset_id: number}>}).results[0].asset_id;
        try {
            await goToAssetDetailPage(page, String(assetId));
            await page.getByTestId('asset-detail-tab-profile').click();
            await expect(page.getByTestId('asset-profile-tab')).toHaveAttribute('data-status', 'ready', {timeout: 15_000});
            // No sectors written: no clock beside them
            await expect(page.getByTestId('profile-classification-sector-history')).toHaveCount(0);

            const history = page.getByTestId('profile-history');
            for (const [clock, voice] of [
                ['profile-classification-geography-history', 'geography'],
                ['asset-profile-description-history', 'description'],
            ] as const) {
                await page.getByTestId(clock).click();
                await expect(history).toHaveAttribute('data-status', 'ready', {timeout: 10_000});
                await expect(history).toHaveAttribute('data-voice', voice);
                await expect(page.getByTestId('profile-history-chart'), 'a map or a text has no line chart').toHaveCount(0);
                await expect(history.locator('[data-testid^="profile-change-what-"]')).toHaveCount(1);
                if (voice === 'description') {
                    // Two columns wide enough to read (87 A3): the text is not squeezed into a strip
                    const columns = await history.evaluate((root) => ['before', 'after'].map((id) => root.querySelector(`[data-testid="dt-header-${id}"]`)?.getBoundingClientRect().width ?? 0));
                    expect(Math.min(...columns), `«Prima» and «Dopo» of a text: ${JSON.stringify(columns)}`).toBeGreaterThanOrEqual(280);
                }
                await page.getByTestId('profile-history-close').click();
                await expect(history).toHaveCount(0);
            }
        } finally {
            await page.request.delete(`${API_BASE}/assets?asset_ids=${assetId}`);
        }
    });

    test('the history of the countries: the bars of the newest change, a row picks another, «Area» draws the whole history (87 B3)', async ({page}) => {
        test.setTimeout(60_000);
        const name = `E2E profile map chart ${uniqueToken(8)}`;
        const created = await page.request.post(`${API_BASE}/assets`, {data: [{display_name: name, currency: 'EUR', asset_type: 'ETF', profile: {geography: {USA: '0.5', DEU: '0.2', GBR: '0.15', JPN: '0.15'}}}]});
        expect(created.status(), `POST ${API_BASE}/assets: ${await created.text()}`).toBe(201);
        const assetId = ((await created.json()) as {results: Array<{asset_id: number}>}).results[0].asset_id;
        try {
            const patched = await page.request.patch(`${API_BASE}/assets`, {data: [{asset_id: assetId, profile: {geography: {USA: '0.55', DEU: '0.15', GBR: '0.15', JPN: '0.15'}}}]});
            expect(patched.status(), `PATCH ${API_BASE}/assets: ${await patched.text()}`).toBe(200);
            await goToAssetDetailPage(page, String(assetId));
            await page.getByTestId('asset-detail-tab-profile').click();
            await expect(page.getByTestId('asset-profile-tab')).toHaveAttribute('data-status', 'ready', {timeout: 15_000});
            await page.getByTestId('profile-classification-geography-history').click();
            const history = page.getByTestId('profile-history');
            await expect(history).toHaveAttribute('data-status', 'ready', {timeout: 10_000});

            // The newest change: only the two countries that moved, its row tinted
            const chart = history.getByTestId('profile-map-chart');
            await expect(chart).toHaveAttribute('data-mode', 'bars');
            // The bars wait for the history: their colours are its order (87 B3b)
            await expect(chart).toHaveAttribute('data-steps', 'ready', {timeout: 10_000});
            const bars = chart.getByTestId('profile-map-chart-bars');
            await expect(bars).toHaveAttribute('data-shown', '2');
            await expect(bars).toHaveAttribute('data-unchanged', '2');
            await expect(chart.getByTestId('profile-map-chart-bars-bar-USA')).toHaveAttribute('data-after', '55');
            const table = history.getByTestId('profile-changes-table');
            const rows = table.locator('tbody tr[data-row-id]');
            await expect(rows).toHaveCount(2);
            const [newest, oldest] = await rows.evaluateAll((list) => list.map((row) => row.getAttribute('data-row-id')));
            await expect(table).toHaveAttribute('data-chosen', String(newest));

            // The first value, picked from its row: every country comes in
            await table.locator(`tbody tr[data-row-id="${oldest}"]`).click();
            await expect(table).toHaveAttribute('data-chosen', String(oldest));
            await expect(bars).toHaveAttribute('data-shown', '4');
            await expect(chart.getByTestId('profile-map-chart-bars-bar-USA')).toHaveAttribute('data-before', '');

            // «Area»: the history read when the chart opened, drawn by the Dashboard's chart
            await chart.getByTestId('profile-map-chart-mode-area').click();
            await expect(chart).toHaveAttribute('data-mode', 'area');
            await expect(chart).toHaveAttribute('data-steps', 'ready', {timeout: 10_000});
            await expect(chart.getByTestId('profile-map-chart-area').locator('[data-chart-ready]')).toHaveCount(1);
            // Back to «Barre», so the choice remembered in this browser is the default again
            await chart.getByTestId('profile-map-chart-mode-bars').click();
            await expect(chart).toHaveAttribute('data-mode', 'bars');
            await page.getByTestId('profile-history-close').click();
            await expect(history).toHaveCount(0);

            // «Ultime variazioni»: «Mostra il grafico» opens the same bars under the row of the newest change
            await page.getByTestId('profile-changes-toggle').click();
            const panel = page.getByTestId('profile-changes-panel');
            await expect(panel).toHaveAttribute('data-status', 'ready', {timeout: 10_000});
            await panel.getByTestId(`profile-change-chart-${newest}`).click();
            await expect(panel.getByTestId(`dt-row-detail-${newest}`)).toBeVisible();
            await expect(panel.getByTestId(`profile-map-chart-${newest}-bars-bar-USA`)).toHaveAttribute('data-after', '55');
        } finally {
            await page.request.delete(`${API_BASE}/assets?asset_ids=${assetId}`);
        }
    });
});
