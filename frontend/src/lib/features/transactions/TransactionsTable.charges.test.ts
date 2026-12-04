// @vitest-environment jsdom
/**
 * TransactionsTable — a parent's linked charges fold under it (project 66, lot F5).
 * Component test (Vitest + jsdom). Contract: `66-F5-contract.md` §1 and §3.
 *
 * A BUY with a FEE and a TAX linked to it (`parent_transaction_id`), plus an unrelated DEPOSIT. The list order puts the
 * FEE before its parent and the TAX after the DEPOSIT, so «right after the parent» is something the table must do.
 *
 * What is covered, each absence behind a presence barrier (the BUY and the DEPOSIT rows are rendered):
 *   - folded by default: the charge rows are not in the table, the BUY carries the badge `tx-charges-badge-<id>` with
 *     `data-expanded="false"`;
 *   - a click on the badge shows the two charges right after the BUY and flips `data-expanded`; a second click hides them;
 *   - the BUY's 🔗 (`[data-tx-charges-toggle]`) opens and closes them too, and does not call `onLinkedPairClick`;
 *   - a charge row carries the arrow `tx-charge-arrow-<id>`; its 🔗 (`[data-tx-link]`) calls `onLinkedPairClick` with
 *     the charge;
 *   - a filter that is not on the type keeps the fold (decision R);
 *   - a type filter = FEE shows the FEE as a row of its own, with its arrow (decision S);
 *   - a sort makes the table flat: every row is there and the BUY has no toggle 🔗 (decision T);
 *   - a double-click on the badge or on the BUY's 🔗 does not open the view (a cell of the same row still does);
 *   - one charge and two charges read with different words (the catalogue's plural, not a fixed «charges»);
 *   - mounted on page 2 with a non-type filter, the table does not ask for page 1; a filter change afterwards does;
 *   - «Copy rows» of the selection bar (85 BTN-0d) reads the rows of other pages and the charges of a closed parent as
 *     the folded list shows them: the parent with its «N charges», the charges after it.
 *   - TL-19: an open charge takes no room on its page, so opening a parent moves no row and leaves the pager's total and
 *     page count as they were; the Type column's header button (`dt-header-action-typeIcon`, `data-state`) opens the
 *     parents of the page in view («open-all») or, when they are all open, closes them («close-all»); it shows only on
 *     the folded list (no sort, no type filter), not `compact`, with `chargesToggleAll` (default true), on a page with
 *     a parent. TL-19b: its icon is not the sort's (unfold to open, fold to close) and it comes after the filter.
 *
 * Selection: rows by `tbody tr[data-row-id="tx-<id>"]`, the rest by data-testid / data-* attributes. No translated text.
 */
import {afterAll, afterEach, beforeAll, describe, expect, it, vi} from 'vitest';

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy(
        {},
        {
            get(_target, property) {
                if (property === 'list_currencies_api_v1_utilities_currencies_get') {
                    return vi.fn(async () => ({items: [{code: 'EUR', name: 'Euro', symbol: '€', flag_emoji: '🇪🇺', country_codes: [], country_names: []}]}));
                }
                if (property === 'list_assets_api_v1_assets_query_get') return vi.fn(async () => []);
                return vi.fn(async () => undefined);
            },
        },
    ),
}));

const clipboard = vi.hoisted(() => ({writeTextToClipboard: vi.fn<(text: string) => Promise<void>>()}));
vi.mock('$lib/utils/clipboard', async (importOriginal) => ({...(await importOriginal<object>()), writeTextToClipboard: clipboard.writeTextToClipboard}));

import {flushSync} from 'svelte';
import {get} from 'svelte/store';
import {addMessages} from 'svelte-i18n';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {_ as t, locale} from '$lib/i18n';
import {ensureCurrenciesLoaded} from '$lib/stores/reference/currencyStore';
import {rowScreenText} from '$lib/components/table/rowCopyText';
import type {BulkAction, FilterValue} from '$lib/components/table/types';
import TransactionsTable from './TransactionsTable.svelte';
import type {TXReadItem} from './types';

const BROKER = {id: 61, name: 'F5 broker', portal_url: 'https://f5.example.com', icon_url: null, default_import_plugin: null};

const base = {asset_id: null, asset_event_id: null, tags: [], description: null, related_transaction_id: null, parent_transaction_id: null};

const BUY: TXReadItem = {...base, id: 9101, broker_id: BROKER.id, asset_id: 77, type: 'BUY', date: '2026-05-10', quantity: '10', cash: {code: 'EUR', amount: '-100.00'}};
const FEE: TXReadItem = {...base, id: 9102, broker_id: BROKER.id, asset_id: 77, type: 'FEE', date: '2026-05-10', quantity: '0', cash: {code: 'EUR', amount: '-5.00'}, parent_transaction_id: BUY.id};
const TAX: TXReadItem = {...base, id: 9103, broker_id: BROKER.id, asset_id: 77, type: 'TAX', date: '2026-05-10', quantity: '0', cash: {code: 'EUR', amount: '-2.00'}, parent_transaction_id: BUY.id};
const DEPOSIT: TXReadItem = {...base, id: 9104, broker_id: BROKER.id, type: 'DEPOSIT', date: '2026-05-01', quantity: '0', cash: {code: 'EUR', amount: '1000.00'}};

