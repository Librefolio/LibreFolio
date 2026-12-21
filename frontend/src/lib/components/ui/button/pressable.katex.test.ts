// @vitest-environment jsdom
/**
 * `use:pressable` writes the description of an element once, by hand: with a formula in the help it must write it
 * again when KaTeX arrives (FS-A2), or a screen reader keeps the TeX source. Each case loads fresh modules.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';

const HELP = 'Ratio $\\frac{x}{z}$ per year';

async function load() {
    vi.resetModules();
    const {pressable} = await import('./pressable.svelte');
    const {loadKatex} = await import('$lib/utils/katexLoader.svelte');
    return {pressable, loadKatex};
}

/** What a screen reader reads as the description of the element. */
const described = (element: HTMLElement) =>
    (element.getAttribute('aria-describedby') ?? '')
        .split(/\s+/)
        .map((id) => (id ? (document.getElementById(id)?.textContent ?? '') : ''))
        .join('');

function button(): HTMLButtonElement {
    const element = document.createElement('button');
    document.body.append(element);
    return element;
}

beforeEach(() => {
    document.body.replaceChildren();
});

describe('the description of a help with a formula', () => {
    it('is written again when KaTeX arrives, as words and not as TeX', async () => {
        const {pressable, loadKatex} = await load();
        const element = button();

        const action = pressable(element, {label: 'About it', help: HELP, math: true});
        expect(described(element), 'premise: KaTeX is not here yet').toBe(HELP);
        await loadKatex();

        expect(described(element)).toContain('Ratio');
        expect(described(element)).not.toMatch(/\$|\\frac/);
        action?.destroy?.();
    });

    it('is also written again when the formula comes with an update', async () => {
        const {pressable, loadKatex} = await load();
        const element = button();

        const action = pressable(element, {label: 'About it', help: HELP});
        action?.update?.({label: 'About it', help: HELP, math: true});
        await loadKatex();

        expect(described(element)).not.toMatch(/\$|\\frac/);
        action?.destroy?.();
    });

    it('is not written after the element let go of the action', async () => {
        const {pressable, loadKatex} = await load();
        const element = button();

        const action = pressable(element, {label: 'About it', help: HELP, math: true});
        action?.destroy?.();
        await loadKatex();

        expect(element.hasAttribute('aria-describedby')).toBe(false);
        expect(document.body.textContent).not.toContain('Ratio');
    });
});
