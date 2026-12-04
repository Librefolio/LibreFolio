/**
 * «Riallinea» and «Configura» of the «Profilo» tab (plan 68, E6c; 87 B4, D-19, D-20):
 * - on the Profile tab, the header shows «Riallinea» where the other tabs show «Sincronizza»: with enrichers it carries
 *   the last read, and a click opens its window (87 B7), which lists the asset's enrichers and reads nothing from them;
 *   its Start (RA-1) reads them again (`POST /assets/profile/refresh` with the asset's id), shows the «Arricchitori»
 *   section and never touches the prices; after the end, Start and the Timeout are gone. The tab has no «Aggiorna» of
 *   its own any more. A source the server says another round read (`from_cache`, `joined`) makes the event say
 *   `read_elsewhere`, and the row says «read» (87 B5b, B5c);
 * - E6c2 (PROF 19/11): with only enrichers this instance cannot use, «Riallinea» stays, its window shows them off, and
 *   Start says nothing was read (`read` 0 in the event), never «nothing changed»;
 * - an asset without enrichers: «Riallinea» is off with its reason (B-5), and the box «Nessun arricchitore configurato»:
 *   its «Configura» opens the asset window with the enrichers' window on top, for that opening only;
 * - «Ricarica» reads the profile again (B-8), not only the prices;
 * - 87 A5, B7: the Assets list's «Sync All» window calls the enrichers of every asset that has some, started by the
 *   window's one Start with the prices; 87 B5c: a row the server says another round read says «read» (`data-note`),
 *   never «nothing changed».
 *
 * The read cache and the reads in flight live in each server process, and the lane runs several: whether a read meets
 * an earlier one is never left to chance. The specs that need a read done elsewhere say so in the answer they receive
 * (`markReadElsewhere`), the request untouched.
 *
 * The lane serves only `mockenrich` (`./dev.py server --test`, E8a): no step reaches a real site. Each asset is the
 * test's own (a unique name and ISIN under the user-assigned «ZZ» prefix), created over the API and deleted by id. Read
 * through test ids, data attributes, events and the API, never through translated text.
 */
import {expect, test} from '../fixtures/playwright';
import {login} from '../fixtures/auth-helpers';
import {TEST_USER} from '../fixtures/test-users';
import {uniqueToken} from '../fixtures/unique';
import {eventSeq, waitForEvent} from '../fixtures/app-events';
import {API_BASE, goToAssetDetailPage, openEditAssetModal} from './assets-helpers';

type AssetRow = {asset_id: number; enrichers?: {state?: Record<string, {read_at?: string | null}>} | null};

/** The server's answer to `POST /assets/profile/refresh`, each source marked as read by another round (`from_cache`). */
async function markReadElsewhere(page: import('@playwright/test').Page): Promise<void> {
    await page.route(
        (url) => url.pathname === `${API_BASE}/assets/profile/refresh`,
        async (route) => {
            const response = await route.fetch();
            const body = (await response.json()) as {results: Array<{outcomes?: Array<Record<string, unknown>>}>};
            await route.fulfill({response, json: {results: body.results.map((result) => ({...result, outcomes: (result.outcomes ?? []).map((outcome) => ({...outcome, from_cache: true}))}))}});
        },
    );
}

async function createEtf(page: import('@playwright/test').Page, name: string, isin: string, enrichers?: Record<string, unknown>): Promise<number> {
    const created = await page.request.post(`${API_BASE}/assets`, {data: [{display_name: name, currency: 'EUR', asset_type: 'ETF', identifier_isin: isin, ...(enrichers ? {enrichers} : {})}]});
    expect(created.status(), `POST ${API_BASE}/assets: ${await created.text()}`).toBe(201);
    return ((await created.json()) as {results: Array<{asset_id: number}>}).results[0].asset_id;
}

