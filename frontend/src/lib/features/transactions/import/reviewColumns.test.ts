// @vitest-environment jsdom
/**
 * reviewColumns — the tags cell of the import review, an HTML string.
 *
 * A tag is the user's own text (or a file's): it is shown exactly as written, and it never becomes markup.
 */
import {describe, expect, it} from 'vitest';
import {getStringColor} from '$lib/utils/colors';
import {buildReviewColumns, type ReviewColumnsContext} from './reviewColumns';
import type {MergedTx} from './importTypes';

/** The tags cell of a row. Only what that cell reads is given: the row's index and tags. */
function tagsHtml(tags: string[]): string {
    const ctx = {mergedTransactions: [], parseResults: []} as unknown as ReviewColumnsContext;
    const column = buildReviewColumns((key: string) => key, ctx).find((c) => c.id === 'tags');
    const content = column?.cell({index: 7, tx: {tags}} as unknown as MergedTx);
    if (typeof content !== 'object' || content.type !== 'html') throw new Error('the tags column gave no HTML cell');
    return content.html;
}

function dom(html: string): HTMLElement {
    const host = document.createElement('div');
    host.innerHTML = html;
    return host;
}

describe('buildReviewColumns, tags cell', () => {
    it('writes one chip per tag on one clipped line, with the tags named in the title', () => {
        const chip = (tag: string) => {
            const c = getStringColor(tag);
            return `<span class="inline-block shrink-0 px-1.5 py-0.5 text-[10px] rounded" style="background:${c.bg};color:${c.text}">${tag}</span>`;
        };

        expect(tagsHtml(['import', 'broker'])).toBe(`<span class="flex flex-nowrap gap-0.5 overflow-hidden" title="import, broker" data-testid="import-wizard-tags-7">${chip('import')}${chip('broker')}</span>`);
    });

    it('escapes &, < and " in the chip', () => {
        expect(tagsHtml(['a&<"b'])).toContain('>a&amp;&lt;&quot;b</span>');
    });

    it.each(['long term', '<b>bold</b>', 'R&amp;D', '&lt;x', 'say "hi"'])('shows the tag %s exactly as typed', (tag) => {
        const cell = dom(tagsHtml([tag]));
        const chips = [...cell.querySelectorAll('[data-testid="import-wizard-tags-7"] > span')];

        expect(cell.querySelector('b'), 'a tag never becomes an element').toBeNull();
        expect(chips.map((chip) => chip.textContent)).toEqual([tag]);
    });
});
