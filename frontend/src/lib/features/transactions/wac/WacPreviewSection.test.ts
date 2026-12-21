// @vitest-environment jsdom
/**
 * WacPreviewSection — the qualifying-transactions table under the global privacy toggle.
 * Component test (Vitest + jsdom), workstream J (privacy), checkpoint C6.
 *
 * The rule, developer decision D5′-c: a UNIT value — a price, a WAC, a unit cost — is `public`
 * and always visible; a TOTAL — a cash amount, a value, a P&L — is `personal` and masked while
 * privacy is on. Every money cell of this table is a unit value: the unit cost of each
 * qualifying transaction — for a cross-currency row both the original amount and the converted
 * one — and the running WAC after it. A unit value is not patrimony without a quantity, and the
 * quantity beside it is the quantity of a transaction, which D5′ leaves visible (quantities are
 * masked only beside a price in positions and lots). So with privacy on, every cell of the
 * table must still read exactly as it reads with privacy off: digits and currency.
 *
 * How the two tests tell a regression apart:
 *   - a unit value left `personal` in a component that re-renders on the toggle fails the first
 *     test at its first toggle (off → on) and the second at mount;
 *   - a unit value left `personal` in a component that does NOT re-render on the toggle would
 *     pass the first test vacuously — the cells simply keep their mount-time text — and that is
 *     what the second test is for: mounted with privacy already on, a masked site renders
 *     masked whatever its reactivity.
 * There is no personal amount in this table to serve as an in-component positive control, so
 * every step checks two layer controls before the table, and a red names its layer: the flag
 * really moved (`isPrivacyEnabled()`), and a fresh personal call to the very formatter the cells
 * use masks. The quantity of each row is a third, always-visible control: it proves the row is
 * rendered and read in the right column, so a "digits present" assertion cannot pass on the
 * wrong cell.
 *
 * Selection. The table by its `{testid}-qualifying-table` handle; a row by the transaction id
 * its first cell prints — data this spec owns, never a position among the rows; a cell by the
 * column order of the template (#, type, date, quantity, unit cost, effect, WAC). The cells
 * publish no handle of their own, so every read first checks the header and the row still have
 * exactly those seven columns: a column added or moved fails with a message instead of reading
 * a neighbour. Nothing here reads translated text: headers are counted, never read.
 *
 * Expectations. The clear text of every cell comes from the formatter the template calls, with
 * the template's own options, computed with privacy off — the formatters follow the interface
 * locale, so a frozen literal would turn another locale red — and each one is checked once
 * against the digits put in. Masked strings are literals: a placeholder has no locale.
 * DF-8e (15/12/2026): every cell is compact — the quantity through `formatCompactDecimal`
 * (`minFraction` 0), the unit costs and the running WAC through `formatCompactCurrencyAmountPlain`.
 *
 * Storage. The shared `$app/environment` mock reports `browser: false`, so the privacy store
 * keeps the flag in memory and never touches `localStorage`; the component's own storage read
 * (the Total/Per-unit toggle) is try/catch-guarded and does not reach the table.
 *
 * The interface language (M-18 CP3a). The quantity of each qualifying transaction is the backend's
 * exact decimal string, written in the interface locale: `1.234.567,12` in an Italian UI, and in an
 * English one `1,234,567.12`, grouped from a thousand on — the contract of English. The expected
 * text is Intl's output for the interface locale, handed the compact digits (`compactDecimalText`,
 * DF-8e) as a string; no localized literal is typed. jsdom's browser is en-US: an English UI is
 * written en-US, an Italian one bare `it`. The unit cost of the same rows follows the interface
 * language too (the shared currency formatter): when the language is switched in place it is the
 * in-component control that the switch reached the table, so a red after it is the quantity's own.
 *
 * DF-8e (the developer and the coordinator, 15/12/2026; supersedes C-97c-1 for the table's cells):
 * every number of the table is compact, display only — 2 decimals when the integer part is not
 * zero, else the first 2 significant digits, rounded half-up on the text, trailing zeros dropped
 * down to 2 for a price and 0 for a quantity. A tiny price never reads `0.00`. The FX tooltip's
 * rate is not a table cell: it keeps C-97c-1's four significant digits (`formatPrice`).
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {flushSync, tick} from 'svelte';
import {waitLocale} from 'svelte-i18n';
import {get} from 'svelte/store';

// The only request this graph makes is the currency catalogue (the currency store behind the
// formatter, and the currency chip of the cost-basis input). It is answered here so every money
// cell carries a real symbol and flag, as in the app. Every other method is inert.
vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy(
        {},
        {
            get(_target, property) {
                if (property === 'list_currencies_api_v1_utilities_currencies_get') {
                    return vi.fn(async () => ({
                        items: [
                            {code: 'EUR', name: 'Euro', symbol: '€', flag_emoji: '🇪🇺', country_codes: [], country_names: []},
                            {code: 'USD', name: 'US Dollar', symbol: '$', flag_emoji: '🇺🇸', country_codes: ['US'], country_names: ['United States']},
                        ],
                    }));
                }
                return vi.fn(async () => undefined);
            },
        },
    ),
}));

import {fireEvent, render, screen, setupI18n, within} from '$test/component';
import {_ as translate} from '$lib/i18n';
import {currentLanguage} from '$lib/stores/app/language';
import {isPrivacyEnabled, setPrivacyEnabled, togglePrivacy} from '$lib/stores/app/privacyStore.svelte';
import {uiLocale} from '$lib/stores/app/uiLocale';
import {ensureCurrenciesLoaded, getCurrencyInfo} from '$lib/stores/reference/currencyStore';
import {compactDecimalText, formatCompactDecimal} from '$lib/utils/core/formatFixed';
import {formatDayRange} from '$lib/utils/core/formatAxisDate';
import {formatCompactCurrencyAmountPlain, formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import WacPreviewSection from './WacPreviewSection.svelte';

const P = PRIVACY_PLACEHOLDER;
const TESTID = 'c6-wac';

/** A same-currency BUY: unit cost and running WAC both in EUR, no conversion. */
const SAME_CURRENCY = {
    tx_id: 7101,
    type: 'BUY',
    date: '2026-01-15',
    quantity: '12.5',
    unit_cost: '98.76',
    currency: 'EUR',
    effect: 'add',
    running_wac: '98.76',
    fx_info: null,
};

