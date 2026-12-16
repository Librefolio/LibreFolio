// @vitest-environment jsdom
/**
 * FxDataEditorSection — what a CSV import in the opposite direction saves (K6-1), component test (Vitest + jsdom).
 *
 * The import modal reads a file in either direction of the pair. A file in the direction opposite to the page's is
 * turned in the browser (`1 / rate` at 15 significant digits) so the table reads like the page; the save then sent that
 * turned value as `{base, quote, rate}`, and the server, which stores a pair in alphabetical order, could turn it again.
 *
 * Contract (K6-1):
 *   - the table (and the chart preview) keep showing the turned value;
 *   - a row imported in the opposite direction and not touched afterwards is sent as the file wrote it, in the file's
 *     orientation: `{base: <page quote>, quote: <page base>, date, rate: <the number in the file>}`;
 *   - once the user edits its value, or a later import in the page's direction overwrites it, it is sent as before:
 *     `{base, quote, rate: <the value in the table>}`;
 *   - a row nobody imported is sent as before, and a rate not above 0 is still not sent.
 *
 * Driven as the user drives it: the editor's CSV import with the real modal — the header `date;USD>EUR` is what sets the
 * file's direction — then the cells and the Save button. `$lib/api` is the real one but for the rates upsert, recorded
 * and answered here: the items sent are the subject, read across every call and matched by date.
 *
 * RED (expected failure before the cure): every case where the last thing to write a row is an opposite import — the row
 * goes out turned, in the page's orientation. GUARD (green before and after): the cases a naive cure would break.
 *
 * Registered in `scripts/test_runner/_frontend_utility.py`, `front_component_unit` (action `component-unit`).
 */
