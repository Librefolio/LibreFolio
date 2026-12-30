/**
 * l3Trajectory — L3 over time (release 1.5, Trajectory): what the table and the moving chart read off the joined tracks
 * (`joinTracks`) at one instant of the time bar, and which window the section opens with. Pure.
 *
 * Nothing is computed here but calendar arithmetic (where a window starts): every figure is the one the backend published
 * for that subject and instant.
 */
import type {RiskReturnPoint} from '$lib/components/charts/scatterChartHelpers';
import type {Trajectory, TrajectorySample, TrajectorySubject} from '$lib/components/charts/scatterTrajectory';
import type {RiskReturnOutside, RiskReturnRow} from '$lib/features/risk/riskReturnLevel';
import type {TrajectoryPoint, TrajectoryPortfolio, TrajectoryTrack, TrajectoryTracks} from '$lib/features/risk/trajectoryLayers';
import {addDays, daysBetween} from '$lib/utils/dateOnly';

export type AbsenceStretch = TrajectoryTrack['absent'][number];
export type AbsenceReason = AbsenceStretch['reason'];

/** The sentences a row's dashes and italics carry, already translated. */
export interface L3TrajectoryTexts {
    /** A weight's dash on a day the asset was not held. */
    notHeld: (day: string) => string;
    /** A weight's dash on a day it was held without a value. */
    weightUnknown: (day: string) => string;
    /** Why a subject has no point that day, and the first day it has one again (null: never, with this window). */
    absent: (name: string, reason: AbsenceReason, appearsOn: string | null) => string;
}

export interface L3TrajectoryInput {
    tracks: TrajectoryTracks;
    /** The instant every written figure belongs to: the one nearest the time bar. */
    instant: string;
    /** The instant the table sorts by while the time bar moves; absent: the one it shows. */
    sortInstant?: string;
    benchmarkId: number | null;
    assetNames: Readonly<Record<number, string>>;
    portfolioLabel: string;
    /** What a narrow chart writes beside the benchmark's dot, in place of its name (B26). */
    benchmarkLabel: string;
    texts: L3TrajectoryTexts;
    /**
     * A selection, in the page's order (the lab): every selected asset has its row, figures or not, and an asset of older
     * tracks that is no longer selected has none. Absent: the tracks' own assets, heaviest first.
     */
    order?: readonly number[];
}

/** The stretch `day` falls in, if the subject is absent that day. */
export function absenceAt(absent: readonly AbsenceStretch[], day: string): AbsenceStretch | null {
    return absent.find((stretch) => stretch.first <= day && day <= stretch.last) ?? null;
}

/** The first instant after `day` that has a point. */
function firstPointAfter(points: Readonly<Record<string, unknown>>, instants: readonly string[], day: string): string | null {
    return instants.find((instant) => instant > day && instant in points) ?? null;
}

/** A holding on one day: its share, `null` when it was not held, `'unknown'` when held without a value. */
function weightOn(portfolio: TrajectoryPortfolio, assetId: number, day: string): number | 'unknown' | null {
    const holding = portfolio.holdings[`asset:${assetId}`];
    if (!holding) return null;
    const weight = holding.weights[day];
    if (weight !== undefined) return weight;
    return holding.unvalued.includes(day) ? 'unknown' : null;
}

type Measures = Pick<RiskReturnRow, 'volatility' | 'expectedReturn' | 'sortino' | 'sharpe' | 'beta' | 'correlation' | 'activeReturn' | 'trackingError' | 'informationRatio'>;

const NO_MEASURES: Measures = {volatility: null, expectedReturn: null, sortino: null, sharpe: null, beta: null, correlation: null, activeReturn: null, trackingError: null, informationRatio: null};

