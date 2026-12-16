/**
 * The rank of the categories of an allocation history: by their average weight over the rows drawn, the heaviest
 * first, a tie in the order the names came (a stable sort). The history stacks its areas in this order, and a country,
 * which has no colour of its own, takes the colour of its place in it (`countryColors`).
 *
 * One home for the rule: the Dashboard's history ranks its rows with it, and the profile of an asset ranks the steps of
 * a distribution with it (87 B3b), so its bars and its «Area» paint a country alike.
 *
 * @module lib/features/dashboard/allocationRank
 */

import {sumOf} from '$lib/utils/core/sumOf';

/** Each name's average weight over `rows` (0 where a row lacks it), and the names by that weight, the heaviest first. */
export function rankByAverageWeight(names: readonly string[], rows: ReadonlyArray<Readonly<Record<string, number>>>): {avgWeights: Record<string, number>; sortedNames: string[]} {
    const avgWeights: Record<string, number> = {};
    for (const name of names) avgWeights[name] = rows.length > 0 ? sumOf(rows, (row) => row[name] ?? 0) / rows.length : 0;
    const sortedNames = [...names].sort((left, right) => (avgWeights[right] ?? 0) - (avgWeights[left] ?? 0));
    return {avgWeights, sortedNames};
}
