// @vitest-environment jsdom
/**
 * AssetTable — component test (Vitest + jsdom).
 *
 * Subjects: the F15 usage badge plus lifecycle filtering, ordering and the
 * inactive table/card treatments. Lifecycle is read from the state the
 * components publish — `data-lifecycle` on the table's status dot and on the
 * card root, the `asset-row-inactive` row marker — never from a colour class.
 * Only the F15 usage badge still reads class tokens, exceptionally: its tint IS
 * the feature, and it stays on palette classes until the categorical roles
 * come (AF-2). Behaviour is located by semantic attributes and deterministic
 * ids, never by position.
 *
 * The store loaders the component kicks off (`ensureCurrenciesLoaded`,
 * `ensureAssetProvidersCached`) are fail-soft by design, so a `$lib/api` mock
 * whose calls resolve to `undefined` leaves the table rendering with empty
 * reference caches — which is exactly the state under test: the badge depends
 * on `txScope`/`txCount` props alone.
 *
 * Also the names of the Δ columns — the fixed 1D one and the period ones —
 * which come from the catalogues: read in a marker locale on the
 * `dt-header-*` testids, never in a language.
 *
 * C-97c-3 (the last describe): a quote keeps its significant digits — the
 * table's Last Price column, the card's live price and its absolute Δ.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, onTestFinished, vi} from 'vitest';

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy(
        {},
        {
            get() {
                return vi.fn(async () => undefined);
            },
        },
    ),
}));

import {get} from 'svelte/store';
import {addMessages} from 'svelte-i18n';
import {fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {_ as t} from '$lib/i18n';
import {uiLocale} from '$lib/stores/app/uiLocale';
import en from '$lib/i18n/en.json';
import itCatalogue from '$lib/i18n/it.json';
import fr from '$lib/i18n/fr.json';
import es from '$lib/i18n/es.json';
import AssetCard from './AssetCard.svelte';
import AssetTable, {type AssetRow} from './AssetTable.svelte';
import {matchesAssetLifecycle, orderAssetsByLifecycle} from './assetLifecycle';
import {getUserStorageKey} from '$lib/utils/storage';
import {isPrivacyEnabled, setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {formatCurrencyAmountHtml} from '$lib/utils/currency/currencyFormat';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';

function row(id: number, txCount: number, txScope: AssetRow['txScope'], active = true): AssetRow {
    return {
        id,
        display_name: `Asset ${id}`,
        currency: 'EUR',
        asset_type: 'STOCK',
        active,
        txCount,
        txScope,
    };
}

/** The one row of the mounted table, by the id this test gave it. */
function rowEl(id: number): HTMLElement {
    const el = document.querySelector<HTMLElement>(`tbody tr[data-row-id="${id}"]`);
    if (!el) throw new Error(`row ${id} not rendered`);
    return el;
}

/** The badge span in the row's txCount cell, or null. */
function badgeIn(rowElement: HTMLElement): HTMLElement | null {
    return rowElement.querySelector<HTMLElement>('td.td-data span.font-mono');
}

/** The lifecycle each status dot of the row publishes (`span[data-lifecycle]`), in document order. */
function lifecycleDotsIn(rowElement: HTMLElement): Array<string | null> {
    return Array.from(rowElement.querySelectorAll('span[data-lifecycle]'), (dot) => dot.getAttribute('data-lifecycle'));
}

beforeAll(async () => {
    await setupI18n();
});

