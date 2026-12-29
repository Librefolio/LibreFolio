// @vitest-environment jsdom
/**
 * EventReconciliationModal — component test (Vitest + jsdom). Workstream X, lot X5-3 (N68).
 *
 * After a currency change deletes an asset's events, the transactions that were linked to them have no event any more.
 * This modal (opened from the Transactions page, `tx-reconcile-events-button`) lists them with what the server found for
 * each (`GET /transactions/event-reconciliation`, read by `eventReconciliation.ts`): `unique` (exactly one event the same
 * day, of the corresponding type), `none` (no event that day) or `several`. The user links the unique ones — one by one
 * or all at once — through the commit the app already uses (`updates: [{id, asset_event_id}]`, atomic). Nothing is linked
 * on its own, and a `several` row is never guessed.
 *
 * Contract. Props `{open (bindable), onclose?, onlinked?}` (+ optional `filters`, handed to the load). On open it loads.
 * Test ids: `event-reconciliation-modal`; `-loading` (while the list is read); `-empty` (no rows); `-error` (the list failed
 * to load, or a link was refused); one row per transaction `event-reconciliation-row-{transactionId}` carrying
 * `data-status="unique|none|several"` and `data-candidate-count`; `event-reconciliation-link-{transactionId}` only on
 * unique rows; `event-reconciliation-group-unique-all` («Link all» of the group with one event: absent when no row is
 * unique; links every unique row with ONE commit; it was `event-reconciliation-link-all` before 77 SEL-C);
 * `event-reconciliation-close`. Linking a row removes it from the list (a re-read or a local removal: the test
 * does not tell which) and calls `onlinked`. A commit that reports issues, or fails, leaves every row and shows
 * `event-reconciliation-error`: nothing was linked, `onlinked` is not called.
 *
 * How. The API facade and the toast store are replaced; `eventReconciliation.ts` and `txCommitApi.ts` stay real, so what is
 * asserted is the request the app would send. The server is a small state machine: the list answers the rows still
 * unlinked, a committed link removes its transaction from them — so a modal that re-reads and one that removes locally
 * both end in the same list. No text is read.
 *
 * Expected. Red before the cure, by absence: `EventReconciliationModal.svelte` does not exist, so the file fails to load.
 * Registered in `scripts/test_runner/_frontend_utility.py` (Vitest list of `front_component_unit`, action `component-unit`).
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';
import {SERVER_TYPES_ANSWER} from '$test/serverEventTypes';
import {fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {get} from 'svelte/store';
import {_ as translate} from '$lib/i18n';
import {mergeAssets} from '$lib/stores/reference/assetStore';

const mocks = vi.hoisted(() => ({
    api: {
        event_reconciliation_api_v1_transactions_event_reconciliation_get: vi.fn(),
        commit_transactions_api_v1_transactions_commit_post: vi.fn(),
        upsert_events_bulk_api_v1_assets_events_post: vi.fn(),
        get_transaction_types_api_v1_transactions_types_get: vi.fn(async () => structuredClone(SERVER_TYPES_ANSWER)),
    },
}));
vi.mock('$lib/api', () => ({zodiosApi: mocks.api}));
vi.mock('$lib/stores/app/toastStore.svelte', () => ({
    toasts: {success: vi.fn(), error: vi.fn(), warning: vi.fn(), info: vi.fn()},
}));

import EventReconciliationModal from './EventReconciliationModal.svelte';

const listCall = mocks.api.event_reconciliation_api_v1_transactions_event_reconciliation_get;
const commitCall = mocks.api.commit_transactions_api_v1_transactions_commit_post;
const createEventsCall = mocks.api.upsert_events_bulk_api_v1_assets_events_post;

type ServerItem = ReturnType<typeof item>;

function candidate(id: number) {
    return {id, asset_id: 7, date: '2025-03-04', type: 'DIVIDEND', value: '1.25', currency: 'USD', is_auto: false, distance_days: 0};
}

/** One item as the server lists it: the candidates follow the status unless a case gives them. */
function item(transactionId: number, status: 'unique' | 'none' | 'several', candidateIds?: number[]) {
    const ids = candidateIds ?? (status === 'unique' ? [transactionId + 1000] : status === 'several' ? [transactionId + 1000, transactionId + 2000] : []);
    return {transaction_id: transactionId, broker_id: 3, asset_id: 7, date: '2025-03-04', type: 'DIVIDEND', status, candidates: ids.map(candidate), amount: '5.00', currency: 'USD' as string | null, quantity: '0', held_quantity: '20', quote_base_quantity: 1};
}

/** The rows the fake server still lists. */
let pending: ServerItem[] = [];

/** Make the fake server answer `rows`; a committed link takes its transactions off the list. */
function serve(rows: ServerItem[]) {
    pending = [...rows];
    listCall.mockImplementation(async () => pending.map((row) => structuredClone(row)));
    commitCall.mockImplementation(async (body: {updates?: Array<{id: number; asset_event_id: number}>}) => {
        const linked = new Set((body.updates ?? []).map((update) => update.id));
        pending = pending.filter((row) => !linked.has(row.transaction_id));
        return {committed: true, issues: [], results: []};
    });
}

function deferred<T = unknown>() {
    let resolve!: (v: T) => void;
    let reject!: (e: unknown) => void;
    const promise = new Promise<T>((res, rej) => {
        resolve = res;
        reject = rej;
    });
    return {promise, resolve, reject};
}

function mount(props: Record<string, unknown> = {}) {
    const onclose = vi.fn();
    const onlinked = vi.fn();
    const utils = render(EventReconciliationModal, {open: true, onclose, onlinked, ...props});
    return {onclose, onlinked, ...utils};
}

const row = (id: number) => screen.queryByTestId(`event-reconciliation-row-${id}`);
const linkButton = (id: number) => screen.queryByTestId(`event-reconciliation-link-${id}`) as HTMLButtonElement | null;

