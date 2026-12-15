/** The sum of `valueOf` over `items`, added in order from 0: the one place a chart adds up its members (a tooltip, a stacked area, a ring). */
export function sumOf<T>(items: readonly T[], valueOf: (item: T) => number): number {
    let total = 0;
    for (const item of items) total += valueOf(item);
    return total;
}