describe('asset lifecycle', () => {
    it.each([
        {
            label: 'active only',
            showActive: true,
            showInactive: false,
            expected: ['active'],
        },
        {
            label: 'inactive only',
            showActive: false,
            showInactive: true,
            expected: ['inactive'],
        },
        {
            label: 'both toggles form a union',
            showActive: true,
            showInactive: true,
            expected: ['active', 'inactive'],
        },
        {
            label: 'neither toggle means no lifecycle filter',
            showActive: false,
            showInactive: false,
            expected: ['active', 'inactive'],
        },
    ])('$label', ({showActive, showInactive, expected}) => {
        const assets = [
            {name: 'active', active: true},
            {name: 'inactive', active: false},
        ];

        expect(assets.filter((asset) => matchesAssetLifecycle(asset.active, showActive, showInactive)).map((asset) => asset.name)).toEqual(expected);
    });

    it('orders active assets first while preserving the prior name order within each group', () => {
        const nameOrdered = [
            {id: 1, name: 'Alpha inactive', active: false},
            {id: 2, name: 'Bravo active', active: true},
            {id: 3, name: 'Charlie active', active: true},
            {id: 4, name: 'Delta inactive', active: false},
        ];

        expect(orderAssetsByLifecycle(nameOrdered).map((asset) => asset.name)).toEqual(['Bravo active', 'Charlie active', 'Alpha inactive', 'Delta inactive']);
        expect(nameOrdered.map((asset) => asset.name)).toEqual(['Alpha inactive', 'Bravo active', 'Charlie active', 'Delta inactive']);
    });

    it('marks only the inactive table row and keeps both lifecycle status dots', async () => {
        render(AssetTable, {
            data: [row(21, 1, 'own'), row(22, 0, 'analysis', false)],
        });

        await waitFor(() => {
            expect(document.querySelectorAll('tbody tr[data-row-id]')).toHaveLength(2);
        });

        const active = rowEl(21);
        const inactive = rowEl(22);
        expect(active).not.toHaveClass('asset-row-inactive');
        expect(inactive).toHaveClass('asset-row-inactive');
        // Exactly one status dot per row, publishing that row's lifecycle — so never the other one.
        expect(lifecycleDotsIn(active), 'active row: one dot, published active').toEqual(['active']);
        expect(lifecycleDotsIn(inactive), 'inactive row: one dot, published inactive').toEqual(['inactive']);
    });

    it('publishes the card lifecycle: active for an active asset, inactive for an inactive one', () => {
        render(AssetCard, {
            asset: {
                id: 31,
                display_name: 'Active card',
                currency: 'EUR',
                asset_type: 'STOCK',
                provider_code: null,
                active: true,
            },
        });
        render(AssetCard, {
            asset: {
                id: 32,
                display_name: 'Inactive card',
                currency: 'EUR',
                asset_type: 'STOCK',
                provider_code: null,
                active: false,
            },
        });

        const active = screen.getByTestId('asset-card-31');
        const inactive = screen.getByTestId('asset-card-32');
        expect(active).toHaveAttribute('data-lifecycle', 'active');
        expect(inactive).toHaveAttribute('data-lifecycle', 'inactive');
    });
});

describe('AssetTable — F15 usage badge', () => {
    it('publishes the scope on the count badge: own, others, analysis', async () => {
        render(AssetTable, {
            data: [row(1, 3, 'own'), row(2, 5, 'others'), row(3, 0, 'analysis')],
        });

        // Barrier: all three rows rendered before reading any badge.
        await waitFor(() => {
            expect(document.querySelectorAll('tbody tr[data-row-id]')).toHaveLength(3);
        });

        const own = badgeIn(rowEl(1));
        const others = badgeIn(rowEl(2));
        const analysis = badgeIn(rowEl(3));
        expect(own, 'own badge missing').not.toBeNull();
        expect(others, 'others badge missing').not.toBeNull();
        expect(analysis, 'analysis badge missing').not.toBeNull();

        expect(own).toHaveAttribute('data-scope', 'own');
        expect(others).toHaveAttribute('data-scope', 'others');
        expect(analysis).toHaveAttribute('data-scope', 'analysis');

        // The number the badge carries is the total tx count, whatever the scope.
        expect(own!.textContent?.trim()).toBe('3');
        expect(others!.textContent?.trim()).toBe('5');
        expect(analysis!.textContent?.trim()).toBe('0');
    });

    it('renders the badge with a zero count when txScope is omitted entirely', async () => {
        // Rows built before the F15 fields existed (or from a partial payload)
        // have neither txCount nor txScope: the cell must still render, scope 'none',
        // rather than crash the column.
        render(AssetTable, {data: [row(9, 0, undefined)]});

        await waitFor(() => expect(document.querySelector('tbody tr[data-row-id="9"]')).not.toBeNull());
        const badge = badgeIn(rowEl(9));
        expect(badge).not.toBeNull();
        expect(badge).toHaveAttribute('data-scope', 'none');
        expect(badge!.textContent?.trim()).toBe('0');
    });
});

