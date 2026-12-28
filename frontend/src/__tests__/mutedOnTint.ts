/**
 * The muted text a component leaves on the selection tint (design system, rule 5): there it falls under 4.5:1, so a
 * caption turns secondary while its row is tinted. Left out: a caption on a fill of its own inside the row (a chip on
 * the panel), a unit laid over the edge of an input, on the field's fill, and an icon, which 3:1 is enough for. It sees
 * the tint a class draws, not one of a `<style>` block, which jsdom does not lay out.
 */

/** A background the element draws itself, whatever its variants: `bg-lf-card`, not `hover:bg-lf-hover`. */
const OWN_FILL = /(?:^|\s)bg-lf-([a-z-]+)(?:\/\d+)?(?=\s|$)/;

/** The texts in `text-lf-muted` whose nearest filled ancestor, or the element itself, is `bg-lf-selected`. */
export function mutedOnTint(root: Element): string[] {
    const found: string[] = [];
    for (const element of [root, ...root.querySelectorAll('.text-lf-muted')]) {
        const text = (element.textContent ?? '').trim();
        const inField = element.classList.contains('absolute') && element.parentElement?.querySelector('input') != null;
        if (!element.classList.contains('text-lf-muted') || text === '' || inField) continue;
        let holder: Element | null = element;
        while (holder && !OWN_FILL.test(holder.getAttribute('class') ?? '')) holder = holder.parentElement;
        if (holder?.classList.contains('bg-lf-selected')) found.push(text);
    }
    return found;
}

/** Whether something inside `root`, or `root` itself, is drawn on the selection tint: the premise of `mutedOnTint`. */
export function hasTint(root: Element): boolean {
    return root.classList.contains('bg-lf-selected') || root.querySelector('.bg-lf-selected') !== null;
}