/** A cross-currency BUY: paid 123.45 USD per unit, converted at 0.91 to the EUR the WAC is kept in. */
const CROSS_CURRENCY = {
    tx_id: 7102,
    type: 'BUY',
    date: '2026-02-20',
    quantity: '7.25',
    unit_cost: '112.34',
    currency: 'EUR',
    effect: 'add',
    running_wac: '103.7451',
    original_unit_cost: '123.45',
    original_currency: 'USD',
    fx_rate_used: '0.91',
    // One day back: an FX conversion (the 💱 badge renders), not a stale one (no banner).
    fx_info: {fx_rate_date: '2026-02-19', fx_days_back: 1},
};

const ROWS = [SAME_CURRENCY, CROSS_CURRENCY] as const;

/** The column order of the qualifying table, as the template writes it. */
const COLUMNS = ['id', 'type', 'date', 'quantity', 'unitCost', 'effect', 'wac'] as const;
type Column = (typeof COLUMNS)[number];

/** The cells under test, per row: the always-visible control and the two unit-value columns. */
interface RowCells {
    quantity: string;
    unitCost: string;
    wac: string;
}

/** Filled in `beforeAll`, once the currency cache is loaded, with privacy off. */
let clearCells: Record<number, RowCells> = {};
let personalClear = '';
const PERSONAL_AMOUNT = 4321.5;

/** Text as a reader sees it: whitespace runs collapsed, template indentation trimmed. */
function norm(text: string | null | undefined): string {
    return (text ?? '').replace(/\s+/g, ' ').trim();
}

/** The formatter the template calls for a unit cost or a running WAC, with its options, in the clear (DF-8e: compact). */
function plain(amount: string, code: string): string {
    return norm(formatCompactCurrencyAmountPlain(amount, code, {sensitivity: 'public'}));
}

/** The formatter the template calls for a quantity (DF-8e: compact, no decimal kept for its own sake). */
function quantityText(quantity: string): string {
    return norm(formatCompactDecimal(quantity, {minFraction: 0}));
}

/** A fresh `externalResult`, as TransactionFormModal passes it after a validate. */
function externalResult() {
    return {
        wac: {code: 'EUR', amount: '103.7451'},
        qualifying_txs: ROWS.map((row) => structuredClone(row)),
        missing_pairs: [],
    };
}

function mount(result: ReturnType<typeof externalResult> = externalResult()): void {
    // `value` already equals the result's WAC, so the auto-fill effect has nothing to push.
    render(WacPreviewSection, {value: {...result.wac}, onChange: vi.fn(), mode: 'auto', testid: TESTID, externalResult: result});
}

function table(): HTMLElement {
    return screen.getByTestId(`${TESTID}-qualifying-table`);
}