/** Wait until the list is read and shown (the loading state gone). */
async function listed() {
    await waitFor(() => expect(screen.queryByTestId('event-reconciliation-loading')).toBeNull());
}

beforeEach(async () => {
    await setupI18n();
    listCall.mockReset();
    commitCall.mockReset();
    createEventsCall.mockReset();
    serve([]);
});

describe('EventReconciliationModal — opening and states', () => {
    it('renders nothing while closed and reads nothing', () => {
        serve([item(11, 'unique')]);
        mount({open: false});

        expect(screen.queryByTestId('event-reconciliation-modal')).toBeNull();
        expect(listCall).not.toHaveBeenCalled();
    });

    // First among the opening cases on purpose: the type store keeps the table it has read, so only before any read can one fail.
    it('event types that cannot be read are a failed list: the error state, no rows, and the list is not asked', async () => {
        mocks.api.get_transaction_types_api_v1_transactions_types_get.mockRejectedValueOnce(new Error('boom'));
        serve([item(11, 'unique')]);
        mount();
        await listed();

        expect(screen.getByTestId('event-reconciliation-error')).toBeInTheDocument();
        expect(row(11), 'no row is drawn without the table that names its events').toBeNull();
        expect(listCall).not.toHaveBeenCalled();
    });

    it('loads when opened and shows the loading state until the list arrives', async () => {
        const gate = deferred<ServerItem[]>();
        listCall.mockReturnValueOnce(gate.promise as never);
        mount();

        await waitFor(() => expect(screen.getByTestId('event-reconciliation-modal')).toBeInTheDocument());
        expect(screen.getByTestId('event-reconciliation-loading')).toBeInTheDocument();
        expect(screen.queryByTestId('event-reconciliation-empty'), 'not «empty» before the answer').toBeNull();
        expect(listCall).toHaveBeenCalledTimes(1);

        gate.resolve([item(11, 'unique')]);
        await listed();
        expect(row(11)).not.toBeNull();
    });

    it('no rows: the empty state, no row and no link-all', async () => {
        serve([]);
        mount();
        await listed();

        expect(screen.getByTestId('event-reconciliation-empty')).toBeInTheDocument();
        expect(screen.queryByTestId('event-reconciliation-error')).toBeNull();
        const all = screen.queryByTestId('event-reconciliation-group-unique-all') as HTMLButtonElement | null;
        expect(all === null || all.disabled, 'link all has nothing to link').toBe(true);
    });

    it('a failed load shows the error state and no rows', async () => {
        listCall.mockRejectedValue(new Error('boom'));
        mount();
        await listed();

        expect(screen.getByTestId('event-reconciliation-error')).toBeInTheDocument();
        expect(screen.queryByTestId('event-reconciliation-empty'), 'a failure is not «nothing to do»').toBeNull();
    });

    it('hands its filters to the load', async () => {
        serve([]);
        mount({filters: {brokerId: 3, assetId: 7}});
        await listed();

        expect(listCall).toHaveBeenCalledWith({queries: {broker_id: 3, asset_id: 7}});
    });

    it('without filters it asks for everything the caller may link', async () => {
        serve([]);
        mount();
        await listed();

        const config = listCall.mock.calls[0]?.[0] as {queries?: unknown} | undefined;
        expect(config === undefined || !('queries' in config)).toBe(true);
    });
});

describe('EventReconciliationModal — the rows', () => {
    it('one row per transaction, with its status and candidate count; a link button on the unique rows only', async () => {
        serve([item(11, 'unique'), item(12, 'none'), item(13, 'several')]);
        mount();
        await listed();

        expect(row(11)).toHaveAttribute('data-status', 'unique');
        expect(row(11)).toHaveAttribute('data-candidate-count', '1');
        expect(row(12)).toHaveAttribute('data-status', 'none');
        expect(row(12)).toHaveAttribute('data-candidate-count', '0');
        expect(row(13)).toHaveAttribute('data-status', 'several');
        expect(row(13)).toHaveAttribute('data-candidate-count', '2');

        expect(linkButton(11), 'the unique row offers the link').not.toBeNull();
        expect(linkButton(12), 'nothing to link on a none row').toBeNull();
        expect(linkButton(13), 'a several row is never guessed: no link button').toBeNull();
        expect(screen.queryByTestId('event-reconciliation-empty')).toBeNull();
    });

    it('link-all is available when there is a unique row', async () => {
        serve([item(11, 'unique'), item(12, 'none')]);
        mount();
        await listed();

        const all = screen.getByTestId('event-reconciliation-group-unique-all') as HTMLButtonElement;
        expect(all).toBeEnabled();
    });

    it('link-all is absent or disabled when no row is unique', async () => {
        serve([item(12, 'none'), item(13, 'several')]);
        mount();
        await listed();

        const all = screen.queryByTestId('event-reconciliation-group-unique-all') as HTMLButtonElement | null;
        expect(all === null || all.disabled).toBe(true);
        expect(row(12)).not.toBeNull();
        expect(row(13)).not.toBeNull();
    });
});

describe('EventReconciliationModal — the movement column', () => {
    it('is wide enough, on a phone too, for a six-figure amount with its flag and currency: the user cannot resize it', async () => {
        serve([item(11, 'unique')]);
        mount();
        await listed();

        const header = screen.getByTestId('dt-header-movement');
        expect([header.style.width, header.style.minWidth]).toEqual(['200px', '200px']);
    });
});

