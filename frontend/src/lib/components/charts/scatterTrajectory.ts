/**
 * scatterTrajectory — where everything of the moving risk/return chart is, at one position of the time bar.
 *
 * A **position** is an index into the trajectory's instants, fractional between two of them. The backend publishes each
 * subject at each instant; this file only says where to draw it. `scatterTrajectoryOption.ts` turns the answer into an
 * ECharts option, `ScatterChart.svelte` draws it.
 *
 * @financial-math-exception THE DRAWING BETWEEN TWO INSTANTS, the only one of this chart. While the reader moves the
 * time bar the dot slides: its place, its size, its uncertainty bars and the slope of its line are MIXED from the two
 * neighbouring instants ({@link drawnAt}). It is drawing only: every figure written on screen belongs to one published
 * instant, the nearest ({@link nearestInstant}, {@link sampleAt}). No measure is worked out here — the line through a dot
 * is the slope the backend published, never (return − rate) ÷ volatility.
 */

import {isoToUtcMs} from '$lib/utils/dateOnly';
import type {CapitalMarketLine, RiskReturnRole} from './scatterChartHelpers';

/** A subject on one published instant: its measures on the window ending that day. */
export interface TrajectorySample {
    /** Annualised volatility, as a fraction. */
    volatility: number;
    /** Mean annual return, as a fraction. */
    annualReturn: number;
    volatilityError?: number;
    annualReturnError?: number;
    /** What it really returned over the window. */
    windowReturn?: number;
    /** Share of the portfolio that day. `null`: not held that day. Absent: the perimeter has no weights (a set of assets). */
    weight?: number | null;
    /** The line through this dot, when its answer publishes a slope. */
    line?: CapitalMarketLine;
}

export interface TrajectorySubject {
    id: string;
    name: string;
    /** A shorter name for a narrow chart. */
    shortName?: string;
    role: RiskReturnRole;
    /** By instant. A missing date: the subject has no full window that day, and is not there. */
    samples: Readonly<Record<string, TrajectorySample>>;
}

export interface Trajectory {
    /** The instants, `YYYY-MM-DD`, ascending: the time bar's dates. */
    dates: readonly string[];
    subjects: readonly TrajectorySubject[];
}

/** What the quadrants are centred on: the benchmark or the portfolio of the instant, or today's benchmark, still. */
export type QuadrantCentre = 'benchmark' | 'portfolio' | 'fixed';

/** Where a dot is drawn at a position: between two instants, a mix of the two. */
export type DrawnPoint = Omit<TrajectorySample, 'windowReturn'>;

export interface TrajectoryAxes {
    x0: number;
    x1: number;
    y0: number;
    y1: number;
}

/** A position closer than this to an instant is on it. */
const ON_INSTANT = 1e-6;

/** The ghost line is the line of three months before. */
export const GHOST_DAYS = 91;

function clampIndex(index: number, count: number): number {
    return Math.max(0, Math.min(count - 1, index));
}

/** The published instant the figures of a position belong to. */
export function nearestInstant(dates: readonly string[], position: number): number {
    return clampIndex(Math.round(position), dates.length);
}

/** The subject's sample of a date, when it can be placed. */
export function sampleAt(subject: TrajectorySubject, date: string): TrajectorySample | null {
    const sample = subject.samples[date];
    return sample && Number.isFinite(sample.volatility) && Number.isFinite(sample.annualReturn) ? sample : null;
}

function mix(a: number, b: number, share: number): number {
    return a + (b - a) * share;
}

function mixOptional(a: number | undefined, b: number | undefined, share: number): number | undefined {
    if (a === undefined || b === undefined) return share < 0.5 ? a : b;
    return mix(a, b, share);
}

function mixWeight(a: number | null | undefined, b: number | null | undefined, share: number): number | null | undefined {
    if (typeof a === 'number' && typeof b === 'number') return mix(a, b, share);
    return share < 0.5 ? a : b;
}

function mixLine(a: CapitalMarketLine | undefined, b: CapitalMarketLine | undefined, share: number): CapitalMarketLine | undefined {
    if (!a || !b) return share < 0.5 ? a : b;
    return {riskFreeRate: mix(a.riskFreeRate, b.riskFreeRate, share), slope: mix(a.slope, b.slope, share)};
}

/**
 * Where a subject's dot is at a position, or `null` while it is not there. A subject appears half-way towards its first
 * instant and stays on its last one until the instant where it is missing.
 */
export function drawnAt(subject: TrajectorySubject, dates: readonly string[], position: number): DrawnPoint | null {
    if (dates.length === 0) return null;
    const at = Math.max(0, Math.min(dates.length - 1, position));
    const index = Math.floor(at + ON_INSTANT);
    const share = Math.max(0, at - index);
    const before = sampleAt(subject, dates[index]);
    if (share < ON_INSTANT) return before;
    const after = sampleAt(subject, dates[clampIndex(index + 1, dates.length)]);
    if (!before) return share >= 0.5 ? after : null;
    if (!after) return before;
    return {
        volatility: mix(before.volatility, after.volatility, share),
        annualReturn: mix(before.annualReturn, after.annualReturn, share),
        volatilityError: mixOptional(before.volatilityError, after.volatilityError, share),
        annualReturnError: mixOptional(before.annualReturnError, after.annualReturnError, share),
        weight: mixWeight(before.weight, after.weight, share),
        line: mixLine(before.line, after.line, share),
    };
}