/** Open the qualifying table and assert it is open: the expand control is a toggle, so it is clicked only when the table is closed. */
async function openQualifyingTable(rows: ReadonlyArray<{tx_id: number}> = ROWS): Promise<void> {
    // Barrier: the expand control exists only once the external result has been adopted.
    const expand = await screen.findByTestId(`${TESTID}-show-qualifying`);
    if (!screen.queryByTestId(`${TESTID}-qualifying-table`)) await fireEvent.click(expand);
    expect(table(), 'the qualifying table is open').toBeInTheDocument();
    for (const row of rows) rowOf(row.tx_id);
}

/** The one body row whose first cell prints `txId`. */
function rowOf(txId: number): HTMLTableRowElement {
    const headers = table().querySelectorAll('thead th').length;
    if (headers !== COLUMNS.length) throw new Error(`the qualifying table has ${headers} columns, this spec maps ${COLUMNS.length}: re-read the template`);
    const matches = [...table().querySelectorAll<HTMLTableRowElement>('tbody tr')].filter((tr) => norm(tr.cells[COLUMNS.indexOf('id')]?.textContent) === String(txId));
    if (matches.length !== 1) throw new Error(`${matches.length} qualifying rows print tx #${txId}, expected exactly one`);
    if (matches[0].cells.length !== COLUMNS.length) throw new Error(`the row of tx #${txId} has ${matches[0].cells.length} cells for ${COLUMNS.length} columns`);
    return matches[0];
}

function cellText(txId: number, column: Column): string {
    return norm(rowOf(txId).cells[COLUMNS.indexOf(column)].textContent);
}

/** Every cell under test, keyed by transaction id: one object, so a red diff shows them all at once. */
function observedCells(): Record<number, RowCells> {
    return Object.fromEntries(ROWS.map((row) => [row.tx_id, {quantity: cellText(row.tx_id, 'quantity'), unitCost: cellText(row.tx_id, 'unitCost'), wac: cellText(row.tx_id, 'wac')}]));
}

/**
 * Flip the flag through the store's own toggle — the call the header's PrivacyToggle makes —
 * then flush: synchronously, and once more through the microtask the app itself waits on.
 */
async function togglePrivacyInPlace(): Promise<void> {
    togglePrivacy();
    flushSync();
    await tick();
}

/**
 * The table reads exactly as with privacy off, whatever the flag says. Controls first, so a red
 * names its layer; then the always-visible quantities; then the subject.
 */
function expectUnitValuesPublic(step: string, privacyOn: boolean): void {
    expect(isPrivacyEnabled(), `${step} — control: the flag`).toBe(privacyOn);
    expect(norm(formatCurrencyAmountPlain(PERSONAL_AMOUNT, 'EUR')), `${step} — control: a personal amount through the same formatter`).toBe(privacyOn ? `${P} € 🇪🇺 EUR` : personalClear);

    for (const row of ROWS) {
        expect(cellText(row.tx_id, 'quantity'), `${step} — control: the quantity of tx #${row.tx_id} stays visible`).toBe(clearCells[row.tx_id].quantity);
    }

    // The subject: unit cost (original → converted, or plain) and running WAC, every row at once.
    expect(observedCells(), `${step} — unit cost and running WAC are unit values, public under D5′-c: digits and currency as with privacy off`).toEqual(clearCells);
    expect(norm(table().textContent), `${step} — no placeholder anywhere in the qualifying table`).not.toContain(P);
}