import {beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

vi.hoisted(() => {
    vi.stubGlobal('navigator', {language: 'en-US', languages: ['en-US']});
});

const api = vi.hoisted(() => ({upsertRates: vi.fn()}));

// Typed loosely on purpose, as in `AssetDataEditorSection.test.ts`: `typeof import('$lib/api')` makes the checker expand
// the whole generated client type past its instantiation budget.
vi.mock('$lib/api', async (importOriginal) => {
    const actual = await importOriginal<Record<string, unknown>>();
    return {
        ...actual,
        zodiosApi: {
            ...(actual.zodiosApi as object),
            upsert_rates_endpoint_api_v1_fx_currencies_rate_post: api.upsertRates,
        },
    };
});

import {fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import FxDataEditorSection from './FxDataEditorSection.svelte';

/** The stored days of the pair, and a day the pair does not have yet. */
const STORED = '2024-06-10';
const STORED_TOO = '2024-06-11';
const NEW = '2024-06-12';
const NEW_TOO = '2024-06-13';
const NEW_THREE = '2024-06-14';

/** The stored rate of both stored days, as the page reads it. */
const STORED_RATE = 1.08;

/** 1 / 3 at 15 significant digits: what the table shows for a 3 read in the opposite direction. */
const INVERSE_OF_3 = '0.333333333333333';

/** A rate item of the body the save sends. */
type SentRate = {base: string; quote: string; date: string; rate: unknown};

type Page = {base: string; quote: string};
const EUR_USD: Page = {base: 'EUR', quote: 'USD'};
const USD_EUR: Page = {base: 'USD', quote: 'EUR'};

function mount({base, quote}: Page = EUR_USD) {
    const onsave = vi.fn();
    const onpendingchange = vi.fn();
    const chartData = [STORED, STORED_TOO].map((date) => ({date, rate: STORED_RATE}));
    const {container} = render(FxDataEditorSection, {props: {base, quote, chartData, onsave, onpendingchange}});
    return {onsave, onpendingchange, container};
}

/** The rate field of the row of `date`. */
function rateInput(container: HTMLElement, date: string): HTMLInputElement {
    const input = container.querySelector<HTMLInputElement>(`tr[data-row-id="${date}"] input.cell-editable-number`);
    if (!input) throw new Error(`no rate field in the row ${date}`);
    return input;
}

/** The rows are drawn. */
async function ready(container: HTMLElement) {
    await waitFor(() => expect(rateInput(container, STORED).value, 'premise: the stored row is rendered').toBe(String(STORED_RATE)));
}

/** Import `lines` (`[date, rate]`) through the editor's CSV import, the file reading `from>to`. */
async function importCsv(from: string, to: string, lines: Array<[string, string]>) {
    await fireEvent.click(screen.getByTestId('fx-data-import-btn'));
    const input = await screen.findByTestId('csv-editor-input');
    const csv = [`date;${from}>${to}`, ...lines.map(([date, rate]) => `${date};${rate}`)].join('\n');
    await fireEvent.input(input, {target: {value: csv}});
    const confirm = screen.getByTestId('data-import-confirm');
    await waitFor(() => {
        expect(confirm).toHaveAttribute('data-valid-rows', String(lines.length));
        expect(confirm).toHaveAttribute('data-error-count', '0');
    });
    await fireEvent.click(confirm);
    await waitFor(() => expect(screen.queryByTestId('data-import-modal')).toBeNull());
}

/** Type `value` in the rate field of `date`. */
async function editRate(container: HTMLElement, date: string, value: string) {
    await fireEvent.input(rateInput(container, date), {target: {value}});
    await waitFor(() => expect(rateInput(container, date).value).toBe(value));
}

/** Click Save once it is enabled, wait for the save to finish (`onsave`), and answer the items sent, by date. */
async function save(onsave: ReturnType<typeof vi.fn>): Promise<Record<string, SentRate>> {
    const button = screen.getByTestId('fx-editor-save-btn');
    await waitFor(() => expect(button).toBeEnabled());
    await fireEvent.click(button);
    await waitFor(() => expect(onsave).toHaveBeenCalledTimes(1));
    const items = api.upsertRates.mock.calls.flatMap((call) => call[0] as SentRate[]);
    const byDate = Object.fromEntries(items.map((item) => [item.date, item]));
    expect(Object.keys(byDate), 'no date is sent twice').toHaveLength(items.length);
    return byDate;
}

/** The item of a row sent in the page's orientation. */
function asPage(page: Page, date: string, rate: number): SentRate {
    return {base: page.base, quote: page.quote, date, rate};
}

/** The item of a row sent in the orientation opposite to the page's: the file's. */
function asFile(page: Page, date: string, rate: number): SentRate {
    return {base: page.quote, quote: page.base, date, rate};
}

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    globalThis.localStorage?.clear();
    api.upsertRates.mockReset();
    api.upsertRates.mockImplementation(async (items: SentRate[]) => ({
        results: items.map((item) => ({success: true, action: 'inserted', rate: item.rate, date: item.date, base: item.base, quote: item.quote})),
        success_count: items.length,
        errors: [],
        rejected: [],
    }));
});

describe('FxDataEditorSection — an import in the opposite direction is saved as the file wrote it (K6-1)', () => {
    it.each<[string, Page]>([
        ['EUR → USD', EUR_USD],
        ['USD → EUR', USD_EUR],
    ])('RED, page %s: a new day and a stored day are shown turned, and sent as written in the file’s orientation', async (_label, page) => {
        const {onsave, onpendingchange, container} = mount(page);
        await ready(container);

        await importCsv(page.quote, page.base, [
            [STORED, '3'],
            [NEW, '0.8'],
        ]);

        // GUARD inside the case: the table and the chart preview read like the page.
        await waitFor(() => expect(rateInput(container, STORED).value).toBe(INVERSE_OF_3));
        expect(rateInput(container, NEW).value).toBe('1.25');
        const preview = onpendingchange.mock.calls.at(-1)?.[0] as {data: Array<{date: string; value: number}>};
        expect(preview.data).toEqual([
            {date: STORED, value: Number(INVERSE_OF_3)},
            {date: NEW, value: 1.25},
        ]);

        expect(await save(onsave)).toStrictEqual({
            [STORED]: asFile(page, STORED, 3),
            [NEW]: asFile(page, NEW, 0.8),
        });
    });

    it('RED: an import in the page’s direction then one in the opposite direction on the same days — the last one is sent, as written', async () => {
        const {onsave, container} = mount();
        await ready(container);

        await importCsv('EUR', 'USD', [
            [STORED, '1.1'],
            [NEW, '1.2'],
        ]);
        await importCsv('USD', 'EUR', [
            [STORED, '3'],
            [NEW, '0.8'],
        ]);
        await waitFor(() => expect(rateInput(container, NEW).value).toBe('1.25'));

        expect(await save(onsave)).toStrictEqual({
            [STORED]: asFile(EUR_USD, STORED, 3),
            [NEW]: asFile(EUR_USD, NEW, 0.8),
        });
    });

    it('RED: in one save, the untouched imported row is sent as written and a stored row edited by hand in the page’s orientation', async () => {
        const {onsave, container} = mount();
        await ready(container);

        await importCsv('USD', 'EUR', [[NEW, '3']]);
        await editRate(container, STORED_TOO, '1.5');

        expect(await save(onsave)).toStrictEqual({
            [STORED_TOO]: asPage(EUR_USD, STORED_TOO, 1.5),
            [NEW]: asFile(EUR_USD, NEW, 3),
        });
    });
});

