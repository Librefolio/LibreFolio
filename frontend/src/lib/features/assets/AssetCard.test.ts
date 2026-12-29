// @vitest-environment jsdom
/**
 * AssetCard — the three views of a card's chart (lot Y-40, developer's decisions V-1…V-8, all (a)).
 *
 * The contract, after the cure:
 * - The card shows the view its page resolves for it (`primaryView`: the card's own saved choice, else the list's), and
 *   publishes it as `data-view-mode`: `absolute`, `percentage` or `calendar-return`. It keeps no choice of its own: the
 *   choice is saved (V-1 a), so the page owns it.
 * - Its button (`asset-card-view-toggle`) turns percent → rolling return → absolute → percent: a click asks the page for the
 *   next view (`onprimaryviewchange(assetId, next)`) and never opens the detail page. The button says where it goes
 *   (`data-next-view`).
 * - In the rolling-return view the chart draws the card's rolling return (`calendarReturn.points`, already in percent),
 *   over the comparisons' (`calendarOverlaySignals`), on the percentage axis; the other signals stay hidden (V-5 a:
 *   `renderSignals` is not asked). While it loads, a placeholder; when the backend has none (a history shorter than the
 *   window), a short line with the detail's message and its code (V-7 a), and no chart.
 * - The price and the Δ at the top stay as they are (V-6 a).
 *
 * How it is tested: the real card, real i18n; the mini chart stood in by a recorder of the props it is handed (the
 * `ChartSettingsModal.test.ts` pattern), `goto` a spy, the currency store a fixed flag (as `FxCard.test.ts`).
 *
 * Red today: the card has a two-way toggle of its own (`globalViewMode`, `localViewModeOverride`), no `primaryView`, no
 * rolling-return view. Green today, and after: a card in percent (the default of both) draws its prices from the first.
 *
 * Registered in `front_component_unit` (`scripts/test_runner/_frontend_utility.py`, action `component-unit`), next to
 * `AssetTable.test.ts`.
 */
import {beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const charts = vi.hoisted(() => {
    const mounts: Array<{element: HTMLElement; live: Record<string, unknown>}> = [];
    function PriceChartCompactStandIn(anchor: ChildNode, props: Record<string, unknown>): void {
        const element = document.createElement('div');
        element.setAttribute('data-testid', 'asset-card-chart');
        anchor.before(element);
        mounts.push({element, live: props});
    }
    return {mounts, PriceChartCompactStandIn};
});

vi.mock('$lib/components/charts/PriceChartCompact.svelte', () => ({default: charts.PriceChartCompactStandIn}));
const navigation = vi.hoisted(() => ({goto: vi.fn()}));
vi.mock('$app/navigation', () => navigation);
const currencies = vi.hoisted(() => ({flag: '🏳️'}));
vi.mock('$lib/stores/reference/currencyStore', async () => ({
    ensureCurrenciesLoaded: vi.fn(),
    getCurrencyInfo: (code: string) => ({code, flag_emoji: currencies.flag}),
    currencyStoreVersion: (await import('svelte/store')).writable(0),
}));

import type {ComponentProps} from 'svelte';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {get} from 'svelte/store';
import {_ as t} from '$lib/i18n';
import {formatDay} from '$lib/utils/core/formatAxisDate';
import type {RenderedSignal} from '$lib/features/signals';
import type {LineDataPoint} from '$lib/components/charts/LineChart.svelte';
import {currencyStoreVersion} from '$lib/stores/reference/currencyStore';
import {DEFAULT_CHART_SETTINGS, type ChartSettings} from '$lib/stores/chartSettingsStore.svelte';
import {SIGN_TEXT} from '$lib/theme/toneClasses';
import AssetCard from './AssetCard.svelte';

type View = 'absolute' | 'percentage' | 'calendar-return';

const ASSET = {id: 42, display_name: 'Synthetic asset', currency: 'EUR', asset_type: 'STOCK', provider_code: 'mock', active: true};
const PRICES: LineDataPoint[] = [
    {date: '2026-03-02', value: 100},
    {date: '2026-03-03', value: 110},
    {date: '2026-03-04', value: 105},
];
const RETURNS: LineDataPoint[] = [
    {date: '2026-03-02', value: 4.5},
    {date: '2026-03-03', value: -1.25},
    {date: '2026-03-04', value: 2},
];
const PEER_RETURN: RenderedSignal = {id: 'cmp-9:calendar-return', label: 'Peer', data: [{date: '2026-03-03', value: 1}], color: '#f59e0b', lineWidth: 2, lineType: 'solid', markerStart: null, markerEnd: null, yAxisIndex: 0, aggregationProfile: 'last_with_range'};
const SETTINGS: ChartSettings = {
    ...(JSON.parse(JSON.stringify(DEFAULT_CHART_SETTINGS)) as ChartSettings),
    axisScales: {absolute: {mode: 'custom', min: 90, max: 120}, percentage: {mode: 'custom', min: -10, max: 10}, secondary: {}},
};

function mount(props: Record<string, unknown>) {
    const renderSignals = vi.fn((): RenderedSignal[] => []);
    const onprimaryviewchange = vi.fn();
    render(AssetCard, {asset: ASSET, chartData: PRICES, chartSettings: SETTINGS, renderSignals, onprimaryviewchange, ...props} as unknown as ComponentProps<typeof AssetCard>);
    return {card: screen.getByTestId(`asset-card-${ASSET.id}`), renderSignals, onprimaryviewchange};
}

/** What the card's one chart was handed. */
function chart(card: HTMLElement): Record<string, unknown> {
    const stands = within(card).getAllByTestId('asset-card-chart');
    expect(stands, 'the card mounts one chart').toHaveLength(1);
    const mount = charts.mounts.find((entry) => entry.element === stands[0]);
    if (!mount) throw new Error('the chart was not placed by the stand-in');
    return mount.live;
}

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    currencies.flag = '🏳️';
    charts.mounts.length = 0;
    navigation.goto.mockClear();
});

