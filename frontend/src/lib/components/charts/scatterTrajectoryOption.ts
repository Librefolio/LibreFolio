/**
 * scatterTrajectoryOption — the moving risk/return chart at one position of the time bar, as an ECharts option.
 *
 * It starts from today's chart (`scatterChartHelpers.ts`: same grid, axes, colours, symbols) and adds what time brings:
 * four tinted quadrants, the published line and its ghost, the paths, the uncertainty bars, the names. Where everything
 * is comes from `scatterTrajectory.ts`; the zoom is the component's, which sets it once and lets the reader keep it.
 */

import {timeMonthLabel} from '$lib/components/ui/date/timeBarPosition';
import {chartNeutrals} from '$lib/theme/chartTheme';
import {escapeHtml} from '$lib/utils/core/escapeHtml';
import {formatFixed} from '$lib/utils/core/formatFixed';
import {formatPercent} from '$lib/utils/core/formatPercent';
import {uiLocale} from '$lib/stores/app/uiLocale';
import {AREA_SCALE_BY_SYMBOL, colorForRole, MIN_SYMBOL_PX, scatterFrame, selectedColor, SELECTED_SYMBOL_SCALE, symbolSizeForWeight, SYMBOL_BY_ROLE} from './scatterChartHelpers';
import {
    drawnAt,
    GHOST_DAYS,
    isHeld,
    lineAt,
    monthStops,
    nearestInstant,
    pathPieces,
    pieceStyle,
    placeNames,
    positionDaysBefore,
    quadrantCentreAt,
    sampleAt,
    splitPath,
    trajectoryAxes,
    type Coordinates,
    type DrawnPoint,
    type QuadrantCentre,
    type Trajectory,
    type TrajectoryAxes,
    type TrajectorySample,
    type TrajectorySubject,
} from './scatterTrajectory';

/** The words of the moving chart, already translated by the caller. */
export interface TrajectoryLabels {
    quadrants: {efficient: string; volatile: string; defensive: string; stress: string; stressShort: string};
    /** The unit of an uncertainty: «points». */
    points: string;
    /** «In the window it returned». */
    windowReturn: string;
    /** The tooltip's line under the name: what the dot weighs, or what it is, and the day. */
    detail: (subject: TrajectorySubject, sample: TrajectorySample, date: string) => string;
}

/** What `ScatterChart` needs to draw subjects over time. */
export interface TrajectoryView {
    data: Trajectory;
    /** An index into `data.dates`, fractional between two: the time bar's position. */
    position: number;
    centre?: QuadrantCentre;
    /** The zoom is kept while this stays the same: the window. */
    zoomKey?: string;
    /** `showAll` names the button that leaves the zoom. */
    labels: TrajectoryLabels & {showAll: string};
}

export interface TrajectoryOptionInput {
    trajectory: Trajectory;
    position: number;
    centre?: QuadrantCentre;
    selectedId?: string | null;
    dark?: boolean;
    /** The element the chart is drawn on: its roles are read there. */
    scope?: Element | null;
    labels: {volatility: string; return: string; capitalMarketLine: string} & TrajectoryLabels;
    /** The drawing's size in pixels. */
    size: {width: number; height: number};
    /** The chart's own value → pixel, once it is drawn with these axes; without it the names are placed by estimate. */
    toPixel?: (point: Coordinates) => Coordinates;
}

/** Below this width: short names, smaller marks, a month name every six. */
export const COMPACT_BELOW_PX = 480;

/** The portfolio's dot, as a share of the largest: it is everything held, and would otherwise hide its neighbours. */
const PORTFOLIO_SIZE = 0.8;
/** A selected dot is never smaller than this. */
const SELECTED_MIN_PX = 12;
/** A benchmark that is not held keeps a fixed size, as on today's chart. */
const BENCHMARK_PX = MIN_SYMBOL_PX * 1.6;
/** The half-width of the small end of an uncertainty bar, in pixels. */
const CAP_PX = 5;
/** A name's letter, at most, as a share of its size: the builder cannot measure the text. */
const NAME_CHAR_SHARE = 0.6;

