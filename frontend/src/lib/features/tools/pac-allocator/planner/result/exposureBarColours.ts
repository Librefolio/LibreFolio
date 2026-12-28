/**
 * TD-1: the colours of the PAC's exposure bars, «ideal vs actual» (R9.8).
 *
 * - **The actual weight** is drawn in the colour of its row's category, the one the dashboard gives it (GR1).
 *   - A sector by its name: its id is a planner id (`enc:` for a name with a space), read back with `fromPlannerId`.
 *   - An Asset type by its family. A subtype takes a shade of the family, ranked as in the pie's outer ring (GR4):
 *     the generic member keeps the family's colour, the others take `familyShade` by rank of ideal weight, largest
 *     first, ties by id, and never the family's own colour.
 *   - The uncategorised remainder reads «Non classificato», and the chart hatches it ({@link isMissingWeight}).
 * - **The ideal weight** is a neutral grey of its own, {@link idealColour}, so the colour on a row belongs to the actual
 *   weight alone.
 *
 * Pure: the chart reads its card (`chartRoles`) and hands in the shade poles.
 *
 * @module features/tools/pac-allocator/planner/result/exposureBarColours
 */
import {categoryColor, countryColors, isMissingCategory} from '$lib/theme/chartCategories';
import {familyShade, type ShadePoles} from '$lib/theme/chartShades';
import {PAC_EXPOSURE_COLORS} from '$lib/theme/chartTheme';
import {themed} from '$lib/theme/themePair';
import {assetTypeFamily} from '$lib/utils/assetTypes';
import {fromPlannerId} from '../source';
import {compareExact, UNCATEGORISED_CATEGORY_ID, type WeightRow} from './model';

/**
 * The colour of the ideal weight: the designer's neutral grey (round 3, §1.7), `PAC_EXPOSURE_COLORS.ideal`. It stays at
 * least ΔE00 10 from every colour a row can draw, with two recorded exceptions in the light theme: «Non classificato»
 * at 8.0 and «Other» at 8.7.
 */
export function idealColour(dark: boolean): string {
    return themed(PAC_EXPOSURE_COLORS.ideal, dark);
}

/** The engine's bucket the uncategorised remainder reads as, in both tables. */
const UNCLASSIFIED_KEY = 'Unknown';

/**
 * Whether a row's weight has no category behind it: the uncategorised remainder, or an `Unknown` bucket of the data. Its
 * bar is hatched (`theme/missingHatch`), over the colour {@link actualColours} gives it. Never «Other».
 */
export function isMissingWeight(id: string): boolean {
    return id === UNCATEGORISED_CATEGORY_ID || isMissingCategory(fromPlannerId(id));
}

/**
 * The colour of each row's actual weight, in the order of `rows`. `dimension` is the exposure dimension of the bars:
 * `asset_type` reads the types' table, `geography` the countries' sequence, ranked in the order of `rows` as the
 * Rebalancer's bullets rank theirs (TL-5 of project 67: the PAC's countries as bars too), any other the sectors'.
 */
export function actualColours(rows: readonly WeightRow[], dimension: string, dark: boolean, poles: ShadePoles): string[] {
    // The countries as the dashboard colours them (GR5): the uncategorised remainder and a provider's «Other» are both
    // unclassified, and take no rank.
    if (dimension === 'geography') {
        const keys = rows.map((row) => (row.id === UNCATEGORISED_CATEGORY_ID ? UNCLASSIFIED_KEY : row.id));
        const colours = countryColors(keys, dark, poles);
        return keys.map((key) => colours.get(key) as string);
    }
    // A sector's id is a planner id: «Health Care» travels as `enc:Health_20Care`, so its colour is looked up by its name.
    if (dimension !== 'asset_type') return rows.map((row) => categoryColor('sector', row.id === UNCATEGORISED_CATEGORY_ID ? UNCLASSIFIED_KEY : fromPlannerId(row.id), dark));

    const ranks = subtypeRanks(rows);
    return rows.map((row) => {
        if (row.id === UNCATEGORISED_CATEGORY_ID) return categoryColor('type', UNCLASSIFIED_KEY, dark);
        const base = categoryColor('type', assetTypeFamily(row.id), dark);
        const rank = ranks.get(row);
        return rank === undefined ? base : familyShade(base, rank, poles);
    });
}

/** The rank (1…) of every subtype row among the subtypes of its family; the generic members have none. */
function subtypeRanks(rows: readonly WeightRow[]): Map<WeightRow, number> {
    const subtypesByFamily = new Map<string, WeightRow[]>();
    for (const row of rows) {
        if (row.id === UNCATEGORISED_CATEGORY_ID) continue;
        const family = assetTypeFamily(row.id);
        if (row.id.trim().toUpperCase() === family) continue;
        subtypesByFamily.set(family, [...(subtypesByFamily.get(family) ?? []), row]);
    }

    const ranks = new Map<WeightRow, number>();
    for (const subtypes of subtypesByFamily.values()) {
        const ordered = [...subtypes].sort((a, b) => (compareExact(b.target, a.target) ?? 0) || a.id.localeCompare(b.id));
        ordered.forEach((row, index) => ranks.set(row, index + 1));
    }
    return ranks;
}
