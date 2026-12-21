// @vitest-environment jsdom
/**
 * LotCustodyModal — the lot's opening value is the backend's `original_cost` (workstream Y, lot Y12a, U8).
 *
 * The contract. The modal's summary shows the lot's opening value (`brokers.lots.openingValue`). By U8 (plan
 * rule 10) the frontend shows the backend's figure, and the backend sends it: `LotSummarySchema.original_cost`, the
 * original lot cost in the response's target currency, null when the rate at the opening date is missing. The lots
 * table, the WAC chart and the Gantt read that field. Until Y12a the modal rebuilt the figure in the browser instead, as
 * `original_quantity × opening_unit_price` (`lotOpeningValue`, through `multiplyOrNull`).
 *
 * Agreed with J, owner of the lot numbers, on 16/10: the engine keeps `original_quantity × opening_unit_price =
 * original_cost`, so reading the field changes no figure (it only drops the rounding of a float product), and the
 * null cases are the same (a missing rate). J's edge cases: a lot opened by an adjustment without cost is worth 0, not
 * «—» (the third test); a short lot is worth the notional sold.
 *
 * On `b037b86fe`, with the cell's test id added, the first two tests are red on their subject assertion: the cell
 * shows the product, 100, where the backend said 150 and where it said null. The third is a control, green before and
 * after the cure: a cost of zero is a value, not a missing one.
 *
 * The harness. The modal runs as in the app, with real i18n, the real ModalBase, the real formatter and no module
 * mocked. Its lot is parsed by the generated client's own schema (`schemas.LotSummarySchema`), so the component
 * receives what the client lets through: every required field present, the schema's defaults filled in. The builder
 * checks that the three amounts survive the parse. The lot is fully closed, so it holds no custody slice and no
 * BrokerBadge (with its broker icon) is mounted. The asset store is only looked up, and it is empty, so the title
 * names the asset `#id`. Neither makes a request.
 *
 * Expectations. The cell is read by its test id, `lot-custody-modal-opening-value`, inside the modal's own. A modal is a
 * detail (DF-8h-5): an amount is expected through `formatExactCurrencyAmountPlain(text, currency)`, every digit of the
 * backend's decimal text, in this runtime: the locale and the currency suffix are whatever the modal gets, never a frozen
 * string. The missing value is `formatPrice`'s own `—`, a literal: a placeholder has no locale. Nothing here reads
 * translated text.
 *
 * DF-8 (the next block): every number of the modal is a detail and loses no digit. That block mounts lots with a
 * history, because its subject is shown there; the opening value above does not depend on it.
 *
 * J-48 (the last block): a TRANSFER leg crossing the analysis scope reads as a transfer in the History. Its subject is a
 * label, so it compares the row with the catalogue's own labels, read through the i18n the harness boots; its notes are
 * beside it.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {get} from 'svelte/store';
import type {z} from 'zod';
import {cleanup, render, screen, setupI18n, within} from '$test/component';
import {schemas} from '$lib/api';
import {_} from '$lib/i18n';
import {uiLocale} from '$lib/stores/app/uiLocale';
import type {BrokerLike} from '$lib/utils/broker/brokerColors';
import {formatCurrencyAmountPlain, formatExactCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import LotCustodyModal from './LotCustodyModal.svelte';

type LotSummary = z.infer<typeof schemas.LotSummarySchema>;
type LotTimelineEvent = z.infer<typeof schemas.LotTimelineEventSchema>;

/** The three amounts under test, as the API serialises them: Decimal strings, null where the backend has no value. */
interface OpeningAmounts {
    original_quantity: string;
    opening_unit_price: string;
    original_cost: string | null;
}

/** The response's target currency: the modal's `currency` prop, in which `formatPrice` writes every amount. */
const CURRENCY = 'EUR';

/** The opening-value cell: the `<dd>` under `brokers.lots.openingValue`. */
const OPENING_VALUE = 'lot-custody-modal-opening-value';

/** What the modal's `formatPrice` renders for a missing amount (`parsed == null ? '—' : …`). */
const MISSING = '—';

const LOT_ID = 7_412;

/**
 * A fully closed LONG lot as `POST /portfolio/lots/analysis` serialises it, parsed by the generated client's schema
 * as the app receives it. Every required field of `LotSummarySchema` is here. `states` and `current_custody` are what
 * the backend sends for a closed lot (it always sends both). The optional fields left out are filled by the schema's
 * own defaults where it has one (`asset_income`, `allocated_fees`, `allocated_taxes`: '0'; `net_metrics_status`:
 * AVAILABLE), as for a real response.
 */
