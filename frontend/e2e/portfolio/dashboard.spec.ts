import {expect, test, type Locator, type Page} from '../fixtures/playwright';
import {schemas} from '../../src/lib/api/generated';
import {waitForSettled} from '../fixtures/app-events';
import {login} from '../fixtures/auth-helpers';
import {withoutGrowthOperations} from '../fixtures/growthOperations';
import {showChartTooltip} from '../fixtures/charts';
import {optionsClosed} from '../fixtures/probe';
import {focusHeaderControlByKeyboard} from '../fixtures/headerKeyboardFocus';
import {daysAgoIso, todayIso} from '../fixtures/dates';
import {TEST_DEMO, TEST_USER} from '../fixtures/test-users';

/**
 * Dashboard charts & view matrix.
 *
 * The dashboard aggregates GLOBAL data (holdings, period P&L, allocation) that
 * every other spec is free to mutate in parallel, so nothing here asserts a
 * count or a position — only *which component* a given toggle combination
 * mounts, and that its ECharts canvas actually finished drawing.
 *
 * Why this file exists: `PositionsPanel` hides two of its four sub-views behind
 * `visualMode === 'map'`, and no prior spec ever clicked `positions-toggle-map`.
 * `PerformanceChart` and `ExposureTreemap` were therefore never mounted by any
 * test (0% coverage). Walking the full 2×2 matrix is what brings them to life.
 *
 * The matrix (semantic × visual):
 *   holdings   × table → ExposureTable        (data-testid="exposure-table")
 *   holdings   × map   → ExposureTreemap      (data-testid="exposure-treemap")
 *   performance× table → ContributionTable    (data-testid="contribution-table")
 *   performance× map   → PerformanceChart     (data-testid="performance-chart")
 *
 * Two branches swallow the map views before the chart mounts — `showHoldingsEmpty`
 * / `showPerformanceEmpty` (panel level) and the chart's own empty state. We never
 * assert on the translated "no data" text; instead we wait for `data-chart-ready`
 * on the canvas, which only appears once ECharts has really drawn real data. A
 * period with no P&L would render a message and no `[data-chart-ready]` ever, so
 * the wait fails loudly instead of the test passing on an empty state.
 *
 * onAnalyze is intentionally NOT covered here: both charts forward it through an
 * ECharts *canvas* context-menu (right-click a tile/bar), and a canvas is not a
 * navigable DOM — there is no honest, stable way to hit a specific slice by
 * coordinates. Per the testing rules, we say so rather than click coordinates.
 *
 * Earned parallel: every block below owns nothing but its own browser context
 * (localStorage prefs, an intercepted response) and waits on published state
 * (`data-busy`, `data-chart-ready`), so it shares the one backend with its
 * neighbours instead of queueing behind them.
 */
test.describe.configure({mode: 'parallel'});

/** Open the Positions tab and wait for the panel to finish its load wave. */
async function openPositionsTab(page: Page): Promise<void> {
    await page.goto('/dashboard?tab=posizioni');
    await expect(page.getByTestId('dashboard-page')).toBeVisible({timeout: 15_000});
    await expect(page.getByTestId('positions-panel')).toBeVisible({timeout: 15_000});
    // The report runs FIFO at runtime, so under a loaded backend it is far slower
    // than a default assertion timeout — wait on the panel's own busy flag, not a
    // bigger number. (broker-icons.spec.ts leans on the same 30s budget.)
    await expect(page.getByTestId('positions-panel')).toHaveAttribute('data-busy', 'false', {timeout: 30_000});
}

/** The renders counter a chart container publishes; monotonic, 0 before first draw. */
async function chartRenders(chart: Locator): Promise<number> {
    return Number((await chart.getAttribute('data-chart-renders')) ?? '0');
}

test.describe('Dashboard charts and view matrix', () => {
    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
    });

    test('Holdings view mounts ExposureTable (table) and ExposureTreemap (map)', async ({page}) => {
        await openPositionsTab(page);

        // Holdings is the default semantic, but assert it explicitly so the test
        // does not depend on a pref another run left in this context.
        await page.getByTestId('positions-toggle-holdings').click();

        // holdings × table
        await page.getByTestId('positions-toggle-table').click();
        await expect(page.getByTestId('exposure-table')).toBeVisible({timeout: 15_000});

        // holdings × map → ExposureTreemap. The treemap container *is* the chart
        // canvas, so data-chart-ready lands on the same element.
        await page.getByTestId('positions-toggle-map').click();
        const treemap = page.getByTestId('exposure-treemap');
        await expect(treemap).toBeVisible({timeout: 15_000});
        await expect(treemap).toHaveAttribute('data-chart-ready', 'true', {timeout: 15_000});
    });

    test('Performance view mounts ContributionTable (table) and PerformanceChart (map)', async ({page}) => {
        await openPositionsTab(page);

        // Switching to Performance lazy-loads the contribution report; the panel
        // republishes data-busy for that wave, so wait it out rather than guess.
        await page.getByTestId('positions-toggle-performance').click();
        await expect(page.getByTestId('positions-panel')).toHaveAttribute('data-busy', 'false', {timeout: 30_000});

        // performance × table
        await page.getByTestId('positions-toggle-table').click();
        await expect(page.getByTestId('contribution-table')).toBeVisible({timeout: 15_000});

        // performance × map → PerformanceChart. The testid is the wrapper; its
        // canvas descendant carries data-chart-ready. If the period had no P&L the
        // component would render a message and no [data-chart-ready] would exist,
        // so this assertion fails loudly instead of green-on-empty.
        await page.getByTestId('positions-toggle-map').click();
        const chart = page.getByTestId('performance-chart');
        await expect(chart).toBeVisible({timeout: 15_000});
        await expect(chart.locator('[data-chart-ready]')).toHaveAttribute('data-chart-ready', 'true', {timeout: 15_000});
    });

    test('Visual and semantic toggles persist across a reload', async ({page}) => {
        await openPositionsTab(page);

        // Drive both toggles away from their defaults: holdings/table → holdings/map → performance/map.
        await page.getByTestId('positions-toggle-map').click();
        await expect(page.getByTestId('exposure-treemap')).toBeVisible({timeout: 15_000});

        await page.getByTestId('positions-toggle-performance').click();
        await expect(page.getByTestId('positions-panel')).toHaveAttribute('data-busy', 'false', {timeout: 30_000});
        await expect(page.getByTestId('performance-chart')).toBeVisible({timeout: 15_000});

        // The panel persists visualMode + semanticMode in user-scoped localStorage
        // (getUserStorageKey). A full reload re-reads them at component init, so the
        // performance/map view must come back — which uniquely proves BOTH keys
        // survived (performance ⟺ semantic, map ⟺ visual).
        await page.reload();
        await expect(page.getByTestId('dashboard-page')).toBeVisible({timeout: 15_000});
        await expect(page.getByTestId('positions-panel')).toHaveAttribute('data-busy', 'false', {timeout: 30_000});

        const chart = page.getByTestId('performance-chart');
        await expect(chart).toBeVisible({timeout: 15_000});
        await expect(chart.locator('[data-chart-ready]')).toHaveAttribute('data-chart-ready', 'true', {timeout: 15_000});
    });

    for (const width of [768, 1440]) {
        test(`The rows of the three KPI cards start on one line, at ${width} px`, async ({page}) => {
            await page.setViewportSize({width, height: 900});
            await page.goto('/dashboard');
            await expect(page.getByTestId('dashboard-page')).toHaveAttribute('data-busy', 'false', {timeout: 30_000});
            await expect(page.getByTestId('kpi-pnl-delta-day'), 'premise: both cards show a line under their figure').toBeVisible({timeout: 15_000});
            await expect(page.getByTestId('kpi-total-pnl-delta')).toBeVisible();

            const top = async (card: string) => (await page.getByTestId(card).getByTestId('kpi-rows').boundingBox())!.y;
            const tops = {pnl: await top('kpi-period-pnl'), returns: await top('kpi-returns'), netWorth: await top('kpi-net-worth')};
            expect(Math.max(...Object.values(tops)) - Math.min(...Object.values(tops)), JSON.stringify(tops)).toBeLessThanOrEqual(1);
        });
    }

    test('Allocation panel toggles now/history and cycles the dimension tabs', async ({page}) => {
        await page.goto('/dashboard'); // default "panoramica" (overview) tab
        await expect(page.getByTestId('dashboard-page')).toBeVisible({timeout: 15_000});
        await expect(page.getByTestId('dashboard-page')).toHaveAttribute('data-busy', 'false', {timeout: 30_000});

        await expect(page.getByTestId('allocation-panel')).toBeVisible({timeout: 15_000});

        // The AllocationHistoryChart is always mounted but hidden in the "now" view;
        // that hidden/visible flip is exactly the now-vs-history contract. The view
        // persists per user now (S4), so "now" is selected, not assumed: a default
        // is a fact about an empty storage, not about this context.
        const history = page.getByTestId('allocation-history-chart');
        const now = page.getByTestId('allocation-view-now');
        await now.click();
        await expect(now).toHaveAttribute('aria-pressed', 'true');
        await expect(history).toBeHidden();

        await page.getByTestId('allocation-view-history').click();
        await expect(history).toBeVisible({timeout: 15_000});
        await expect(history).toHaveAttribute('data-chart-ready', 'true', {timeout: 15_000});

        // Each dimension re-derives its series from the already-loaded report and
        // redraws; data-chart-renders is monotonic, so a delta proves a fresh pass
        // (a stale "ready === true" cannot let the assertion through early).
        for (const dim of ['sector', 'geo', 'type'] as const) {
            const before = await chartRenders(history);
            await page.getByTestId(`allocation-tab-${dim}`).click();
            await expect.poll(() => chartRenders(history), {timeout: 15_000}).toBeGreaterThan(before);
            await expect(history).toBeVisible();
        }
    });

    test('Allocation panel remembers its view and dimension across a reload', async ({page}) => {
        // S4: the view (now/history) and the dimension (type/sector/geo) are the
        // user's choice and persist in user-scoped storage, written on click. Both
        // are driven AWAY from their defaults (now, type) first — a default that
        // "came back" after a reload proves nothing about persistence.
        await page.goto('/dashboard');
        await expect(page.getByTestId('dashboard-page')).toHaveAttribute('data-busy', 'false', {timeout: 30_000});
        await expect(page.getByTestId('allocation-panel')).toBeVisible({timeout: 15_000});

        const history = page.getByTestId('allocation-history-chart');
        await page.getByTestId('allocation-view-history').click();
        await expect(page.getByTestId('allocation-view-history')).toHaveAttribute('aria-pressed', 'true');
        await expect(history).toHaveAttribute('data-chart-ready', 'true', {timeout: 15_000});
        await page.getByTestId('allocation-tab-sector').click();
        await expect(page.getByTestId('allocation-tab-sector')).toHaveAttribute('aria-pressed', 'true');

        await page.reload();
        await expect(page.getByTestId('dashboard-page')).toHaveAttribute('data-busy', 'false', {timeout: 30_000});
        await expect(page.getByTestId('allocation-panel')).toBeVisible({timeout: 15_000});
        await expect(page.getByTestId('allocation-view-history'), 'the history view came back').toHaveAttribute('aria-pressed', 'true');
        await expect(page.getByTestId('allocation-tab-sector'), 'and so did the sector dimension').toHaveAttribute('aria-pressed', 'true');
        // …and the view is not only highlighted but mounted: the history chart drew.
        await expect(history).toBeVisible({timeout: 15_000});
        await expect(history).toHaveAttribute('data-chart-ready', 'true', {timeout: 15_000});
    });

    test('Allocation by type: each family in a colour of its own, the same in the pie and in the history (GR1)', async ({page}) => {
        // GR1 of the designer's round 2 (D-T17): a category keeps one colour, by key and never by rank, so a
        // family is the same colour in the pie («now») and in the history, whatever its rank in either. ECharts
        // draws to a canvas, so a colour has no DOM to assert on: both charts expose their instance as
        // `__lfChart` (same hook as PriceChartFull), and the option they were handed is the only place to read
        // it. No colour is written here: the page draws in whichever theme it is in — read off <html> with each
        // option — and the pie is compared with the history drawn under the same theme. Which colour a key has
        // is pinned by the theme's unit tests (chartCategories), what a chart hands ECharts by its component tests.
        await page.goto('/dashboard');
        await expect(page.getByTestId('dashboard-page')).toBeVisible({timeout: 15_000});
        await expect(page.getByTestId('dashboard-page')).toHaveAttribute('data-busy', 'false', {timeout: 30_000});

        const panel = page.getByTestId('allocation-panel');
        await expect(panel).toBeVisible({timeout: 15_000});
        // The view and the dimension persist per user (S4): select both, never assume a default.
        const nowView = page.getByTestId('allocation-view-now');
        await nowView.click();
        await expect(nowView).toHaveAttribute('aria-pressed', 'true');
        const typeTab = page.getByTestId('allocation-tab-type');
        await typeTab.click();
        await expect(typeTab).toHaveAttribute('aria-pressed', 'true');

        type Arc = {series: string; rawName: string; primaryKey: string; ringRole: string | null; filler: boolean; color: string | null};
        // The pie by type: the instance under the panel whose every arc names the family it belongs to — a
        // sector pie names none, and the history chart draws lines.
        const readPie = async (): Promise<{dark: boolean; arcs: Arc[]} | null> =>
            panel.evaluate((root) => {
                for (const node of Array.from(root.querySelectorAll('*'))) {
                    // eslint-disable-next-line @typescript-eslint/no-explicit-any
                    const chart = (node as any).__lfChart;
                    if (!chart || chart.isDisposed?.()) continue;
                    // eslint-disable-next-line @typescript-eslint/no-explicit-any
                    const series = ((chart.getOption().series as any[]) ?? []).filter((entry) => entry?.type === 'pie');
                    // eslint-disable-next-line @typescript-eslint/no-explicit-any
                    const data = series.flatMap((entry) => ((entry.data as any[]) ?? []).map((datum) => ({entry, datum})));
                    if (data.length === 0 || data.some(({datum}) => typeof datum?.primaryKey !== 'string')) continue;
                    return {
                        dark: document.documentElement.classList.contains('dark'),
                        arcs: data.map(({entry, datum}) => ({
                            series: String(entry.id ?? 'pie'),
                            rawName: String(datum.rawName ?? ''),
                            primaryKey: String(datum.primaryKey),
                            ringRole: datum.ringRole ?? null,
                            filler: datum.filler === true || datum.ringRole === 'filler',
                            color: typeof datum.itemStyle?.color === 'string' ? datum.itemStyle.color : null,
                        })),
                    };
                }
                return null;
            });

        // Poll rather than sleep: the pie mounts when the tab flips, so the first read can land before it draws.
        await expect.poll(async () => (await readPie())?.arcs.length ?? 0, {timeout: 15_000}).toBeGreaterThan(0);
        const pie = (await readPie())!;
        const theme = pie.dark ? 'dark' : 'light';
        // A filler is the outer ring's invisible spacer, transparent by design: every other arc is seen.
        const shown = pie.arcs.filter((arc) => !arc.filler);

        // Every arc a reader sees wears a #rrggbb of its own: none is left to a palette handed out by index.
        expect(
            shown.filter((arc) => !/^#[0-9a-f]{6}$/i.test(arc.color ?? '')).map((arc) => `${arc.series} ${arc.rawName}: ${arc.color}`),
            `arcs without a colour of their own (${theme} theme)`,
        ).toEqual([]);

        // A family's arcs are contiguous on every ring: first-seen indices that never go back. An interleaving
        // like [A, A, B, C, B] breaks the order, and is caught.
        for (const series of [...new Set(pie.arcs.map((arc) => arc.series))]) {
            const keys = pie.arcs.filter((arc) => arc.series === series).map((arc) => arc.primaryKey);
            const firstSeen = keys.map((key) => keys.indexOf(key));
            expect(firstSeen, `series ${series}: a family split around another: ${keys.join(', ')}`).toEqual([...firstSeen].sort((a, b) => a - b));
        }

        // The colour of each family: its base arc when the pie draws two rings, else its own slice — the arc whose
        // type is the family itself. On the outer ring, the family's generic member wears it too.
        const rings = pie.arcs.some((arc) => arc.ringRole === 'base');
        const familyColour = new Map<string, string>();
        for (const arc of shown.filter((candidate) => (rings ? candidate.ringRole === 'base' : candidate.rawName.toUpperCase() === candidate.primaryKey))) {
            expect(familyColour.has(arc.primaryKey), `two arcs stand for the family ${arc.primaryKey}`).toBe(false);
            familyColour.set(arc.primaryKey, (arc.color ?? '').toLowerCase());
        }
        const families = [...new Set(shown.map((arc) => arc.primaryKey))];
        expect(
            families.filter((family) => !familyColour.has(family)),
            'families with no arc of their own',
        ).toEqual([]);
        expect(
            shown.filter((arc) => arc.ringRole === 'member' && arc.rawName.toUpperCase() === arc.primaryKey && (arc.color ?? '').toLowerCase() !== familyColour.get(arc.primaryKey)).map((arc) => arc.rawName),
            'a generic member not in its family colour',
        ).toEqual([]);

        // Distinct families, distinct colours.
        const listing = [...familyColour].map(([family, colour]) => `${family} ${colour}`).join(', ');
        expect(new Set(familyColour.values()).size, `families sharing a colour (${theme} theme): ${listing}`).toBe(familyColour.size);

        // The history of the same dimension: one series per family (D375), keyed by the family.
        const history = page.getByTestId('allocation-history-chart');
        const historyView = page.getByTestId('allocation-view-history');
        await historyView.click();
        await expect(historyView).toHaveAttribute('aria-pressed', 'true');
        await expect(history).toBeVisible({timeout: 15_000});
        await expect(history).toHaveAttribute('data-chart-ready', 'true', {timeout: 15_000});

        const readHistory = async (): Promise<{dark: boolean; series: {id: string; color: string | null}[]} | null> =>
            history.evaluate((node) => {
                // eslint-disable-next-line @typescript-eslint/no-explicit-any
                const chart = (node as any).__lfChart;
                if (!chart || chart.isDisposed?.()) return null;
                // eslint-disable-next-line @typescript-eslint/no-explicit-any
                const series = (chart.getOption().series as any[]) ?? [];
                return {
                    dark: document.documentElement.classList.contains('dark'),
                    series: series.map((entry) => {
                        const color = entry?.itemStyle?.color ?? entry?.lineStyle?.color;
                        return {id: String(entry?.id ?? ''), color: typeof color === 'string' ? color : null};
                    }),
                };
            });
        await expect.poll(async () => (await readHistory())?.series.length ?? 0, {timeout: 15_000}).toBeGreaterThan(0);
        const drawnHistory = (await readHistory())!;
        // Precondition: both charts were drawn under one theme, or their colours could not be compared.
        expect(drawnHistory.dark, 'the theme changed between the pie and the history').toBe(pie.dark);

        // Every family present in both charts, in one colour in both.
        const inBoth = families.filter((family) => drawnHistory.series.some((entry) => entry.id === family));
        expect(inBoth.length, `no family of the pie (${families.join(', ')}) is drawn in the history (${drawnHistory.series.map((entry) => entry.id).join(', ')})`).toBeGreaterThan(0);
        const twoColours = inBoth.flatMap((family) => {
            const historyColour = (drawnHistory.series.find((entry) => entry.id === family)?.color ?? '').toLowerCase();
            return historyColour === familyColour.get(family) ? [] : [`${family}: pie ${familyColour.get(family)}, history ${historyColour || 'none'}`];
        });
        expect(twoColours, `families drawn in two colours (${theme} theme)`).toEqual([]);
    });

    test('Positions panel publishes its loading state through data-busy', async ({page}) => {
        // Hold the FIRST portfolio report so the busy state is observable, then
        // release it. Synchronisation is on data-busy, never on the clock: the gate
        // is a promise the test resolves the instant it has seen "true". Only the
        // first request is held — any later report call (e.g. a re-fetch) passes
        // straight through so it cannot deadlock the page.
        //
        // `login()` lands on /dashboard and returns once the app is up, not once that
        // landing page has fetched its report: a POST /portfolio/report it starts after
        // the route below exists would become "the first" request, be held, and then be
        // abandoned by the goto() to the page under test — whose own request would pass
        // through and the panel would never be busy. Leaving for about:blank first
        // (nothing there fetches) means every report request the route sees is one of
        // the page under test.
        await page.goto('about:blank');
        let release: () => void = () => {};
        const held = new Promise<void>((resolve) => (release = resolve));
        let firstHeld = false;
        await page.route(/\/api\/v1\/portfolio\/report(\?.*)?$/, async (route) => {
            if (!firstHeld) {
                firstHeld = true;
                await held;
            }
            await route.continue();
        });

        await page.goto('/dashboard?tab=posizioni');
        const panel = page.getByTestId('positions-panel');
        await expect(panel).toBeVisible({timeout: 15_000});
        await expect(panel).toHaveAttribute('data-busy', 'true', {timeout: 15_000});

        release();

        await expect(panel).toHaveAttribute('data-busy', 'false', {timeout: 30_000});
        await expect(page.getByTestId('exposure-table')).toBeVisible({timeout: 15_000});
    });

    test('Dashboard, Positions: the lot detail opens below the positions, the chart stays, and its ✕ or the browser’s back closes it (FB-12b)', async ({page}) => {
        test.setTimeout(90_000);
        await openPositionsTab(page);

        // Holdings × table, whatever preference this context holds (both controls are setters, not toggles).
        await page.getByTestId('positions-toggle-holdings').click();
        await page.getByTestId('positions-toggle-table').click();
        const positions = page.getByTestId('positions-panel');
        const lots = page.getByTestId('lots-analysis-panel');
        const table = page.getByTestId('exposure-table');
        await expect(table).toBeVisible({timeout: 15_000});

        // A position to open, read from the table: the id is `{assetId}-{brokerId}`, the table of a shared
        // dashboard changes under any test, so nothing here counts rows or names one.
        await expect.poll(() => table.locator('tbody tr[data-row-id]').count(), {message: 'the holdings table lists no position: check populate_mock_data.py', timeout: 15_000}).toBeGreaterThan(0);
        const rowIds = await table.locator('tbody tr[data-row-id]').evaluateAll((rows) => rows.map((row) => row.getAttribute('data-row-id') ?? ''));
        const rowId = rowIds.find((id) => /^\d+-\d+$/.test(id));
        if (!rowId) throw new Error(`No holdings row with an {assetId}-{brokerId} id (rows: ${rowIds.join(', ')})`);
        const assetId = Number(rowId.split('-')[0]);
        const row = table.locator(`tbody tr[data-row-id="${rowId}"]`);
        const assetInUrl = new RegExp(`[?&]asset=${assetId}(?:&|$)`);

        /** The lot detail of the position, the way a user opens it: right click on its row, then the menu action. */
        const openDetail = async () => {
            await row.click({button: 'right'});
            await page.getByTestId('context-menu-action-analyze-lots').click();
            await expectDetail();
        };
        /** The lot detail is open below the positions: the positions panel and its chart stay, the lots panel and the asset in the URL are there. */
        const expectDetail = async () => {
            await expect(lots).toBeVisible({timeout: 15_000});
            await expect(positions, 'the lot detail opens below: the positions panel stays on the page').toBeVisible();
            await expect(positions.getByTestId('positions-return-chart'), 'and so does the chart of the positions').toBeVisible();
            await expect(page).toHaveURL(assetInUrl);
        };
        /** Closed: no lots panel, no asset in the URL; the positions were there all the time. */
        const expectClosed = async () => {
            await expect(lots).toBeHidden({timeout: 15_000});
            await expect(positions).toBeVisible();
            await expect(page).not.toHaveURL(/[?&]asset=/);
        };

        // The detail opens under the positions; the panel's ✕ closes it.
        await openDetail();
        await page.getByTestId('lots-analysis-panel-close').click();
        await expectClosed();

        // The detail is a step of the history: the browser's Back closes it, Forward opens it again.
        await expect(positions).toHaveAttribute('data-busy', 'false', {timeout: 30_000});
        await openDetail();
        await page.goBack();
        await expectClosed();
        await page.goForward();
        await expectDetail();
    });

    test('Dashboard, Positions: opening the lot detail scrolls to the start of its section, on the same page (FB-12b)', async ({page}) => {
        test.setTimeout(90_000);
        await openPositionsTab(page);
        await page.getByTestId('positions-toggle-holdings').click();
        await page.getByTestId('positions-toggle-table').click();
        const table = page.getByTestId('exposure-table');
        const lots = page.getByTestId('lots-analysis-panel');
        await expect.poll(() => table.locator('tbody tr[data-row-id]').count(), {message: 'the holdings table lists no position: check populate_mock_data.py', timeout: 15_000}).toBeGreaterThan(0);
        const rowIds = await table.locator('tbody tr[data-row-id]').evaluateAll((rows) => rows.map((row) => row.getAttribute('data-row-id') ?? ''));
        const rowId = rowIds.find((id) => /^\d+-\d+$/.test(id));
        if (!rowId) throw new Error(`No holdings row with an {assetId}-{brokerId} id (rows: ${rowIds.join(', ')})`);
        const pathBefore = new URL(page.url()).pathname;

        await table.locator(`tbody tr[data-row-id="${rowId}"]`).click({button: 'right'});
        await page.getByTestId('context-menu-action-analyze-lots').click();
        await expect(lots).toBeVisible({timeout: 15_000});

        // No second page: same route, the positions stay; the section is below, and the view moves to its start.
        expect(new URL(page.url()).pathname, 'the lot detail is a section of the page, not another page').toBe(pathBefore);
        await expect(page.getByTestId('positions-panel')).toBeVisible();
        await expect.poll(() => lots.evaluate((el) => Math.round(el.getBoundingClientRect().top)), {message: 'the view scrolls to the start of the lot detail', timeout: 10_000}).toBeLessThanOrEqual(120);
        expect(await lots.evaluate((el) => el.getBoundingClientRect().top), 'the start of the section is not scrolled past').toBeGreaterThanOrEqual(-2);
    });

    test('Dashboard, Positions: the chart sits beside the allocation by asset, with Abs / % on the chart, under Portfolio and under Period (FB-12)', async ({page}) => {
        test.setTimeout(90_000);
        await openPositionsTab(page);

        for (const mode of ['holdings', 'performance'] as const) {
            await page.getByTestId(`positions-toggle-${mode}`).click();
            await page.getByTestId('positions-toggle-table').click();
            const section = page.getByTestId('positions-chart-section');
            await expect(section, `${mode}: the chart section is under the table`).toBeVisible({timeout: 30_000});
            await expect(section.getByTestId('positions-return-chart')).toBeVisible();
            // Abs / % are on the plot, not in the title row.
            await expect(section.getByTestId('positions-chart-plot').getByTestId('positions-chart-view-absolute')).toBeVisible();
            // The allocation beside it is the one by asset only: pie and history, no dimension tabs.
            const allocation = section.getByTestId('allocation-panel');
            await expect(allocation).toBeVisible();
            await expect(allocation.getByTestId('allocation-view-now')).toBeVisible();
            await expect(allocation.getByTestId('allocation-view-history')).toBeVisible();
            await expect(allocation.getByTestId('allocation-tab-type')).toHaveCount(0);
        }
    });
});

