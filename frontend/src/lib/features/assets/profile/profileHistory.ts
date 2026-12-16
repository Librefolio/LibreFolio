/**
 * profileHistory.ts — the big chart of «Storia del dato» (plan 68, E6b; the mock's shot 13): the steps of one voice from
 * its first day, a point where each step starts, coloured by who gave it — the line's colour for a source, its own for
 * a value written by hand —, and the line closed on the last day. Only a voice whose value is a number gets a chart.
 *
 * Every voice gets the lane above it (PF-T3, `historyLane`): a band per value and a mark on the day each is true from.
 *
 * Plain module: the option builder takes its colours from the caller, who reads them from the roles at each draw.
 */
import type {EChartsOption} from 'echarts';
import type {LaneMark, LaneSegment, MarkWho, TimelineLane, TimelinePeriod, TimelineTip} from '$lib/components/charts/timelineLanes';
import {addDays} from '$lib/utils/dateOnly';
import type {ProfileStep, ProfileVoice, ProfileVoices} from './profileStore';
import {chartNumber, type PagePeriod} from './profileTabState';

/** The shapes whose values the chart draws. */
const CHARTED = new Set(['number', 'percentage', 'amount']);

/** Whether «Storia del dato» draws a chart for this voice. */
export function historyCharted(voice: ProfileVoice): boolean {
    return CHARTED.has(voice.shape);
}

/** One point of the chart: where a step starts (`marked`), or where the line closes. `value` null breaks the line. */
export interface HistoryPoint {
    date: string;
    value: number | null;
    /** The step's value as stored: the tooltip writes it as the profile does (an amount with its currency). */
    stored: unknown;
    source: string;
    byHand: boolean;
    marked: boolean;
}

/** The currency of an amount as stored; null for anything else. */
function currencyOf(value: unknown): string | null {
    const currency = (value as {currency?: unknown} | null | undefined)?.currency;
    return typeof currency === 'string' ? currency : null;
}

/**
 * The points of the chart: one where each step starts, and one closing the line on the last day. An amount is drawn in
 * the currency of the last reading (plan §3.7): a step in another currency breaks the line instead of mixing two scales.
 */
export function historyPoints(voice: ProfileVoice, steps: readonly ProfileStep[]): HistoryPoint[] {
    const lastCurrency = voice.shape === 'amount' ? currencyOf([...steps].reverse().find((step) => step.value !== null && step.value !== undefined)?.value) : null;
    const points: HistoryPoint[] = steps.map((step) => {
        const otherCurrency = lastCurrency !== null && currencyOf(step.value) !== lastCurrency;
        return {date: step.date, value: otherCurrency ? null : chartNumber(voice, step.value), stored: step.value, source: step.source, byHand: step.source === 'user', marked: true};
    });
    const last = steps.at(-1);
    const closing = points.at(-1);
    if (last && closing && last.through !== last.date) points.push({...closing, date: String(last.through), marked: false});
    return points;
}

/** The colours of one draw, read from the roles by the caller, and how a day is written on the axis. */
export interface HistoryColors {
    line: string;
    hand: string;
    axisLine: string;
    axisLabel: string;
    gridLine: string;
    /** A day (`YYYY-MM-DD`) as the profile writes it; without it the axis writes ECharts' own. */
    formatDay?: (iso: string) => string;
}

const DAY_MS = 24 * 3600 * 1000;

/** The day of an axis value: ECharts reads `YYYY-MM-DD` as a local midnight, so the day is the local one. */
function dayOf(value: number): string {
    const day = new Date(value);
    return `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, '0')}-${String(day.getDate()).padStart(2, '0')}`;
}

/** The ECharts option of the chart: one stepped line, a point per step in its source's colour, a time axis. */
export function buildHistoryOption(points: readonly HistoryPoint[], colors: HistoryColors): EChartsOption {
    return {
        grid: {left: 8, right: 16, top: 16, bottom: 8, containLabel: true},
        // Days, never hours: a profile value holds a whole day
        xAxis: {type: 'time', minInterval: DAY_MS, axisLine: {lineStyle: {color: colors.axisLine}}, axisLabel: {color: colors.axisLabel, hideOverlap: true, ...(colors.formatDay ? {formatter: (value: number) => colors.formatDay!(dayOf(value))} : {})}, splitLine: {show: false}},
        yAxis: {type: 'value', scale: true, axisLine: {show: false}, axisLabel: {color: colors.axisLabel}, splitLine: {lineStyle: {color: colors.gridLine}}},
        series: [
            {
                type: 'line',
                step: 'end',
                showSymbol: true,
                showAllSymbol: true,
                symbol: 'circle',
                symbolSize: 9,
                connectNulls: false,
                lineStyle: {color: colors.line, width: 2},
                // A dot where each step starts; the point that closes the line on the last day has none
                data: points.map((point) => ({
                    value: [point.date, point.value] as [string, number | null],
                    itemStyle: {color: point.byHand ? colors.hand : colors.line},
                    ...(point.marked ? {} : {symbol: 'none'}),
                })),
            },
        ],
    } as EChartsOption;
}

// =============================================================================
// The classification's timeline (PF-T2, plan PF)
// =============================================================================

/** The words the lanes carry, already translated and formatted by the caller. */
export interface CompositionLaneText {
    geography: string;
    sector: string;
    /** The tooltip row's label: «Who wrote it». */
    whoLabel: string;
    /** A day as the profile writes it. */
    day: (iso: string) => string;
    /** The name of who wrote a version: a source's name, «written by you», «before the profile». */
    who: (source: string) => string;
}

