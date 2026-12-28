/**
 * What a visitor can do on each page of the public demo without typing: the steps of the recording's visits.
 *
 * A step is here because it asks the backend something new. A control that is missing fails the recording: its questions
 * would be missing from the demo, and nobody would know until a visitor pressed it.
 */
import type {Page} from '@playwright/test';
import type {DemoVisit} from './demoRecorder';

/** Who takes the steps: the recorder on the real app, or the visit of the finished site. */
export type Walk = Pick<DemoVisit, 'page' | 'step' | 'go' | 'press' | 'settle'>;

const DIMENSIONS = ['geography', 'type', 'asset', 'sector'];
/** The windows of the risk's curves, each one press away. */
const WINDOWS = ['3m', '6m', '1y', 'custom', 'period'];
const SHOCKS = ['global_risk_off', 'equity_crash', 'banking_crisis', 'european_union_shock'];

/** The first control whose test id begins so. */
const firstOf = (page: Page, prefix: string) => page.locator(`[data-testid^="${prefix}"]`).first();

/** The tabs the Dashboard and a broker's page have in common. */
async function portfolioTabs(visit: DemoVisit, tab: string, allocation: string): Promise<void> {
    const {page} = visit;
    for (const mode of ['pct', 'pnl']) await visit.press(`growth-toggle-${mode}`);
    for (const mode of ['candles', 'income', 'line']) await visit.press(`growth-pnl-submode-${mode}`);
    await visit.press('growth-toggle-eur');
    await visit.press(`${tab}-posizioni`);
    await firstOf(page, 'dt-row-checkbox-').click();
    await visit.settle();
    for (const view of ['absolute', 'rolling', 'percentage']) await visit.press(`positions-chart-view-${view}`);
    await visit.press('positions-toggle-performance');
    await visit.press(`${tab}-allocazione`);
    for (const dimension of DIMENSIONS) await visit.press(`${allocation}-results-dimension-${dimension}`);
}

const openRisk = async (visit: Walk, tab: string) => {
    await visit.press(tab);
    await visit.page.locator('[data-testid="risk-levels-panel"][data-busy="false"]').waitFor({timeout: 60_000});
};

/** The risk levels: an index, the four windows, and the three tools that wait for a press. */
async function riskTab(visit: DemoVisit, tab: string, benchmark: number): Promise<void> {
    const {page} = visit;
    await openRisk(visit, tab);
    for (const window of WINDOWS) await visit.press(`risk-l3-window-${window}`);
    await page.getByTestId('risk-l3-benchmark-select-trigger').click();
    await visit.press(`search-select-option-${benchmark}`);
    for (const window of WINDOWS) await visit.press(`risk-l3-window-${window}`);
    await visit.press('risk-level-4-toggle');
    for (const tool of ['replay', 'shock', 'simulation']) await visit.press(`risk-l4-add-${tool}`);
    for (const preset of SHOCKS) {
        await page.locator(`[data-testid="risk-shock-preset"][data-preset-id="${preset}"]`).click();
        await visit.settle();
    }
    await visit.press('risk-replay-run');
    await visit.press('risk-simulation-run');
}

export async function visitDashboard(visit: DemoVisit, benchmark: number): Promise<void> {
    await visit.go('dashboard', '/dashboard', 'dashboard-page');
    await portfolioTabs(visit, 'dashboard-tab', 'dashboard-allocation-tab');
    await visit.press('dashboard-tab-posizioni');
    for (const grouping of ['asset', 'broker']) await visit.press(`positions-grouping-${grouping}`);
    await riskTab(visit, 'dashboard-tab-risk', benchmark);
    await visit.press('dashboard-tab-transazioni');
}

/** The lots of one asset, with some of them ticked. */
export async function visitLots(visit: DemoVisit, asset: number): Promise<void> {
    await visit.go(`lots of ${asset}`, `/dashboard?tab=posizioni&asset=${asset}`, 'lots-analysis-panel');
}

export async function visitBroker(visit: DemoVisit, broker: number, benchmark: number): Promise<void> {
    await visit.go(`broker ${broker}`, `/brokers/${broker}`, 'broker-detail-page');
    await portfolioTabs(visit, 'broker-tab', 'broker-allocation-tab');
    await riskTab(visit, 'broker-tab-risk', benchmark);
    for (const tab of ['transazioni', 'info']) await visit.press(`broker-tab-${tab}`);
}