beforeAll(async () => {
    await setupI18n();
    await ensureCurrenciesLoaded('en');
    // Control: the cache is really populated, so every money cell carries the symbol and flag.
    expect(getCurrencyInfo('USD').symbol).toBe('$');

    setPrivacyEnabled(false);
    personalClear = norm(formatCurrencyAmountPlain(PERSONAL_AMOUNT, 'EUR'));
    clearCells = {
        [SAME_CURRENCY.tx_id]: {
            quantity: quantityText(SAME_CURRENCY.quantity),
            unitCost: plain(SAME_CURRENCY.unit_cost, 'EUR'),
            wac: plain(SAME_CURRENCY.running_wac, 'EUR'),
        },
        [CROSS_CURRENCY.tx_id]: {
            quantity: quantityText(CROSS_CURRENCY.quantity),
            unitCost: `${plain(CROSS_CURRENCY.original_unit_cost, 'USD')} → ${plain(CROSS_CURRENCY.unit_cost, 'EUR')}`,
            wac: plain(CROSS_CURRENCY.running_wac, 'EUR'),
        },
    };

    // The clear expectations are the formatters' own output, so check once that they carry the
    // digits and currencies put in: a formatter masking unconditionally would otherwise make
    // "reads as with privacy off" compare the placeholder with itself. DF-8e: the running WAC
    // 103.7451 is compact, two decimals rounded half-up — 103.75.
    const digits = (text: string): string => text.replace(/\D/g, '');
    expect(digits(personalClear)).toBe('432150');
    expect(digits(clearCells[SAME_CURRENCY.tx_id].quantity)).toBe('125');
    expect(digits(clearCells[SAME_CURRENCY.tx_id].unitCost)).toBe('9876');
    expect(digits(clearCells[SAME_CURRENCY.tx_id].wac)).toBe('9876');
    expect(digits(clearCells[CROSS_CURRENCY.tx_id].quantity)).toBe('725');
    expect(digits(clearCells[CROSS_CURRENCY.tx_id].unitCost)).toBe('1234511234');
    expect(digits(clearCells[CROSS_CURRENCY.tx_id].wac)).toBe('10375');
    expect(clearCells[CROSS_CURRENCY.tx_id].unitCost).toMatch(/USD → .*EUR$/);
    for (const cells of Object.values(clearCells)) expect(Object.values(cells).join(' ')).not.toContain(P);
});

afterEach(() => {
    // The flag is module-level state shared by every test in this file: a leftover `true`
    // would mount the next table masked.
    setPrivacyEnabled(false);
});

describe('WacPreviewSection — qualifying table: unit cost and running WAC are public (D5′-c)', () => {
    it('mounted in the clear: keeps every unit cost (original → converted) and running WAC in the clear when privacy turns on in place, and after it turns off', async () => {
        mount();
        await openQualifyingTable();
        expectUnitValuesPublic('mount, privacy off', false);

        await togglePrivacyInPlace();
        expectUnitValuesPublic('off → on', true);

        await togglePrivacyInPlace();
        expectUnitValuesPublic('on → off', false);
    });

    it('mounted with privacy already on: shows every unit cost and running WAC from the first render, and still after privacy turns off', async () => {
        setPrivacyEnabled(true);
        flushSync();
        mount();
        await openQualifyingTable();
        expectUnitValuesPublic('mount, privacy on', true);

        await togglePrivacyInPlace();
        expectUnitValuesPublic('on → off', false);
    });
});

// ---------------------------------------------------------------------------
// M-18 CP3a — the quantity column in the interface language
// ---------------------------------------------------------------------------

/**
 * What Intl writes for the plain decimal `text` in `locale`, with exactly its own fraction digits. Intl is handed
 * the string, which Intl.NumberFormat v3 reads as an exact decimal: no double in between.
 */
function intlExact(locale: string, text: string): string {
    const fractionDigits = text.split('.')[1]?.length ?? 0;
    return new Intl.NumberFormat(locale, {minimumFractionDigits: fractionDigits, maximumFractionDigits: fractionDigits}).format(text as Intl.StringNumericLiteral);
}