/**
 * F1 guard — the AI export trigger at mobile width.
 *
 * Beta feedback: the dashboard's AiExportMenu disappeared at mobile viewport,
 * then recovered, with the cause never isolated. That is exactly the failure
 * shape a regression guard exists for: the mechanism is unknown, so the
 * assertion is on the OUTCOME — the trigger is on screen at phone width.
 *
 * `setViewportSize` is called inside the test (rather than relying on the
 * `mobile` project) so the guard is deterministic on every project it runs
 * under. The button may be *disabled* while the catalog probe is in flight —
 * disabled is a state, absent/invisible is the regression.
 */
test.describe('Dashboard toolbar — AI export at mobile viewport (F1 guard)', () => {
    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
    });

    test('the AI export trigger stays visible at phone width', async ({page}) => {
        await page.setViewportSize({width: 375, height: 800});
        await page.goto('/dashboard');
        await expect(page.getByTestId('dashboard-page')).toBeVisible({timeout: 15_000});

        await expect(page.getByTestId('ai-export-button')).toBeVisible({timeout: 15_000});
    });
});

/**
 * GrowthChart — P&L mode (phase I70).
 *
 * The rule that shapes every assertion below, measured before a line was written:
 * **with the P&L feature completely broken, in all three submodes, the canvas
 * still exists and is still 641×360.** `expect(canvas).toBeVisible()` passes
 * against the broken build — the broken and the healthy world produce the same
 * DOM. So nothing here asserts presence of the chart. Every case asserts one of:
 *
 *   1. the network the action causes — the `/portfolio/report` body and its
 *      response, read through `recordReports()`;
 *   2. a count of something data-derived — candle points, tooltip value rows,
 *      the resolution the bucket counts resolve to;
 *   3. `aria-pressed`, and only on the controls where the attribute *is* the
 *      mutual-exclusion contract: the submode toggle and the candle-width ladder.
 *
 * The bucket width deserves a word, because two different controls publish it
 * and each lives where the width is decided. In Value, % and the P&L line the
 * density cascade decides FOR the user, and `ResolutionBadge` renders only when
 * that decision is NOT daily — a pure function of (visible day count, plot
 * width, grammar), so its absence is a live read of "this window is drawn one
 * point per day", i.e. real data, not decoration. In Candles and Income the user
 * decides: the candle-width ladder (`growth-candle-width-*`) offers only the
 * rungs the geometry can draw, marks the one in force with `aria-pressed`, and
 * the badge is not mounted under it. The ladder is how the candle grammar (case:
 * candles coarser than the line at the very same window) is observed. There is
 * no zoom-window selector any more: the period is the dashboard's date-range
 * picker, and a rung changes how many days one body covers, never which days
 * are shown.
 *
 * What is deliberately NOT asserted: the literal length of ECharts' `series`
 * array — the P&L line alone is drawn as two sign halves, a dashed reference
 * and one line per broker, which is construction, not contract. The chart does
 * publish its ECharts instance as `__lfChart` on the container (the same hook
 * as PriceChartFull), so where a count has to be read off the canvas itself —
 * how many points a line kept, how many bodies the candles drew, what an axis
 * label prints — it is read through `getOption()`. Where a count is about the
 * data (per-broker overlay, income bars), these tests assert the data that
 * feeds it and the rows the chart's own tooltip formatter renders from it.
 *
 * Earned parallel: these tests write nothing. They read the shared report,
 * derive their expectations from the response they were served, and hold state
 * only in their own browser context — so they run under the file's existing
 * `mode: 'parallel'` declaration rather than adding an exception to it.
 */

type PnlSubmode = 'line' | 'candles' | 'income';

const PNL_SUBMODES: readonly PnlSubmode[] = ['line', 'candles', 'income'];

/**
 * `EUR 1,234.56` / `EUR -12.30` — an unsigned tooltip amount (the OHLC rows). The
 * minus is the browser locale's own (D23): ASCII in English, U+2212 in Swedish.
 */
const PLAIN_AMOUNT = /^[A-Z]{3}\s[-\u2212]?[\d.,]+$/;
/**
 * `EUR +359.04` / `EUR -12.00` / `EUR 0.00` — a P&L or income tooltip amount.
 * One form for every signed row (D23b): the sign after the currency, the minus
 * the locale's own, ASCII or U+2212 (D23). The sign is optional because a zero
 * carries none, by design: a green zero read as a gain. A signed-only pattern
 * therefore stops counting a row on the day its value happens to be zero, which
 * is a calendar, not a contract.
 */
const PNL_AMOUNT = /^[A-Z]{3}\s[+\-\u2212]?[\d.,]+$/;
/** A P&L line tooltip value: an amount as above, or `—` for a broker with no value that day. */
const PNL_LINE_VALUE = /^(?:[A-Z]{3}\s[+\-\u2212]?[\d.,]+|—)$/;
/**
 * The year every tooltip header carries, in every interface language and at every bucket width: the day, the week, the
 * month and the ladder span all write it, ISO before plan 52 C2 and in the interface locale after. The day and the
 * month around it follow the browser region (en-US or en-GB), so they are no anchor. Nothing else in the `growth-chart`
 * card carries four digits in a row: the card's own texts are labels, its axes are drawn on the canvas, and amounts are
 * grouped by three.
 */
const TOOLTIP_YEAR = /\b\d{4}\b/;
/** GrowthChart's `LADDER_MIN_BODY_PX`: the narrowest candle body the ladder offers. */
const LADDER_MIN_BODY_PX = 2.5;

/** One `/portfolio/report` exchange: what was asked for, and what came back. */
interface ReportCall {
    body: Record<string, unknown> & {broker_ids?: number[]};
    json: Record<string, any> | null;
}

/**
 * Record every portfolio report this page issues, request body *and* response.
 *
 * Install it before navigating. The tests read their expectations out of what
 * the backend actually returned rather than hard-coding a fixture, so a seeded
 * portfolio that changes shape produces a meaningful failure instead of a stale
 * constant.
 */
async function recordReports(page: Page): Promise<ReportCall[]> {
    const calls: ReportCall[] = [];
    await page.route(/\/api\/v1\/portfolio\/report(\?.*)?$/, async (route) => {
        const body = route.request().postDataJSON();
        const response = await route.fetch();
        const json = await response.json().catch(() => null);
        calls.push({body, json});
        await route.fulfill({response});
    });
    return calls;
}

/** The element GrowthChart publishes `data-chart-ready`/`data-chart-renders` on. */
function growthHost(chart: Locator): Locator {
    return chart.locator('[data-chart-ready]');
}

/** Open the dashboard overview and wait until the GrowthChart has really drawn. */
async function openGrowthChart(page: Page): Promise<Locator> {
    // These tests are about the chart: a mark of an operation would open its own list, and be one redraw more (CO-1).
    await withoutGrowthOperations(page);
    await page.goto('/dashboard');
    await expect(page.getByTestId('dashboard-page')).toBeVisible({timeout: 15_000});
    await expect(page.getByTestId('dashboard-page')).toHaveAttribute('data-busy', 'false', {timeout: 30_000});

    const chart = page.getByTestId('growth-chart');
    // `renderChart` bails out while `history` is empty, so `data-chart-ready`
    // flipping to true is the app saying "real data arrived and ECharts drew it".
    await expect(growthHost(chart)).toHaveAttribute('data-chart-ready', 'true', {timeout: 15_000});
    return chart;
}

/**
 * Select a P&L submode and wait for the redraw it causes.
 *
 * The counter is sampled *before* the click (a monotonic counter read as an
 * absolute value is the same bet as a sleep). Re-selecting the submode already
 * active writes the same value, so Svelte never re-renders and there would be no
 * delta to wait for — hence the state read first, which is the attribute that
 * defines the toggle rather than a guess about it.
 */
async function selectSubmode(chart: Locator, submode: PnlSubmode): Promise<void> {
    const button = chart.getByTestId(`growth-pnl-submode-${submode}`);
    await expect(button).toBeVisible({timeout: 10_000});

    if ((await button.getAttribute('aria-pressed')) !== 'true') {
        const host = growthHost(chart);
        const before = await chartRenders(host);
        await button.click();
        await expect.poll(() => chartRenders(host), {timeout: 15_000}).toBeGreaterThan(before);
    }
    await expect(button).toHaveAttribute('aria-pressed', 'true');
}

/** Select a growth mode (Abs / % / P&L) and wait for the redraw it causes — same rule as above. */
async function selectGrowthMode(chart: Locator, mode: 'eur' | 'pct' | 'pnl'): Promise<void> {
    const button = chart.getByTestId(`growth-toggle-${mode}`);
    await expect(button).toBeVisible({timeout: 10_000});

    if ((await button.getAttribute('aria-pressed')) !== 'true') {
        const host = growthHost(chart);
        const before = await chartRenders(host);
        await button.click();
        await expect.poll(() => chartRenders(host), {timeout: 15_000}).toBeGreaterThan(before);
    }
    await expect(button).toHaveAttribute('aria-pressed', 'true');
}

/**
 * The value cells of the GrowthChart tooltip, one per row.
 *
 * Every value row the formatter writes — `buildTooltipRow`, the line's `pnlRow`,
 * the candles' `ohlcRow` and broker rows, the income `signedRow` — is a `div`
 * whose children are exactly `<span>label</span><b>value</b>`. The headers are
 * plain `div`s; a bold label (`<b>Total</b>`) sits INSIDE its label span, never
 * directly under the row; and nothing else in the card has a `<b>`. So this is
 * "one cell per row" whatever the value looks like — signed, unsigned, zero or
 * `—` — which is what a count of rows has to be, instead of a count of signs.
 */
function tooltipValues(chart: Locator): Locator {
    return chart.locator('div > span + b');
}

/** The tooltip rows themselves: the parent of each value cell, so a value can be paired with its label. */
function tooltipRows(chart: Locator): Locator {
    return tooltipValues(chart).locator('xpath=..');
}

/**
 * The tooltip rows whose label is none of `names`.
 *
 * Broker names come out of the served `broker_pnl_history` — data, not
 * translated text — so "not a broker's row" is decidable without reading a
 * label the UI translates (Total, Open, Close…).
 */
function rowsNotLabelledBy(page: Page, rows: Locator, names: string[]): Locator {
    return names.reduce((remaining, name) => remaining.filter({hasNot: page.getByText(name, {exact: true})}), rows);
}

/** One summary per series GrowthChart handed ECharts: its type, its points, and the points that are not the `'-'` gap sentinel. */
async function growthSeries(host: Locator): Promise<Array<{type: string; points: number; bodies: number}>> {
    return host.evaluate((node) => {
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        const series = (((node as any).__lfChart?.getOption?.()?.series as any[]) ?? []).filter(Boolean);
        return series.map((s) => {
            const data: unknown[] = Array.isArray(s.data) ? s.data : [];
            return {type: String(s.type), points: data.length, bodies: data.filter((d) => d != null && d !== '-').length};
        });
    });
}

/**
 * Points per bucket of the P&L line, read off the chart: the smallest `line`
 * series. The Total's two sign halves also carry their interpolated zero
 * crossings, while the reference and per-broker lines carry exactly one point
 * per bucket — so the minimum is the bucket count. 0 while no line is drawn.
 */
async function lineBuckets(host: Locator): Promise<number> {
    const lines = (await growthSeries(host)).filter((s) => s.type === 'line');
    return lines.length > 0 ? Math.min(...lines.map((s) => s.points)) : 0;
}

/** The candlestick series as drawn: its bucket count and how many of them carry a real body. */
async function candleSeries(host: Locator): Promise<{points: number; bodies: number}> {
    const candles = (await growthSeries(host)).find((s) => s.type === 'candlestick');
    return {points: candles?.points ?? 0, bodies: candles?.bodies ?? 0};
}