describe('EventReconciliationModal — linking one row', () => {
    it('sends ONE commit with that transaction and its only candidate, removes the row, keeps the others and calls onlinked', async () => {
        serve([item(11, 'unique', [501]), item(12, 'unique', [502]), item(13, 'several')]);
        const {onlinked} = mount();
        await listed();

        await fireEvent.click(linkButton(11) as HTMLButtonElement);

        await waitFor(() => expect(row(11)).toBeNull());
        expect(commitCall).toHaveBeenCalledTimes(1);
        expect(commitCall).toHaveBeenCalledWith({updates: [{id: 11, asset_event_id: 501}]});
        expect(onlinked).toHaveBeenCalled();
        // The others are untouched, and still linkable.
        expect(row(12)).toHaveAttribute('data-status', 'unique');
        expect(row(13)).toHaveAttribute('data-status', 'several');
        expect(linkButton(12)).not.toBeNull();
        expect(screen.queryByTestId('event-reconciliation-error')).toBeNull();
    });

    it('linking the last row leaves the list empty', async () => {
        serve([item(11, 'unique', [501])]);
        mount();
        await listed();

        await fireEvent.click(linkButton(11) as HTMLButtonElement);

        await waitFor(() => expect(screen.queryByTestId('event-reconciliation-empty')).not.toBeNull());
        expect(row(11)).toBeNull();
    });

    it('a second click while the commit is pending sends no second commit', async () => {
        serve([item(11, 'unique', [501])]);
        const gate = deferred();
        commitCall.mockReturnValueOnce(gate.promise as never);
        mount();
        await listed();

        const button = linkButton(11) as HTMLButtonElement;
        await fireEvent.click(button);
        await fireEvent.click(button);

        expect(commitCall).toHaveBeenCalledTimes(1);
        gate.resolve({committed: true, issues: [], results: []});
        await waitFor(() => expect(row(11)).toBeNull());
        expect(commitCall).toHaveBeenCalledTimes(1);
    });

    it('a commit that reports issues links nothing: the row stays, the error shows, onlinked is not called', async () => {
        serve([item(11, 'unique', [501]), item(12, 'unique', [502])]);
        commitCall.mockResolvedValueOnce({committed: false, issues: [{operation: 'update', index: 0, error: 'cannot link', code: 'event_asset_mismatch'}]});
        const {onlinked} = mount();
        await listed();

        await fireEvent.click(linkButton(11) as HTMLButtonElement);

        await waitFor(() => expect(screen.queryByTestId('event-reconciliation-error')).not.toBeNull());
        expect(row(11)).not.toBeNull();
        expect(row(12)).not.toBeNull();
        expect(linkButton(11), 'the user may try again').not.toBeNull();
        expect(onlinked).not.toHaveBeenCalled();
    });

    it('a commit that fails on the network links nothing either', async () => {
        serve([item(11, 'unique', [501])]);
        commitCall.mockRejectedValueOnce(Object.assign(new Error('Network Error'), {response: undefined}));
        const {onlinked} = mount();
        await listed();

        await fireEvent.click(linkButton(11) as HTMLButtonElement);

        await waitFor(() => expect(screen.queryByTestId('event-reconciliation-error')).not.toBeNull());
        expect(row(11)).not.toBeNull();
        expect(onlinked).not.toHaveBeenCalled();
    });

    it('after a refusal, a retry that succeeds links the row and clears the error', async () => {
        serve([item(11, 'unique', [501])]);
        commitCall.mockResolvedValueOnce({committed: false, issues: [{operation: 'update', index: 0, error: 'cannot link', code: 'x'}]});
        const {onlinked} = mount();
        await listed();
        await fireEvent.click(linkButton(11) as HTMLButtonElement);
        await waitFor(() => expect(screen.queryByTestId('event-reconciliation-error')).not.toBeNull());

        await fireEvent.click(linkButton(11) as HTMLButtonElement);

        await waitFor(() => expect(row(11)).toBeNull());
        expect(screen.queryByTestId('event-reconciliation-error')).toBeNull();
        expect(onlinked).toHaveBeenCalled();
        expect(commitCall).toHaveBeenCalledTimes(2);
    });
});

describe('EventReconciliationModal — linking all', () => {
    it('sends ONE commit with every unique row and nothing for the none and several rows; those stay', async () => {
        serve([item(11, 'unique', [501]), item(12, 'none'), item(13, 'several'), item(14, 'unique', [504])]);
        const {onlinked} = mount();
        await listed();

        await fireEvent.click(screen.getByTestId('event-reconciliation-group-unique-all'));

        await waitFor(() => expect(row(11)).toBeNull());
        expect(row(14)).toBeNull();
        expect(commitCall).toHaveBeenCalledTimes(1);
        expect(commitCall).toHaveBeenCalledWith({
            updates: [
                {id: 11, asset_event_id: 501},
                {id: 14, asset_event_id: 504},
            ],
        });
        expect(row(12)).toHaveAttribute('data-status', 'none');
        expect(row(13)).toHaveAttribute('data-status', 'several');
        expect(onlinked).toHaveBeenCalled();
        const all = screen.queryByTestId('event-reconciliation-group-unique-all') as HTMLButtonElement | null;
        expect(all === null || all.disabled, 'nothing unique is left to link').toBe(true);
    });

    it('a refusal links nothing: every row stays, the error shows, onlinked is not called', async () => {
        serve([item(11, 'unique', [501]), item(14, 'unique', [504])]);
        commitCall.mockResolvedValueOnce({committed: false, issues: [{operation: 'update', index: 1, error: 'cannot link', code: 'event_asset_mismatch'}]});
        const {onlinked} = mount();
        await listed();

        await fireEvent.click(screen.getByTestId('event-reconciliation-group-unique-all'));

        await waitFor(() => expect(screen.queryByTestId('event-reconciliation-error')).not.toBeNull());
        expect(row(11)).not.toBeNull();
        expect(row(14)).not.toBeNull();
        expect(commitCall, 'atomic: one request, no row-by-row retry behind the user’s back').toHaveBeenCalledTimes(1);
        expect(onlinked).not.toHaveBeenCalled();
    });
});

