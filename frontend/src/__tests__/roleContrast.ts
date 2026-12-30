/**
 * The contrast of what a mounted component draws, computed on the values of `tokens.css`.
 *
 * jsdom loads no stylesheet, so a test reads the role utilities an element wears (`bg-lf-card`, `ring-lf-input`) and
 * resolves them as the theme gate does (`themeTokens.gate.test.ts`, on `scripts/theme/theme-roles.mjs`): the ratio is
 * then the one the two themes give, not a number written in the test. Text needs 4.5:1, a mark 3:1 (WCAG 1.4.3, 1.4.11).
 */
import {contrastRatio, over, readTokens, resolveColour} from '../../scripts/theme/theme-roles.mjs';

export const THEMES = ['light', 'dark'] as const;
export type Theme = (typeof THEMES)[number];
export type Colour = ReturnType<typeof resolveColour>;

const tokens = readTokens();

/** What `bg-lf-<name>`, `text-lf-<name>`… draw in a theme. */
export function utilityColour(name: string, theme: Theme): Colour {
    const value = tokens.utilities.get(`--color-lf-${name}`);
    if (value === undefined) throw new Error(`tokens.css has no utility for «${name}»`);
    return resolveColour(tokens, value, theme);
}

/** The role name of the element's own `<prefix>-lf-…` class, state variants (`hover:`…) left out; undefined when it has none. */
export function roleOf(element: Element, prefix: 'bg' | 'text' | 'ring'): string | undefined {
    const names = [...element.classList].flatMap((name) => (name.startsWith(`${prefix}-lf-`) ? [name.slice(prefix.length + 4)] : []));
    if (names.length > 1) throw new Error(`Two ${prefix} roles on one element: ${names.join(', ')}`);
    return names[0];
}

/** The opacity the element and its ancestors give it at rest (`opacity-75`; `hover:opacity-100` is not at rest). */
export function restingOpacity(element: Element): number {
    let alpha = 1;
    for (let node: Element | null = element; node !== null; node = node.parentElement) {
        for (const name of node.classList) {
            const match = /^opacity-(\d+)$/.exec(name);
            if (match) alpha *= Number(match[1]) / 100;
        }
    }
    return alpha;
}

/** The contrast of `foreground` on `background`, both faded to `alpha` over `behind` (an opacity on their common box). */
export function fadedContrast(foreground: Colour, background: Colour, behind: Colour, alpha: number): number {
    const fade = (colour: Colour) => over({...colour, alpha}, behind);
    return contrastRatio(fade(foreground), fade(background));
}

/** `rgb(1, 2, 3)` of an inline style, as a colour. */
export function inlineColour(value: string): Colour {
    const channels = /^rgb\((\d+), (\d+), (\d+)\)$/.exec(value);
    if (!channels) throw new Error(`Not an opaque rgb() colour: «${value}»`);
    return {r: Number(channels[1]) / 255, g: Number(channels[2]) / 255, b: Number(channels[3]) / 255, alpha: 1};
}

export {contrastRatio};