/** List order: a charge before its parent, the other after an unrelated row. */
const LIST = [FEE, BUY, DEPOSIT, TAX];

let mountSeq = 0;

type MountOpts = {
    rows?: TXReadItem[];
    onLinkedPairClick?: (row: TXReadItem) => void;
    onViewRow?: (row: TXReadItem) => void;
    onPageChange?: (page: number) => void;
    onFiltersChange?: (filters: Record<string, FilterValue>) => void;
    initialFilters?: Record<string, FilterValue>;
    currentPage?: number;
    pageSize?: number;
    selectionActions?: BulkAction<TXReadItem>[];
    compact?: boolean;
    /** TL-19: the Type column's «open all / close all» button (default true; the Bulk's picker passes false). */
    chargesToggleAll?: boolean;
};

function mount({rows = LIST, ...opts}: MountOpts = {}) {
    mountSeq += 1;
    return render(TransactionsTable, {
        mainRows: rows.map((r) => structuredClone(r)),
        partnerRows: [],
        brokers: [{...BROKER}],
        eventTooltipMap: new Map(),
        // Each mount its own preferences key: nothing a previous test left in localStorage reaches this one.
        storageKeyOverride: `tx-charges-test-${mountSeq}`,
        ...opts,
    });
}

function trOf(id: number): HTMLElement | null {
    return document.querySelector<HTMLElement>(`tbody tr[data-row-id="tx-${id}"]`);
}

/** The ids of the rendered rows, in table order. */
function renderedIds(): string[] {
    return Array.from(document.querySelectorAll<HTMLElement>('tbody tr[data-row-id]')).map((tr) => tr.getAttribute('data-row-id') ?? '');
}

/** Presence barrier: the rows the table must draw in every mode are drawn. */
async function rowsReady(...txIds: number[]): Promise<void> {
    for (const id of txIds) await waitFor(() => expect(trOf(id), `row tx-${id} is rendered`).not.toBeNull());
}

async function badge(): Promise<HTMLElement> {
    return screen.findByTestId(`tx-charges-badge-${BUY.id}`);
}

beforeAll(async () => {
    await setupI18n();
    await ensureCurrenciesLoaded('en');
});

afterEach(() => {
    try {
        localStorage.clear();
    } catch {
        /* no storage: nothing to clear */
    }
});

describe('TransactionsTable — charges folded by default', () => {
    it('hides the charge rows and gives the BUY a closed badge', async () => {
        mount();
        await rowsReady(BUY.id, DEPOSIT.id);

        expect(trOf(FEE.id), 'FEE folded under the BUY').toBeNull();
        expect(trOf(TAX.id), 'TAX folded under the BUY').toBeNull();
        const b = await badge();
        expect(b).toHaveAttribute('data-expanded', 'false');
        // The badge sits in the BUY row, not anywhere else.
        expect(trOf(BUY.id)!.contains(b)).toBe(true);
    });

    it('an unrelated row has no badge', async () => {
        mount();
        await rowsReady(BUY.id, DEPOSIT.id);
        await badge();

        expect(screen.queryByTestId(`tx-charges-badge-${DEPOSIT.id}`)).toBeNull();
    });
});

describe('TransactionsTable — the badge opens and closes the charges', () => {
    it('a click shows both charges right after the BUY; a second click hides them', async () => {
        mount();
        await rowsReady(BUY.id, DEPOSIT.id);
        const b = await badge();

        await fireEvent.click(b);

        await waitFor(() => expect(trOf(FEE.id)).not.toBeNull());
        await waitFor(() => expect(trOf(TAX.id)).not.toBeNull());
        expect(await badge()).toHaveAttribute('data-expanded', 'true');
        const order = renderedIds();
        const at = order.indexOf(`tx-${BUY.id}`);
        expect(order.slice(at, at + 3), 'the charges come right after their parent, in list order').toEqual([`tx-${BUY.id}`, `tx-${FEE.id}`, `tx-${TAX.id}`]);

        await fireEvent.click(await badge());

        await waitFor(() => expect(trOf(FEE.id)).toBeNull());
        expect(trOf(TAX.id)).toBeNull();
        expect(trOf(BUY.id)).not.toBeNull();
        expect(await badge()).toHaveAttribute('data-expanded', 'false');
    });

    it('a charge row carries the arrow, the BUY does not', async () => {
        mount();
        await rowsReady(BUY.id, DEPOSIT.id);
        await fireEvent.click(await badge());
        await waitFor(() => expect(trOf(FEE.id)).not.toBeNull());

        expect(trOf(FEE.id)!.querySelector(`[data-testid="tx-charge-arrow-${FEE.id}"]`)).not.toBeNull();
        expect(trOf(TAX.id)!.querySelector(`[data-testid="tx-charge-arrow-${TAX.id}"]`)).not.toBeNull();
        expect(trOf(BUY.id)!.querySelector('[data-testid^="tx-charge-arrow-"]')).toBeNull();
    });
});

