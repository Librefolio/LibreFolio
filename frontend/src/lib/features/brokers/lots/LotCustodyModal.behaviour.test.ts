// @vitest-environment jsdom
/**
 * LotCustodyModal: what the lot's window shows, apart from the digits of its numbers (`LotCustodyModal.test.ts`) and
 * the quote scale (`LotCustodyModal.quoteBase.test.ts`).
 *
 *   - which summary rows are there: a figure the backend does not send, or a zero that says nothing, has none;
 *   - the net breakdown, and what an unknown cost or unavailable net figures read;
 *   - where the lot is now: one total per broker, the single pieces below;
 *   - the history: its order (by day, then by transaction), the row picked, the transaction «Go to» opens, what each
 *     kind of event says;
 *   - privacy and another currency.
 *
 * The window runs as in the app, with real i18n, and its lot is parsed by the generated client's schema. Labels are
 * compared with the catalogue's own, read through the same i18n; amounts with the app's formatters.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {get} from 'svelte/store';
import {schemas} from '$lib/api';
import {_} from '$lib/i18n';
import {cleanup, fireEvent, render, screen, setupI18n} from '$test/component';
import {hasTint, mutedOnTint} from '$test/mutedOnTint';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {formatExactCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import LotCustodyModal from './LotCustodyModal.svelte';

const BROKERS = [
    {id: 61, name: 'Broker Alfa'},
    {id: 62, name: 'Broker Beta'},
];
const LOT_ID = 7_412;
const MISSING = '—';

const t = (key: string, values?: Record<string, string | number>): string => get(_)(key, values ? {values} : undefined);
const money = (amount: string, currency = 'EUR') => formatExactCurrencyAmountPlain(amount, currency);
const signed = (amount: string, currency = 'EUR') => formatExactCurrencyAmountPlain(amount, currency, {showSign: true});

const lot = (extra: Record<string, unknown> = {}) =>
    schemas.LotSummarySchema.parse({
        lot_id: LOT_ID,
        opening_transaction_id: LOT_ID,
        asset_id: 9_031,
        direction: 'LONG',
        opening_broker_id: 61,
        opening_date: '2025-02-03',
        opening_unit_price: '10',
        original_quantity: '10',
        original_cost: '100',
        open_quantity: '10',
        realized_quantity: '0',
        open_value: '130',
        states: ['LONG', 'OPEN'],
        current_custody: [{custody_type: 'BROKER', broker_id: 61, quantity: '10'}],
        ...extra,
    });

const event = (extra: Record<string, unknown>) => schemas.LotTimelineEventSchema.parse({lot_id: LOT_ID, broker_id: 61, quantity: '10', ...extra});
const BUY = event({date: '2025-02-03', kind: 'BUY', transaction_id: LOT_ID, unit_price: '10'});
const DEPART = event({date: '2025-03-10', kind: 'TRANSFER_DEPART', transaction_id: 7_520, broker_id: null, source_broker_id: 61, destination_broker_id: 62});
const ARRIVE = event({date: '2025-03-12', kind: 'TRANSFER_ARRIVE', transaction_id: 7_521, broker_id: null, source_broker_id: 61, destination_broker_id: 62});
const SELL = event({date: '2025-05-05', kind: 'SELL', transaction_id: 7_530, quantity: '4', unit_price: '12', close_unit_price: '12', proceeds: '48', realized_pnl: '8'});

interface Props {
    lot?: ReturnType<typeof lot> | null;
    history?: ReturnType<typeof event>[];
    currency?: string;
    open?: boolean;
    onGotoTransaction?: (id: number) => void;
}

function opened(props: Props = {}) {
    return render(LotCustodyModal, {props: {open: true, lot: lot(), history: [], brokers: BROKERS, currency: 'EUR', onClose: vi.fn(), ...props}});
}

const byId = (testId: string) => screen.queryByTestId(testId);
const text = (element: Element | null | undefined) => (element?.textContent ?? '').replace(/\s+/g, ' ').trim();
/** The value of the summary cell `field`; null when the summary has no such row. */
function summary(field: string): string | null {
    const cell = byId(`lot-custody-modal-${field}`);
    return cell ? text(cell) : null;
}
const historyRows = () => screen.queryAllByTestId(/^lot-custody-modal-history-row-\d+$/);
const selectedRows = () => historyRows().map((row) => row.getAttribute('aria-selected'));
const goTo = () => screen.getByTestId('lot-custody-modal-footer-goto-transaction');

