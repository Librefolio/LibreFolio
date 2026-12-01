/**
 * Whether the reader asked the system for less motion (`prefers-reduced-motion: reduce`). Read at each use, never
 * cached: a figure about to move asks now. False where there is no window or no `matchMedia` (the server, jsdom).
 */
export function prefersReducedMotion(): boolean {
    return typeof window !== 'undefined' && typeof window.matchMedia === 'function' && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}