describe('TransactionsTable — the 🔗 of the BUY and of a charge', () => {
    it('the BUY 🔗 opens and closes the charges, and is not a link to another row', async () => {
        const onLinkedPairClick = vi.fn();
        mount({onLinkedPairClick});
        await rowsReady(BUY.id, DEPOSIT.id);
        const toggle = await waitFor(() => {
            const el = trOf(BUY.id)!.querySelector<HTMLElement>('[data-tx-charges-toggle]');
            expect(el, 'the BUY carries the charges toggle 🔗').not.toBeNull();
            return el!;
        });

        await fireEvent.click(toggle);
        await waitFor(() => expect(trOf(FEE.id)).not.toBeNull());
        expect(trOf(TAX.id)).not.toBeNull();
        expect(await badge()).toHaveAttribute('data-expanded', 'true');

        await fireEvent.click(trOf(BUY.id)!.querySelector<HTMLElement>('[data-tx-charges-toggle]')!);
        await waitFor(() => expect(trOf(FEE.id)).toBeNull());
        expect(await badge()).toHaveAttribute('data-expanded', 'false');

        expect(onLinkedPairClick).not.toHaveBeenCalled();
    });

    it('the 🔗 of a charge calls onLinkedPairClick with that charge', async () => {
        const onLinkedPairClick = vi.fn();
        mount({onLinkedPairClick});
        await rowsReady(BUY.id, DEPOSIT.id);
        await fireEvent.click(await badge());
        await waitFor(() => expect(trOf(FEE.id)).not.toBeNull());
        const link = trOf(FEE.id)!.querySelector<HTMLElement>(`[data-tx-link="${FEE.id}"]`);
        expect(link, 'the FEE carries its 🔗').not.toBeNull();

        await fireEvent.click(link!);

        expect(onLinkedPairClick).toHaveBeenCalledTimes(1);
        expect(onLinkedPairClick.mock.calls[0][0]).toMatchObject({id: FEE.id, parent_transaction_id: BUY.id});
    });
});

describe('TransactionsTable — filters and sort', () => {
    it('a filter that is not on the type keeps the charges folded', async () => {
        // An id range that holds all four rows: the filter is active, the fold stays (decision R).
        mount({initialFilters: {id: {type: 'number', min: BUY.id, max: DEPOSIT.id}}});
        await rowsReady(BUY.id, DEPOSIT.id);

        const b = await badge();
        expect(b).toHaveAttribute('data-expanded', 'false');
        expect(trOf(FEE.id)).toBeNull();
        expect(trOf(TAX.id)).toBeNull();

        await fireEvent.click(b);
        await waitFor(() => expect(trOf(FEE.id)).not.toBeNull());
        expect(trOf(TAX.id)).not.toBeNull();
    });

    it('a type filter = FEE shows the FEE as a row of its own, with its arrow', async () => {
        mount({initialFilters: {types: {type: 'enum', selected: ['FEE']}}});
        await rowsReady(FEE.id);

        expect(trOf(FEE.id)!.querySelector(`[data-testid="tx-charge-arrow-${FEE.id}"]`)).not.toBeNull();
        expect(trOf(BUY.id)).toBeNull();
        expect(trOf(TAX.id)).toBeNull();
        expect(trOf(DEPOSIT.id)).toBeNull();
    });

    it('a sort makes the table flat: every row is there, the BUY has no toggle 🔗', async () => {
        mount();
        await rowsReady(BUY.id, DEPOSIT.id);
        // Folded before the sort: the flat rows below are the sort's doing.
        await badge();
        expect(trOf(FEE.id)).toBeNull();

        await fireEvent.click(await screen.findByTestId('dt-sort-cash'));
        await waitFor(() => expect(screen.getByTestId('dt-header-cash')).not.toHaveAttribute('data-sort', 'none'));

        await rowsReady(BUY.id, FEE.id, TAX.id, DEPOSIT.id);
        expect(trOf(FEE.id)!.querySelector(`[data-testid="tx-charge-arrow-${FEE.id}"]`)).not.toBeNull();
        expect(trOf(BUY.id)!.querySelector('[data-tx-charges-toggle]')).toBeNull();
        // The badge stays, as a label.
        expect(trOf(BUY.id)!.querySelector(`[data-testid="tx-charges-badge-${BUY.id}"]`)).not.toBeNull();
    });
});