/** An asset below this share of the portfolio, long or short (a negative weight), is not held. */
const HELD_FROM = 0.001;

/** Whether a dot is filled: only an asset can be «not held that day», and only where the perimeter has weights. */
export function isHeld(role: RiskReturnRole, weight: number | null | undefined): boolean {
    return role !== 'asset' || weight === undefined || Math.abs(weight ?? 0) > HELD_FROM;
}

/** The smallest of these steps that cuts `span` in at most `parts`. */
function niceStep(span: number, parts: number): number {
    return [0.01, 0.02, 0.025, 0.05, 0.1, 0.2, 0.25, 0.4, 0.5, 1, 2, 5].find((step) => step >= span / parts) ?? Math.ceil(span / parts);
}

/**
 * The axes of a whole window: wide enough for every subject at every instant, so that they stay still while time runs.
 * Volatility starts at zero; the returns include 0 and the risk-free rate, where the line starts.
 */
export function trajectoryAxes(trajectory: Trajectory, compact = false): TrajectoryAxes | null {
    let widest = 0;
    let low = 0;
    let high = 0;
    let placed = false;
    for (const subject of trajectory.subjects) {
        for (const date of trajectory.dates) {
            const sample = sampleAt(subject, date);
            if (!sample) continue;
            placed = true;
            const rate = sample.line?.riskFreeRate ?? 0;
            widest = Math.max(widest, sample.volatility);
            low = Math.min(low, sample.annualReturn, rate);
            high = Math.max(high, sample.annualReturn, rate);
        }
    }
    if (!placed) return null;
    const pad = (high - low) * 0.05;
    const xStep = niceStep(widest * 1.06 || 0.01, compact ? 4 : 7);
    const yStep = niceStep(high - low + 2 * pad || 0.01, compact ? 5 : 7);
    return {x0: 0, x1: Math.max(1, Math.ceil((widest * 1.06) / xStep)) * xStep, y0: Math.floor((low - pad) / yStep) * yStep, y1: Math.max(1, Math.ceil((high + pad) / yStep)) * yStep};
}

function withRole(trajectory: Trajectory, role: RiskReturnRole): TrajectorySubject | undefined {
    return trajectory.subjects.find((subject) => subject.role === role);
}

/** The subject the chart is read against: the one asked for, else the portfolio. */
function reference(trajectory: Trajectory, centre: QuadrantCentre): TrajectorySubject | undefined {
    const benchmark = centre === 'portfolio' ? undefined : withRole(trajectory, 'benchmark');
    return benchmark ?? withRole(trajectory, 'portfolio');
}

/** Where the four quadrants meet, or `null` when there is nothing to centre them on. */
export function quadrantCentreAt(trajectory: Trajectory, centre: QuadrantCentre, position: number): DrawnPoint | null {
    const subject = reference(trajectory, centre);
    if (!subject) return null;
    return drawnAt(subject, trajectory.dates, centre === 'fixed' ? trajectory.dates.length - 1 : position);
}

/**
 * The line from the risk-free rate at a position: the published line of the benchmark — of the portfolio when the
 * quadrants are centred on it, or when there is no benchmark. It moves with time even when the quadrants are fixed.
 */
export function lineAt(trajectory: Trajectory, centre: QuadrantCentre, position: number): CapitalMarketLine | null {
    const subject = reference(trajectory, centre);
    return (subject && drawnAt(subject, trajectory.dates, position)?.line) ?? null;
}

const DAY_MS = 86_400_000;

/** The position `days` calendar days before another one; `null` before the first instant. */
export function positionDaysBefore(dates: readonly string[], position: number, days: number): number | null {
    if (dates.length === 0) return null;
    const at = Math.max(0, Math.min(dates.length - 1, position));
    const index = Math.floor(at);
    const time = mix(isoToUtcMs(dates[index]), isoToUtcMs(dates[clampIndex(index + 1, dates.length)]), at - index) - days * DAY_MS;
    for (let next = 0; next < dates.length; next++) {
        const nextTime = isoToUtcMs(dates[next]);
        if (nextTime < time) continue;
        if (next === 0) return nextTime === time ? 0 : null;
        const previous = isoToUtcMs(dates[next - 1]);
        return next - 1 + (time - previous) / (nextTime - previous);
    }
    return null;
}

export type Coordinates = [number, number];

export interface PathPiece {
    from: Coordinates;
    to: Coordinates;
    /** The position of its middle, for how far it is from the head. */
    at: number;
    /** Where the dot has still to go. */
    ahead: boolean;
}