describe('FxDataEditorSection — a row the user or a later import wrote again is sent as the table reads (K6-1)', () => {
    it('GUARD: imported in the opposite direction then edited — the typed value, in the page’s orientation (a new day and a stored day)', async () => {
        const {onsave, container} = mount();
        await ready(container);

        await importCsv('USD', 'EUR', [
            [STORED, '3'],
            [NEW, '0.8'],
        ]);
        await waitFor(() => expect(rateInput(container, NEW).value).toBe('1.25'));
        await editRate(container, STORED, '1.5');
        await editRate(container, NEW, '1.75');

        expect(await save(onsave)).toStrictEqual({
            [STORED]: asPage(EUR_USD, STORED, 1.5),
            [NEW]: asPage(EUR_USD, NEW, 1.75),
        });
    });

    it('GUARD: imported in the opposite direction, then again in the page’s direction — the second file’s value, in the page’s orientation', async () => {
        const {onsave, container} = mount();
        await ready(container);

        await importCsv('USD', 'EUR', [
            [STORED, '3'],
            [NEW, '0.8'],
        ]);
        await importCsv('EUR', 'USD', [
            [STORED, '1.1'],
            [NEW, '1.2'],
        ]);
        await waitFor(() => expect(rateInput(container, NEW).value).toBe('1.2'));

        expect(await save(onsave)).toStrictEqual({
            [STORED]: asPage(EUR_USD, STORED, 1.1),
            [NEW]: asPage(EUR_USD, NEW, 1.2),
        });
    });

    it('GUARD: imported in the opposite direction, cancelled, then the same number typed by hand — a typed value, in the page’s orientation', async () => {
        const {onsave, container} = mount();
        await ready(container);

        await importCsv('USD', 'EUR', [[STORED, '0.8']]);
        await waitFor(() => expect(rateInput(container, STORED).value).toBe('1.25'));
        await fireEvent.click(screen.getByTestId('fx-editor-cancel-btn'));
        await ready(container);
        await editRate(container, STORED, '1.25');

        expect(await save(onsave)).toStrictEqual({[STORED]: asPage(EUR_USD, STORED, 1.25)});
    });

    it('GUARD: an import in the page’s direction is sent as written, in the page’s orientation', async () => {
        const {onsave, container} = mount();
        await ready(container);

        await importCsv('EUR', 'USD', [
            [STORED, '3'],
            [NEW, '0.8'],
        ]);

        expect(await save(onsave)).toStrictEqual({
            [STORED]: asPage(EUR_USD, STORED, 3),
            [NEW]: asPage(EUR_USD, NEW, 0.8),
        });
    });

    it('GUARD: a rate not above 0 in an opposite-direction file is not sent', async () => {
        const {onsave, container} = mount();
        await ready(container);

        await importCsv('USD', 'EUR', [
            [NEW, '0'],
            [NEW_TOO, '-0.5'],
            [NEW_THREE, '0.8'],
        ]);

        // What the sound row carries is the RED cases' subject; here only which dates go out.
        expect(Object.keys(await save(onsave))).toEqual([NEW_THREE]);
    });
});