describe('AssetCard — the three views of its chart (Y-40)', () => {
    it.each(['absolute', 'percentage', 'calendar-return'] as View[])('shows the view %s its page resolves, and publishes it', (view) => {
        const {card} = mount({primaryView: view, calendarReturn: {state: 'ready', points: RETURNS}});

        expect(card).toHaveAttribute('data-view-mode', view);
    });

    it.each([
        {view: 'percentage', next: 'calendar-return'},
        {view: 'calendar-return', next: 'absolute'},
        {view: 'absolute', next: 'percentage'},
    ] as Array<{view: View; next: View}>)('its button turns $view to $next, says so, and does not open the detail', async ({view, next}) => {
        const {card, onprimaryviewchange} = mount({primaryView: view, calendarReturn: {state: 'ready', points: RETURNS}});
        const button = within(card).getByTestId('asset-card-view-toggle');
        expect(button).toHaveAttribute('data-next-view', next);

        await fireEvent.click(button);

        expect(onprimaryviewchange).toHaveBeenCalledWith(ASSET.id, next);
        expect(navigation.goto, 'the click opened the detail page').not.toHaveBeenCalled();
    });

    it('in the rolling-return view, draws the card’s rolling return over the comparisons’, on the percentage axis, and asks no other signal', () => {
        const {card, renderSignals} = mount({primaryView: 'calendar-return', calendarReturn: {state: 'ready', points: RETURNS}, calendarOverlaySignals: [PEER_RETURN]});
        const live = chart(card);

        expect({data: live.data, viewMode: live.viewMode, overlaySignals: live.overlaySignals, axisScale: live.axisScale}).toEqual({data: RETURNS, viewMode: 'percentage', overlaySignals: [PEER_RETURN], axisScale: SETTINGS.axisScales.percentage});
        expect(renderSignals, 'V-5 a: the other signals stay hidden in the rolling-return view').not.toHaveBeenCalled();
    });

    it('in the rolling-return view, shows a placeholder while it loads, and no chart', () => {
        const {card} = mount({primaryView: 'calendar-return', calendarReturn: {state: 'loading', points: []}});

        expect(within(card).getByTestId('asset-card-calendar-loading')).toBeInTheDocument();
        expect(within(card).queryByTestId('asset-card-chart')).toBeNull();
    });

    it('in the rolling-return view without a return (a history shorter than the window), says why in a short line, and draws no chart', () => {
        const {card} = mount({primaryView: 'calendar-return', calendarReturn: {state: 'unavailable', points: [], problemCode: 'insufficient_history', problemMessage: 'Not enough history'}});
        const problem = within(card).getByTestId('asset-card-calendar-problem');

        expect({state: problem.getAttribute('data-state'), code: problem.getAttribute('data-problem-code'), text: problem.textContent?.trim()}).toEqual({state: 'unavailable', code: 'insufficient_history', text: 'Not enough history'});
        expect(within(card).queryByTestId('asset-card-chart')).toBeNull();
    });

    it('guard: in percent, draws the prices measured from the first and the signals asked in percent', () => {
        const {card, renderSignals} = mount({primaryView: 'percentage'});
        const live = chart(card);

        expect((live.data as LineDataPoint[]).map((point) => Number(point.value.toFixed(6)))).toEqual([0, 10, 5]);
        expect(live.viewMode).toBe('percentage');
        // The chart reads its overlays when it draws: read them as it does.
        void live.overlaySignals;
        expect(renderSignals).toHaveBeenCalledWith(PRICES, 'percentage');
    });

    it('in absolute, draws the prices as they are, on the absolute axis', () => {
        const {card} = mount({primaryView: 'absolute'});
        const live = chart(card);

        expect({data: live.data, viewMode: live.viewMode, axisScale: live.axisScale}).toEqual({data: PRICES, viewMode: 'absolute', axisScale: SETTINGS.axisScales.absolute});
    });
});

