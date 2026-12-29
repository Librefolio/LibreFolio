// @vitest-environment jsdom
/**
 * FxTable — component test (Vitest + jsdom): the FX list table's rate and its absolute Δ over the range, whichever way
 * round a row shows its pair. DF-8h-3 (15/12/2026) re-pins C-97c-4: a table is compact — 2 decimals, or the first 2
 * significant digits of a value under 1, never 0.0000 — and «Copy» keeps the whole value. The history below is C-97c-4's.
 *
 * The table view of the FX list shows, per pair, the last rate (column `rate`) and the absolute Δ over the range on
 * screen (column `deltaAbs`: the backend's `rangeDeltas`, `direct` for a row shown as stored and `inverse` for one the
 * user inverted, `isCardInverted`). Both are written with four fixed decimals — `formatFixed(r, 4)` in the rate cell,
 * `formatFixed(val, 4, {signed: true})` in `formatDelta` (FxTable.svelte) — so a weak currency read against a strong one
 * loses its digits: IDR→USD (≈ 0.0000625) reads `0.0001`, LBP→USD (≈ 0.0000112) `0.0000`, USD-VND inverted to VND→USD
 * (≈ 0.0000412) `0.0000`, a Δ of 0.0000021 `+0.0000`. The contract: `formatPrice(r, {minDecimals: 4})` and
 * `formatPrice(val, {minDecimals: 4, signed: true})` — four decimals at least, as many as the first four significant
 * digits need (`priceFractionDigits`, formatFixed.ts), at most twelve; a `+` on a rise, no sign on a zero. Markup and
 * classes unchanged: each cell stays a `{type: 'html'}` span.
 *
 * Reds on HEAD, because the sites still write `formatFixed(…, 4)`: the rate cell of IDR-USD at 0.0000625 (today
 * `0.0001`), of LBP-USD at 0.0000112 (today `0.0000`) and of USD-VND at 24272 inverted, 1/24272 (today `0.0000`); the Δ
 * cell of IDR-USD's rise of 0.0000021 (today `+0.0000`) and of inverted USD-VND's fall of 0.0000021 (today `-0.0000`).
 * Guards, green today and after: EUR-USD at 1.0823, flat over the range (`1.0823`, and `0.0000` with no sign), and IDR-USD
 * inverted — USD→IDR at 16000, a fall of 556 (`16,000.0000`, `-556.0000`).
 *
 * Premises, checked in each case before a cell is read: the cure's formatter writes the expected text
 * (`formatPrice(x, {minDecimals: 4[, signed: true]})`, the oracle: the typed strings are its own, not guesses) and the
 * site's formatter today writes what the cell shows today (`formatFixed(x, 4[, {signed: true}])`, the barrier). A red
 * after them is the site's.
 *
 * The harness. The real table on the real DataTable, with real i18n and the real inversion store: an inverted row is one
 * the user inverted earlier, set in the store before the mount, and the store is emptied after each case. As in
 * `FxMissingRate.test.ts`, `goto` is a spy, the currency store answers a fixed flag and the provider-icon version is a
 * plain store. No row has a provider (the providers column is hidden by default).
 *
 * Reading. The cells carry no `data-testid`: each is read by the attributes DataTable stamps — the row by the slug it was
 * given (`tr[data-row-id]`), the cell by its column's id (`td[data-column-id]`) — and holds its figure alone, so it is
 * compared whole. The way round a row shows its pair is read off its pair cell: its currency codes, in order. English UI
 * on jsdom's en-US browser, checked before each case: the digits are typed.
 *
 * Registered in `front_component_unit` (`scripts/test_runner/_frontend_utility.py`, action `component-unit`), next to
 * `FxMissingRate.test.ts`.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, onTestFinished, vi} from 'vitest';
import {writable} from 'svelte/store';

vi.mock('$app/navigation', () => ({goto: vi.fn()}));
const currencies = vi.hoisted(() => ({flag: '🏳️'}));
vi.mock('$lib/stores/reference/currencyStore', async () => ({
    ensureCurrenciesLoaded: vi.fn(),
    getCurrencyInfo: (code: string) => ({code, flag_emoji: currencies.flag}),
    currencyStoreVersion: (await import('svelte/store')).writable(0),
}));
vi.mock('$lib/stores/currencyGraphStore', () => ({fxProvidersVersion: writable(0)}));

import {get} from 'svelte/store';
import {goto} from '$app/navigation';
import {_} from '$lib/i18n';
import {fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {formatDay} from '$lib/utils/core/formatAxisDate';
import {uiLocale} from '$lib/stores/app/uiLocale';
import {clearCardInversions, setCardInverted} from '$lib/features/fx/fxCardInversionStore';
import type {RangeDelta} from '$lib/utils/rangeChange';
import itCatalogue from '$lib/i18n/it.json';
import {currencyStoreVersion} from '$lib/stores/reference/currencyStore';
import FxTable, {type FxRow} from './FxTable.svelte';

/**
 * A row of the pair `base`-`quote`, stored at `rate` on the last day of the range, with its Δs over the range or none.
 * `inverseRate` is the backend's `inverse_rate` (one over `rate` at 15 significant digits), which a row shown inverted
 * reads (DF-8h-7): the fixture writes it, the table never divides.
 */