test.describe('GrowthChart P&L mode — dashboard', () => {
    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
    });

    test('P&L exposes exactly three submodes and exactly one is pressed', async ({page}) => {
        const chart = await openGrowthChart(page);
        await chart.getByTestId('growth-toggle-pnl').click();

        const submodeButtons = chart.locator('[data-testid^="growth-pnl-submode-"]');
        await expect(submodeButtons).toHaveCount(3);

        for (const active of PNL_SUBMODES) {
            await selectSubmode(chart, active);
            for (const other of PNL_SUBMODES) {
                await expect(chart.getByTestId(`growth-pnl-submode-${other}`)).toHaveAttribute('aria-pressed', String(other === active));
            }
            // The same fact from the other side: not "line is on", but "nothing
            // else is". A per-button check passes on three independent booleans;
            // this one is the exclusivity itself.
            await expect(chart.locator('[data-testid^="growth-pnl-submode-"][aria-pressed="true"]')).toHaveCount(1);
        }

        // The picker belongs to P&L: leaving the mode retires it. The negative
        // needs a barrier, so the toggle row is asserted alive in the same breath
        // — "no submode buttons" must not also be true of an unmounted chart.
        await chart.getByTestId('growth-toggle-eur').click();
        await expect(chart.getByTestId('growth-toggle-pnl')).toBeVisible();
        await expect(submodeButtons).toHaveCount(0);
    });

    test('the line submode draws one P&L series per broker in scope', async ({page}) => {
        const reports = await recordReports(page);
        const chart = await openGrowthChart(page);

        // The dashboard asks for broker_pnl_history only when its scope holds ≥2
        // brokers, so this is the precondition the case needs — verified, not
        // inferred from "the dashboard usually has a few". The latest overview is
        // the one the chart is drawing.
        const overview = reports.filter((call) => call.body.include_broker_pnl_history === true).at(-1);
        expect(overview, 'the dashboard requests broker_pnl_history whenever its scope has ≥2 brokers').toBeTruthy();

        const brokers: Array<{broker_id: number; broker_name: string}> = overview?.json?.broker_pnl_history ?? [];
        expect(brokers.length, 'this case needs a multi-broker scope — the E2E user must own ≥2 brokers').toBeGreaterThan(1);
        const brokerNames = brokers.map((broker) => broker.broker_name);

        await chart.getByTestId('growth-toggle-pnl').click();
        await selectSubmode(chart, 'line');

        // Counted by ROW, never by sign. The line formatter writes the Total row
        // and then one `pnlRow` per broker it was handed, and nothing else: a zero
        // prints with no sign and a broker with no value that day prints `—`, so
        // counting signed amounts measured which day the pointer landed on. Names
        // come out of the response, so the chart is checked against the data it
        // was handed — not against a hard-coded broker that another spec may
        // rename or a seeding change may drop.
        const values = tooltipValues(chart);
        const rows = tooltipRows(chart);
        await showChartTooltip(page, chart, values, 10_000, 1);
        for (const name of brokerNames) {
            const row = rows.filter({has: page.getByText(name, {exact: true})});
            await expect(row, `${name} has its own overlay line — exactly one row of the P&L tooltip`).toHaveCount(1);
            await expect(row).toBeVisible();
        }
        // The Total label is translated, so it is found as what it is: the one
        // value row that no broker's name labels.
        await expect(rowsNotLabelledBy(page, rows, brokerNames), 'exactly one row is not a broker — the Total').toHaveCount(1);

        // Total + one row per broker: more series than the single total line the
        // submode would draw without the G1a overlay — each an amount or `—`.
        await expect(values, 'Total + one value per broker, each an amount (sign optional) or —').toHaveText(new Array(brokers.length + 1).fill(PNL_LINE_VALUE));
    });

    test('the candles submode fetches the candle series lazily and receives real points', async ({page}) => {
        const reports = await recordReports(page);
        const chart = await openGrowthChart(page);

        // Laziness is half the contract: the ordinary load must not pay for OHLC.
        expect(reports.length, 'the dashboard loads at least one report').toBeGreaterThan(0);
        expect(
            reports.filter((call) => call.body.include_pnl_candles === true),
            'no report asks for candles before the submode is ever opened',
        ).toHaveLength(0);

        await chart.getByTestId('growth-toggle-pnl').click();
        await selectSubmode(chart, 'candles');

        await expect.poll(() => reports.filter((call) => call.body.include_pnl_candles === true).length, {timeout: 20_000}).toBeGreaterThan(0);
        const candleCall = reports.find((call) => call.body.include_pnl_candles === true);
        const series = candleCall?.json?.pnl_candles;

        expect(series?.hypothetical, 'the series always declares itself synthetic — the label depends on it').toBe(true);
        const points: Array<Record<string, {amount: string} | undefined>> = series?.points ?? [];
        expect(points.length, 'the seeded window has candles').toBeGreaterThan(0);

        const amount = (value?: {amount: string}) => Number(value?.amount);
        const holed = points.filter((point) => ['open', 'high', 'low', 'close'].some((key) => !Number.isFinite(amount(point[key]))));
        expect(holed, 'every candle carries four real numbers — an unavailable day is omitted, never nulled').toHaveLength(0);
        expect(
            points.some((point) => amount(point.close) !== 0),
            'the seeded portfolio moves somewhere in the window — an all-zero series would draw flat and prove nothing',
        ).toBe(true);
        const inverted = points.filter((point) => amount(point.high) < Math.max(amount(point.open), amount(point.close)) || amount(point.low) > Math.min(amount(point.open), amount(point.close)));
        expect(inverted, 'high bounds the body above and low below').toHaveLength(0);

        // …and the chart consumed them. The barrier is on the chart itself: until
        // the candle report is applied every bucket is the `'-'` gap sentinel, and a
        // tooltip raised then would honestly say "no data" about a chart that was
        // merely early.
        await expect.poll(async () => (await candleSeries(growthHost(chart))).bodies, {timeout: 15_000, message: 'the candle report reached the chart: its candlestick series carries real bodies'}).toBeGreaterThan(0);

        // The OHLC quad is recognised BY ROW, never by the absence of a sign: a
        // broker row whose value is zero prints unsigned too, so "unsigned" counted
        // brokers on the day the pointer landed on a flat one. A row is a broker's
        // iff its label is a broker name the report served (broker rows exist only
        // for a non-null value); every other value row is OHLC.
        const overview = reports.filter((call) => call.body.include_broker_pnl_history === true).at(-1);
        const brokerNames: string[] = (overview?.json?.broker_pnl_history ?? []).map((broker: {broker_name: string}) => broker.broker_name);
        const ohlcRows = rowsNotLabelledBy(page, tooltipRows(chart), brokerNames);

        // Raised on the header, not on the rows: a bucket without a candle prints the
        // no-data line instead of the quad, and that case must fail below with its
        // own name rather than as a tooltip that "never appeared".
        await showChartTooltip(page, chart, chart.getByText(TOOLTIP_YEAR), 10_000, 1);
        await expect(ohlcRows, 'no candle under the pointer — the formatter printed its no-data line in place of the OHLC quad').not.toHaveCount(0);
        await expect(ohlcRows, 'open, close, high and low — exactly one OHLC quad').toHaveCount(4);
        await expect(ohlcRows.locator('xpath=./b'), 'each of the four is a real amount').toHaveText([PLAIN_AMOUNT, PLAIN_AMOUNT, PLAIN_AMOUNT, PLAIN_AMOUNT]);
        await expect(chart.getByTestId('growth-pnl-candles-hypothetical-label')).toBeVisible();
    });

    test('the income submode receives all six of the channels it plots', async ({page}) => {
        const reports = await recordReports(page);
        const chart = await openGrowthChart(page);

        const overview = reports.find((call) => call.body.include_income_history === true);
        expect(overview, 'the dashboard requests the sparse income family on every ordinary load').toBeTruthy();
        expect({
            income: overview?.body.include_income_history,
            cost: overview?.body.include_cost_history,
            deposit: overview?.body.include_deposit_history,
            acquisition: overview?.body.include_acquisition_funding,
        }).toEqual({income: true, cost: true, deposit: true, acquisition: true});

        // The six bars are six payload channels; count the points that carry each
        // one rather than trusting that a non-null section implies content.
        const json = overview?.json ?? {};
        const has = (points: any[] | undefined, field: string) => (points ?? []).filter((point) => point?.[field]?.amount != null).length;
        const channels = {
            dividend: has(json.income_history?.points, 'dividend'),
            interest: has(json.income_history?.points, 'interest'),
            cost: has(json.cost_history?.points, 'cost'),
            deposit: has(json.deposit_history?.points, 'deposit'),
            acqNewCapital: has(json.acquisition_funding?.points, 'from_new_capital'),
            acqReinvested: has(json.acquisition_funding?.points, 'from_reinvested'),
        };
        for (const [name, count] of Object.entries(channels)) {
            expect(count, `${name} feeds one of the income submode's six bars`).toBeGreaterThan(0);
        }

        await chart.getByTestId('growth-toggle-pnl').click();
        await selectSubmode(chart, 'income');

        // Bound, not merely fetched: the submode's tooltip reads the personal
        // income block back out of the chart (dividend, interest and their total).
        // Three is the floor, not the count — the batch-2 rows (costs, deposit,
        // acquisition) are sparse by design and only join on a day that had that
        // activity, so pinning an exact number would pin which day the pointer
        // happened to land on. The sign is optional for the same reason: the three
        // floor rows are always written, but on a week with no dividend and no
        // interest they are all zero, and a zero carries no sign.
        const amounts = chart.getByText(PNL_AMOUNT);
        await showChartTooltip(page, chart, amounts, 10_000, 3);
        await expect.poll(() => amounts.count(), {message: 'dividend, interest and their total are always in the income tooltip, zero or not'}).toBeGreaterThanOrEqual(3);
    });

    test('candles aggregate coarser than the line at the very same window', async ({page}) => {
        // A window change, a lazy candle fetch and three redraws, each against a
        // backend that runs FIFO at report time: more than one interaction's budget.
        test.setTimeout(60_000);
        const reports = await recordReports(page);
        const chart = await openGrowthChart(page);
        const host = growthHost(chart);
        const ladder = chart.getByTestId('growth-candle-width');
        const pressedRung = ladder.locator('[data-testid^="growth-candle-width-"][aria-pressed="true"]');
        // Scoped to the card: the badge belongs to whichever chart decided its own
        // resolution, and other charts on the page may carry theirs.
        const badge = chart.getByTestId('chart-resolution-badge');
        const overviews = () => reports.filter((call) => call.body.include_income_history === true);

        await selectGrowthMode(chart, 'pnl');
        await selectSubmode(chart, 'line');

        // Pin the window explicitly, through the control that owns it — the
        // date-range picker; the chart has no window selector of its own. The
        // comparison needs a window long enough for the two grammars to disagree:
        // the ladder counts the days the dashboard SERVED for the range, and at
        // the default 3M a daily body is wide enough to draw, so candles honestly
        // open at 1D there. 1Y is where it no longer is.
        const oneYear = page.getByTestId('date-preset-1y');
        await expect(oneYear).toHaveAttribute('data-active', 'false');
        const callsBefore = overviews().length;
        const rendersBefore = await chartRenders(host);
        await oneYear.click();
        await expect(oneYear).toHaveAttribute('data-active', 'true');
        await expect.poll(() => overviews().length, {timeout: 30_000, message: 'picking 1Y re-requests the overview report'}).toBeGreaterThan(callsBefore);
        await expect(page.getByTestId('dashboard-page')).toHaveAttribute('data-busy', 'false', {timeout: 30_000});
        await expect(host).toHaveAttribute('data-chart-ready', 'true', {timeout: 15_000});
        await expect.poll(() => chartRenders(host), {timeout: 15_000}).toBeGreaterThan(rendersBefore);

        const servedDays: number = servedDaysOf(overviews().at(-1)?.json).length;
        const servedSteps: number = overviews().at(-1)?.json?.history?.length ?? 0;
        expect(servedDays, 'the 1Y overview covers a range of days').toBeGreaterThan(0);

        // The two bounds the claim lives between: the line stays daily while it
        // has at most 1.3 buckets per pixel (a vertex survives sub-pixel density),
        // a candle needs a body of at least LADDER_MIN_BODY_PX. The canvas is wider
        // than the plot, so if the served days do not fit at that floor even across
        // the whole canvas, a 1D body cannot fit at any gutter size. Derived, never
        // hard-coded: a seed with fewer days would make the rest of this case true
        // for no reason, and must say so instead.
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        const canvasWidth = await host.evaluate((node) => Number((node as any).__lfChart?.getWidth?.() ?? 0));
        expect(canvasWidth, 'the chart reports its canvas width').toBeGreaterThan(0);
        expect(servedDays * LADDER_MIN_BODY_PX, 'the seed no longer gives the 1Y window enough days for the 1D body floor').toBeGreaterThan(canvasWidth);

        // The line: the steps themselves, read off the chart (the positive statement): a point for each step the report served, none for
        // the days between them, and never more than one per served day; then no ladder and no badge (the badge renders only when the
        // resolution is not daily, so its absence is the UI saying "daily").
        await expect.poll(() => lineBuckets(host), {timeout: 15_000, message: 'the P&L line draws the 1Y window as the served steps'}).toBeGreaterThanOrEqual(servedSteps);
        const lineSteps = await lineBuckets(host);
        expect(lineSteps, 'the line has no more points than the served days').toBeLessThanOrEqual(servedDays);
        await expect(ladder, 'the line has no candle-width ladder').toHaveCount(0);
        await expect(badge, 'the line at 1Y is daily, so no resolution badge').toHaveCount(0);

        // The candles, same window, same data, same plot: the ladder is in charge,
        // and the rung the geometry cannot draw is not offered.
        await selectSubmode(chart, 'candles');
        await expect(ladder).toBeVisible({timeout: 10_000});
        await expect(pressedRung, 'exactly one candle width is in force').toHaveCount(1);
        await expect(
            ladder.getByTestId('growth-candle-width-1d'),
            `${servedDays} daily bodies do not fit ${LADDER_MIN_BODY_PX}px each in a ${canvasWidth}px canvas, so 1D must not be offered — ` + 'if it is, the seeded history or the plot width moved, or the ladder fell back to its lone floor rung because no width fits at all',
        ).toHaveCount(0, {timeout: 10_000});
        await expect(pressedRung).not.toHaveAttribute('data-testid', 'growth-candle-width-1d');

        // …and the title's claim, measured on the chart itself: once the candle
        // report is drawn, the same window holds fewer bodies than the line had points.
        await expect.poll(async () => (await candleSeries(host)).bodies, {timeout: 20_000, message: 'the candle report reached the chart'}).toBeGreaterThan(0);
        await expect.poll(async () => (await candleSeries(host)).bodies, {message: 'candles group the served days coarser than the line draws them'}).toBeLessThan(servedDays);

        // And back — proving the grammar drove it, not a one-way drift that would
        // have made the middle assertions true for the wrong reason.
        await selectSubmode(chart, 'line');
        await expect.poll(() => lineBuckets(host), {timeout: 15_000, message: 'back on the line, the served steps again (the candle report adds its own dates, a few)'}).toBeGreaterThanOrEqual(lineSteps);
        expect(await lineBuckets(host), 'still no more points than the served days').toBeLessThanOrEqual(servedDays);
        await expect(ladder).toHaveCount(0);
        await expect(badge).toHaveCount(0);
    });

    test('the candle-width ladder is offered in candles and income, not in the line, and a rung regroups the candles', async ({page}) => {
        // Covered by nothing since the ladder replaced the zoom-window selector. The
        // ladder is the user's own choice of bucket width, so what matters is that it
        // exists exactly where a width can be chosen, that `aria-pressed` names the
        // one in force, and that choosing another one really regroups the chart.
        test.setTimeout(60_000);
        const chart = await openGrowthChart(page);
        const host = growthHost(chart);
        const ladder = chart.getByTestId('growth-candle-width');
        const rungs = ladder.locator('[data-testid^="growth-candle-width-"]');
        const pressedRung = ladder.locator('[data-testid^="growth-candle-width-"][aria-pressed="true"]');

        // Presence barrier for the negative: the line is pressed and drawn.
        await selectGrowthMode(chart, 'pnl');
        await selectSubmode(chart, 'line');
        await expect(host).toHaveAttribute('data-chart-ready', 'true');
        await expect(ladder, 'the line has no bucket width to choose').toHaveCount(0);

        await selectSubmode(chart, 'candles');
        await expect(ladder).toBeVisible({timeout: 10_000});
        // Read the offer only once the candle report is drawn: the rungs are a
        // function of the served days and the measured plot, both settled by then.
        await expect.poll(async () => (await candleSeries(host)).bodies, {timeout: 20_000, message: 'the candle report reached the chart'}).toBeGreaterThan(0);
        await expect(pressedRung, 'exactly one candle width is in force').toHaveCount(1);

        // The target comes from the offer as rendered, never from a hard-coded width:
        // which rungs exist is the geometry's call, not the test's.
        const offered = await rungs.evaluateAll((nodes) => nodes.map((node) => ({testId: node.getAttribute('data-testid') ?? '', pressed: node.getAttribute('aria-pressed') === 'true'})));
        expect(offered.length, 'precondition: the seeded window offers at least two candle widths, otherwise there is nothing to switch to').toBeGreaterThanOrEqual(2);
        const previousIndex = offered.findIndex((rung) => rung.pressed);
        const targetIndex = offered.findIndex((rung) => !rung.pressed);
        const previous = ladder.getByTestId(offered[previousIndex].testId);
        const target = ladder.getByTestId(offered[targetIndex].testId);

        const bucketsBefore = (await candleSeries(host)).points;
        const rendersBefore = await chartRenders(host);
        await target.click();
        await expect(target).toHaveAttribute('aria-pressed', 'true');
        await expect(previous).toHaveAttribute('aria-pressed', 'false');
        await expect(pressedRung, 'still exactly one width in force').toHaveCount(1);
        await expect.poll(() => chartRenders(host), {timeout: 15_000, message: 'choosing a width redraws the chart'}).toBeGreaterThan(rendersBefore);

        // A highlighted button would only prove the button. The consequence is the
        // bucket count: the offer is ordered from the finest width up, so a rung to
        // the right groups the same days into fewer candles, one to the left into more.
        const regrouped = expect.poll(async () => (await candleSeries(host)).points, {message: `${offered[targetIndex].testId} regroups the candles`});
        if (targetIndex > previousIndex) await regrouped.toBeLessThan(bucketsBefore);
        else await regrouped.toBeGreaterThan(bucketsBefore);

        // Income sizes its bars on the same ladder, from 1W up: a single day of
        // personal cash flow is almost always empty, so 1D and 3D are never offered.
        await selectSubmode(chart, 'income');
        await expect(ladder).toBeVisible({timeout: 10_000});
        await expect(pressedRung, 'exactly one bar width is in force').toHaveCount(1);
        await expect(ladder.getByTestId('growth-candle-width-1d')).toHaveCount(0);
        await expect(ladder.getByTestId('growth-candle-width-3d')).toHaveCount(0);
    });

    test('the P&L mode and submode survive an in-app navigation away and back', async ({page}) => {
        // S5: an in-app navigation unmounts the dashboard and remounts the chart on
        // the way back, which is where the choice used to be lost. A reload re-reads
        // the same storage from scratch and is a different path, so it does not prove
        // this one.
        test.setTimeout(60_000);
        const chart = await openGrowthChart(page);
        await selectGrowthMode(chart, 'pnl');
        await selectSubmode(chart, 'income');

        await page.getByTestId('nav-assets').click();
        await expect(page).toHaveURL(/\/assets(?:[/?#]|$)/);
        const assets = page.getByTestId('assets-page');
        await expect(assets).toBeVisible({timeout: 15_000});
        await expect(assets).toHaveAttribute('data-busy', 'false', {timeout: 30_000});
        await expect(page.getByTestId('dashboard-page'), 'the dashboard really unmounted — otherwise nothing is remounted on the way back').toHaveCount(0);

        await page.getByTestId('nav-dashboard').click();
        await expect(page).toHaveURL(/\/dashboard(?:[/?#]|$)/);
        await expect(page.getByTestId('dashboard-page')).toHaveAttribute('data-busy', 'false', {timeout: 30_000});
        const remounted = page.getByTestId('growth-chart');
        await expect(growthHost(remounted)).toHaveAttribute('data-chart-ready', 'true', {timeout: 15_000});
        await expect(remounted.getByTestId('growth-toggle-pnl'), 'the P&L mode came back').toHaveAttribute('aria-pressed', 'true');
        await expect(remounted.getByTestId('growth-pnl-submode-income'), 'and so did the income submode').toHaveAttribute('aria-pressed', 'true');
    });
});

/**
 * Chart axes under privacy (S2a GrowthChart, S2b PerformanceChart).
 *
 * An axis label is canvas text: no DOM carries it. What reaches the canvas is
 * the formatter the chart handed ECharts, so these tests call that very function
 * — read through `__lfChart.getOption()` — on three fixed amounts: a positive
 * large enough for the compact suffix, a negative, and zero. `getOption()` is
 * read again on every call: a mask change re-applies the full option, so a
 * reference taken before the toggle is stale by design.
 *
 * The contract is D8: the magnitude is replaced whole, compact suffix included
 * (`•••k` would still disclose the order of magnitude); the sign stays outside
 * the mask. The minus is pinned as "a leading minus, then the placeholder,
 * nothing else", ASCII or U+2212: the glyph is the locale's business, "masked,
 * sign kept" is the contract.
 *
 * Parallel-safe: the preference lives in this context's localStorage only
 * (`librefolio-privacy`) and has no server-side twin. Whoever switches it on
 * switches it off, in `finally`.
 */
const AXIS_CLEAR = [expect.stringMatching(/^\d/), expect.stringMatching(/^[-\u2212]\d/), expect.stringMatching(/^\d/)];
const AXIS_MASKED = [expect.stringMatching(/^•••$/), expect.stringMatching(/^[-\u2212]•••$/), expect.stringMatching(/^•••$/)];
const AXIS_PERCENT = [expect.stringMatching(/^\d[\d.,]*%$/), expect.stringMatching(/^[-\u2212]\d[\d.,]*%$/), expect.stringMatching(/^\d[\d.,]*%$/)];

/** What the chart's own axis formatter prints for `values`, read fresh from `getOption()`. */
async function axisLabels(host: Locator, axis: 'xAxis' | 'yAxis', values: number[]): Promise<string[]> {
    return host.evaluate(
        (node, {axis, values}) => {
            // eslint-disable-next-line @typescript-eslint/no-explicit-any
            const formatter = (node as any).__lfChart?.getOption?.()?.[axis]?.[0]?.axisLabel?.formatter;
            return typeof formatter === 'function' ? values.map((value) => String(formatter(value))) : [];
        },
        {axis, values},
    );
}

/**
 * Flip the header's privacy toggle and wait for `host` to redraw under it.
 *
 * House style from privacy-masking.spec.ts: the header hides on scroll, so the
 * toggle is reached by keyboard and the header proven pinned before the click; the
 * state is asserted on both sides. The renders counter is sampled before the click.
 */
async function setPrivacy(page: Page, on: boolean, host: Locator): Promise<void> {
    const toggle = page.getByTestId('privacy-toggle');
    await expect(toggle, 'privacy must start from the opposite state').toHaveAttribute('aria-pressed', String(!on));
    const before = await chartRenders(host);
    await focusHeaderControlByKeyboard(page, 'privacy-toggle');
    await expect(page.getByTestId('app-header')).toHaveAttribute('data-scroll-state', 'pinned');
    await toggle.click();
    await expect(toggle).toHaveAttribute('aria-pressed', String(on));
    await expect.poll(() => chartRenders(host), {timeout: 15_000, message: 'the chart redraws when privacy flips'}).toBeGreaterThan(before);
}

/** The `finally` half: privacy ends OFF whatever happened — asked first, clicked only if needed. */
async function restorePrivacyOff(page: Page): Promise<void> {
    const toggle = page.getByTestId('privacy-toggle');
    if ((await toggle.getAttribute('aria-pressed')) === 'true') {
        await focusHeaderControlByKeyboard(page, 'privacy-toggle');
        await expect(page.getByTestId('app-header')).toHaveAttribute('data-scroll-state', 'pinned');
        await toggle.click();
    }
    await expect(toggle).toHaveAttribute('aria-pressed', 'false');
}

test.describe('Chart axes under privacy (S2a/S2b)', () => {
    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
    });

    test('GrowthChart masks its amount axis in Abs and P&L, keeps the sign, and leaves % readable', async ({page}) => {
        // Abs and P&L share the amount formatter, % has its own: the over-masking
        // control is as much the contract as the masking — a ratio discloses no
        // amount, and a chart that masked it would hide the one view privacy leaves.
        test.setTimeout(60_000);
        const chart = await openGrowthChart(page);
        const host = growthHost(chart);
        const yLabels = () => axisLabels(host, 'yAxis', [20_000, -5_000, 0]);

        try {
            await selectGrowthMode(chart, 'eur');
            await expect.poll(yLabels, {message: 'Abs, privacy off: the amount axis prints its digits'}).toEqual(AXIS_CLEAR);
            await selectGrowthMode(chart, 'pnl');
            await selectSubmode(chart, 'line');
            await expect.poll(yLabels, {message: 'P&L line, privacy off: digits'}).toEqual(AXIS_CLEAR);

            await setPrivacy(page, true, host);
            await expect.poll(yLabels, {message: 'P&L line, privacy on: magnitude and suffix masked, sign kept'}).toEqual(AXIS_MASKED);
            await selectGrowthMode(chart, 'eur');
            await expect.poll(yLabels, {message: 'Abs, privacy on: masked the same way'}).toEqual(AXIS_MASKED);

            // Only meaningful where the portfolio really has % data: the toggle is
            // disabled otherwise, and that has to fail as a precondition, not skip.
            await expect(chart.getByTestId('growth-toggle-pct'), 'precondition: the seeded portfolio has % data, so the % toggle is enabled').toBeEnabled();
            await selectGrowthMode(chart, 'pct');
            await expect.poll(yLabels, {message: '%, privacy on: still digits — a ratio is not an amount'}).toEqual(AXIS_PERCENT);

            await selectGrowthMode(chart, 'eur');
            await setPrivacy(page, false, host);
            await expect.poll(yLabels, {message: 'Abs, privacy off again: the digits are back'}).toEqual(AXIS_CLEAR);
        } finally {
            await restorePrivacyOff(page);
        }
    });

    test('PerformanceChart masks its amount axis under privacy, zero included, and unmasks it', async ({page}) => {
        // The zero is part of the contract: `axisTickAmount` masks it explicitly
        // instead of letting it through as "no amount", so every tick of a masked
        // axis reads the same. A regression that special-cased zero shows here.
        test.setTimeout(60_000);
        await openPositionsTab(page);
        await page.getByTestId('positions-toggle-performance').click();
        await expect(page.getByTestId('positions-panel')).toHaveAttribute('data-busy', 'false', {timeout: 30_000});
        await page.getByTestId('positions-toggle-map').click();
        const chart = page.getByTestId('performance-chart');
        await expect(chart).toBeVisible({timeout: 15_000});
        const host = chart.locator('[data-chart-ready]');
        await expect(host).toHaveAttribute('data-chart-ready', 'true', {timeout: 15_000});
        const xLabels = () => axisLabels(host, 'xAxis', [1_500, -1_500, 0]);

        try {
            await expect.poll(xLabels, {message: 'privacy off: the amount axis prints its digits'}).toEqual(AXIS_CLEAR);
            await setPrivacy(page, true, host);
            await expect.poll(xLabels, {message: 'privacy on: every tick masked, the zero included, the sign kept'}).toEqual(AXIS_MASKED);
            await setPrivacy(page, false, host);
            await expect.poll(xLabels, {message: 'privacy off again: the digits are back'}).toEqual(AXIS_CLEAR);
        } finally {
            await restorePrivacyOff(page);
        }
    });
});

/**
 * S7 — the P&L ladder x axis (Candles and Income).
 *
 * Under the ladder one bucket is one calendar period of the pressed rung
 * (`growth-candle-width-<rung>`: 1D a served day, 1W an ISO week from Monday, 1M a
 * month from the 1st — the developer's decision of 06/10/2026, which replaced the
 * runs of 1, 7 and 30 days anchored at the last served day). The contract pinned
 * here: category i closes on the last served day of period i, so the last one closes
 * on the last served day; a period that is over and that the served days cover only
 * in part (the window starts mid-period) is drawn translucent, and the period still
 * running on the page's today is drawn whole, its missing days being the future;
 * Candles and Income sit on one category axis whose data are the closing dates; its
 * labels follow the developer's label contract that replaced D4/D4-bis: one text on
 * every bucket, all of them rotated 45° as soon as one does not fit horizontally, and
 * thinned to every k-th bucket, counted from the last, only when even rotated they do
 * not fit — never a raw ISO date, never the same text on two consecutive labels (a day
 * number such as 12 may repeat across months), never overlapping, never cut by the
 * canvas edge; every bucket has its split line while a slot is at least
 * 8px wide, and below that only the buckets that hold a 1st of the month do, each on
 * its own left edge; each Income bar takes its share of its bucket's slot, 30% of the
 * slot left between buckets and 10% of a bar between the three columns of one; and a
 * zoom the user set survives a redraw.
 *
 * The axis is canvas text, so the only faithful reading is the zrender scene the
 * chart painted (`ladderSnapshot`, one evaluate on `__lfChart`), re-read inside every
 * poll: a full redraw replaces the elements, so a reading taken earlier is stale by
 * design. The oracle is the history the backend served for the window, recorded from
 * the response, and the page's own today — never a constant, so a seed that changes
 * shape fails a precondition instead of passing for the wrong reason. The periods are
 * computed here from the calendar's own fields (`calendarBuckets`), never imported
 * from the component's bucket module: an oracle that called the code it checks would
 * agree with it by construction.
 *
 * Each contract letter (C, P, D, A, E, G, R, H, B, T, W, Z, M) is a soft poll whose message
 * starts with the letter, so one run names every broken letter; hard preconditions
 * keep a letter from passing vacuously, except E2's P (see its note in the test).
 *
 * Parallel-safe: nothing is written server-side. The window, the mode, the submode
 * and the rung are this context's own state (URL, user-scoped localStorage, component
 * state); privacy (E3, and E4 through `openLadder`) lives in this context's
 * localStorage and is switched back off in the test's `finally`.
 */
/** The stated geometries: the ladder's every decision is a function of the plot width. */
const LADDER_DESKTOP = {width: 1440, height: 900};
const LADDER_PHONE = {width: 375, height: 800};
/**
 * E4's phone, sized for its plot rather than as a device: the 3M window at 1d must stay
 * both drawable and sparse on every host. Drawable: GrowthChart offers a rung only while
 * plot / bodies ≥ LADDER_MIN_BODY_PX, and at 1d a body is a served day, at most 93 in a
 * 3M window, so plot ≥ 2.5 × 93 = 232.5px. Sparse: M needs a visible slot under the 8px
 * candle slot minimum (CANDLE_MIN_SLOT_PX), plot / count < 8, and `monthEdgeWindow` only
 * guarantees count ≥ 41, so plot < 8 × 41 = 328px.
 *
 * The plot is 0.93 × (viewport − 66 − gutter) − labelSpace. 0.93: the grid's insets, 3%
 * left and 4% right of the chart width, with `containLabel`. 66: the phone chrome, main
 * `p-4` plus the card's `p-4` and 1px border, which no breakpoint changes below `lg`.
 * gutter: 0 or 15px by host, as `html { scrollbar-gutter: stable }` keeps a classic
 * scrollbar's room even with the bar hidden. labelSpace: the widest y label plus its 8px
 * margin. Unmasked it follows the seeded, partly live amounts — 31px one day, 55px the
 * next at 3M, which with the gutter took the 375px plot from 256 to 218px — so E4 masks
 * them (`openLadder`'s `privacy`): `-•••` takes 27.37px whatever the amounts (plot.x −
 * 0.03 × W in E3's `after-privacy` digest), ~4.7px less if no tick is negative. At 405px:
 * 0.93 × (339 or 324) − 27.37 ≈ 288 or 274px, ~293 at most unsigned, so at least 35px
 * inside both edges.
 *
 * When LADDER_MIN_BODY_PX, the preset window, the 41-bucket minimum, the slot minimum,
 * the grid insets, the chrome, the gutter or the masked label change, recompute both
 * edges and the plot; the `[S7] E4 zoomed` digest logs W and the plot to check against.
 */
const LADDER_E4_PHONE = {width: 405, height: 800};
/** The E1 rungs: a month and an ISO week, the two calendar units a 1440px plot draws as candles. */
const LADDER_E1_CASES = [{rung: '1m'}, {rung: '1w'}] as const;

/**
 * The rungs the S7 oracle reads, by test-id suffix. E3, the phone case and E4 still name
 * their rung by the day span of the old ladder (30, 1): `logLadder` maps that span to the
 * calendar rung it now stands for, through RUNG_OF_LEGACY_SPAN. A quarter (3m) never had
 * a day span: E5 names it by its suffix.
 */
type OracleRung = '1d' | '1w' | '1m' | '3m';
const RUNG_OF_LEGACY_SPAN: Readonly<Record<number, OracleRung>> = {1: '1d', 7: '1w', 30: '1m'};

/** One bucket of the served days: the served indices it holds, its calendar period, and its closing date — the last served day it holds. */
interface CalendarBucket {
    first: number;
    last: number;
    start: string;
    end: string;
    closing: string;
}

const UTC_DAY_MS = 86_400_000;
/** Whole UTC days since 1970-01-01: calendar arithmetic no timezone can move. */
const utcDayOf = (iso: string): number => Date.parse(`${iso}T00:00:00Z`) / UTC_DAY_MS;
const isoOfUtcDay = (day: number): string => new Date(day * UTC_DAY_MS).toISOString().slice(0, 10);

/**
 * The calendar period a served day falls in: the day itself (1d), its ISO week from
 * Monday to Sunday (1w), its month from the 1st to its last day (1m), its calendar
 * quarter from January, April, July or October 1st to the last day of the quarter's
 * third month (3m). Written from the decision with the calendar's own fields, never
 * imported from the component.
 */
function calendarPeriod(iso: string, rung: OracleRung): {start: string; end: string} {
    if (rung === '1d') return {start: iso, end: iso};
    const date = new Date(`${iso}T00:00:00Z`);
    if (rung === '1w') {
        const monday = utcDayOf(iso) - ((date.getUTCDay() + 6) % 7);
        return {start: isoOfUtcDay(monday), end: isoOfUtcDay(monday + 6)};
    }
    const [year, month0] = [date.getUTCFullYear(), date.getUTCMonth()];
    const months = rung === '3m' ? 3 : 1;
    const first0 = month0 - (month0 % months);
    // Day 0 of the month after the period is the period's last day, across a year end too.
    return {start: isoOfUtcDay(Date.UTC(year, first0, 1) / UTC_DAY_MS), end: isoOfUtcDay(Date.UTC(year, first0 + months, 0) / UTC_DAY_MS)};
}

/** The buckets the served days make on `rung`: one per calendar period they touch, oldest first. */
function calendarBuckets(served: string[], rung: OracleRung): CalendarBucket[] {
    const buckets: CalendarBucket[] = [];
    served.forEach((date, index) => {
        const open = buckets.at(-1);
        if (open && date <= open.end) {
            open.last = index;
            open.closing = date;
        } else {
            buckets.push({first: index, last: index, ...calendarPeriod(date, rung), closing: date});
        }
    });
    return buckets;
}

/**
 * The buckets the chart must draw translucent, by index: the partial periods. A period is
 * partial when the served days start after its first day, or — once it is over, its last
 * day before `today` — stop before its last day. The period still running on `today` is
 * not cut by its missing days, which are the future; it is partial only if the window
 * also starts inside it.
 */
function partialBuckets(buckets: CalendarBucket[], served: string[], today: string): Set<number> {
    return new Set(buckets.flatMap((bucket, index) => (served[bucket.first] > bucket.start || (served[bucket.last] < bucket.end && bucket.end < today) ? [index] : [])));
}

/** The page's today in its own local calendar: the day the component's `todayIso()` reads. */
async function pageToday(page: Page): Promise<string> {
    return page.evaluate(() => {
        const now = new Date();
        return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
    });
}

/**
 * `openLadder` at 1440px on the 1Y window, plus the calendar oracle: the page's today, the
 * buckets the served days make on `rung`, and the partial ones. Two preconditions make the
 * oracle the one the chart drew with: the page's day did not change while the chart drew (a
 * run across midnight would judge yesterday's buckets by today's calendar), and the window
 * ends on that day, so its last bucket is the period in progress.
 */
async function openCalendarLadder(page: Page, opts: {submode: 'candles' | 'income'; rung: '1w' | '1m'}) {
    const dayBefore = await pageToday(page);
    const opened = await openLadder(page, {viewport: LADDER_DESKTOP, submode: opts.submode, rung: opts.rung});
    const today = await pageToday(page);
    expect(today, `precondition: the page's day did not change while the chart drew (${dayBefore} → ${today})`).toBe(dayBefore);
    expect(opened.served.at(-1), `precondition: the 1Y window ends on the page's today, ${today}, so its last bucket is the period in progress`).toBe(today);
    const buckets = calendarBuckets(opened.served, opts.rung);
    return {...opened, today, buckets, partial: partialBuckets(buckets, opened.served, today)};
}

/** A rectangle in canvas pixels: the same space as the chart's width `W`. */
interface LadderRect {
    x: number;
    y: number;
    width: number;
    height: number;
}

/** A point in canvas pixels, the space of `W` and `H`. */
interface LadderPoint {
    x: number;
    y: number;
}

/**
 * One painted x label: its element id, its plain text (the tspans'), its glyph box, its
 * rotation and its glyph corners.
 *
 * `box` is axis-aligned, the bounds of the glyphs on screen: on a rotated label it is a
 * diamond's bounding square, wider than the text, so it neither tells two rotated labels
 * apart nor follows their outline. `corners` is the glyph rectangle itself, oriented as
 * painted: four canvas points in order around it, null when it could not be measured.
 * `rotation` is the element's own, in radians, null when unreadable.
 */
interface LadderLabel {
    anid: string;
    text: string;
    box: LadderRect | null;
    rotation: number | null;
    corners: LadderPoint[] | null;
}

/** One data item of a bar or candlestick series, as laid out and painted. `raw` is the bucket index. */
interface LadderItem {
    raw: number;
    hasEl: boolean;
    drawn: boolean;
    width: number | null;
    height: number | null;
    elOpacity: number;
    visualOpacity: number;
}

interface LadderSeries {
    subType: string;
    name: string;
    items: LadderItem[];
}

/** Everything the ladder checks read, taken in one pass over the chart: plain JSON, no live reference. */
interface LadderSnapshot {
    /** The canvas size, in the CSS pixels the scene is laid out in. */
    W: number;
    H: number;
    plot: LadderRect | null;
    xType: string | null;
    xData: string[] | null;
    zoom: {start: number | null; end: number | null};
    extent: number[] | null;
    labels: LadderLabel[];
    blankLabels: number;
    /** The tick value of every split line (`line_<tick>`), one entry per element. */
    lines: number[];
    /**
     * The canvas x of every split line, one entry per element, as drawn. A lone band tick
     * and the closing line at the axis end share one tick value, so only the x tells them
     * apart.
     */
    lineXs: number[];
    series: LadderSeries[];
}

/**
 * Read the painted x axis and the bar/candle items off the zrender scene, in one evaluate.
 *
 * The scene, not `getOption()`: the option says what was asked for, the scene what was
 * drawn — which labels survived the overlap pass, where their glyphs landed, which split
 * lines exist and where they stand. A label's plain text is the concatenation of its tspans, never its
 * `style.text` (a rich label keeps its `{style|text}` markup there); its box is the union
 * of the tspans' rects in canvas space, because rich padding moves a glyph off its anchor.
 * Its corners are the same union taken in the label's own frame (each tspan's rect through
 * its local transform, if it has one: a tspan is normally placed by its style alone) and
 * mapped to canvas space by the label's computed transform, x' = a·x + c·y + e and
 * y' = b·x + d·y + f, so a rotated label keeps its real outline. Its rotation is the
 * element's: ECharts decomposes the label's layout transform into it, π/4 under
 * `rotate: 45`, 0 — possibly −0 — when horizontal. A label that paints no text is counted,
 * not listed: it has no glyph to check. `raw` is always the raw index, because a filtering
 * zoom re-indexes the items, not the buckets.
 */
async function ladderSnapshot(host: Locator): Promise<LadderSnapshot> {
    /* eslint-disable @typescript-eslint/no-explicit-any */
    return host.evaluate((node): LadderSnapshot => {
        const chart = (node as any).__lfChart;
        const empty: LadderSnapshot = {W: 0, H: 0, plot: null, xType: null, xData: null, zoom: {start: null, end: null}, extent: null, labels: [], blankLabels: 0, lines: [], lineXs: [], series: []};
        if (!chart || chart.isDisposed?.()) return empty;
        const model = chart.getModel?.();
        if (!model) return empty;

        const num = (value: unknown): number | null => (typeof value === 'number' && Number.isFinite(value) ? value : null);
        const toRect = (rect: any): LadderRect | null => {
            const [x, y, width, height] = [num(rect?.x), num(rect?.y), num(rect?.width), num(rect?.height)];
            return x === null || y === null || width === null || height === null ? null : {x, y, width, height};
        };

        const option = chart.getOption?.() ?? {};
        const xAxisOption = option.xAxis?.[0] ?? {};
        const zoomOption = option.dataZoom?.[0] ?? {};
        const xAxisModel = model.getComponent?.('xAxis', 0);
        const rawExtent = xAxisModel?.axis?.scale?.getExtent?.();

        const labels: LadderLabel[] = [];
        const lines: number[] = [];
        const lineXs: number[] = [];
        let blankLabels = 0;
        const axisView = xAxisModel ? chart.getViewOfComponentModel?.(xAxisModel) : null;
        axisView?.group?.traverse((el: any) => {
            const anid = typeof el.anid === 'string' ? el.anid : '';
            // A split line is `line_<tick value>`; the axis line itself is plain `line`.
            const line = /^line_(-?\d+(?:\.\d+)?)$/.exec(anid);
            if (line) {
                lines.push(Number(line[1]));
                // Its shape is in the group's space: the computed transform, if any, takes
                // it to canvas space (x' = a·x + c·y + e).
                const [x1, y1] = [num(el.shape?.x1), num(el.shape?.y1)];
                if (x1 !== null && y1 !== null) {
                    const matrix = el.getComputedTransform?.();
                    lineXs.push(matrix ? matrix[0] * x1 + matrix[2] * y1 + matrix[4] : x1);
                }
                return;
            }
            if (el.type !== 'text' || !anid.startsWith('label_') || el.ignore || el.invisible) return;
            const spans = ((el.childrenRef?.() ?? el._children ?? []) as any[]).filter((child) => typeof child?.style?.text === 'string');
            const text = spans.map((span) => span.style.text).join('');
            if (text.trim() === '') {
                blankLabels += 1;
                return;
            }
            let box: any = null;
            // The oriented rectangle, gathered in the label's own frame: [x0, x1] × [y0, y1].
            let local: {x0: number; y0: number; x1: number; y1: number} | null = null;
            for (const span of spans) {
                const rect = span.getBoundingRect().clone();
                rect.applyTransform(span.getComputedTransform());
                if (box) box.union(rect);
                else box = rect;

                const own = span.getBoundingRect().clone();
                if (span.needLocalTransform?.()) own.applyTransform(span.getLocalTransform());
                const [x0, y0, x1, y1] = [own.x, own.y, own.x + own.width, own.y + own.height];
                local = local ? {x0: Math.min(local.x0, x0), y0: Math.min(local.y0, y0), x1: Math.max(local.x1, x1), y1: Math.max(local.y1, y1)} : {x0, y0, x1, y1};
            }
            // The label's computed transform: null while it is the identity.
            const m: number[] = el.getComputedTransform?.() ?? [1, 0, 0, 1, 0, 0];
            const mapped = local
                ? [
                      [local.x0, local.y0],
                      [local.x1, local.y0],
                      [local.x1, local.y1],
                      [local.x0, local.y1],
                  ].map(([x, y]) => ({x: m[0] * x + m[2] * y + m[4], y: m[1] * x + m[3] * y + m[5]}))
                : null;
            const corners = mapped && mapped.every((point) => num(point.x) !== null && num(point.y) !== null) ? mapped : null;
            labels.push({anid, text, box: toRect(box), rotation: num(el.rotation), corners});
        });

        const series: LadderSeries[] = [];
        for (const seriesModel of (model.getSeries?.() ?? []) as any[]) {
            const subType = String(seriesModel.subType);
            if (subType !== 'bar' && subType !== 'candlestick') continue;
            const data = seriesModel.getData();
            const items: LadderItem[] = [];
            for (let j = 0; j < data.count(); j++) {
                const el = data.getItemGraphicEl(j);
                const layout = data.getItemLayout(j);
                const rect = subType === 'candlestick' ? layout?.brushRect : layout;
                const width = num(rect?.width);
                const height = num(rect?.height);
                items.push({
                    raw: data.getRawIndex(j),
                    hasEl: !!el,
                    drawn: !!el && width !== null && width > 0 && (subType !== 'bar' || (height !== null && Math.abs(height) > 0)),
                    width,
                    height,
                    elOpacity: Number(el?.style?.opacity ?? 1),
                    visualOpacity: Number(data.getItemVisual(j, 'style')?.opacity ?? 1),
                });
            }
            series.push({subType, name: String(seriesModel.name ?? ''), items});
        }

        return {
            W: num(chart.getWidth?.()) ?? 0,
            H: num(chart.getHeight?.()) ?? 0,
            plot: toRect(model.getComponent?.('grid', 0)?.coordinateSystem?.getRect?.()),
            xType: typeof xAxisOption.type === 'string' ? xAxisOption.type : null,
            xData: Array.isArray(xAxisOption.data) ? xAxisOption.data.map((d: any) => String(d !== null && typeof d === 'object' ? d.value : d)) : null,
            zoom: {start: num(zoomOption.start), end: num(zoomOption.end)},
            extent: Array.isArray(rawExtent) ? rawExtent.map(Number) : null,
            labels,
            blankLabels,
            lines,
            lineXs,
            series,
        };
    });
    /* eslint-enable @typescript-eslint/no-explicit-any */
}

/** Two decimals, for messages and digests: a sub-pixel is noise there, never in the checks. */
function round2(value: number): number {
    return Math.round(value * 100) / 100;
}

/**
 * Every day the report covers, both ends of its `range` included. A series of the report is one point per stretch without news (D-P4),
 * so «the days the dashboard served» is the range, not the points: the ladder closes each bucket on the last day of its period that
 * this range holds.
 */
function servedDaysOf(report: {range?: {start: string; end: string} | null} | null | undefined): string[] {
    const range = report?.range;
    if (!range) return [];
    const days: string[] = [];
    for (let ms = Date.parse(`${range.start}T00:00:00Z`); ms <= Date.parse(`${range.end}T00:00:00Z`); ms += 86_400_000) days.push(new Date(ms).toISOString().slice(0, 10));
    return days;
}

/** Every break in a contiguous daily ISO history: [] when each step is exactly one UTC day. */
function dailyGaps(dates: string[]): string[] {
    const DAY_MS = 86_400_000;
    return dates.flatMap((date, i) => {
        if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) return [`#${i} ${date}: not an ISO day`];
        if (i > 0 && Date.parse(`${date}T00:00:00Z`) - Date.parse(`${dates[i - 1]}T00:00:00Z`) !== DAY_MS) return [`#${i} ${dates[i - 1]} → ${date}`];
        return [];
    });
}

/**
 * The M window, derived from the served days alone — no clock. At span 1 a bucket is a
 * served day, so a bucket index is a served index. F lists the served 1sts of the month;
 * around F[k] = m the window runs from the day after the previous 1st (or the first
 * served day) to the day before the next 1st (or the last served day), so it holds
 * exactly one 1st. The pick is the first k whose window starts before its 1st, spans at
 * least 41 buckets (sparse on any plot narrower than 41 × 8 = 328px, as a phone's is; the
 * test still measures the slot) and is a strict sub-range of [0, n−1], so only a zoom
 * reaches it; null when no k qualifies.
 */
function monthEdgeWindow(served: string[]): {F: number[]; n: number; pick: {k: number; m: number; vs: number; ve: number; count: number} | null} {
    const n = served.length;
    const F = served.flatMap((date, i) => (date.endsWith('-01') ? [i] : []));
    for (let k = 0; k < F.length; k++) {
        const m = F[k];
        const vs = k === 0 ? 0 : F[k - 1] + 1;
        const ve = k === F.length - 1 ? n - 1 : F[k + 1] - 1;
        const count = ve - vs + 1;
        if (vs < m && count >= 41 && (vs > 0 || ve < n - 1)) return {F, n, pick: {k, m, vs, ve, count}};
    }
    return {F, n, pick: null};
}

/** The drawn items of every series of `subType`, each tagged with its series name for the messages. */
function drawnItems(snap: LadderSnapshot, subType: 'bar' | 'candlestick'): Array<LadderItem & {series: string}> {
    return snap.series.filter((s) => s.subType === subType).flatMap((s) => s.items.filter((item) => item.drawn).map((item) => ({...item, series: s.name})));
}

/** One bucket's share of the plot, the unit B and W are measured in; 0 while there is no plot. */
function slotWidth(snap: LadderSnapshot, n: number): number {
    return snap.plot && n > 0 ? snap.plot.width / n : 0;
}

/** D: the painted labels that print a raw ISO date. */
function isoLabelTexts(snap: LadderSnapshot): string[] {
    return snap.labels.map((label) => label.text).filter((text) => /\d{4}-\d{2}-\d{2}/.test(text));
}

/** A painted label with the bucket it names: `label_<i>` is bucket i, its raw category index. */
type IndexedLabel = LadderLabel & {index: number};

/**
 * The painted labels in bucket order. An id that names no bucket (T reports it) sorts last,
 * by id, so it still takes part in every check that walks the labels.
 */
function orderedLabels(snap: LadderSnapshot): IndexedLabel[] {
    return snap.labels
        .map((label) => {
            const match = /^label_(\d+)$/.exec(label.anid);
            return {...label, index: match ? Number(match[1]) : Infinity};
        })
        .sort((a, b) => a.index - b.index || a.anid.localeCompare(b.anid));
}

/** A label as the messages name it: its bucket and its text. */
function labelTag(label: IndexedLabel): string {
    return `${Number.isFinite(label.index) ? `#${label.index}` : label.anid} ${label.text}`;
}

/**
 * A: the consecutive painted labels, in bucket order, that print the same text. Only
 * neighbours: a day number such as 12 legitimately comes back in another month, but two
 * labels next to each other with one text read as one.
 */
function duplicatedLabelTexts(snap: LadderSnapshot): string[] {
    const ordered = orderedLabels(snap);
    return ordered.slice(1).flatMap((label, i) => (label.text === ordered[i].text ? [`${labelTag(ordered[i])} → ${labelTag(label)}`] : []));
}

/** E: the labels with a glyph corner outside the canvas [0, W] × [0, H], or with no corners to judge. */
function labelsOutsideCanvas(snap: LadderSnapshot): string[] {
    return orderedLabels(snap).flatMap((label) => {
        if (!label.corners) return [`${labelTag(label)}: no glyph corners`];
        const outside = label.corners.filter((point) => point.x < 0 || point.x > snap.W || point.y < 0 || point.y > snap.H);
        return outside.length > 0 ? [`${labelTag(label)}: corners ${outside.map((point) => `(${round2(point.x)}, ${round2(point.y)})`).join(' ')} outside [0, ${snap.W}] × [0, ${snap.H}]`] : [];
    });
}

/**
 * The unit normals of a rectangle's edges, given its corners in order around it: the
 * normals of edges 0→1 and 1→2, the other two edges being parallel to these. A degenerate
 * edge has no normal.
 */
function edgeNormals(corners: LadderPoint[]): LadderPoint[] {
    return [0, 1].flatMap((i) => {
        const [dx, dy] = [corners[i + 1].x - corners[i].x, corners[i + 1].y - corners[i].y];
        const length = Math.hypot(dx, dy);
        return length > 1e-9 ? [{x: -dy / length, y: dx / length}] : [];
    });
}

/**
 * How far two oriented rectangles overlap, by the separating-axis test: projected on each of
 * their four edge normals, the length the two shadows share, and the least of these. ≤ 0 when
 * some axis separates them; null when neither has an edge to project on. Two axis-aligned
 * rectangles on one baseline reduce to their x overlap, the negative of their x gap.
 */
function glyphOverlap(a: LadderPoint[], b: LadderPoint[]): number | null {
    const axes = [...edgeNormals(a), ...edgeNormals(b)];
    if (axes.length === 0) return null;
    const shadow = (corners: LadderPoint[], axis: LadderPoint) => {
        const along = corners.map((point) => point.x * axis.x + point.y * axis.y);
        return {lo: Math.min(...along), hi: Math.max(...along)};
    };
    return Math.min(
        ...axes.map((axis) => {
            const [sa, sb] = [shadow(a, axis), shadow(b, axis)];
            return Math.min(sa.hi, sb.hi) - Math.max(sa.lo, sb.lo);
        }),
    );
}

/**
 * G: consecutive painted labels, in bucket order, whose oriented glyph rectangles overlap —
 * their shadows share more than 0.5px on every edge normal — and the labels with no corners
 * to judge. Rotated or not, the pair is judged by its real outlines, never by the boxes
 * around them; horizontal, it is the x gap of two neighbours, within half a pixel.
 */
function overlappingLabels(snap: LadderSnapshot): string[] {
    const ordered = orderedLabels(snap);
    const unmeasured = ordered.filter((label) => !label.corners).map((label) => `${labelTag(label)}: no glyph corners`);
    const measured = ordered.filter((label): label is IndexedLabel & {corners: LadderPoint[]} => label.corners !== null);
    const overlaps = measured.slice(1).flatMap((label, i) => {
        const overlap = glyphOverlap(measured[i].corners, label.corners);
        if (overlap === null) return [`${labelTag(measured[i])} → ${labelTag(label)}: degenerate glyph rectangles`];
        return overlap > 0.5 ? [`${labelTag(measured[i])} → ${labelTag(label)}: glyphs overlap by ${round2(overlap)}px`] : [];
    });
    return [...unmeasured, ...overlaps];
}

/** The tolerance on a label rotation, in radians: decomposing the layout transform leaves an ulp or two. */
const LABEL_ROTATION_TOLERANCE = 1e-6;

/**
 * The rotation every painted label shares, as a literal: 0 when all lie flat, 45 when all
 * are turned π/4, null otherwise — mixed, unread, another angle, or no label at all. A
 * literal, because a horizontal label decomposes to −0, which `toBe(0)` tells apart from 0.
 */
function commonLabelDegrees(snap: LadderSnapshot): 0 | 45 | null {
    const rotations = snap.labels.map((label) => label.rotation);
    const all = (radians: number) => rotations.length > 0 && rotations.every((rotation) => rotation !== null && Math.abs(rotation - radians) <= LABEL_ROTATION_TOLERANCE);
    if (all(0)) return 0;
    if (all(Math.PI / 4)) return 45;
    return null;
}

/**
 * R: [] when every painted label shares one rotation and it is 0 or π/4 (within 1e-6 rad);
 * otherwise each distinct rotation, with how many labels carry it.
 */
function labelRotationBreaks(snap: LadderSnapshot): string[] {
    if (snap.labels.length === 0) return ['no painted label to read a rotation from'];
    if (commonLabelDegrees(snap) !== null) return [];
    const counts = new Map<string, number>();
    for (const {rotation} of snap.labels) {
        const key = rotation === null ? 'unread' : `${rotation.toFixed(6)} rad (${round2((rotation * 180) / Math.PI)}°)`;
        counts.set(key, (counts.get(key) ?? 0) + 1);
    }
    return [...counts].map(([key, count]) => `${key} × ${count}`);
}

/**
 * H: while the labels lie flat, the buckets the x scale shows — every index of
 * [extent[0], extent[1]] — that paint no label. Thinning belongs to the rotated axis
 * alone, so at 45° H holds by construction ([]). It names what keeps it from judging
 * instead of passing: no common rotation (R says which), no extent.
 */
function unlabelledVisibleBuckets(snap: LadderSnapshot): string[] {
    const degrees = commonLabelDegrees(snap);
    if (degrees === 45) return [];
    if (degrees === null) return ['no common label rotation to judge the thinning by (see R)'];
    const [lo, hi] = snap.extent ?? [];
    if (!Number.isFinite(lo) || !Number.isFinite(hi)) return [`no x scale extent to judge the thinning by: ${JSON.stringify(snap.extent)}`];
    const painted = new Set(orderedLabels(snap).map((label) => label.index));
    const missing: string[] = [];
    for (let i = Math.ceil(lo); i <= Math.floor(hi); i++) if (!painted.has(i)) missing.push(`#${i}`);
    return missing;
}

/** B: the buckets 0 … n−1 with no split line on their left edge (on a band axis, tick i is bucket i's left edge). */
function bucketsWithoutSeparator(snap: LadderSnapshot, n: number): number[] {
    const lines = new Set(snap.lines);
    return Array.from({length: n}, (_, i) => i).filter((i) => !lines.has(i));
}

/**
 * M: a sparse zoomed window [vs, ve] — `count` buckets, slot = plot width / count, below
 * 8px — that holds one 1st of the month, at bucket m, draws exactly one split line inside
 * the plot, within 1px of that bucket's left edge, plot.x + (m − vs)·slot. A line within
 * 1px of either plot edge bounds the window rather than separating two visible buckets,
 * so it is left out; the left edge is also where ECharts moves a lone band tick, the case
 * the anchor rule exists for. Every split line must have a measurable x: one that has not
 * cannot be judged, and is a break. Empty means pass.
 */
function monthEdgeBreaks(snap: LadderSnapshot, vs: number, m: number, count: number): string[] {
    if (!snap.plot) return ['no plot rect to measure the split lines against'];
    const {x, width} = snap.plot;
    const expected = x + (m - vs) * (width / count);
    const interior = snap.lineXs.filter((lineX) => lineX > x + 1 && lineX < x + width - 1).sort((a, b) => a - b);
    const breaks: string[] = [];
    if (snap.lineXs.length !== snap.lines.length) breaks.push(`${snap.lines.length - snap.lineXs.length} of ${snap.lines.length} split lines have no measurable x`);
    if (interior.length !== 1 || Math.abs(interior[0] - expected) > 1) breaks.push(`interior split lines at [${interior.map(round2).join(', ')}], expected exactly one at ${round2(expected)} ± 1px`);
    return breaks;
}

/** T: the axis type, and the painted labels whose id is not a bucket index below n (a time axis ids them by timestamp). */
function categoryAxisFacts(snap: LadderSnapshot, n: number): {xType: string | null; foreignLabelIds: string[]} {
    const foreignLabelIds = snap.labels
        .map((label) => label.anid)
        .filter((anid) => {
            const index = /^label_(\d+)$/.exec(anid);
            return !index || Number(index[1]) >= n;
        });
    return {xType: snap.xType, foreignLabelIds};
}

/**
 * The share of its bucket slot one Income bar takes (decision of 06/10/2026): 30% of the
 * slot is left between buckets and 10% of a bar between the three columns of one, so a bar
 * is (1 − 0.30) / (3 + 2 × 0.10) = 0.21875 of the slot. Literals: the decision's numbers,
 * not the component's constants.
 */
const INCOME_BAR_SHARE_OF_SLOT = (1 - 0.3) / (3 + 2 * 0.1);

/** W: the drawn Income bars more than half a pixel off their share of the bucket slot. */
function offShareBars(snap: LadderSnapshot, n: number): string[] {
    const slot = slotWidth(snap, n);
    const expected = INCOME_BAR_SHARE_OF_SLOT * slot;
    return drawnItems(snap, 'bar')
        .filter((item) => Math.abs(Math.abs(item.width ?? 0) - expected) > 0.5)
        .map((item) => `${item.series}#${item.raw}: ${round2(item.width ?? 0)}px, expected ${round2(expected)}px = ${INCOME_BAR_SHARE_OF_SLOT.toFixed(5)} × slot ${round2(slot)}px`);
}

/**
 * P, in iff form: a drawn item is translucent (0 < opacity < 1) exactly when its bucket is
 * in `partial` (`partialBuckets`: the periods that are over and cut, and a running one only
 * if the window starts inside it), and its element paints the opacity its visual declares.
 * Every item that breaks either half is listed.
 */
function partialMarkingBreaks(snap: LadderSnapshot, subType: 'bar' | 'candlestick', partial: ReadonlySet<number>): string[] {
    const translucent = (opacity: number) => opacity > 0 && opacity < 1;
    return drawnItems(snap, subType)
        .filter((item) => translucent(item.elOpacity) !== partial.has(item.raw) || translucent(item.visualOpacity) !== partial.has(item.raw) || item.elOpacity !== item.visualOpacity)
        .map((item) => `${item.series}#${item.raw}: element ${item.elOpacity}, visual ${item.visualOpacity}, expected ${partial.has(item.raw) ? 'translucent' : 'opaque'}`);
}

/** The distinct drawn Income bar widths, rounded to 0.01 px and sorted: what a whole-range zoom must leave alone. */
function barWidthSet(snap: LadderSnapshot): number[] {
    return [...new Set(drawnItems(snap, 'bar').map((item) => round2(item.width ?? 0)))].sort((a, b) => a - b);
}

/** The zoom as a bucket window: the bucket its start lands on, its end, and the extent the x scale really shows. */
function zoomState(snap: LadderSnapshot, n: number): {index: number | null; end: number | null; extent: number[] | null} {
    return {index: snap.zoom.start === null ? null : Math.round((snap.zoom.start / 100) * (n - 1)), end: snap.zoom.end, extent: snap.extent};
}

/**
 * Set the x zoom through ECharts' own action, the one the chart's inside-zoom dispatches.
 *
 * A wheel or a drag lands wherever the pointer happens to be over the canvas; the action
 * states the exact window, which is what an expected bucket range needs.
 */
async function dispatchZoom(host: Locator, start: number, end: number): Promise<void> {
    await host.evaluate(
        (node, range) => {
            // eslint-disable-next-line @typescript-eslint/no-explicit-any
            (node as any).__lfChart?.dispatchAction?.({type: 'dataZoom', start: range.start, end: range.end});
        },
        {start, end},
    );
}

/**
 * Print one snapshot as a single `[S7]` line: the evidence each case reports.
 *
 * A letter's verdict says *that* the axis broke the contract; the digest says *how* — the
 * closings against the expected ones, the first and last periods, the partial buckets,
 * each label's text, glyph box, rotation and oriented corners, the split lines, every
 * item's width against the slot, element against visual opacity, the zoom and the scale
 * extent. The list reporter prints a test's stdout whether it passes or fails, so a green
 * run carries the same evidence as a red one.
 *
 * `rung` is the calendar rung, or the day span E3, the phone case and E4 still pass (see
 * RUNG_OF_LEGACY_SPAN). The partial buckets need the page's `today`; without it they are
 * not printed.
 */
function logLadder(tag: string, snap: LadderSnapshot, served: string[], rung: OracleRung | number, today?: string): void {
    const calendarRung = typeof rung === 'number' ? RUNG_OF_LEGACY_SPAN[rung] : rung;
    if (!calendarRung) throw new Error(`logLadder: no calendar rung stands for a span of ${rung} days`);
    const buckets = calendarBuckets(served, calendarRung);
    const n = buckets.length;
    const slot = slotWidth(snap, n);
    const ends = (list: string[] | null) => (list ? {count: list.length, first3: list.slice(0, 3), last3: list.slice(-3)} : null);
    const box = (rect: LadderRect | null) => (rect ? [round2(rect.x), round2(rect.y), round2(rect.width), round2(rect.height)] : null);
    const degrees = (radians: number | null) => (radians === null ? null : round2((radians * 180) / Math.PI));
    const corners = (points: LadderPoint[] | null) => (points ? points.flatMap((point) => [round2(point.x), round2(point.y)]) : null);
    const period = (bucket: CalendarBucket | undefined) => (bucket ? [bucket.start, bucket.end] : null);
    const digest = {
        len: served.length,
        rung: calendarRung,
        today: today ?? null,
        n,
        W: snap.W,
        H: snap.H,
        plot: box(snap.plot),
        slot: round2(slot),
        xType: snap.xType,
        xData: ends(snap.xData),
        expected: ends(buckets.map((bucket) => bucket.closing)),
        periods: {first: period(buckets[0]), last: period(buckets.at(-1))},
        partial: today ? [...partialBuckets(buckets, served, today)] : null,
        zoom: snap.zoom,
        extent: snap.extent,
        // Per label: [id, text, box [x, y, w, h], rotation in degrees, corners [x0, y0, … x3, y3]].
        labels: snap.labels.map((label) => [label.anid, label.text, box(label.box), degrees(label.rotation), corners(label.corners)]),
        blankLabels: snap.blankLabels,
        lines: [...snap.lines].sort((a, b) => a - b),
        lineXs: [...snap.lineXs].sort((a, b) => a - b).map(round2),
        bucket0Drawn: snap.series.map((s) => [s.name, s.items.some((item) => item.raw === 0 && item.drawn)]),
        // Per item: [raw, drawn, width px, width / slot, element opacity, visual opacity].
        series: snap.series.map((s) => ({subType: s.subType, name: s.name, items: s.items.map((item) => [item.raw, item.drawn, item.width === null ? null : round2(item.width), item.width === null || slot === 0 ? null : round2(item.width / slot), item.elOpacity, item.visualOpacity])})),
    };
    console.log(`[S7] ${tag} ${JSON.stringify(digest)}`);
}

/**
 * Open the P&L ladder the way a user reaches it: the stated viewport, the preset window
 * (`preset`, 1Y unless stated), the submode, then the rung. Returns the served day list,
 * the oracle of every check.
 *
 * The viewport comes first because which rungs fit, how wide a slot is and which labels
 * fit are all functions of the plot width: a stated geometry makes the plan the test
 * derives the plan the product derives. The dashboard opens on the date-range store's
 * default, 3M: `resolveInitialRange` in `src/lib/stores/dateRangeStore.svelte.ts` takes
 * URL params, then sessionStorage, then falls back to 3M, and a fresh test context has
 * neither. So 1Y starts inactive, and picking it goes through the reference barrier of
 * the candles-versus-line test above. The preset and the rung follow one rule: each is
 * pressed only if it is not already in force, because a re-press is not guaranteed to
 * re-request or redraw anything, so there would be no delta to wait for. A preset already
 * in force leaves the opening overview, recorded from before navigation, as the oracle.
 * The rung must exist — a width the geometry cannot draw is removed, not disabled.
 *
 * `privacy` masks the amounts once the submode's data has drawn, before the rung is
 * read: unmasked, the y labels' width follows the seed and moves the plot, and with it
 * the rungs; masked, it is one width (LADDER_E4_PHONE). The masked redraw re-derives the
 * rungs, which the rung precondition's 10s poll waits out. Privacy stays on: the caller
 * switches it off in a `finally` whose `try` holds this call.
 */
async function openLadder(page: Page, opts: {viewport: {width: number; height: number}; preset?: '1y' | '3m'; submode: 'candles' | 'income'; rung: string; privacy?: boolean}): Promise<{chart: Locator; host: Locator; served: string[]}> {
    const preset = opts.preset ?? '1y';
    const presetLabel = preset.toUpperCase();
    await page.setViewportSize(opts.viewport);
    const reports = await recordReports(page);
    const chart = await openGrowthChart(page);
    const host = growthHost(chart);
    // The overview carries the daily history the buckets are built over; the lazy candle
    // report is the one asked with `include_income_history: false`.
    const overviews = () => reports.filter((call) => call.body.include_income_history === true);

    const presetButton = page.getByTestId(`date-preset-${preset}`);
    if ((await presetButton.getAttribute('data-active')) !== 'true') {
        const callsBefore = overviews().length;
        const rendersBefore = await chartRenders(host);
        await presetButton.click();
        await expect(presetButton).toHaveAttribute('data-active', 'true');
        await expect.poll(() => overviews().length, {timeout: 30_000, message: `picking ${presetLabel} re-requests the overview report`}).toBeGreaterThan(callsBefore);
        await expect(page.getByTestId('dashboard-page')).toHaveAttribute('data-busy', 'false', {timeout: 30_000});
        await expect(host).toHaveAttribute('data-chart-ready', 'true', {timeout: 15_000});
        await expect.poll(() => chartRenders(host), {timeout: 15_000}).toBeGreaterThan(rendersBefore);
    } else {
        // `openGrowthChart` already waited for `data-busy` false and `data-chart-ready`.
        expect(overviews().length, `precondition: the opening ${presetLabel} overview was recorded`).toBeGreaterThan(0);
    }
    await expect(presetButton).toHaveAttribute('data-active', 'true');

    await selectGrowthMode(chart, 'pnl');
    await selectSubmode(chart, opts.submode);
    if (opts.submode === 'candles') {
        await expect.poll(async () => (await candleSeries(host)).bodies, {timeout: 20_000, message: 'precondition: the candle report reached the chart'}).toBeGreaterThan(0);
    } else {
        await expect.poll(async () => drawnItems(await ladderSnapshot(host), 'bar').length, {timeout: 20_000, message: 'precondition: the income bars reached the chart'}).toBeGreaterThan(0);
    }
    if (opts.privacy) {
        // Before the rung is read: the rungs follow the plot, the plot follows the y labels.
        await setPrivacy(page, true, host);
        await expect.poll(() => axisLabels(host, 'yAxis', [20_000, -5_000, 0]), {message: 'precondition: the chart redrew under privacy, its amount axis masked'}).toEqual(AXIS_MASKED);
    }

    const rung = chart.getByTestId(`growth-candle-width-${opts.rung}`);
    await expect(rung, `precondition: the ${opts.rung} rung is offered at ${opts.viewport.width}px`).toHaveCount(1, {timeout: 10_000});
    if ((await rung.getAttribute('aria-pressed')) !== 'true') {
        const before = await chartRenders(host);
        await rung.click();
        await expect(rung).toHaveAttribute('aria-pressed', 'true');
        await expect.poll(() => chartRenders(host), {timeout: 15_000, message: `choosing ${opts.rung} redraws the chart`}).toBeGreaterThan(before);
    }
    await expect(rung).toHaveAttribute('aria-pressed', 'true');

    const served: string[] = servedDaysOf(overviews().at(-1)?.json);
    expect(served.length, `precondition: the ${presetLabel} overview served a history`).toBeGreaterThan(0);
    expect(dailyGaps(served), 'precondition: the served range is contiguous daily ISO dates, one UTC day per step').toEqual([]);
    return {chart, host, served};
}

/**
 * The label checks of E1(c), E2, the phone case and E5: at least two painted labels (hard),
 * then D, A, E, G, R and H, each a soft poll that re-reads the scene.
 */
async function expectLadderLabels(host: Locator): Promise<void> {
    await expect.poll(async () => (await ladderSnapshot(host)).labels.length, {message: 'precondition: the x axis paints at least two labels'}).toBeGreaterThanOrEqual(2);
    await expect.soft.poll(async () => isoLabelTexts(await ladderSnapshot(host)), {message: 'D — no x label prints a raw ISO date'}).toEqual([]);
    await expect.soft.poll(async () => duplicatedLabelTexts(await ladderSnapshot(host)), {message: 'A — no two consecutive x labels, in bucket order, print the same text (a day number may come back in another month, never next to itself)'}).toEqual([]);
    await expect.soft.poll(async () => labelsOutsideCanvas(await ladderSnapshot(host)), {message: 'E — every corner of every x label glyph lies inside the canvas [0, W] × [0, H]'}).toEqual([]);
    await expect.soft.poll(async () => overlappingLabels(await ladderSnapshot(host)), {message: 'G — no two consecutive x labels overlap: some edge normal separates their oriented glyph rectangles, within 0.5px'}).toEqual([]);
    await expect.soft.poll(async () => labelRotationBreaks(await ladderSnapshot(host)), {message: 'R — every x label has one common rotation: 0° when all fit horizontally, 45° when any does not'}).toEqual([]);
    await expect.soft.poll(async () => unlabelledVisibleBuckets(await ladderSnapshot(host)), {message: 'H — horizontal labels are never thinned: every bucket in the visible extent paints its label (thinning only at 45°)'}).toEqual([]);
}

/** The E1(d) check: a slot wide enough to carry a separator (hard, CANDLE_MIN_SLOT_PX = 8), then B. */
async function expectBucketSeparators(host: Locator, n: number): Promise<void> {
    await expect.poll(async () => slotWidth(await ladderSnapshot(host), n), {message: `precondition: one of the ${n} bucket slots is at least 8px wide`}).toBeGreaterThanOrEqual(8);
    await expect.soft.poll(async () => bucketsWithoutSeparator(await ladderSnapshot(host), n), {message: 'B — every bucket has a split line on its left edge'}).toEqual([]);
}

test.describe('GrowthChart ladder x axis (S7)', () => {
    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
    });

    for (const {rung} of LADDER_E1_CASES) {
        test(`S7-E1-${rung} candles at 1440px close each bucket on the last served day of its calendar period and draw the axis as a ladder`, async ({page}) => {
            // A window change, a lazy candle fetch and a rung switch against a backend that
            // runs FIFO at report time, then soft polls that each run their full timeout
            // while the axis is wrong: more than one interaction's budget.
            test.setTimeout(60_000);
            const {host, served, today, buckets, partial} = await openCalendarLadder(page, {submode: 'candles', rung});
            const n = buckets.length;
            const partialList = `[${[...partial].join(', ')}]`;
            logLadder(`E1-${rung}`, await ladderSnapshot(host), served, rung, today);

            // (a) The closings, derived from the served days and the calendar. On a day when the
            // old day runs would close on the same days (at 1w, a Sunday) C holds under both
            // rules; the oracle is still the calendar's, and other days tell the two apart.
            await expect.soft
                .poll(async () => (await ladderSnapshot(host)).xData, {message: `C — the ${rung} buckets are calendar periods (${buckets[0].start} → ${buckets.at(-1)?.end}): category i closes on the last served day of period i, the last on the last served day`})
                .toEqual(buckets.map((bucket) => bucket.closing));
            // (c) What the axis paints.
            await expectLadderLabels(host);
            // (d) A separator on every bucket, where the slot is wide enough to carry one.
            await expectBucketSeparators(host, n);
            // (b) Last, behind its own precondition: P judges drawn candles, so the buckets it
            // speaks of must draw one — the period in progress, which must stay opaque, and
            // every partial period, which must not.
            const judged = [...partial, n - 1];
            await expect
                .poll(
                    async () => {
                        const drawn = new Set(drawnItems(await ladderSnapshot(host), 'candlestick').map((item) => item.raw));
                        return judged.filter((index) => !drawn.has(index));
                    },
                    {message: `precondition: the period in progress (#${n - 1}) and the partial periods ${partialList} each draw a candle`},
                )
                .toEqual([]);
            await expect.soft.poll(async () => partialMarkingBreaks(await ladderSnapshot(host), 'candlestick', partial), {message: `P — a candle is translucent exactly when its period is partial (${partialList}), never the period in progress (#${n - 1}); element and visual alike`}).toEqual([]);
        });
    }

    test('S7-E2 income at 1440px sits on the same calendar ladder, each bar its share of the bucket slot', async ({page}) => {
        // E1's budget, plus a zoom and its redraw.
        test.setTimeout(60_000);
        const {host, served, today, buckets, partial} = await openCalendarLadder(page, {submode: 'income', rung: '1m'});
        const n = buckets.length;
        logLadder('E2 before-zoom', await ladderSnapshot(host), served, '1m', today);

        // One axis for both submodes: a bucket is a category, so a label is keyed by a
        // bucket index, never by a timestamp.
        await expect.soft.poll(async () => categoryAxisFacts(await ladderSnapshot(host), n), {message: 'T — Income sits on a category axis: type category, every label id a bucket index below n'}).toEqual({xType: 'category', foreignLabelIds: []});
        await expect.soft
            .poll(async () => (await ladderSnapshot(host)).xData, {message: `C — the 1m Income buckets are calendar months (${buckets[0].start} → ${buckets.at(-1)?.end}): category i closes on the last served day of month i, the last on the last served day`})
            .toEqual(buckets.map((bucket) => bucket.closing));
        await expectLadderLabels(host);
        await expectBucketSeparators(host, n);

        // A width check needs a sample: three drawn bars is a floor, not a count.
        await expect.poll(async () => drawnItems(await ladderSnapshot(host), 'bar').length, {message: 'precondition: at least three Income bars are drawn'}).toBeGreaterThanOrEqual(3);
        await expect.soft.poll(async () => offShareBars(await ladderSnapshot(host), n), {message: `W — every drawn Income bar is ${INCOME_BAR_SHARE_OF_SLOT.toFixed(5)} of its bucket slot (30% of the slot between buckets, 10% of a bar between columns), within 0.5px`}).toEqual([]);

        // On a band axis a category window snaps to whole buckets, so a zoom that rounds to
        // the full index range changes nothing; on a time axis every bar widens.
        expect({lo: Math.round(0.03 * (n - 1)), hi: Math.round(0.97 * (n - 1))}, `precondition: at n = ${n} a 3–97% window rounds to the full bucket range`).toEqual({lo: 0, hi: n - 1});
        const widthsBefore = barWidthSet(await ladderSnapshot(host));
        const rendersBefore = await chartRenders(host);
        await dispatchZoom(host, 3, 97);
        await expect.poll(() => chartRenders(host), {timeout: 15_000, message: 'precondition: the 3–97% zoom redraws the chart'}).toBeGreaterThan(rendersBefore);
        await expect.soft
            .poll(
                async () => {
                    const snap = await ladderSnapshot(host);
                    return {widths: barWidthSet(snap), start: snap.zoom.start, end: snap.zoom.end};
                },
                {message: 'Z — a 3–97% zoom snaps to whole buckets: the full range, every bar width unchanged'},
            )
            .toEqual({widths: widthsBefore, start: 3, end: 97});
        logLadder('E2 after-zoom', await ladderSnapshot(host), served, '1m', today);

        // Every bar series, drawn elements only: a period with no flows draws no bar, and an
        // absent bar has no opacity to judge — the digests say which buckets drew anything.
        await expect.soft
            .poll(async () => partialMarkingBreaks(await ladderSnapshot(host), 'bar', partial), {message: `P — a bucket draws translucent bars exactly when its month is partial ([${[...partial].join(', ')}]), never the month in progress (#${n - 1}); element and visual alike`})
            .toEqual([]);
    });

    test('S7-E3 a candles zoom survives the privacy redraw', async ({page}) => {
        // A window change, a lazy candle fetch, a zoom and a privacy redraw, each awaited.
        test.setTimeout(60_000);
        const span = 30;
        const {host, served} = await openLadder(page, {viewport: LADDER_DESKTOP, submode: 'candles', rung: '1m'});
        const n = Math.ceil(served.length / span);
        const i50 = Math.round(0.5 * (n - 1));
        // The zoom as the user left it, read as a bucket window: its first bucket, its end,
        // and the extent the category scale actually shows.
        const zoomed = {index: i50, end: 100, extent: [i50, n - 1]};

        try {
            const rendersBefore = await chartRenders(host);
            await dispatchZoom(host, 50, 100);
            await expect.poll(() => chartRenders(host), {timeout: 15_000, message: 'precondition: the 50–100% zoom redraws the chart'}).toBeGreaterThan(rendersBefore);
            await expect.poll(async () => zoomState(await ladderSnapshot(host), n), {message: 'precondition: the zoom shows the second half of the buckets'}).toEqual(zoomed);
            logLadder('E3 zoomed', await ladderSnapshot(host), served, span);

            // The masked amount axis proves the redraw happened, and under privacy: without
            // it, Z could read the frame from before the redraw and pass on it.
            await setPrivacy(page, true, host);
            await expect.poll(() => axisLabels(host, 'yAxis', [20_000, -5_000, 0]), {message: 'precondition: the chart redrew under privacy, its amount axis masked'}).toEqual(AXIS_MASKED);
            await expect.soft.poll(async () => zoomState(await ladderSnapshot(host), n), {message: 'Z — the 50–100% zoom survives the privacy redraw'}).toEqual(zoomed);
            logLadder('E3 after-privacy', await ladderSnapshot(host), served, span);
        } finally {
            await restorePrivacyOff(page);
        }
    });

    test('S7-phone candles at 375px keep the ladder labels readable', async ({page}) => {
        // E1's opening at phone width, and only the label checks: a narrow plot breaks
        // the labels first.
        test.setTimeout(60_000);
        const span = 30;
        const {host, served} = await openLadder(page, {viewport: LADDER_PHONE, submode: 'candles', rung: '1m'});
        logLadder('phone', await ladderSnapshot(host), served, span);
        await expectLadderLabels(host);
    });

    test('S7-E4 a sparse zoomed 1d window draws its one month edge where the month starts', async ({page}) => {
        // A window change, a lazy candle fetch, a privacy redraw and a zoom, each awaited,
        // then a soft poll that runs its full timeout while the axis is wrong.
        test.setTimeout(60_000);
        // Set once `openLadder` returns: before that there is no chart to take evidence from.
        let opened: Awaited<ReturnType<typeof openLadder>> | undefined;

        // The `try` holds `openLadder` because privacy goes on inside it (LADDER_E4_PHONE says
        // why), so privacy ends off whatever fails after that, the rung precondition included.
        try {
            opened = await openLadder(page, {viewport: LADDER_E4_PHONE, preset: '3m', submode: 'candles', rung: '1d', privacy: true});
            const {chart, host, served} = opened;
            // At 1d a bucket is one served day: the closings are the served days, n of them.
            const {F, n, pick} = monthEdgeWindow(served);
            expect(pick, `precondition: a strict sub-window of the served days holds exactly one 1st, not on its first day, over at least 41 days — F = ${JSON.stringify(F)}, n = ${n}`).not.toBeNull();
            const {m, vs, ve, count} = pick!;

            expect(
                served.slice(vs, ve + 1).filter((date) => date.endsWith('-01')),
                `precondition: served[${vs}..${ve}] holds exactly one 1st, served[${m}]`,
            ).toEqual([served[m]]);
            expect(served[vs].endsWith('-01'), `precondition: the window's first day, ${served[vs]}, is not a 1st`).toBe(false);

            // OrdinalScale.parse rounds a percent back to a bucket index, so the x scale
            // shows exactly [vs, ve].
            const rendersBefore = await chartRenders(host);
            await dispatchZoom(host, (vs / (n - 1)) * 100, (ve / (n - 1)) * 100);
            await expect.poll(() => chartRenders(host), {timeout: 15_000, message: `precondition: the [${vs}, ${ve}] zoom redraws the chart`}).toBeGreaterThan(rendersBefore);
            await expect.poll(async () => (await ladderSnapshot(host)).extent, {message: `precondition: the x scale shows exactly buckets [${vs}, ${ve}]`}).toEqual([vs, ve]);
            expect((await ladderSnapshot(host)).xData?.length, `precondition: the category data still holds all ${n} served days`).toBe(n);
            await expect(chart.getByTestId('growth-candle-width-1d')).toHaveAttribute('aria-pressed', 'true');
            // The visible slot: the plot is shared by the `count` buckets in view, not all n.
            await expect
                .poll(
                    async () => {
                        const {plot} = await ladderSnapshot(host);
                        return plot ? plot.width / count : Infinity;
                    },
                    {message: `precondition: one of the ${count} visible bucket slots is below 8px, the sparse ladder`},
                )
                .toBeLessThan(8);

            // The fix may render twice (the zoom, then an x-axis refresh): a poll, not a read.
            await expect.soft
                .poll(async () => monthEdgeBreaks(await ladderSnapshot(host), vs, m, count), {
                    message: `M — a sparse zoomed window holding one 1st (${served[m]}) draws exactly one interior split line, on the left edge of the bucket that holds the 1st`,
                })
                .toEqual([]);
        } finally {
            try {
                // The evidence, however the checks above ended, read while privacy is still
                // on: the plot logged is the masked one the checks measured.
                if (opened) {
                    const {F, n, pick} = monthEdgeWindow(opened.served);
                    const snap = await ladderSnapshot(opened.host);
                    console.log('[S7] E4 window ' + JSON.stringify({F, n, vs: pick?.vs, ve: pick?.ve, m: pick?.m, count: pick?.count, slot: snap.plot && pick ? round2(snap.plot.width / pick.count) : null}));
                    logLadder('E4 zoomed', snap, opened.served, 1);
                }
            } finally {
                await restorePrivacyOff(page);
            }
        }
    });

    test('S7-E5 income 3m at 1440px stays horizontal and labels every quarter', async ({page}) => {
        // E2's opening on the quarter rung, then soft polls that each run their full timeout
        // while the axis is wrong: more than one interaction's budget.
        test.setTimeout(60_000);
        const {host, served} = await openLadder(page, {viewport: LADDER_DESKTOP, submode: 'income', rung: '3m'});
        logLadder('E5', await ladderSnapshot(host), served, '3m', await pageToday(page));

        // The guard behind H: four or five quarters on a plot of about 573px leave every label
        // room to lie flat, so the axis must neither rotate nor, flat, skip a quarter. Hard,
        // because at 45° H holds by construction and would pass without judging a bucket.
        await expect.poll(async () => commonLabelDegrees(await ladderSnapshot(host)), {message: 'precondition: at 1440px the 3m Income labels lie flat (0°), so H judges every visible quarter'}).toBe(0);
        await expectLadderLabels(host);
    });
});