/**
 * The settings button of a card has a test id (`asset-card-settings`), as the merge and the delete buttons have theirs: the
 * E2E of the comparison (Z-29d) opens a card's settings through it. A click asks the page for that card's settings
 * (`onsettings(asset)`) and never opens the detail page.
 *
 * Red today: the button has no test id.
 */
describe('AssetCard — its settings button (Y-41, lot 0)', () => {
    it('is found by its test id, and a click asks the page for this card’s settings without opening the detail', async () => {
        const onsettings = vi.fn();
        const {card} = mount({primaryView: 'percentage', onsettings});

        await fireEvent.click(within(card).getByTestId('asset-card-settings'));

        expect(onsettings).toHaveBeenCalledWith(expect.objectContaining({id: ASSET.id}));
        expect(navigation.goto).not.toHaveBeenCalled();
    });
});

/**
 * Y-41 — as the FX card does: `data-overlay-count`, the overlay lines the chart is handed, so that a pair drawn over an
 * asset is told from one that is not (the asset list drew a pair only after a later redraw).
 *
 * Red today: the card publishes no count.
 */
describe('AssetCard — the overlay lines it draws (Y-41)', () => {
    it('publishes the number of overlay lines of a price view, and of the rolling-return view', () => {
        const renderSignals = vi.fn((): RenderedSignal[] => [PEER_RETURN, {...PEER_RETURN, id: 'pair'}]);
        const price = mount({primaryView: 'percentage', renderSignals});
        expect(price.card).toHaveAttribute('data-overlay-count', '2');
    });

    it('counts the comparisons’ returns in the rolling-return view', () => {
        const {card} = mount({primaryView: 'calendar-return', calendarReturn: {state: 'ready', points: RETURNS}, calendarOverlaySignals: [PEER_RETURN]});

        expect(card).toHaveAttribute('data-overlay-count', '1');
    });
});

/**
 * Y5-F3 — the card tells how its series was sampled: the page's `resolution` (the step the backend applied to `chartData`)
 * reaches the mini-chart as `sampledResolution`, which draws the aggregation badge (`PriceChartCompact.test.ts`). Without
 * it, the card sends nothing coarser than daily.
 *
 * Red today: the card takes no `resolution`.
 */
describe('AssetCard — the step its series was sampled at (Y5-F3)', () => {
    it.each(['weekly', 'monthly'] as const)('hands the chart the page’s %s resolution as sampledResolution', (resolution) => {
        const {card} = mount({primaryView: 'percentage', resolution});

        expect(chart(card).sampledResolution).toBe(resolution);
    });

    it('without a resolution, hands the chart nothing coarser than daily', () => {
        const {card} = mount({primaryView: 'percentage'});

        expect([undefined, 'daily']).toContain(chart(card).sampledResolution);
    });
});

/**
 * 85 BTN-5c — the card's buttons are standard Buttons: each icon carries its name (`aria-label`, never a mouse-only
 * `title`), and the Sync of an asset with no provider is off with its reason (`data-disabled-reason`): a click asks no
 * sync and never opens the detail page.
 *
 * Red before: the icons were named by a `title` only, and the Sync was natively disabled with an English title.
 */