/** A layer that is not there leaves its figures `undefined`: «not calculated here», never «not measurable». */
function measuresOf(point: TrajectoryPoint | undefined): Measures {
    if (!point) return NO_MEASURES;
    const {x, y, sortino, sharpe, beta, correlation, active_return, tracking_error, information_ratio} = point;
    return {volatility: x, expectedReturn: y, sortino, sharpe, beta, correlation, activeReturn: active_return, trackingError: tracking_error, informationRatio: information_ratio};
}

/** One subject of the table: an asset of the scope, a holding, the benchmark or the portfolio. */
interface Entry {
    assetId: number;
    name: string;
    role?: 'portfolio' | 'benchmark';
    added?: boolean;
    points: Readonly<Record<string, TrajectoryPoint>>;
    absent: readonly AbsenceStretch[];
    /** Where the «it appears on» day is read from, when the track says it. */
    appearsOn?: string | null;
}

/**
 * The subjects of the tracks and the holdings never priced, the same at every instant: assets heaviest at the last one
 * first, or in the order of the selection.
 */
function entriesOf({tracks, benchmarkId, assetNames, portfolioLabel, order}: L3TrajectoryInput): Entry[] {
    const entries: Entry[] = [];
    const {portfolio} = tracks;
    if (portfolio) entries.push({assetId: 0, name: portfolioLabel, role: 'portfolio', added: true, points: portfolio.points, absent: portfolio.absent, appearsOn: portfolio.appearsOn});

    const assets = new Map<number, Entry>();
    for (const track of Object.values(tracks.subjects)) {
        const name = assetNames[track.assetId] ?? track.label;
        const entry: Entry = {assetId: track.assetId, name, points: track.points, absent: track.absent};
        if (track.role === 'benchmark') entries.push({...entry, role: 'benchmark', added: true});
        else assets.set(track.assetId, track.assetId === benchmarkId ? {...entry, role: 'benchmark'} : entry);
    }
    for (const holding of Object.values(portfolio?.holdings ?? {})) {
        if (!assets.has(holding.assetId)) assets.set(holding.assetId, {assetId: holding.assetId, name: assetNames[holding.assetId] ?? holding.label, points: {}, absent: []});
    }

    if (order) return [...entries, ...order.map((assetId) => assets.get(assetId) ?? {assetId, name: assetNames[assetId] ?? `#${assetId}`, points: {}, absent: []})];

    const last = tracks.instants[tracks.instants.length - 1] ?? '';
    const heaviness = (assetId: number): number => {
        const weight = portfolio ? weightOn(portfolio, assetId, last) : null;
        return typeof weight === 'number' ? weight : -Infinity;
    };
    const ordered = [...assets.values()].sort((left, right) => heaviness(right.assetId) - heaviness(left.assetId) || left.assetId - right.assetId);
    return [...entries, ...ordered];
}

function rowAt(entry: Entry, day: string, input: L3TrajectoryInput): RiskReturnRow {
    const {tracks, texts} = input;
    const point = entry.points[day];
    const row: RiskReturnRow = {assetId: entry.assetId, name: entry.name, ...measuresOf(point)};
    if (entry.role) row.role = entry.role;
    if (entry.added) row.added = true;
    if (entry.role === 'benchmark') row.isReference = true;

    if (entry.role === 'portfolio') row.weight = 1;
    else if (entry.added)
        row.weight = null; // a benchmark nobody holds
    else if (tracks.portfolio) {
        const weight = weightOn(tracks.portfolio, entry.assetId, day);
        row.weight = typeof weight === 'number' ? weight : null;
        if (weight === 'unknown') row.weightUnknown = texts.weightUnknown(day);
        if (weight === null) row.notHeld = texts.notHeld(day);
    }

    const absence = point ? null : absenceAt(entry.absent, day);
    if (absence) row.blank = texts.absent(entry.name, absence.reason, entry.appearsOn ?? firstPointAfter(entry.points, tracks.instants, day));
    return row;
}

/** The figures a column sorts by. */
const SORTED = ['weight', 'volatility', 'expectedReturn', 'sortino', 'sharpe', 'beta', 'correlation', 'activeReturn', 'trackingError', 'informationRatio'] as const;