/**
 * S9 — the synthetic-candles caption at phone width.
 *
 * The caption is the mandatory disclosure that the candles are synthetic. At
 * phone width it must neither wrap (one line, the short register) nor be cut
 * silently: it scrolls, and `scrollOnOverflow` publishes that it does with
 * `data-overflowing="true"`, reduced motion or not. The short caption is 70–80
 * characters in all four locales against ~294px available at 375px (measured
 * in S6: scrollWidth 408 > clientWidth 294), so it overflows in every language —
 * the assertion rests on geometry, not on a translated string.
 *
 * `setViewportSize` inside the test, as the F1 guard above does, so the case is
 * the same on every project it runs under.
 */
test.describe('GrowthChart candles caption at phone width (S9)', () => {
    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
    });

    test('the synthetic-candles caption stays on one line and scrolls where it does not fit', async ({page}) => {
        test.setTimeout(60_000);
        await page.setViewportSize({width: 375, height: 800});
        const chart = await openGrowthChart(page);
        await selectGrowthMode(chart, 'pnl');
        await selectSubmode(chart, 'candles');

        const caption = chart.getByTestId('growth-pnl-candles-hypothetical-label');
        await expect(caption).toBeVisible({timeout: 10_000});
        await expect(caption, 'one line: the caption never wraps').toHaveCSS('white-space', 'nowrap');
        await expect(caption, 'at 375px it does not fit, and says so').toHaveAttribute('data-overflowing', 'true', {timeout: 10_000});
    });
});