describe('AssetTable — the Δ period columns are labelled from the catalogues (T, duration labels)', () => {
    // The Δ columns are headed with their period's key — `Δ 1D` for the fixed column, `Δ 3M` for the
    // period ones: English unit letters in every language. The contract is the date picker's and the
    // rolling window's, through the helper the asset and FX tables share (`deltaPeriodLabel`): `Δ ` and
    // then `datePicker.presets.days`, `.weeks`, `.months` or `.years` with the period's count as n.
    //
    // Observed without reading a language, in a marker locale: every key of the English catalogue reads
    // as a marker of itself (`⟦common.name⟧`) and each count key as a marker of itself and its n
    // (`⟦datePicker.presets.days n=1⟧`), so a header taken from the catalogue reads its marker and a
    // literal written in the code reads as itself. The Name header is the control: it already comes from
    // the catalogue. The marker locale registers the count keys itself, so whether the four catalogues
    // carry them — `days` is new — is asked of the JSON files, in the first case.
    //
    // Red today: the columns are headed `Δ 1D`, `Δ 3M` and `Δ 2Y`.

    /** A private-use language (BCP 47 reserves qaa–qtz): Intl accepts it, and it is none of the app's catalogues. */
    const MARKER_LOCALE = 'qaa';
    const CATALOGUES: Record<string, unknown> = {en, it: itCatalogue, fr, es};
    /** The count keys a Δ header reads, one per unit letter of a period key: D, W, M and Y. */
    const UNIT_KEYS = ['datePicker.presets.days', 'datePicker.presets.weeks', 'datePicker.presets.months', 'datePicker.presets.years'];

    /** How a label reads in the marker locale: `⟦key⟧`, or `⟦key n=3⟧` for a message given values. */
    const marked = (key: string, values: Record<string, string | number> = {}): string => `⟦${[key, ...Object.entries(values).map(([name, value]) => `${name}=${value}`)].join(' ')}⟧`;

    /** The value behind a dotted key of a catalogue, if any. */
    const leafOf = (catalogue: unknown, key: string): unknown => key.split('.').reduce<unknown>((node, part) => (node !== null && typeof node === 'object' ? (node as Record<string, unknown>)[part] : undefined), catalogue);

    /** Every dotted key of a catalogue that holds a string. */
    function stringKeysOf(node: unknown, prefix = ''): string[] {
        if (typeof node === 'string') return [prefix];
        if (node === null || typeof node !== 'object') return [];
        return Object.entries(node).flatMap(([part, child]) => stringKeysOf(child, prefix ? `${prefix}.${part}` : part));
    }

    /** Switch svelte-i18n to the marker locale: every key of the English catalogue reads as its marker, and each key of `counted` as its marker with the names of its values. */
    async function useMarkerLocale(counted: Record<string, readonly string[]>): Promise<void> {
        const messages: Record<string, string> = Object.fromEntries(stringKeysOf(en).map((key) => [key, marked(key)]));
        for (const [key, names] of Object.entries(counted)) messages[key] = marked(key, Object.fromEntries(names.map((name) => [name, `{${name}}`])));
        addMessages(MARKER_LOCALE, messages);
        await setupI18n(MARKER_LOCALE);
    }

    /** The text of a column's header, found by the `dt-header-<column id>` testid DataTable publishes. */
    const headerText = (columnId: string): string | undefined => screen.getByTestId(`dt-header-${columnId}`).textContent?.trim();

    /** Mount the table with one row and `visiblePeriods`, in the marker locale, and check that the locale is live. */
    async function mountMarked(visiblePeriods: ReadonlyArray<{key: string; days: number}> = []): Promise<void> {
        render(AssetTable, {data: [row(41, 2, 'own')], visiblePeriods});
        await waitFor(() => expect(document.querySelector('tbody tr[data-row-id="41"]')).not.toBeNull());
        expect(headerText('name'), 'control: a header the table already takes from the catalogue reads its marker').toBe(marked('common.name'));
    }

    beforeEach(async () => {
        await useMarkerLocale(Object.fromEntries(UNIT_KEYS.map((key) => [key, ['n']])));
    });

    afterEach(async () => {
        await setupI18n('en');
    });

    it('the four catalogues have days, weeks, months and years, each showing its count through {n}', () => {
        const gaps = UNIT_KEYS.flatMap((key) =>
            Object.entries(CATALOGUES).flatMap(([lang, catalogue]) => {
                const message = leafOf(catalogue, key);
                return typeof message === 'string' && message.includes('{n}') ? [] : [`${lang}: ${key}`];
            }),
        );

        expect(gaps, 'a count key missing from a catalogue, or without its {n}').toEqual([]);
    });

    it('heads the fixed 1D column Δ datePicker.presets.days n=1, with no period column visible', async () => {
        expect(get(t)('datePicker.presets.days', {values: {n: 1}}), 'control: the marker locale reads a count message called as the contract says').toBe(marked('datePicker.presets.days', {n: 1}));
        await mountMarked();

        expect(headerText('delta_1D')).toBe(`Δ ${marked('datePicker.presets.days', {n: 1})}`);
    });

    it('heads the 3M and 2Y columns Δ datePicker.presets.months n=3 and Δ datePicker.presets.years n=2', async () => {
        expect(get(t)('datePicker.presets.months', {values: {n: 3}}), 'control: the marker locale reads a count message called as the contract says').toBe(marked('datePicker.presets.months', {n: 3}));
        /** Two period columns as the page hands them to the table (`visiblePeriods`): the key and days of two of the backend's periods. */
        const periods = [
            {key: '3M', days: 91},
            {key: '2Y', days: 730},
        ];
        await mountMarked(periods);

        expect(Object.fromEntries(periods.map(({key}) => [key, headerText(`delta_${key}`)]))).toEqual({
            '3M': `Δ ${marked('datePicker.presets.months', {n: 3})}`,
            '2Y': `Δ ${marked('datePicker.presets.years', {n: 2})}`,
        });
    });
});