describe('TransactionsTable — a double-click on the charges toggles is not a double-click on the row', () => {
    it('the badge and the BUY 🔗 swallow the double-click; a cell of the same row still opens the view', async () => {
        const onViewRow = vi.fn();
        mount({onViewRow});
        await rowsReady(BUY.id, DEPOSIT.id);
        const toggle = await waitFor(() => {
            const el = trOf(BUY.id)!.querySelector<HTMLElement>('[data-tx-charges-toggle]');
            expect(el, 'the BUY carries the charges toggle 🔗').not.toBeNull();
            return el!;
        });

        await fireEvent.dblClick(await badge());
        await fireEvent.dblClick(toggle);
        expect(onViewRow, 'a double-click on the badge or the 🔗 does not open the view').not.toHaveBeenCalled();

        // Positive control in the same mount: the row's own double-click does reach onViewRow, so the silence above is
        // the toggles' doing and not a missing wiring.
        const idCell = trOf(BUY.id)!.querySelector<HTMLElement>(`[data-testid="tx-id-${BUY.id}"]`);
        expect(idCell, 'the BUY shows its id cell').not.toBeNull();
        await fireEvent.dblClick(idCell!);
        expect(onViewRow).toHaveBeenCalledTimes(1);
        expect(onViewRow.mock.calls[0][0]).toMatchObject({id: BUY.id});
    });
});

describe('TransactionsTable — the badge counts in the catalogue plural', () => {
    it('one charge and two charges do not read with the same word', async () => {
        // A second parent with a single FEE, beside the BUY with two charges.
        const BUY1: TXReadItem = {...BUY, id: 9111};
        const FEE1: TXReadItem = {...FEE, id: 9112, parent_transaction_id: BUY1.id};
        mount({rows: [...LIST, BUY1, FEE1]});
        await rowsReady(BUY.id, BUY1.id, DEPOSIT.id);

        const two = (await screen.findByTestId(`tx-charges-badge-${BUY.id}`)).textContent?.trim() ?? '';
        const one = (await screen.findByTestId(`tx-charges-badge-${BUY1.id}`)).textContent?.trim() ?? '';
        // The ICU `#` renders the count: the catalogue value was used, not its key.
        expect(two).toMatch(/\b2\b/);
        expect(one).toMatch(/\b1\b/);
        const lastWord = (text: string): string => text.split(/\s+/).at(-1) ?? '';
        expect(lastWord(one), `«${one}» and «${two}» end with the same word: no singular form`).not.toBe(lastWord(two));
    });
});

describe('TransactionsTable — the page resets on a filter change, not on mount', () => {
    /** Enough unrelated rows for three pages of two while the charges fold (BUY, DEPOSIT and four more). */
    const MORE: TXReadItem[] = [9105, 9106, 9107, 9108].map((id) => ({...DEPOSIT, id}));

    it('mounted on page 2 with a non-type filter, it stays; a filter change afterwards goes back to page 1', async () => {
        const onPageChange = vi.fn();
        const onFiltersChange = vi.fn();
        mount({
            rows: [...LIST, ...MORE],
            initialFilters: {id: {type: 'number', min: BUY.id, max: 9110}},
            currentPage: 2,
            pageSize: 2,
            onPageChange,
            onFiltersChange,
        });

        // Barriers: the table is on page 2 of its own paginator, and the filter record it opened with has come back.
        await waitFor(() => expect(document.querySelector('tbody tr[data-row-id]')).not.toBeNull());
        await waitFor(() => expect(screen.getByTestId('pagination-prev')).toBeEnabled());
        await waitFor(() =>
            expect(
                onFiltersChange.mock.calls.some(([record]) => record?.id != null),
                'the id filter came back',
            ).toBe(true),
        );
        // In jsdom the DataTable emits the opening record (with the id filter) more than once: none of those repeats
        // may read as a change. (jsdom never emits the empty record first, so this does not reach that guard.)
        expect(onPageChange, 'the filters the table opened with are not a change').not.toHaveBeenCalled();

        // Now a real change: reset the id filter from its header popover.
        await fireEvent.click(screen.getByTestId('col-filter-trigger-id'));
        await fireEvent.click(await screen.findByTestId('column-filter-reset'));

        await waitFor(() => expect(onPageChange).toHaveBeenCalledWith(1));
    });
});