/**
 * The table's rows at one instant: the portfolio, the benchmark, then every asset — the same rows at every instant, so the
 * table keeps its page and its selection while the time bar moves. Sorting reads `sortInstant`, what is written the instant.
 */
export function buildL3TrajectoryRows(input: L3TrajectoryInput): RiskReturnRow[] {
    const {instant, sortInstant = instant} = input;
    return entriesOf(input).map((entry) => {
        const row = rowAt(entry, instant, input);
        const sorted = sortInstant === instant ? row : rowAt(entry, sortInstant, input);
        row.sortBy = Object.fromEntries(SORTED.map((column) => [column, sorted[column] ?? null]));
        row.stamp = instant;
        return row;
    });
}

/** A point as the chart reads it; `weight` is left out where the sample has none to say (see `TrajectorySample`). */
function sampleOf(point: TrajectoryPoint, weight: number | null | undefined): TrajectorySample {
    const sample: TrajectorySample = {volatility: point.x, annualReturn: point.y, volatilityError: point.x_err, annualReturnError: point.y_err, windowReturn: point.window_return};
    if (weight !== undefined) sample.weight = weight;
    if (point.line) sample.line = point.line;
    return sample;
}

/** The chart's subjects, under the ids of their rows (`pointIdOf`). */
export function buildL3Trajectory({tracks, benchmarkId, assetNames, portfolioLabel, benchmarkLabel, order}: Pick<L3TrajectoryInput, 'tracks' | 'benchmarkId' | 'assetNames' | 'portfolioLabel' | 'benchmarkLabel' | 'order'>): Trajectory {
    const {portfolio} = tracks;
    const subjects: TrajectorySubject[] = [];
    if (portfolio) subjects.push({id: 'portfolio', name: portfolioLabel, role: 'portfolio', samples: Object.fromEntries(Object.entries(portfolio.points).map(([day, point]) => [day, sampleOf(point, undefined)]))});

    const role = (track: TrajectoryTrack): TrajectorySubject['role'] => (track.role === 'benchmark' || track.assetId === benchmarkId ? 'benchmark' : 'asset');
    const rank = (track: TrajectoryTrack): number => (role(track) === 'benchmark' ? 0 : 1);
    const drawn = Object.values(tracks.subjects).filter((track) => !order || track.role === 'benchmark' || order.includes(track.assetId));
    const ordered = drawn.sort((left, right) => rank(left) - rank(right) || left.assetId - right.assetId);
    for (const track of ordered) {
        const samples = Object.entries(track.points).map(([day, point]) => {
            const weight = portfolio ? weightOn(portfolio, track.assetId, day) : undefined;
            return [day, sampleOf(point, weight === 'unknown' ? undefined : weight)] as const;
        });
        const name = assetNames[track.assetId] ?? track.label;
        const subject: TrajectorySubject = {id: track.role === 'benchmark' ? 'benchmark' : `asset-${track.assetId}`, name, role: role(track), samples: Object.fromEntries(samples)};
        // Only where it is shorter: «SPY» stays «SPY».
        if (subject.role === 'benchmark' && benchmarkLabel.length < name.length) subject.shortName = benchmarkLabel;
        subjects.push(subject);
    }
    return {dates: tracks.instants, subjects};
}

/** The dots of one instant: what the notes under the chart describe. */
export function pointsAt(trajectory: Trajectory, day: string): RiskReturnPoint[] {
    return trajectory.subjects.flatMap((subject) => {
        const sample = subject.samples[day];
        if (!sample) return [];
        const point: RiskReturnPoint = {id: subject.id, name: subject.name, role: subject.role, volatility: sample.volatility, annualReturn: sample.annualReturn};
        if (subject.role === 'portfolio') point.weight = 1;
        else if (typeof sample.weight === 'number') point.weight = sample.weight;
        if (sample.line) point.line = sample.line;
        return [point];
    });
}

