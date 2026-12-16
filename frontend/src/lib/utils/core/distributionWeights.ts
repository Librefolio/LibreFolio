/**
 * The weights of a distribution (countries, sectors) while the user types them (F-2): a percentage in the panel or in
 * a pasted list, a share (a fraction of 1) everywhere else.
 *
 * @financial-math-exception The percentage the user types as its share, their total and the check that it makes 100 %,
 * computed at every keystroke: no backend field holds a distribution that is still being typed.
 */

/** A typed percentage as its share, to the four decimals a panel hands on: `33.333333` → `0.3333`. */
export function weightFraction(percent: number): number {
    return Number((percent / 100).toFixed(4));
}

/** A share as the four-decimal text a pending change of the profile holds: `1` → `1.0000`. */
export function weightText(share: number): string {
    return share.toFixed(4);
}

/** An imported percentage as its share, as written: the panel takes it unrounded. */
export function importedWeightFraction(percent: number): number {
    return percent / 100;
}

/** A share as the percentage a panel edits. */
export function weightPercent(share: number): number {
    return share * 100;
}

/** The total of percentages, as they are. */
export function weightsTotal(percents: readonly number[]): number {
    return percents.reduce((sum, percent) => sum + percent, 0);
}

/** Whether a total of percentages makes a whole distribution: 100 %, within half a hundredth. */
export function weightsComplete(total: number): boolean {
    return Math.abs(total - 100) < 0.005;
}

/** Whether a total of percentages is short of 100 % by more than that. */
export function weightsShort(total: number): boolean {
    return total < 99.995;
}

/** Whether a total of percentages is past 100 % by more than that. */
export function weightsExceed(total: number): boolean {
    return total > 100.005;
}
