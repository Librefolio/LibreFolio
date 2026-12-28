/**
 * What does a custom series of the lane timeline draw? ECharts asks `renderItem` for each datum; a recorder of ECharts never does. This asks it
 * the way ECharts would, over the axis, the window and the grid of the option itself, and gives the elements back as a flat list.
 *
 * Only what `renderItem` may count on is there: `dataIndex`, `coordSys`, `api.value`, `api.coord`, `api.size`, `api.getWidth`, `api.getHeight`.
 */

export interface DrawnElement {
    type: string;
    silent?: boolean;
    invisible?: boolean;
    shape?: any;
    style?: any;
    children?: DrawnElement[];
    [key: string]: any;
}

export interface DrawnDatum {
    /** The datum of the series, as a click on it hands it over. */
    datum: any;
    /** Every element of it but the groups, in drawing order. */
    elements: DrawnElement[];
}

export interface Box {
    left: number;
    right: number;
    top: number;
    bottom: number;
}

/** The plot of a lane timeline `width` px wide whose lanes are `laneHeight` px high. */
export function plotOf(option: any, width: number, laneHeight: number) {
    const {left, right, top} = option.grid;
    return {x: left as number, y: top as number, width: width - left - right, height: laneHeight * option.yAxis.data.length};
}

/** Every datum of the series `id`, drawn; none when the option has no such series. */
export function drawCustomSeries(option: any, id: string, width: number, laneHeight: number): DrawnDatum[] {
    const series = option.series.find((entry: any) => entry.id === id);
    if (!series) return [];
    if (typeof series.renderItem !== 'function') throw new Error(`the series «${id}» has no renderItem`);
    const plot = plotOf(option, width, laneHeight);
    const {min, max} = option.xAxis;
    const {start, end} = option.dataZoom[0];
    const from = min + ((max - min) * start) / 100;
    const span = ((max - min) * (end - start)) / 100;
    const flat = (element: DrawnElement | null | undefined): DrawnElement[] => (!element ? [] : element.type === 'group' ? (element.children ?? []).flatMap(flat) : [element]);
    return series.data.map((datum: any, dataIndex: number) => {
        const value = Array.isArray(datum) ? datum : (datum?.value ?? []);
        const api = {
            value: (dimension: number) => value[dimension],
            coord: ([ms, lane]: [number, number]) => [plot.x + ((ms - from) / span) * plot.width, plot.y + ((lane ?? 0) + 0.5) * laneHeight],
            size: ([ms, lanes]: [number, number]) => [(ms / span) * plot.width, (lanes ?? 0) * laneHeight],
            getWidth: () => width,
            getHeight: () => plot.y + plot.height + option.grid.bottom,
        };
        return {datum, elements: flat(series.renderItem({dataIndex, dataIndexInside: dataIndex, seriesId: id, coordSys: {type: 'cartesian2d', ...plot}}, api))};
    });
}

/** The words a list of elements writes. */
export function wordsOf(elements: readonly DrawnElement[]): string[] {
    return elements.filter((element) => element.type === 'text').map((element) => String(element.style?.text ?? ''));
}

/** The room a shape takes, its edge left out; `null` for one with no measure of its own (a text, a path). */
export function boxOf({type, shape}: DrawnElement): Box | null {
    if (type === 'rect') return {left: shape.x, right: shape.x + shape.width, top: shape.y, bottom: shape.y + shape.height};
    if (type === 'circle') return {left: shape.cx - shape.r, right: shape.cx + shape.r, top: shape.cy - shape.r, bottom: shape.cy + shape.r};
    const points: [number, number][] =
        type === 'line'
            ? [
                  [shape.x1, shape.y1],
                  [shape.x2, shape.y2],
              ]
            : (shape?.points ?? []);
    if (points.length === 0) return null;
    const xs = points.map(([x]) => x);
    const ys = points.map(([, y]) => y);
    return {left: Math.min(...xs), right: Math.max(...xs), top: Math.min(...ys), bottom: Math.max(...ys)};
}
