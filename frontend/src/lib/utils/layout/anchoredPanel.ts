/**
 * anchoredPanel.ts — the DOM side of the placement engine (`anchoredPlacement.ts`, FS-B12).
 *
 * Three small things every floating panel did by hand: measure the anchor and the panel against the window, place
 * again while the page scrolls or the window resizes, and close on a click outside the way a full-screen backdrop did.
 */
import {isOutsideClick} from '$lib/utils/core/clickOutside';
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
 * table counts too), with the event: a panel that scrolls inside can skip its own. Returns the cleanup, ready for an
 * `$effect`.
 */
export function followViewport(update: (event?: Event) => void): () => void {
    window.addEventListener('resize', update);
    window.addEventListener('scroll', update, true);
    return () => {
        window.removeEventListener('resize', update);
        window.removeEventListener('scroll', update, true);
    };
}

/**
 * What a full-screen backdrop did for a floating panel, without the backdrop (FS-P3): a click outside the panel closes
 * it, and that click goes no further — it does not press the button, the row or the modal backdrop under it, so one
 * click dismisses one layer, as before.
 *
 * - **Inside** is what `isInside` says (the panel, wherever it is mounted). The trigger is *not* inside: the backdrop
 *   covered it too, so a click on it closed the panel and did not reopen it.
 * - A click whose press began inside the panel is not an outside click: a drag (a list being reordered, a text
 *   selection) that ends outside leaves the panel open, as the backdrop did, which never received such a click.
 * - A click whose press this listener did not see is left alone: the press that opened the panel (a field that opens
 *   its calendar on focus) came before the backdrop existed, so its click never reached one. So is a click made from
 *   the keyboard (`detail` 0): the backdrop caught only the pointer.
 * - A target already detached from the page is not outside (`isOutsideClick`).
 *
 * The press itself is no longer caught: it reaches what is under it (focus, hover, the wheel), which the backdrop
 * swallowed too. Listens on the window in the capture phase, before any handler of the target; returns the cleanup.
 */
export function dismissOnOutsideClick(isInside: (element: Element) => boolean, close: () => void): () => void {
    /** Where the press that the next click completes began, if this listener saw it. */
    let press: 'inside' | 'outside' | null = null;
    const inside = (target: EventTarget | null): boolean => target instanceof Element && isInside(target);
    const onPointerDown = (event: PointerEvent): void => {
        press = inside(event.target) ? 'inside' : 'outside';
    };
    const onClick = (event: MouseEvent): void => {
        const pressed = press;
        press = null;
        if (event.detail === 0 || pressed !== 'outside') return;
        if (!isOutsideClick(event.target, isInside)) return;
        event.preventDefault();
        event.stopPropagation();
        close();
    };
    window.addEventListener('pointerdown', onPointerDown, true);
    window.addEventListener('click', onClick, true);
    return () => {
        window.removeEventListener('pointerdown', onPointerDown, true);
        window.removeEventListener('click', onClick, true);
    };
}