/**
 * C-97c-3 (decision D-C97c-1 of the coordinator, 17/10): a price on screen keeps its significant digits. DF-8h-3
 * (15/12/2026) re-pins the table's column: a table is compact (2 decimals, or 2 significant digits under 1) and «Copy»
 * keeps the whole quote; the card keeps C-97c-3's form. The history below is C-97c-3's.
 *
 * The asset list writes a quote with two fixed decimals in three places: the table's Last Price column
 * (`formatCurrencyAmountHtml(price, row.currency, {sensitivity: 'public'})`), the card's live price
 * (`formatFixed(Number(livePrice), 2)`) and the card's absolute Δ over the range (`asset-range-delta`,
 * `data-mode="absolute"`: `formatFixed(Number(deltaAbs), 2, {signed: true})`). A token quoted 0.0000034573 USD reads
 * `0.00`, one quoted 1.234 reads `1.23`, a Δ of 1.2e-7 `+0.00`. The contract: the column keeps its formatter, given
 * `{minFraction, maxFraction}` from `priceFractionDigits(price)`; the card's price is `formatPrice(livePrice)` and its Δ
 * `formatPrice(deltaAbs, {signed: true})` — two decimals at least, as many as the first four significant digits need
 * (`priceFractionDigits`, formatFixed.ts), a `+` on a rise and no sign on a zero.
 *
 * Reds: 0.0000034573 and 1.234 in the column and on the card (today `0.00` and `1.23`), the card's Δ of 1.2e-7 and of
 * -0.0000012 (today `+0.00` and `-0.00`). Guards, green today and after: 123.45 in the column and on the card, Δs of 1.5
 * (`+1.50`), -12.5 (`-12.50`) and 0 (`0.00`). Since FM-1 (22/12/2026) the card's Δ has an arrow and no sign: `▲ 1.50`,
 * `▼ 12.50`.
 *
 * Reading. The column's cell: in the row of the id this test gave it (`data-row-id`), the cell DataTable stamps with
 * the column's id (`data-column-id="lastPrice"`). The card's live price has no handle of its own: it is read in its
 * card (`asset-card-<id>`), mounted with no Δ, no transaction count and no chart, so the price is the only figure there.
 * The card's Δ: `asset-range-delta`, its mode checked. Each figure is matched as a whole number token, since the cell
 * and the card also hold the currency. English UI on jsdom's en-US browser, checked before each case: the digits are
 * typed.
 */