/**
 * D8 — the display-currency menu offers only currencies the user can convert to.
 *
 * With `configuredOnly` the menu keeps what fxRoutesStore calls reachable, plus the current
 * value and the default currency. Syncing a chain stores the composed rate of its own pair and
 * nothing else, so the currency a chain passes through is not convertible: offering it lets the
 * user pick a currency every amount then fails to convert to. It becomes convertible — and is
 * offered — once it is an endpoint of a configured pair of its own.
 *
 * The route list is this page's own: GET /fx/providers/routes is stubbed with complete read
 * items, validated against the generated schema (the response model forbids extra fields). NOK
 * is the intermediate because it is neither the default currency nor the selector's value, both
 * of which the menu keeps whatever the routes say. Nothing is written.
 */
test.describe('Dashboard display currency menu (D8)', () => {
    type RouteStep = {from: string; to: string; provider: string};

    /** One configured route as GET /fx/providers/routes returns it (FXConversionRouteReadItem). */
    function routeItem(base: string, quote: string, chainSteps: RouteStep[]) {
        return {
            base,
            quote,
            priority: 1,
            chain_steps: chainSteps,
            is_chain: chainSteps.length > 1,
            providers_used: [...new Set(chainSteps.map((step) => step.provider))].sort(),
        };
    }

    /** EUR-USD is configured, and reached through NOK: NOK is a leg, not an endpoint. */
    const EUR_USD_VIA_NOK = routeItem('EUR', 'USD', [
        {from: 'EUR', to: 'NOK', provider: 'ECB'},
        {from: 'NOK', to: 'USD', provider: 'FED'},
    ]);
    /** A configured pair of its own whose endpoint is the chain's intermediate. */
    const NOK_SEK_DIRECT = routeItem('NOK', 'SEK', [{from: 'NOK', to: 'SEK', provider: 'ECB'}]);

    /** Serve `items` as the only configured routes, load the dashboard fresh, and open its currency menu. */
    async function openDisplayCurrencyMenu(page: Page, items: Array<ReturnType<typeof routeItem>>): Promise<Locator> {
        const body = {items};
        schemas.FXConversionRoutesResponse.parse(body);
        let served = 0;
        await page.route('**/api/v1/fx/providers/routes*', async (route) => {
            if (route.request().method() !== 'GET') {
                await route.fallback();
                return;
            }
            served += 1;
            await route.fulfill({json: body});
        });
        // A fresh document: fxRoutesStore is module state, so only this load can fill it.
        await page.goto('/dashboard');
        const dashboard = page.getByTestId('dashboard-page');
        await expect(dashboard).toBeVisible({timeout: 15_000});
        await waitForSettled(dashboard, 30_000);
        await expect.poll(() => served, {message: "the menu reads this page's routes"}).toBeGreaterThan(0);

        const menu = page.getByTestId('dashboard-target-currency');
        const trigger = page.getByTestId('dashboard-target-currency-trigger');
        await expect(trigger).toBeVisible({timeout: 10_000});
        await trigger.click();
        return menu;
    }

    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
    });

    test('a chain route offers its two endpoints, never the currency it passes through', async ({page}) => {
        try {
            const menu = await openDisplayCurrencyMenu(page, [EUR_USD_VIA_NOK]);
            // Presence first: USD can only come from the routes, so this is the loaded list.
            await expect(menu.getByTestId('search-select-option-USD')).toBeVisible({timeout: 10_000});
            await expect(menu.getByTestId('search-select-option-NOK')).toHaveCount(0);
        } finally {
            await page.unrouteAll({behavior: 'ignoreErrors'});
        }
    });

    test('the intermediate is offered once it is an endpoint of a configured pair of its own', async ({page}) => {
        try {
            const menu = await openDisplayCurrencyMenu(page, [EUR_USD_VIA_NOK, NOK_SEK_DIRECT]);
            await expect(menu.getByTestId('search-select-option-USD')).toBeVisible({timeout: 10_000});
            await expect(menu.getByTestId('search-select-option-NOK')).toBeVisible();
            await expect(menu.getByTestId('search-select-option-SEK')).toBeVisible();
        } finally {
            await page.unrouteAll({behavior: 'ignoreErrors'});
        }
    });
});