/** Who wrote a version, for the mark's tone: a hand (`user`), the value from before the profile (`legacy`), else a source. */
function whoOf(source: string): MarkWho {
    if (source === 'user') return 'hand';
    if (source === 'legacy') return 'before';
    return 'source';
}

/**
 * The lanes of the classification's timeline: one for the countries, one for the sectors, a mark for each version the
 * stepper offers (`days`: a version merged into a newer one of the same «dati al» has no mark of its own, as it has no
 * stop of its own). Marks go from the oldest to the newest, as the chart groups them in that order.
 */
export function compositionLanes(voices: ProfileVoices, days: readonly string[], text: CompositionLaneText): TimelineLane[] {
    const offered = new Set(days);
    const lane = (id: 'geography' | 'sector', label: string): TimelineLane => ({
        id,
        label,
        marks: (voices[id] ?? [])
            .filter((step) => offered.has(step.date))
            .map((step) => {
                const tip: TimelineTip = {title: text.day(step.date), rows: [[text.whoLabel, text.who(step.source)]]};
                return {day: step.date, who: whoOf(step.source), pickable: true, tip};
            })
            .sort((a, b) => a.day.localeCompare(b.day)),
    });
    return [lane('geography', text.geography), lane('sector', text.sector)];
}

/**
 * The axis of the classification's timeline: the page's period, widened where a version lies outside it, never cut. For
 * «Tutti» it opens on the oldest version (the period's own start is «the beginning of time»); with no period, on the
 * versions alone. `days` may come in any order.
 */
export function compositionAxis(days: readonly string[], period?: PagePeriod): {start: string; end: string} {
    const sorted = [...days].sort();
    const first = sorted[0];
    const last = sorted.at(-1);
    const from = (period && !period.all ? period.start : first) ?? '';
    const to = period?.end ?? last ?? '';
    return {start: first && first < from ? first : from, end: last && last > to ? last : to};
}

// =============================================================================
// The lane of «Storia del dato» (PF-T3, plan PF)
// =============================================================================

/** The words the lane carries, already translated and formatted by the caller. */
export interface HistoryLaneText {
    /** The voice's name, at the lane's left. */
    label: string;
    /** The tooltip row's label of a mark: «Who wrote it». */
    whoLabel: string;
    /** The tooltip row's label of a band: «True from». */
    whenLabel: string;
    day: (iso: string) => string;
    who: (source: string) => string;
    /** A stored value as the profile writes it. */
    value: (stored: unknown) => string;
}

/** The shapes whose value does not fit in a band: a thin one, the chart or the table says the rest. */
const THIN = new Set(['map', 'table']);

/** The longest title of a band's tooltip: a description would fill the screen. */
const TIP_LENGTH = 80;

/**
 * The lane of one voice: a band from the day each value is true from to the day the next one is (the last one to the
 * axis' end), the value written inside it, and a mark on that first day, in the tone of who wrote it. A value written by
 * hand stands on its «true from», whenever it was written (PF-D13). The band holding `cursor` is lit.
 */
export function historyLane(voice: ProfileVoice, steps: readonly ProfileStep[], axisEnd: string, cursor: string | undefined, text: HistoryLaneText): TimelineLane {
    const thin = THIN.has(voice.shape);
    return {
        id: voice.key,
        label: text.label,
        segments: steps.map((step, index): LaneSegment => {
            const next = steps[index + 1]?.date;
            const to = next ?? axisEnd;
            const on = cursor !== undefined && step.date <= cursor && (next ? cursor < next : cursor <= to);
            if (thin) return {from: step.date, to, kind: 'thin', on};
            // One line: a band has no room for a text's own line breaks
            const stored = step.value === null || step.value === undefined ? '' : text.value(step.value).replace(/\s+/g, ' ').trim();
            const written = stored || '—';
            const title = written.length > TIP_LENGTH ? `${written.slice(0, TIP_LENGTH)}…` : written;
            return {from: step.date, to, kind: 'text', text: written, on, tip: {title, rows: [[text.whenLabel, text.day(step.date)]]}};
        }),
        marks: steps.map((step): LaneMark => ({day: step.date, who: whoOf(step.source), pickable: true, tip: {title: text.day(step.date), rows: [[text.whoLabel, text.who(step.source)]]}})),
    };
}

/** The narrowest axis of the lane, in days: a datum written today still has one. */
const HISTORY_MIN_DAYS = 30;

/**
 * The axis of the lane: the whole history, from the first value to today, or to «a» (the period's end) when it is later.
 * It starts at «a» when «a» is before the first value, so the mark of the period stays on it.
 */
export function historyAxis(steps: readonly ProfileStep[], period: PagePeriod | undefined, today: string): {start: string; end: string} {
    const days = steps.map((step) => step.date);
    const end = [today, period?.end ?? today, ...days].reduce((latest, day) => (day > latest ? day : latest));
    const first = [...days, period?.end ?? today].reduce((earliest, day) => (day < earliest ? day : earliest), end);
    const floor = addDays(end, -HISTORY_MIN_DAYS);
    return {start: first < floor ? first : floor, end};
}

/** The band of the page's period on that axis (PF-D41): cut to it; «Tutti» starts where the axis does. */
export function historyPeriod(axis: {start: string; end: string}, period: PagePeriod | undefined): TimelinePeriod | undefined {
    if (!period) return undefined;
    return {from: period.all || period.start < axis.start ? axis.start : period.start, to: period.end};
}
