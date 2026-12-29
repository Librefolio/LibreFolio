// @vitest-environment jsdom
/**
 * RiskLevelsPanel and the way among its questions (TJ-F8): on a narrow tab one question at a time, the others mounted and
 * out of view; on a wide one the whole page and a bar of names. The panel, its controller, the row and the sections are the
 * real ones; the risk questions and the tracks are answered by hand, and the scatter is a stand-in. jsdom lays nothing out:
 * the tab's width is given by the test, and where a jump lands is the browser tests' business. Every figure is invented.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const fetchRiskCatalog = vi.hoisted(() => vi.fn());
const fetchRiskScenarioCatalog = vi.hoisted(() => vi.fn());
const queryRisk = vi.hoisted(() => vi.fn());
vi.mock('$lib/features/risk/riskStore.svelte', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/features/risk/riskStore.svelte')>()),
    fetchRiskCatalog,
    fetchRiskScenarioCatalog,
    queryRisk,
    invalidateRisk: vi.fn(),
    hasRiskCapability: () => true,
}));

const memory = vi.hoisted(() => ({query: vi.fn(), snapshot: vi.fn()}));
vi.mock('$lib/features/risk/trajectoryStore.svelte', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/features/risk/trajectoryStore.svelte')>()),
    queryTrajectory: memory.query,
    getTrajectorySnapshot: memory.snapshot,
}));

vi.mock('$lib/components/charts/ScatterChart.svelte', () => ({default: () => {}}));
vi.mock('$lib/components/charts/echarts', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/components/charts/echarts')>()),
    echarts: {
        init: (dom: unknown) => ({
            setOption: () => {},
            getOption: () => ({}),
            getDom: () => dom,
            getZr: () => ({on: () => {}, off: () => {}}),
            on: () => {},
            off: () => {},
            dispatchAction: () => {},
            clear: () => {},
            resize: () => {},
            isDisposed: () => false,
            dispose: () => {},
        }),
    },
}));

import {get} from 'svelte/store';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {_ as t} from '$lib/i18n';
import {DAILY_VAR_INSTANCE, MONTHLY_VAR_INSTANCE} from '$lib/features/risk/riskAnalysisHelpers';
import type {RiskScope} from '$lib/features/risk/riskRequest';
import type {TrajectoryTracks} from '$lib/features/risk/trajectoryLayers';
import {SIGN_BADGE} from '$lib/theme/toneClasses';
import RiskLevelsPanel from './RiskLevelsPanel.svelte';

const DAYS = ['2025-12-19', '2025-12-26'];
const LAYERS = ['trajectory_positions', 'trajectory_ratios', 'trajectory_portfolio'];
const point = (x: number, y: number) => ({x, y, x_err: 0.01, y_err: 0.1, window_return: y, sharpe: 0.7, sortino: 0.9});
const TRACKS: TrajectoryTracks = {
    windowDays: 365,
    stepWeeks: 1,
    calendarId: 'calendar-1',
    instants: DAYS,
    subjects: {'asset:7': {assetId: 7, label: 'Invented 7', role: 'asset', absent: [], points: {[DAYS[0]]: point(0.2, 0.1), [DAYS[1]]: point(0.2, 0.1)}}},
    portfolio: {firstDay: null, appearsOn: null, longestWindowDays: null, points: {[DAYS[0]]: point(0.12, -0.034), [DAYS[1]]: point(0.118, 0.072)}, absent: [], holdings: {}, cash: {}, sold: {}},
};
const ok = (code: string, output: Record<string, unknown>) => ({instance_id: `base-${code}`, analytic_code: code, status: 'ok', output});
const DRAWDOWN = ok('drawdown_summary', {
    kind: 'drawdown',
    current_drawdown: -0.032,
    current_peak_date: '2025-11-05',
    current_drawdown_duration_days: 20,
    maximum_drawdown: -0.087,
    maximum_drawdown_recovery_status: 'open',
    maximum_drawdown_duration_days: 19,
    remaining_to_peak_ratio: 0.033,
    available_start: '2025-01-01',
    available_end: '2025-12-31',
    n_observations: 250,
    coverage: 1,
    calculation_basis: 'synthetic',
    return_basis: 'twrr',
    largest_rally: 0.234,
    largest_rally_start_date: '2025-01-10',
    largest_rally_end_date: '2025-03-10',
    largest_rally_duration_days: 59,
});
const VAR = (instanceId: string, magnitude: number) => ({
    ...ok('historical_var', {kind: 'var_cvar', confidence_level: 0.95, horizon_observations: 1, observations: 250, value_at_risk: magnitude / 2, conditional_value_at_risk: magnitude}),
    instance_id: instanceId,
});
const KPI = ok('historical_kpi', {kind: 'kpi', volatility: 0.12, max_drawdown: -0.087, max_drawdown_duration_days: 19, best_realization: 0.034, best_realization_date: '2025-04-09', omega_ratio: 1.23});
const HISTORICAL = [DRAWDOWN, KPI, VAR(DAILY_VAR_INSTANCE, 0.021), VAR(MONTHLY_VAR_INSTANCE, 0.064)];
const CONTRIBUTION = ok('risk_contribution', {
    kind: 'contribution',
    portfolio_volatility: 0.13,
    cash_weight: 0.126,
    effective_number_of_assets: 1.84,
    diversification_ratio: 1.15,
    items: [
        {asset_id: 7, weight: 0.5, percentage_contribution: 0.6, divergence: 0.1},
        {asset_id: 8, weight: 0.374, percentage_contribution: 0.4, divergence: 0.026},
    ],
});
const FAILED_VAR = {instance_id: 'base-historical_var', analytic_code: 'historical_var', status: 'failed', output: null, error: {code: 'worker_busy'}};

const PORTFOLIO = {kind: 'portfolio'} as RiskScope;
const ASSET = {kind: 'asset', asset_id: 7} as RiskScope;

let width = 0;
const panel = () => screen.getByTestId('risk-levels-panel');
const nav = () => screen.getByTestId('risk-level-nav');
const inView = () => [...panel().querySelectorAll<HTMLElement>('[data-level]')].filter((section) => !section.hidden).map((section) => section.dataset.level);
const mounted = () => [...panel().querySelectorAll<HTMLElement>('[data-level]')].map((section) => section.dataset.level);
const menuIds = () => screen.getAllByRole('option').map((option) => option.dataset.testid?.replace('risk-level-nav-option-', ''));
const row = (id: string) => screen.getByTestId(`risk-level-nav-badges-${id}`);
const badge = (id: string) => screen.getByTestId(`risk-level-nav-badge-${id}`);
const figure = (id: string) => screen.getByTestId(`risk-level-nav-badge-${id}-value`);

/** Give the menu's rows `room` px and its badges their widths (90 px unless named), and say when they change. */
function layOut(room: number, widths: Record<string, number>): {room: number; changed: () => void} {
    const watchers = new Set<() => void>();
    vi.stubGlobal(
        'ResizeObserver',
        class {
            constructor(private readonly watch: () => void) {}
            observe = () => watchers.add(this.watch);
            unobserve = () => {};
            disconnect = () => watchers.delete(this.watch);
        },
    );
    const sizes = {room, changed: () => watchers.forEach((watch) => watch())};
    vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockImplementation(function (this: HTMLElement) {
        const id = this.dataset.testid ?? '';
        const width = 'badges' in this.dataset ? sizes.room : 'shown' in this.dataset ? (widths[id.replace('risk-level-nav-badge-', '')] ?? 90) : 0;
        return new DOMRect(0, 0, width, 0);
    });
    return sizes;
}
const asks = () => queryRisk.mock.calls.length + memory.query.mock.calls.length;