beforeAll(async () => {
    await setupI18n();
});
afterEach(() => {
    setPrivacyEnabled(false);
    cleanup();
});

describe('the window', () => {
    it('is not there without a lot', () => {
        opened({lot: null});

        expect(byId('lot-custody-modal')).not.toBeInTheDocument();
    });
});

describe('the summary rows', () => {
    it('has the rows of a figure only when the backend sends it', () => {
        opened();

        expect(byId('lot-custody-modal-market-pnl')).not.toBeInTheDocument();
        expect(byId('lot-custody-modal-total-pnl')).not.toBeInTheDocument();
        expect(byId('lot-custody-modal-total-return')).not.toBeInTheDocument();
        expect(byId('lot-custody-modal-value-source')).not.toBeInTheDocument();
        // The two that every lot has, missing figure or not.
        expect(summary('realized-pnl')).toBe(MISSING);
        expect(summary('open-return')).toBe(MISSING);
    });

    it('writes them when it does, zero included', () => {
        opened({lot: lot({market_pnl: '0', total_pnl: '-12', total_return: '-0.12', pnl: '30'})});

        expect(text(byId('lot-custody-modal-market-pnl'))).toBe(signed('0'));
        expect(text(byId('lot-custody-modal-total-pnl'))).toBe(signed('-12'));
        expect(text(byId('lot-custody-modal-total-return'))).toMatch(/12/);
        expect(summary('realized-pnl')).toBe(signed('30'));
    });

    it('names the realized result after the matching method on screen', () => {
        render(LotCustodyModal, {props: {open: true, lot: lot({pnl: '30'}), history: [], brokers: BROKERS, currency: 'EUR', onClose: vi.fn(), matchingMethod: 'LIFO'}});

        expect(summary('realized-pnl')).toBe(signed('30'));
        expect(text(byId('lot-custody-modal-realized-pnl')?.previousElementSibling)).toBe(t('brokers.lots.fifoPnl', {method: 'LIFO'}));
    });

    it.each([
        ['the total value', {total_value: '150'}, '150'],
        ['else the open value', {total_value: null}, '130'],
    ])('reads the current value from %s', (_case, extra, amount) => {
        opened({lot: lot(extra)});

        expect(summary('current-value')).toBe(money(amount));
    });

    it('says when that value is the cost, not a market price', () => {
        opened({lot: lot({value_source: 'ESTIMATED_AT_COST'})});

        expect(byId('lot-custody-modal-value-source')).toBeInTheDocument();
    });

    it.each<[string, string | null, (() => string) | null]>([
        ['an income of zero', '0', null],
        ['an income', '5', () => signed('5')],
        ['an income that is not known', null, () => MISSING],
    ])('shows the income row for %s as it should', (_case, income, expected) => {
        opened({lot: lot({asset_income: income, cash_yield: '0.05'})});

        const row = byId('lot-custody-modal-asset-income');
        expect(row == null ? null : text(row)).toBe(expected == null ? null : expected());
        // The yield goes with the income: none without it.
        expect(byId('lot-custody-modal-cash-yield') != null).toBe(expected != null);
    });

    it('lists the lot’s states, and its direction', () => {
        opened({lot: lot({direction: 'SHORT', states: ['SHORT', 'CLOSED']})});

        expect([...screen.getByTestId('lot-custody-modal-states').children].map(text)).toEqual([t('brokers.lots.modal.state.short'), t('brokers.lots.modal.state.closed')]);
        expect(summary('direction')).toBe(t('brokers.lots.modal.direction.short'));
    });
});