describe('TransactionsTable — the 🔗 tooltip of a charge and of a folded parent shows its text once escaped', () => {
    /**
     * Marker values with the characters an extra escape would show as entities: an apostrophe (IT «un'altra», FR
     * «d'une»), an ampersand and angle brackets. Written into the active locale for this block and put back after it,
     * so no catalogue string is asserted.
     */
    const CHARGE_OF_OTHER = "Charge d'X & <Y>";
    const CHARGES_TOGGLE = "Toggle l'Z & <W>";
    const ENTITY = /&(#39|#x27|amp|lt|gt|quot);/;

    let current = 'en';
    let original: Record<string, string> = {};

    beforeAll(() => {
        current = get(locale) ?? 'en';
        original = {chargeOfOther: get(t)('transactions.linkTooltip.chargeOfOther'), chargesToggle: get(t)('transactions.linkTooltip.chargesToggle')};
        addMessages(current, {transactions: {linkTooltip: {chargeOfOther: CHARGE_OF_OTHER, chargesToggle: CHARGES_TOGGLE}}});
    });

    afterAll(() => {
        addMessages(current, {transactions: {linkTooltip: original}});
    });

    /**
     * Open the 🔗's bubble from the keyboard and return what the user reads in it: the 🔗 is a standard icon Button (85
     * BTN-3), so a focus brought by Tab shows it at once, its name in bold, then its help. A click cannot open it: the
     * table takes the 🔗's click in the capture phase. `text` is the whole bubble, `name` its bold line, `help` the rest.
     */
    async function tooltipOf(link: HTMLElement): Promise<{text: string; name: string; help: string}> {
        expect(link.tagName, 'the 🔗 is a button of its own').toBe('BUTTON');
        await fireEvent.keyDown(document, {key: 'Tab'});
        link.focus();
        flushSync();
        const tip = await screen.findByTestId('tooltip-content');
        const text = tip.textContent ?? '';
        const strong = tip.querySelector('strong');
        const name = strong?.textContent ?? '';
        return {text, name: name.trim(), help: (strong ? text.replace(name, '') : text).trim()};
    }

    it('a charge whose parent is not in the list reads chargeOfOther verbatim, never as entities', async () => {
        expect(get(t)('transactions.linkTooltip.chargeOfOther'), 'the marker is live in the active locale').toBe(CHARGE_OF_OTHER);
        const ORPHAN: TXReadItem = {...FEE, id: 9121, parent_transaction_id: 9999};
        mount({rows: [...LIST, ORPHAN]});
        await rowsReady(BUY.id, DEPOSIT.id, ORPHAN.id);

        const link = trOf(ORPHAN.id)!.querySelector<HTMLElement>(`[data-tx-link="${ORPHAN.id}"]`);
        expect(link, 'the orphan FEE carries its 🔗').not.toBeNull();
        const tip = await tooltipOf(link!);
        expect(tip.text, 'no entity reaches the reader').not.toMatch(ENTITY);
        // The long text is the 🔗's help, under its short name (85 BTN-3, R4).
        expect(tip.name).toBe(get(t)('transactions.linkTooltip.goToLinked'));
        expect(tip.help).toBe(CHARGE_OF_OTHER);
        expect(link, 'the help is the description too').toHaveAccessibleDescription(CHARGE_OF_OTHER);
    });

    it('the folded parent toggle reads chargesToggle verbatim, never as entities', async () => {
        expect(get(t)('transactions.linkTooltip.chargesToggle'), 'the marker is live in the active locale').toBe(CHARGES_TOGGLE);
        mount();
        await rowsReady(BUY.id, DEPOSIT.id);

        const toggle = await waitFor(() => {
            const el = trOf(BUY.id)!.querySelector<HTMLElement>('[data-tx-charges-toggle]');
            expect(el, 'the folded BUY carries the charges toggle 🔗').not.toBeNull();
            return el!;
        });
        const tip = await tooltipOf(toggle);
        expect(tip.text, 'no entity reaches the reader').not.toMatch(ENTITY);
        // The toggle says it all in its name: the bubble is the name alone.
        expect(tip.name).toBe(CHARGES_TOGGLE);
        expect(tip.help).toBe('');
        expect(toggle).toHaveAccessibleName(CHARGES_TOGGLE);
    });
});

/**
 * «Copy rows» (85 BTN-0d): what is copied is what the screen would show, for the rows the table does not draw too — the
 * ones of another page and the charges of a parent left closed. Each expected line is the row as it reads on screen, taken
 * from the table itself (`rowScreenText`) while the row is drawn.
 */
describe('TransactionsTable — copy rows with folded charges (85 BTN-0d)', () => {
    const lineOf = (id: number): string => rowScreenText(trOf(id)!);
    const tick = (id: number) => fireEvent.click(screen.getByTestId(`dt-row-checkbox-tx-${id}`));

    /** Chooses «Copy rows» of «Copy ▾» and returns the lines handed to the clipboard. */
    async function copiedLines(): Promise<string[]> {
        clipboard.writeTextToClipboard.mockReset();
        clipboard.writeTextToClipboard.mockResolvedValue(undefined);
        // «Copy ▾» opens a menu anchored to it; jsdom measures every box as zero, and such a menu closes on a zero box.
        const button = screen.getByTestId('selection-copy');
        button.getBoundingClientRect = () => ({x: 10, y: 10, left: 10, top: 10, right: 90, bottom: 40, width: 80, height: 30, toJSON: () => ({})});
        await fireEvent.click(button);
        await fireEvent.click(screen.getByTestId('selection-copy-rows'));
        await waitFor(() => expect(clipboard.writeTextToClipboard).toHaveBeenCalledTimes(1));
        return clipboard.writeTextToClipboard.mock.calls[0][0].split('\n');
    }

    it('a parent on another page keeps the bar, and is copied with its «N charges», as its own page shows it', async () => {
        const {rerender} = mount({pageSize: 1, currentPage: 1, selectionActions: []});
        await rowsReady(BUY.id);
        const shown = lineOf(BUY.id);
        const badgeWords = (await badge()).textContent?.replace(/\s+/g, ' ').trim() ?? '';
        expect(badgeWords, 'barrier: the badge says something').not.toBe('');
        expect(shown, 'barrier: and it is in the row’s text').toContain(badgeWords);
        await tick(BUY.id);

        await rerender({currentPage: 2});
        await rowsReady(DEPOSIT.id);
        expect(trOf(BUY.id), 'barrier: the BUY is on the other page').toBeNull();
        expect(screen.getByTestId('selection-toolbar')).toHaveAttribute('data-selected-count', '1');
        expect(await copiedLines()).toEqual([shown]);
        expect(document.querySelector('[data-copy-row-id]')).toBeNull();
    });

    it('the charges of a parent closed again are copied after it, as the open list shows them', async () => {
        mount({selectionActions: []});
        await rowsReady(BUY.id, DEPOSIT.id);
        await fireEvent.click(await badge());
        await rowsReady(FEE.id, TAX.id);
        for (const id of [TAX.id, DEPOSIT.id, FEE.id, BUY.id]) await tick(id);
        const order = renderedIds();
        expect(order, 'barrier: the open list').toEqual([`tx-${BUY.id}`, `tx-${FEE.id}`, `tx-${TAX.id}`, `tx-${DEPOSIT.id}`]);
        const shown = new Map([BUY.id, FEE.id, TAX.id, DEPOSIT.id].map((id) => [id, lineOf(id)]));

        await fireEvent.click(await badge());
        await waitFor(() => expect(trOf(FEE.id)).toBeNull());
        expect(trOf(TAX.id), 'barrier: the charges are not drawn').toBeNull();
        expect(screen.getByTestId('selection-toolbar')).toHaveAttribute('data-selected-count', '4');
        expect(await copiedLines()).toEqual([BUY.id, FEE.id, TAX.id, DEPOSIT.id].map((id) => shown.get(id)));
        expect(document.querySelector('[data-copy-row-id]')).toBeNull();
    });
});

/**
 * TL-19 — the grouped list pages the rows that open a page; an open charge rides along. Three parents with charges and
 * two plain rows, listed in this order, at a page size of 2:
 *   page 1: P1 (1 charge), P2 (2 charges) · page 2: D1, P3 (1 charge) · page 3: D2.
 * Opening a parent moves nothing: those three pages stay, whatever is open.
 */
describe('TransactionsTable — TL-19 paging and the «open all / close all» button', () => {
    const P1: TXReadItem = {...BUY, id: 9301};
    const F1: TXReadItem = {...FEE, id: 9302, parent_transaction_id: P1.id};
    const P2: TXReadItem = {...BUY, id: 9303};
    const F2: TXReadItem = {...FEE, id: 9304, parent_transaction_id: P2.id};
    const T2: TXReadItem = {...TAX, id: 9305, parent_transaction_id: P2.id};
    const D1: TXReadItem = {...DEPOSIT, id: 9306};
    const P3: TXReadItem = {...BUY, id: 9307};
    const F3: TXReadItem = {...FEE, id: 9308, parent_transaction_id: P3.id};
    const D2: TXReadItem = {...DEPOSIT, id: 9309};
    const PAGED = [P1, F1, P2, F2, T2, D1, P3, F3, D2];
    /** The rows that open a page: what the pager counts. */
    const OPENERS = 5;

    function mountPaged(opts: MountOpts = {}) {
        return mount({rows: PAGED, pageSize: 2, currentPage: 1, ...opts});
    }

    const ACTION = 'dt-header-action-typeIcon';

    function badgeOf(id: number): HTMLElement {
        const el = screen.getByTestId(`tx-charges-badge-${id}`);
        return el;
    }

    async function expectExpanded(id: number, expanded: boolean): Promise<void> {
        await waitFor(() => expect(badgeOf(id), `parent ${id}`).toHaveAttribute('data-expanded', expanded ? 'true' : 'false'));
    }

    /** Barrier: page 1 of the folded list is drawn (P1, P2) and page 2 is not (D1). */
    async function onPageOne(): Promise<void> {
        await rowsReady(P1.id, P2.id);
        expect(trOf(D1.id), 'barrier: D1 is on page 2').toBeNull();
        await waitFor(() => expect(badgeOf(P1.id)).toBeInTheDocument());
    }

    /** The leading number of the grouped pager's total (the number, never its word). */
    function pagerTotal(): number {
        const text = screen.getByTestId('pagination-total').textContent ?? '';
        const match = text.match(/\d+/);
        if (!match) throw new Error(`the pager's total shows no number: ${JSON.stringify(text)}`);
        return Number(match[0]);
    }

    /** Control: on the plain grouped list the button is there, so its absence in a variant is the variant's doing. */
    async function expectShownByDefault(): Promise<void> {
        mountPaged();
        await onPageOne();
        expect(await screen.findByTestId(ACTION), 'control: the button shows on the plain grouped list').toBeInTheDocument();
        cleanup();
    }

    describe('paging: an open charge takes no room', () => {
        it('opening a parent moves no row to another page', async () => {
            const {rerender} = mountPaged();
            await onPageOne();

            await fireEvent.click(badgeOf(P1.id));
            await rowsReady(F1.id);

            expect(trOf(P2.id), 'P2 stays on page 1 under the open P1').not.toBeNull();

            // Page 3 still holds D2 alone: nothing was pushed down.
            await rerender({currentPage: 3});
            await rowsReady(D2.id);
            expect(trOf(P3.id), 'P3 stays on page 2').toBeNull();
        });

        it('the pager counts the rows that open a page: opening a parent keeps its total and its pages', async () => {
            // P2 is the last row of page 1: opening it moves no row under any rule, so the counter is what is tested.
            const {rerender} = mountPaged();
            await onPageOne();
            await waitFor(() => expect(screen.getByTestId('pagination-total')).toBeInTheDocument());
            const totalBefore = screen.getByTestId('pagination-total').textContent;
            expect(pagerTotal(), 'folded: the rows that open a page').toBe(OPENERS);

            await fireEvent.click(badgeOf(P2.id));
            await rowsReady(F2.id, T2.id);
            expect(trOf(P1.id), 'barrier: page 1 is still in view').not.toBeNull();

            expect(screen.getByTestId('pagination-total').textContent, 'the total does not count the open charges').toBe(totalBefore);
            expect(pagerTotal()).toBe(OPENERS);

            // Three pages, as before: page 3 is the last.
            await rerender({currentPage: 3});
            await rowsReady(D2.id);
            expect(screen.getByTestId('pagination-next'), 'page 3 is still the last').toBeDisabled();
            expect(screen.getByTestId('pagination-prev')).toBeEnabled();
        });
    });

    describe('the button', () => {
        it('shows in the Type header of the grouped list with parents, reading open-all', async () => {
            mountPaged();
            await onPageOne();

            const action = await screen.findByTestId(ACTION);
            expect(action).toHaveAttribute('data-state', 'open-all');
            expect(screen.getByTestId('dt-header-typeIcon').contains(action), 'in the Type column header').toBe(true);
            expect(action, 'named from the catalogue, not left as its key').not.toHaveAttribute('aria-label', 'transactions.table.openAllCharges');
            expect(action.getAttribute('aria-label') ?? '').not.toBe('');
        });

        it('TL-19b: its icon is not the sort arrows (unfold to open, fold to close), and it comes after the filter', async () => {
            mountPaged();
            await onPageOne();

            const header = screen.getByTestId('dt-header-typeIcon');
            const action = await screen.findByTestId(ACTION);
            const iconOf = (el: Element): SVGElement | null => el.querySelector('svg');
            // Control: the sort button of the same header draws the two-way arrows.
            expect(iconOf(screen.getByTestId('dt-sort-typeIcon'))?.classList.contains('lucide-chevrons-up-down'), 'control: the sort arrows').toBe(true);

            expect(iconOf(action)?.classList.contains('lucide-unfold-vertical'), 'open-all: unfold').toBe(true);
            expect(iconOf(action)?.classList.contains('lucide-chevrons-up-down'), 'not the sort arrows').toBe(false);
            const filter = screen.getByTestId('col-filter-trigger-typeIcon');
            expect(filter.compareDocumentPosition(action) & Node.DOCUMENT_POSITION_FOLLOWING, 'after the filter').toBeTruthy();
            expect([...header.querySelectorAll('button')].at(-1), 'the last control of the header').toBe(action);

            await fireEvent.click(action);
            await waitFor(() => expect(screen.getByTestId(ACTION)).toHaveAttribute('data-state', 'close-all'));
            const closing = iconOf(screen.getByTestId(ACTION));
            expect(closing?.classList.contains('lucide-fold-vertical'), 'close-all: fold').toBe(true);
            expect(closing?.classList.contains('lucide-chevrons-down-up'), 'not the old arrows').toBe(false);
        });

        it('Open all opens the parents of the page in view, not those of another page', async () => {
            const {rerender} = mountPaged();
            await onPageOne();
            await expectExpanded(P1.id, false);
            await expectExpanded(P2.id, false);

            await fireEvent.click(await screen.findByTestId(ACTION));

            await expectExpanded(P1.id, true);
            await expectExpanded(P2.id, true);
            await rowsReady(F1.id, F2.id, T2.id);
            await waitFor(() => expect(screen.getByTestId(ACTION)).toHaveAttribute('data-state', 'close-all'));

            // P3 was on page 2 before the click: still closed.
            await rerender({currentPage: 2});
            await rowsReady(D1.id, P3.id);
            await expectExpanded(P3.id, false);
            expect(trOf(F3.id), 'P3’s charge stays folded').toBeNull();
        });

        it('one parent of two open still reads open-all; the click opens the other and leaves the first open', async () => {
            mountPaged();
            await onPageOne();
            await screen.findByTestId(ACTION);

            await fireEvent.click(badgeOf(P1.id));
            await rowsReady(F1.id);
            expect(screen.getByTestId(ACTION), 'not every parent of the page is open').toHaveAttribute('data-state', 'open-all');

            await fireEvent.click(screen.getByTestId(ACTION));

            await expectExpanded(P2.id, true);
            await expectExpanded(P1.id, true);
            expect(trOf(F1.id), 'P1 was not toggled closed').not.toBeNull();
            await rowsReady(F2.id, T2.id);
        });

        it('every parent of the page opened by hand reads close-all', async () => {
            mountPaged();
            await onPageOne();
            await screen.findByTestId(ACTION);

            await fireEvent.click(badgeOf(P1.id));
            await rowsReady(F1.id);
            await fireEvent.click(badgeOf(P2.id));
            await rowsReady(F2.id, T2.id);

            await waitFor(() => expect(screen.getByTestId(ACTION)).toHaveAttribute('data-state', 'close-all'));
            expect(screen.getByTestId(ACTION).getAttribute('aria-label'), 'named from the catalogue, not left as its key').not.toBe('transactions.table.closeAllCharges');
        });

        it('Close all closes the parents of the page in view, and the button reads open-all again', async () => {
            mountPaged();
            await onPageOne();
            await fireEvent.click(await screen.findByTestId(ACTION));
            await rowsReady(F1.id, F2.id, T2.id);
            await waitFor(() => expect(screen.getByTestId(ACTION)).toHaveAttribute('data-state', 'close-all'));
            const openLabel = screen.getByTestId(ACTION).getAttribute('aria-label');

            await fireEvent.click(screen.getByTestId(ACTION));

            await expectExpanded(P1.id, false);
            await expectExpanded(P2.id, false);
            await waitFor(() => expect(trOf(F1.id)).toBeNull());
            expect(trOf(F2.id)).toBeNull();
            expect(trOf(T2.id)).toBeNull();
            expect(trOf(P1.id), 'the parents stay').not.toBeNull();
            expect(trOf(P2.id)).not.toBeNull();
            await waitFor(() => expect(screen.getByTestId(ACTION)).toHaveAttribute('data-state', 'open-all'));
            expect(screen.getByTestId(ACTION).getAttribute('aria-label'), 'the two states have two names').not.toBe(openLabel);
        });
    });

    describe('where the button does not show', () => {
        it('hidden while a sort is active', async () => {
            mountPaged();
            await onPageOne();
            expect(await screen.findByTestId(ACTION), 'barrier: shown before the sort').toBeInTheDocument();

            await fireEvent.click(screen.getByTestId('dt-sort-cash'));
            await waitFor(() => expect(screen.getByTestId('dt-header-cash')).not.toHaveAttribute('data-sort', 'none'));
            await waitFor(() => expect(document.querySelector('tbody tr[data-row-id]')).not.toBeNull());
            expect(screen.getByTestId('dt-sort-typeIcon'), 'barrier: the Type header is drawn').toBeInTheDocument();

            await waitFor(() => expect(screen.queryByTestId(ACTION)).toBeNull());
        });

        it('hidden with a type filter', async () => {
            await expectShownByDefault();

            mountPaged({initialFilters: {types: {type: 'enum', selected: ['BUY']}}});
            await rowsReady(P1.id, P2.id);
            expect(screen.getByTestId('dt-sort-typeIcon'), 'barrier: the Type header is drawn').toBeInTheDocument();
            expect(screen.getByTestId(`tx-charges-badge-${P1.id}`), 'barrier: a parent is on the page').toBeInTheDocument();

            expect(screen.queryByTestId(ACTION)).toBeNull();
        });

        it('hidden in compact mode', async () => {
            await expectShownByDefault();

            mountPaged({compact: true});
            await onPageOne();
            expect(screen.getByTestId('dt-header-typeIcon'), 'barrier: the Type header is drawn').toBeInTheDocument();

            expect(screen.queryByTestId(ACTION)).toBeNull();
        });

        it('hidden with chargesToggleAll={false} (the Bulk’s picker)', async () => {
            await expectShownByDefault();

            mountPaged({chargesToggleAll: false});
            await onPageOne();
            expect(screen.getByTestId('dt-sort-typeIcon'), 'barrier: the Type header is drawn').toBeInTheDocument();

            expect(screen.queryByTestId(ACTION)).toBeNull();
        });

        it('hidden on a page with no parent, back on a page with one', async () => {
            const {rerender} = mountPaged();
            await onPageOne();
            expect(await screen.findByTestId(ACTION), 'barrier: shown on page 1').toBeInTheDocument();

            await rerender({currentPage: 3});
            await rowsReady(D2.id);
            expect(trOf(P1.id), 'barrier: page 1 is gone').toBeNull();
            expect(screen.getByTestId('dt-sort-typeIcon'), 'barrier: the Type header is drawn').toBeInTheDocument();
            await waitFor(() => expect(screen.queryByTestId(ACTION)).toBeNull());

            await rerender({currentPage: 1});
            await onPageOne();
            expect(await screen.findByTestId(ACTION)).toBeInTheDocument();
        });
    });
});