describe('AssetCard — its buttons name themselves (85 BTN-5c)', () => {
    it.each(['asset-card-view-toggle', 'asset-card-settings', 'asset-card-sync-btn', 'asset-card-merge', 'asset-card-delete-btn'])('%s has an accessible name and no title', (testId) => {
        const {card} = mount({primaryView: 'percentage'});
        const button = within(card).getByTestId(testId);

        expect(button.getAttribute('aria-label')?.trim(), 'an icon button is named for everyone').toBeTruthy();
        expect(button.hasAttribute('title'), 'a title is the mouse only').toBe(false);
    });

    it('the Sync of an asset without a provider is off with its reason, and a click neither syncs nor opens the detail', async () => {
        const onsync = vi.fn();
        const {card} = mount({primaryView: 'percentage', asset: {...ASSET, provider_code: null}, onsync});
        const button = within(card).getByTestId('asset-card-sync-btn');

        expect(button).toHaveAttribute('data-disabled-reason', 'no-provider');
        await fireEvent.click(button);

        expect(onsync).not.toHaveBeenCalled();
        expect(navigation.goto).not.toHaveBeenCalled();
    });
});

describe('AssetCard — the day the change is measured from (CF-2)', () => {
    it('publishes the day on the change and names it in its tooltip', async () => {
        const {card} = mount({deltaPercent: 5, deltaAbs: 4.76, deltaSince: '2024-06-28'});
        const delta = within(card).getByTestId('asset-range-delta');
        expect(delta).toHaveAttribute('data-reference-date', '2024-06-28');
        await fireEvent.mouseEnter(delta.closest('.tooltip-wrapper') as HTMLElement);
        expect(await screen.findByRole('tooltip')).toHaveTextContent(get(t)('assets.rangeChangeSince', {values: {date: formatDay('2024-06-28')}}));
    });

    it('leaves a click on the change to the card, which opens the asset', async () => {
        const {card} = mount({deltaPercent: 5, deltaAbs: 4.76, deltaSince: '2024-06-28'});
        await fireEvent.click(within(card).getByTestId('asset-range-delta'));
        expect(navigation.goto).toHaveBeenCalledTimes(1);
    });

    it('draws no tooltip around nothing: a day with no change to show', () => {
        const without = mount({deltaPercent: null, deltaAbs: null}).card.querySelectorAll('.tooltip-wrapper').length;
        cleanup();
        const {card} = mount({deltaPercent: null, deltaAbs: null, deltaSince: '2024-06-28'});
        expect(within(card).queryByTestId('asset-range-delta')).toBeNull();
        expect(card.querySelectorAll('.tooltip-wrapper')).toHaveLength(without);
    });

    it('draws no tooltip without a day', () => {
        const delta = within(mount({deltaPercent: 5, deltaAbs: 4.76}).card).getByTestId('asset-range-delta');
        expect(delta).not.toHaveAttribute('data-reference-date');
    });
});

describe('AssetCard — its footer', () => {
    it('draws settings, sync, reload, merge and delete in this order; each hands the page the asset and never opens the detail', async () => {
        const calls = {onsettings: vi.fn(), onsync: vi.fn(), onrefresh: vi.fn(), onmerge: vi.fn(), ondelete: vi.fn()};
        const {card} = mount({primaryView: 'percentage', ...calls});
        const footer = [...card.querySelectorAll('button')].filter((button) => button.dataset.testid !== 'asset-card-view-toggle');

        expect(footer.map((button) => [button.dataset.testid, button.getAttribute('aria-label')])).toEqual([
            ['asset-card-settings', get(t)('chartSettings.title')],
            ['asset-card-sync-btn', get(t)('assetDetail.syncPrices')],
            [undefined, get(t)('common.refresh')],
            ['asset-card-merge', get(t)('assets.merge.action')],
            ['asset-card-delete-btn', get(t)('common.delete')],
        ]);

        for (const button of footer) await fireEvent.click(button);

        for (const [name, call] of Object.entries(calls)) expect(call.mock.calls, name).toEqual([[ASSET]]);
        expect(navigation.goto).not.toHaveBeenCalled();
    });

    it('its Sync is busy while the asset syncs', () => {
        const {card} = mount({primaryView: 'percentage', syncing: true});

        expect(within(card).getByTestId('asset-card-sync-btn')).toHaveAttribute('aria-busy', 'true');
    });
});

