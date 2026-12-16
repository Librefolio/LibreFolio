/**
 * eventReconciliation — unit tests (Vitest, node). Workstream X, lot X5-3 (N68).
 *
 * Why. A currency change deletes an asset's events (but its SPLITs), so the transactions linked to them lose the
 * link (`asset_event_id` NULL). `GET /transactions/event-reconciliation` (zodios alias
 * `event_reconciliation_api_v1_transactions_event_reconciliation_get`) lists the transactions that could link an event and
 * have none, each with the events it could take: same asset, SAME DATE, the type that corresponds. Its `status` is
 * `unique` (one candidate), `none` (no event that day) or `several`. Nothing is linked by the server: this module reads the
 * list, picks the rows that are safe to link by themselves (the unique ones) and links them through the commit the app already
 * uses (`commitTransactions` of `txCommitApi.ts`, `updates: [{id, asset_event_id}]`, atomic: any issue and nothing is linked).
 * `EventReconciliationModal.svelte` is the screen over it (`EventReconciliationModal.test.ts`).
 *
 * Contract.
 *   - `loadEventReconciliation(filters?)` calls the alias ONCE and maps each item from snake_case to
 *     `{transactionId, brokerId, assetId, date, type, status, candidates: [{id, date, type, value, currency, isAuto}]}`
 *     (`distance_days` and the candidate's `asset_id` are not carried). The request carries `queries` ONLY for the filters
 *     given (`broker_id` from `brokerId`, `asset_id` from `assetId`): no filters, no `queries` key at all; an unset filter
 *     is not sent as undefined or null. A missing `candidates` is an empty list. It TRUSTS the server's `status`: it does
 *     not recompute it from the candidates. A failed request rejects (the modal shows its error state).
 *   - `uniqueRows(rows)` keeps the rows whose `status` is `unique` AND that hold exactly one candidate (a defensive double
 *     check: a `unique` row with two candidates, or none, is not safe to link), in the order given.
 *   - `linkUpdates(rows)` is `uniqueRows(rows)` as `{id: transactionId, asset_event_id: candidates[0].id}`; the other rows
 *     (`none`, `several`) never appear in it.
 *   - `linkReconciliation(rows)` sends ONE `commitTransactions({updates: linkUpdates(rows)})` and answers
 *     `{linked, issues}`: `linked` true only when the batch committed; on refusal `linked` is false and the issues are
 *     those of the commit. With nothing to link (an empty list, or no unique row) it sends NO request at all and answers
 *     `linked: false` with no issues — not an error.
 *
 * How. The API facade and the toast store are replaced (offline); `txCommitApi.ts` and `trySave` stay real, so the request
 * seen is the one the app would send. No text is read.
 *
 * Expected. Red before the cure, by absence: `eventReconciliation.ts` does not exist, so the file fails to load.
 * Registered in `scripts/test_runner/_frontend_utility.py` (Vitest list of `front_utility_unit`, action `core-unit`).
 */