describe('the net breakdown', () => {
    it('is not there for a lot without fees and taxes', () => {
        opened({lot: lot({allocated_fees: '0', allocated_taxes: '0'})});

        expect(byId('lot-custody-modal-net-breakdown')).not.toBeInTheDocument();
    });

    it('takes the fees and taxes from the gross, with the net result and return', () => {
        opened({lot: lot({allocated_fees: '2', allocated_taxes: '0', net_total_pnl: '28', net_total_return: '0.28'})});

        expect(text(byId('lot-custody-modal-allocated-fees'))).toBe(money('2'));
        expect(text(byId('lot-custody-modal-allocated-taxes'))).toBe(money('0'));
        expect(text(byId('lot-custody-modal-net-total-pnl'))).toBe(signed('28'));
        expect(text(byId('lot-custody-modal-net-total-return'))).toMatch(/28/);
    });

    it('is there with «—» when a cost is not known, never as if it were zero', () => {
        opened({lot: lot({allocated_fees: null, allocated_taxes: '0'})});

        expect(text(byId('lot-custody-modal-allocated-fees'))).toBe(MISSING);
        // No net return to write, and the net figures are available: no row for it.
        expect(byId('lot-custody-modal-net-total-return')).not.toBeInTheDocument();
    });

    it('writes «—» for the net figures the backend says are not available, whatever it sends', () => {
        opened({lot: lot({allocated_fees: '2', net_metrics_status: 'UNAVAILABLE', net_total_pnl: '28', net_total_return: '0.28'})});

        expect(text(byId('lot-custody-modal-net-total-pnl'))).toBe(MISSING);
        expect(text(byId('lot-custody-modal-net-total-return'))).toBe(MISSING);
    });
});

describe('where the lot is now', () => {
    const custody = [
        {custody_type: 'BROKER', broker_id: 61, quantity: '3'},
        {custody_type: 'IN_TRANSIT', broker_id: null, quantity: '2'},
        {custody_type: 'BROKER', broker_id: 61, quantity: '4'},
        {custody_type: 'BROKER', broker_id: 62, quantity: '1'},
    ];

    it('adds up each broker and what is in transit, then lists the single pieces', () => {
        opened({lot: lot({current_custody: custody})});

        const totals = screen.getAllByTestId(/^lot-custody-modal-custody-summary-row-\d+$/).map(text);
        expect(totals).toHaveLength(3);
        expect(totals[0]).toMatch(/Broker Alfa.*\b7\b/);
        expect(totals[1]).toContain(t('brokers.lots.states.IN_TRANSIT'));
        expect(totals[1]).toMatch(/\b2$/);
        expect(totals[2]).toMatch(/Broker Beta.*\b1$/);

        const pieces = screen.getAllByTestId(/^lot-custody-modal-custody-row-\d+$/).map(text);
        expect(pieces.map((piece) => piece.match(/(\d+)$/)?.[1])).toEqual(['3', '2', '4', '1']);
        expect(pieces[1]).toContain(t('brokers.lots.states.IN_TRANSIT'));
        expect(byId('lot-custody-modal-current-custody-empty')).not.toBeInTheDocument();
    });

    it('says when the lot is nowhere any more', () => {
        opened({lot: lot({current_custody: [], open_quantity: '0'})});

        expect(byId('lot-custody-modal-current-custody-empty')).toBeInTheDocument();
        expect(byId('lot-custody-modal-custody-summary')).not.toBeInTheDocument();
    });
});