async function mount(scope: RiskScope, atWidth: number) {
    width = atWidth;
    const view = render(RiskLevelsPanel, {props: {scope, dateStart: '2025-01-01', dateEnd: '2025-12-31', targetCurrency: 'EUR'}});
    await waitFor(() => expect(panel()).toHaveAttribute('data-catalog', 'ready'));
    await waitFor(() => expect(panel()).toHaveAttribute('data-busy', 'false'));
    if (scope.kind === 'portfolio') await waitFor(() => expect(screen.getByTestId('risk-l3')).toHaveAttribute('data-instant', DAYS[1]));
    return view;
}
const openMenu = () => fireEvent.click(screen.getByTestId('risk-level-nav-name'));
async function choose(id: string) {
    await openMenu();
    await fireEvent.click(screen.getByTestId(`risk-level-nav-option-${id}`));
}

beforeAll(async () => {
    await setupI18n('en');
});

beforeEach(() => {
    vi.spyOn(HTMLElement.prototype, 'clientWidth', 'get').mockImplementation(function (this: HTMLElement) {
        return this.dataset.testid === 'risk-levels-panel' ? width : 0;
    });
    vi.stubGlobal('scrollTo', vi.fn());
    fetchRiskCatalog.mockReset().mockResolvedValue({items: LAYERS.map((analytic_code) => ({analytic_code, supported_scopes: ['portfolio'], supported_modes: ['historical']}))});
    fetchRiskScenarioCatalog.mockReset().mockResolvedValue({items: []});
    queryRisk.mockReset().mockImplementation(async (request: {mode: string}) => ({items: request.mode === 'historical' ? HISTORICAL : [CONTRIBUTION]}));
    memory.snapshot.mockReset().mockReturnValue({tracks: null, results: {}, stale: false, missing: ['positions']});
    memory.query.mockReset().mockImplementation(async () => ({tracks: TRACKS, results: {}, stale: false, missing: []}));
});

afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
});

describe('RiskLevelsPanel — a wide tab, or one not measured yet', () => {
    it.each([0, 576, 1200])('shows every question at %i px, with the bar of names and no menu', async (atWidth) => {
        await mount(PORTFOLIO, atWidth);
        expect(nav()).toHaveAttribute('data-layout', 'wide');
        expect(inView()).toEqual(['1', 'move', '2', '3', '4']);
        for (const id of ['l1', 'move', 'l2', 'l3', 'l4']) expect(screen.getByTestId(`risk-level-nav-go-${id}`)).toBeInTheDocument();
        expect(screen.queryByTestId('risk-level-nav-name')).toBeNull();
        expect(screen.getByTestId('risk-level-4'), '«What if…?» stays closed').toHaveAttribute('data-open', 'false');
        expect(fetchRiskScenarioCatalog).not.toHaveBeenCalled();
    });

    it('a name goes to its section at once, with the keyboard, and is marked', async () => {
        await mount(PORTFOLIO, 1200);
        await fireEvent.click(screen.getByTestId('risk-level-nav-go-l2'));
        await waitFor(() => expect(document.activeElement).toBe(screen.getByTestId('risk-level-2-title')));
        expect(window.scrollTo).toHaveBeenCalledWith(expect.objectContaining({behavior: 'instant'}));
        await waitFor(() => expect(screen.getByTestId('risk-level-nav-go-l2')).toHaveAttribute('aria-current', 'true'));
        expect(screen.getByTestId('risk-level-nav-go-l1')).toHaveAttribute('aria-current', 'false');
    });

    it('the name of a question whose section has an error carries a dot that says so, and only it', async () => {
        queryRisk.mockImplementation(async (request: {mode: string}) => ({items: request.mode === 'historical' ? [DRAWDOWN, FAILED_VAR] : []}));
        await mount(PORTFOLIO, 1200);
        await waitFor(() => expect(screen.getByTestId('risk-level-nav-problem-l1')).toHaveAttribute('data-problem', 'error'));
        expect(screen.getByTestId('risk-level-nav-problem-l1')).toHaveTextContent(get(t)('risk.levels.nav.error'));
        expect(screen.getByTestId('risk-level-nav-go-l1')).toContainElement(screen.getByTestId('risk-level-nav-problem-l1'));
        expect(screen.queryByTestId('risk-level-nav-problem-move')).toBeNull();
    });

    it('«Scenarios» opens «What if…?», asks its data once, and never folds it', async () => {
        await mount(PORTFOLIO, 1200);
        await fireEvent.click(screen.getByTestId('risk-level-nav-go-l4'));
        await waitFor(() => expect(screen.getByTestId('risk-level-4')).toHaveAttribute('data-open', 'true'));
        await waitFor(() => expect(document.activeElement).toBe(screen.getByTestId('risk-level-4-toggle')));
        await fireEvent.click(screen.getByTestId('risk-level-nav-go-l4'));
        expect(screen.getByTestId('risk-level-4')).toHaveAttribute('data-open', 'true');
        expect(fetchRiskScenarioCatalog).toHaveBeenCalledTimes(1);
    });
});