export async function visitLists(visit: DemoVisit): Promise<void> {
    await visit.go('brokers', '/brokers', 'brokers-page');
    await visit.go('transactions', '/transactions', 'transactions-page');
    await visit.go('assets', '/assets', 'assets-page');
    // The view of the prices is the cards': the list has columns in its place.
    for (const view of ['percentage', 'calendar-return', 'absolute']) await visit.press(`assets-global-view-${view}`);
    await visit.press('view-mode-list');
    await visit.press('assets-chart-settings-button');
    await visit.page.keyboard.press('Escape');
    await visit.go('rates', '/fx', 'fx-page');
    for (const view of ['percentage', 'calendar-return', 'absolute']) await visit.press(`fx-global-view-${view}`);
    await visit.press('fx-chart-settings-button');
    await visit.page.keyboard.press('Escape');
}

/** The administration's tabs of the settings: each one's address, and what says it is the one on screen. */
export const ADMIN_TABS: ReadonlyArray<[path: string, ready: string]> = [
    ['/settings/admin/global', 'global-settings-tab'],
    ['/settings/admin/users', 'users-tab'],
    ['/settings/admin/backup', 'backup-tab'],
    ['/settings/admin/email', 'email-tab'],
    ['/settings/admin/security', 'security-tab'],
];

/** The files and the settings, the administration's too: nothing in them follows the period or the currency. */
export async function visitSettings(visit: DemoVisit): Promise<void> {
    await visit.go('files', '/files', 'files-page');
    for (const tab of ['brim', 'static', 'backup']) await visit.press(`files-tab-${tab}`);
    for (const category of ['profile', 'preferences', 'plugins', 'about']) await visit.go(`settings ${category}`, `/settings/${category}`, 'settings-page');
    for (const [path, ready] of ADMIN_TABS) await visit.go(ready, path, ready);
}

/** One asset is measured alone: its page has no index to choose (`RiskLevelsPanel`, `oneAsset`), and none is asked. */
export async function visitAsset(visit: DemoVisit, asset: number): Promise<void> {
    await visit.go(`asset ${asset}`, `/assets/${asset}`, 'asset-detail-page');
    await visit.press('asset-detail-tab-profile');
    await openRisk(visit, 'asset-detail-tab-risk');
}

/** The step of a question asked once the page of an asset was turned into another currency. */
export const isConverted = (step: string): boolean => /^asset \d+ in [A-Z]{3}\b/.test(step);

/** «Converted into», then what one click shows: the rolling return and the price again, the profile, the risk. */
export async function convertAsset(visit: Walk, asset: number, currency: string): Promise<void> {
    await visit.go(`asset ${asset}`, `/assets/${asset}`, 'asset-detail-page');
    // The only list of the row: it has no name of its own.
    await visit.page.getByTestId('asset-detail-filter-bar').getByRole('combobox').click();
    visit.step = `asset ${asset} in ${currency}`;
    await visit.press(`search-select-option-${currency}`);
    for (const view of ['calendar-return', 'price']) await visit.press(`asset-chart-primary-${view}`);
    await visit.press('asset-detail-tab-profile');
    await openRisk(visit, 'asset-detail-tab-risk');
}

export async function visitPair(visit: DemoVisit, slug: string): Promise<void> {
    await visit.go(`rate ${slug}`, `/fx/${slug}`, 'fx-detail-page');
}

/** Whether a question asks the curves over a window that is not the period: the laboratory has them with no index and with the marked ones. */
export const asksWindow = (body: unknown): boolean => JSON.stringify(body)?.includes('"window_days":') ?? false;

/** The laboratory, on the set it opens with: every section, the replay too. */
export async function visitLab(visit: DemoVisit, benchmark: number): Promise<void> {
    await visit.go('laboratory', '/assets?tab=correlation', 'assets-page');
    for (const window of WINDOWS) await visit.press(`risk-l3-window-${window}`);
    await visit.page.getByTestId('risk-asset-set-benchmark-trigger').click();
    await visit.press(`search-select-option-${benchmark}`);
    for (const window of WINDOWS) await visit.press(`risk-l3-window-${window}`);
    await visit.press('risk-replay-section-toggle');
    await visit.press('risk-replay-run');
}