describe('AssetTable and AssetCard — a price keeps its significant digits (C-97c-3, D-C97c-1)', () => {
    /** `digits` as a whole number in a text: no digit, decimal mark, group separator or sign glued to either side. */
    function numberToken(digits: string): RegExp {
        return new RegExp(`(?<![\\d.,+\\-\\u2212])${digits.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?![.,]?\\d)`);
    }

    /** The card's Δ: the arrow of its direction, then the figure with no sign (FM-1). */
    function arrowed(arrow: '▲' | '▼', digits: string): RegExp {
        return new RegExp(`^${arrow} ${digits.replace('.', '\\.')} USD$`);
    }

    /** A table row of this block: asset `id`, quoted `lastPrice` USD. */
    function quoted(id: number, lastPrice: number): AssetRow {
        return {...row(id, 0, 'analysis'), currency: 'USD', lastPrice};
    }

    /** Mount the table on `rows` and wait for each of them. */
    async function mountTable(rows: AssetRow[]): Promise<void> {
        render(AssetTable, {data: rows});
        await waitFor(() => {
            for (const {id} of rows) expect(document.querySelector(`tbody tr[data-row-id="${id}"]`), `barrier: row ${id} is rendered`).not.toBeNull();
        });
    }

    /** The Last Price cell of row `id`, as text. */
    function lastPriceOf(id: number): string {
        const cell = rowEl(id).querySelector<HTMLElement>('td[data-column-id="lastPrice"]');
        if (!cell) throw new Error(`row ${id} has no lastPrice cell`);
        return (cell.textContent ?? '').replace(/\s+/g, ' ').trim();
    }

    /** Mount the card of asset `id` (USD, manual, active) with `props`, and return its root. */
    function mountCard(id: number, props: {livePrice?: number | null; deltaAbs?: number | null; primaryView?: 'percentage' | 'absolute'}): HTMLElement {
        render(AssetCard, {asset: {id, display_name: 'Quoted asset', currency: 'USD', asset_type: 'STOCK', provider_code: null, active: true}, ...props});
        return screen.getByTestId(`asset-card-${id}`);
    }

    /** The card's text: its live price is the only figure in it when it is mounted with no Δ. */
    function livePriceCardText(id: number, livePrice: number): string {
        return (mountCard(id, {livePrice}).textContent ?? '').replace(/\s+/g, ' ').trim();
    }

    /** The card's absolute Δ over the range, as text: `asset-range-delta`, checked to be in the absolute mode. */
    function absoluteDeltaOf(id: number, deltaAbs: number): string {
        const delta = within(mountCard(id, {deltaAbs, primaryView: 'absolute'})).getByTestId('asset-range-delta');
        expect(delta, 'barrier: the Δ shown is the absolute one').toHaveAttribute('data-mode', 'absolute');
        return (delta.textContent ?? '').replace(/\s+/g, ' ').trim();
    }

    beforeEach(() => {
        // The expected digits are typed: the premise that the list writes en-US, checked.
        expect(uiLocale(), 'control: an English UI on jsdom’s en-US browser is written en-US').toBe('en-US');
    });

    it('DF-8h-3: the Last Price column is compact — 0.0000034573 USD reads 0.0000035, 1.234 USD 1.23 — and copies the whole quote', async () => {
        await mountTable([quoted(61, 0.0000034573), quoted(62, 1.234)]);
        const copyOf = (id: number) => rowEl(id).querySelector('td[data-column-id="lastPrice"] [data-copy-text]')?.getAttribute('data-copy-text') ?? null;

        expect.soft(lastPriceOf(61), 'a quote of 0.0000034573 USD: its first 2 significant digits, never 0.00').toMatch(numberToken('0.0000035'));
        expect.soft(copyOf(61)).toBe('0.0000034573');
        expect.soft(lastPriceOf(62), 'a quote of 1.234 USD: 2 decimals').toMatch(numberToken('1.23'));
        expect.soft(copyOf(62)).toBe('1.234');
    });

    it('guard: the Last Price column still reads 123.45 for 123.45 USD', async () => {
        await mountTable([quoted(63, 123.45)]);

        expect(lastPriceOf(63)).toMatch(numberToken('123.45'));
    });

    it('the card’s live price: 0.0000034573 reads 0.000003457 and 1.234 reads 1.234, not 0.00 and 1.23', () => {
        expect.soft(livePriceCardText(71, 0.0000034573), 'a live price of 0.0000034573 (today 0.00)').toMatch(numberToken('0.000003457'));
        expect.soft(livePriceCardText(72, 1.234), 'a live price of 1.234 (today 1.23)').toMatch(numberToken('1.234'));
    });

    it('the card’s absolute Δ over the range: +1.2e-7 reads ▲ 0.00000012 and -0.0000012 reads ▼ 0.0000012, not 0.00', () => {
        expect.soft(absoluteDeltaOf(81, 1.2e-7), 'a rise of 1.2e-7').toMatch(arrowed('▲', '0.00000012'));
        expect.soft(absoluteDeltaOf(82, -0.0000012), 'a fall of 1.2e-6').toMatch(arrowed('▼', '0.0000012'));
    });

    it('guard: the card’s live price 123.45 reads 123.45; its Δs of 1.5, -12.5 and 0 read ▲ 1.50, ▼ 12.50 and 0.00', () => {
        expect.soft(livePriceCardText(73, 123.45), 'the live price').toMatch(numberToken('123.45'));
        expect.soft(absoluteDeltaOf(83, 1.5), 'a Δ of 1.5').toMatch(arrowed('▲', '1.50'));
        expect.soft(absoluteDeltaOf(84, -12.5), 'a Δ of -12.5').toMatch(arrowed('▼', '12.50'));
        expect.soft(absoluteDeltaOf(85, 0), 'a Δ of 0, no sign').toMatch(numberToken('0.00'));
    });
});

describe('AssetTable — the quote base quantity, in the locale and lined up (DF-8h-4b, DF-8h-6b)', () => {
    it('1000 and 1.5 read 1,000.0 and 1.5 in English: grouped, the decimals of the page', async () => {
        // The column is hidden by default: shown through a saved choice, as `a reader with saved column choices` does.
        const stored = new Map<string, string>([[getUserStorageKey('dataTable_df8h-qb_columnVisibilityOverrides'), JSON.stringify({quoteBaseQuantity: true})]]);
        vi.stubGlobal('localStorage', {getItem: (k: string) => stored.get(k) ?? null, setItem: (k: string, v: string) => void stored.set(k, String(v)), removeItem: (k: string) => void stored.delete(k), clear: () => stored.clear()});
        onTestFinished(() => {
            vi.unstubAllGlobals();
        });
        render(AssetTable, {
            data: [
                {...row(91, 0, 'analysis'), quote_base_quantity: 1000},
                {...row(92, 0, 'analysis'), quote_base_quantity: 1.5},
            ],
            storageKey: 'df8h-qb',
        });
        const cellOf = async (id: number) =>
            waitFor(() => {
                const cell = rowEl(id).querySelector<HTMLElement>('td[data-column-id="quoteBaseQuantity"]');
                if (!cell) throw new Error(`row ${id} has no quote base cell`);
                return (cell.textContent ?? '').trim();
            });
        expect(await cellOf(91)).toBe('1,000.0');
        expect(await cellOf(92)).toBe('1.5');
    });
});

