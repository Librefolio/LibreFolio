/**
 * The Bulk grid's cost cell (L6, K5) — the Total / Per-unit reading it mirrors from WacPreviewSection.
 *
 * `cbo.amount` is always per unit at rest. With the toggle on «Total» the cell shows quantity × per unit, by the one
 * function the form's WAC preview uses (`totalFromPerUnit`, on the quantity read as the preview reads it), so both read
 * alike: where that function refuses (no quantity, a zero one, no number) the cell shows the per-unit cost, and says so.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';
import {buildBulkColumns, type BulkColumnsContext} from './bulkColumns';
import type {PendingOp} from './txBulkTypes';

// `localStorage` is not usable here (Node's own, experimental one is the global), so the unit mode is held in memory.
const unitMode = vi.hoisted(() => ({value: 'unit'}));
vi.mock('$lib/utils/storage', () => ({getUserStorage: (_key: string, fallback: string) => unitMode.value ?? fallback}));

const ctx = {
    t: (key: string) => (key.endsWith('unitModeTotal') ? 'Total' : key.endsWith('unitModePerUnit') ? 'Per unit' : key),
    brokers: [],
    getPartnerOp: () => undefined,
    scheduler: {state: {isPending: false, isValidating: false, validateRuns: 1}},
} as unknown as BulkColumnsContext;

const costColumn = buildBulkColumns(ctx).find((column) => column.id === 'cost_basis_override')!;

function cell(fields: Record<string, unknown>): string {
    const content = costColumn.cell({tempId: 'row-1', op: 'new', fields} as unknown as PendingOp) as {type: 'html'; html: string};
    return content.html
        .replace(/<[^>]*>/g, ' ')
        .replace(/\s+/g, ' ')
        .trim();
}

const manual = (quantity: string, amount: string) => ({cost_basis_mode: 'manual', cost_basis_override: {code: 'EUR', amount}, quantity});
const auto = (quantity: string, amount: string) => ({cost_basis_mode: 'auto', cost_basis_override: {code: 'EUR', amount}, quantity});

describe('Bulk cost cell — Total / Per-unit', () => {
    beforeEach(() => (unitMode.value = 'total'));

    it.each([
        ['manual', manual],
        ['auto', auto],
    ])('%s: Total shows the quantity times the per-unit cost, labelled Total', (_name, make) => {
        const text = cell(make('3', '10.5'));
        expect(text).toContain('31.50');
        expect(text).toContain('Total');
    });

    it('a sell carries a negative quantity: its magnitude counts', () => {
        expect(cell(manual('-3', '10.5'))).toContain('31.50');
    });

    it('per unit mode shows the cost as it is stored', () => {
        unitMode.value = 'unit';
        const text = cell(manual('3', '10.5'));
        expect(text).toContain('10.50');
        expect(text).toContain('Per unit');
    });

    it.each(['', '0', '0.000'])('quantity %j has no total: the per-unit cost shows, and says so', (quantity) => {
        const text = cell(manual(quantity, '10.5'));
        expect(text).toContain('10.50');
        expect(text).toContain('Per unit');
    });

    // The form's WAC preview reads the quantity through `normalizeDecimalInput`: a comma decimal is a quantity there.
    it.each(['manual', 'auto'] as const)('%s: a quantity typed with a decimal comma is read as the preview reads it', (kind) => {
        const text = cell((kind === 'manual' ? manual : auto)('1,5', '10'));
        expect(text).toContain('15.00');
        expect(text).toContain('Total');
    });

    // And where the preview refuses a text (no number in it), the cell shows the per-unit cost and says so.
    it.each(['manual', 'auto'] as const)('%s: a quantity that is no number shows the per-unit cost labelled Per unit', (kind) => {
        const text = cell((kind === 'manual' ? manual : auto)('abc', '2'));
        expect(text).toContain('2.00');
        expect(text).toContain('Per unit');
    });
});