describe('WacPreviewSection — qualifying table: the quantity column in the interface language (M-18 CP3a)', () => {
    type UiLanguage = 'en' | 'it';
    /** The interface locale of each language: jsdom's browser is en-US. */
    const LOCALE_OF: Readonly<Record<UiLanguage, string>> = {en: 'en-US', it: 'it'};

    /**
     * Quantities as the backend sends them: thousands with eight fraction digits, a small fraction, trailing zeros. This
     * block reads the notation; how many decimals a quantity keeps is the DF-8e block's subject (here 1234567.12,
     * 0.00012 and 6).
     */
    const DECIMAL_ROWS = [
        {...SAME_CURRENCY, tx_id: 7201, quantity: '1234567.12345678'},
        {...SAME_CURRENCY, tx_id: 7202, quantity: '0.00012345'},
        {...SAME_CURRENCY, tx_id: 7203, quantity: '6.000000'},
    ];

    function decimalResult(): ReturnType<typeof externalResult> {
        return {wac: {code: 'EUR', amount: SAME_CURRENCY.running_wac}, qualifying_txs: DECIMAL_ROWS.map((row) => structuredClone(row)), missing_pairs: []};
    }

    /** The quantity column as `locale` writes it: the compact digits (DF-8e, `minFraction` 0), handed to Intl as a string. */
    function quantitiesIn(locale: string): Record<number, string> {
        return Object.fromEntries(DECIMAL_ROWS.map((row) => [row.tx_id, norm(intlExact(locale, compactDecimalText(row.quantity, 0) ?? `not a decimal: ${row.quantity}`))]));
    }

    function observedQuantities(): Record<number, string> {
        return Object.fromEntries(DECIMAL_ROWS.map((row) => [row.tx_id, cellText(row.tx_id, 'quantity')]));
    }

    /** Change the UI language as LanguageSelector does, flush, and check the interface locale it gives. */
    async function uiLanguage(lang: UiLanguage): Promise<void> {
        currentLanguage.set(lang);
        await waitLocale(lang);
        flushSync();
        await tick();
        expect(uiLocale(), `control: a ${lang} UI on jsdom's en-US browser is written ${LOCALE_OF[lang]}`).toBe(LOCALE_OF[lang]);
    }

    afterEach(async () => {
        // The language is module-level state shared by every test of the file.
        await uiLanguage('en');
    });

    it('Italian UI: every quantity in Italian notation — the compact digits (DF-8e)', async () => {
        // DF-8e: the table shows the quantity compact (two decimals, trailing zeros dropped); the notation is this test's subject.
        await uiLanguage('it');
        expect(compactDecimalText(DECIMAL_ROWS[0].quantity, 0), 'control: the compact digits of the thousands row (DF-8e)').toBe('1234567.12');
        const italian = quantitiesIn('it');
        expect(italian[7201], 'control: Italian writes the quantity otherwise than English').not.toBe(quantitiesIn('en-US')[7201]);
        expect(italian[7201].replace(/\D/g, ''), 'control: and keeps the compact digits').toBe('123456712');

        mount(decimalResult());
        await openQualifyingTable(DECIMAL_ROWS);

        expect(observedQuantities()).toEqual(italian);
    });

    it('follows a language switch in place: English (en-US, grouped from 1,000 on — the new contract) → Italian → English', async () => {
        // DF-8e: quantities and the unit cost control are compact; the notation is this test's subject.
        await uiLanguage('en');
        mount(decimalResult());
        await openQualifyingTable(DECIMAL_ROWS);
        const unitCost = () => cellText(DECIMAL_ROWS[0].tx_id, 'unitCost');
        const unitCostEnglish = plain(SAME_CURRENCY.unit_cost, 'EUR');
        expect(unitCost(), 'control: the unit cost, written by the shared formatter in the English UI').toBe(unitCostEnglish);

        expect(observedQuantities(), 'English UI: en-US notation').toEqual(quantitiesIn('en-US'));

        await uiLanguage('it');
        const unitCostItalian = plain(SAME_CURRENCY.unit_cost, 'EUR');
        expect(unitCostItalian, 'control: Italian writes the unit cost otherwise').not.toBe(unitCostEnglish);
        expect(unitCost(), 'control: the unit cost followed the switch, so the table was redrawn').toBe(unitCostItalian);

        expect(observedQuantities(), 'switched to Italian in place').toEqual(quantitiesIn('it'));

        await uiLanguage('en');
        expect(unitCost(), 'control: the unit cost came back to English').toBe(unitCostEnglish);

        expect(observedQuantities(), 'back to English in place').toEqual(quantitiesIn('en-US'));
    });
});

// ---------------------------------------------------------------------------
// DF-8e — the qualifying table is compact; C-97c-1 — the FX tooltip loses no digit
// ---------------------------------------------------------------------------

/**
 * DF-8e (the developer and the coordinator, 15/12/2026). Every number of the table is compact, display only: 2 decimals
 * when the integer part is not zero, else the first 2 significant digits, rounded half-up on the text, trailing zeros
 * dropped down to 2 for a price (unit cost, running WAC) and 0 for a quantity. So the quantity 0.1234567891 reads
 * 0.12; a unit cost or running WAC of 0.000003457312 reads 0.0000035 — never 0.00 — on both branches of the WAC cell,
 * with a currency (`formatCompactCurrencyAmountPlain`) and without one (`formatCompactDecimal`); 123.4567 reads 123.46.
 *
 * C-97c-1 (D-C97c-1, the coordinator, 17/10) still holds for the FX tooltip, which is not a table cell: a rate keeps the
 * decimals its first four significant digits need (`formatPrice`, `{minDecimals: 4}`) — 0.000123456 → 0.0001235,
 * 1.08345678 → 1.0835.
 *
 * Reading. A cell by `rowOf`/`cellText` above: the transaction id this spec owns, the template's column order, checked.
 * A price is matched as a whole number token in its cell's text — no digit, decimal mark or separator glued to either
 * side — never as the full currency string, which stays the shared formatter's business. The FX rate is in the tooltip
 * of a cross-currency unit cost, opened by a click on its trigger (the one `button` in that cell) and read from
 * `tooltip-content`. English UI, set through the store: jsdom's browser is en-US, so the expected digits are typed.
 */