// RN-23 (Q10 a): the risk columns, each row measured on its own asset (`assetListRisk.ts`). The max drawdown is shown, the
// others wait in the column menu; a figure the engine could not give is «—» with its reason; a row still measured is «…».
describe('AssetTable — the risk columns (RN-23)', () => {
    const figures = (values: Partial<Record<string, number | null>>, reasons: Record<string, string> = {}) => ({
        values: {maxDrawdown: null, volatility: null, annualReturn: null, sharpe: null, sortino: null, worstDay: null, bestDay: null, rally: null, ...values},
        reasons,
    });
    const cellOf = (rowId: number, column: string) => rowEl(rowId).querySelector<HTMLElement>(`[data-testid="asset-risk-cell"][data-column="${column}"]`);

    it('without risk figures the table has no risk column', async () => {
        render(AssetTable, {data: [row(1, 0, 'analysis')], storageKey: 'rn23-none'});
        await waitFor(() => expect(document.querySelector('tbody tr[data-row-id="1"]')).not.toBeNull());
        expect(screen.queryByTestId('dt-header-risk_maxDrawdown')).toBeNull();
    });

    it('shows the max drawdown and keeps the other risk columns hidden', async () => {
        render(AssetTable, {data: [row(1, 0, 'analysis')], storageKey: 'rn23-default', riskFigures: new Map([[1, figures({maxDrawdown: -0.25, volatility: 0.18})]])});
        await waitFor(() => expect(screen.getByTestId('dt-header-risk_maxDrawdown')).toBeInTheDocument());
        for (const hidden of ['volatility', 'annualReturn', 'sharpe', 'sortino', 'worstDay', 'bestDay', 'rally']) expect(screen.queryByTestId(`dt-header-risk_${hidden}`), hidden).toBeNull();
    });

    it('a reader with saved column choices from before still sees only the max drawdown among the new columns', async () => {
        // DataTable keeps only explicit choices: a column it never saw takes its own default. Saved before RN-23: a choice on
        // another column, and the column order without the risk columns.
        // jsdom on Node 26 has no global `localStorage` (see `L4WhatIf.test.ts`): a stand-in, for this case only.
        const stored = new Map<string, string>();
        vi.stubGlobal('localStorage', {getItem: (k: string) => stored.get(k) ?? null, setItem: (k: string, v: string) => void stored.set(k, String(v)), removeItem: (k: string) => void stored.delete(k), clear: () => stored.clear()});
        const key = (suffix: string) => getUserStorageKey(`dataTable_rn23-saved_${suffix}`);
        stored.set(key('columnVisibilityOverrides'), JSON.stringify({quoteBaseQuantity: true, provider: false}));
        stored.set(key('columnOrder'), JSON.stringify(['name', 'provider', 'quoteBaseQuantity']));
        try {
            render(AssetTable, {data: [row(1, 0, 'analysis')], storageKey: 'rn23-saved', riskFigures: new Map([[1, figures({maxDrawdown: -0.25})]])});
            await waitFor(() => expect(screen.getByTestId('dt-header-risk_maxDrawdown')).toBeInTheDocument());
            expect(screen.getByTestId('dt-header-quoteBaseQuantity'), 'control: the saved choice is read').toBeInTheDocument();
            for (const hidden of ['volatility', 'annualReturn', 'sharpe', 'sortino', 'worstDay', 'bestDay', 'rally']) expect(screen.queryByTestId(`dt-header-risk_${hidden}`), hidden).toBeNull();
        } finally {
            vi.unstubAllGlobals();
        }
    });

    it('a measured figure carries its value; a blank says why; a row not measured yet waits', async () => {
        const risk = new Map([
            [1, figures({maxDrawdown: -0.25})],
            [2, figures({}, {maxDrawdown: 'insufficient_history'})],
        ]);
        render(AssetTable, {data: [row(1, 0, 'analysis'), row(2, 0, 'analysis'), row(3, 0, 'analysis')], storageKey: 'rn23-cells', riskFigures: risk});
        await waitFor(() => expect(document.querySelectorAll('tbody tr[data-row-id]')).toHaveLength(3));

        expect(cellOf(1, 'maxDrawdown')).toHaveAttribute('data-state', 'value');
        expect(cellOf(1, 'maxDrawdown')).toHaveAttribute('data-value', '-0.25');
        expect(cellOf(2, 'maxDrawdown')).toHaveAttribute('data-state', 'blank');
        expect(cellOf(2, 'maxDrawdown')).toHaveAttribute('data-reason', 'insufficient_history');
        expect(cellOf(2, 'maxDrawdown')).toHaveAttribute('title', get(t)('risk.errors.insufficient_history'));
        expect(cellOf(2, 'maxDrawdown')?.textContent).toBe('—');
        expect(cellOf(3, 'maxDrawdown')).toHaveAttribute('data-state', 'pending');
    });
});

