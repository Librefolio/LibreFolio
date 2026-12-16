// @vitest-environment jsdom
/**
 * FxDataEditorSection — the wiring of a CSV import, an edit and a delete to what the save sends (DF-8h-7), component test.
 *
 * The rules of the rows (direction kept from the file, rate as decimal text, nothing divided) are pinned on the pure
 * functions in `fxEditorRows.test.ts`. Here only what they cannot see: that the component hands the import modal's
 * direction and its own `base`/`quote` to them, and that the items reach the endpoints.
 *
 * Driven as the user drives it: the editor's CSV import with the real modal (the header `date;USD>EUR` sets the file's
 * direction), the cells, a row's ⋮ menu and the Save button. `$lib/api` is the real one but for the rates upsert and
 * delete, recorded and answered here. The toast is compared with what the catalogue says for the same key, never with a
 * literal text.
 *
 * Registered in `scripts/test_runner/_frontend_utility.py`, `front_component_unit` (action `component-unit`).
 */
import {beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

vi.hoisted(() => {
    vi.stubGlobal('navigator', {language: 'en-US', languages: ['en-US']});
});

const api = vi.hoisted(() => ({upsertRates: vi.fn(), deleteRates: vi.fn()}));

// Typed loosely on purpose, as in `AssetDataEditorSection.test.ts`: `typeof import('$lib/api')` makes the checker expand
// the whole generated client type past its instantiation budget.
vi.mock('$lib/api', async (importOriginal) => {
    const actual = await importOriginal<Record<string, unknown>>();
    return {
        ...actual,
        zodiosApi: {
            ...(actual.zodiosApi as object),
            upsert_rates_endpoint_api_v1_fx_currencies_rate_post: api.upsertRates,
            delete_rates_endpoint_api_v1_fx_currencies_rate_delete: api.deleteRates,
        },
    };
});

import {get} from 'svelte/store';
import {fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {_ as t} from '$lib/i18n';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import FxDataEditorSection from './FxDataEditorSection.svelte';

/** A stored day of the pair, and one it does not have yet. */
const STORED = '2024-06-10';
const NEW = '2024-06-12';

type Page = {base: string; quote: string};
const EUR_USD: Page = {base: 'EUR', quote: 'USD'};
const USD_EUR: Page = {base: 'USD', quote: 'EUR'};

/** A rate item of the body the save sends. */
type SentRate = {base: string; quote: string; date: string; rate: unknown};

/** The stored point is kept alphabetically (EUR → USD 1.25); `inverseRate` is the backend's USD → EUR. */
function mount({base, quote}: Page = EUR_USD) {
    const onsave = vi.fn();
    const chartData = [{date: STORED, rate: 1.25, inverseRate: 0.8, backwardFillInfo: null}];
    const {container} = render(FxDataEditorSection, {props: {base, quote, chartData, onsave}});
    return {onsave, container};
}

/** The rate field of the row of `date`. */
function rateInput(container: HTMLElement, date: string): HTMLInputElement {
    const input = container.querySelector<HTMLInputElement>(`tr[data-row-id="${date}"] input.cell-editable-number`);
    if (!input) throw new Error(`no rate field in the row ${date}`);
    return input;
}

/** What the row of `date` reads: its rate and the direction it is written in. */
function shown(container: HTMLElement, date: string): [string, string] {
    const direction = container.querySelector(`tr[data-row-id="${date}"] td[data-column-id="direction"]`);
    return [rateInput(container, date).value, direction?.textContent?.trim() ?? ''];
}

/** The stored row is drawn. */
async function ready(container: HTMLElement) {
    await waitFor(() => expect(rateInput(container, STORED).value).not.toBe(''));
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

/** Click Save once it is enabled, and wait for the save to finish (`onsave`). */
async function save(onsave: ReturnType<typeof vi.fn>) {
    const button = screen.getByTestId('fx-editor-save-btn');
    await waitFor(() => expect(button).toBeEnabled());
    await fireEvent.click(button);
    await waitFor(() => expect(onsave).toHaveBeenCalledTimes(1));
}

/** The items the save upserted, by date. */
function sentRates(): Record<string, SentRate> {
    const items = api.upsertRates.mock.calls.flatMap((call) => call[0] as SentRate[]);
    return Object.fromEntries(items.map((item) => [item.date, item]));
}

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    toasts.clear();
    api.upsertRates.mockReset();
    api.upsertRates.mockImplementation(async (items: SentRate[]) => ({results: items, rejected: []}));
    api.deleteRates.mockReset();
    api.deleteRates.mockResolvedValue({results: [], total_deleted: 1});
});

describe('FxDataEditorSection — what a save sends (DF-8h-7)', () => {
    it('a file written the other way: the rows show the file’s rate and direction, and leave with that pair and rate', async () => {
        const {onsave, container} = mount();
        await ready(container);

        await importCsv('USD', 'EUR', [
            [STORED, '3'],
            [NEW, '0.85'],
        ]);
        await waitFor(() => expect(shown(container, STORED)).toEqual(['3', 'USD → EUR']));
        expect(shown(container, NEW)).toEqual(['0.85', 'USD → EUR']);
        await save(onsave);

        expect(sentRates()).toStrictEqual({
            [STORED]: {base: 'USD', quote: 'EUR', date: STORED, rate: '3'},
            [NEW]: {base: 'USD', quote: 'EUR', date: NEW, rate: '0.85'},
        });
    });

    it('a file written the page’s way, on an inverted page: the stored row reads the backend’s inverse, the imported ones leave as USD → EUR', async () => {
        const {onsave, container} = mount(USD_EUR);
        await ready(container);
        expect(shown(container, STORED)).toEqual(['0.8', 'USD → EUR']);

        await importCsv('USD', 'EUR', [
            [STORED, '0.9'],
            [NEW, '0.85'],
        ]);
        await save(onsave);

        expect(sentRates()).toStrictEqual({
            [STORED]: {base: 'USD', quote: 'EUR', date: STORED, rate: '0.9'},
            [NEW]: {base: 'USD', quote: 'EUR', date: NEW, rate: '0.85'},
        });
    });

    it('imported the other way then edited by hand: the typed rate leaves in the direction the row still shows', async () => {
        const {onsave, container} = mount();
        await ready(container);

        await importCsv('USD', 'EUR', [
            [STORED, '3'],
            [NEW, '0.85'],
        ]);
        await waitFor(() => expect(shown(container, NEW)).toEqual(['0.85', 'USD → EUR']));
        await editRate(container, STORED, '1.5');
        await editRate(container, NEW, '1.75');
        expect(shown(container, NEW)).toEqual(['1.75', 'USD → EUR']);
        await save(onsave);

        expect(sentRates()).toStrictEqual({
            [STORED]: {base: 'USD', quote: 'EUR', date: STORED, rate: '1.5'},
            [NEW]: {base: 'USD', quote: 'EUR', date: NEW, rate: '1.75'},
        });
    });

    it('a deleted row: the pair is deleted alphabetically, and the toast counts it as deleted', async () => {
        const {onsave, container} = mount(USD_EUR);
        await ready(container);

        const kebab = screen.getByTestId(`row-actions-${STORED}`);
        // jsdom measures every box as zero, and an anchored menu closes itself on a zero box: give the ⋮ a real one.
        kebab.getBoundingClientRect = () => ({x: 10, y: 10, left: 10, top: 10, right: 30, bottom: 30, width: 20, height: 20, toJSON: () => ({})});
        await fireEvent.click(kebab);
        await fireEvent.click(screen.getByTestId('context-menu-action-delete'));
        await save(onsave);

        expect(api.upsertRates).not.toHaveBeenCalled();
        expect(api.deleteRates.mock.calls).toStrictEqual([[[{from: 'EUR', to: 'USD', date_range: {start: STORED}}]]]);
        const translate = get(t);
        const deleted = translate('dataEditor.counter.deleted', {values: {n: 1}});
        expect(toasts.items.map(({variant, message}) => ({variant, message}))).toEqual([{variant: 'success', message: translate('fxDetail.savedSummary', {values: {details: deleted}})}]);
    });
});
