// @vitest-environment jsdom
/**
 * The prices, events and rates of «Download my data» go back in through the import editors (lot PV-X1, release 1.5).
 *
 * `src/__tests__/fixtures/myDataSeries.json` holds three files exactly as the backend writes them in the ZIP: the
 * backend's `test_my_data_export.py` (`TestTheEditors`) fails when it writes anything else. Here each one is chosen as a
 * file in its own import window, as a user does, and the rows handed to the editor are read. No row may be refused.
 *
 * Mocks: the identity translator. No assertion reads a translated text.
 */
import {afterEach, describe, expect, it, vi} from 'vitest';
import type {Component} from 'svelte';
import {readable} from 'svelte/store';
import {cleanup, fireEvent, render, screen, waitFor} from '$test/component';

vi.mock('$lib/i18n', async (importOriginal) => {
    const identity = readable((key: string) => key);
    return {...(await importOriginal<typeof import('$lib/i18n')>()), _: identity, t: identity};
});

import FxDataImportModal from '$lib/features/fx/FxDataImportModal.svelte';
import EventDataImportModal from '$lib/features/assets/EventDataImportModal.svelte';
import PriceDataImportModal from '$lib/features/assets/PriceDataImportModal.svelte';
import golden from '$test/fixtures/myDataSeries.json';

afterEach(cleanup);

/** Choose `text` as a file in the window, import it, and return what the editor receives. */
async function importFile(modal: unknown, props: Record<string, unknown>, text: string) {
    const onimport = vi.fn();
    render(modal as Component<Record<string, unknown>>, {open: true, onimport, ...props});
    const dialog = await screen.findByTestId('data-import-modal');
    const input = dialog.querySelector('input[type="file"]') as HTMLInputElement;
    await fireEvent.change(input, {target: {files: [new File([text], 'export.csv', {type: 'text/csv'})]}});
    const confirm = await screen.findByTestId('data-import-confirm');
    const rows = text.trimEnd().split('\r\n').length - 1;
    await waitFor(() => expect(confirm).toHaveAttribute('data-valid-rows', String(rows)));
    expect(confirm).toHaveAttribute('data-error-count', '0');
    await fireEvent.click(confirm);
    expect(onimport).toHaveBeenCalledTimes(1);
    return onimport.mock.calls[0];
}

const read = (rows: {date: string; values: Record<string, unknown>}[]) => rows.map((row) => ({date: row.date, ...row.values}));

describe('the files of «Download my data» in the import editors', () => {
    it('MDI-01 prices: every column, an empty one and a price under a millionth', async () => {
        const [rows] = await importFile(PriceDataImportModal, {currency: 'EUR'}, golden.prices);

        expect(read(rows)).toEqual([
            {date: '2025-01-02', currency: 'EUR', close: 10.75, open: 10.5, high: 11, low: 10, volume: 1500000},
            {date: '2025-01-03', currency: 'EUR', close: 0.000000012345, open: null, high: null, low: null, volume: null},
        ]);
    });

    it('MDI-02 events: a negative value, a note with a separator and quotes, a formula back without its apostrophe', async () => {
        const [rows] = await importFile(EventDataImportModal, {}, golden.events);

        expect(read(rows)).toEqual([
            {date: '2025-01-02', currency: 'EUR', type: 'DIVIDEND', amount: 1.25, notes: 'first; "quoted" second', source: 'MANUAL'},
            {date: '2025-01-03', currency: 'EUR', type: 'PRICE_ADJUSTMENT', amount: -2.5, notes: '=1+1', source: 'MANUAL'},
        ]);
    });

    it.each([
        ['as the page shows it', 'EUR', 'USD'],
        ['with the page the other way round', 'USD', 'EUR'],
    ])('MDI-03 rates: the direction comes from the header, %s', async (_name, displayBase, displayQuote) => {
        const [rows, direction] = await importFile(FxDataImportModal, {displayBase, displayQuote}, golden.rates);

        expect(direction).toEqual({from: 'EUR', to: 'USD'});
        expect(read(rows)).toEqual([
            {date: '2025-01-02', rate: 1.0912},
            {date: '2025-01-03', rate: 0.000098765},
        ]);
    });
});