describe('AssetTable — the row menu says why Sync is off (77 SEL-M)', () => {
    async function openRowMenu(id: number): Promise<HTMLElement> {
        const kebab = screen.getByTestId(`row-actions-${id}`);
        // jsdom has no layout: a menu anchored on a ⋮ of no size closes at once
        vi.spyOn(kebab, 'getBoundingClientRect').mockReturnValue(new DOMRect(10, 10, 24, 24));
        await fireEvent.click(kebab);
        return screen.findByTestId('context-menu');
    }

    it('without a provider Sync is not offered; an inactive Asset with one shows it off, with its reason; an active one runs it', async () => {
        render(AssetTable, {
            data: [
                {...row(31, 0, 'own'), provider_code: null},
                {...row(32, 0, 'own', false), provider_code: 'yfinance'},
                {...row(33, 0, 'own'), provider_code: 'yfinance'},
            ],
        });
        await waitFor(() => expect(document.querySelectorAll('tbody tr[data-row-id]')).toHaveLength(3));

        let menu = await openRowMenu(31);
        expect(within(menu).queryByTestId('asset-table-sync-action'), 'no provider: nothing to sync').toBeNull();
        await fireEvent.keyDown(window, {key: 'Escape'});
        await waitFor(() => expect(screen.queryByTestId('context-menu')).toBeNull());

        menu = await openRowMenu(32);
        const sync = within(menu).getByTestId('asset-table-sync-action');
        expect(sync).toHaveAttribute('aria-disabled', 'true');
        expect(sync).toHaveAttribute('data-disabled-reason', 'inactive');
        await fireEvent.keyDown(window, {key: 'Escape'});
        await waitFor(() => expect(screen.queryByTestId('context-menu')).toBeNull());

        menu = await openRowMenu(33);
        expect(within(menu).getByTestId('asset-table-sync-action')).not.toHaveAttribute('aria-disabled');
    });
});

/**
 * FS-B9, option B (the developer, 21/12/2026): the asset table shows the Δ over the range on screen as the FX table does —
 * «Δ Abs» and «Δ %», headed from the catalogues — and its Δ columns read the way the FX table's do: a missing value sorts
 * last, never as a zero, and a column is 100 px wide, 92 at least (the French «+423,30 %»).
 *
 * The Δ over the range is the backend's (`range_change`, X-R59), the one the cards show (`period.rangeDeltaOf`): the row
 * carries it as `rangeDelta`, the table only writes it. Δ Abs is written as the Last Price column writes a quote — compact,
 * in the row's currency, public — with its sign; Δ % as the period columns, `formatPercent`.
 *
 * Reading: the cell DataTable stamps with the column's id in the row of the id this test gave it; a header by its
 * `dt-header-<id>` testid; the order of the rows by their `data-row-id`, after a click on the `dt-sort-<id>` title. The
 * headers in Italian, whose «Δ Ass» is not the literal «Δ Abs»: the expected text is read from the Italian catalogue.
 */
