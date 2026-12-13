/**
 * profileMapDiff.ts — what changed in a distribution of the asset profile (87 B3, B-4): the countries or the sectors whose
 * weight moved, each with its weight before and after in percent and the difference in points, the largest move first.
 * The bars of a change draw them (the first ten, then «mostra altre N»), and «Prima» and «Dopo» list them (the first three,
 * then «e altri N»). An entry whose weight did not move is only counted.
 *
 * The profile stores a weight as a fraction (`'0.236'`); everything here is percent text, exact (`exactDecimal`): the
 * difference is display arithmetic on two percentages of one map, never a financial result.
 *
 * The order the entries take their colours in is the whole history's (87 B3b, {@link mapColorOrder}): the bars of a change
 * and the «Area» of the history are handed the same, so a country wears one colour in both.
 *
 * Plain module.
 */
import {rankByAverageWeight} from '$lib/features/dashboard/allocationRank';
import {compareDecimal, fractionToPercent, remainingControlPercentage} from '$lib/utils/core/exactDecimal';

/** The bars of a change drawn at first; the lines of «Prima» and «Dopo». */
export const BARS_SHOWN = 10;
export const LINES_SHOWN = 3;

/** One entry of a distribution whose weight moved, in percent; null where it is not in the map on that side. */
export interface MapEntryChange {
    key: string;
    before: string | null;
    after: string | null;
    /** After less before, in percentage points. */
    delta: string;
}

export interface MapDiff {
    /** The entries that moved, the largest move first. */
    changed: MapEntryChange[];
    /** How many entries are in the map on both sides with the same weight. */
    unchanged: number;
}

/** The weights of a stored distribution in percent, by key; anything that is not a map of weights is empty. */
function percentWeights(map: unknown): Map<string, string> {
    if (!map || typeof map !== 'object' || Array.isArray(map)) return new Map();
    const weights = new Map<string, string>();
    for (const [key, weight] of Object.entries(map as Record<string, unknown>)) {
        const percent = fractionToPercent(String(weight));
        if (percent !== null) weights.set(key, percent);
    }
    return weights;
}

const magnitude = (text: string): string => (text.startsWith('-') ? text.slice(1) : text);

/** The largest move first; on a tie, the larger weight after, then the key. */
function byMove(left: MapEntryChange, right: MapEntryChange): number {
    const move = compareDecimal(magnitude(right.delta), magnitude(left.delta)) ?? 0;
    if (move !== 0) return move;
    const weight = compareDecimal(right.after ?? '0', left.after ?? '0') ?? 0;
    return weight !== 0 ? weight : left.key.localeCompare(right.key);
}

/** The entries of a distribution that moved between two stored values (either may be missing). */
export function mapDiff(previous: unknown, value: unknown): MapDiff {
    const before = percentWeights(previous);
    const after = percentWeights(value);
    const changed: MapEntryChange[] = [];
    let unchanged = 0;
    for (const key of new Set([...before.keys(), ...after.keys()])) {
        const was = before.get(key) ?? null;
        const is = after.get(key) ?? null;
        if (was !== null && is !== null && compareDecimal(was, is) === 0) {
            unchanged += 1;
            continue;
        }
        changed.push({key, before: was, after: is, delta: remainingControlPercentage(was ?? '0', is ?? '0') ?? '0'});
    }
    return {changed: changed.sort(byMove), unchanged};
}

/** Whether a change of a distribution earns a chart: one entry on both sides (a share's country) does not. */
export function mapHasChart(previous: unknown, value: unknown): boolean {
    return Math.max(percentWeights(previous).size, percentWeights(value).size) > 1;
}

/** The first `limit` items, and how many are left. */
export function shownPart<T>(items: readonly T[], limit: number): {shown: T[]; hidden: number} {
    return {shown: items.slice(0, limit), hidden: Math.max(0, items.length - limit)};
}

/** One step of a distribution as the Dashboard's allocation history draws it (the «Area» of 87 B3): its shares in
 *  percent. The profile has no amount: the chart does not read it. */
export interface MapAllocationPoint {
    date: string;
    through: string;
    components: Array<{name: string; value: string | null; amount: string}>;
}

/** The steps of a distribution as the points of `AllocationHistoryChart`; an emptied step has no shares. */
export function mapAllocationPoints(steps: ReadonlyArray<{date: string; through: string; value?: unknown}>): MapAllocationPoint[] {
    return steps.map((step) => ({date: step.date, through: step.through, components: [...percentWeights(step.value)].map(([name, value]) => ({name, value, amount: ''}))}));
}

/** The step that holds a day (`YYYY-MM-DD`), or null. */
export function stepHolding<T extends {date: string; through: string}>(steps: readonly T[], day: string): T | null {
    return steps.find((step) => step.date <= day && day <= step.through) ?? null;
}

/**
 * The order the entries of a distribution take their colours in (87 B3b): by their average weight over the steps, the
 * Dashboard history's rule (`rankByAverageWeight`), each step one row, an entry missing from a step 0 there. Handed to the
 * bars and to «Area» alike, so a country wears one colour in both, whichever change is shown.
 */
export function mapColorOrder(steps: ReadonlyArray<{value?: unknown}>): string[] {
    const rows = steps.map((step) => Object.fromEntries([...percentWeights(step.value)].map(([key, percent]) => [key, Number(percent)])));
    const names = [...new Set(rows.flatMap((row) => Object.keys(row)))];
    return rankByAverageWeight(names, rows).sortedNames;
}
