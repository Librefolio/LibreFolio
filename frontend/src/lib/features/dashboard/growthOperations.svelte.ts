/**
 * The marks of the user's operations on GrowthChart (CO-1): whether they are on, which types, and what is on the chart.
 *
 * The marks are scatter series of their own, added after the chart's option and never part of it: the line, its tooltip and
 * its data updates stay as they are. Three rules keep them apart.
 *
 * - **Fixed ids** (`growth-ops-<type>`), sent only when the plan of the marks changed: a data update of the lines, which
 *   matches by name, leaves them alone; a full rebuild, which replaces every series, takes them away, and
 *   {@link GrowthOperations.afterFullOption} says so, so the next `draw()` puts them back.
 * - **A tooltip of their own** (`trigger: 'item'`), which also takes them out of the chart's axis tooltip.
 * - **Any open tooltip is closed before they are replaced**: ECharts can fail on a box that reads a series just changed.
 *
 * With nothing to mark, no option is sent and no legend entry added.
 *
 * Created once by the component; every input is a getter, read when it is needed.
 *
 * @module features/dashboard/growthOperations
 */
import type {ECharts} from '$lib/components/charts/echarts';
import type {SeriesOption} from 'echarts';
import {buildTooltipTheme} from '$lib/components/charts/echartsTooltipHelpers';
import {getAssetInfo} from '$lib/stores/reference/assetStore';
import {getBrokerInfo} from '$lib/stores/reference/brokerStore';
import {chartNeutrals} from '$lib/theme/chartTheme';
import {isDarkTheme} from '$lib/theme/themeMode';
import {getUserStorage, setUserStorage} from '$lib/utils/storage';
import type {AggregatedResolutionData, PctSeriesKey} from './growthChartData';
import {GROWTH_LEGEND_ITEM_HEIGHT} from './growthChartOption';
import type {GrowthTooltipView, Translate} from './growthChartTooltip';
import {groupOperations, isOperationType, markOffsets, operationsWithin, OPERATION_MARK_PX, OPERATION_TYPES, type OperationGroup, type OperationHeights, type OperationMark, type OperationRow, type OperationType} from './growthOperationMarks';
import {operationSymbol} from './growthOperationSymbols';
import {buildOperationTooltip} from './growthOperationTooltip';

/** Kept per user, as the view of the chart is. */
const SHOWN_KEY = 'dashboard-growth-operations';
const HIDDEN_KEY = 'dashboard-growth-operations-hidden';
/** A deposit or a withdrawal moves the line by itself in Abs: their marks start off (CO-D3). */
const HIDDEN_AT_FIRST = 'DEPOSIT,WITHDRAWAL';

const SERIES_ID = 'growth-ops-';
const DOTS_ID = `${SERIES_ID}dots`;
const DOT_PX = 6;
/** How far the P&L's floating controls (`GrowthChartControls`) reach into the plot: a mark under them could not be pointed at. */
const CONTROLS_PX = 14;

/** The rows the page read for the chart (`PortfolioOperations`). */
export interface GrowthOperationsRead {
    rows: readonly OperationRow[] | null;
    loading: boolean;
    failed: boolean;
}

export interface GrowthOperationsSources {
    /** The page can read operations; without it there is no button and no mark. */
    available: () => boolean;
    read: () => GrowthOperationsRead | undefined;
    /** In Income the bars already say it (CO-D5). */
    incomeView: () => boolean;
    /** The page has loaded and the portfolio has no line to draw. */
    empty: () => boolean;
    /** The chart's own data is on screen, or there is none to wait for. */
    settled: () => boolean;
    chart: () => ECharts | undefined;
    container: () => HTMLElement | undefined;
    entry: () => AggregatedResolutionData | null;
    /** The first and last day the chart draws. */
    days: () => {start: string; end: string} | null;
    /** The plot's top edge in pixels, as last laid out (`growthResolution.syncPlotGeometry`); 0 before the first layout. */
    plotTop: () => number;
    stepped: () => boolean;
    tooltipView: () => Omit<GrowthTooltipView, 'isDark' | 'theme'>;
    translate: () => Translate;
}