/** Everything a builder of one series needs about the view. */
interface View {
    input: TrajectoryOptionInput;
    axes: TrajectoryAxes;
    compact: boolean;
    dark: boolean;
    /** Marks and strokes on a narrow chart. */
    scale: number;
    fontSize: number;
    colours: ReturnType<typeof chartNeutrals>;
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Series = Record<string, any>;

function colourOf(view: View, subject: TrajectorySubject): string {
    if (subject.role === 'asset' && subject.id === view.input.selectedId) return selectedColor(view.dark);
    return colorForRole(subject.role, view.dark);
}

/** The quadrants and the lines through their centre, and the 0 % line, on a series of their own with no point. */
function quadrantSeries(view: View): Series {
    const {input, axes, compact, colours} = view;
    const centre = quadrantCentreAt(input.trajectory, input.centre ?? 'benchmark', input.position);
    const {quadrants} = input.labels;
    const area = (name: string, position: string, color: string, from: Coordinates, to: Coordinates) => [
        {name, xAxis: from[0], yAxis: from[1], itemStyle: {color}, label: {position}},
        {xAxis: to[0], yAxis: to[1]},
    ];
    const zero = {yAxis: 0, lineStyle: {type: 'solid', color: colours.trajectory.zeroLine, width: 1.2}};
    const dash = {type: [3, 3], color: colours.trajectory.centreLine, width: 1, opacity: 0.8};
    const {volatility: x, annualReturn: y} = centre ?? {volatility: 0, annualReturn: 0};
    return {
        id: 'quadrants',
        type: 'scatter',
        data: [],
        silent: true,
        z: 0,
        markArea: {
            silent: true,
            label: {color: colours.trajectory.quadrantLabel, fontSize: view.fontSize},
            data: centre
                ? [
                      area(quadrants.efficient, 'insideTopLeft', colours.trajectory.efficient, [axes.x0, y], [x, axes.y1]),
                      area(quadrants.volatile, 'insideTopRight', colours.trajectory.volatile, [x, y], [axes.x1, axes.y1]),
                      area(quadrants.defensive, 'insideBottomLeft', colours.trajectory.defensive, [axes.x0, axes.y0], [x, y]),
                      area(compact ? quadrants.stressShort : quadrants.stress, 'insideBottomRight', colours.trajectory.stress, [x, axes.y0], [axes.x1, y]),
                  ]
                : [],
        },
        markLine: {
            silent: true,
            symbol: 'none',
            label: {show: false},
            data: centre ? [{xAxis: x, lineStyle: dash}, {yAxis: y, lineStyle: dash}, zero] : [zero],
        },
    };
}

/** The published line of the instant, from the risk-free rate to the right edge, and the one of three months before. */
function lineSeries(view: View): Series[] {
    const {input, axes, colours} = view;
    const centre = input.centre ?? 'benchmark';
    const series = (id: string, position: number | null, lineStyle: Series): Series[] => {
        const line = position === null ? null : lineAt(input.trajectory, centre, position);
        if (!line) return [];
        const data = [
            [0, line.riskFreeRate],
            [axes.x1, line.riskFreeRate + line.slope * axes.x1],
        ];
        return [{id, name: input.labels.capitalMarketLine, type: 'line', data, showSymbol: false, silent: true, clip: true, lineStyle, z: 1}];
    };
    const color = colours.riskReturn.capitalMarketLine;
    return [...series('ghost-line', positionDaysBefore(input.trajectory.dates, input.position, GHOST_DAYS), {type: [2, 5], width: 1, color, opacity: 0.6}), ...series('capital-market-line', input.position, {type: 'dashed', width: 1.3, color})];
}

/** The path of a subject in evidence: one short line per piece, because a `line` series has one width and one opacity. */
function pieceSeries(view: View, subject: TrajectorySubject): Series {
    const {input, compact, dark, scale} = view;
    const data = pathPieces(subject, input.trajectory.dates, input.position).map((piece) => {
        const style = pieceStyle(piece, input.position, {compact, dark});
        return [...piece.from, ...piece.to, style.opacity, style.width, style.dotted ? 1 : 0];
    });
    const stroke = colourOf(view, subject);
    return {
        id: `track-${subject.id}`,
        type: 'custom',
        data,
        silent: true,
        clip: true,
        z: 2,
        encode: {x: [0, 2], y: [1, 3]},
        renderItem: (_params: unknown, api: {value: (dimension: number) => number; coord: (value: number[]) => number[]}) => {
            const [x1, y1] = api.coord([api.value(0), api.value(1)]);
            const [x2, y2] = api.coord([api.value(2), api.value(3)]);
            return {type: 'line', shape: {x1, y1, x2, y2}, style: {stroke, lineWidth: api.value(5), opacity: api.value(4), lineCap: 'round', lineDash: api.value(6) ? [0.1, 4.4 * scale] : null}};
        },
    };
}

/** The whole path of another asset: two plain lines, so that the cost does not grow a piece per instant and per asset. */
function greySeries(view: View, subject: TrajectorySubject): Series[] {
    const {input, dark, scale} = view;
    const {past, ahead} = splitPath(subject, input.trajectory.dates, input.position);
    const color = colorForRole('asset', dark);
    const base = {type: 'line', showSymbol: false, silent: true, clip: true, z: 1};
    return [
        {...base, id: `track-${subject.id}`, data: past, lineStyle: {color, width: 1.3 * scale, opacity: dark ? 0.7 : 0.5, cap: 'round', join: 'round'}},
        {...base, id: `ahead-${subject.id}`, data: ahead, lineStyle: {color, width: 1.6 * scale, opacity: dark ? 0.6 : 0.42, cap: 'round', type: [0.1, 4.4 * scale]}},
    ];
}

/** The months along the path of the selected asset. */
function stopSeries(view: View, subject: TrajectorySubject): Series {
    const {input, compact, colours, fontSize} = view;
    const color = colourOf(view, subject);
    const data = monthStops(subject, input.trajectory.dates, input.position, compact).map((stop) => ({
        value: stop.value,
        symbolSize: stop.named ? 6 : 4,
        itemStyle: {color, opacity: stop.opacity, borderColor: colours.trajectory.halo, borderWidth: 1},
        label: {
            show: stop.named,
            formatter: timeMonthLabel(stop.date, uiLocale()),
            position: 'right',
            distance: 4,
            color: colours.trajectory.quadrantLabel,
            fontSize: fontSize - 1,
            opacity: stop.opacity,
            textBorderColor: colours.trajectory.halo,
            textBorderWidth: 3,
        },
    }));
    return {id: `stops-${subject.id}`, type: 'scatter', data, silent: true, z: 2, labelLayout: {hideOverlap: true}};
}

interface Dot {
    subject: TrajectorySubject;
    point: DrawnPoint;
    value: Coordinates;
    size: number;
    held: boolean;
}

function dotSize(view: View, subject: TrajectorySubject, weight: number | null | undefined): number {
    const symbol = SYMBOL_BY_ROLE[subject.role];
    let size: number;
    if (subject.role === 'portfolio') size = symbolSizeForWeight(1) * PORTFOLIO_SIZE;
    else if (subject.role === 'benchmark' && !weight) size = BENCHMARK_PX;
    else size = symbolSizeForWeight(weight ?? undefined) * AREA_SCALE_BY_SYMBOL[symbol];
    size *= view.scale;
    return subject.id === view.input.selectedId ? Math.max(size * SELECTED_SYMBOL_SCALE, SELECTED_MIN_PX) : size;
}

/** Every subject that is there at the head, where it is drawn. */
function placedDots(view: View): Dot[] {
    return view.input.trajectory.subjects.flatMap((subject) => {
        const point = drawnAt(subject, view.input.trajectory.dates, view.input.position);
        if (!point) return [];
        return [{subject, point, value: [point.volatility, point.annualReturn] as Coordinates, size: dotSize(view, subject, point.weight), held: isHeld(subject.role, point.weight)}];
    });
}

/** One scatter series per role, as on today's chart. */
function dotSeries(view: View, dots: Dot[]): Series[] {
    const item = ({subject, value, size, held}: Dot): Series => {
        const color = colourOf(view, subject);
        const selected = subject.id === view.input.selectedId;
        const itemStyle = held ? {color, opacity: subject.role === 'asset' && !selected ? 0.75 : 1} : {color: selected ? view.colours.trajectory.halo : view.colours.trajectory.hollow, borderColor: color, borderWidth: selected ? 2 : 1.4, borderType: [3, 2], opacity: 1};
        return {value, id: subject.id, name: subject.name, symbol: SYMBOL_BY_ROLE[subject.role], symbolSize: size, itemStyle};
    };
    return (['asset', 'benchmark', 'portfolio'] as const).flatMap((role) => {
        const data = dots.filter((dot) => dot.subject.role === role).map(item);
        return data.length === 0 ? [] : [{id: `scatter-${role}`, name: role, type: 'scatter', data, z: role === 'asset' ? 4 : 5}];
    });
}

/** The uncertainty of the dots that have a path in evidence: a cross, how far chance alone moves each one. */
function barSeries(view: View, dots: Dot[]): Series {
    const bars = dots.filter((dot) => dot.point.volatilityError !== undefined && dot.point.annualReturnError !== undefined);
    const colours = bars.map((dot) => colourOf(view, dot.subject));
    return {
        id: 'bars',
        type: 'custom',
        data: bars.map(({value, point}) => [...value, point.volatilityError, point.annualReturnError]),
        silent: true,
        clip: true,
        z: 3,
        encode: {x: 0, y: 1},
        renderItem: (params: {dataIndex: number}, api: {value: (dimension: number) => number; coord: (value: number[]) => number[]}) => {
            const [x, y, dx, dy] = [api.value(0), api.value(1), api.value(2), api.value(3)];
            const [cx, cy] = api.coord([x, y]);
            const top = api.coord([x, y + dy])[1];
            const bottom = api.coord([x, y - dy])[1];
            const left = api.coord([x - dx, y])[0];
            const right = api.coord([x + dx, y])[0];
            const style = {stroke: colours[params.dataIndex], lineWidth: 1.6, opacity: 0.6};
            const line = (x1: number, y1: number, x2: number, y2: number) => ({type: 'line', shape: {x1, y1, x2, y2}, style});
            return {
                type: 'group',
                children: [line(cx, top, cx, bottom), line(cx - CAP_PX, top, cx + CAP_PX, top), line(cx - CAP_PX, bottom, cx + CAP_PX, bottom), line(left, cy, right, cy), line(left, cy - CAP_PX, left, cy + CAP_PX), line(right, cy - CAP_PX, right, cy + CAP_PX)],
            };
        },
    };
}

/** The names beside the dots in evidence, on a series of labels alone, so that they can be kept apart. */
function nameSeries(view: View, dots: Dot[]): Series {
    const {input, axes, compact, colours, fontSize} = view;
    const estimate = ([x, y]: Coordinates): Coordinates => [(x / axes.x1) * input.size.width, ((axes.y1 - y) / (axes.y1 - axes.y0)) * input.size.height];
    const toPixel = input.toPixel ?? estimate;
    const spots = dots.map((dot) => toPixel(dot.value));
    const sides = placeNames(spots);
    const edge = toPixel([axes.x0, 0])[0];
    // A function: a string would be read as an ECharts template (`{a}`), and a name is someone's text.
    const written = dots.map((dot) => (compact && dot.subject.shortName) || dot.subject.name);
    /** Beside its dot; under it, from the plot's edge on, where the side it asked for would write across the axis. */
    const place = ({size}: Dot, index: number) => {
        const [x] = spots[index];
        const width = written[index].length * (fontSize + 1) * NAME_CHAR_SHARE;
        const reach = {right: 0, left: size / 2 + 5 + width, bottom: width / 2}[sides[index]];
        if (x - reach >= edge) return {position: sides[index], distance: size / 2 + 5};
        return {position: [Math.max(-size / 2, edge - x + 2), size / 2 + 3], align: 'left', verticalAlign: 'top'};
    };
    return {
        id: 'names',
        type: 'scatter',
        data: dots.map((dot, index) => ({
            value: dot.value,
            label: {
                formatter: () => written[index],
                ...place(dot, index),
                fontStyle: dot.held ? 'normal' : 'italic',
            },
        })),
        silent: true,
        z: 6,
        symbolSize: 1,
        itemStyle: {color: colours.trajectory.hollow},
        label: {show: true, color: colours.trajectory.name, fontSize: fontSize + 1, fontWeight: 600, textBorderColor: colours.trajectory.halo, textBorderWidth: 3},
    };
}

export interface TrajectoryOptionResult {
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    option: Record<string, any>;
    /** The dots drawn at this position. */
    dotCount: number;
    /** No sample of any instant can be placed. */
    isEmpty: boolean;
}

export function buildTrajectoryOption(input: TrajectoryOptionInput): TrajectoryOptionResult {
    const compact = input.size.width < COMPACT_BELOW_PX;
    const axes = trajectoryAxes(input.trajectory, compact);
    if (!axes) return {option: {series: []}, dotCount: 0, isEmpty: true};

    const dark = input.dark ?? false;
    const view: View = {input, axes, compact, dark, scale: compact ? 0.75 : 1, fontSize: compact ? 10 : 11, colours: chartNeutrals(dark, input.scope)};
    const {subjects} = input.trajectory;
    const selected = subjects.find((subject) => subject.id === input.selectedId);
    const inEvidence = subjects.filter((subject) => subject.role !== 'asset' || subject === selected);
    const dots = placedDots(view);
    const starred = inEvidence.flatMap((subject) => dots.filter((dot) => dot.subject === subject));
    const frame = scatterFrame(dark, input.labels, input.scope);

    return {
        dotCount: dots.length,
        isEmpty: false,
        option: {
            // The time bar moves the dots itself, between two instants: the chart's own animation would fight it.
            animation: false,
            grid: frame.grid,
            xAxis: {...frame.xAxis, min: axes.x0, max: axes.x1},
            // The axis ends where the data do, which may be a few points past its last round tick: ECharts then leaves that
            // end unwritten rather than write two ticks on each other.
            yAxis: {...frame.yAxis, min: axes.y0, max: axes.y1, axisLabel: {...frame.yAxis.axisLabel, hideOverlap: true, textMargin: [3, 0]}},
            series: [
                quadrantSeries(view),
                ...lineSeries(view),
                ...subjects.filter((subject) => !inEvidence.includes(subject)).flatMap((subject) => greySeries(view, subject)),
                ...inEvidence.map((subject) => pieceSeries(view, subject)),
                ...(selected?.role === 'asset' ? [stopSeries(view, selected)] : []),
                barSeries(view, starred),
                ...dotSeries(view, dots),
                nameSeries(view, starred),
            ],
        },
    };
}

/**
 * The box over a dot: name, what it is, the two measures with their uncertainty, what it returned. Every figure is the
 * published one of the instant nearest to the head — never the mix the dot is drawn at.
 */
export function trajectoryTooltip(input: TrajectoryOptionInput, id: string): string {
    const subject = input.trajectory.subjects.find((one) => one.id === id);
    if (!subject) return '';
    const date = input.trajectory.dates[nearestInstant(input.trajectory.dates, input.position)];
    const sample = sampleAt(subject, date);
    if (!sample) return '';

    const {labels} = input;
    const {muted} = chartNeutrals(input.dark ?? false, input.scope).tooltip.box;
    const soft = `color:${muted}`;
    const percent = (value: number, signed: boolean) => formatPercent(value, {scale: 100, signed, digits: 1});
    const spread = (error: number | undefined, digits: number) => (error === undefined ? '' : ` <span style="${soft}">± ${formatFixed(error * 100, digits)} ${escapeHtml(labels.points)}</span>`);
    return [
        `<div style="font-weight:600">${escapeHtml(subject.name)}</div>`,
        `<div style="${soft}">${escapeHtml(labels.detail(subject, sample, date))}</div>`,
        `<div style="margin-top:4px">${escapeHtml(labels.volatility)}: ${percent(sample.volatility, false)}${spread(sample.volatilityError, 1)}</div>`,
        `<div>${escapeHtml(labels.return)}: ${percent(sample.annualReturn, true)}${spread(sample.annualReturnError, 0)}</div>`,
        sample.windowReturn === undefined ? '' : `<div style="${soft}">${escapeHtml(labels.windowReturn)}: ${percent(sample.windowReturn, true)}</div>`,
    ].join('');
}