function closedLot(amounts: OpeningAmounts): LotSummary {
    const lot = schemas.LotSummarySchema.parse({
        lot_id: LOT_ID,
        opening_transaction_id: LOT_ID, // equals lot_id, as the schema states
        asset_id: 9_031,
        direction: 'LONG',
        opening_broker_id: 61,
        opening_date: '2025-02-03',
        closing_date: '2025-09-15',
        open_quantity: '0',
        realized_quantity: amounts.original_quantity,
        states: ['LONG', 'CLOSED'],
        current_custody: [],
        ...amounts,
    });
    // Control: the client lets the three amounts through unchanged. A generated schema without `original_cost` would
    // strip it here, and the red would belong to the client, not to the modal.
    expect({original_quantity: lot.original_quantity, opening_unit_price: lot.opening_unit_price, original_cost: lot.original_cost}, 'control: the generated client keeps the amounts as sent').toEqual(amounts);
    return lot;
}

/** Open the modal on `lot`, with no history and no broker list, and return its opening-value cell. */
function openingValueCellFor(lot: LotSummary): HTMLElement {
    render(LotCustodyModal, {open: true, lot, history: [], brokers: [], currency: CURRENCY, onClose: vi.fn()});
    return within(screen.getByTestId('lot-custody-modal')).getByTestId(OPENING_VALUE);
}

/** An amount as the modal's `formatPrice` writes it: a detail, every digit of its decimal text (DF-8h-5), personal. */
function money(amount: string): string {
    return formatExactCurrencyAmountPlain(amount, CURRENCY);
}

/** The text the cell shows. */
function shown(cell: HTMLElement): string {
    return (cell.textContent ?? '').trim();
}

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => {
    cleanup();
});

/**
 * The amounts are inconsistent on purpose. The engine's own numbers agree (quantity × price = cost), and with them the
 * product and the field print the same text, so a test could not tell which one the modal reads. Here 10 × 10 = 100
 * while the backend says 150, or null: the cell can match one source only.
 *
 * The history is left empty on purpose too. The opening value does not depend on it, and J's CP-7a (backend, entering
 * soon) changes the values the modal's history shows, its closure rows. Pinning those here would turn that change red
 * for a reason that is not this one. Nothing in this block reads the history section (the C-97c-2 block, at the end of
 * the file, does: its subject is shown there).
 */
describe('LotCustodyModal — the opening value is the backend’s original_cost (Y12a, U8)', () => {
    // Red on b037b86fe: the cell shows the product, 10 × 10 = 100.
    it('shows original_cost (150), not original_quantity × opening_unit_price (10 × 10 = 100)', () => {
        const lot = closedLot({original_quantity: '10', opening_unit_price: '10', original_cost: '150'});
        // Controls: the expected text carries the digits put in and differs from the product's. A formatter that masked
        // both (privacy on) would otherwise leave this test unable to tell the two sources apart.
        expect(money('150').replace(/\D/g, ''), 'control: the expected text carries the digits of 150').toBe('15000');
        expect(money('150'), 'control: the cost and the product print differently').not.toBe(money('100'));

        const cell = openingValueCellFor(lot);

        expect(shown(cell), 'the opening value is original_cost, formatted as the modal formats money, not the product of quantity and price').toBe(money('150'));
    });

    // Red on b037b86fe: quantity and price are both there, so the product is a number, 100.
    it('shows the missing-value placeholder when original_cost is null, quantity and price present', () => {
        const cell = openingValueCellFor(closedLot({original_quantity: '10', opening_unit_price: '10', original_cost: null}));

        expect(shown(cell), 'no cost from the backend (no rate at the opening date): «—», not a product rebuilt in the browser').toBe(MISSING);
    });

    // Green before and after the cure: J's edge case, a lot opened by an adjustment without cost.
    it('control (J’s edge case): a lot opened without cost, original_cost 0, is worth zero, not the placeholder', () => {
        const cell = openingValueCellFor(closedLot({original_quantity: '10', opening_unit_price: '0', original_cost: '0'}));

        expect(money('0'), 'control: zero prints as an amount, not as the placeholder').not.toBe(MISSING);
        expect(shown(cell), 'a cost of zero is a value: zero formatted as money').toBe(money('0'));
    });

    it('shows original_cost with every digit it has: a modal is a detail (DF-8h-5)', () => {
        const cell = openingValueCellFor(closedLot({original_quantity: '10', opening_unit_price: '15.0123456789', original_cost: '150.123456789'}));
        expect(money('150.123456789'), 'control: the exact form tells the 2-decimal one apart').not.toBe(formatCurrencyAmountPlain(150.123456789, CURRENCY));

        expect(shown(cell), 'every digit of the backend’s figure (it was 150.12)').toBe(money('150.123456789'));
    });
});

// ---------------------------------------------------------------------------
// DF-8 — a modal is a detail: every number with every digit it has
// ---------------------------------------------------------------------------