describe('EventReconciliationModal — closing', () => {
    it('the close button calls onclose, closes the modal and sends nothing', async () => {
        serve([item(11, 'unique', [501])]);
        const {onclose, onlinked} = mount();
        await listed();

        await fireEvent.click(screen.getByTestId('event-reconciliation-close'));

        expect(onclose).toHaveBeenCalledTimes(1);
        await waitFor(() => expect(screen.queryByTestId('event-reconciliation-modal')).toBeNull());
        expect(commitCall).not.toHaveBeenCalled();
        expect(onlinked).not.toHaveBeenCalled();
    });
});

// ---------------------------------------------------------------------------
// FB-19: the event named with its emoji, the creation of the missing event
// ---------------------------------------------------------------------------

describe('EventReconciliationModal — the event and the creation of the missing one (FB-19)', () => {
    beforeEach(() => {
        mergeAssets([{id: 7, display_name: 'Acme Corp', currency: 'USD', active: true}]);
        createEventsCall.mockReset();
        createEventsCall.mockImplementation(async () => {
            // The server now holds the event: the row that missed it has its one candidate.
            pending = pending.map((entry) => (entry.status === 'none' ? {...entry, status: 'unique' as const, candidates: [candidate(entry.transaction_id + 1000)]} : entry));
            return {results: []};
        });
    });

    it('an interest with no event yet names the two events it may become, as an adjustment names its two', async () => {
        serve([{...item(12, 'none'), type: 'INTEREST'}]);
        mount();
        await listed();

        const cell = row(12)!.closest('tr')!.querySelector('[data-event-type]') as HTMLElement;
        await waitFor(() => expect(cell.textContent).toContain(get(translate)('assetDetail.eventType.MATURITY_SETTLEMENT')));
        expect(cell.textContent).toContain(get(translate)('assetDetail.eventType.INTEREST'));
        expect(cell.textContent).toContain(get(translate)('transactions.reconcile.or'));
    });

    it('names the event with its emoji and its name in the interface language, never the code alone', async () => {
        serve([item(11, 'unique'), {...item(12, 'none'), type: 'INTEREST'}]);
        mount();
        await listed();

        const dividend = row(11)!.closest('tr')!.querySelector('[data-event-type]') as HTMLElement;
        const interest = row(12)!.closest('tr')!.querySelector('[data-event-type]') as HTMLElement;
        expect(dividend.dataset.eventType).toBe('DIVIDEND');
        expect(dividend.textContent).toContain(get(translate)('assetDetail.eventType.DIVIDEND'));
        expect(interest.dataset.eventType).toBe('INTEREST');
        expect(interest.textContent).toContain(get(translate)('assetDetail.eventType.INTEREST'));
        expect(dividend.textContent!.trim().length, 'an emoji comes before the name').toBeGreaterThan(get(translate)('assetDetail.eventType.DIVIDEND').length);
    });

    it('a row with no event offers «Create event»; a unique row offers «Link», a several row neither', async () => {
        serve([item(11, 'unique'), item(12, 'none'), item(13, 'several')]);
        mount();
        await listed();

        expect(screen.queryByTestId('event-reconciliation-create-12')).not.toBeNull();
        expect(screen.queryByTestId('event-reconciliation-link-12')).toBeNull();
        expect(screen.queryByTestId('event-reconciliation-create-11')).toBeNull();
        expect(screen.queryByTestId('event-reconciliation-link-11')).not.toBeNull();
        expect(screen.queryByTestId('event-reconciliation-create-13')).toBeNull();
        expect(screen.queryByTestId('event-reconciliation-link-13')).toBeNull();
    });

    it('«Create event» on a row opens the dialog with the value suggested from the cash; Create sends ONE request, then links the row in ONE commit (81 U23)', async () => {
        serve([item(12, 'none')]);
        const {onlinked} = mount();
        await listed();

        await fireEvent.click(screen.getByTestId('event-reconciliation-create-12'));

        const amount = (await screen.findByTestId('event-reconciliation-create-amount-12')) as HTMLInputElement;
        expect(amount.value, 'the cash per unit held (PF-E1): 5.00 on 20 shares, in the asset’s currency').toBe('0.25');
        await fireEvent.click(screen.getByTestId('event-reconciliation-create-confirm'));

        await waitFor(() => expect(createEventsCall).toHaveBeenCalledTimes(1));
        expect(createEventsCall).toHaveBeenCalledWith([{asset_id: 7, mode: 'create', events: [{date: '2025-03-04', type: 'DIVIDEND', value: {code: 'USD', amount: '0.25'}}]}]);
        await waitFor(() => expect(screen.queryByTestId('event-reconciliation-create-modal')).toBeNull());
        await waitFor(() => expect(commitCall).toHaveBeenCalledTimes(1));
        expect(commitCall).toHaveBeenCalledWith({updates: [{id: 12, asset_event_id: 1012}]});
        await waitFor(() => expect(row(12)).toBeNull());
        expect(onlinked).toHaveBeenCalledTimes(1);
    });

    it('«Create all» links, in ONE commit, the rows it created and not the unique rows that were already listed (81 U23)', async () => {
        serve([item(11, 'unique'), item(12, 'none'), item(14, 'none')]);
        mount();
        await listed();

        await fireEvent.click(screen.getByTestId('event-reconciliation-group-none-all'));
        await fireEvent.click(await screen.findByTestId('event-reconciliation-create-confirm'));

        await waitFor(() => expect(commitCall).toHaveBeenCalledTimes(1));
        expect(commitCall).toHaveBeenCalledWith({
            updates: [
                {id: 12, asset_event_id: 1012},
                {id: 14, asset_event_id: 1014},
            ],
        });
        await waitFor(() => expect(row(12)).toBeNull());
        expect(row(14)).toBeNull();
        expect(row(11), 'a unique row nobody asked to create stays, with its own «Link»').toHaveAttribute('data-status', 'unique');
    });

    it('a created row that now has several events is not linked by guess: it stays, to be chosen (81 U23)', async () => {
        serve([item(12, 'none'), item(14, 'none')]);
        createEventsCall.mockImplementation(async () => {
            pending = pending.map((entry) => (entry.transaction_id === 12 ? {...entry, status: 'several' as const, candidates: [candidate(1012), candidate(2012)]} : {...entry, status: 'unique' as const, candidates: [candidate(entry.transaction_id + 1000)]}));
            return {results: []};
        });
        mount();
        await listed();

        await fireEvent.click(screen.getByTestId('event-reconciliation-group-none-all'));
        await fireEvent.click(await screen.findByTestId('event-reconciliation-create-confirm'));

        await waitFor(() => expect(commitCall).toHaveBeenCalledTimes(1));
        expect(commitCall).toHaveBeenCalledWith({updates: [{id: 14, asset_event_id: 1014}]});
        await waitFor(() => expect(row(14)).toBeNull());
        expect(row(12)).toHaveAttribute('data-status', 'several');
    });

    it('a refused link keeps the created events and the banner; the rows are now «With one event», to link from there (81 U23)', async () => {
        serve([item(12, 'none')]);
        commitCall.mockReset();
        commitCall.mockResolvedValue({committed: false, issues: [{code: 'X'}], results: []});
        mount();
        await listed();

        await fireEvent.click(screen.getByTestId('event-reconciliation-create-12'));
        await fireEvent.click(await screen.findByTestId('event-reconciliation-create-confirm'));

        await waitFor(() => expect(screen.getByTestId('event-reconciliation-error')).toBeInTheDocument());
        expect(createEventsCall).toHaveBeenCalledTimes(1);
        expect(row(12)).toHaveAttribute('data-status', 'unique');
        expect(linkButton(12), 'the «Link» is there again').not.toBeNull();
    });

    it('the rows that were linked leave the selection, the others stay selected (81 U23, 77 SEL-C (b))', async () => {
        serve([item(11, 'unique'), item(12, 'none')]);
        mount();
        await listed();

        await fireEvent.click(screen.getByTestId('dt-row-checkbox-11'));
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-12'));
        await fireEvent.click(await screen.findByTestId('toolbar-action-create'));
        await fireEvent.click(await screen.findByTestId('event-reconciliation-create-confirm'));

        await waitFor(() => expect(row(12)).toBeNull());
        expect(commitCall).toHaveBeenCalledWith({updates: [{id: 12, asset_event_id: 1012}]});
        expect(await screen.findByTestId('toolbar-action-link'), 'row 11 is still selected').toBeInTheDocument();
        expect(screen.queryByTestId('toolbar-action-create')).toBeNull();
    });

    // DF-8 (15/12/2026, «decimals to the maximum»): an event value has no cap on its decimal places any more, only
    // 15 significant digits and 12 integer digits. A seventh decimal, refused before, is a valid value now; the
    // sixteenth significant digit and the thirteenth integer digit are what is refused, never cut.
    it('the value can be typed over; one that is no plain amount keeps Create disabled', async () => {
        serve([item(12, 'none', [])]);
        mount();
        await listed();
        await fireEvent.click(screen.getByTestId('event-reconciliation-create-12'));
        const amount = (await screen.findByTestId('event-reconciliation-create-amount-12')) as HTMLInputElement;
        const confirm = screen.getByTestId('event-reconciliation-create-confirm') as HTMLButtonElement;

        await fireEvent.input(amount, {target: {value: '0.1234567'}});
        expect(confirm.disabled, 'DF-8: a seventh decimal is a valid event value now').toBe(false);
        await fireEvent.input(amount, {target: {value: '0.1234567890123456'}});
        expect(confirm.disabled, 'a sixteenth significant digit is refused, never cut').toBe(true);
        await fireEvent.input(amount, {target: {value: '1234567890123'}});
        expect(confirm.disabled, 'a thirteenth integer digit is refused').toBe(true);
        await fireEvent.input(amount, {target: {value: ''}});
        expect(confirm.disabled).toBe(true);
        await fireEvent.input(amount, {target: {value: '2,5'}});
        expect(confirm.disabled).toBe(false);
        await fireEvent.click(confirm);

        await waitFor(() => expect(createEventsCall).toHaveBeenCalledTimes(1));
        expect((createEventsCall.mock.calls[0][0] as Array<{events: Array<{value: {amount: string}}>}>)[0].events[0].value.amount).toBe('2.5');
    });

    it('a value the user typed stays when the assets’ cache refreshes behind the dialog', async () => {
        serve([item(12, 'none')]);
        mount();
        await listed();
        await fireEvent.click(screen.getByTestId('event-reconciliation-create-12'));
        const amount = (await screen.findByTestId('event-reconciliation-create-amount-12')) as HTMLInputElement;

        await fireEvent.input(amount, {target: {value: '2.5'}});
        mergeAssets([{id: 7, display_name: 'Acme Corp', currency: 'USD', active: true}]);
        await new Promise((resolve) => setTimeout(resolve, 0));

        expect(amount.value, 'a refresh of the cache does not write the suggestion back over the typed value').toBe('2.5');
    });

    it('a transaction with no cash in the asset’s currency has no suggestion: the user types the value', async () => {
        serve([{...item(12, 'none'), currency: 'EUR'}]);
        mount();
        await listed();

        await fireEvent.click(screen.getByTestId('event-reconciliation-create-12'));

        expect(((await screen.findByTestId('event-reconciliation-create-amount-12')) as HTMLInputElement).value).toBe('');
        expect((screen.getByTestId('event-reconciliation-create-confirm') as HTMLButtonElement).disabled).toBe(true);
    });

    it('two rows of the same asset, day and type share ONE event: one line, saying how many transactions it serves', async () => {
        serve([item(12, 'none'), item(14, 'none')]);
        mount();
        await listed();

        await fireEvent.click(screen.getByTestId('dt-row-checkbox-12'));
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-14'));
        await fireEvent.click(await screen.findByTestId('toolbar-action-create'));

        const line = await screen.findByTestId('event-reconciliation-create-row-12');
        expect(line.dataset.transactions).toBe('2');
        expect(screen.queryByTestId('event-reconciliation-create-row-14')).toBeNull();
        await fireEvent.click(screen.getByTestId('event-reconciliation-create-confirm'));
        await waitFor(() => expect(createEventsCall).toHaveBeenCalledTimes(1));
        expect((createEventsCall.mock.calls[0][0] as Array<{events: unknown[]}>)[0].events).toHaveLength(1);
    });

    // DF-8e2: the movement column is a table column, compact like the amount beside it (the developer, 15/12/2026);
    // «Copy cell» and «Copy row» copy the whole quantity, carried in `data-copy-text`.
    it('a quantity movement shows compact, the whole quantity in data-copy-text', async () => {
        serve([{...item(12, 'none'), type: 'ADJUSTMENT', currency: null, amount: '0', quantity: '0.123456789012'}]);
        mount();
        await listed();

        const line = row(12)!.closest('tr')!;
        expect(line.textContent).toContain('+0.12');
        expect(line.textContent, 'the table cell is compact, not 8 decimals').not.toContain('0.12345679');
        expect(line.querySelector('[data-copy-text]')?.getAttribute('data-copy-text')).toBe('+0.123456789012');
    });

    it('an adjustment asks its event’s type: a split or a price adjustment, a split first', async () => {
        serve([{...item(12, 'none'), type: 'ADJUSTMENT', currency: null, amount: '0', quantity: '5'}]);
        mount();
        await listed();

        await fireEvent.click(screen.getByTestId('event-reconciliation-create-12'));

        const typeSelect = await screen.findByTestId('event-reconciliation-create-type-12');
        expect(within(typeSelect).getByTestId('event-reconciliation-create-type-12-button').textContent).toContain(get(translate)('assetDetail.eventType.SPLIT'));
        await fireEvent.input(screen.getByTestId('event-reconciliation-create-amount-12'), {target: {value: '2'}});
        await fireEvent.click(screen.getByTestId('event-reconciliation-create-confirm'));
        await waitFor(() => expect(createEventsCall).toHaveBeenCalledTimes(1));
        expect((createEventsCall.mock.calls[0][0] as Array<{events: Array<{type: string}>}>)[0].events[0].type).toBe('SPLIT');
    });

    it('a refused creation keeps the dialog open with the reason and creates nothing', async () => {
        serve([item(12, 'none')]);
        createEventsCall.mockReset();
        createEventsCall.mockRejectedValue({response: {status: 400, data: {detail: {error_code: 'EVENT_TOO_MANY_DIGITS', message: 'too many', params: {events: [{date: '2025-03-04', type: 'DIVIDEND'}], max_significant_digits: 15, max_integer_digits: 12}}}}});
        mount();
        await listed();
        await fireEvent.click(screen.getByTestId('event-reconciliation-create-12'));

        await fireEvent.click(await screen.findByTestId('event-reconciliation-create-confirm'));

        await waitFor(() => expect(screen.getByTestId('event-reconciliation-create-error')).toBeInTheDocument());
        expect(screen.getByTestId('event-reconciliation-create-modal')).toBeInTheDocument();
        expect(row(12), 'the list is not read again: nothing was created').toHaveAttribute('data-status', 'none');
    });

    // SEL-0 (the developer, 19/11/2026): an action no selected row can take is not offered — lane 66's rule for «Link»
    // (`linkSelection`: hidden / disabled with its reason / on). Here each action acts on the rows of the selection that
    // can take it, so there is no disabled state: an action is there when at least one selected row can take it.
    it('a selection of rows that all miss their event offers «Create events» only', async () => {
        serve([item(12, 'none'), item(14, 'none')]);
        mount();
        await listed();

        await fireEvent.click(screen.getByTestId('dt-row-checkbox-12'));
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-14'));

        expect(await screen.findByTestId('toolbar-action-create')).toBeInTheDocument();
        expect(screen.queryByTestId('toolbar-action-link')).toBeNull();
    });

    it('a selection of rows that all have their one event offers «Link selected» only', async () => {
        serve([item(11, 'unique')]);
        mount();
        await listed();

        await fireEvent.click(screen.getByTestId('dt-row-checkbox-11'));

        expect(await screen.findByTestId('toolbar-action-link')).toBeInTheDocument();
        expect(screen.queryByTestId('toolbar-action-create')).toBeNull();
        expect(screen.queryByTestId('event-reconciliation-create-modal')).toBeNull();
    });

    it('a mixed selection offers both, each on the rows that can take it; rows with several events offer neither', async () => {
        serve([item(11, 'unique'), item(12, 'none'), item(13, 'several')]);
        mount();
        await listed();

        await fireEvent.click(screen.getByTestId('dt-row-checkbox-11'));
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-12'));
        expect(await screen.findByTestId('toolbar-action-link')).toBeInTheDocument();
        expect(screen.getByTestId('toolbar-action-create')).toBeInTheDocument();

        await fireEvent.click(screen.getByTestId('dt-row-checkbox-11'));
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-12'));
        await waitFor(() => expect(screen.queryByTestId('toolbar-action-create')).toBeNull());
        expect(screen.queryByTestId('toolbar-action-link')).toBeNull();
        // 77 SEL-C (Q-SEL-4): a row with several events takes no checkbox, so it never enters the selection.
        expect(screen.queryByTestId('dt-row-checkbox-13')).toBeNull();
    });

    it('«Create events» on a mixed selection opens the dialog for the rows that miss their event only', async () => {
        serve([item(11, 'unique'), item(12, 'none')]);
        mount();
        await listed();

        await fireEvent.click(screen.getByTestId('dt-row-checkbox-11'));
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-12'));
        await fireEvent.click(await screen.findByTestId('toolbar-action-create'));

        expect(await screen.findByTestId('event-reconciliation-create-row-12')).toBeInTheDocument();
        expect(screen.queryByTestId('event-reconciliation-create-row-11')).toBeNull();
    });

    it('«Link selected» links the unique rows of the selection in ONE commit and leaves the others', async () => {
        serve([item(11, 'unique', [501]), item(12, 'none'), item(15, 'unique', [505])]);
        const {onlinked} = mount();
        await listed();

        await fireEvent.click(screen.getByTestId('dt-row-checkbox-11'));
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-12'));
        await fireEvent.click(await screen.findByTestId('toolbar-action-link'));

        await waitFor(() => expect(commitCall).toHaveBeenCalledTimes(1));
        expect(commitCall).toHaveBeenCalledWith({updates: [{id: 11, asset_event_id: 501}]});
        await waitFor(() => expect(row(11)).toBeNull());
        expect(row(12)).not.toBeNull();
        expect(row(15), 'a unique row that was not selected stays').not.toBeNull();
        expect(onlinked).toHaveBeenCalledTimes(1);
    });
});

