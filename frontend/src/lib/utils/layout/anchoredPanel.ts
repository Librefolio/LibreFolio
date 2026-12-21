/**
 * anchoredPanel.ts — the DOM side of the placement engine (`anchoredPlacement.ts`, FS-B12).
 *
 * Two small things every floating panel did by hand: measure the anchor and the panel against the window, and place
 * again while the page scrolls or the window resizes.
 */
import {anchoredPlacement, type Placement, type PlacementOptions, type Size} from './anchoredPlacement';

/**
 * Where `panel` goes against `anchor`, with the window as viewport. A panel not rendered yet (`null`) counts as
 * `unmeasured`; a rendered one is measured, even when its box is still empty.
 */
export function placeAgainst(anchor: Element, panel: Element | null | undefined, options: PlacementOptions, unmeasured: Size = {width: 0, height: 0}): Placement {
    const box = panel?.getBoundingClientRect();
    const size = box ? {width: box.width, height: box.height} : unmeasured;
    return anchoredPlacement(anchor.getBoundingClientRect(), size, {width: window.innerWidth, height: window.innerHeight}, options);
}

/**
 * Runs `update` on every window resize and on every scroll anywhere in the page (captured, so a scrolled modal or
 * table counts too). Returns the cleanup, ready for an `$effect`.
 */
export function followViewport(update: () => void): () => void {
    window.addEventListener('resize', update);
    window.addEventListener('scroll', update, true);
    return () => {
        window.removeEventListener('resize', update);
        window.removeEventListener('scroll', update, true);
    };
}