describe('RiskLevelsPanel — a narrow tab', () => {
    it('shows one question and keeps the others mounted; on one asset there are three', async () => {
        const view = await mount(PORTFOLIO, 343);
        expect(nav()).toHaveAttribute('data-layout', 'narrow');
        expect(inView()).toEqual(['1']);
        expect(mounted()).toEqual(['1', 'move', '2', '3', '4']);
        await openMenu();
        expect(menuIds()).toEqual(['l1', 'move', 'l2', 'l3', 'l4']);
        view.unmount();

        await mount(ASSET, 343);
        await openMenu();
        expect(menuIds()).toEqual(['l1', 'move', 'l4']);
        expect(screen.queryByTestId('risk-level-nav-caption-l4'), 'one asset has other tools: no list of them').toBeNull();
    });

    it('the arrows go one by one and stop at both ends', async () => {
        await mount(ASSET, 343);
        expect(screen.getByTestId('risk-level-nav-previous')).toBeDisabled();
        await fireEvent.click(screen.getByTestId('risk-level-nav-next'));
        expect(inView()).toEqual(['move']);
        await fireEvent.click(screen.getByTestId('risk-level-nav-next'));
        expect(inView()).toEqual(['4']);
        expect(screen.getByTestId('risk-level-nav-next')).toBeDisabled();
        await fireEvent.click(screen.getByTestId('risk-level-nav-previous'));
        expect(inView()).toEqual(['move']);
    });

    it('a change of question asks nothing; «What if…?» asks its data at its first choice, open, and once', async () => {
        await mount(PORTFOLIO, 343);
        const before = asks();
        await choose('l3');
        await choose('l2');
        expect(asks()).toBe(before);
        expect(fetchRiskScenarioCatalog).not.toHaveBeenCalled();

        await choose('l4');
        expect(screen.getByTestId('risk-level-4')).toHaveAttribute('data-open', 'true');
        expect(screen.queryByTestId('risk-level-4-toggle'), 'the one question on screen does not fold').toBeNull();
        await choose('l1');
        await choose('l4');
        expect(fetchRiskScenarioCatalog).toHaveBeenCalledTimes(1);
        expect(asks()).toBe(before);
    });

    it('what the reader did is there when they come back: a field of «What if…?» and the point of the time bar', async () => {
        await mount(PORTFOLIO, 343);
        await choose('l4');
        await fireEvent.click(screen.getByTestId('risk-l4-add-simulation'));
        await fireEvent.input(screen.getByTestId('risk-simulation-paths'), {target: {value: '777'}});
        await choose('l3');
        await fireEvent.input(screen.getByTestId('risk-l3-time-slider'), {target: {value: '0'}});
        await waitFor(() => expect(screen.getByTestId('risk-l3')).toHaveAttribute('data-instant', DAYS[0]));
        await choose('l4');
        expect(screen.getByTestId('risk-simulation-paths')).toHaveValue(777);
        await choose('l3');
        expect(screen.getByTestId('risk-l3')).toHaveAttribute('data-instant', DAYS[0]);
    });

    it('each badge shows the figure its section writes, and L3’s follow the time bar', async () => {
        await mount(PORTFOLIO, 343);
        await openMenu();
        for (const [id, card] of [
            ['worst', 'risk-l1-card-worst-value'],
            ['day', 'risk-l1-card-day-value'],
            ['month', 'risk-l1-card-month-value'],
            ['rally', 'risk-move-card-rally-value'],
            ['bestDay', 'risk-move-card-bestDay-value'],
            ['omega', 'risk-move-card-days-value'],
            ['uncovered', 'risk-l2-card-uncovered-value'],
        ]) {
            expect(badge(id), id).toHaveAttribute('data-measured', 'true');
            // L2's cards count up to their figure.
            await waitFor(() => expect(figure(id).textContent, id).toBe(screen.getByTestId(card).textContent?.trim()));
        }
        await waitFor(() => expect(figure('bets')).toHaveTextContent(`${screen.getByTestId('risk-l2-card-effective-assets-value').textContent?.trim()} of 2`));
        expect(screen.getByTestId('risk-level-nav-option-l4').querySelector('[data-badges]'), '«What if…?» has no figure').toBeNull();
        expect(screen.getByTestId('risk-level-nav-caption-l4')).toHaveTextContent(/.+/);

        const row = () => screen.getByTestId('risk-l3').querySelector<HTMLElement>('tr[data-row-id="ref-portfolio"]')!;
        for (const id of ['return', 'volatility', 'sharpe']) expect(row(), id).toHaveTextContent(figure(id).textContent ?? 'none');
        expect(figure('return')).toHaveTextContent('+7.2%');
        expect(badge('return')).toHaveClass(SIGN_BADGE.gain);

        await fireEvent.input(screen.getByTestId('risk-l3-time-slider'), {target: {value: '0'}});
        await waitFor(() => expect(figure('return')).toHaveTextContent('\u22123.4%'));
        expect(row()).toHaveTextContent('\u22123.4%');
        expect(badge('return')).toHaveClass(SIGN_BADGE.loss);
    });

    it('a row shows its third badge only where the three stand on one line, each row on its own', async () => {
        layOut(280, {month: 110, omega: 60});
        await mount(PORTFOLIO, 343);
        await openMenu();
        expect(row('l1'), '90 + 90 + 110').toHaveAttribute('data-badges', '2');
        expect(row('move'), '90 + 90 + 60').toHaveAttribute('data-badges', '3');
        expect(row('l2'), 'the third question has two').toHaveAttribute('data-badges', '2');

        // The one that does not fit is no more in the name of the row than on it.
        const name = (id: string) => screen.getByTestId(`risk-level-nav-option-${id}`);
        expect(name('l1')).toHaveAccessibleName(new RegExp(figure('day').textContent!.replace('\u2212', '.')));
        expect(name('l1')).not.toHaveAccessibleName(/30 bad days/);
        expect(name('move')).toHaveAccessibleName(/gains\/losses/);
    });

    it('a row widened or narrowed is measured again', async () => {
        const sizes = layOut(260, {});
        await mount(PORTFOLIO, 343);
        await openMenu();
        expect(row('l1')).toHaveAttribute('data-badges', '2');
        sizes.room = 400;
        sizes.changed();
        await waitFor(() => expect(row('l1')).toHaveAttribute('data-badges', '3'));
        sizes.room = 120;
        sizes.changed();
        await waitFor(() => expect(row('l1'), 'two at least, however narrow').toHaveAttribute('data-badges', '2'));
        for (const id of ['worst', 'day']) expect(badge(id)).toHaveAttribute('data-shown', 'true');
    });

    it('marks the row of a question whose section has an error, and only it', async () => {
        queryRisk.mockImplementation(async (request: {mode: string}) => ({items: request.mode === 'historical' ? [DRAWDOWN, FAILED_VAR] : []}));
        await mount(PORTFOLIO, 343);
        await choose('l2');
        await openMenu();
        await waitFor(() => expect(screen.getByTestId('risk-level-nav-problem-l1')).toHaveAttribute('data-problem', 'error'));
        expect(screen.queryByTestId('risk-level-nav-problem-move')).toBeNull();
        expect(screen.getByTestId('risk-level-nav-option-l1')).toHaveAccessibleName(new RegExp(get(t)('risk.levels.nav.error')));
    });

    it('the partial-data notice stays in view with every question', async () => {
        const note = 'Synthetic sentence about one price.';
        queryRisk.mockImplementation(async (request: {mode: string}) => ({items: request.mode === 'historical' ? [{...DRAWDOWN, status: 'partial', warnings: [{code: 'synthetic', message: note, degrades_result: true}]}] : []}));
        await mount(PORTFOLIO, 343);
        for (const id of ['l2', 'l3', 'l4']) {
            await choose(id);
            expect(screen.getByText(note).closest('[hidden]'), id).toBeNull();
        }
    });

    it('the menu is a listbox: the question on screen is selected, Escape closes it and gives the name back', async () => {
        await mount(PORTFOLIO, 343);
        const name = screen.getByTestId('risk-level-nav-name');
        expect(name).toHaveAttribute('aria-expanded', 'false');
        await openMenu();
        expect(name).toHaveAttribute('aria-expanded', 'true');
        expect(screen.getByRole('listbox')).toBe(screen.getByTestId('risk-level-nav-menu'));
        expect(screen.getAllByRole('option', {selected: true}).map((option) => option.dataset.testid)).toEqual(['risk-level-nav-option-l1']);
        await fireEvent.keyDown(document, {key: 'Escape'});
        expect(screen.queryByTestId('risk-level-nav-menu')).toBeNull();
        expect(document.activeElement).toBe(name);
    });

    it('the choice stays when the period changes', async () => {
        const view = await mount(PORTFOLIO, 343);
        await choose('l3');
        await view.rerender({dateStart: '2024-01-01'});
        await waitFor(() => expect(panel()).toHaveAttribute('data-busy', 'false'));
        expect(inView()).toEqual(['3']);
    });
});