describe('WacPreviewSection — qualifying table: compact in the table (DF-8e): the first 2 significant digits, never 0.00; the FX tooltip on four (C-97c-1)', () => {
    /** Ten decimals, as `Transaction.quantity` keeps them. */
    const TEN_DECIMALS = {...SAME_CURRENCY, tx_id: 7301, quantity: '0.1234567891'};
    /** A tiny unit cost, and the running WAC it leaves: their first 2 significant digits, rounded half-up, are 0.0000035. */
    const TINY_PRICE = {...SAME_CURRENCY, tx_id: 7302, quantity: '1', unit_cost: '0.000003457312', running_wac: '0.000003457312'};
    /** The same running WAC on a row that names no currency: the other branch of the WAC cell. */
    const TINY_PRICE_NO_CURRENCY = {...TINY_PRICE, tx_id: 7303, currency: null};
    /** A running WAC with four decimals reads two, rounded half-up, on both branches. */
    const FOUR_DECIMAL_WAC = {...SAME_CURRENCY, tx_id: 7304, running_wac: '123.4567'};
    const FOUR_DECIMAL_WAC_NO_CURRENCY = {...FOUR_DECIMAL_WAC, tx_id: 7305, currency: null};
    /** Cross-currency rows, whose unit cost carries the FX tooltip with the rate used. Display only: nothing re-applies the rate. */
    const TINY_RATE = {...CROSS_CURRENCY, tx_id: 7306, fx_rate_used: '0.000123456'};
    const FOUR_DECIMAL_RATE = {...CROSS_CURRENCY, tx_id: 7307, fx_rate_used: '1.08345678'};
    const C97_ROWS = [TEN_DECIMALS, TINY_PRICE, TINY_PRICE_NO_CURRENCY, FOUR_DECIMAL_WAC, FOUR_DECIMAL_WAC_NO_CURRENCY, TINY_RATE, FOUR_DECIMAL_RATE];

    /** `digits` as a whole number in a text: no digit, decimal mark or group separator glued to either side. */
    function numberToken(digits: string): RegExp {
        return new RegExp(`(?<![\\d.,])${digits.replace(/\./g, '\\.')}(?![.,]?\\d)`);
    }

    /** The English UI, set as LanguageSelector sets it: on jsdom's en-US browser it is written en-US. */
    async function english(): Promise<void> {
        currentLanguage.set('en');
        await waitLocale('en');
        flushSync();
        await tick();
        expect(uiLocale(), 'control: an English UI on jsdom’s en-US browser is written en-US').toBe('en-US');
    }

    /** Every row of this block, as a validate response hands them over; the WAC already equals `value`, so nothing is auto-filled. */
    function mountRows(): void {
        const wac = {code: 'EUR', amount: SAME_CURRENCY.running_wac};
        render(WacPreviewSection, {value: {...wac}, onChange: vi.fn(), mode: 'auto', testid: TESTID, externalResult: {wac, qualifying_txs: C97_ROWS.map((row) => structuredClone(row)), missing_pairs: []}});
    }

    /** Open the FX tooltip of a cross-currency row — a click on the one trigger of its unit cost cell — and read it. */
    async function fxTooltipText(txId: number): Promise<string> {
        expect(screen.queryAllByTestId('tooltip-content'), 'premise: no tooltip is open yet').toHaveLength(0);
        const unitCost = rowOf(txId).cells[COLUMNS.indexOf('unitCost')];
        await fireEvent.click(within(unitCost).getByRole('button'));
        const open = await screen.findAllByTestId('tooltip-content');
        expect(open, `one tooltip open: the FX tooltip of tx #${txId}`).toHaveLength(1);
        return norm(open[0].textContent);
    }

    beforeEach(async () => {
        await english();
        mountRows();
        await openQualifyingTable(C97_ROWS);
    });

    it('the quantity 0.1234567891 reads 0.12 — compact, its first 2 significant digits', () => {
        // DF-8e: the table shows the quantity compact; the form and the copies keep the ten decimals.
        expect(cellText(TEN_DECIMALS.tx_id, 'quantity')).toBe('0.12');
    });

    it('a unit cost of 0.000003457312 EUR shows 0.0000035 with its currency — 2 significant digits, not 0.00', () => {
        // DF-8e: compact, the first 2 significant digits rounded half-up; a tiny cost never reads 0.00.
        const cell = cellText(TINY_PRICE.tx_id, 'unitCost');
        expect.soft(cell, 'the compact digits').toMatch(numberToken('0.0000035'));
        expect.soft(cell, 'not rounded to nothing').not.toMatch(numberToken('0.00'));
        expect.soft(cell, 'with its currency').toContain('EUR');
    });

    it('a running WAC of 0.000003457312 shows 0.0000035 — with its currency and without one, never 0.00', () => {
        // DF-8e: compact on both branches of the WAC cell; a tiny WAC never reads 0.00.
        const withCurrency = cellText(TINY_PRICE.tx_id, 'wac');
        const withoutCurrency = cellText(TINY_PRICE_NO_CURRENCY.tx_id, 'wac');
        expect.soft(withCurrency, 'with its currency').toMatch(numberToken('0.0000035'));
        expect.soft(withCurrency, 'with its currency: not rounded to nothing').not.toMatch(numberToken('0.00'));
        expect.soft(withCurrency, 'with its currency: the code is there').toContain('EUR');
        expect.soft(withoutCurrency, 'without a currency').toBe('0.0000035');
    });

    it('a running WAC of 123.4567 shows 123.46, with and without a currency', () => {
        // DF-8e: an integer part not zero → 2 decimals, rounded half-up.
        expect.soft(cellText(FOUR_DECIMAL_WAC.tx_id, 'wac'), 'with its currency').toMatch(numberToken('123.46'));
        expect.soft(cellText(FOUR_DECIMAL_WAC_NO_CURRENCY.tx_id, 'wac'), 'without a currency').toBe('123.46');
    });

    it('the FX tooltip writes a rate of 0.000123456 as 0.0001235 — four significant digits, not 0.0001', async () => {
        expect(await fxTooltipText(TINY_RATE.tx_id)).toMatch(numberToken('0.0001235'));
    });

    it('guard: the FX tooltip still writes a rate of 1.08345678 as 1.0835', async () => {
        expect(await fxTooltipText(FOUR_DECIMAL_RATE.tx_id)).toMatch(numberToken('1.0835'));
    });
});