/**
 * DF-8 (the developer, 15/12/2026), DF-8h-3/4/5 applied to the custody modal: a modal is a detail, so every number shows
 * every digit it has — no ten-decimal cap on a quantity, no 4-significant-digit cap on a price, no 2-decimal cap on an
 * amount, no eighth-decimal cap on a split ratio, and never an exponent. A decimal string from the API is shown whole,
 * past what a double holds. Quantities stay masked under privacy (D5′), prices per unit public, amounts personal.
 *
 * Cells: every quantity cell the modal marks with a test id — the custody summary row, the custody fragment row, and the
 * history's opening (BUY, signed) and departure (TRANSFER_DEPART) rows; the history's opening (BUY) and closing (SELL)
 * details for the prices per unit and the proceeds; a SPLIT row for the ratio. Guards: a quantity of 2.5 and a price of
 * 123.45 read as before — the control that each cell is read where its figure is.
 *
 * Fixtures, each parsed by the generated client's schemas, as the app receives it. An open lot in transit: bought at
 * Broker Alfa at 1 EUR a unit (so its cost is its quantity), then sent off; its one custody slice is IN_TRANSIT, so no
 * BrokerBadge is mounted (its icon would ask the API for the broker). A closed lot: 10 units bought and sold at one
 * price, the sale carrying it as `close_unit_price` and `unit_price` alike, with the proceeds of 10 units at that price.
 * The history rows come by date, so the opening is row 0.
 *
 * Reading. A cell by its test id inside the modal's own; a figure is matched as a whole number token in the cell's text —
 * no digit, decimal mark or separator glued to either side — never as the full currency string, which stays the shared
 * formatter's business. English UI: jsdom's browser is en-US, checked before each case, so the expected digits are typed.
 */
