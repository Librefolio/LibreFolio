// @vitest-environment jsdom
/**
 * bulkColumns — the Bulk grid's cells that are HTML strings.
 *
 * Tags: each chip shows exactly the text of its tag. A tag is the user's own text, so an entity written in it stays
 * written, and markup written in it stays text.
 */
import {describe, expect, it} from 'vitest';
import {buildBulkColumns, type BulkColumnsContext} from './bulkColumns';
import type {PendingOp} from './txBulkTypes';

/** The tags cell of a row, as DOM. Only what that cell reads is given: the context's `t` and the row's tags. */
function tagsCell(tags: string[]): HTMLElement {
    const ctx = {t: (key: string) => key} as unknown as BulkColumnsContext;
    const column = buildBulkColumns(ctx).find((c) => c.id === 'tags');
    const content = column?.cell({tempId: 'row-1', op: 'create', fields: {tags}} as unknown as PendingOp);
    if (typeof content !== 'object' || content.type !== 'html') throw new Error('the tags column gave no HTML cell');
    const host = document.createElement('div');
    host.innerHTML = content.html;
    return host;
}

describe('buildBulkColumns, tags cell', () => {
    it.each(['long term', '<b>bold</b>', 'R&amp;D', '&lt;x'])('shows the tag %s exactly as typed', (tag) => {
        const cell = tagsCell([tag]);
        const chips = [...cell.querySelectorAll('[data-testid="tx-bulk-tags"] > span')];

        expect(cell.querySelector('b'), 'a tag never becomes an element').toBeNull();
        expect(chips.map((chip) => chip.textContent)).toEqual([tag]);
    });
});