function pair(base: string, quote: string, rate: number, inverseRate: number, rangeDeltas: {direct: RangeDelta; inverse: RangeDelta} | null = null): FxRow {
    return {slug: `${base}-${quote}`, base, quote, data: [{date: '2026-10-16', rate, inverseRate, backwardFillInfo: null}], manualOnly: false, providers: [], rangeDeltas};
}

/** IDR→USD as stored: 0.0000604 → 0.0000625 over the range, a rise of 0.0000021; USD→IDR, inverted: 16556 → 16000, a fall of 556. */
const IDR_USD = pair('IDR', 'USD', 0.0000625, 16000, {direct: {abs: 0.0000021, pct: 3.48}, inverse: {abs: -556, pct: -3.36}});
/** LBP→USD as stored, with no Δ. */
const LBP_USD = pair('LBP', 'USD', 0.0000112, 89285.7142857143);
/** USD→VND as stored: 23095 → 24272, a rise of 1177; VND→USD, inverted: 0.0000433 → 0.0000412, a fall of 0.0000021. */
const USD_VND = pair('USD', 'VND', 24272, 0.0000411997363216875, {direct: {abs: 1177, pct: 5.1}, inverse: {abs: -0.0000021, pct: -4.85}});
/** EUR→USD as stored, flat over the range. */
const EUR_USD = pair('EUR', 'USD', 1.0823, 0.923958237087684, {direct: {abs: 0, pct: 0}, inverse: {abs: 0, pct: 0}});

/** Mount the table on `rows` and wait for each of them; answer the mount. */
async function mountTable(rows: FxRow[]): Promise<HTMLElement> {
    const {container} = render(FxTable, {data: rows, loading: false});
    await waitFor(() => {
        for (const {slug} of rows) expect(container.querySelector(`tbody tr[data-row-id="${slug}"]`), `barrier: row ${slug} is rendered`).not.toBeNull();
    });
    return container;
}

/** The text of the `column` cell in the row `slug` of `table`, whitespace runs collapsed. */
function cellOf(table: HTMLElement, slug: string, column: 'pair' | 'rate' | 'deltaAbs'): string {
    const cell = table.querySelector<HTMLElement>(`tbody tr[data-row-id="${slug}"] td[data-column-id="${column}"]`);
    if (!cell) throw new Error(`row ${slug} has no ${column} cell`);
    return (cell.textContent ?? '').replace(/\s+/g, ' ').trim();
}

/** What «Copy» takes from the `column` cell of the row `slug`: its `data-copy-text`, or null when it has none. */
function copyOf(table: HTMLElement, slug: string, column: 'rate' | 'deltaAbs'): string | null {
    return table.querySelector(`tbody tr[data-row-id="${slug}"] td[data-column-id="${column}"] [data-copy-text]`)?.getAttribute('data-copy-text') ?? null;
}

/** The currency codes of the row `slug`'s pair cell, in the order the row shows them. */
function pairOf(table: HTMLElement, slug: string): string[] {
    return cellOf(table, slug, 'pair').match(/\b[A-Z]{3}\b/g) ?? [];
}

