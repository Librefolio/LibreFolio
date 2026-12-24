/**
 * scatterTrajectoryOption — what the moving risk/return chart draws at one position: the ECharts option, series by series.
 *
 * The tracks are made up: weekly instants, round numbers. Colours are read from the roles' stand-ins (no stylesheet).
 */
import * as echarts from 'echarts';
import {describe, expect, it, onTestFinished} from 'vitest';
import {chartNeutrals, RISK_RETURN_COLORS} from '$lib/theme/chartTheme';
import {themed} from '$lib/theme/themePair';
import {buildScatterOption, MIN_SYMBOL_PX, symbolSizeForWeight} from './scatterChartHelpers';
import type {Coordinates, Trajectory, TrajectorySample, TrajectorySubject} from './scatterTrajectory';
import {buildTrajectoryOption, trajectoryTooltip, type TrajectoryOptionInput} from './scatterTrajectoryOption';

const DATES = Array.from({length: 20}, (_, index) => new Date(Date.UTC(2026, 0, 2 + 7 * index)).toISOString().slice(0, 10));
const RATE = 0.02;

function subject(id: string, role: TrajectorySubject['role'], at: (index: number) => Partial<TrajectorySample> | null, extra: Partial<TrajectorySubject> = {}): TrajectorySubject {
    const samples: Record<string, TrajectorySample> = {};
    DATES.forEach((date, index) => {
        const value = at(index);
        if (value) samples[date] = {volatility: 0.1, annualReturn: 0.05, volatilityError: 0.01, annualReturnError: 0.2, windowReturn: 0.04, line: {riskFreeRate: RATE, slope: 0.5}, ...value};
    });
    return {id, name: `name of ${id}`, role, samples, ...extra};
}

const trajectory: Trajectory = {
    dates: DATES,
    subjects: [
        subject('portfolio', 'portfolio', (i) => ({volatility: 0.12, annualReturn: 0.06 + i * 0.001})),
        subject('bench', 'benchmark', (i) => ({volatility: 0.15, annualReturn: 0.08, weight: null, line: {riskFreeRate: RATE, slope: 0.4 + i * 0.01}}), {shortName: 'Bench'}),
        subject('held', 'asset', (i) => ({volatility: 0.2 + i * 0.01, annualReturn: 0.1, weight: 0.25})),
        subject('sold', 'asset', () => ({volatility: 0.25, annualReturn: -0.05, weight: null}), {name: '<b>sold</b>'}),
        subject('young', 'asset', (i) => (i < 15 ? null : {volatility: 0.3, annualReturn: 0.2, weight: 0.1})),
    ],
};

const labels: TrajectoryOptionInput['labels'] = {
    volatility: 'vol',
    return: 'ret',
    capitalMarketLine: 'cml',
    quadrants: {efficient: 'q-eff', volatile: 'q-vol', defensive: 'q-def', stress: 'q-stress', stressShort: 'q-s'},
    points: 'pts',
    windowReturn: 'window',
    detail: (one, sample, date) => `${one.id}|${sample.weight ?? '-'}|${date}`,
};