/**
 * Dashboard, the return chart of the positions (Y5-2, #48) — on REAL data.
 *
 * What is proven here and nowhere else: the page, the generated client and the backend agree on
 * `POST /portfolio/positions-series`. Nothing is stubbed (but the one failure of the last test): the
 * rows come from the live holdings table, the answer from the engine, and every check reads the
 * request the page actually sent and the answer it actually got.
 *
 * Shared-DB rules: no row is named, no count is assumed — the rows ticked are read off the table,
 * each is checked against the answer (`key.asset_id`) and the ones the chart draws are computed from
 * that same answer, never from a literal. Each test owns its browser context, so the chart view
 * (user storage) starts at its default; the tests write nothing to the database.
 *
 * Ids: a table row is `{assetId}-{brokerId}` (`0` for an asset summed over brokers), and the chart's
 * legend entry `positions-chart-legend-{id}` carries the same id.
 */
const POSITIONS_SERIES_PATH = '/api/v1/portfolio/positions-series';
const REPORT_API_PATH = '/api/v1/portfolio/report';

type SeriesKey = {asset_id: number; broker_id?: number | null};
type SeriesBody = {positions: SeriesKey[]; broker_ids?: number[]; date_range?: {start?: string; end?: string}; target_currency?: string};
type SeriesPoint = {pnl?: string | null; pnl_percent?: string | null};
type SeriesEntry = {key: SeriesKey; points?: SeriesPoint[]};
type SeriesAnswer = {currency?: string; series?: SeriesEntry[]};
type SeriesCall = {body: SeriesBody; status: number; json: SeriesAnswer | null};

