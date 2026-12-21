/**
 * The cell rules of a DataTable are written twice (FS-E11): in DataTableRow.svelte for the cells of the body, and in
 * DataTable.svelte for the cells of the foot and of the loading and empty rows. A scoped style reaches only its own
 * component's elements, so neither copy can serve the other's cells; this test keeps them equal, so a cell of the foot
 * always looks like the cell of a row above it.
 *
 * Node env: the sources are read as text.
 *
 * @module lib/components/table/DataTable.cellRules.test
 */
import {readFileSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {describe, expect, it} from 'vitest';

const DIR = path.dirname(fileURLToPath(import.meta.url));
const read = (file: string): string => readFileSync(path.join(DIR, file), 'utf-8');

/** The top-level rules of the `<style>` block, outside any at-rule: selector → declarations, whitespace folded. */
function topLevelRules(source: string): Map<string, string> {
    const style = /<style[^>]*>([\s\S]*?)<\/style>/.exec(source)?.[1] ?? '';
    const css = style.replace(/\/\*[\s\S]*?\*\//g, '');
    const rules = new Map<string, string>();
    let depth = 0;
    let start = 0;
    let selector = '';
    for (let i = 0; i < css.length; i++) {
        if (css[i] === '{') {
            if (depth === 0) {
                selector = css.slice(start, i).trim().replace(/\s+/g, ' ');
                start = i + 1;
            }
            depth++;
        } else if (css[i] === '}') {
            depth--;
            if (depth === 0) {
                if (!selector.startsWith('@')) rules.set(selector, css.slice(start, i).trim().replace(/\s+/g, ' '));
                start = i + 1;
            }
        }
    }
    return rules;
}

/** The cell rules both components write. */
const CELL_SELECTORS = ['td', '.td-data', '.td-fixed', '.td-pinned-right', '.td-select', '.td-actions'];

describe('the cell rules of the table and of its rows', () => {
    const table = topLevelRules(read('DataTable.svelte'));
    const row = topLevelRules(read('DataTableRow.svelte'));

    it('barrier: both components write every cell rule', () => {
        for (const selector of CELL_SELECTORS) {
            expect(table.get(selector), `DataTable.svelte: ${selector}`).toBeTruthy();
            expect(row.get(selector), `DataTableRow.svelte: ${selector}`).toBeTruthy();
        }
    });

    it('are the same in both', () => {
        for (const selector of CELL_SELECTORS) expect(row.get(selector), selector).toBe(table.get(selector));
    });
});