describe('LotCustodyModal — every number is a detail: every digit (DF-8h-3/4/5)', () => {
    const BROKER = {id: 61, name: 'Broker Alfa'} satisfies BrokerLike;
    /** The transfer that sends the open lot off; the backend keys its departure row by the pair id. */
    const TRANSFER_ID = 7_520;
    /** The sale that closes the closed lot. */
    const SALE_ID = 7_530;

    /** A price per unit, and the value of 10 units at it, as decimal strings: the closed lot's figures. */
    interface PriceCase {
        price: string;
        tenUnits: string;
    }

    const TINY_PRICE: PriceCase = {price: '0.000003457312', tenUnits: '0.00003457312'};
    const PLAIN_PRICE: PriceCase = {price: '123.45', tenUnits: '1234.5'};

    /** A quantity of eighteen decimals: more digits than a double holds, so only a string keeps it whole. */
    const LONG_QUANTITY = '0.123456789012345678';

    /** A number written in exponent notation, as `String()` writes one under 1e-6: `1e-7`. */
    const EXPONENT = /\d[eE][-+]?\d/;

    /** `digits` as a whole number in a text: no digit, decimal mark or group separator glued to either side. */
    function numberToken(digits: string): RegExp {
        return new RegExp(`(?<![\\d.,])${digits.replace(/\./g, '\\.')}(?![.,]?\\d)`);
    }

    /** A timeline event of the lot, as the generated client parses it. */
    function timelineEvent(event: Record<string, unknown>): LotTimelineEvent {
        return schemas.LotTimelineEventSchema.parse({lot_id: LOT_ID, ...event});
    }

    /** The text of the modal's element `testId`, whitespace runs collapsed. */
    function textOf(testId: string): string {
        return (within(screen.getByTestId('lot-custody-modal')).getByTestId(testId).textContent ?? '').replace(/\s+/g, ' ').trim();
    }

    /** Mount the modal on an open LONG lot of `quantity`, bought at Broker Alfa at 1 EUR a unit and now in transit. */
    function mountLotInTransit(quantity: string): void {
        const lot = schemas.LotSummarySchema.parse({
            lot_id: LOT_ID,
            opening_transaction_id: LOT_ID,
            asset_id: 9_031,
            direction: 'LONG',
            opening_broker_id: BROKER.id,
            opening_date: '2025-02-03',
            opening_unit_price: '1',
            original_quantity: quantity,
            original_cost: quantity, // 1 EUR a unit
            open_quantity: quantity,
            realized_quantity: '0',
            states: ['LONG', 'OPEN', 'IN_TRANSIT'],
            current_custody: [{custody_type: 'IN_TRANSIT', broker_id: null, quantity}],
        });
        const history = [
            timelineEvent({date: '2025-02-03', kind: 'BUY', transaction_id: LOT_ID, broker_id: BROKER.id, quantity, unit_price: '1', opening_value: quantity}),
            timelineEvent({
                date: '2025-03-10',
                kind: 'TRANSFER_DEPART',
                transaction_id: TRANSFER_ID,
                related_transaction_id: TRANSFER_ID,
                broker_id: null,
                source_broker_id: BROKER.id,
                destination_broker_id: 62,
                fragment_id: `lot:${LOT_ID}/transfer:${TRANSFER_ID}/transit`,
                quantity,
                unit_price: '1',
            }),
        ];
        // Control: the client keeps the quantity as sent — the lot's, its custody slice's and both events'.
        expect([lot.original_quantity, lot.open_quantity, lot.current_custody?.[0]?.quantity, ...history.map((event) => event.quantity)], 'control: the generated client keeps the quantity as sent').toEqual(new Array<string>(5).fill(quantity));
        render(LotCustodyModal, {open: true, lot, history, brokers: [BROKER], currency: CURRENCY, onClose: vi.fn()});
    }

    /** What each quantity cell of the modal shows, by its test id. */
    function quantityCells(): Record<string, string> {
        return {
            'custody summary': textOf('lot-custody-modal-custody-summary-row-0'),
            'custody fragment': textOf('lot-custody-modal-custody-row-0'),
            'history, opening': textOf('lot-custody-modal-history-row-0'),
            'history, departure': textOf('lot-custody-modal-history-row-1'),
        };
    }

    /** Mount the modal on a closed LONG lot: 10 units bought at Broker Alfa at `price`, sold at the same price. */
    function mountLotClosedAt({price, tenUnits}: PriceCase): void {
        const lot = schemas.LotSummarySchema.parse({
            lot_id: LOT_ID,
            opening_transaction_id: LOT_ID,
            asset_id: 9_031,
            direction: 'LONG',
            opening_broker_id: BROKER.id,
            opening_date: '2025-02-03',
            closing_date: '2025-09-15',
            opening_unit_price: price,
            original_quantity: '10',
            original_cost: tenUnits,
            open_quantity: '0',
            realized_quantity: '10',
            realized_pnl: '0',
            cumulative_proceeds: tenUnits,
            states: ['LONG', 'CLOSED'],
            current_custody: [],
        });
        const history = [
            timelineEvent({date: '2025-02-03', kind: 'BUY', transaction_id: LOT_ID, broker_id: BROKER.id, quantity: '10', unit_price: price, opening_value: tenUnits}),
            timelineEvent({date: '2025-09-15', kind: 'SELL', transaction_id: SALE_ID, broker_id: BROKER.id, quantity: '10', unit_price: price, open_unit_price: price, close_unit_price: price, proceeds: tenUnits, realized_pnl: '0'}),
        ];
        // Control: the client keeps the price as sent, in each field the modal reads it from.
        expect([history[0].unit_price, history[1].close_unit_price, history[1].unit_price], 'control: the generated client keeps the price as sent').toEqual([price, price, price]);
        render(LotCustodyModal, {open: true, lot, history, brokers: [BROKER], currency: CURRENCY, onClose: vi.fn()});
    }

    /** The details of the history's opening (BUY) and closing (SELL) rows, by their test ids. */
    function priceDetails(): {opening: string; closing: string} {
        return {opening: textOf('lot-custody-modal-history-details-0'), closing: textOf('lot-custody-modal-history-details-1')};
    }

    /** Mount the modal on an open lot of 20 units bought at Broker Alfa, then split by `ratio`. */
    function mountLotSplitBy(ratio: string): void {
        const lot = schemas.LotSummarySchema.parse({
            lot_id: LOT_ID,
            opening_transaction_id: LOT_ID,
            asset_id: 9_031,
            direction: 'LONG',
            opening_broker_id: BROKER.id,
            opening_date: '2025-02-03',
            opening_unit_price: '10',
            original_quantity: '20',
            original_cost: '200',
            open_quantity: '20',
            realized_quantity: '0',
            states: ['LONG', 'OPEN'],
            current_custody: [],
        });
        const history = [timelineEvent({date: '2025-02-03', kind: 'BUY', transaction_id: LOT_ID, broker_id: BROKER.id, quantity: '20', unit_price: '10', opening_value: '200'}), timelineEvent({date: '2025-06-02', kind: 'SPLIT', transaction_id: 7_560, broker_id: BROKER.id, quantity: '20', ratio})];
        expect(history[1].ratio, 'control: the generated client keeps the ratio as sent').toBe(ratio);
        render(LotCustodyModal, {open: true, lot, history, brokers: [BROKER], currency: CURRENCY, onClose: vi.fn()});
    }

    beforeEach(() => {
        // The expected digits are typed: the premise that the modal writes en-US, checked.
        expect(uiLocale(), 'control: an English UI on jsdom’s en-US browser is written en-US').toBe('en-US');
    });

    it('a quantity of eighteen decimals, as the API sends it, reads whole in every cell that shows the string', () => {
        expect(String(Number(LONG_QUANTITY)), 'control: a double would lose its last digits').not.toBe(LONG_QUANTITY);
        mountLotInTransit(LONG_QUANTITY);
        const {'custody summary': summary, ...stringCells} = quantityCells();

        for (const [cell, shown] of Object.entries(stringCells)) {
            expect.soft(shown, `${cell}: every digit (it was cut at the tenth: 0.1234567890)`).toMatch(numberToken(LONG_QUANTITY));
        }
        // The summary adds the slices of one custody in the browser (`groupCustodySlices`), so its quantity is a double:
        // every digit that double holds (15 significant), never the old cut at the tenth decimal.
        expect(summary, 'custody summary: the sum’s 15 significant digits').toMatch(numberToken('0.123456789012346'));
    });

    it('a quantity of 0.12345678912 reads whole in every quantity cell, the summary’s sum included', () => {
        mountLotInTransit('0.12345678912');

        for (const [cell, shown] of Object.entries(quantityCells())) {
            expect.soft(shown, `${cell}: every digit (it was cut at the tenth: 0.1234567891)`).toMatch(numberToken('0.12345678912'));
        }
    });

    it('a quantity of 0.0000001, a lot of 10 satoshis, reads 0.0000001 in every quantity cell, never in exponent notation', () => {
        mountLotInTransit('0.0000001');

        for (const [cell, shown] of Object.entries(quantityCells())) {
            expect.soft(shown, `${cell}: its seventh decimal`).toMatch(numberToken('0.0000001'));
            expect.soft(shown, `${cell}: no exponent notation`).not.toMatch(EXPONENT);
        }
    });

    it('guard: a quantity of 2.5 still reads 2.5 in every quantity cell — the control that each cell is read where its quantity is', () => {
        mountLotInTransit('2.5');

        for (const [cell, shown] of Object.entries(quantityCells())) {
            expect.soft(shown, cell).toMatch(numberToken('2.5'));
        }
    });

    it('a price per unit of 0.000003457312 EUR reads every digit, opening and closing, where 4 significant digits were kept', () => {
        mountLotClosedAt(TINY_PRICE);
        const {opening, closing} = priceDetails();

        expect.soft(opening, 'the opening price (it was 0.000003457)').toMatch(numberToken(TINY_PRICE.price));
        expect.soft(closing, 'the closing price (it was 0.000003457)').toMatch(numberToken(TINY_PRICE.price));
    });

    it('proceeds of 0.00003457312 EUR read every digit in the closing details, where 2 decimals were kept', () => {
        mountLotClosedAt(TINY_PRICE);

        expect(priceDetails().closing, 'the proceeds (it was +0.00)').toMatch(numberToken(TINY_PRICE.tenUnits));
    });

    it('guard: a price per unit of 123.45 EUR still shows 123.45, opening and closing', () => {
        mountLotClosedAt(PLAIN_PRICE);
        const {opening, closing} = priceDetails();

        expect.soft(opening, 'the opening price').toMatch(numberToken('123.45'));
        expect.soft(closing, 'the closing price').toMatch(numberToken('123.45'));
    });

    it('a split ratio of 0.123456789012 reads ×0.123456789012 in the split row and its details, not cut at the eighth decimal', () => {
        mountLotSplitBy('0.123456789012');

        expect(textOf('lot-custody-modal-history-row-1'), 'the split row (it was ×0.12345678)').toMatch(/×0\.123456789012(?![.,]?\d)/);
        expect(textOf('lot-custody-modal-history-details-1'), 'the split details').toMatch(/×0\.123456789012(?![.,]?\d)/);
    });

    it('guard: a whole split ratio, 2, reads ×2', () => {
        mountLotSplitBy('2');

        expect(textOf('lot-custody-modal-history-details-1')).toMatch(/×2(?![.,]?\d)/);
    });
});