/** What the page sent to the series endpoint, and what came back, in order. */
interface SeriesTraffic {
    sent: SeriesBody[];
    answered: SeriesCall[];
}

/** The chart id of a position key — the table's row id, `makePositionKey`'s format. */
function lineIdOf(key: SeriesKey): string {
    return `${key.asset_id}-${key.broker_id ?? 0}`;
}

/** Every request to the series endpoint, and every answer to one (status and body, read when it lands). */
function recordSeriesTraffic(page: Page): SeriesTraffic {
    const traffic: SeriesTraffic = {sent: [], answered: []};
    page.on('request', (request) => {
        if (request.method() === 'POST' && new URL(request.url()).pathname === POSITIONS_SERIES_PATH) traffic.sent.push(request.postDataJSON() as SeriesBody);
    });
    page.on('response', async (response) => {
        const request = response.request();
        if (request.method() !== 'POST' || new URL(response.url()).pathname !== POSITIONS_SERIES_PATH) return;
        const json = await response.json().catch(() => null);
        traffic.answered.push({body: request.postDataJSON() as SeriesBody, status: response.status(), json: json as SeriesAnswer | null});
    });
    return traffic;
}

/** The answered calls asking for `lineId`, as a count: the number `expect.poll` watches. */
function answeredFor(traffic: SeriesTraffic, lineId: string, match: (call: SeriesCall) => boolean = () => true): SeriesCall[] {
    return traffic.answered.filter((call) => call.body.positions.some((key) => lineIdOf(key) === lineId) && match(call));
}

/** The series of `lineId` in an answer. */
function seriesOf(call: SeriesCall, lineId: string): SeriesEntry | undefined {
    return call.json?.series?.find((entry) => lineIdOf(entry.key) === lineId);
}

/** Whether the answer gives `lineId` a point to draw in a view — the chart draws a line only with one known value. */
function drawableIn(call: SeriesCall, lineId: string, view: 'absolute' | 'percentage'): boolean {
    const field = view === 'absolute' ? 'pnl' : 'pnl_percent';
    return (seriesOf(call, lineId)?.points ?? []).some((point) => point[field] !== null && point[field] !== undefined);
}

/** The rows of the holdings table the chart can be asked about: `{assetId}-{brokerId}`, in table order. */
async function holdingRowIds(page: Page): Promise<string[]> {
    const table = page.getByTestId('exposure-table');
    await expect.poll(() => table.locator('tbody tr[data-row-id]').count(), {message: 'the holdings table lists no position: check populate_mock_data.py', timeout: 15_000}).toBeGreaterThan(0);
    const ids = await table.locator('tbody tr[data-row-id]').evaluateAll((rows) => rows.map((row) => row.getAttribute('data-row-id') ?? ''));
    return ids.filter((id) => /^\d+-\d+$/.test(id));
}

/** Holdings × table, settled, with the chart under it: the view a user ticks rows in. */
async function openHoldingsChart(page: Page): Promise<Locator> {
    await openPositionsTab(page);
    // Both controls are setters, not toggles: whatever this context remembers.
    await page.getByTestId('positions-toggle-holdings').click();
    await page.getByTestId('positions-toggle-table').click();
    await expect(page.getByTestId('exposure-table')).toBeVisible({timeout: 15_000});
    const chart = page.getByTestId('positions-return-chart');
    await expect(chart, 'the return chart sits under the holdings table').toBeVisible({timeout: 15_000});
    return chart;
}

/** Tick (or untick) a row through its own box, and wait for the box to say so. */
async function setRowTicked(page: Page, rowId: string, ticked: boolean): Promise<void> {
    const box = page.getByTestId(`dt-row-checkbox-${rowId}`);
    const state = ticked ? 'checked' : 'unchecked';
    if ((await box.getAttribute('data-state')) !== state) await box.click();
    await expect(box).toHaveAttribute('data-state', state);
}

async function lineCount(chart: Locator): Promise<number> {
    return Number((await chart.getAttribute('data-line-count')) ?? '-1');
}