describe('AssetCard — the arrow says the direction, the figure has no sign (FM-1)', () => {
    /** The Δ as a sighted reader sees it, whitespace collapsed. */
    function deltaOf(card: HTMLElement) {
        const delta = within(card).getByTestId('asset-range-delta');
        return {text: (delta.textContent ?? '').replace(/\s+/g, ' ').trim(), direction: delta.getAttribute('data-direction')};
    }

    it.each([
        {what: 'a rise in percent', view: 'percentage', delta: 5, text: '▲ 5.00%', direction: 'up', spoken: /5\.00%\s+WORD/, word: 'trend.up'},
        {what: 'a fall in percent', view: 'percentage', delta: -5, text: '▼ 5.00%', direction: 'down', spoken: /5\.00%\s+WORD/, word: 'trend.down'},
        {what: 'a rise in money', view: 'absolute', delta: 4.76, text: '▲ 4.76 EUR', direction: 'up', spoken: /4\.76\s+EUR\s+WORD/, word: 'trend.up'},
        {what: 'a fall in money', view: 'absolute', delta: -4.76, text: '▼ 4.76 EUR', direction: 'down', spoken: /4\.76\s+EUR\s+WORD/, word: 'trend.down'},
    ])('$what reads $text, and the name of the card says the direction in words', ({view, delta, text, direction, spoken, word}) => {
        // With the day it is measured from: the word stays inside what the tooltip explains.
        const {card} = mount({primaryView: view, deltaPercent: delta, deltaAbs: delta, deltaSince: '2024-06-28'});
        const said = get(t)(word);
        expect(said, 'premise: the word is translated').not.toBe(word);

        expect(deltaOf(card)).toEqual({text, direction});
        expect(card).toHaveAccessibleName(new RegExp(spoken.source.replace('WORD', said)));
        expect(card, 'the arrow is not read out').not.toHaveAccessibleName(/[▲▼]/);
        expect(within(card).getByTestId('asset-range-delta').closest('.tooltip-wrapper')).toHaveTextContent(said);
    });

    // What the figure shows decides, not the value under it: a change too small for its digits is no change (FM-1c).
    it.each([
        {what: 'no change in percent', view: 'percentage', delta: 0, text: '0.00%'},
        {what: 'a rise under the two decimals', view: 'percentage', delta: 0.001, text: '0.00%'},
        {what: 'a fall under the two decimals', view: 'percentage', delta: -0.001, text: '0.00%'},
        {what: 'no change in money', view: 'absolute', delta: 0, text: '0.00 EUR'},
        {what: 'a fall under the decimals a price shows', view: 'absolute', delta: -1e-13, text: '0.00 EUR'},
    ])('$what reads $text: no arrow, no word, the neutral colour', ({view, delta, text}) => {
        const {card} = mount({primaryView: view, deltaPercent: delta, deltaAbs: delta});
        expect(deltaOf(card)).toEqual({text, direction: 'flat'});
        expect(within(card).getByTestId('asset-range-delta')).toHaveClass(SIGN_TEXT.market.zero);
        for (const word of ['trend.up', 'trend.down']) expect(card.textContent).not.toContain(get(t)(word));
    });

    it('a fall that rounds to the last decimal shown keeps its arrow and its colour', () => {
        const {card} = mount({primaryView: 'percentage', deltaPercent: -0.006, deltaAbs: null});
        expect(deltaOf(card)).toEqual({text: '▼ 0.01%', direction: 'down'});
        expect(within(card).getByTestId('asset-range-delta')).toHaveClass(SIGN_TEXT.market.loss);
    });

    // Wanted: each figure follows what it shows itself, so one card can be flat in percent and falling in money.
    it('the same tiny fall is flat in percent and keeps its arrow in money, which shows more decimals', () => {
        const tiny = {deltaPercent: -0.0012, deltaAbs: -0.0012};
        expect(deltaOf(mount({primaryView: 'percentage', ...tiny}).card)).toEqual({text: '0.00%', direction: 'flat'});
        cleanup();
        const {card} = mount({primaryView: 'absolute', ...tiny});
        expect(deltaOf(card)).toEqual({text: '▼ 0.0012 EUR', direction: 'down'});
        expect(within(card).getByTestId('asset-range-delta')).toHaveClass(SIGN_TEXT.market.loss);
    });
});

describe('AssetCard — the flag beside the currency', () => {
    it('is the currency’s own once the list of currencies arrives after the card', async () => {
        const {card} = mount({primaryView: 'percentage'});
        expect(card, 'premise: the list is not in yet').toHaveTextContent('🏳️');

        currencies.flag = '🇪🇺';
        currencyStoreVersion.update((version) => version + 1);

        await waitFor(() => expect(card).toHaveTextContent('🇪🇺'));
    });
});
