/** How many items of `itemWidth` fit in `width`, never fewer than `minimum`. */
export function itemsThatFit(width: number, itemWidth: number, minimum: number): number {
    return Math.max(minimum, Math.floor(width / itemWidth));
}