beforeAll(async () => {
    await setupI18n();
});

describe('FxTable — the rate and the absolute Δ are compact, either way round; «Copy» keeps them whole (DF-8h-3)', () => {
    beforeEach(() => {
        // The expected digits are typed: the premise that the table writes en-US, checked.
        expect(uiLocale(), 'control: an English UI on jsdom’s en-US browser is written en-US').toBe('en-US');
    });

    afterEach(() => {
        // The inversions a case sets live in a module-level store that outlives the table: empty it for the next case.
        clearCardInversions();
    });

    it('the rate cell: IDR→USD at 0.0000625 reads 0.000063 and LBP→USD at 0.0000112 reads 0.000011 — never 0.0000 — and copy whole', async () => {
        const table = await mountTable([IDR_USD, LBP_USD]);
        expect({idr: pairOf(table, 'IDR-USD'), lbp: pairOf(table, 'LBP-USD')}, 'barrier: both rows show the pair as stored').toEqual({idr: ['IDR', 'USD'], lbp: ['LBP', 'USD']});

        expect.soft(cellOf(table, 'IDR-USD', 'rate')).toBe('0.000063');
        expect.soft(copyOf(table, 'IDR-USD', 'rate')).toBe('0.0000625');
        expect.soft(cellOf(table, 'LBP-USD', 'rate')).toBe('0.000011');
        expect.soft(copyOf(table, 'LBP-USD', 'rate')).toBe('0.0000112');
    });

    it('the rate cell of a row shown inverted: USD-VND at 24272, as VND→USD, reads 0.000041', async () => {
        setCardInverted('USD-VND', true);
        const table = await mountTable([USD_VND]);
        expect(pairOf(table, 'USD-VND'), 'barrier: the row shows the pair inverted, VND→USD').toEqual(['VND', 'USD']);

        expect(cellOf(table, 'USD-VND', 'rate')).toBe('0.000041');
    });

    it('the Δ Abs cell: a rise of 0.0000021 reads +0.0000021, every digit already shown, so no copy text', async () => {
        const table = await mountTable([IDR_USD]);
        expect(pairOf(table, 'IDR-USD'), 'barrier: the row shows the pair as stored, so its Δ is the direct one').toEqual(['IDR', 'USD']);

        expect(cellOf(table, 'IDR-USD', 'deltaAbs')).toBe('+0.0000021');
        expect(copyOf(table, 'IDR-USD', 'deltaAbs')).toBeNull();
    });

    it('the Δ Abs cell of a row shown inverted reads its inverse Δ: a fall of 0.0000021 reads -0.0000021', async () => {
        setCardInverted('USD-VND', true);
        const table = await mountTable([USD_VND]);
        expect(pairOf(table, 'USD-VND'), 'barrier: the row shows the pair inverted, so its Δ is the inverse one').toEqual(['VND', 'USD']);

        expect(cellOf(table, 'USD-VND', 'deltaAbs')).toBe('-0.0000021');
    });

    it('a rate of 1 or more reads 2 decimals: EUR→USD at 1.0823 reads 1.08 and copies 1.0823; flat, 0.00 with no sign; USD→IDR 16,000.00 and -556.00', async () => {
        setCardInverted('IDR-USD', true);
        const table = await mountTable([EUR_USD, IDR_USD]);
        expect({eur: pairOf(table, 'EUR-USD'), idr: pairOf(table, 'IDR-USD')}, 'barrier: EUR-USD as stored, IDR-USD inverted').toEqual({eur: ['EUR', 'USD'], idr: ['USD', 'IDR']});

        expect({
            eurUsd: {rate: cellOf(table, 'EUR-USD', 'rate'), delta: cellOf(table, 'EUR-USD', 'deltaAbs')},
            usdIdr: {rate: cellOf(table, 'IDR-USD', 'rate'), delta: cellOf(table, 'IDR-USD', 'deltaAbs')},
        }).toEqual({eurUsd: {rate: '1.08', delta: '0.00'}, usdIdr: {rate: '16,000.00', delta: '-556.00'}});
        expect(copyOf(table, 'EUR-USD', 'rate')).toBe('1.0823');
    });
});

