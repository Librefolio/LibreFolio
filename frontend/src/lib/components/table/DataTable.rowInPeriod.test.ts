/**
 * DataTable — a row of the chosen period wears the period's colour under its states, not in their place (GR-D37).
 *
 * A row paints two layers: a base, and over it the tint of its state, `--dt-row-tint` (the pointer, highlighted, chosen).
 * The base was the card, written in the rule; it is `--dt-row-base` now, and `row-in-period` (given by the caller's
 * `getRowClass`) changes that alone. A tint in its place would lose the period under the pointer, or win over the
 * highlight of a chosen month.
 *
 * The contract, read from the component's `<style>` (jsdom lays nothing out, so the rule is checked where it is written;
 * the effect itself is seen in a browser):
 *   - every row declares its base, the card, and paints its tint over it;
 *   - `row-in-period` declares the base and nothing else: no `!important`, no tint, no background;
 *   - the base is a full colour, so a fixed cell (`background: inherit`) hides what scrolls under it;
 *   - no state of a row sets the base or paints a background of its own: each adds its tint to whatever base there is;
 *   - under the pointer the muted text of a row of the period turns secondary, as on a chosen row: in the dark theme it
 *     would fall to 4.30:1. The pairs at rest and on a chosen row: `CONTRAST_PAIRS`, `themeTokens.gate.test.ts`.
 *
 * Node env: the source is read as text.
 *
 * @module lib/components/table/DataTable.rowInPeriod.test
 */
import {readFileSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {describe, expect, it} from 'vitest';

const SOURCE = readFileSync(path.join(path.dirname(fileURLToPath(import.meta.url)), 'DataTableRow.svelte'), 'utf-8');

interface Rule {
    /** One selector: a rule with a list is one entry for each. */
    selector: string;
    /** Its declarations, in order. */
    declarations: [property: string, value: string][];
}

/** The rules of the `<style>` block, those inside an at-rule included. */
function rulesOf(source: string): Rule[] {
    const style = /<style[^>]*>([\s\S]*?)<\/style>/.exec(source)?.[1] ?? '';
    const css = style.replace(/\/\*[\s\S]*?\*\//g, '');
    return [...css.matchAll(/([^{}]+)\{([^{}]*)\}/g)].flatMap(([, selectors, body]) => {
        const declarations = body
            .split(';')
            .map((entry) => entry.trim().replace(/\s+/g, ' '))
            .filter(Boolean)
            .map((entry): [string, string] => [entry.slice(0, entry.indexOf(':')).trim(), entry.slice(entry.indexOf(':') + 1).trim()]);
        return selectors.split(/,(?![^(]*\))/).map((selector) => ({selector: selector.trim().replace(/\s+/g, ' '), declarations}));
    });
}

const RULES = rulesOf(SOURCE);
const ROW = ':global(tbody) tr';
const IN_PERIOD = `${ROW}.row-in-period`;
const declarationsOf = (selector: string): [string, string][] => RULES.filter((rule) => rule.selector === selector).flatMap((rule) => rule.declarations);
/** The rules that paint a row in one of its states: `tr` with classes or `:hover`, and nothing after it. */
const STATES = RULES.filter(({selector}) => /^:global\(tbody\) tr[.:][\w.:-]+$/.test(selector) && selector !== IN_PERIOD);

describe('a row of the chosen period (GR-D37)', () => {
    it('barrier: the rules are read, the states of a row among them', () => {
        expect(STATES.map(({selector}) => selector)).toEqual(expect.arrayContaining([`${ROW}:hover`, `${ROW}.selected`, `${ROW}.clickable:hover`, `${ROW}.highlighted`]));
    });

    it('every row has a base, the card, and paints its tint over it', () => {
        const row = Object.fromEntries(declarationsOf(ROW));
        expect(row['--dt-row-base']).toBe('var(--lf-surface-card)');
        expect(row.background).toBe('linear-gradient(var(--dt-row-tint), var(--dt-row-tint)) var(--dt-row-base)');
    });

    it('changes the base alone, to the colour of the period: no tint, no background, no `!important`', () => {
        expect(declarationsOf(IN_PERIOD)).toEqual([['--dt-row-base', 'var(--lf-period)']]);
    });

    it('nothing else sets the base: a state adds its tint to it, and paints no background', () => {
        expect(RULES.filter(({declarations}) => declarations.some(([property]) => property === '--dt-row-base')).map(({selector}) => selector)).toEqual([ROW, IN_PERIOD]);
        expect(STATES.filter(({declarations}) => declarations.some(([property]) => property.startsWith('background'))).map(({selector}) => selector)).toEqual([]);
    });

    it('its muted text turns secondary under the pointer, and only there', () => {
        // The row named in the selector, however it is written (`tr.clickable.row-in-period:hover` too), then the muted text
        const muted = RULES.map(({selector, declarations}) => ({row: /^:global\(tbody\) (tr[\w.:-]*) .*\.text-lf-muted\)?$/.exec(selector)?.[1] ?? '', declarations})).filter(({row}) => /\.row-in-period(?![\w-])/.test(row));
        expect(muted, 'a rule for the muted text of such a row').not.toHaveLength(0);
        for (const {row, declarations} of muted) {
            expect(row).toContain(':hover');
            expect(declarations).toEqual([['color', 'var(--lf-text-secondary)']]);
        }
    });
});