test.describe('Dashboard: the return chart of the positions on real data (Y5-2, #48)', () => {
    test.describe.configure({timeout: 120_000});

    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
    });

    test('a row of the Holdings or of the Period table, under the mouse or the keyboard’s focus, lights its line and its slice', async ({page}) => {
        const chart = await openHoldingsChart(page);
        const [held] = await holdingRowIds(page);
        const [assetId, brokerId] = held.split('-');
        const section = page.getByTestId('positions-chart-section');
        const litLine = chart.getByTestId('positions-chart-canvas');
        const litSlice = section.getByTestId('allocation-now-chart').locator('[data-pointed]');

        // Holdings: the ticked row under the mouse.
        await setRowTicked(page, held, true);
        await expect(page.getByTestId(`positions-chart-legend-${held}`), 'its line is drawn').toBeVisible({timeout: 30_000});
        await page.locator(`tr[data-row-id="${held}"]`).hover();
        await expect(litLine).toHaveAttribute('data-pointed-line', held);
        await expect(litSlice).toHaveAttribute('data-pointed', assetId);
        await page.getByTestId('positions-header').hover();
        await expect(litSlice).toHaveCount(0);

        // Period: the same row of the other table, ticked already.
        await page.getByTestId('positions-toggle-performance').click();
        // A row summed over its brokers (broker 0 in the Holdings ids) is `all` in the Period table.
        const rowId = `pos-${brokerId === '0' ? 'all' : brokerId}-${assetId}`;
        await expect(page.getByTestId(`dt-row-checkbox-${rowId}`), 'the held position has a row in the Period table').toBeVisible({timeout: 30_000});
        await setRowTicked(page, rowId, true);
        await expect(page.getByTestId(`positions-chart-legend-${held}`), 'its line is drawn').toBeVisible({timeout: 30_000});

        const row = page.locator(`tr[data-row-id="${rowId}"]`);
        await row.hover();
        await expect(litLine).toHaveAttribute('data-pointed-line', held);
        await expect(litSlice).toHaveAttribute('data-pointed', assetId);

        await page.getByTestId('positions-header').hover();
        await expect(litLine).not.toHaveAttribute('data-pointed-line', /./);
        await expect(litSlice).toHaveCount(0);

        // The keyboard: leave the row's box and come back to it with Tab, so the focus shows.
        await page.getByTestId(`dt-row-checkbox-${rowId}`).focus();
        await page.keyboard.press('Shift+Tab');
        await page.keyboard.press('Tab');
        await expect(litLine).toHaveAttribute('data-pointed-line', held);
        await expect(litSlice).toHaveAttribute('data-pointed', assetId);
    });

    test('ticking rows asks the series of exactly those positions, draws a line each, and Abs/% keep the lines', async ({page}) => {
        const traffic = recordSeriesTraffic(page);
        const chart = await openHoldingsChart(page);
        const rowIds = await holdingRowIds(page);
        if (rowIds.length < 2) throw new Error(`The holdings table has ${rowIds.length} position row(s): two are needed to tick two. Check populate_mock_data.py. (rows: ${rowIds.join(', ')})`);
        const [first, second] = rowIds;
        const firstAsset = Number(first.split('-')[0]);
        const lineOf = (id: string) => page.getByTestId(`positions-chart-legend-${id}`);

        // Nothing ticked yet: nothing asked, and the portfolio's own line (the Dashboard's history) is the chart.
        expect(traffic.sent, 'the page asked for a series before any row was ticked').toEqual([]);
        await expect(chart).toHaveAttribute('data-view', 'percentage');
        const baseline = await lineCount(chart);
        await expect(lineOf('portfolio'), 'the portfolio line is in the legend before any row is ticked').toBeVisible();

        // 1. One row: one request, for that position; the answer is 200 and holds its series.
        await setRowTicked(page, first, true);
        await expect.poll(() => answeredFor(traffic, first).length, {message: `no answer to the series request of ${first}`, timeout: 30_000}).toBeGreaterThan(0);
        const call1 = answeredFor(traffic, first)[0];
        expect(call1.status, 'POST /portfolio/positions-series').toBe(200);
        expect(call1.body.positions.map(lineIdOf), 'the request asks exactly the ticked position').toEqual([first]);
        expect(call1.body.positions[0].asset_id).toBe(firstAsset);
        const series1 = seriesOf(call1, first);
        expect(series1, `the answer holds the series of ${first}`).toBeDefined();
        expect(series1!.key.asset_id, 'the series is the ticked row’s asset').toBe(firstAsset);
        for (const view of ['percentage', 'absolute'] as const) {
            expect(drawableIn(call1, first, view), `the series of ${first} has no known point in the ${view} view: the chart cannot draw it (check the mock data)`).toBe(true);
        }

        await expect(chart).toHaveAttribute('data-state', 'ready', {timeout: 30_000});
        await expect(lineOf(first), 'a legend entry for the ticked row').toBeVisible();
        await expect(lineOf('portfolio'), 'and the portfolio line is still there').toBeVisible();
        await expect(chart).toHaveAttribute('data-line-count', String(baseline + 1));
        await expect(page.getByTestId('positions-chart-canvas')).toHaveAttribute('data-chart-ready', 'true', {timeout: 15_000});

        // 2. A second row: the next request carries both positions.
        await setRowTicked(page, second, true);
        await expect.poll(() => answeredFor(traffic, second, (call) => call.body.positions.length === 2).length, {message: `no answer to a series request with both ${first} and ${second}`, timeout: 30_000}).toBeGreaterThan(0);
        const call2 = answeredFor(traffic, second, (call) => call.body.positions.length === 2)[0];
        expect(call2.status).toBe(200);
        expect(call2.body.positions.map(lineIdOf).sort(), 'the request carries both keys').toEqual([first, second].sort());
        expect(drawableIn(call2, second, 'percentage') && drawableIn(call2, second, 'absolute'), `the series of ${second} has no known point to draw (check the mock data)`).toBe(true);
        await expect(chart).toHaveAttribute('data-state', 'ready', {timeout: 30_000});
        await expect(lineOf(second)).toBeVisible();
        await expect(lineOf(first)).toBeVisible();
        await expect(chart).toHaveAttribute('data-line-count', String(baseline + 2));

        // 3. Unticking the second drops its entry and its line; what is already on screen answers the first, so nothing is asked.
        const sentBefore = traffic.sent.length;
        await setRowTicked(page, second, false);
        await expect(lineOf(second), 'the unticked row leaves the legend').toHaveCount(0);
        await expect(lineOf(first)).toBeVisible();
        await expect(chart).toHaveAttribute('data-line-count', String(baseline + 1));
        expect(traffic.sent.length, 'unticking asked the series again although the answer on screen covers the rest').toBe(sentBefore);

        // 4. Abs / %: the view changes, the lines do not (same answer, another reading of it), and nothing is asked.
        await page.getByTestId('positions-chart-view-absolute').click();
        await expect(chart).toHaveAttribute('data-view', 'absolute');
        await expect(chart).toHaveAttribute('data-state', 'ready');
        await expect(lineOf(first)).toBeVisible();
        await expect(lineOf('portfolio')).toBeVisible();
        await expect(chart).toHaveAttribute('data-line-count', String(baseline + 1));
        await page.getByTestId('positions-chart-view-percentage').click();
        await expect(chart).toHaveAttribute('data-view', 'percentage');
        await expect(lineOf(first)).toBeVisible();
        await expect(chart).toHaveAttribute('data-line-count', String(baseline + 1));
        expect(traffic.sent.length, 'a change of view asked the series again').toBe(sentBefore);

        // 5. Unticking the last row leaves the portfolio line alone.
        await setRowTicked(page, first, false);
        await expect(lineOf(first)).toHaveCount(0);
        await expect(chart).toHaveAttribute('data-line-count', String(baseline));
    });

    test('a change of period or of currency asks the series again, for the same positions', async ({page}) => {
        const traffic = recordSeriesTraffic(page);
        const chart = await openHoldingsChart(page);
        const [rowId] = await holdingRowIds(page);
        if (!rowId) throw new Error('The holdings table has no position row: check populate_mock_data.py');
        const lineOf = page.getByTestId(`positions-chart-legend-${rowId}`);

        await setRowTicked(page, rowId, true);
        await expect.poll(() => answeredFor(traffic, rowId).length, {message: `no answer to the series request of ${rowId}`, timeout: 30_000}).toBeGreaterThan(0);
        const opening = answeredFor(traffic, rowId)[0];
        expect(opening.status).toBe(200);
        await expect(chart).toHaveAttribute('data-state', 'ready', {timeout: 30_000});
        await expect(lineOf).toBeVisible();

        // Period: the Dashboard opens on 3M, so 6M is a change.
        const sixMonths = page.getByTestId('date-preset-6m');
        await expect(sixMonths, 'precondition: 6M is a change of period (the Dashboard opens on 3M)').toHaveAttribute('data-active', 'false');
        await sixMonths.click();
        await expect(sixMonths).toHaveAttribute('data-active', 'true');
        await expect
            .poll(() => answeredFor(traffic, rowId, (call) => JSON.stringify(call.body.date_range ?? null) !== JSON.stringify(opening.body.date_range ?? null)).length, {
                message: 'choosing 6M asked no series for another window',
                timeout: 30_000,
            })
            .toBeGreaterThan(0);
        const periodCall = answeredFor(traffic, rowId, (call) => JSON.stringify(call.body.date_range ?? null) !== JSON.stringify(opening.body.date_range ?? null))[0];
        expect(periodCall.status).toBe(200);
        expect(periodCall.body.positions.map(lineIdOf), 'the new window asks the same position').toEqual([rowId]);
        expect(periodCall.body.target_currency ?? null, 'a period change keeps the currency').toBe(opening.body.target_currency ?? null);
        // The page settles on the new window with the position still drawn.
        await waitForSettled(page.getByTestId('dashboard-page'), 30_000);
        await expect(chart).toHaveAttribute('data-state', 'ready', {timeout: 30_000});
        await expect(lineOf, 'the ticked row is still in the legend after the period moved').toBeVisible();

        // Currency: USD must be a change.
        const currency = page.getByTestId('dashboard-target-currency-trigger');
        await expect(currency, 'precondition: the Dashboard does not open in USD already').not.toContainText('USD');
        await currency.click();
        await page.getByTestId('dashboard-target-currency').getByTestId('search-select-option-USD').click();
        await optionsClosed(page);
        await expect(currency).toContainText('USD');
        await expect.poll(() => answeredFor(traffic, rowId, (call) => call.body.target_currency === 'USD').length, {message: 'choosing USD asked no series in USD', timeout: 30_000}).toBeGreaterThan(0);
        const currencyCall = answeredFor(traffic, rowId, (call) => call.body.target_currency === 'USD')[0];
        expect(currencyCall.status).toBe(200);
        expect(currencyCall.json?.currency, 'the answer is in the currency asked').toBe('USD');
        expect(currencyCall.body.positions.map(lineIdOf)).toEqual([rowId]);
        expect(JSON.stringify(currencyCall.body.date_range ?? null), 'a currency change keeps the 6M window').toBe(JSON.stringify(periodCall.body.date_range ?? null));
        await waitForSettled(page.getByTestId('dashboard-page'), 30_000);
        await expect(chart).toHaveAttribute('data-state', 'ready', {timeout: 30_000});
        await expect(lineOf, 'the ticked row is still in the legend after the currency moved').toBeVisible();
    });

    test('a failed series request shows the failure state, and ticking again without the fault recovers', async ({page}) => {
        const traffic = recordSeriesTraffic(page);
        let injected = 0;
        const fault = async (route: import('@playwright/test').Route) => {
            injected += 1;
            await route.fulfill({status: 500, contentType: 'application/json', body: JSON.stringify({detail: 'synthetic fault of the E2E: the series cannot be computed'})});
        };
        await page.route(`**${POSITIONS_SERIES_PATH}`, fault);
        try {
            const chart = await openHoldingsChart(page);
            const [rowId] = await holdingRowIds(page);
            if (!rowId) throw new Error('The holdings table has no position row: check populate_mock_data.py');
            const lineOf = page.getByTestId(`positions-chart-legend-${rowId}`);

            await setRowTicked(page, rowId, true);
            await expect.poll(() => injected, {message: 'the series request never reached the fault', timeout: 30_000}).toBe(1);
            await expect(page.getByTestId('positions-chart-failed'), 'a 500 shows the failure state').toBeVisible({timeout: 15_000});
            await expect(chart).toHaveAttribute('data-state', 'failed');
            await expect(page.getByTestId('positions-chart-skeleton')).toHaveCount(0);

            // The fault is gone. Unticking leaves nothing to fail, ticking again asks again.
            await page.unroute(`**${POSITIONS_SERIES_PATH}`, fault);
            await setRowTicked(page, rowId, false);
            await expect(page.getByTestId('positions-chart-failed'), 'with nothing ticked there is nothing that failed').toHaveCount(0);
            await setRowTicked(page, rowId, true);
            await expect.poll(() => traffic.answered.filter((call) => call.status === 200 && call.body.positions.some((key) => lineIdOf(key) === rowId)).length, {message: 'ticking again asked no series', timeout: 30_000}).toBeGreaterThan(0);
            await expect(chart).toHaveAttribute('data-state', 'ready', {timeout: 30_000});
            await expect(page.getByTestId('positions-chart-failed')).toHaveCount(0);
            await expect(lineOf, 'the position is drawn after the recovery').toBeVisible();
            expect(injected, 'the fault was served once only').toBe(1);
        } finally {
            await page.unrouteAll({behavior: 'ignoreErrors'});
        }
    });
});

/**
 * Dashboard, Allocation «By Asset» (Y5-2, #48) on real data.
 *
 * The pie of «now» is drawn from `summary.allocation_by_asset` (read here off the very reports the page
 * asked), and the history view from `allocation_history.asset`. The chart is a canvas: the instance every
 * allocation chart exposes as `__lfChart` is the only place to read what it drew. Nothing here assumes which
 * assets the portfolio holds: the arcs are compared with the report's own list.
 */
test.describe('Dashboard: Allocation by asset on real data (Y5-2, #48)', () => {
    test.describe.configure({timeout: 90_000});

    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
    });

    type AssetItem = {id?: number | null; value?: string | number | null};

    /** The ids of the assets the page's reports put in `summary.allocation_by_asset` with a positive share. */
    function recordHeldAssetIds(page: Page): Set<number> {
        const held = new Set<number>();
        page.on('response', async (response) => {
            if (response.request().method() !== 'POST' || new URL(response.url()).pathname !== REPORT_API_PATH) return;
            const json = (await response.json().catch(() => null)) as {summary?: {allocation_by_asset?: AssetItem[]}} | null;
            for (const item of json?.summary?.allocation_by_asset ?? []) {
                if (typeof item.id === 'number' && Number(item.value) > 0) held.add(item.id);
            }
        });
        return held;
    }

    /** The asset ids of the arcs the allocation pie drew, read off its ECharts instance. */
    async function pieAssetIds(panel: Locator): Promise<number[]> {
        return panel.evaluate((root) => {
            for (const node of Array.from(root.querySelectorAll('*'))) {
                // eslint-disable-next-line @typescript-eslint/no-explicit-any
                const chart = (node as any).__lfChart;
                if (!chart || chart.isDisposed?.()) continue;
                // eslint-disable-next-line @typescript-eslint/no-explicit-any
                const pies = ((chart.getOption().series as any[]) ?? []).filter((entry) => entry?.type === 'pie');
                if (pies.length === 0) continue;
                // eslint-disable-next-line @typescript-eslint/no-explicit-any
                return pies.flatMap((entry) => ((entry.data as any[]) ?? []).map((datum) => datum?.assetId)).filter((id) => typeof id === 'number') as number[];
            }
            return [];
        });
    }

    /** How many series the history chart draws. */
    async function historySeriesCount(history: Locator): Promise<number> {
        return history.evaluate((node) => {
            // eslint-disable-next-line @typescript-eslint/no-explicit-any
            const chart = (node as any).__lfChart;
            if (!chart || chart.isDisposed?.()) return 0;
            // eslint-disable-next-line @typescript-eslint/no-explicit-any
            return ((chart.getOption().series as any[]) ?? []).length;
        });
    }

    test('By Asset draws the pie of the assets held, switches to the history and back, and is remembered across a reload', async ({page}) => {
        const held = recordHeldAssetIds(page);
        await page.goto('/dashboard');
        await expect(page.getByTestId('dashboard-page')).toBeVisible({timeout: 15_000});
        await expect(page.getByTestId('dashboard-page')).toHaveAttribute('data-busy', 'false', {timeout: 30_000});
        const panel = page.getByTestId('allocation-panel');
        await expect(panel).toBeVisible({timeout: 15_000});

        // View and tab persist per user: select both, never assume a default.
        const nowView = page.getByTestId('allocation-view-now');
        await nowView.click();
        await expect(nowView).toHaveAttribute('aria-pressed', 'true');
        const assetTab = page.getByTestId('allocation-tab-asset');
        await assetTab.click();
        await expect(assetTab).toHaveAttribute('aria-pressed', 'true');

        // The pie is drawn: arcs that are assets, every one of them in the report's own list of holdings.
        await expect.poll(async () => (await pieAssetIds(panel)).length, {message: 'the By Asset pie drew no asset arc', timeout: 15_000}).toBeGreaterThan(0);
        expect(held.size, 'the report lists no asset with a positive share: the portfolio holds nothing (check populate_mock_data.py)').toBeGreaterThan(0);
        const drawn = await pieAssetIds(panel);
        expect(
            drawn.filter((id) => !held.has(id)),
            'arcs of assets the report does not hold',
        ).toEqual([]);
        expect(new Set(drawn).size, 'an asset has more than one arc').toBe(drawn.length);

        // History: the asset history chart draws, with at least a series.
        const history = page.getByTestId('allocation-history-chart');
        await page.getByTestId('allocation-view-history').click();
        await expect(page.getByTestId('allocation-view-history')).toHaveAttribute('aria-pressed', 'true');
        await expect(history).toBeVisible({timeout: 15_000});
        await expect(history).toHaveAttribute('data-chart-ready', 'true', {timeout: 15_000});
        await expect.poll(() => historySeriesCount(history), {message: 'the asset history drew no series', timeout: 15_000}).toBeGreaterThan(0);

        // Back to «now»: the history leaves, the pie draws again, the tab is still By Asset.
        await nowView.click();
        await expect(nowView).toHaveAttribute('aria-pressed', 'true');
        await expect(history).toBeHidden();
        await expect(assetTab).toHaveAttribute('aria-pressed', 'true');
        await expect.poll(async () => (await pieAssetIds(panel)).length, {message: 'the pie did not come back', timeout: 15_000}).toBeGreaterThan(0);

        // The dimension is the user's choice and lasts (user storage, written on click, as the other tabs).
        await page.reload();
        await expect(page.getByTestId('dashboard-page')).toHaveAttribute('data-busy', 'false', {timeout: 30_000});
        await expect(page.getByTestId('allocation-panel')).toBeVisible({timeout: 15_000});
        await expect(page.getByTestId('allocation-tab-asset'), 'the By Asset tab came back after a reload').toHaveAttribute('aria-pressed', 'true');
        await expect.poll(async () => (await pieAssetIds(page.getByTestId('allocation-panel'))).length, {message: 'after the reload the By Asset pie drew no asset arc', timeout: 15_000}).toBeGreaterThan(0);
    });
});

test.describe('Dashboard «All» period (FB-7)', () => {
    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
    });

    test('«All» asks the report for the whole history ("min"), never for a 2000 floor', async ({page}) => {
        const reports = await recordReports(page);
        await page.goto('/dashboard');
        await expect(page.getByTestId('dashboard-page')).toBeVisible({timeout: 15_000});
        await expect(page.getByTestId('dashboard-page')).toHaveAttribute('data-busy', 'false', {timeout: 30_000});

        const all = page.getByTestId('date-preset-max');
        await expect(all).toHaveAttribute('data-active', 'false');
        const callsBefore = reports.length;
        await all.click();
        await expect(all).toHaveAttribute('data-active', 'true');

        const startOf = (call: ReportCall) => (call.body.date_range as {start?: string} | undefined)?.start;
        await expect.poll(() => reports.slice(callsBefore).some((call) => startOf(call) === 'min'), {timeout: 30_000, message: 'picking «All» asks a report with the "min" sentinel'}).toBe(true);
        expect(
            reports.slice(callsBefore).filter((call) => startOf(call) === '2000-01-01'),
            'no report is asked from the 2000-01-01 floor: a history before 2000 would be cut',
        ).toHaveLength(0);
        await expect(page.getByTestId('dashboard-page')).toHaveAttribute('data-busy', 'false', {timeout: 30_000});

        // …and the backend answers from the first real movement, whatever its year: the answer starts on the date of the
        // earliest transaction the user can read. (The mock book has no 1850 row; a pre-2000 one needs a row in
        // `populate_mock_data.py`. The Vitest case pins the request, this pins what the backend makes of it.)
        const asked = reports.slice(callsBefore).find((call) => startOf(call) === 'min');
        const answeredFrom = (asked?.json?.range as {start?: string} | undefined)?.start;
        const response = await page.request.get('/api/v1/transactions');
        expect(response.ok(), 'the transactions list answers').toBe(true);
        const dates = ((await response.json()) as Array<{date: string}>).map((tx) => tx.date).sort();
        expect(dates.length, 'the seeded book has transactions').toBeGreaterThan(0);
        expect(answeredFrom, 'the «All» report starts on the first movement').toBe(dates[0]);
    });
});

// 66 TL-13b replaces the read-only premise of 77 SEL-B (Q-SEL-16): the Dashboard's Transactions tab now has the same writer
// as a broker's page, and its rows are those of the brokers the user owns (share above 0), so they have checkboxes, and
// ticking one opens the table's selection bar. Read-only: a row is ticked, nothing is written.
test.describe('Dashboard — the Transactions tab has checkboxes and a selection bar (66 TL-13b)', () => {
    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
    });

    test("the owner's rows have checkboxes; ticking one shows the selection bar counting it", async ({page}) => {
        await page.goto('/dashboard?tab=transazioni');
        const tab = page.getByTestId('dashboard-transactions-tab');
        const table = tab.getByTestId('tx-table');
        await expect(table.locator('tbody tr[data-row-id^="tx-"]').first(), 'the seeded book has rows on the Dashboard').toBeVisible({timeout: 30_000});
        await waitForSettled(page.getByTestId('dashboard-page'), 30_000);
        await expect(table.getByTestId('dt-select-header'), 'the table has its selection column').toBeVisible({timeout: 10_000});

        // Any main row the user can select: the kind is filtered first, then the one found is named by its own test id.
        const anyCheckbox = table.locator('[data-testid^="dt-row-checkbox-tx-"]');
        await expect(anyCheckbox.first(), "the owner's rows have checkboxes").toBeVisible({timeout: 10_000});
        const checkboxId = await anyCheckbox.first().getAttribute('data-testid');
        expect(checkboxId, 'the checkbox names its row').toMatch(/^dt-row-checkbox-tx-\d+$/);
        const checkbox = table.getByTestId(checkboxId!);
        await expect(checkbox).toHaveAttribute('data-state', 'unchecked');

        await checkbox.click();

        await expect(checkbox).toHaveAttribute('data-state', 'checked');
        await expect(table.getByTestId('selection-toolbar'), 'the selection bar counts the ticked row').toHaveAttribute('data-selected-count', '1', {timeout: 5_000});
    });
});

/**
 * The whole report of «Demo» (demo_year.py), as the guide's pictures and the public demo show it, against the schema the client
 * applies to every answer: a report it refuses reaches no card, and a section the schema no longer knows is dropped in silence.
 * Read only, on brokers nobody else can open.
 */
test.describe('The report of «Demo» with every section', () => {
    const SECTIONS = ['summary', 'history', 'allocation_history', 'breakdown', 'positions_contribution', 'broker_pnl_history', 'pnl_candles', 'income_history', 'cost_history', 'deposit_history', 'acquisition_funding', 'coupon_calendar'];

    test('is accepted by the client, fills every section, and each allocation adds up to 100 %', async ({page}) => {
        await login(page, TEST_DEMO);
        const response = await page.request.post('/api/v1/portfolio/report', {
            data: {date_range: {start: daysAgoIso(365), end: todayIso()}, ...Object.fromEntries(SECTIONS.map((section) => [`include_${section}`, true]))},
        });
        expect(response.ok(), `POST /portfolio/report answered HTTP ${response.status()}`).toBe(true);
        const parsed = schemas.PortfolioReportResponse.safeParse(await response.json());
        expect(parsed.success ? [] : parsed.error.issues.map(({code, path}) => `${code} at ${path.join('.')}`)).toEqual([]);

        type Slice = {value: string | null; amount: string};
        const report = parsed.data as unknown as {
            summary: {holdings: unknown[]; by_broker: unknown[]} & Record<'allocation_by_type' | 'allocation_by_sector' | 'allocation_by_geography', Slice[]>;
            history: unknown[];
            allocation_history: Record<'type' | 'sector' | 'geography', Array<{components: Slice[]}>>;
            positions_contribution: {positions: unknown[]; other_effects: unknown[]};
            pnl_candles: {points: unknown[]};
            income_history: {points: unknown[]};
            coupon_calendar: {bonds: unknown[]; months: unknown[]};
        };
        const {summary, history, allocation_history: days} = report;
        const filled = {
            holdings: summary.holdings,
            brokers: summary.by_broker,
            history,
            types: days.type,
            sectors: days.sector,
            countries: days.geography,
            positions: report.positions_contribution.positions,
            effects: report.positions_contribution.other_effects,
            candles: report.pnl_candles.points,
            income: report.income_history.points,
            bonds: report.coupon_calendar.bonds,
            months: report.coupon_calendar.months,
        };
        expect(
            Object.entries(filled).flatMap(([name, rows]) => (rows?.length > 0 ? [] : [name])),
            'sections missing or empty once the schema has read them',
        ).toEqual([]);

        // Each share is rounded to two decimals, so a list is off by half a hundredth per slice at most. One worth nothing has no shares.
        const lists = [summary.allocation_by_type, summary.allocation_by_sector, summary.allocation_by_geography, ...[...days.type, ...days.sector, ...days.geography].map(({components}) => components)];
        const worth = lists.filter((slices) => slices.some(({value}) => value !== null));
        expect(worth.length, 'no allocation has a share').toBeGreaterThan(3);
        const total = (slices: Slice[]) => slices.reduce((sum, {value}) => sum + Number(value ?? 0), 0);
        expect(worth.filter((slices) => Math.abs(total(slices) - 100) > 0.005 * slices.length + 1e-9).length, 'allocations whose shares do not add up to 100 %').toBe(0);
    });
});
