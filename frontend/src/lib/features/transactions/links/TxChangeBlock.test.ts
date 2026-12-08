// @vitest-environment jsdom
/**
 * TxChangeBlock — «The change» of the linked-charges windows (lane 66, DLG-4). Component test (Vitest + jsdom).
 *
 * The label «The change», with the row's name as a badge beside it only when the row has one (`rowRef`), then the box
 * `tx-link-change` (`data-kind`, `data-from`, `data-to`):
 *   - a type change: the logo and name of the type before, «→», the logo and name of the new one, on one line;
 *   - a field change: the row's type, then the field's label with the value before and, under it, «→» and the new one;
 *     an absent value reads `links.none` and publishes no `data-from` / `data-to`.
 *
 * The names come from the catalogue (`transactions.types.*`, `transactions.fields.*`, `transactions.links.*`): the test
 * compares them with the catalogue, never with a translated string. Asset names are sample data.
 */
import {afterEach, beforeAll, describe, expect, it} from 'vitest';
import {get} from 'svelte/store';
import {cleanup, render, screen, setupI18n, within} from '$test/component';
import {_} from '$lib/i18n';
import TxChangeBlock from './TxChangeBlock.svelte';

const tr = (key: string) => get(_)(key);

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => cleanup());

describe('66 DLG-4: TxChangeBlock', () => {
    it('a type change: the type before and the new one, each with its logo, on one line', () => {
        render(TxChangeBlock, {change: {kind: 'type', from: 'FEE', to: 'DEPOSIT'}, rowRef: 'row 2'});
        const box = screen.getByTestId('tx-link-change');
        expect(box).toHaveAttribute('data-kind', 'type');
        expect(box).toHaveAttribute('data-from', 'FEE');
        expect(box).toHaveAttribute('data-to', 'DEPOSIT');
        expect(within(box).getAllByTestId('tx-link-change-type-icon')).toHaveLength(2);
        expect(
            within(box)
                .getAllByTestId('tx-link-change-type')
                .map((el) => el.textContent?.trim()),
        ).toEqual([tr('transactions.types.FEE'), tr('transactions.types.DEPOSIT')]);
        expect(screen.getByTestId('tx-link-change-label')).toHaveTextContent(tr('transactions.links.change'));
        expect(screen.getByTestId('tx-link-change-ref')).toHaveTextContent('row 2');
    });

    it('a row with no name: no badge beside the label', () => {
        render(TxChangeBlock, {change: {kind: 'type', from: 'FEE', to: 'BUY'}});
        expect(screen.queryByTestId('tx-link-change-ref')).toBeNull();
    });

    it('a field change: the row type, the field, the value before over «→» and the new one; an absent value reads «none»', () => {
        render(TxChangeBlock, {change: {kind: 'field', type: 'FEE', field: 'asset_id', from: null, to: 'Sample World ETF'}, rowRef: 'row 2'});
        const box = screen.getByTestId('tx-link-change');
        expect(box).toHaveAttribute('data-kind', 'field');
        expect(box).toHaveAttribute('data-field', 'asset_id');
        expect(box.hasAttribute('data-from'), 'no data-from for an absent value').toBe(false);
        expect(box).toHaveAttribute('data-to', 'Sample World ETF');
        expect(within(box).getAllByTestId('tx-link-change-type-icon')).toHaveLength(1);
        expect(within(box).getByTestId('tx-link-change-type')).toHaveTextContent(tr('transactions.types.FEE'));
        expect(within(box).getByTestId('tx-link-change-field')).toHaveTextContent(tr('transactions.fields.asset_id'));
        expect(within(box).getByTestId('tx-link-change-from')).toHaveTextContent(tr('transactions.links.none'));
        expect(within(box).getByTestId('tx-link-change-from')).toHaveAttribute('data-none', 'true');
        expect(within(box).getByTestId('tx-link-change-to')).toHaveTextContent('Sample World ETF');
    });

    it('a field change between two values: both shown, both published', () => {
        render(TxChangeBlock, {change: {kind: 'field', type: 'TAX', field: 'broker_id', from: 'Sample Bank', to: 'Sample Broker'}});
        const box = screen.getByTestId('tx-link-change');
        expect(box).toHaveAttribute('data-from', 'Sample Bank');
        expect(box).toHaveAttribute('data-to', 'Sample Broker');
        expect(within(box).getByTestId('tx-link-change-from')).toHaveTextContent('Sample Bank');
        expect(within(box).getByTestId('tx-link-change-from').hasAttribute('data-none')).toBe(false);
    });
});
