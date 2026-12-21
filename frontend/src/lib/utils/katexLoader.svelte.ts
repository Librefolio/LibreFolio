/**
 * KaTeX and its style sheet, fetched by the first formula the app has to show: they stay out of the first load.
 *
 * `currentKatex()` is the reactive reading: inside a `$derived` or a template it makes the arrival of KaTeX a
 * dependency, so the caller draws again by itself. It writes no state while it reads, which Svelte refuses inside a
 * `$derived`: the load in flight is a plain variable, and `ready` is written only when the import answers.
 */
type Katex = (typeof import('katex'))['default'];

let katex: Katex | null = null;
let ready = $state(false);
let loading: Promise<void> | null = null;
/** Who waits for KaTeX outside Svelte's reactivity: kept through a failed load, for the one that succeeds. */
const waiting = new Set<() => void>();

/** One load for every caller. It never rejects: a failed load is forgotten, so the next formula asks again. */
export function loadKatex(): Promise<void> {
    loading ??= Promise.all([import('katex'), import('katex/dist/katex.min.css')]).then(
        ([module]) => {
            katex = module.default;
            ready = true;
            for (const callback of waiting) callback();
            waiting.clear();
        },
        (error: unknown) => {
            loading = null;
            console.warn('KaTeX did not load: formulas stay as their source', error);
        },
    );
    return loading;
}

/** KaTeX, or `null` while it loads; asking starts the load. */
export function currentKatex(): Katex | null {
    if (ready) return katex;
    void loadKatex();
    return null;
}

/**
 * For a caller that writes its text by hand and is not drawn again by itself: `callback` runs when KaTeX arrives.
 * Returns how to stop waiting, or `null` when KaTeX is already here and there is nothing to wait for.
 */
export function whenKatexReady(callback: () => void): (() => void) | null {
    if (katex) return null;
    waiting.add(callback);
    void loadKatex();
    return () => {
        waiting.delete(callback);
    };
}