function build(over: Partial<TrajectoryOptionInput> = {}) {
    return buildTrajectoryOption({trajectory, position: 19, labels, size: {width: 900, height: 420}, ...over});
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Series = Record<string, any>;
const series = (result: ReturnType<typeof build>, id: string): Series => (result.option.series as Series[]).find((one) => one.id === id) as Series;
const ids = (result: ReturnType<typeof build>): string[] => (result.option.series as Series[]).map((one) => one.id);
const dots = (result: ReturnType<typeof build>): Series[] => (result.option.series as Series[]).filter((one) => /^scatter-/.test(one.id)).flatMap((one) => one.data);
const dot = (result: ReturnType<typeof build>, id: string): Series => dots(result).find((one) => one.id === id) as Series;

describe('the frame', () => {
    it('is today’s chart’s: same grid and axes, fixed to the window’s limits, without animation', () => {
        const now = buildScatterOption({points: [], labels}).option;
        const moving = build().option;
        expect(moving.grid).toEqual(now.grid);
        expect(moving.xAxis).toMatchObject({...now.xAxis, min: 0});
        expect(moving.yAxis).toMatchObject(now.yAxis);
        expect(moving.xAxis.max).toBeGreaterThan(0.39);
        expect(moving.yAxis.min).toBeLessThan(-0.05);
        expect(moving.animation).toBe(false);
        expect(moving.dataZoom).toBeUndefined();
    });

    it('keeps its axes while time runs', () => {
        const first = build({position: 0}).option;
        const last = build({position: 19}).option;
        expect([first.xAxis.max, first.yAxis.min, first.yAxis.max]).toEqual([last.xAxis.max, last.yAxis.min, last.yAxis.max]);
    });

    it('is empty without a single placeable sample', () => {
        expect(build({trajectory: {dates: DATES, subjects: []}}).isEmpty).toBe(true);
        expect(build().isEmpty).toBe(false);
    });
});

describe('the quadrants and the lines through them', () => {
    it('are four tinted areas meeting at the centre, with their names, and the 0 % line', () => {
        const quadrants = series(build(), 'quadrants');
        const {trajectory: colours} = chartNeutrals(false);
        expect(quadrants.markArea.data.map((area: Series[]) => [area[0].name, area[0].itemStyle.color])).toEqual([
            ['q-eff', colours.efficient],
            ['q-vol', colours.volatile],
            ['q-def', colours.defensive],
            ['q-stress', colours.stress],
        ]);
        expect(quadrants.markArea.data[0][1]).toMatchObject({xAxis: 0.15});
        expect(quadrants.markLine.data.map((line: Series) => line.xAxis ?? line.yAxis)).toEqual([0.15, 0.08, 0]);
    });

    it('use the short name of the worst quadrant on a narrow chart', () => {
        expect(series(build({size: {width: 360, height: 330}}), 'quadrants').markArea.data[3][0].name).toBe('q-s');
    });

    it('are absent without a centre, and the 0 % line stays', () => {
        const lab = build({trajectory: {dates: DATES, subjects: [trajectory.subjects[2]]}});
        expect(series(lab, 'quadrants').markArea.data).toEqual([]);
        expect(series(lab, 'quadrants').markLine.data.map((line: Series) => line.yAxis)).toEqual([0]);
        expect(ids(lab)).not.toContain('capital-market-line');
    });

    it('draw the published line of the instant to the right edge, and its ghost of three months before', () => {
        const result = build({position: 16});
        const edge = result.option.xAxis.max;
        expect(series(result, 'capital-market-line').data).toEqual([
            [0, RATE],
            [edge, RATE + (0.4 + 16 * 0.01) * edge],
        ]);
        expect(series(result, 'ghost-line').data[1][1]).toBeCloseTo(RATE + (0.4 + 3 * 0.01) * edge, 10);
        expect(ids(build({position: 5}))).not.toContain('ghost-line');
    });
});

describe('the paths', () => {
    it('are pieces for portfolio, benchmark and the selected asset, two plain lines for the others', () => {
        const result = build({position: 10, selectedId: 'held'});
        for (const id of ['portfolio', 'bench', 'held']) expect(series(result, `track-${id}`).type).toBe('custom');
        expect(series(result, 'track-sold').type).toBe('line');
        expect(series(result, 'ahead-sold').lineStyle.type).toBeDefined();
        expect(ids(result)).not.toContain('ahead-held');
    });

    it('draw each piece with its own opacity and width, dotted ahead of the dot', () => {
        const track = series(build({position: 10}), 'track-bench');
        const api = (index: number) => ({value: (dimension: number) => track.data[index][dimension], coord: ([x, y]: number[]) => [x * 100, y * 100]});
        const past = track.renderItem({dataIndex: 0}, api(0));
        const ahead = track.renderItem({dataIndex: 15}, api(15));
        expect(past.type).toBe('line');
        expect(past.shape).toEqual({x1: 15, y1: 8, x2: 15, y2: 8});
        expect(past.style.lineDash).toBeNull();
        expect(ahead.style.lineDash).not.toBeNull();
        expect(past.style.opacity).toBeGreaterThan(0.34);
        expect(past.style.stroke).toBe(themed(RISK_RETURN_COLORS.benchmark, false));
    });

    it('mark the months along the selected asset only', () => {
        expect(ids(build({selectedId: 'held'}))).toContain('stops-held');
        expect(ids(build({selectedId: 'bench'})).filter((id) => id.startsWith('stops-'))).toEqual([]);
        expect(ids(build()).filter((id) => id.startsWith('stops-'))).toEqual([]);
    });
});

describe('the uncertainty bars', () => {
    it('cross the dots that have a path, as long as their published errors', () => {
        const bars = series(build({selectedId: 'held'}), 'bars');
        expect(bars.data.map((bar: number[]) => bar.slice(2))).toEqual([
            [0.01, 0.2],
            [0.01, 0.2],
            [0.01, 0.2],
        ]);
        const api = {value: (dimension: number) => bars.data[0][dimension], coord: ([x, y]: number[]) => [x * 1000, y * 1000]};
        const cross = bars.renderItem({dataIndex: 0}, api);
        expect(cross.type).toBe('group');
        expect(cross.children).toHaveLength(6);
    });
});

describe('the dots', () => {
    it('are one series per role, placed where the head is, the absent left out', () => {
        const result = build({position: 10});
        expect(ids(result).filter((id) => id.startsWith('scatter-'))).toEqual(['scatter-asset', 'scatter-benchmark', 'scatter-portfolio']);
        expect(dot(result, 'held').value[0]).toBeCloseTo(0.3, 10);
        expect(dot(result, 'held').value[1]).toBe(0.1);
        expect(dot(result, 'young')).toBeUndefined();
        expect(result.dotCount).toBe(4);
    });

    it('take their size from the weight of the day, the benchmark a diamond, the portfolio its own size', () => {
        const result = build();
        expect(dot(result, 'held').symbolSize).toBeCloseTo(symbolSizeForWeight(0.25), 10);
        expect(dot(result, 'bench').symbol).toBe('diamond');
        expect(dot(result, 'bench').symbolSize).toBeCloseTo(MIN_SYMBOL_PX * 1.6, 10);
        expect(dot(result, 'portfolio').symbolSize).toBeCloseTo(symbolSizeForWeight(1) * 0.8, 10);
    });

    it('draw a short position filled, as large as a holding of the same weight', () => {
        const short = subject('short', 'asset', () => ({volatility: 0.2, annualReturn: 0.1, weight: -0.25}));
        const result = build({trajectory: {...trajectory, subjects: [...trajectory.subjects, short]}});

        expect(dot(result, 'short').symbolSize).toBeCloseTo(symbolSizeForWeight(0.25), 10);
        expect(dot(result, 'short').itemStyle).toEqual(dot(result, 'held').itemStyle);
    });

    it('are empty and dashed for an asset not held that day', () => {
        const unheld = dot(build(), 'sold');
        expect(unheld.itemStyle).toMatchObject({color: chartNeutrals(false).trajectory.hollow, borderColor: themed(RISK_RETURN_COLORS.other, false), borderType: [3, 2]});
    });

    it('turn the selected asset green and larger, and leave the benchmark its colour', () => {
        const chosen = dot(build({selectedId: 'held'}), 'held');
        expect(chosen.itemStyle).toMatchObject({color: themed(RISK_RETURN_COLORS.selected, false), opacity: 1});
        expect(chosen.symbolSize).toBeCloseTo(symbolSizeForWeight(0.25) * 1.5, 10);
        expect(dot(build({selectedId: 'bench'}), 'bench').itemStyle.color).toBe(themed(RISK_RETURN_COLORS.benchmark, false));
    });
});

describe('the names beside the dots', () => {
    it('name the portfolio, the benchmark and the selected asset, short on a narrow chart', () => {
        const names = (result: ReturnType<typeof build>): string[] => series(result, 'names').data.map((name: Series) => name.label.formatter());
        expect(names(build({selectedId: 'held'}))).toEqual(['name of portfolio', 'name of bench', 'name of held']);
        expect(names(build({size: {width: 360, height: 330}}))).toEqual(['name of portfolio', 'Bench']);
    });

    it('write a name as it is, never as an ECharts template', () => {
        const odd = {...trajectory, subjects: [{...trajectory.subjects[0], name: '{a} {b} {c}'}]};
        const label = series(build({trajectory: odd}), 'names').data[0].label;
        expect(label.formatter()).toBe('{a} {b} {c}');
    });

    it('write an asset not held that day in italics', () => {
        const name = series(build({selectedId: 'sold'}), 'names').data.at(-1);
        expect(name.label.fontStyle).toBe('italic');
    });

    it('place close names apart, with the chart’s own pixels when it has them', () => {
        const sides = (toPixel: NonNullable<TrajectoryOptionInput['toPixel']>) => series(build({toPixel, selectedId: 'held'}), 'names').data.map((name: Series) => name.label.position);
        expect(sides(([x]) => [x * 100_000, 0])).toEqual(['right', 'right', 'right']);
        // The plot's left edge at 0, the dots well inside it
        expect(sides(([x]) => [x === 0 ? 0 : 300 + x * 100, 0])).toEqual(['left', 'bottom', 'right']);
    });
});

/** The option as ECharts writes it, drawn twice as the component does: the names placed with the chart's own pixels. */
function written(over: Partial<TrajectoryOptionInput>) {
    const size = over.size ?? {width: 900, height: 420};
    const chart = echarts.init(null, null, {renderer: 'svg', ssr: true, ...size});
    onTestFinished(() => chart.dispose());
    const percent = (value: number): string => `${Math.round(value * 1000) / 10}%`;
    const draw = (more: Partial<TrajectoryOptionInput>): void => {
        const {option} = build({...over, ...more});
        chart.setOption({...option, xAxis: {...option.xAxis, axisLabel: {...option.xAxis.axisLabel, formatter: percent}}, yAxis: {...option.yAxis, axisLabel: {...option.yAxis.axisLabel, formatter: percent}}}, true);
    };
    draw({});
    draw({toPixel: (point) => chart.convertToPixel({gridIndex: 0}, point) as Coordinates});
    const texts = [...chart.renderToSVGString().matchAll(/<text([^>]*)>([^<]*)<\/text>/g)].map(([, attributes, text]) => {
        const [, x, y] = /translate\(([-\d.]+) ([-\d.]+)\)/.exec(attributes) ?? [];
        return {text, anchor: /text-anchor="(\w+)"/.exec(attributes)?.[1], x: Number(x), y: Number(y)};
    });
    return {texts, left: chart.convertToPixel({gridIndex: 0}, [0, 0])[0]};
}

describe('what is written stays readable', () => {
    /** The portfolio and, on its right, the benchmark: close enough that the portfolio's name would be written on the left. */
    const pair = (portfolioVolatility: number): Trajectory => ({
        dates: DATES,
        subjects: [
            subject('portfolio', 'portfolio', () => ({volatility: portfolioVolatility, annualReturn: 0})),
            subject('bench', 'benchmark', () => ({volatility: portfolioVolatility + 0.02, annualReturn: 0, weight: null})),
            subject('far', 'asset', () => ({volatility: 0.9, annualReturn: 0.4, weight: 0.2})),
        ],
    });

    it.each([
        ['wide', {width: 900, height: 420}],
        ['narrow', {width: 360, height: 330}],
    ])('never writes a name across the return axis (%s)', (_name, size) => {
        const {texts, left} = written({trajectory: pair(0.01), size});
        const name = texts.find((one) => one.text === 'name of portfolio')!;
        // Written from its start, at or after the plot's left edge
        expect(name.anchor).toBe('start');
        expect(name.x).toBeGreaterThanOrEqual(left);
    });

    it('still writes a name on the left of its dot where there is room', () => {
        const {texts, left} = written({trajectory: pair(0.5)});
        const name = texts.find((one) => one.text === 'name of portfolio')!;
        expect(name.anchor).toBe('end');
        expect(name.x).toBeGreaterThan(left);
    });

    it('leaves out a last return tick that would be written on its neighbour', () => {
        // The lowest return falls a few points under the last round tick: the axis ends at -160 %, the ticks run by 50
        const falling: Trajectory = {
            dates: DATES,
            subjects: [subject('portfolio', 'portfolio', () => ({volatility: 0.2, annualReturn: -1.45})), subject('far', 'asset', () => ({volatility: 0.9, annualReturn: 0.6, weight: 0.2}))],
        };
        const {texts, left} = written({trajectory: falling});
        const ticks = texts.filter((one) => one.anchor === 'end' && one.x < left && one.text.endsWith('%')).sort((a, b) => a.y - b.y);

        expect(ticks.map((tick) => tick.text)).toContain('-150%');
        const gaps = ticks.slice(1).map((tick, index) => tick.y - ticks[index].y);
        expect(Math.min(...gaps), `ticks ${ticks.map((tick) => tick.text).join(' ')}`).toBeGreaterThanOrEqual(16);
    });
});

describe('the tooltip', () => {
    it('writes the figures of the nearest published instant, never of the mix drawn between two', () => {
        const html = trajectoryTooltip({trajectory, position: 10.4, labels, size: {width: 900, height: 420}}, 'held');
        expect(html).toContain(`held|0.25|${DATES[10]}`);
        expect(html).toContain('30.0%');
        expect(html).not.toContain('30.4%');
        expect(html).toContain('± 1.0 pts');
        expect(html).toContain('± 20 pts');
        expect(html).toContain('window: +4.0%');
        expect(html).not.toContain('undefined');
    });

    it('escapes what it was handed', () => {
        const html = trajectoryTooltip({trajectory, position: 19, labels, size: {width: 900, height: 420}}, 'sold');
        expect(html).toContain('&lt;b&gt;sold&lt;/b&gt;');
        expect(html).not.toContain('<b>sold');
    });

    it('is empty for a subject that is not there, and for an id it does not know', () => {
        const input = {trajectory, position: 3, labels, size: {width: 900, height: 420}};
        expect(trajectoryTooltip(input, 'young')).toBe('');
        expect(trajectoryTooltip(input, 'nobody')).toBe('');
    });
});