// ---------------------------------------------------------------------------
// W6-1 — a split_rescale row is not a «Dilution»
// ---------------------------------------------------------------------------

/**
 * The backend preview sends `effect` in {add, add_zero_cost, reduce, split_rescale} (`_WAC_PREVIEW_EFFECTS`, portfolio_service.py).
 * The effect cell used to print the `addZeroCost` label («Dilution») for everything that was not add / reduce, so a row
 * that a split rescaled was mislabelled «Dilution». The contract: a `split_rescale` row prints
 * `transactions.wacPreview.effect.splitRescale` — a label of its own, not the add_zero_cost one — and an `add_zero_cost`
 * row still prints `addZeroCost`.
 *
 * Read through the catalogue, never typed: the expected text is `$_(key)` in the language the table is mounted in, and the
 * cell is selected by `rowOf` (a transaction id this block owns) and the column order of the template. Whether the four
 * catalogues carry the key is the business of `lib/i18n/transactionsWacPreviewEffectKeys.test.ts`.
 *
 * Red today: the split_rescale cell prints the addZeroCost label, and `splitRescale` is not in the catalogue.
 */
describe('WacPreviewSection — qualifying table: the effect column (W6-1)', () => {
    const EFFECT_KEY = 'transactions.wacPreview.effect';
    const SPLIT_RESCALE_ROW = {...SAME_CURRENCY, tx_id: 7401, effect: 'split_rescale'};
    const ZERO_COST_ROW = {...SAME_CURRENCY, tx_id: 7402, effect: 'add_zero_cost'};
    const ADD_ROW = {...SAME_CURRENCY, tx_id: 7403, effect: 'add'};
    const REDUCE_ROW = {...SAME_CURRENCY, tx_id: 7404, effect: 'reduce'};
    const EFFECT_ROWS = [SPLIT_RESCALE_ROW, ZERO_COST_ROW, ADD_ROW, REDUCE_ROW];

    /** The label of an effect key in the language the table is mounted in. */
    const label = (name: string): string => norm(get(translate)(`${EFFECT_KEY}.${name}`));

    beforeEach(async () => {
        await setupI18n('en');
        const wac = {code: 'EUR', amount: SAME_CURRENCY.running_wac};
        render(WacPreviewSection, {value: {...wac}, onChange: vi.fn(), mode: 'auto', testid: TESTID, externalResult: {wac, qualifying_txs: EFFECT_ROWS.map((row) => structuredClone(row)), missing_pairs: []}});
        await openQualifyingTable(EFFECT_ROWS);
    });

    it('a split_rescale row prints the splitRescale label, not the add_zero_cost one', () => {
        expect.soft(cellText(SPLIT_RESCALE_ROW.tx_id, 'effect'), 'the cell of the split_rescale row').toBe(label('splitRescale'));
        expect.soft(cellText(SPLIT_RESCALE_ROW.tx_id, 'effect'), 'the split_rescale row is not mislabelled with the add_zero_cost label').not.toBe(label('addZeroCost'));
    });

    it('the splitRescale label exists and is distinct from the add_zero_cost one', () => {
        expect.soft(label('splitRescale'), 'splitRescale is a catalogue entry (a missing key reads as itself)').not.toBe(`${EFFECT_KEY}.splitRescale`);
        expect.soft(label('splitRescale'), 'a label of its own').not.toBe(label('addZeroCost'));
    });

    it('guard: an add_zero_cost row still prints the addZeroCost label', () => {
        expect(label('addZeroCost'), 'control: addZeroCost is a catalogue entry').not.toBe(`${EFFECT_KEY}.addZeroCost`);
        expect(cellText(ZERO_COST_ROW.tx_id, 'effect')).toBe(label('addZeroCost'));
    });

    it('guard: add and reduce rows print their own labels', () => {
        expect.soft(cellText(ADD_ROW.tx_id, 'effect')).toBe(label('add'));
        expect.soft(cellText(REDUCE_ROW.tx_id, 'effect')).toBe(label('reduce'));
        expect.soft(label('add'), 'add and reduce are told apart').not.toBe(label('reduce'));
    });
});