export type GrowthOperationsState = 'off' | 'loading' | 'failed' | 'drawn';

/** The legend's names: plural, so none is the name of a bar of Income. Literal calls, as in `growthOperationTooltip`. */
function legendNames(t: Translate): Record<OperationType, string> {
    return {
        BUY: t('dashboard.operations.legend.BUY'),
        SELL: t('dashboard.operations.legend.SELL'),
        DIVIDEND: t('dashboard.operations.legend.DIVIDEND'),
        INTEREST: t('dashboard.operations.legend.INTEREST'),
        REWARD: t('dashboard.operations.legend.REWARD'),
        DEPOSIT: t('dashboard.operations.legend.DEPOSIT'),
        WITHDRAWAL: t('dashboard.operations.legend.WITHDRAWAL'),
    };
}

/** The symbols decoded, so a mark counted as drawn is a mark the user sees. A failed picture does not hold the others. */
async function decoded(symbols: string[]): Promise<void> {
    await Promise.all(
        symbols.map(async (symbol) => {
            const image = new Image();
            image.src = symbol.replace('image://', '');
            await image.decode?.().catch(() => undefined);
        }),
    );
}

export type GrowthOperations = ReturnType<typeof createGrowthOperations>;

export function createGrowthOperations(sources: GrowthOperationsSources) {
    let shown = $state(getUserStorage(SHOWN_KEY, 'on') !== 'off');
    let hidden = $state.raw<ReadonlySet<OperationType>>(new Set(getUserStorage(HIDDEN_KEY, HIDDEN_AT_FIRST).split(',').filter(isOperationType)));
    /** The marks belong on the chart now. */
    const wanted = $derived(shown && sources.available() && !sources.incomeView());

    /** The rows the marks on the chart come from, how many marks they are, and whether they are painted. */
    let drawnRows = $state.raw<readonly OperationRow[] | null>(null);
    let count = $state(0);
    let painted = $state(true);
    const status = $derived.by((): GrowthOperationsState => {
        // Read before any early answer: `settled` reads the drawing, which is not reactive, and each drawing moves these two.
        const [on, ready] = [drawnRows, painted];
        if (!wanted) return 'off';
        const read = sources.read();
        if (read?.failed) return 'failed';
        // No line, no mark: nothing is awaited, whether the rows came before the page had loaded, or are never asked (no broker of
        // one's own, «All» with no first day).
        if (sources.empty()) return 'drawn';
        if (!read?.rows || read.loading || !sources.settled()) return 'loading';
        return on === read.rows && ready ? 'drawn' : 'loading';
    });

    /** The chart's own names in the legend, from its last full option. */
    let baseNames: string[] = [];
    /** What the chart holds of the marks: null after a full rebuild, which took them away. */
    let applied: string | null = null;
    /** The names of the marks' series while they are on the chart. */
    let named: Partial<Record<OperationType, string>> = {};
    /** The names of the chart's lines the user switched off in the legend. */
    let lineOff = new Set<string>();
    let sending = 0;

    function toggle(): void {
        shown = !shown;
        setUserStorage(SHOWN_KEY, shown ? 'on' : 'off');
    }

    /** What the marks stand on in this view: the candles, or the line that speaks for the portfolio. */
    function heights(entry: AggregatedResolutionData, view: ReturnType<GrowthOperationsSources['tooltipView']>): OperationHeights {
        if (entry.ladder) return {candles: entry.pnl.candle.points.map(({high, low}) => (high === null || low === null ? null : {high, low}))};
        const stepped = sources.stepped();
        if (view.viewMode === 'eur') return {lines: [{values: entry.eur.nav.values, stepped}]};
        if (view.viewMode === 'pnl') return {lines: [{values: entry.pnl.total.values, stepped}]};
        const line = (key: PctSeriesKey) => ({values: entry.pct[key].values, stepped: stepped && key !== 'mwrrCum'});
        const rows = view.pctRows ?? [];
        return {lines: [...rows.filter((row) => !lineOff.has(row.name)), ...rows.filter((row) => lineOff.has(row.name))].map((row) => line(row.key))};
    }

    /** The marks as series, and the key that says whether the chart already holds them. */
    function plan(chart: ECharts, entry: AggregatedResolutionData, rows: readonly OperationRow[]) {
        const isDark = isDarkTheme();
        const scope = sources.container();
        const view = sources.tooltipView();
        const pixelX = (x: string) => Number(chart.convertToPixel({xAxisIndex: 0}, x));
        const groups = groupOperations({rows, hidden, entry, heights: heights(entry, view), pixelOf: pixelX});
        const plotTop = sources.plotTop() + (view.viewMode === 'pnl' ? CONTROLS_PX : 0);
        const data = new Map<OperationType, Array<{value: [string, number]; symbolOffset: [number, number]; mark: OperationMark}>>();
        for (const group of groups) {
            const {below, offsets} = markOffsets({count: group.types.length, y: Number(chart.convertToPixel({yAxisIndex: 0}, group.value)), topPx: plotTop, candles: entry.ladder});
            group.types.forEach((mark, place) => {
                const points = data.get(mark.type) ?? [];
                points.push({value: [group.x, below ? group.low : group.value], symbolOffset: [0, offsets[place]], mark});
                data.set(mark.type, points);
            });
        }
        return {isDark, scope, view, groups, data};
    }

    function seriesOf({isDark, scope, view, groups, data}: ReturnType<typeof plan>, names: Partial<Record<OperationType, string>>): SeriesOption[] {
        const theme = buildTooltipTheme(isDark, scope);
        const neutrals = chartNeutrals(isDark, scope);
        const formatter = (params: unknown) => {
            const mark = (params as {data?: {mark?: OperationMark}}).data?.mark;
            if (!mark) return '';
            return buildOperationTooltip(mark, {
                chart: sources.tooltipView(),
                theme,
                assetName: (id) => getAssetInfo(id)?.display_name ?? null,
                brokerName: (id) => getBrokerInfo(id)?.name ?? null,
                maxWidthPx: Math.min(320, (scope?.clientWidth || 360) - 48),
            });
        };
        const marks = (Object.keys(names) as OperationType[]).map((type) => ({
            id: `${SERIES_ID}${type}`,
            name: names[type],
            type: 'scatter',
            symbol: operationSymbol(type, isDark, scope),
            symbolSize: OPERATION_MARK_PX,
            data: data.get(type) ?? [],
            z: 12,
            // A mark near the edge of the plot is whole: its point is inside, only the disc goes out.
            clip: false,
            animation: false,
            emphasis: {scale: 1.35},
            tooltip: {trigger: 'item', formatter},
        }));
        const dots = {
            id: DOTS_ID,
            type: 'scatter',
            silent: true,
            symbol: 'circle',
            symbolSize: DOT_PX,
            // On a candle the mark stands on its wick: no point to show.
            data: view.pnlSubmode === 'candles' && view.viewMode === 'pnl' ? [] : groups.map((group) => [group.x, group.value]),
            z: 11,
            clip: false,
            animation: false,
            itemStyle: {color: neutrals.lots.markerRing, borderColor: neutrals.lots.wacZeroLine, borderWidth: 1.5},
            tooltip: {trigger: 'item', show: false},
        };
        return [...marks, dots] as unknown as SeriesOption[];
    }

    /** The legend: the chart's names, then a sign per type. One entry's name, switched off, is grey as its line's is. */
    function legendOf(isDark: boolean, scope: HTMLElement | undefined, names: Partial<Record<OperationType, string>>) {
        const types = Object.keys(names) as OperationType[];
        return {
            data: [...baseNames, ...types.map((type) => ({name: names[type], icon: operationSymbol(type, isDark, scope, hidden.has(type))}))],
            itemHeight: types.length > 0 ? 14 : GROWTH_LEGEND_ITEM_HEIGHT,
            selected: Object.fromEntries(types.map((type) => [names[type], !hidden.has(type)])),
        };
    }

    /** Puts the marks of the rows on the chart, or takes them away; sends nothing when the chart already holds them. */
    function draw(): void {
        const chart = sources.chart();
        const entry = sources.entry();
        const rows = wanted ? (sources.read()?.rows ?? null) : null;
        // A chart that is not laid out yet has no pixels: its first drawing calls again.
        if (!chart || !entry || typeof chart.convertToPixel !== 'function') {
            if (sources.settled()) return settle(rows, 0);
            return;
        }
        const held = rows ? operationsWithin(rows, sources.days()) : [];
        const present = OPERATION_TYPES.filter((type) => held.some((row) => row.type === type));
        if (present.length === 0 && Object.keys(named).length === 0) return settle(rows, 0);

        // Not laid out yet: the drawing that lays it out calls again.
        if (sources.plotTop() <= 0) return;

        const all = legendNames(sources.translate());
        const names = Object.fromEntries(present.map((type) => [type, all[type]])) as Partial<Record<OperationType, string>>;
        const next = plan(chart, entry, held);
        const marks = next.groups.reduce((sum, group) => sum + group.types.length, 0);
        const key = JSON.stringify([next.isDark, names, baseNames, [...hidden], next.groups.map(groupKey), [...next.data].map(([type, points]) => [type, points.map((point) => [point.value, point.symbolOffset[1]])])]);
        if (key === applied) return settle(rows, marks);

        // Types gone from the rows keep an empty series until the next full rebuild: ECharts cannot take one away in a merge.
        const gone = (Object.keys(named) as OperationType[]).filter((type) => !(type in names));
        chart.dispatchAction({type: 'hideTip'});
        chart.setOption({
            legend: legendOf(next.isDark, next.scope, names) as never,
            series: [...seriesOf(next, names), ...(gone.map((type) => ({id: `${SERIES_ID}${type}`, type: 'scatter', data: []})) as unknown as SeriesOption[])],
        });
        named = {...named, ...names};
        applied = key;
        painted = marks === 0;
        if (marks > 0)
            awaitPaint(
                chart,
                present.filter((type) => next.data.has(type)).map((type) => operationSymbol(type, next.isDark, next.scope)),
            );
        settle(rows, marks);
    }

    function settle(rows: readonly OperationRow[] | null, marks: number): void {
        drawnRows = rows;
        count = marks;
    }

    /** Painted: the frame is out, the symbols are decoded, and the frame that shows them is out too. */
    function awaitPaint(chart: ECharts, symbols: string[]): void {
        const mine = ++sending;
        const finished = () => {
            chart.off('finished', finished);
            void decoded(symbols).then(() => requestAnimationFrame(() => requestAnimationFrame(() => mine === sending && (painted = true))));
        };
        chart.on('finished', finished);
    }

    function groupKey(group: OperationGroup): unknown {
        return [group.x, group.types.map((mark) => mark.rows.map((row) => row.id))];
    }

    /** A full option replaced every series and the legend: the marks have to come back. */
    function afterFullOption(names: string[]): void {
        baseNames = names;
        named = {};
        applied = null;
    }

    /** Listens to the legend while the chart lives; the returned function stops it. */
    function attach(chart: ECharts): () => void {
        const onLegend = (event: unknown) => {
            const {selected = {}} = event as {selected?: Record<string, boolean>};
            lineOff = new Set(baseNames.filter((name) => selected[name] === false));
            const next = new Set(hidden);
            for (const type of Object.keys(named) as OperationType[]) {
                if (selected[named[type]!] === false) next.add(type);
                else if (named[type]! in selected) next.delete(type);
            }
            if (next.size !== hidden.size || [...next].some((type) => !hidden.has(type))) {
                hidden = next;
                setUserStorage(HIDDEN_KEY, OPERATION_TYPES.filter((type) => next.has(type)).join(','));
            }
            draw();
        };
        chart.on('legendselectchanged', onLegend);
        return () => {
            chart.off('legendselectchanged', onLegend);
            sending += 1;
            painted = true;
            lineOff = new Set();
            afterFullOption([]);
        };
    }

    return {
        get shown() {
            return shown;
        },
        get wanted() {
            return wanted;
        },
        get status() {
            return status;
        },
        get count() {
            return sources.empty() ? 0 : count;
        },
        toggle,
        draw,
        afterFullOption,
        attach,
    };
}