test.describe('«Riallinea» and «Configura» on the Profilo tab (plan 68, E6c; 87 B4)', () => {
    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
    });

    test('«Riallinea» reads the enrichers of this asset again, says the last read, and leaves the prices alone', async ({page}) => {
        test.setTimeout(60_000);
        const isin = `ZZ${uniqueToken(9)}0`.toUpperCase();
        const assetId = await createEtf(page, `E2E profile refresh ${uniqueToken(8)}`, isin, {mockenrich: {identifier_type: 'ISIN', identifier: isin}});
        try {
            // The creation starts a read in the background: wait until the asset says it was read
            let readDay = '';
            await expect
                .poll(
                    async () => {
                        const read = await page.request.get(`${API_BASE}/assets?asset_ids=${assetId}`);
                        const row = ((await read.json()) as AssetRow[]).find((item) => item.asset_id === assetId);
                        readDay = String(row?.enrichers?.state?.mockenrich?.read_at ?? '').slice(0, 10);
                        return readDay;
                    },
                    {timeout: 15_000, message: 'the read in the background after the creation'},
                )
                .not.toBe('');

            await goToAssetDetailPage(page, String(assetId));
            await page.getByTestId('asset-detail-tab-profile').click();
            const tab = page.getByTestId('asset-profile-tab');
            await expect(tab).toHaveAttribute('data-status', 'ready', {timeout: 15_000});
            await expect(page.getByTestId('asset-profile-no-enrichers')).toHaveCount(0);
            await expect(page.getByTestId('asset-profile-refresh'), 'no «Aggiorna» in the tab any more').toHaveCount(0);
            await expect(page.getByTestId('asset-detail-sync-btn'), '«Riallinea» takes the place of «Sincronizza»').toHaveCount(0);
            const button = page.getByTestId('asset-detail-realign-btn');
            await expect(button).toHaveAttribute('data-last-read', readDay);
            await expect(button).toHaveAttribute('data-state', 'idle');

            const paths: string[] = [];
            page.on('request', (request) => paths.push(`${request.method()} ${new URL(request.url()).pathname}`));
            await markReadElsewhere(page);
            // RA-1: the click opens the window, which lists the asset's enrichers and waits for its Start
            await button.click();
            const realign = page.getByTestId('profile-realign-modal');
            await expect(realign).toBeVisible();
            const enricher = realign.getByTestId('profile-realign-enricher');
            await expect(enricher).toHaveCount(1);
            await expect(enricher).toHaveAttribute('data-code', 'mockenrich');
            await expect(enricher).toHaveAttribute('data-state', 'ready');
            const start = realign.getByTestId('profile-realign-start');
            await expect(start).toBeEnabled({timeout: 10_000});
            await expect(realign.getByTestId('profile-realign-timeout')).toHaveValue('20');
            const section = realign.getByTestId('asset-sync-profile');
            expect(paths, 'opening the window asks the enrichers nothing').not.toContain(`POST ${API_BASE}/assets/profile/refresh`);

            const since = await eventSeq(page);
            const [refresh] = await Promise.all([page.waitForRequest((request) => request.method() === 'POST' && new URL(request.url()).pathname === `${API_BASE}/assets/profile/refresh`), start.click()]);
            expect(refresh.postDataJSON(), 'the refresh asks for this asset only').toEqual([assetId]);
            const event = await waitForEvent(page, 'asset.profiles.refreshed', {since});
            // 87 B5b, B5c: a source read by another round, so this round counts nothing, and the row says «read»
            expect(event.detail as Record<string, unknown>, 'the answer says another round read it').toMatchObject({assets: 1, read: 1, read_elsewhere: 1});
            await expect(section).toHaveAttribute('data-run', 'done');
            await expect(section.getByTestId('asset-sync-profile-row')).toHaveAttribute('data-note', 'read');
            await expect(start, 'the run ended: nothing left to start').toHaveCount(0);
            await expect(realign.getByTestId('profile-realign-timeout')).toHaveCount(0);
            await page.getByTestId('profile-realign-close').click();
            await expect(realign).toBeHidden();
            await expect(button).toHaveAttribute('data-state', 'idle', {timeout: 10_000});
            await expect(tab).toHaveAttribute('data-busy', 'false', {timeout: 10_000});
            expect(
                paths.filter((path) => path.includes('/prices') || path.endsWith('/sync')),
                'no price call',
            ).toEqual([]);
        } finally {
            await page.request.delete(`${API_BASE}/assets?asset_ids=${assetId}`);
        }
    });

    test('without enrichers, «Configura» opens the asset window with the enrichers window on top, for that opening only', async ({page}) => {
        test.setTimeout(60_000);
        const assetId = await createEtf(page, `E2E profile configure ${uniqueToken(8)}`, `ZZ${uniqueToken(9)}0`.toUpperCase());
        try {
            await goToAssetDetailPage(page, String(assetId));
            await page.getByTestId('asset-detail-tab-profile').click();
            await expect(page.getByTestId('asset-profile-tab')).toHaveAttribute('data-status', 'ready', {timeout: 15_000});
            // «Riallinea» off, with its reason (B-5)
            await expect(page.getByTestId('asset-detail-realign-btn')).toHaveAttribute('data-disabled-reason', 'no-enrichers');

            await page.getByTestId('asset-profile-configure').click();
            await expect(page.getByTestId('asset-modal-form')).toBeVisible({timeout: 10_000});
            await expect(page.getByTestId('enrichers-modal')).toBeVisible({timeout: 10_000});

            // Closed without changes, then opened from the header: the asset window alone
            await page.getByTestId('enrichers-cancel').click();
            await expect(page.getByTestId('enrichers-modal')).toBeHidden();
            await page.getByTestId('asset-modal-cancel').click();
            await expect(page.getByTestId('asset-modal-form')).toBeHidden({timeout: 10_000});
            await openEditAssetModal(page);
            await expect(page.getByTestId('asset-modal-enrichers')).toBeVisible();
            await expect(page.getByTestId('enrichers-modal')).toHaveCount(0);
        } finally {
            await page.request.delete(`${API_BASE}/assets?asset_ids=${assetId}`);
        }
    });

    test('with only enrichers this instance cannot use, «Riallinea» says nothing was read (E6c2)', async ({page}) => {
        test.setTimeout(60_000);
        const isin = `ZZ${uniqueToken(9)}0`.toUpperCase();
        // An enricher code this instance does not have: the binding is kept (B2), the refresh skips it
        const assetId = await createEtf(page, `E2E profile refresh none ${uniqueToken(8)}`, isin, {notinstalled: {identifier_type: 'ISIN', identifier: isin}});
        try {
            await goToAssetDetailPage(page, String(assetId));
            await page.getByTestId('asset-detail-tab-profile').click();
            await expect(page.getByTestId('asset-profile-tab')).toHaveAttribute('data-status', 'ready', {timeout: 15_000});
            const button = page.getByTestId('asset-detail-realign-btn');
            await expect(button, 'the button stays: the asset has a binding').toHaveAttribute('data-state', 'idle');

            await button.click();
            const realign = page.getByTestId('profile-realign-modal');
            const enricher = realign.getByTestId('profile-realign-enricher');
            await expect(enricher).toHaveAttribute('data-code', 'notinstalled');
            await expect(enricher).toHaveAttribute('data-state', 'off', {timeout: 10_000});

            const since = await eventSeq(page);
            await realign.getByTestId('profile-realign-start').click();
            const event = await waitForEvent(page, 'asset.profiles.refreshed', {since});
            expect(event.detail as Record<string, unknown>).toMatchObject({assets: 1, read: 0, written: 0, failed: 0});
            const row = page.getByTestId('profile-realign-modal').getByTestId('asset-sync-profile-row');
            await expect(row).toHaveAttribute('data-asset-id', String(assetId));
            await expect(row).toHaveAttribute('data-note', 'none');
            await page.getByTestId('profile-realign-close').click();
            await expect(button).toHaveAttribute('data-state', 'idle', {timeout: 10_000});
        } finally {
            await page.request.delete(`${API_BASE}/assets?asset_ids=${assetId}`);
        }
    });

    test('«Ricarica» on the Profile tab reads the profile again, not only the prices (87 B4, B-8)', async ({page}) => {
        test.setTimeout(60_000);
        const assetId = await createEtf(page, `E2E profile reload ${uniqueToken(8)}`, `ZZ${uniqueToken(9)}0`.toUpperCase());
        try {
            await goToAssetDetailPage(page, String(assetId));
            await page.getByTestId('asset-detail-tab-profile').click();
            const tab = page.getByTestId('asset-profile-tab');
            await expect(tab).toHaveAttribute('data-status', 'ready', {timeout: 15_000});
            const asksProfile = (request: import('@playwright/test').Request) => request.method() === 'POST' && new URL(request.url()).pathname === `${API_BASE}/assets/profile/query` && JSON.stringify(request.postDataJSON() ?? []).includes(`"asset_id":${assetId}`);
            const [query] = await Promise.all([page.waitForRequest(asksProfile, {timeout: 10_000}), page.getByTestId('asset-detail-refresh-btn').click()]);
            expect(query, 'the profile asked again').toBeTruthy();
            await expect(tab).toHaveAttribute('data-busy', 'false', {timeout: 10_000});
            await expect(tab).toHaveAttribute('data-status', 'ready');
        } finally {
            await page.request.delete(`${API_BASE}/assets?asset_ids=${assetId}`);
        }
    });

    test('«Sync All» calls the enrichers of the assets that have some with the prices, from its one Start, and lists what came of it (87 A5, B7)', async ({page}) => {
        test.setTimeout(60_000);
        const isin = `ZZ${uniqueToken(9)}0`.toUpperCase();
        // No price provider: the profiles' list is not the prices'
        const assetId = await createEtf(page, `E2E profile bulk ${uniqueToken(8)}`, isin, {mockenrich: {identifier_type: 'ISIN', identifier: isin}});
        try {
            // The window's read of who has enrichers, cut to this test's asset: the others are their neighbours' to refresh
            await page.route(
                (url) => url.pathname === `${API_BASE}/assets` && url.searchParams.has('asset_ids'),
                async (route) => {
                    const response = await route.fetch();
                    const rows = (await response.json()) as AssetRow[];
                    await route.fulfill({response, json: rows.map((row) => (row.asset_id === assetId ? row : {...row, enrichers: null}))});
                },
            );
            // The same Start syncs the prices of the page: answered here, so no price provider is called
            const priceSyncs: unknown[] = [];
            await page.route(
                (url) => url.pathname === `${API_BASE}/assets/prices/sync`,
                async (route) => {
                    priceSyncs.push(route.request().postDataJSON());
                    await route.fulfill({json: {results: [], success_count: 0, errors: []}});
                },
            );
            await page.goto('/assets');
            await page.waitForSelector('[data-testid="assets-page"][data-busy="false"]', {timeout: 20_000});
            await markReadElsewhere(page);
            await page.getByTestId('assets-sync-all-button').click();
            const section = page.getByTestId('asset-sync-profile');
            await expect(section).toHaveAttribute('data-status', 'ready', {timeout: 10_000});
            await expect(section).toHaveAttribute('data-count', '1');

            const since = await eventSeq(page);
            await expect(page.getByTestId('asset-sync-profile-start'), 'no button of its own').toHaveCount(0);
            const priceTargets = Number(await page.getByTestId('sync-modal-count').getAttribute('data-item-count'));
            const [refresh] = await Promise.all([page.waitForRequest((request) => request.method() === 'POST' && new URL(request.url()).pathname === `${API_BASE}/assets/profile/refresh`), page.getByTestId('sync-modal-start').click()]);
            expect(refresh.postDataJSON()).toEqual([assetId]);
            const event = await waitForEvent(page, 'asset.profiles.refreshed', {since});
            expect(event.detail as Record<string, unknown>).toMatchObject({assets: 1, read: 1, failed: 0, read_elsewhere: 1});
            await expect(section).toHaveAttribute('data-run', 'done');
            const row = section.getByTestId('asset-sync-profile-row');
            await expect(row).toHaveAttribute('data-outcome', /^(written|unchanged)$/);
            // 87 B5c: read by another round, so «read», never «nothing changed» nor a count
            await expect(row).toHaveAttribute('data-read-elsewhere', 'true');
            await expect(row).toHaveAttribute('data-note', 'read');
            await expect.poll(() => priceSyncs.length > 0, {message: 'the same Start syncs the prices of the page, when it has some'}).toBe(priceTargets > 0);
        } finally {
            await page.request.delete(`${API_BASE}/assets?asset_ids=${assetId}`);
        }
    });
});