import {beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {SERVER_TYPES_ANSWER} from '$test/serverEventTypes';

const mocks = vi.hoisted(() => ({
    api: {
        event_reconciliation_api_v1_transactions_event_reconciliation_get: vi.fn(),
        commit_transactions_api_v1_transactions_commit_post: vi.fn(),
        upsert_events_bulk_api_v1_assets_events_post: vi.fn(),
        get_transaction_types_api_v1_transactions_types_get: vi.fn(),
    },
}));
vi.mock('$lib/api', () => ({zodiosApi: mocks.api}));
vi.mock('$lib/stores/app/toastStore.svelte', () => ({
    toasts: {success: vi.fn(), error: vi.fn(), warning: vi.fn(), info: vi.fn()},
}));

import {createMissingEvents, eventTypesOfRow, eventTypeToShow, eventValueHtml, linkChosenEvent, linkReconciliation, linkUpdates, loadEventReconciliation, plainEventAmount, suggestedEventAmount, uniqueRows, type ReconciliationRow} from './eventReconciliation';

import {ensureTypesLoaded} from './transactionTypeStore';

const listCall = mocks.api.event_reconciliation_api_v1_transactions_event_reconciliation_get;
const commitCall = mocks.api.commit_transactions_api_v1_transactions_commit_post;
const createEventsCall = mocks.api.upsert_events_bulk_api_v1_assets_events_post;

/** One candidate event as the server lists it. */
function serverCandidate(id: number, over: Record<string, unknown> = {}) {
    return {id, asset_id: 7, date: '2025-03-04', type: 'DIVIDEND', value: '1.25', currency: 'USD', is_auto: false, distance_days: 0, ...over};
}

/** One item as the server lists it. */
function serverItem(transactionId: number, status: 'unique' | 'none' | 'several', candidates: ReturnType<typeof serverCandidate>[], over: Record<string, unknown> = {}) {
    return {transaction_id: transactionId, broker_id: 3, asset_id: 7, date: '2025-03-04', type: 'DIVIDEND', status, candidates, amount: '5.00', currency: 'USD', quantity: '0', held_quantity: '20', quote_base_quantity: 1, ...over};
}

/** A row as the module hands it on (camelCase), for the pure functions' cases. */
function row(transactionId: number, status: ReconciliationRow['status'], candidateIds: number[]): ReconciliationRow {
    return {
        transactionId,
        brokerId: 3,
        assetId: 7,
        date: '2025-03-04',
        type: 'DIVIDEND',
        status,
        candidates: candidateIds.map((id) => ({id, date: '2025-03-04', type: 'DIVIDEND', value: '1.25', currency: 'USD', isAuto: false})),
        amount: '5.00',
        currency: 'USD',
        quantity: '0',
        heldQuantity: '20',
        quoteBaseQuantity: 1,
    };
}

// The event types a row can take are the server's table, loaded once as the window that uses them loads it.
beforeAll(async () => {
    mocks.api.get_transaction_types_api_v1_transactions_types_get.mockResolvedValue(structuredClone(SERVER_TYPES_ANSWER));
    await ensureTypesLoaded();
});

beforeEach(() => {
    listCall.mockReset();
    commitCall.mockReset();
    createEventsCall.mockReset();
});

describe('loadEventReconciliation', () => {
    it('with no filters asks the list once, with no queries key at all', async () => {
        listCall.mockResolvedValue([]);

        await loadEventReconciliation();

        expect(listCall).toHaveBeenCalledTimes(1);
        // Nothing, or an object that carries no `queries`: an unset filter must not travel as undefined or null.
        const config = listCall.mock.calls[0]?.[0] as {queries?: unknown} | undefined;
        expect(config === undefined || !('queries' in config)).toBe(true);
    });

    it('an empty filter object is the same as no filters', async () => {
        listCall.mockResolvedValue([]);

        await loadEventReconciliation({});

        const config = listCall.mock.calls[0]?.[0] as {queries?: unknown} | undefined;
        expect(config === undefined || !('queries' in config)).toBe(true);
    });

    it('sends broker_id and asset_id as queries when both are given', async () => {
        listCall.mockResolvedValue([]);

        await loadEventReconciliation({brokerId: 3, assetId: 7});

        expect(listCall).toHaveBeenCalledWith({queries: {broker_id: 3, asset_id: 7}});
    });

    it('sends only the filter that is given: the other key is absent, not undefined', async () => {
        listCall.mockResolvedValue([]);
        await loadEventReconciliation({brokerId: 3});
        await loadEventReconciliation({assetId: 7});

        const first = listCall.mock.calls[0][0] as {queries: Record<string, unknown>};
        const second = listCall.mock.calls[1][0] as {queries: Record<string, unknown>};
        expect(Object.keys(first.queries)).toEqual(['broker_id']);
        expect(first.queries.broker_id).toBe(3);
        expect(Object.keys(second.queries)).toEqual(['asset_id']);
        expect(second.queries.asset_id).toBe(7);
    });

    it('a filter that is 0 is still a filter (an id is not a truthiness test)', async () => {
        listCall.mockResolvedValue([]);

        await loadEventReconciliation({brokerId: 0});

        expect(listCall).toHaveBeenCalledWith({queries: {broker_id: 0}});
    });

    it('maps every field from snake_case to camelCase, one row per item, in the order the server gave', async () => {
        listCall.mockResolvedValue([
            serverItem(11, 'unique', [serverCandidate(501, {date: '2025-03-04', type: 'DIVIDEND', value: '1.25', currency: 'USD', is_auto: true, distance_days: 0})], {broker_id: 3, asset_id: 7, date: '2025-03-04', type: 'DIVIDEND'}),
            serverItem(12, 'none', [], {broker_id: 4, asset_id: 8, date: '2025-04-05', type: 'INTEREST'}),
        ]);

        const rows = await loadEventReconciliation();

        expect(rows).toEqual([
            {
                transactionId: 11,
                brokerId: 3,
                assetId: 7,
                date: '2025-03-04',
                type: 'DIVIDEND',
                status: 'unique',
                candidates: [{id: 501, date: '2025-03-04', type: 'DIVIDEND', value: '1.25', currency: 'USD', isAuto: true}],
                amount: '5.00',
                currency: 'USD',
                quantity: '0',
                heldQuantity: '20',
                quoteBaseQuantity: 1,
            },
            {transactionId: 12, brokerId: 4, assetId: 8, date: '2025-04-05', type: 'INTEREST', status: 'none', candidates: [], amount: '5.00', currency: 'USD', quantity: '0', heldQuantity: '20', quoteBaseQuantity: 1},
        ]);
    });

    it('keeps every candidate of a several row, in order, with their own values', async () => {
        listCall.mockResolvedValue([serverItem(13, 'several', [serverCandidate(601, {value: '1.00', is_auto: false}), serverCandidate(602, {value: '2.50', is_auto: true, currency: 'EUR'})])]);

        const [only] = await loadEventReconciliation();

        expect(only.status).toBe('several');
        expect(only.candidates.map((c) => c.id)).toEqual([601, 602]);
        expect(only.candidates.map((c) => c.isAuto)).toEqual([false, true]);
        expect(only.candidates.map((c) => c.currency)).toEqual(['USD', 'EUR']);
    });

    it('a value that is a number stays a number: the module formats nothing', async () => {
        listCall.mockResolvedValue([serverItem(14, 'unique', [serverCandidate(701, {value: 3.5})])]);

        const [only] = await loadEventReconciliation();

        expect(only.candidates[0].value).toBe(3.5);
    });

    it('a missing candidates field is an empty list', async () => {
        const item: Record<string, unknown> = serverItem(15, 'none', []);
        delete item.candidates;
        listCall.mockResolvedValue([item]);

        const [only] = await loadEventReconciliation();

        expect(only.candidates).toEqual([]);
    });

    it('trusts the server’s status: it is not recomputed from the number of candidates', async () => {
        listCall.mockResolvedValue([serverItem(16, 'unique', []), serverItem(17, 'none', [serverCandidate(801)]), serverItem(18, 'several', [serverCandidate(802)])]);

        const rows = await loadEventReconciliation();

        expect(rows.map((r) => r.status)).toEqual(['unique', 'none', 'several']);
    });

    it('an empty list is an empty list', async () => {
        listCall.mockResolvedValue([]);

        expect(await loadEventReconciliation()).toEqual([]);
    });

    it('rejects when the request fails — the screen shows its error state', async () => {
        const failure = new Error('boom');
        listCall.mockRejectedValue(failure);

        await expect(loadEventReconciliation()).rejects.toBe(failure);
    });
});

describe('uniqueRows', () => {
    it('keeps the unique rows with exactly one candidate, in the order given, and nothing else', () => {
        const rows = [row(1, 'none', []), row(2, 'unique', [20]), row(3, 'several', [30, 31]), row(4, 'unique', [40])];

        expect(uniqueRows(rows).map((r) => r.transactionId)).toEqual([2, 4]);
    });

    it('drops a row marked unique that holds two candidates, and one marked unique that holds none (defensive double check)', () => {
        const rows = [row(1, 'unique', [10, 11]), row(2, 'unique', []), row(3, 'unique', [30])];

        expect(uniqueRows(rows).map((r) => r.transactionId)).toEqual([3]);
    });

    it('drops a row with one candidate whose status is not unique', () => {
        expect(uniqueRows([row(1, 'several', [10]), row(2, 'none', [20])])).toEqual([]);
    });

    it('does not mutate the list it is given', () => {
        const rows = [row(1, 'unique', [10]), row(2, 'none', [])];
        const copy = structuredClone(rows);

        uniqueRows(rows);

        expect(rows).toEqual(copy);
    });
});

describe('linkUpdates', () => {
    it('maps each unique row to {id: transactionId, asset_event_id: the candidate’s id}, in order', () => {
        const rows = [row(1, 'unique', [101]), row(2, 'none', []), row(3, 'several', [31, 32]), row(4, 'unique', [104])];

        expect(linkUpdates(rows)).toEqual([
            {id: 1, asset_event_id: 101},
            {id: 4, asset_event_id: 104},
        ]);
    });

    it('never links a several row to its first candidate', () => {
        expect(linkUpdates([row(3, 'several', [31, 32])])).toEqual([]);
    });

    it('is empty for an empty list and for a list without a unique row', () => {
        expect(linkUpdates([])).toEqual([]);
        expect(linkUpdates([row(1, 'none', []), row(2, 'several', [20, 21])])).toEqual([]);
    });

    it('carries exactly id and asset_event_id — the commit rejects other fields', () => {
        const [update] = linkUpdates([row(1, 'unique', [101])]);

        expect(Object.keys(update).sort()).toEqual(['asset_event_id', 'id']);
    });
});

describe('linkReconciliation', () => {
    it('sends ONE commit with every unique row’s update and nothing for the others', async () => {
        commitCall.mockResolvedValue({committed: true, issues: [], results: []});
        const rows = [row(1, 'unique', [101]), row(2, 'none', []), row(3, 'several', [31, 32]), row(4, 'unique', [104])];

        const outcome = await linkReconciliation(rows);

        expect(commitCall).toHaveBeenCalledTimes(1);
        expect(commitCall).toHaveBeenCalledWith({
            updates: [
                {id: 1, asset_event_id: 101},
                {id: 4, asset_event_id: 104},
            ],
        });
        expect(outcome.linked).toBe(true);
        expect(outcome.issues).toEqual([]);
    });

    it('one row is one commit with one update', async () => {
        commitCall.mockResolvedValue({committed: true, issues: []});

        await linkReconciliation([row(9, 'unique', [909])]);

        expect(commitCall).toHaveBeenCalledTimes(1);
        expect(commitCall).toHaveBeenCalledWith({updates: [{id: 9, asset_event_id: 909}]});
    });

    it('no request at all for an empty list, and not an error', async () => {
        const outcome = await linkReconciliation([]);

        expect(commitCall).not.toHaveBeenCalled();
        expect(outcome.linked).toBe(false);
        expect(outcome.issues).toEqual([]);
    });

    it('no request at all when no row is unique', async () => {
        const outcome = await linkReconciliation([row(1, 'none', []), row(2, 'several', [20, 21]), row(3, 'unique', [30, 31])]);

        expect(commitCall).not.toHaveBeenCalled();
        expect(outcome.linked).toBe(false);
    });

    it('a commit that reports issues links nothing: linked false and the issues of the commit', async () => {
        const issue = {operation: 'update', index: 1, error: 'cannot link', code: 'event_asset_mismatch'};
        commitCall.mockResolvedValue({committed: false, issues: [issue]});

        const outcome = await linkReconciliation([row(1, 'unique', [101]), row(2, 'unique', [102])]);

        expect(commitCall).toHaveBeenCalledTimes(1);
        expect(outcome.linked).toBe(false);
        expect(outcome.issues).toEqual([expect.objectContaining({index: 1, code: 'event_asset_mismatch'})]);
    });

    it('a request that fails does not throw: linked false', async () => {
        commitCall.mockRejectedValue(Object.assign(new Error('Network Error'), {response: undefined}));

        const outcome = await linkReconciliation([row(1, 'unique', [101])]);

        expect(outcome.linked).toBe(false);
    });

    it('does not retry a refused batch with fewer rows: one refusal, one request', async () => {
        commitCall.mockResolvedValue({committed: false, issues: [{operation: 'update', index: 0, error: 'x', code: 'y'}]});

        await linkReconciliation([row(1, 'unique', [101]), row(2, 'unique', [102])]);

        expect(commitCall).toHaveBeenCalledTimes(1);
    });
});

/**
 * 77 SEL-C («Choose event»): a row with several events of the right type that day links the one the user chose, through the
 * same atomic commit. Only one of the row's own candidates can be chosen: any other id sends nothing.
 */
describe('linkChosenEvent', () => {
    it('sends ONE commit linking the row to the chosen candidate', async () => {
        commitCall.mockResolvedValue({committed: true, issues: []});

        const outcome = await linkChosenEvent(row(5, 'several', [51, 52]), 52);

        expect(commitCall).toHaveBeenCalledTimes(1);
        expect(commitCall).toHaveBeenCalledWith({updates: [{id: 5, asset_event_id: 52}]});
        expect(outcome).toEqual({linked: true, issues: []});
    });

    it('an id that is not one of the row’s candidates sends nothing', async () => {
        const outcome = await linkChosenEvent(row(5, 'several', [51, 52]), 99);

        expect(commitCall).not.toHaveBeenCalled();
        expect(outcome).toEqual({linked: false, issues: []});
    });

    it('a refused commit links nothing: linked false and the commit’s issues', async () => {
        const issue = {operation: 'update', index: 0, error: 'cannot link', code: 'event_asset_mismatch'};
        commitCall.mockResolvedValue({committed: false, issues: [issue]});

        const outcome = await linkChosenEvent(row(5, 'several', [51, 52]), 51);

        expect(outcome.linked).toBe(false);
        expect(outcome.issues).toEqual([expect.objectContaining({code: 'event_asset_mismatch'})]);
    });
});

/**
 * 77 SEL-C: the value of an event, as the window writes it (the designer, 20/11). An event describes the asset, not the
 * portfolio: its value is public, never masked. Every digit it has (DF-8: `AssetEvent.value` keeps 15 significant digits), so two candidates a
 * fraction apart never read the same where the user chooses; a SPLIT's value is a ratio, with no currency.
 */
describe('eventValueHtml', () => {
    it('DF-8: two candidates apart in the 7th decimal read apart, and a split keeps every digit of its ratio', () => {
        expect(eventValueHtml({type: 'DIVIDEND', value: '0.1234567', currency: 'USD'})).toMatch(/0[.,]1234567</);
        expect(eventValueHtml({type: 'DIVIDEND', value: '0.1234568', currency: 'USD'})).toMatch(/0[.,]1234568</);
        expect(eventValueHtml({type: 'SPLIT', value: '1.123456789', currency: 'USD'})).toMatch(/1[.,]123456789:1/);
    });

    it('a dividend: the value with its currency, every decimal it has', () => {
        const html = eventValueHtml({type: 'DIVIDEND', value: '0.2449', currency: 'USD'});
        expect(html).toContain('USD');
        expect(html).toMatch(/0[.,]2449/);
    });

    it('two decimals at least', () => {
        expect(eventValueHtml({type: 'INTEREST', value: '70.8', currency: 'EUR'})).toMatch(/70[.,]80/);
    });

    it('a split: the ratio as the lots chart writes it («3:1»), no currency', () => {
        const html = eventValueHtml({type: 'SPLIT', value: '3', currency: 'USD'});
        expect(html).toContain('>3:1<');
        expect(html).not.toContain('USD');
        expect(eventValueHtml({type: 'SPLIT', value: '1.5000', currency: 'USD'})).toContain('>1.5:1<');
    });
});

// ---------------------------------------------------------------------------
// FB-19: creating the event a row misses
// ---------------------------------------------------------------------------

describe('the event a row misses (FB-19)', () => {
    const own = (type: string, over: Partial<ReconciliationRow> = {}): ReconciliationRow => ({...row(21, 'none', []), type, ...over});

    it('carries the transaction’s own cash and quantity from the server', async () => {
        listCall.mockResolvedValue([serverItem(31, 'none', [], {type: 'INTEREST', amount: '-2.5', currency: 'EUR', quantity: '0'})]);

        const [only] = await loadEventReconciliation();

        expect([only.amount, only.currency, only.quantity]).toEqual(['-2.5', 'EUR', '0']);
    });

    it('a row without cash has a null currency', async () => {
        listCall.mockResolvedValue([serverItem(32, 'none', [], {type: 'ADJUSTMENT', amount: '0', currency: null, quantity: '5'})]);

        const [only] = await loadEventReconciliation();

        expect([only.amount, only.currency, only.quantity]).toEqual(['0', null, '5']);
    });

    it('eventTypesOfRow: the server table read for the row — a dividend, an interest or a maturity settlement, a split or a price adjustment', () => {
        expect(eventTypesOfRow(own('DIVIDEND'))).toEqual(['DIVIDEND']);
        expect(eventTypesOfRow(own('INTEREST'))).toEqual(['INTEREST', 'MATURITY_SETTLEMENT']);
        expect(eventTypesOfRow(own('ADJUSTMENT'))).toEqual(['SPLIT', 'PRICE_ADJUSTMENT']);
    });

    it('eventTypeToShow: the type the server found, else the one the transaction asks for, null for an adjustment with no event', () => {
        expect(eventTypeToShow(own('ADJUSTMENT', {candidates: [{id: 1, date: '2025-03-04', type: 'SPLIT', value: '2', currency: 'USD', isAuto: false}]}))).toBe('SPLIT');
        expect(eventTypeToShow(own('DIVIDEND'))).toBe('DIVIDEND');
        expect(eventTypeToShow(own('INTEREST')), 'an interest may become a maturity settlement too').toBeNull();
        expect(eventTypeToShow(own('ADJUSTMENT'))).toBeNull();
    });

    it('suggestedEventAmount: the income per unit on the price axis (income ÷ held quantity × quote base, PF-E1) in the asset’s currency; nothing otherwise', () => {
        const held = (quantity: string, base: number) => ({heldQuantity: quantity, quoteBaseQuantity: base});
        expect(suggestedEventAmount(own('DIVIDEND', {amount: '5.00', currency: 'USD', ...held('20', 1)}), 'USD'), 'a share: 5 on 20').toBe('0.25');
        expect(suggestedEventAmount(own('INTEREST', {amount: '12.50', currency: 'EUR', ...held('2000', 100)}), 'EUR'), 'a bond: 12.50 on 2 000, quote for 100').toBe('0.625');
        expect(suggestedEventAmount(own('INTEREST', {amount: '-2.5', currency: 'USD', ...held('5', 1)}), 'USD'), 'the sign is not read').toBe('0.5');
        expect(suggestedEventAmount(own('DIVIDEND', {amount: '5', currency: 'EUR', ...held('20', 1)}), 'USD'), 'another currency').toBe('');
        expect(suggestedEventAmount(own('DIVIDEND', {amount: '0', currency: 'USD', ...held('20', 1)}), 'USD'), 'no cash').toBe('');
        expect(suggestedEventAmount(own('DIVIDEND', {amount: '5', currency: null, ...held('20', 1)}), 'USD')).toBe('');
        expect(suggestedEventAmount(own('DIVIDEND', {amount: '5', currency: 'USD', ...held('0', 1)}), 'USD'), 'nothing held at the start of the day').toBe('');
        expect(suggestedEventAmount(own('ADJUSTMENT', {amount: '5', currency: 'USD', quantity: '5', ...held('20', 1)}), 'USD'), 'an adjustment: the user types the ratio').toBe('');
        expect(suggestedEventAmount(own('DIVIDEND', {amount: '5', currency: 'USD', ...held('20', 1)}), undefined), 'the asset’s currency is unknown').toBe('');
    });

    it('plainEventAmount: a positive plain decimal of at most 15 significant digits and 12 before the point (DF-8), the locale’s comma read', () => {
        expect(plainEventAmount('1.25')).toBe('1.25');
        expect(plainEventAmount(' 1,25 ')).toBe('1.25');
        expect(plainEventAmount('0.123456')).toBe('0.123456');
        expect(plainEventAmount('0.1234567'), 'a seventh decimal is kept since DF-8').toBe('0.1234567');
        expect(plainEventAmount('0.000000000123456789012345'), '15 significant digits, every decimal place kept').toBe('0.000000000123456789012345');
        expect(plainEventAmount('0.1234567890123456'), 'a 16th significant digit is refused, never cut').toBeNull();
        expect(plainEventAmount('1234567890123'), 'a 13th digit before the point is refused').toBeNull();
        expect(plainEventAmount('0.1234560')).toBe('0.1234560');
        expect(plainEventAmount('0')).toBeNull();
        expect(plainEventAmount('-1')).toBeNull();
        expect(plainEventAmount('')).toBeNull();
        expect(plainEventAmount('abc')).toBeNull();
    });

    it('createMissingEvents sends ONE request, one item per asset, mode create, the value as its digits, on the transaction’s day', async () => {
        createEventsCall.mockResolvedValue({results: []});
        const a = own('DIVIDEND', {transactionId: 41, assetId: 7, date: '2025-03-04'});
        const b = own('INTEREST', {transactionId: 42, assetId: 8, date: '2025-04-05'});
        const c = own('DIVIDEND', {transactionId: 43, assetId: 7, date: '2025-06-06'});

        await createMissingEvents([
            {row: a, type: 'DIVIDEND', amount: '1.25', currency: 'USD'},
            {row: b, type: 'INTEREST', amount: '0.4', currency: 'EUR'},
            {row: c, type: 'DIVIDEND', amount: '2', currency: 'USD'},
        ]);

        expect(createEventsCall).toHaveBeenCalledTimes(1);
        expect(createEventsCall).toHaveBeenCalledWith([
            {
                asset_id: 7,
                mode: 'create',
                events: [
                    {date: '2025-03-04', type: 'DIVIDEND', value: {code: 'USD', amount: '1.25'}},
                    {date: '2025-06-06', type: 'DIVIDEND', value: {code: 'USD', amount: '2'}},
                ],
            },
            {asset_id: 8, mode: 'create', events: [{date: '2025-04-05', type: 'INTEREST', value: {code: 'EUR', amount: '0.4'}}]},
        ]);
    });

    it('createMissingEvents with nothing to create sends nothing', async () => {
        await createMissingEvents([]);

        expect(createEventsCall).not.toHaveBeenCalled();
    });

    it('createMissingEvents rejects with the request’s error, so that nothing is said to be created', async () => {
        createEventsCall.mockRejectedValue(new Error('refused'));

        await expect(createMissingEvents([{row: own('DIVIDEND'), type: 'DIVIDEND', amount: '1', currency: 'USD'}])).rejects.toThrow('refused');
    });
});
