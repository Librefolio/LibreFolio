/**
 * The days a missing FX pair needed a rate on, as the average-cost preview writes them after «no rate available».
 *
 * The server sends, per pair, the days of the movements that asked for a rate (`dates`) and the same days merged into
 * ranges (`ranges`, consecutive days in one stretch). The text shows the ranges the way the interface writes a stretch of
 * days; a pair without ranges shows its dates as they came; a bare pair name has nothing to show.
 */
import {formatDayRange} from '$lib/utils/core/formatAxisDate';

/** A missing pair as the average-cost preview carries it (`WACMissingPairInfo`), or the pair name alone. */
export type WacMissingPair = {pair: string; dates?: string[]; ranges?: Array<{start: string; end: string}>} | string;

export function missingPairDays(missing: WacMissingPair, locale?: string): string {
    if (typeof missing === 'string') return '';
    if (missing.ranges && missing.ranges.length > 0) return missing.ranges.map((range) => formatDayRange(range.start, range.end, locale)).join(', ');
    return (missing.dates ?? []).join(', ');
}