/**
 * 85 BTN-9: the label explains itself (R1: `<testid>-help`, a button named by its words, its tooltip the description);
 * the «suggested» toggle carries the bulb and its hint (R2: a click still toggles the list, a rest shows the hint, the
 * hint is the description).
 */
describe('WacPreviewSection — the label and the suggested toggle explain (85 BTN-9)', () => {
    it('the label: a button named by the cost basis words, described by its tooltip', async () => {
        mount();
        const help = await screen.findByTestId(`${TESTID}-help`);
        expect(help.tagName).toBe('BUTTON');
        expect(help).toHaveAccessibleName(get(translate)('transactions.form.costBasis'));
        expect(help).toHaveAccessibleDescription(get(translate)('transactions.costBasisOverride.tooltip'));
        expect(help.querySelector('svg'), 'no ⓘ beside it').toBeNull();
    });

    it('the toggle: a click opens and closes the list; its hint is the description, and a rest shows it', async () => {
        mount();
        const toggle = await screen.findByTestId(`${TESTID}-show-qualifying`);
        const hint = get(translate)('transactions.wacPreview.validateToRecalculate');
        expect(toggle).toHaveAccessibleDescription(hint);
        expect(toggle.querySelector('svg'), 'the bulb sits inside the button').not.toBeNull();
        expect(screen.queryByTestId(`${TESTID}-qualifying-table`)).toBeNull();
        await fireEvent.click(toggle);
        expect(screen.getByTestId(`${TESTID}-qualifying-table`)).toBeInTheDocument();
        await fireEvent.click(toggle);
        expect(screen.queryByTestId(`${TESTID}-qualifying-table`)).toBeNull();

        const enter = new MouseEvent('pointerenter', {bubbles: false});
        Object.defineProperty(enter, 'pointerType', {value: 'mouse'});
        toggle.dispatchEvent(enter);
        expect((await screen.findByTestId('tooltip-content', {}, {timeout: 3_000})).textContent).toBe(hint);
        expect(screen.queryByTestId(`${TESTID}-qualifying-table`), 'a rest does not toggle').toBeNull();
    });
});

describe('WacPreviewSection — the days without an FX rate are written as ranges', () => {
    it('shows the ranges of a missing pair after the pair, and not the single dates', async () => {
        const result = {
            wac: null,
            qualifying_txs: [],
            missing_pairs: [{pair: 'USD/EUR', dates: ['2026-03-03', '2026-03-04', '2026-03-05'], ranges: [{start: '2026-03-03', end: '2026-03-05'}]}],
        };
        render(WacPreviewSection, {value: null, onChange: vi.fn(), mode: 'auto', testid: TESTID, externalResult: result});
        const box = await screen.findByTestId(`${TESTID}-missing-pairs`);
        const text = norm(box.textContent);
        expect(text).toContain(norm(formatDayRange('2026-03-03', '2026-03-05')));
        expect(text).not.toContain('2026-03-04');
    });
});