describe('AssetTable — the Δ over the range, and Δ columns as the FX table has them (FS-B9, option B)', () => {
    const IT_DELTA_ABS = 'Δ Ass';

    /** The value behind a dotted key of a catalogue, if any. */
    const leafOf = (catalogue: unknown, key: string): unknown => key.split('.').reduce<unknown>((node, part) => (node !== null && typeof node === 'object' ? (node as Record<string, unknown>)[part] : undefined), catalogue);

    /** The text of the `column` cell in the row `id`, whitespace runs collapsed. */
    const cellText = (id: number, column: string): string => {
        const cell = rowEl(id).querySelector<HTMLElement>(`td[data-column-id="${column}"]`);
        if (!cell) throw new Error(`row ${id} has no ${column} cell`);
        return (cell.textContent ?? '').replace(/\s+/g, ' ').trim();
    };

    /** The row ids of the table, in the order shown. */
    const shownOrder = (): number[] => Array.from(document.querySelectorAll('tbody tr[data-row-id]'), (tr) => Number(tr.getAttribute('data-row-id')));

    async function mountRows(rows: AssetRow[], visiblePeriods: ReadonlyArray<{key: string; days: number}> = []): Promise<void> {
        render(AssetTable, {data: rows, visiblePeriods, storageKey: `fs-b9-${rows.map((r) => r.id).join('-')}`});
        await waitFor(() => {
            for (const {id} of rows) expect(document.querySelector(`tbody tr[data-row-id="${id}"]`), `barrier: row ${id} is rendered`).not.toBeNull();
        });
    }

    beforeEach(() => {
        expect(uiLocale(), 'control: an English UI on jsdom’s en-US browser is written en-US').toBe('en-US');
    });

    it('a rise of 1.5 EUR and 2.5 % reads +1.50 … EUR and +2.50%; a fall of 0.0000012 keeps its digits; no Δ reads —', async () => {
        await mountRows([
            {...row(61, 0, 'analysis'), rangeDelta: {abs: 1.5, pct: 2.5}},
            {...row(62, 0, 'analysis'), rangeDelta: {abs: -0.0000012, pct: -0.4}},
            {...row(63, 0, 'analysis'), rangeDelta: null},
        ]);

        expect.soft(cellText(61, 'deltaAbs')).toMatch(/^\+1\.50 .*EUR$/);
        expect.soft(cellText(61, 'deltaPct')).toBe('+2.50%');
        expect.soft(cellText(62, 'deltaAbs')).toMatch(/^-0\.0000012 .*EUR$/);
        expect.soft(cellText(62, 'deltaPct')).toBe('-0.40%');
        expect.soft(cellText(63, 'deltaAbs')).toBe('—');
        expect.soft(cellText(63, 'deltaPct')).toBe('—');
    });

    it('privacy keeps Δ Abs clear: mounted with privacy on, then off in place — a market move, public like its quote', async () => {
        onTestFinished(() => setPrivacyEnabled(false));
        setPrivacyEnabled(true);
        expect(isPrivacyEnabled(), 'control: the flag moved').toBe(true);
        expect(formatCurrencyAmountHtml(1234.5, 'EUR'), 'control: a personal amount is masked now').toContain(PRIVACY_PLACEHOLDER);
        await mountRows([{...row(65, 0, 'analysis'), rangeDelta: {abs: 1234.5, pct: 2.5}}]);
        expect(cellText(65, 'deltaAbs'), 'mounted with privacy on').toMatch(/^\+1,234\.50 .*EUR$/);

        setPrivacyEnabled(false);
        await waitFor(() => expect(cellText(65, 'deltaAbs'), 'privacy off').toMatch(/^\+1,234\.50 .*EUR$/));
    });

    it('the Δ Abs and Δ % columns are headed from the catalogues: «Δ Ass» and «Δ %» in Italian', async () => {
        expect(leafOf(itCatalogue, 'measure.table.deltaAbs'), 'premise: the Italian catalogue heads the absolute Δ «Δ Ass»').toBe(IT_DELTA_ABS);
        await setupI18n('it');
        onTestFinished(async () => {
            await setupI18n('en');
        });
        render(AssetTable, {data: [{...row(64, 0, 'analysis'), rangeDelta: {abs: 1, pct: 1}}], storageKey: 'fs-b9-headers'});
        await waitFor(() => expect(document.querySelector('tbody tr[data-row-id="64"]')).not.toBeNull());

        expect.soft(screen.getByTestId('dt-header-deltaAbs').textContent?.trim()).toBe(IT_DELTA_ABS);
        expect.soft(screen.getByTestId('dt-header-deltaPct').textContent?.trim()).toBe(leafOf(itCatalogue, 'measure.table.deltaPct'));
    });

    it('a missing Δ sorts last both ways, never as a zero between gains and losses: Δ 1D, Δ % and a period column', async () => {
        await mountRows(
            [
                {...row(71, 0, 'analysis'), deltas: {'1D': 5, '3M': 5}, rangeDelta: {abs: 5, pct: 5}},
                {...row(72, 0, 'analysis'), deltas: {'1D': null, '3M': null}, rangeDelta: null},
                {...row(73, 0, 'analysis'), deltas: {'1D': -3, '3M': -3}, rangeDelta: {abs: -3, pct: -3}},
            ],
            [{key: '3M', days: 91}],
        );
        for (const column of ['delta_1D', 'deltaPct', 'delta_3M']) {
            await fireEvent.click(screen.getByTestId(`dt-sort-${column}`));
            const first = shownOrder();
            await fireEvent.click(screen.getByTestId(`dt-sort-${column}`));
            const second = shownOrder();
            expect.soft(screen.getByTestId(`dt-header-${column}`).getAttribute('data-sort'), `barrier: ${column} was sorted descending`).toBe('desc');
            expect.soft({first, second}, column).toEqual({first: [73, 71, 72], second: [71, 73, 72]});
        }
    });

    it('every Δ % column is 100 px wide, 92 at least; Δ Abs as wide as Last Price, 170 and 160', async () => {
        await mountRows([{...row(81, 0, 'analysis'), deltas: {'1D': 1, '3M': 1}, rangeDelta: {abs: 1, pct: 1}}], [{key: '3M', days: 91}]);
        const widthOf = (column: string) => {
            const style = screen.getByTestId(`dt-header-${column}`).getAttribute('style') ?? '';
            return {width: /(?:^|;\s*)width:\s*(\d+)px/.exec(style)?.[1], min: /min-width:\s*(\d+)px/.exec(style)?.[1]};
        };
        expect({
            delta_1D: widthOf('delta_1D'),
            deltaPct: widthOf('deltaPct'),
            delta_3M: widthOf('delta_3M'),
            deltaAbs: widthOf('deltaAbs'),
            lastPrice: widthOf('lastPrice'),
        }).toEqual({
            delta_1D: {width: '100', min: '92'},
            deltaPct: {width: '100', min: '92'},
            delta_3M: {width: '100', min: '92'},
            deltaAbs: {width: '170', min: '160'},
            lastPrice: {width: '170', min: '160'},
        });
    });
});
