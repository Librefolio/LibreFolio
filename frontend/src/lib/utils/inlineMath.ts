import {currentKatex} from './katexLoader.svelte';

/** A formula is what sits between two `$`: a single `$` is a currency. */
const FORMULA = /\$([^$]+)\$/;

export function hasFormula(content: string): boolean {
    return FORMULA.test(content);
}

/**
 * Deliberately *not* `$lib/utils/core/escapeHtml`, and deliberately one
 * substitution short of it: the apostrophe must survive.
 *
 * This escape runs *before* `renderInlineMath`, so whatever it produces is what
 * KaTeX is asked to typeset. KaTeX reads `f'(x)` as prime notation; hand it
 * `f&#39;(x)` and it renders the entity as literal text, so every derivative in
 * a signal subtitle breaks. Swapping this for the shared version is therefore a
 * visible regression, not a hardening — keep the two apart.
 */
export function escapeHtml(value: string): string {
    return value.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

/**
 * The `$…$` stretches of `content` typeset by KaTeX. KaTeX is fetched by the first one: until it arrives they stay as
 * they are written, and a caller inside a `$derived` or a template is drawn again when it does (`katexLoader`).
 */
export function renderInlineMath(content: string): string {
    return content.replace(new RegExp(FORMULA, 'g'), (source: string, formula: string) => {
        const katex = currentKatex();
        if (!katex) return source;
        try {
            return katex.renderToString(formula, {throwOnError: false, displayMode: false});
        } catch {
            return formula;
        }
    });
}

export function renderInlineMathText(text: string): string {
    return renderInlineMath(escapeHtml(text));
}
