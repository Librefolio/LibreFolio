// @vitest-environment jsdom
/**
 * DF-8h-4b in the lots table: on the visible page, the open quantities of 1 or more show as many decimals as the longest
 * of them (2 at most); a quantity under 1 keeps its own compact form and does not count; a CLOSED lot («—») and, under
 * privacy, every masked quantity are left out of the count, which follows the toggle. The copy keeps the whole value.
 */
import {afterEach, beforeAll, describe, expect, it} from 'vitest';
import {flushSync, tick} from 'svelte';
import type {z} from 'zod';
import {cleanup, render, setupI18n} from '$test/component';
import {schemas} from '$lib/api';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import UnifiedLotsTable from './UnifiedLotsTable.svelte';

type LotSummary = z.infer<typeof schemas.LotSummarySchema>;

/** An open lot of `quantity` units, its id also its opening transaction's. */
function lot(id: number, quantity: string, states: string[] = ['OPEN']): LotSummary {
    return schemas.LotSummarySchema.parse({
        lot_id: id,
        opening_transaction_id: id,
        opening_kind: 'BUY',
        asset_id: 6,
        direction: 'LONG',
        opening_broker_id: 1,
        opening_date: `2024-01-${String(10 + id).padStart(2, '0')}`,
        opening_unit_price: '1',
        original_quantity: quantity,
        original_cost: '100',
        open_quantity: states.includes('CLOSED') ? '0' : quantity,
        realized_quantity: '0',
        states,
        current_custody: [],
        open_value: '100',
        total_pnl: '0',
        total_return: '0',
    });
}

/** The open-quantity cell of lot `id`, its text and its copy text. */
function quantityCell(id: number): {text: string; copy: string | null} {
    const cell = document.querySelector(`tbody tr[data-row-id="${id}"] td[data-column-id="open-quantity"]`);
    if (!cell) throw new Error(`lot ${id} has no open-quantity cell`);
    return {text: (cell.textContent ?? '').trim(), copy: cell.querySelector('[data-copy-text]')?.getAttribute('data-copy-text') ?? null};
}

beforeAll(async () => {
    await setupI18n('en');
});
afterEach(() => {
    cleanup();
    setPrivacyEnabled(false);
});

describe('UnifiedLotsTable — the open quantities line up on the page (DF-8h-4b)', () => {
    it('12.5 and 10 read 12.5 and 10.0; 0.000123 keeps its own form; a closed lot reads «—» and counts nothing', () => {
        render(UnifiedLotsTable, {lots: [lot(1, '12.5'), lot(2, '10'), lot(3, '0.000123'), lot(4, '3.14159', ['CLOSED'])], currency: 'EUR', brokers: []});
        expect(quantityCell(1).text).toBe('12.5');
        expect(quantityCell(2).text).toBe('10.0');
        expect(quantityCell(3).text).toBe('0.00012');
        expect(quantityCell(4).text).toBe('—');
    });

    it('a quantity shown short copies its whole value', () => {
        render(UnifiedLotsTable, {lots: [lot(1, '3.14159'), lot(2, '10')], currency: 'EUR', brokers: []});
        expect(quantityCell(1)).toEqual({text: '3.14', copy: '3.14159'});
        expect(quantityCell(2)).toEqual({text: '10.00', copy: null});
    });

    it('under privacy every quantity is masked, without copy text; off again, the column lines up again', async () => {
        render(UnifiedLotsTable, {lots: [lot(1, '3.14159'), lot(2, '10')], currency: 'EUR', brokers: []});
        setPrivacyEnabled(true);
        flushSync();
        await tick();
        expect(quantityCell(1)).toEqual({text: PRIVACY_PLACEHOLDER, copy: null});
        expect(quantityCell(2)).toEqual({text: PRIVACY_PLACEHOLDER, copy: null});
        setPrivacyEnabled(false);
        flushSync();
        await tick();
        expect(quantityCell(2).text).toBe('10.00');
    });
});
