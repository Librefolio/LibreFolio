import type {Request} from '@playwright/test';

import {expect, test} from '../fixtures/playwright';

import {API_TIMEOUT, gotoDashboard, isSnapshotPost, openAiExportPanel, selectAiExportSelection, setupAiExportPage} from './helpers';

/**
 * 78 R1: «Market Regime and Risk Management» asks the user to accept the developer's notice before anything is requested.
 *
 * - «Accept» requests the snapshot; «Cancel» and Escape request nothing and leave the panel open;
 * - a new press of the button asks again, as nothing is remembered;
 * - an analysis without the flag, and a dataset, are requested at the press, as before;
 * - the notice fits a phone, a tablet and a desktop: both buttons reachable, nothing past the right edge.
 *
 * What follows an accepted press («Use Compact», «Copy anyway», «Copy the ready text») is pinned by the component test
 * (`AiExportMenu.acceptance.test.ts`): the E2E cannot make the real prompt large on demand.
 */
test.setTimeout(120_000);

// Earned parallel: each test opens its own panel and only reads the catalogue; the one snapshot it asks writes nothing.
test.describe.configure({mode: 'parallel'});

const MARKET_REGIME = 'portfolio.market_regime';

/** Every snapshot request the page makes from now on. */
function snapshotRequests(page: import('@playwright/test').Page): Request[] {
    const seen: Request[] = [];
    page.on('request', (request) => {
        if (isSnapshotPost(request)) seen.push(request);
    });
    return seen;
}

test.describe('AI Export acceptance notice', () => {
    test.beforeEach(async ({context, page}) => {
        await context.grantPermissions(['clipboard-read', 'clipboard-write']);
        await setupAiExportPage(page);
        await gotoDashboard(page);
    });

    test('«Accept» requests the snapshot of the press', async ({page}) => {
        const panel = await openAiExportPanel(page);
        await selectAiExportSelection(page, 'analysis', MARKET_REGIME);
        const requests = snapshotRequests(page);
        await page.getByTestId('ai-export-copy-button').click();
        const notice = page.getByTestId('ai-export-acceptance-modal');
        await expect(notice).toBeVisible({timeout: 3_000});
        expect(requests, 'nothing is requested while the notice is open').toHaveLength(0);

        const request = page.waitForRequest(isSnapshotPost, {timeout: API_TIMEOUT});
        await page.getByTestId('confirm-modal-confirm').click();
        const payload = (await request).postDataJSON() as Record<string, unknown>;
        expect(payload.selection).toMatchObject({kind: 'analysis', id: MARKET_REGIME});
        await expect(notice).toBeHidden({timeout: 3_000});
        await expect(panel.trigger).toBeVisible();
    });

    test('«Cancel» and Escape request nothing and leave the panel open; a new press asks again', async ({page}) => {
        const panel = await openAiExportPanel(page);
        await selectAiExportSelection(page, 'analysis', MARKET_REGIME);
        const requests = snapshotRequests(page);
        const notice = page.getByTestId('ai-export-acceptance-modal');

        await page.getByTestId('ai-export-copy-button').click();
        await expect(notice).toBeVisible({timeout: 3_000});
        await page.getByTestId('confirm-modal-cancel').click();
        await expect(notice).toBeHidden({timeout: 3_000});
        await expect(panel.menu).toBeVisible();

        await page.getByTestId('ai-export-copy-button').click();
        await expect(notice, 'a new press asks again').toBeVisible({timeout: 3_000});
        await page.keyboard.press('Escape');
        await expect(notice).toBeHidden({timeout: 3_000});
        await expect(panel.menu, 'Escape closes the notice, not the panel').toBeVisible();
        expect(requests).toHaveLength(0);
    });

    test('an analysis without the flag and a dataset are requested at the press', async ({page}) => {
        for (const [kind, id] of [
            ['analysis', 'portfolio.protection_strategies'],
            ['dataset', 'portfolio.overview_and_history'],
        ] as const) {
            const panel = await openAiExportPanel(page);
            await selectAiExportSelection(page, kind, id);
            const request = page.waitForRequest(isSnapshotPost, {timeout: API_TIMEOUT});
            await page.getByTestId('ai-export-copy-button').click();
            await request;
            await expect(page.getByTestId('ai-export-acceptance-modal')).toHaveCount(0);
            // Leave the panel closed for the next selection, whether it copied or waits for «Copy anyway»
            await page.keyboard.press('Escape');
            await expect(panel.menu).toBeHidden({timeout: 5_000});
        }
    });

    for (const width of [320, 768, 1280]) {
        test(`the notice fits at ${width} px`, async ({page}) => {
            await page.setViewportSize({width, height: width < 768 ? 740 : 900});
            await openAiExportPanel(page);
            await selectAiExportSelection(page, 'analysis', MARKET_REGIME);
            await page.getByTestId('ai-export-copy-button').click();
            await expect(page.getByTestId('ai-export-acceptance-modal')).toBeVisible({timeout: 3_000});
            for (const id of ['confirm-modal-confirm', 'confirm-modal-cancel', 'ai-export-acceptance-line3']) {
                const box = await page.getByTestId(id).boundingBox();
                expect(box, `${id} is drawn`).not.toBeNull();
                expect(box!.x, `${id} starts inside the viewport`).toBeGreaterThanOrEqual(0);
                expect(box!.x + box!.width, `${id} ends inside the viewport`).toBeLessThanOrEqual(width + 0.5);
            }
            await expect(page.getByTestId('confirm-modal-confirm')).toBeInViewport();
            await test.info().attach(`acceptance-notice-${width}`, {body: await page.screenshot(), contentType: 'image/png'});
        });
    }
});