describe('the history', () => {
    const HISTORY = [SELL, ARRIVE, BUY, DEPART];

    it('says when there is none', () => {
        opened();

        expect(byId('lot-custody-modal-history-empty')).toBeInTheDocument();
        expect(historyRows()).toEqual([]);
    });

    it('reads two events of one day in the order of their transactions', () => {
        const later = event({date: '2025-02-03', kind: 'SELL', transaction_id: 9_000, quantity: '1'});
        const sooner = event({date: '2025-02-03', kind: 'BUY', transaction_id: 8_000, quantity: '2'});
        opened({history: [later, sooner]});

        expect(historyRows().map((row) => text(row).match(/([+-]\d+)$/)?.[1])).toEqual(['+2', '-1']);
    });

    it('writes each event with its broker or its way, and the quantity with its sign', () => {
        opened({history: HISTORY});
        const rows = historyRows().map(text);
        const transit = t('brokers.lots.states.IN_TRANSIT');

        expect(rows[0]).toContain(`${t('brokers.lots.modal.event.BUY')} Broker Alfa`);
        expect(rows[0]).toMatch(/\+10$/);
        expect(rows[1]).toContain(`Broker Alfa → ${transit}`);
        expect(rows[2]).toContain(`${transit} → Broker Beta`);
        expect(rows[3]).toContain(`${t('brokers.lots.modal.event.SELL')} Broker Alfa`);
        expect(rows[3]).toMatch(/-4$/);
    });

    it('gives a sale its price, its proceeds and its result, and only those it has', () => {
        const bare = event({date: '2025-06-01', kind: 'SELL', transaction_id: 7_540, quantity: '-1'});
        opened({history: [SELL, bare]});

        const details = text(byId('lot-custody-modal-history-details-0'));
        expect(details).toContain(t('brokers.lots.modal.historyDetail.closePrice'));
        expect(details).toContain(signed('48'));
        expect(details).toContain(signed('8'));
        expect(byId('lot-custody-modal-history-details-1')).not.toBeInTheDocument();
        // A quantity already negative is not negated twice.
        expect(text(historyRows()[1])).toMatch(/[^-]-1$/);
    });

    it('writes a split by its ratio, and × alone when it has none', () => {
        const split = event({date: '2025-04-01', kind: 'SPLIT', transaction_id: 7_560, ratio: '2'});
        const unknown = event({date: '2025-04-02', kind: 'SPLIT', transaction_id: 7_561});
        opened({history: [split, unknown]});

        expect(text(historyRows()[0])).toMatch(/×2$/);
        expect(text(byId('lot-custody-modal-history-details-0'))).toContain('×2');
        expect(text(historyRows()[1])).toMatch(/×$/);
        expect(byId('lot-custody-modal-history-details-1')).not.toBeInTheDocument();
    });

    it('picks the opening first, then the row clicked, and «Go to» opens that transaction', async () => {
        const onGotoTransaction = vi.fn();
        opened({history: HISTORY, onGotoTransaction});
        expect(selectedRows()).toEqual(['true', 'false', 'false', 'false']);

        await fireEvent.click(goTo());
        expect(onGotoTransaction).toHaveBeenLastCalledWith(LOT_ID);

        await fireEvent.click(historyRows()[3]);
        expect(selectedRows()).toEqual(['false', 'false', 'false', 'true']);
        await fireEvent.click(goTo());
        expect(onGotoTransaction).toHaveBeenLastCalledWith(7_530);
    });

    it('writes the date and the kind of the row chosen in the secondary text, those of the others in the muted one', () => {
        opened({history: HISTORY});
        const [chosen, other] = historyRows();
        expect(hasTint(chosen), 'premise: the row chosen is tinted').toBe(true);
        expect(mutedOnTint(chosen)).toEqual([]);
        expect(other.querySelector('.text-lf-muted')).not.toBeNull();
    });

    it('goes back to the opening when the window is opened again', async () => {
        const view = opened({history: HISTORY});
        await fireEvent.click(historyRows()[3]);

        await view.rerender({open: false});
        await view.rerender({open: true});

        expect(selectedRows()).toEqual(['true', 'false', 'false', 'false']);
    });

    it('has no «Go to» without somewhere to go', () => {
        opened({history: HISTORY});

        expect(goTo()).toBeDisabled();
    });
});

describe('privacy and currency', () => {
    it('hides quantities and amounts, keeps the price per unit', () => {
        setPrivacyEnabled(true);
        opened({history: [BUY]});

        expect(summary('original-quantity')).toBe(PRIVACY_PLACEHOLDER);
        expect(summary('opening-value')).toContain(PRIVACY_PLACEHOLDER);
        expect(summary('opening-value')).not.toContain('100');
        expect(text(byId('lot-custody-modal-opening-price'))).toContain('10');
        expect(text(byId('lot-custody-modal-opening-price'))).not.toContain(PRIVACY_PLACEHOLDER);
        expect(text(historyRows()[0])).toContain(PRIVACY_PLACEHOLDER);
    });

    it('follows privacy while the window is open, both ways', async () => {
        opened({history: [BUY]});
        const shown = () => [summary('original-quantity'), summary('opening-value'), text(historyRows()[0])];
        const clear = shown();
        expect(clear.join(' ')).not.toContain(PRIVACY_PLACEHOLDER);

        setPrivacyEnabled(true);
        await vi.waitFor(() => expect(shown()).toEqual([PRIVACY_PLACEHOLDER, expect.stringContaining(PRIVACY_PLACEHOLDER), expect.stringContaining(PRIVACY_PLACEHOLDER)]));

        setPrivacyEnabled(false);
        await vi.waitFor(() => expect(shown()).toEqual(clear));
    });

    it('writes every amount in the currency of the analysis', () => {
        opened({currency: 'CHF'});

        expect(summary('opening-value')).toBe(money('100', 'CHF'));
        expect(summary('current-value')).toBe(money('130', 'CHF'));
        expect(text(byId('lot-custody-modal-opening-price'))).toBe(formatExactCurrencyAmountPlain('10', 'CHF', {sensitivity: 'public'}));
    });
});
