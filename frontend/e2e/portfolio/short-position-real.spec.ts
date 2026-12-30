/**
 * An asset sold short, on the pages of a portfolio (SH-5 of release 1.5): Dashboard and broker page, on real data.
 *
 * The component tests cover each piece with an answer handed to it. Here the engine answers, for the one portfolio of the
 * mock data that holds a short (`fixtures/shortPosition.ts`), and the four places that treat it apart are read on screen:
 *
 *   Positions    its row carries the SHORT badge, in the holdings and in the period's table; the owned rows carry none.
 *   Overview     it has no slice, so the line under the pie names it, and only it.
 *   Allocation   the same line under that tab's chart.
 *   Risk         what needs today's weights refuses, and the sentence names the asset.
 *
 * Read-only, as `TEST_SHORT`, whom no other spec uses: the ids come from the API by name and nothing is routed. The live
 * price poll is aborted, so no fresh quote redraws a page between two assertions.
 */
import {expect, test, type Locator, type Page} from '../fixtures/playwright';
import {waitForSettled} from '../fixtures/app-events';
import {login} from '../fixtures/auth-helpers';
import {daysAgoIso, todayIso} from '../fixtures/dates';
import {showRiskQuestion} from '../fixtures/riskQuestion';
import {SHORT_ASSET, shortPortfolio, type ShortPortfolio} from '../fixtures/shortPosition';
import {TEST_SHORT} from '../fixtures/test-users';

const PAGE_TIMEOUT = 30_000;
/** A risk wave is computed on the shared backend: under load it takes far longer than a page. */
const ENGINE_TIMEOUT = 90_000;

/** What the two pages call the same parts (`portfolioScopeProfile.ts`). */
interface PortfolioPage {
    name: string;
    path: (portfolio: ShortPortfolio) => string;
    root: string;
    overview: string;
    positions: string;
    allocation: string;
    risk: string;
}

const PAGES: readonly PortfolioPage[] = [
    {name: 'Dashboard', path: () => '/dashboard', root: 'dashboard-page', overview: 'dashboard-overview-tab', positions: 'dashboard-positions-tab', allocation: 'dashboard-allocation-tab', risk: 'dashboard-risk-tab'},
    {name: 'broker page', path: ({brokerId}) => `/brokers/${brokerId}`, root: 'broker-detail-page', overview: 'broker-overview-tab', positions: 'broker-holdings', allocation: 'broker-allocation-tab', risk: 'broker-risk-tab'},
];

/** Open a tab over the ninety days the seed writes: the short, its two neighbours and the deposit before them. */
async function openTab(page: Page, target: PortfolioPage, portfolio: ShortPortfolio, tab: 'panoramica' | 'posizioni' | 'allocazione' | 'rischio', content: string): Promise<Locator> {
    await page.goto(`${target.path(portfolio)}?${new URLSearchParams({tab, start: daysAgoIso(90), end: todayIso()}).toString()}`);
    await expect(page.getByTestId(target.root)).toBeVisible({timeout: PAGE_TIMEOUT});
    const scope = page.getByTestId(content);
    await expect(scope).toBeVisible({timeout: PAGE_TIMEOUT});
    return scope;
}

/** The line under a pie names the asset sold short, and no other. */
async function expectShortNamed(note: Locator, {shortId}: ShortPortfolio): Promise<void> {
    await expect(note, 'no line under the pie says what is sold short').toBeVisible({timeout: PAGE_TIMEOUT});
    await expect.poll(() => note.locator('[data-asset-id]').evaluateAll((names) => names.map((name) => Number(name.getAttribute('data-asset-id')))), 'the line names other assets').toEqual([shortId]);
}