function coordinates(point: {volatility: number; annualReturn: number}): Coordinates {
    return [point.volatility, point.annualReturn];
}

/** The path of a subject as one piece per pair of instants, the pair under the head split at the dot. */
export function pathPieces(subject: TrajectorySubject, dates: readonly string[], position: number): PathPiece[] {
    const pieces: PathPiece[] = [];
    const piece = (from: TrajectorySample | DrawnPoint, to: TrajectorySample | DrawnPoint, start: number, end: number) => pieces.push({from: coordinates(from), to: coordinates(to), at: (start + end) / 2, ahead: start >= position - ON_INSTANT});
    for (let index = 0; index < dates.length - 1; index++) {
        const from = sampleAt(subject, dates[index]);
        const to = sampleAt(subject, dates[index + 1]);
        if (!from || !to) continue;
        const dot = position > index + ON_INSTANT && position < index + 1 - ON_INSTANT ? drawnAt(subject, dates, position) : null;
        if (!dot) {
            piece(from, to, index, index + 1);
            continue;
        }
        piece(from, dot, index, position);
        piece(dot, to, position, index + 1);
    }
    return pieces;
}

export interface PieceStyle {
    opacity: number;
    width: number;
    dotted: boolean;
}

/** How fast a path fades away from the head, in instants. */
const FADE_INSTANTS = {wide: 9, compact: 7};
/** A path never fades to nothing: on the dark card a faint one gets lost sooner. */
const FADE_FLOOR = {light: 0.34, dark: 0.5};

function fade(at: number, position: number, compact: boolean): number {
    return Math.exp(-Math.abs(at - position) / (compact ? FADE_INSTANTS.compact : FADE_INSTANTS.wide));
}

/** Opaque and thick near the head, down to a floor far from it; dotted ahead. */
export function pieceStyle(piece: Pick<PathPiece, 'at' | 'ahead'>, position: number, view: {compact: boolean; dark: boolean}): PieceStyle {
    const near = fade(piece.at, position, view.compact);
    const floor = view.dark ? FADE_FLOOR.dark : FADE_FLOOR.light;
    return {opacity: floor + (0.8 - floor) * near, width: (piece.ahead ? 2.3 : 1.5 + 4 * near) * (view.compact ? 0.75 : 1), dotted: piece.ahead};
}

/** The whole path of a subject as two lines that meet at its dot: where it has been, and where it goes. */
export function splitPath(subject: TrajectorySubject, dates: readonly string[], position: number): {past: Coordinates[]; ahead: Coordinates[]} {
    const past: Coordinates[] = [];
    const ahead: Coordinates[] = [];
    dates.forEach((date, index) => {
        const sample = sampleAt(subject, date);
        if (sample) (index <= position + ON_INSTANT ? past : ahead).push(coordinates(sample));
    });
    const dot = drawnAt(subject, dates, position);
    const between = Math.abs(position - Math.round(position)) > ON_INSTANT;
    if (dot && between) past.push(coordinates(dot));
    if (dot && past.length > 0) ahead.unshift(past[past.length - 1]);
    return {past, ahead};
}

export interface MonthStop {
    date: string;
    value: Coordinates;
    opacity: number;
    /** Carries the month's name: one every three, or six on a narrow chart, away from the head. */
    named: boolean;
}

/** The first instant of each new month along a path. */
export function monthStops(subject: TrajectorySubject, dates: readonly string[], position: number, compact: boolean): MonthStop[] {
    const every = compact ? 6 : 3;
    const stops: MonthStop[] = [];
    dates.forEach((date, index) => {
        const sample = sampleAt(subject, date);
        if (!sample || index === 0 || date.slice(0, 7) === dates[index - 1].slice(0, 7)) return;
        stops.push({
            date,
            value: coordinates(sample),
            opacity: 0.35 + 0.65 * fade(index, position, compact),
            named: (Number(date.slice(5, 7)) - 1) % every === 0 && Math.abs(index - position) > 2,
        });
    });
    return stops;
}

export type NameSide = 'right' | 'left' | 'bottom';

/** Two names this close, in pixels, would be written one on the other. */
const NAME_CLEARANCE = {x: 150, y: 22};

/**
 * Where each dot writes its name, given the dots in pixels: of two close ones the left one writes to the left and the
 * other to the right; one with a neighbour on both sides writes below.
 */
export function placeNames(spots: readonly Coordinates[]): NameSide[] {
    return spots.map(([x, y], index) => {
        let near = 0;
        let onTheRight = 0;
        spots.forEach(([otherX, otherY], other) => {
            if (other === index || Math.abs(otherY - y) >= NAME_CLEARANCE.y || Math.abs(otherX - x) >= NAME_CLEARANCE.x) return;
            near += 1;
            // Two dots on the same pixel: the later one counts as the one on the right.
            if (otherX > x || (otherX === x && other > index)) onTheRight += 1;
        });
        if (onTheRight === 0) return 'right';
        return onTheRight === near ? 'left' : 'bottom';
    });
}