// ---------------------------------------------------------------------------
// J-48 — a TRANSFER leg crossing the analysis scope reads as a transfer in the History
// ---------------------------------------------------------------------------

/**
 * The contract. The backend reads a TRANSFER leg whose partner sits at a broker outside the lots' scope as an adjustment
 * (J-10, `financial_math/lots/scope_boundary.py`): the receiving leg as an ADJUSTMENT_IN that opens a lot at its own cost
 * basis, the sending leg as an ADJUSTMENT_OUT that hands the lot's units over at the market value of its day. The figures
 * are right, but the History labelled such a row by its kind, as an adjustment. J-48 sends the row's `scope_boundary`
 * ('IN' | 'OUT'; null on every other row), and the History labels a boundary row by lotChartShared's `eventLabelKind`:
 * `brokers.lots.modal.event.TRANSFER_IN` / `…TRANSFER_OUT`. Labels only: the row's details and its quantity keep
 * reading `kind`.
 *
 * Fixtures, parsed by the generated client's schemas as the app receives them; the parse is checked to keep
 * `scope_boundary` as sent, so a red cannot belong to the client. Each lot is closed — no custody slice, so no BrokerBadge
 * — with two rows carrying the fields the backend fills for them (`_build_opening_and_split_rows`, `_build_closure_rows`):
 * 10 units at Broker Alfa, opened on 3 February at 20 EUR, closed on 15 September at 25 EUR.
 * - A lot that came into the scope by a transfer: the receiving leg opens it, read as an ADJUSTMENT_IN; a SELL closes it.
 * - A lot that left the scope by a transfer: a BUY opens it; the sending leg closes it, read as an ADJUSTMENT_OUT.
 * The rows come by date, so the opening is row 0 and the closure row 1. The controls mount the same lots, the row under
 * test without a boundary — null, as the backend sends a plain row, or absent — and read the adjustment label where the
 * reds read the transfer one: each row is read where its event is.
 *
 * Reading. The row by its test id inside the History's, inside the modal's; then its lines, the text each element of the
 * row holds of its own: its day, its description («label broker»), its kind label, its details, its quantity. The kind
 * label is the one line that is an event label alone. The expected labels are the catalogue's own, through the i18n the
 * harness boots — never a frozen string — after a barrier that the catalogue resolves each key and that neither label
 * holds the other, so a line can match one of them only.
 *
 * Red until J-48's cure: the two cases with a boundary. Before it, the History labels the row by its kind, in its kind
 * label and in its description. The cases named «control» hold before the cure and after it.
 */