describe('FxTable — the row menu (77 SEL-M)', () => {
    it('a pair with no provider is not offered Sync; one with a provider is', async () => {
        // jsdom has no layout: a menu anchored on a ⋮ of no size closes at once, so each ⋮ is given a size
        const manual = {...EUR_USD, slug: 'EUR-CHF', quote: 'CHF', manualOnly: true};
        await mountTable([manual, EUR_USD]);
        const kebabEURCHF = screen.getByTestId('row-actions-EUR-CHF');
        vi.spyOn(kebabEURCHF, 'getBoundingClientRect').mockReturnValue(new DOMRect(10, 10, 24, 24));
        await fireEvent.click(kebabEURCHF);
        expect(within(await screen.findByTestId('context-menu')).queryByTestId('context-menu-action-sync')).toBeNull();
        await fireEvent.keyDown(window, {key: 'Escape'});
        await waitFor(() => expect(screen.queryByTestId('context-menu')).toBeNull());
        const kebabEURUSD = screen.getByTestId('row-actions-EUR-USD');
        vi.spyOn(kebabEURUSD, 'getBoundingClientRect').mockReturnValue(new DOMRect(10, 10, 24, 24));
        await fireEvent.click(kebabEURUSD);
        expect(within(await screen.findByTestId('context-menu')).getByTestId('context-menu-action-sync')).toBeInTheDocument();
    });
});

/**
 * FS-B9, option A in B (the developer, 21/12/2026): the FX table's Δ columns read as the asset table's — headed from the
 * catalogues («Δ Abs» and «Δ %» were literals, the same in every language), 100 px wide and 92 at least (the French
 * «+423,30 %» needs 92), a missing value last. The headers are read in Italian, whose «Δ Ass» is not the literal: the
 * expected text comes from the Italian catalogue.
 */
describe('FxTable — Δ columns as the asset table has them (FS-B9)', () => {
    /** The value behind a dotted key of a catalogue, if any. */
    const leafOf = (catalogue: unknown, key: string): unknown => key.split('.').reduce<unknown>((node, part) => (node !== null && typeof node === 'object' ? (node as Record<string, unknown>)[part] : undefined), catalogue);

    /** The pair slugs of the table, in the order shown. */
    const shownOrder = (): string[] => Array.from(document.querySelectorAll('tbody tr[data-row-id]'), (tr) => tr.getAttribute('data-row-id') ?? '');

    it('the Δ Abs and Δ % columns are headed from the catalogues: «Δ Ass» and «Δ %» in Italian', async () => {
        expect(leafOf(itCatalogue, 'measure.table.deltaAbs'), 'premise: the Italian catalogue heads the absolute Δ «Δ Ass»').toBe('Δ Ass');
        await setupI18n('it');
        onTestFinished(async () => {
            await setupI18n('en');
        });
        await mountTable([EUR_USD]);

        expect.soft(screen.getByTestId('dt-header-deltaAbs').textContent?.trim()).toBe('Δ Ass');
        expect.soft(screen.getByTestId('dt-header-deltaPct').textContent?.trim()).toBe(leafOf(itCatalogue, 'measure.table.deltaPct'));
    });

    it('every Δ % column is 100 px wide, 92 at least: Δ 1D, Δ % and a period column', async () => {
        render(FxTable, {data: [EUR_USD], loading: false, visiblePeriods: [{key: '3M', days: 91}]});
        await waitFor(() => expect(document.querySelector('tbody tr[data-row-id="EUR-USD"]')).not.toBeNull());
        const widthOf = (column: string) => {
            const style = screen.getByTestId(`dt-header-${column}`).getAttribute('style') ?? '';
            return {width: /(?:^|;\s*)width:\s*(\d+)px/.exec(style)?.[1], min: /min-width:\s*(\d+)px/.exec(style)?.[1]};
        };
        expect({delta_1D: widthOf('delta_1D'), deltaPct: widthOf('deltaPct'), delta_3M: widthOf('delta_3M')}).toEqual({
            delta_1D: {width: '100', min: '92'},
            deltaPct: {width: '100', min: '92'},
            delta_3M: {width: '100', min: '92'},
        });
    });

    it('guard: a missing Δ % sorts last both ways', async () => {
        await mountTable([IDR_USD, LBP_USD, USD_VND]);
        await fireEvent.click(screen.getByTestId('dt-sort-deltaPct'));
        const first = shownOrder();
        await fireEvent.click(screen.getByTestId('dt-sort-deltaPct'));
        expect({first, second: shownOrder()}).toEqual({first: ['IDR-USD', 'USD-VND', 'LBP-USD'], second: ['USD-VND', 'IDR-USD', 'LBP-USD']});
    });
});