/**
 * 77 SEL-C — the A4 window (the developer's Q-SEL-1…5, Q-SEL-14…16; the designer's answers of 20/11).
 *   - One table per status, under its own header (`event-reconciliation-group-<status>`, `data-count`); a group with no row
 *     is not drawn. The rows with several events take no checkbox.
 *   - Each group's «all» says how many rows it takes (`event-reconciliation-group-<status>-all-count`).
 *   - One selection covers the two selectable tables: the bar's actions say how many rows each takes, the × clears both.
 *   - Linking rows keeps the rest of the selection.
 *   - «Choose event» lists the candidates (nothing chosen to start, the source of each), links the chosen one in ONE
 *     commit; a refusal keeps the small window open and links nothing.
 */
describe('EventReconciliationModal — the A4 window (77 SEL-C)', () => {
    const group = (status: string) => screen.queryByTestId(`event-reconciliation-group-${status}`);

    it('one table per status, each with its count; a group with no row is not drawn; several rows take no checkbox', async () => {
        serve([item(11, 'unique'), item(14, 'unique'), item(13, 'several')]);
        mount();
        await listed();

        expect(group('unique')).toHaveAttribute('data-count', '2');
        expect(group('several')).toHaveAttribute('data-count', '1');
        expect(group('none'), 'no row without an event: no group').toBeNull();
        expect(within(screen.getByTestId('event-reconciliation-table-unique')).getByTestId('event-reconciliation-row-11')).toBeInTheDocument();
        expect(within(screen.getByTestId('event-reconciliation-table-several')).getByTestId('event-reconciliation-row-13')).toBeInTheDocument();
        expect(screen.getByTestId('dt-row-checkbox-11')).toBeInTheDocument();
        expect(screen.queryByTestId('dt-row-checkbox-13')).toBeNull();
        expect(screen.getByTestId('event-reconciliation-choose-13')).toBeInTheDocument();
    });

    it('each group’s «all» says how many rows it takes', async () => {
        serve([item(11, 'unique'), item(14, 'unique'), item(12, 'none')]);
        mount();
        await listed();

        expect(screen.getByTestId('event-reconciliation-group-unique-all-count').textContent?.trim()).toBe('2');
        expect(screen.getByTestId('event-reconciliation-group-none-all-count').textContent?.trim()).toBe('1');
    });

    it('«Create all» opens the creation for the rows of its group', async () => {
        serve([item(11, 'unique'), item(12, 'none'), item(16, 'none')]);
        mount();
        await listed();

        await fireEvent.click(screen.getByTestId('event-reconciliation-group-none-all'));

        expect(await screen.findByTestId('event-reconciliation-create-modal')).toBeInTheDocument();
        expect(screen.queryByTestId('event-reconciliation-create-row-11')).toBeNull();
    });

    it('one selection over the two tables: each action says how many rows it takes, and the × clears both', async () => {
        serve([item(11, 'unique'), item(14, 'unique'), item(12, 'none')]);
        mount();
        await listed();

        await fireEvent.click(screen.getByTestId('dt-row-checkbox-11'));
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-14'));
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-12'));

        const bar = await screen.findByTestId('selection-toolbar');
        expect(bar).toHaveAttribute('data-selected-count', '3');
        expect(screen.getByTestId('toolbar-action-link-count').textContent?.trim()).toBe('2');
        expect(screen.getByTestId('toolbar-action-create-count').textContent?.trim()).toBe('1');

        await fireEvent.click(screen.getByTestId('selection-toolbar-clear'));
        await waitFor(() => expect(screen.queryByTestId('selection-toolbar')).toBeNull());
        expect(screen.getByTestId('dt-row-checkbox-11')).toHaveAttribute('data-state', 'unchecked');
        expect(screen.getByTestId('dt-row-checkbox-12')).toHaveAttribute('data-state', 'unchecked');
    });

    it('linking from the bar takes its rows out; the rest of the selection stays, ready for the next step (designer (b))', async () => {
        serve([item(11, 'unique', [501]), item(12, 'none')]);
        mount();
        await listed();

        await fireEvent.click(screen.getByTestId('dt-row-checkbox-11'));
        await fireEvent.click(screen.getByTestId('dt-row-checkbox-12'));
        await fireEvent.click(await screen.findByTestId('toolbar-action-link'));

        await waitFor(() => expect(row(11)).toBeNull());
        const bar = screen.getByTestId('selection-toolbar');
        expect(bar).toHaveAttribute('data-selected-count', '1');
        expect(screen.getByTestId('dt-row-checkbox-12')).toHaveAttribute('data-state', 'checked');
        expect(screen.getByTestId('toolbar-action-create-count').textContent?.trim()).toBe('1');
        expect(screen.queryByTestId('toolbar-action-link')).toBeNull();
    });

    // 85 BTN-4: the row's control is the standard Button, so its name is the accessible name (`label`), whether the word
    // shows (above 640 px) or only the icon does (the window's `phone`, `display="icon"`, where Button writes it as
    // `aria-label`). A word in view that equals the label publishes no `aria-label`: the name is read, not the attribute.
    // jsdom has no media queries, so the phone half answers the window's own `(max-width: 639px)` with a stub.
    it.each(['desktop', 'phone'] as const)('the row’s button is named by its word, even where only the icon shows (%s)', async (width) => {
        const original = window.matchMedia;
        if (width === 'phone') {
            window.matchMedia = ((query: string) => ({matches: query === '(max-width: 639px)', media: query, onchange: null, addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {}, dispatchEvent: () => false})) as unknown as typeof window.matchMedia;
        }
        try {
            serve([item(11, 'unique'), item(12, 'none'), item(13, 'several')]);
            mount();
            await listed();

            const named: Array<[string, string]> = [
                ['event-reconciliation-link-11', 'transactions.reconcile.link'],
                ['event-reconciliation-create-12', 'transactions.reconcile.createOne'],
                ['event-reconciliation-choose-13', 'transactions.reconcile.choose'],
            ];
            for (const [id, key] of named) {
                const name = get(translate)(key);
                expect(name, `${key} is not named by its code`).not.toMatch(/^transactions\./);
                const button = screen.getByTestId(id);
                expect(button, `${id} is named by its word`).toHaveAccessibleName(name);
                if (width === 'phone') {
                    expect(button.querySelector('[data-lf-word]'), `${id}: on a phone only the icon shows`).toBeNull();
                    expect(button, `${id}: so the name is written as aria-label`).toHaveAttribute('aria-label', name);
                } else {
                    expect(button.querySelector('[data-lf-word]')?.textContent?.trim(), `${id}: the word shows`).toBe(name);
                }
            }
        } finally {
            window.matchMedia = original;
        }
    });

    describe('«Choose event»', () => {
        function several() {
            const one = {...candidate(701), is_auto: true, value: '0.2449'};
            const two = {...candidate(702), is_auto: false, value: '0.2451'};
            return {...item(13, 'several'), candidates: [one, two]};
        }

        it('lists the candidates with their source; nothing is chosen, so «Link» is off until one is', async () => {
            serve([several()]);
            mount();
            await listed();

            await fireEvent.click(screen.getByTestId('event-reconciliation-choose-13'));
            const modal = await screen.findByTestId('event-reconciliation-choose-modal');
            expect(within(modal).getByTestId('event-reconciliation-choose-option-701')).toHaveAttribute('data-source', 'auto');
            expect(within(modal).getByTestId('event-reconciliation-choose-option-702')).toHaveAttribute('data-source', 'manual');
            expect(within(modal).getByTestId('event-reconciliation-choose-option-701').textContent).toMatch(/0[.,]2449/);
            expect(within(modal).getByTestId('event-reconciliation-choose-option-702').textContent).toMatch(/0[.,]2451/);
            expect(within(modal).getByTestId('event-reconciliation-choose-confirm')).toBeDisabled();
        });

        it('links the chosen event in ONE commit: the row leaves the list and the page is told', async () => {
            serve([several(), item(11, 'unique')]);
            const {onlinked} = mount();
            await listed();

            await fireEvent.click(screen.getByTestId('event-reconciliation-choose-13'));
            const modal = await screen.findByTestId('event-reconciliation-choose-modal');
            await fireEvent.click(within(modal).getByTestId('event-reconciliation-choose-option-702').querySelector('input')!);
            await fireEvent.click(within(modal).getByTestId('event-reconciliation-choose-confirm'));

            await waitFor(() => expect(commitCall).toHaveBeenCalledWith({updates: [{id: 13, asset_event_id: 702}]}));
            await waitFor(() => expect(screen.queryByTestId('event-reconciliation-choose-modal')).toBeNull());
            await waitFor(() => expect(row(13)).toBeNull());
            expect(row(11)).not.toBeNull();
            expect(onlinked).toHaveBeenCalledTimes(1);
        });

        it("choosing on a «several» row leaves the other groups' selection as it is (designer (b))", async () => {
            serve([several(), item(11, 'unique'), item(12, 'none')]);
            mount();
            await listed();

            await fireEvent.click(screen.getByTestId('dt-row-checkbox-11'));
            await fireEvent.click(screen.getByTestId('dt-row-checkbox-12'));
            await fireEvent.click(screen.getByTestId('event-reconciliation-choose-13'));
            const modal = await screen.findByTestId('event-reconciliation-choose-modal');
            await fireEvent.click(within(modal).getByTestId('event-reconciliation-choose-option-701').querySelector('input')!);
            await fireEvent.click(within(modal).getByTestId('event-reconciliation-choose-confirm'));

            await waitFor(() => expect(row(13)).toBeNull());
            expect(screen.getByTestId('dt-row-checkbox-11')).toHaveAttribute('data-state', 'checked');
            expect(screen.getByTestId('dt-row-checkbox-12')).toHaveAttribute('data-state', 'checked');
            expect(screen.getByTestId('selection-toolbar')).toHaveAttribute('data-selected-count', '2');
        });

        it('a refusal links nothing: the small window stays open and says so', async () => {
            serve([several()]);
            commitCall.mockResolvedValueOnce({committed: false, issues: [{operation: 'update', index: 0, error: 'cannot link', code: 'event_asset_mismatch'}]});
            const {onlinked} = mount();
            await listed();

            await fireEvent.click(screen.getByTestId('event-reconciliation-choose-13'));
            const modal = await screen.findByTestId('event-reconciliation-choose-modal');
            await fireEvent.click(within(modal).getByTestId('event-reconciliation-choose-option-701').querySelector('input')!);
            await fireEvent.click(within(modal).getByTestId('event-reconciliation-choose-confirm'));

            expect(await within(modal).findByTestId('event-reconciliation-choose-error')).toBeInTheDocument();
            expect(screen.getByTestId('event-reconciliation-choose-modal')).toBeInTheDocument();
            expect(row(13)).not.toBeNull();
            expect(onlinked).not.toHaveBeenCalled();
        });
    });
});