describe('J-48 — a leg crossing the scope reads as a transfer in the History', () => {
    const BROKER = {id: 61, name: 'Broker Alfa'} satisfies BrokerLike;
    /** The row that closes either lot: a sale, or the sending leg of a transfer read at the scope's edge. */
    const CLOSING_ID = 7_540;

    /** A row's `scope_boundary`: IN or OUT across the scope's edge, null on a plain row, or absent. */
    interface BoundaryField {
        scope_boundary?: 'IN' | 'OUT' | null;
    }

    /** A plain row, as the backend sends one since J-48. */
    const PLAIN: BoundaryField = {scope_boundary: null};

    /** «No boundary» as a row may carry it: null, as the backend sends a plain row; absent, as a response from before J-48. */
    const NO_BOUNDARY: ReadonlyArray<{name: string; field: BoundaryField}> = [
        {name: 'null', field: {scope_boundary: null}},
        {name: 'absent', field: {}},
    ];

    /** A row of the lot's History, as the generated client parses it. */
    function historyRow(event: Record<string, unknown> & BoundaryField): LotTimelineEvent {
        const row = schemas.LotTimelineEventSchema.parse({lot_id: LOT_ID, ...event});
        // Control: a client that stripped the field would make the red its own, not the modal's.
        expect(row.scope_boundary ?? null, 'control: the generated client keeps scope_boundary as sent').toBe(event.scope_boundary ?? null);
        return row;
    }

    /** The row that opens the lot on 3 February, 10 units at Broker Alfa at 20 EUR: a BUY, or the receiving leg of a transfer read as an ADJUSTMENT_IN. */
    function openingRow(kind: 'BUY' | 'ADJUSTMENT_IN', boundary: BoundaryField): LotTimelineEvent {
        return historyRow({date: '2025-02-03', kind, transaction_id: LOT_ID, related_transaction_id: null, broker_id: BROKER.id, quantity: '10', unit_price: '20', opening_value: '200', ...boundary});
    }

    /** The row that closes the lot on 15 September, its 10 units at 25 EUR: a SELL, or the sending leg of a transfer read as an ADJUSTMENT_OUT. */
    function closingRow(kind: 'SELL' | 'ADJUSTMENT_OUT', boundary: BoundaryField): LotTimelineEvent {
        return historyRow({
            date: '2025-09-15',
            kind,
            transaction_id: CLOSING_ID,
            related_transaction_id: null,
            broker_id: BROKER.id,
            fragment_id: `lot:${LOT_ID}/origin:${BROKER.id}`,
            quantity: '10',
            unit_price: '25',
            open_unit_price: '20',
            close_unit_price: '25',
            proceeds: '250',
            realized_pnl: '50',
            ...boundary,
        });
    }

    /** A lot whose History holds a row that may cross the scope's edge. */
    interface Crossing {
        /** The row under test: its index in the History and its kind. */
        index: number;
        kind: 'ADJUSTMENT_IN' | 'ADJUSTMENT_OUT';
        /** The label kind J-48 gives the row across the boundary. */
        transfer: 'TRANSFER_IN' | 'TRANSFER_OUT';
        /** The lot's History, the row under test carrying `boundary`. */
        history: (boundary: BoundaryField) => LotTimelineEvent[];
    }

    /** A lot that came into the scope by a transfer: the receiving leg opens it (row 0); a SELL closes it. */
    const ENTERED: Crossing = {index: 0, kind: 'ADJUSTMENT_IN', transfer: 'TRANSFER_IN', history: (boundary) => [openingRow('ADJUSTMENT_IN', boundary), closingRow('SELL', PLAIN)]};
    /** A lot that left the scope by a transfer: a BUY opens it; the sending leg closes it (row 1). */
    const LEFT: Crossing = {index: 1, kind: 'ADJUSTMENT_OUT', transfer: 'TRANSFER_OUT', history: (boundary) => [openingRow('BUY', PLAIN), closingRow('ADJUSTMENT_OUT', boundary)]};

    /** Mount the modal on the closed LONG lot whose History is `rows`: 10 units at Broker Alfa, opened at 20 EUR, closed at 25. */
    function mountClosedLot(rows: LotTimelineEvent[]): void {
        const lot = schemas.LotSummarySchema.parse({
            lot_id: LOT_ID,
            opening_transaction_id: LOT_ID,
            asset_id: 9_031,
            direction: 'LONG',
            opening_broker_id: BROKER.id,
            opening_date: '2025-02-03',
            closing_date: '2025-09-15',
            opening_unit_price: '20',
            original_quantity: '10',
            original_cost: '200',
            open_quantity: '0',
            realized_quantity: '10',
            realized_pnl: '50',
            cumulative_proceeds: '250',
            states: ['LONG', 'CLOSED'],
            current_custody: [],
        });
        render(LotCustodyModal, {open: true, lot, history: rows, brokers: [BROKER], currency: CURRENCY, onClose: vi.fn()});
    }

    /** The lines `element` shows: the text each element of it holds of its own, whitespace runs collapsed, empty ones left out. */
    function linesOf(element: HTMLElement): string[] {
        return [element, ...Array.from(element.querySelectorAll('*'))]
            .map((node) =>
                Array.from(node.childNodes, (child) => (child.nodeType === Node.TEXT_NODE ? (child.textContent ?? '') : ''))
                    .join('')
                    .replace(/\s+/g, ' ')
                    .trim(),
            )
            .filter((line) => line !== '');
    }

    /** History row `index`, by its test id inside the History's, inside the modal's. */
    function historyRowElement(index: number): HTMLElement {
        const historySection = within(screen.getByTestId('lot-custody-modal')).getByTestId('lot-custody-modal-history');
        return within(historySection).getByTestId(`lot-custody-modal-history-row-${index}`);
    }

    /** The catalogue's text for `key`, through the i18n the harness boots, after the barrier that the key resolves. */
    function catalogueLabel(key: string): string {
        const label = get(_)(key);
        expect(label, `barrier: the catalogue resolves ${key}`).not.toBe(key);
        return label;
    }

    /** The two labels a row of `crossing` can take, the catalogue's own; neither may hold the other, as lines are searched for each. */
    function labelsOf(crossing: Crossing): {transfer: string; adjustment: string} {
        const transfer = catalogueLabel(`brokers.lots.modal.event.${crossing.transfer}`);
        const adjustment = catalogueLabel(`brokers.lots.modal.event.${crossing.kind}`);
        expect(transfer, `barrier: the ${crossing.transfer} label does not hold the ${crossing.kind} one`).not.toContain(adjustment);
        expect(adjustment, `barrier: the ${crossing.kind} label does not hold the ${crossing.transfer} one`).not.toContain(transfer);
        return {transfer, adjustment};
    }

    /** A History row labelled `expected`: its kind label reads `expected`, and no line names `other` — its description neither. */
    function expectLabelled(lines: string[], expected: string, other: string, why: string): void {
        expect(lines, `${why}: its kind label`).toContain(expected);
        expect(
            lines.filter((line) => line.includes(other)),
            `${why}: no line names «${other}», its description neither`,
        ).toEqual([]);
    }

    // RED until J-48's cure: before it, the History labels the row by its kind — the ADJUSTMENT_IN label, in its kind label
    // and in its description.
    it('a lot that came into the scope by a transfer: its ADJUSTMENT_IN opening row, scope_boundary IN, reads TRANSFER_IN, not ADJUSTMENT_IN', () => {
        const {transfer, adjustment} = labelsOf(ENTERED);

        mountClosedLot(ENTERED.history({scope_boundary: 'IN'}));

        expectLabelled(linesOf(historyRowElement(ENTERED.index)), transfer, adjustment, 'J-48: the leg entering the scope reads as a transfer');
    });

    // RED until J-48's cure: before it, the History labels the row by its kind — the ADJUSTMENT_OUT label, in its kind label
    // and in its description.
    it('a closed lot that left the scope by a transfer: its ADJUSTMENT_OUT closure row, scope_boundary OUT, reads TRANSFER_OUT, not ADJUSTMENT_OUT', () => {
        const {transfer, adjustment} = labelsOf(LEFT);

        mountClosedLot(LEFT.history({scope_boundary: 'OUT'}));

        expectLabelled(linesOf(historyRowElement(LEFT.index)), transfer, adjustment, 'J-48: the leg leaving the scope reads as a transfer');
    });

    // Control, green before and after the cure: the same row without a boundary is the adjustment it is.
    it.each(NO_BOUNDARY)('control: the same ADJUSTMENT_IN opening row, its boundary $name, reads ADJUSTMENT_IN', ({field}) => {
        const {transfer, adjustment} = labelsOf(ENTERED);

        mountClosedLot(ENTERED.history(field));

        expectLabelled(linesOf(historyRowElement(ENTERED.index)), adjustment, transfer, 'an adjustment of the scope keeps its label');
    });

    // Control, green before and after the cure: the same row without a boundary is the adjustment it is.
    it.each(NO_BOUNDARY)('control: the same ADJUSTMENT_OUT closure row, its boundary $name, reads ADJUSTMENT_OUT', ({field}) => {
        const {transfer, adjustment} = labelsOf(LEFT);

        mountClosedLot(LEFT.history(field));

        expectLabelled(linesOf(historyRowElement(LEFT.index)), adjustment, transfer, 'an adjustment of the scope keeps its label');
    });

    // Control, green before and after the cure: labels only. The details of the leg leaving the scope follow its kind, so
    // its value is still handed over (J-10); a cure that read the label kind there would draw no details at all.
    it('control: the ADJUSTMENT_OUT closure row, scope_boundary OUT, keeps the details of its kind — a closing price and a value handed over, not proceeds', () => {
        const closePrice = catalogueLabel('brokers.lots.modal.historyDetail.closePrice');
        const handedOver = catalogueLabel('brokers.lots.modal.historyDetail.handedOver');
        const proceeds = catalogueLabel('brokers.lots.modal.historyDetail.proceeds');
        expect(handedOver, 'barrier: the catalogue tells the value handed over from proceeds').not.toBe(proceeds);

        mountClosedLot(LEFT.history({scope_boundary: 'OUT'}));
        const details = linesOf(within(historyRowElement(LEFT.index)).getByTestId(`lot-custody-modal-history-details-${LEFT.index}`));

        expect(details, 'a closure shows its closing price').toContain(closePrice);
        expect(details, 'the units are handed over: the value of an ADJUSTMENT_OUT').toContain(handedOver);
        expect(details, 'nothing was sold: no proceeds').not.toContain(proceeds);
    });
});