describe('FxTable — the day the change over the range is measured from (CF-4)', () => {
    const DIRECT_DAY = '2026-01-05';
    /** Not what the server sends (one day for both orientations): two days show which orientation the row reads. */
    const INVERSE_DAY = '2026-01-06';
    const DATED = pair('GBP', 'USD', 1.34, 0.746268656716418, {direct: {abs: 0.02, pct: 1.5, referenceDate: DIRECT_DAY}, inverse: {abs: -0.011, pct: -1.48, referenceDate: INVERSE_DAY}});
    /** A day, but no change either way: nothing to explain. */
    const DAY_ONLY = pair('USD', 'CAD', 1.38, 0.72463768115942, {direct: {abs: null, pct: null, referenceDate: DIRECT_DAY}, inverse: {abs: null, pct: null, referenceDate: DIRECT_DAY}});
    const sentence = (day: string) => get(_)('assets.rangeChangeSince', {values: {date: formatDay(day)}});

    afterEach(() => {
        clearCardInversions();
    });

    /** The span that carries the day in the `column` cell of the row `slug`, or null. */
    function dayOf(table: HTMLElement, slug: string, column: 'deltaAbs' | 'deltaPct'): HTMLElement | null {
        return table.querySelector<HTMLElement>(`tbody tr[data-row-id="${slug}"] td[data-column-id="${column}"] [data-reference-date]`);
    }

    it('both change cells name the day, to a mouse resting on them', async () => {
        const table = await mountTable([DATED]);

        for (const column of ['deltaAbs', 'deltaPct'] as const) {
            expect(dayOf(table, 'GBP-USD', column), column).toHaveAttribute('data-reference-date', DIRECT_DAY);
            expect(dayOf(table, 'GBP-USD', column), column).toHaveAttribute('title', sentence(DIRECT_DAY));
        }
    });

    it('a row shown inverted names the day of the orientation it shows', async () => {
        setCardInverted('GBP-USD', true);
        const table = await mountTable([DATED]);

        expect(dayOf(table, 'GBP-USD', 'deltaPct')).toHaveAttribute('title', sentence(INVERSE_DAY));
    });

    it('a row with no day, or with no change to show, names none', async () => {
        const table = await mountTable([EUR_USD, DAY_ONLY]);

        for (const slug of ['EUR-USD', 'USD-CAD']) {
            for (const column of ['deltaAbs', 'deltaPct'] as const) expect(dayOf(table, slug, column), `${slug} ${column}`).toBeNull();
        }
    });

    it('a click on the change still opens the pair: the day takes no click and no tab stop of its own', async () => {
        const table = await mountTable([DATED]);
        const change = dayOf(table, 'GBP-USD', 'deltaPct') as HTMLElement;
        expect(change.closest('[role="button"], [tabindex="0"]')?.closest('td') ?? null).toBeNull();
        vi.mocked(goto).mockClear();

        await fireEvent.click(change);

        expect(goto).toHaveBeenCalledTimes(1);
    });
});

describe('FxTable — the flags of the pair', () => {
    it('are the currencies’ own once the list of currencies arrives after the table', async () => {
        const table = await mountTable([EUR_USD]);
        expect(cellOf(table, 'EUR-USD', 'pair'), 'premise: the list is not in yet').toContain('🏳️');

        currencies.flag = '🇪🇺';
        currencyStoreVersion.update((version) => version + 1);

        await waitFor(() => expect(cellOf(table, 'EUR-USD', 'pair')).toBe('🇪🇺 EUR → 🇪🇺 USD'));
        currencies.flag = '🏳️';
    });
});
