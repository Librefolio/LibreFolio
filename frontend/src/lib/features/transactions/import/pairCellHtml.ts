/**
 * The implied-rate chip of an imported pair (D3, plan 31_brimDegiro): its look, as the editor's promote suggestion
 * draws it, and its rate, the one the parse computed (DF-8h-8). The chip itself is `features/fx/FxImpliedRateBadge.svelte`.
 */
import type {FxConversionInfo} from '$lib/features/fx/fxConversionHelper';

export const IMPORT_PAIR_RATE_CHIP = 'gap-0.5 text-xs text-violet-600 dark:text-violet-400';

/** One entry of the parse's `pair_rates`: the rate a linked pair implies, computed by the backend (DF-8h-8). */
export interface ParsedPairRate {
    link_uuid: string;
    from_currency: string;
    to_currency: string;
    implied_rate: string;
}

/**
 * The rate the parse computed for the pair under `link` (`pair_rates`, DF-8h-8), as the chip reads it: only when its
 * currencies are the cell's From and To, never inverted; null otherwise, and then the cell shows no rate.
 */
export function parsedPairRate(pairRates: readonly ParsedPairRate[] | null | undefined, link: string | null | undefined, fromCode: string, toCode: string): FxConversionInfo | null {
    if (!link || !pairRates) return null;
    const entry = pairRates.find((rate) => rate.link_uuid === link);
    if (!entry || entry.from_currency !== fromCode || entry.to_currency !== toCode) return null;
    return {impliedRate: entry.implied_rate, base: entry.from_currency, quote: entry.to_currency};
}