/**
 * J-68 — a transfer that leaves and arrives on one day names its origin in the History.
 *
 * The backend writes the same two rows for it as for a move that takes days (a departure and an arrival, both naming the
 * source and the destination, the departure first): the History reads «A → in transit» and «in transit → B», on one date. Before
 * that the day's only row was the arrival, which could not say where the units came from. Guard, green before and after the
 * modal itself: the modal reads the ids the rows carry and keeps the order it is given for rows of one date and one transaction id.
 */
describe('J-68 — a same-day transfer names its origin in the History', () => {
    const ALFA = {id: 61, name: 'Broker Alfa'} satisfies BrokerLike;
    const BETA = {id: 62, name: 'Broker Beta'} satisfies BrokerLike;
    const PAIR_ID = 7_550;

    /** A row of the lot's History, as the generated client parses it. */
    function row(event: Record<string, unknown>): LotTimelineEvent {
        return schemas.LotTimelineEventSchema.parse({lot_id: LOT_ID, ...event});
    }

    it('the departure row names the source and the arrival row the destination, the departure first', () => {
        const toFragment = `lot:${LOT_ID}/transfer:${PAIR_ID}/to:${BETA.id}`;
        const moved = {date: '2025-03-10', transaction_id: PAIR_ID, related_transaction_id: PAIR_ID, source_broker_id: ALFA.id, destination_broker_id: BETA.id, fragment_id: toFragment, quantity: '10', unit_price: '20'};
        const lot = schemas.LotSummarySchema.parse({
            lot_id: LOT_ID,
            opening_transaction_id: LOT_ID,
            asset_id: 9_031,
            direction: 'LONG',
            opening_broker_id: ALFA.id,
            opening_date: '2025-02-03',
            closing_date: '2025-09-15',
            opening_unit_price: '20',
            original_quantity: '10',
            original_cost: '200',
            open_quantity: '0',
            realized_quantity: '10',
            realized_pnl: '50',
            cumulative_proceeds: '250',
            states: ['LONG', 'CLOSED'],
            current_custody: [],
        });
        const history = [row({date: '2025-02-03', kind: 'BUY', transaction_id: LOT_ID, broker_id: ALFA.id, quantity: '10', unit_price: '20', opening_value: '200'}), row({...moved, kind: 'TRANSFER_DEPART', broker_id: null}), row({...moved, kind: 'TRANSFER_ARRIVE', broker_id: BETA.id})];
        render(LotCustodyModal, {open: true, lot, history, brokers: [ALFA, BETA], currency: CURRENCY, onClose: vi.fn()});

        const historySection = within(screen.getByTestId('lot-custody-modal')).getByTestId('lot-custody-modal-history');
        const text = (index: number) => (within(historySection).getByTestId(`lot-custody-modal-history-row-${index}`).textContent ?? '').replace(/\s+/g, ' ');
        expect(text(1), 'the departure names where the units left').toContain(ALFA.name);
        expect(text(1), 'the departure names no destination broker yet: they are in transit').not.toContain(BETA.name);
        expect(text(2), 'the arrival names where the units landed').toContain(BETA.name);
        expect(text(2), 'the arrival does not repeat the origin').not.toContain(ALFA.name);
    });
});

/** 85 BTN-9 R1: the «current custody» title explains itself; its testid stays on the explaining button. */
describe('LotCustodyModal — the current custody title explains (85 BTN-9)', () => {
    it('lot-custody-modal-absolute-quantity-info is a button named by the title, described by the tooltip', () => {
        render(LotCustodyModal, {open: true, lot: closedLot({original_quantity: '10', opening_unit_price: '10', original_cost: '100'}), history: [], brokers: [], currency: CURRENCY, onClose: vi.fn()});
        const title = screen.getByTestId('lot-custody-modal-absolute-quantity-info');
        expect(title.tagName).toBe('BUTTON');
        expect(title).toHaveAccessibleName(get(_)('brokers.lots.modal.currentCustody'));
        expect(title).toHaveAccessibleDescription(get(_)('brokers.lots.modal.absoluteQuantityTooltip'));
    });
});