for (const target of PAGES) {
    test.describe(`An asset sold short — ${target.name}`, () => {
        let portfolio: ShortPortfolio;

        test.beforeEach(async ({page}) => {
            await page.route('**/api/v1/assets/prices/current*', (route) => route.abort());
            await login(page, TEST_SHORT);
            portfolio = await shortPortfolio(page);
        });

        test('Positions: its row alone carries the SHORT badge, in both tables', async ({page}) => {
            test.setTimeout(120_000);
            const scope = await openTab(page, target, portfolio, 'posizioni', target.positions);
            const panel = scope.getByTestId('positions-panel');
            await waitForSettled(panel, PAGE_TIMEOUT);
            await panel.getByTestId('positions-toggle-table').click();
            // Each table names its rows its own way: `<asset>-<broker>` the holdings, `pos-<broker>-<asset>` the period.
            const {brokerId} = portfolio;
            for (const {view, table, rowId} of [
                {view: 'holdings', table: 'exposure-table', rowId: (assetId: number) => `${assetId}-${brokerId}`},
                {view: 'performance', table: 'contribution-table', rowId: (assetId: number) => `pos-${brokerId}-${assetId}`},
            ]) {
                await panel.getByTestId(`positions-toggle-${view}`).click();
                const row = (assetId: number) => panel.getByTestId(table).locator(`tbody tr[data-row-id="${rowId(assetId)}"]`);
                await expect(row(portfolio.shortId), `${view}: the short has no row`).toBeVisible({timeout: PAGE_TIMEOUT});
                await expect(row(portfolio.shortId).getByTestId('direction-badge'), `${view}: the short's row does not say so`).toHaveAttribute('data-direction', 'SHORT');
                for (const assetId of portfolio.longIds) {
                    await expect(row(assetId), `${view}: an owned asset has no row`).toBeVisible();
                    await expect(row(assetId).getByTestId('direction-badge'), `${view}: an owned asset is marked`).toHaveCount(0);
                }
            }
        });

        test('Overview and Allocation: the line under the pie names it', async ({page}) => {
            test.setTimeout(120_000);
            await test.step('the pie of the overview', async () => {
                const panel = (await openTab(page, target, portfolio, 'panoramica', target.overview)).getByTestId('allocation-panel');
                // The view and the dimension are remembered per user: said, not assumed.
                await panel.getByTestId('allocation-view-now').click({timeout: PAGE_TIMEOUT});
                await panel.getByTestId('allocation-tab-type').click();
                await expect(panel.getByTestId('allocation-now-chart')).toBeVisible({timeout: PAGE_TIMEOUT});
                await expectShortNamed(panel.getByTestId('allocation-shorts-note'), portfolio);
            });
            await test.step('the chart of the Allocation tab', async () => {
                const tab = await openTab(page, target, portfolio, 'allocazione', target.allocation);
                await waitForSettled(tab, PAGE_TIMEOUT);
                await expect(tab.getByTestId(`${target.allocation}-results-chart`)).toBeVisible();
                await expectShortNamed(tab.getByTestId(`${target.allocation}-results-shorts`), portfolio);
            });
        });

        test('Risk: the diversification question refuses, and names it', async ({page}) => {
            test.setTimeout(240_000);
            const scope = await openTab(page, target, portfolio, 'rischio', target.risk);
            const panel = scope.getByTestId('risk-levels-panel');
            await expect(panel).toHaveAttribute('data-catalog', 'ready', {timeout: ENGINE_TIMEOUT});
            await waitForSettled(panel, ENGINE_TIMEOUT);
            await expect(panel.getByTestId('risk-load-error'), 'the answers did not load').toHaveCount(0);
            await showRiskQuestion(panel, 'l2');
            const refusal = panel.getByTestId('risk-level-2').getByTestId('risk-level-2-error').and(page.locator('[data-code="short_position_open"]'));
            await expect(refusal, 'no sentence says why there is no answer').toBeVisible({timeout: PAGE_TIMEOUT});
            // The seed's own name, the same in every language: the sentence around it is a translation.
            await expect(refusal).toContainText(SHORT_ASSET);
        });
    });
}
