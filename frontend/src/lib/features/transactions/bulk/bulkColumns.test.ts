// @vitest-environment jsdom
/**
 * bulkColumns — the Bulk grid's cells that are HTML strings.
 *
 * Tags: each chip shows exactly the text of its tag. A tag is the user's own text, so an entity written in it stays
 * written, and markup written in it stays text.
 */
import {describe, expect, it, vi} from 'vitest';
import {getStringColor} from '$lib/utils/colors';
import {buildBulkColumns, type BulkColumnsContext} from './bulkColumns';
import type {PendingOp} from './txBulkTypes';

// The type rules come from the server: without them every type has the fallback rule. Only the sign of a BUY is needed here.
vi.mock('$lib/features/transactions/transactionTypeStore', async (importOriginal) => {
    const actual = await importOriginal<typeof import('$lib/features/transactions/transactionTypeStore')>();
    return {...actual, getTypeRule: (type: string) => ({...actual.getTypeRule(type), ...(type === 'BUY' ? {cashSign: 'negative' as const} : {})})};
});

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
    it('writes one spaced chip per tag, wrapping', () => {
        const chip = (tag: string) => {
            const c = getStringColor(tag);
            return `<span class="inline-block px-1.5 py-0.5 text-[10px] rounded mr-0.5 mb-0.5" style="background:${c.bg};color:${c.text}">${tag}</span>`;
        };

        expect(tagsCell(['import', 'broker']).innerHTML).toBe(`<span class="flex flex-wrap gap-0.5" data-testid="tx-bulk-tags">${chip('import')}${chip('broker')}</span>`);
    });

    it.each(['long term', '<b>bold</b>', 'R&amp;D', '&lt;x'])('shows the tag %s exactly as typed', (tag) => {
        const cell = tagsCell([tag]);
        const chips = [...cell.querySelectorAll('[data-testid="tx-bulk-tags"] > span')];

        expect(cell.querySelector('b'), 'a tag never becomes an element').toBeNull();
        expect(chips.map((chip) => chip.textContent)).toEqual([tag]);
    });
});

/** The cash cell of a single row of a type whose cash is always paid out: the form holds the magnitude, the cell shows it signed. */
function cashCellText(amount: string): string {
    const ctx = {t: (key: string) => key, getPartnerOp: () => undefined} as unknown as BulkColumnsContext;
    const column = buildBulkColumns(ctx).find((c) => c.id === 'cash');
    const content = column?.cell({tempId: 'row-1', op: 'create', fields: {type: 'BUY', cash: {code: 'EUR', amount}}} as unknown as PendingOp);
    if (typeof content !== 'object' || content.type !== 'html') throw new Error('the cash column gave no HTML cell');
    const host = document.createElement('div');
    host.innerHTML = content.html;
    // The compact figure keeps the whole value in `data-copy-text` when it shortens it.
    return host.querySelector('[data-copy-text]')?.getAttribute('data-copy-text') ?? host.textContent ?? '';
}

describe('buildBulkColumns, cash cell of a paid amount (M2-6: the sign without a float)', () => {
    it.each(['1234567890123456.78', '0.0000001'])('keeps every digit of %s', (amount) => {
        const shown = cashCellText(amount).replace(/[,.\s]/g, '');

        expect(shown).toContain(amount.replace('.', ''));
        expect(shown, 'no exponent notation').not.toContain('e-');
    });
});

describe('buildBulkColumns, cash cell of a text that is no amount yet', () => {
    it.each(['', '-', '-5'])('draws %j without failing, and never «NaN»', (amount) => {
        expect(() => cashCellText(amount)).not.toThrow();
        expect(cashCellText(amount)).not.toContain('NaN');
    });
});

describe('buildBulkColumns, unit price column', () => {
    it('is as wide as the cash column beside it, so a price with its flag and currency reads whole', () => {
        const columns = buildBulkColumns({t: (key: string) => key} as unknown as BulkColumnsContext);
        const width = (id: string) => columns.find((c) => c.id === id)?.width;

        expect(width('cash'), 'control: the cash column').toBe(160);
        expect(width('unit_price')).toBe(160);
    });
});