/** What the chart does not plot on that day: the cash and the assets sold since. Null without the portfolio layer. */
export function outsideAt(tracks: TrajectoryTracks, day: string): RiskReturnOutside | null {
    const {portfolio} = tracks;
    return portfolio ? {cash: portfolio.cash[day] ?? null, sold: portfolio.sold[day] ?? null, unpriced: null} : null;
}

/** The instant a date stands on, or the nearest one; the last instant without a date. */
export function instantIndex(instants: readonly string[], date: string | null): number {
    if (date === null) return instants.length - 1;
    let nearest = 0;
    for (const [index, instant] of instants.entries()) {
        if (Math.abs(daysBetween(instant, date)) < Math.abs(daysBetween(instants[nearest], date))) nearest = index;
    }
    return nearest;
}

/** Where the window that ends on `instant` opens: that many calendar days before. */
export function windowStart(instant: string, windowDays: number): string {
    return addDays(instant, -windowDays);
}

// ---------------------------------------------------------------------------------------------------------------------
// The window
// ---------------------------------------------------------------------------------------------------------------------

export type L3WindowPreset = '3m' | '6m' | '1y' | 'period';
export type L3WindowUnit = 'weeks' | 'months' | 'years';
export type L3Window = {kind: 'preset'; preset: L3WindowPreset} | {kind: 'custom'; amount: number; unit: L3WindowUnit};

/** The presets beside «Periodo», shortest first. */
export const L3_WINDOW_PRESETS = [
    {key: '3m', count: 3, unit: 'months', days: 91},
    {key: '6m', count: 6, unit: 'months', days: 182},
    {key: '1y', count: 1, unit: 'years', days: 365},
] as const satisfies readonly {key: L3WindowPreset; count: number; unit: L3WindowUnit; days: number}[];

/** The backend's limits on a window, in calendar days (`services/risk/trajectory.py`). */
const MIN_WINDOW_DAYS = 91;
const MAX_WINDOW_DAYS = 1095;

/** A period up to a year long: an inclusive year is 366 days. */
const A_YEAR_OF_PERIOD = 366;

/** `months` as the presets count them: a twelfth of a year each, whole days (3 → 91, 6 → 182). */
function customDays(amount: number, unit: L3WindowUnit): number {
    if (unit === 'weeks') return amount * 7;
    return unit === 'months' ? Math.floor((amount * 365) / 12) : amount * 365;
}

/** The days a window asks; null is «Periodo», whose length the backend counts and answers. */
export function windowDaysOf(window: L3Window): number | null {
    if (window.kind === 'custom') return customDays(window.amount, window.unit);
    return L3_WINDOW_PRESETS.find((preset) => preset.key === window.preset)?.days ?? null;
}

export function isAllowedWindow(amount: number, unit: L3WindowUnit): boolean {
    const days = customDays(amount, unit);
    return Number.isSafeInteger(amount) && amount > 0 && days >= MIN_WINDOW_DAYS && days <= MAX_WINDOW_DAYS;
}

/** The section opens on «Periodo» up to a year of period, on a year beyond (A15). */
export function defaultWindow(periodDays: number): L3Window {
    return {kind: 'preset', preset: periodDays <= A_YEAR_OF_PERIOD ? 'period' : '1y'};
}

/**
 * When the portfolio does not fill the window the section opened with (B2): the longest preset it fills, or null when it
 * fills it, or fills none. `longestWindowDays` is the backend's; `answeredDays` the window of the tracks on screen.
 */
export function fallbackWindow(longestWindowDays: number | null, answeredDays: number): L3Window | null {
    if (longestWindowDays === null || longestWindowDays >= answeredDays) return null;
    const fits = [...L3_WINDOW_PRESETS].reverse().find((preset) => preset.days <= longestWindowDays);
    return fits ? {kind: 'preset', preset: fits.key} : null;
}
