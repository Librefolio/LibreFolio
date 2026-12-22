// @vitest-environment jsdom
/**
 * AssetEventPicker — what could not be read is said, never shown as if there were nothing.
 *
 * The list says it could not load, keeps «no linked event» selectable, and asks again the next time it is opened. The
 * linked event is read by its id, at any distance from the transaction's date, and the closed field says where that read
 * stands: reading, failed, or no such event. Only the newest read counts. The network is two local spies and nothing
 * asserts a translated text.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {tick} from 'svelte';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {axiosFailure, watchConsole} from '$test/consoleSecrets';
import {zodiosApi} from '$lib/api';
import {notifyPortfolioMutation} from '$lib/stores/portfolio/portfolioMutation';

vi.mock('$lib/api', () => ({
    zodiosApi: {query_events_bulk_api_v1_assets_events_query_post: vi.fn(), get_events_by_ids_api_v1_assets_events_get: vi.fn()},
    ApiError: class ApiError extends Error {},
    axiosInstance: {},
}));

import AssetEventPicker from './AssetEventPicker.svelte';

const query = vi.mocked(zodiosApi.query_events_bulk_api_v1_assets_events_query_post);
const byId = vi.mocked(zodiosApi.get_events_by_ids_api_v1_assets_events_get);
const TX_DATE = '2024-06-10';
const EVENT = {id: 5, date: TX_DATE, type: 'DIVIDEND', value: {amount: '1', code: 'EUR'}, notes: 'first-read'};

const answer = (events: object[]) => ({items: [{events}]}) as never;
const refused = () => Object.assign(new Error('refused'), {isAxiosError: true});

/** A request the test answers when it chooses to. */
function pending() {
    let resolve!: (value: unknown) => void;
    let reject!: (reason: unknown) => void;
    const promise = new Promise((res, rej) => {
        resolve = res;
        reject = rej;
    });
    return {promise, resolve, reject};
}

function mount(value: number | null = null) {
    const onChange = vi.fn();
    const view = render(AssetEventPicker, {props: {assetId: 7, txDate: TX_DATE, value, onChange}});
    return {onChange, view};
}

const trigger = () => screen.getByTestId('tx-form-event-picker-trigger');
const dropdown = () => screen.getByTestId('tx-form-event-picker-dropdown');
const notice = () => screen.queryByTestId('tx-form-event-picker-error');
/** The choices the open list offers: its buttons. «No linked event» is the first. */
const choices = () => [...dropdown().querySelectorAll('button')];
/** What the closed field says when the linked event could not be read. */
const unread = () => screen.queryByTestId('tx-form-event-picker-unread');

/** Waits until the reads so far have been answered and drawn. */
async function asked(times: number) {
    await waitFor(() => expect(query).toHaveBeenCalledTimes(times));
    await tick();
}

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    query.mockReset();
    byId.mockReset();
    byId.mockResolvedValue({items: []} as never);
    globalThis.localStorage?.removeItem?.('librefolio-event-picker-days');
    vi.spyOn(console, 'error').mockImplementation(() => {});
});

afterEach(() => {
    cleanup();
    vi.useRealTimers();
    vi.restoreAllMocks();
});

describe('AssetEventPicker — a failed read', () => {
    it('says so in the list, with «no linked event» still selectable', async () => {
        query.mockRejectedValue(refused());
        const {onChange} = mount();
        await asked(1);
        await fireEvent.click(trigger());

        expect(notice()).toBeInTheDocument();
        await fireEvent.click(choices()[0]);
        expect(onChange).toHaveBeenCalledExactlyOnceWith(null);
    });

    it('says so also when an event is already linked', async () => {
        query.mockRejectedValue(refused());
        const {onChange} = mount(999);
        await waitFor(() => expect(query).toHaveBeenCalled());
        await fireEvent.click(trigger());

        await waitFor(() => expect(notice()).toBeInTheDocument());
        await fireEvent.click(choices()[0]);
        expect(onChange).toHaveBeenCalledExactlyOnceWith(null);
    });

    it('asks again when the list is opened again, and the notice goes with a good answer', async () => {
        query.mockRejectedValueOnce(refused()).mockResolvedValue(answer([EVENT]));
        mount();
        await asked(1);

        await fireEvent.click(trigger());
        await asked(2);

        await waitFor(() => expect(choices()).toHaveLength(2));
        expect(notice()).not.toBeInTheDocument();
    });

    it('shows the events at the second opening, once the server is back', async () => {
        query
            .mockRejectedValueOnce(refused())
            .mockRejectedValueOnce(refused())
            .mockResolvedValue(answer([EVENT]));
        mount();
        await asked(1);
        await fireEvent.click(trigger());
        await asked(2);
        await waitFor(() => expect(notice()).toBeInTheDocument());

        await fireEvent.click(trigger());
        await fireEvent.click(trigger());

        await waitFor(() => expect(choices()).toHaveLength(2));
        expect(notice()).not.toBeInTheDocument();
    });

    it('does not ask again by itself', async () => {
        vi.useFakeTimers();
        query.mockRejectedValue(refused());
        mount();
        // Well past the wait before a read, several times over: a read that fed itself would show here.
        await vi.advanceTimersByTimeAsync(5_000);

        expect(query).toHaveBeenCalledTimes(1);
    });

    it('adds no console line of its own for an API error: the client writes it', async () => {
        const watch = watchConsole();
        query.mockRejectedValue(axiosFailure(500, {detail: 'invented'}, undefined));
        byId.mockRejectedValue(axiosFailure(500, {detail: 'invented'}, undefined));
        mount(999);
        await waitFor(() => expect(unread()).toBeInTheDocument());
        await fireEvent.click(trigger());

        await waitFor(() => expect(notice()).toBeInTheDocument());
        expect(watch.calls()).toEqual([]);
    });

    it('keeps waiting for the newer read when an older one fails', async () => {
        const older = pending();
        const newer = pending();
        query.mockReturnValueOnce(older.promise as never).mockReturnValueOnce(newer.promise as never);
        const {view} = mount();
        await asked(1);
        await view.rerender({txDate: '2024-06-11'});
        await asked(2);
        await fireEvent.click(trigger());

        older.reject(refused());
        await older.promise.catch(() => undefined);
        await tick();

        // Still reading: no choice and no notice.
        expect(choices()).toHaveLength(0);
        expect(notice()).not.toBeInTheDocument();

        newer.resolve(answer([EVENT]));
        await waitFor(() => expect(choices()).toHaveLength(2));
    });

    it.each([
        ['fails', (request: ReturnType<typeof pending>) => request.reject(refused())],
        ['succeeds', (request: ReturnType<typeof pending>) => request.resolve(answer([]))],
    ])('ignores an older read that %s after a newer one has answered', async (_name, settleOlder) => {
        const older = pending();
        query.mockReturnValueOnce(older.promise as never).mockResolvedValue(answer([EVENT]));
        const {view} = mount();
        await asked(1);
        await view.rerender({txDate: '2024-06-11'});
        await asked(2);
        await fireEvent.click(trigger());
        await waitFor(() => expect(choices()).toHaveLength(2));

        settleOlder(older);
        await older.promise.catch(() => undefined);
        await tick();

        expect(choices()).toHaveLength(2);
        expect(notice()).not.toBeInTheDocument();
    });
});

/**
 * The list only holds the days around the transaction's date; the linked event is read by its id. Both spies answer from
 * one set of events, as the server does: an unknown id answers no group at all.
 */
describe('AssetEventPicker — the linked event', () => {
    type Stored = {id: number; date: string; type: string; value: {amount: string; code: string}; notes: string};
    const event = (id: number, date: string, notes: string): Stored => ({id, date, type: 'DIVIDEND', value: {amount: '1', code: 'EUR'}, notes});
    const byIdAnswer = (events: Stored[], errors: string[] = []) => ({items: [{asset_id: 7, events, errors}]}) as never;
    let stored: Stored[];

    beforeEach(() => {
        stored = [];
        query.mockImplementation(((body: Array<{date_range: {start: string; end: string}}>) => {
            const {start, end} = body[0].date_range;
            return Promise.resolve(answer(stored.filter((e) => e.date >= start && e.date <= end)));
        }) as never);
        byId.mockImplementation((async ({queries}: {queries: {ids: number[]}}) => {
            const found = stored.filter((e) => queries.ids.includes(e.id));
            return found.length ? byIdAnswer(found) : {items: []};
        }) as never);
    });

    function mountLinked(value: number, txDate: string = TX_DATE) {
        const onChange = vi.fn();
        const view = render(AssetEventPicker, {props: {assetId: 7, txDate, value, onChange}});
        return {onChange, view};
    }

    /** What the closed field says while it has no event to show. */
    const phase = (name: 'loading' | 'unread' | 'gone') => screen.queryByTestId(`tx-form-event-picker-${name}`);
    const reads = () => byId.mock.calls.length;
    /** A transaction's date far from every event below, as the old window saw it. */
    const FAR = event(1, '2025-03-15', 'far-away');

    it('is shown however far its date is from the transaction', async () => {
        stored = [FAR];
        mountLinked(1, '2024-01-10');

        await waitFor(() => expect(trigger()).toHaveTextContent('far-away'));
        expect(byId).toHaveBeenCalledWith({queries: {ids: [1]}});
    });

    it('says it is reading until the read answers', async () => {
        const request = pending();
        byId.mockReturnValue(request.promise as never);
        mountLinked(1);

        expect(phase('loading')).toBeInTheDocument();
        await asked(1);
        expect(phase('loading')).toBeInTheDocument();

        request.resolve(byIdAnswer([FAR]));
        await waitFor(() => expect(trigger()).toHaveTextContent('far-away'));
        expect(phase('loading')).not.toBeInTheDocument();
    });

    it('is read without a date of the transaction', async () => {
        stored = [FAR];
        mountLinked(1, '');

        await waitFor(() => expect(trigger()).toHaveTextContent('far-away'));
        expect(query).not.toHaveBeenCalled();
    });

    it('says the event no longer exists, and leaves the value alone', async () => {
        const {onChange} = mountLinked(1);

        await waitFor(() => expect(phase('gone')).toBeInTheDocument());
        expect(phase('loading')).not.toBeInTheDocument();
        expect(onChange).not.toHaveBeenCalled();
    });

    it('says it is gone once an edit has removed it', async () => {
        stored = [FAR];
        mountLinked(1);
        await waitFor(() => expect(trigger()).toHaveTextContent('far-away'));

        stored = [];
        notifyPortfolioMutation('POST', '/api/v1/assets/events');

        await waitFor(() => expect(phase('gone')).toBeInTheDocument());
        expect(trigger()).not.toHaveTextContent('far-away');
    });

    it.each([
        ['with a date', TX_DATE],
        ['without a date', ''],
    ])('is read again after an edit, %s', async (_name, txDate) => {
        stored = [event(1, '2023-10-01', 'before-the-edit')];
        mountLinked(1, txDate);
        await waitFor(() => expect(trigger()).toHaveTextContent('before-the-edit'));

        stored = [event(1, '2023-10-01', 'after-the-edit')];
        notifyPortfolioMutation('POST', '/api/v1/assets/events');

        await waitFor(() => expect(trigger()).toHaveTextContent('after-the-edit'));
    });

    it('stays on the field when a later read of it fails', async () => {
        stored = [FAR];
        mountLinked(1, '');
        await waitFor(() => expect(trigger()).toHaveTextContent('far-away'));
        const before = reads();

        byId.mockRejectedValue(refused());
        notifyPortfolioMutation('POST', '/api/v1/assets/events');
        await waitFor(() => expect(reads()).toBeGreaterThan(before));
        await tick();

        expect(trigger()).toHaveTextContent('far-away');
        expect(phase('unread')).not.toBeInTheDocument();
    });

    it('counts an event the server could not read as a failed read, not as a missing one', async () => {
        byId.mockResolvedValue(byIdAnswer([], ['[[skipped]]']));
        mountLinked(1);

        await waitFor(() => expect(phase('unread')).toBeInTheDocument());
        expect(phase('gone')).not.toBeInTheDocument();
    });

    it.each([
        ['with a date', TX_DATE, 2],
        ['without a date', '', 1],
    ])('says so when it cannot be read, and opening the list reads it again, %s', async (_name, txDate, onOpening) => {
        stored = [FAR];
        const answers = byId.getMockImplementation()!;
        byId.mockRejectedValue(refused());
        const {onChange} = mountLinked(1, txDate);
        // Every read of the field as it opens has failed (two with a list, one without): from here only opening asks again.
        await waitFor(() => expect(reads()).toBe(onOpening));
        await tick();
        expect(phase('unread')).toBeInTheDocument();

        byId.mockImplementation(answers);
        await fireEvent.click(trigger());

        await waitFor(() => expect(trigger()).toHaveTextContent('far-away'));
        expect(phase('unread')).not.toBeInTheDocument();
        expect(onChange).not.toHaveBeenCalled();
    });

    it('says it is reading again while the retry is out', async () => {
        byId.mockRejectedValue(refused());
        mountLinked(1, '');
        await waitFor(() => expect(phase('unread')).toBeInTheDocument());

        byId.mockReturnValue(pending().promise as never);
        await fireEvent.click(trigger());

        await waitFor(() => expect(phase('loading')).toBeInTheDocument());
        expect(phase('unread')).not.toBeInTheDocument();
    });

    it('is not asked for again by itself', async () => {
        vi.useFakeTimers();
        byId.mockRejectedValue(refused());
        mountLinked(1);
        await vi.advanceTimersByTimeAsync(5_000);

        // Two, not a loop: one as the field opens, one once the list has answered without the linked event.
        expect(reads()).toBe(2);
    });

    it('does not feed on itself when the call fails at once', async () => {
        vi.useFakeTimers();
        byId.mockImplementation(() => {
            throw new Error('refused at once');
        });
        mountLinked(1);
        await vi.advanceTimersByTimeAsync(5_000);

        expect(phase('unread')).toBeInTheDocument();
        expect(reads()).toBe(2);
    });

    it('never gives its place to the event linked before', async () => {
        stored = [FAR];
        const {view} = mountLinked(1);
        await waitFor(() => expect(trigger()).toHaveTextContent('far-away'));

        const next = pending();
        byId.mockReturnValue(next.promise as never);
        await view.rerender({value: 2});
        expect(phase('loading')).toBeInTheDocument();
        expect(trigger()).not.toHaveTextContent('far-away');

        next.reject(refused());
        await waitFor(() => expect(phase('unread')).toBeInTheDocument());
        expect(trigger()).not.toHaveTextContent('far-away');
    });

    it.each([
        ['fails', (request: ReturnType<typeof pending>) => request.reject(refused())],
        ['succeeds', (request: ReturnType<typeof pending>) => request.resolve(byIdAnswer([FAR]))],
    ])('ignores an answer for the old value that %s late', async (_name, settleOlder) => {
        const older = pending();
        byId.mockReturnValue(older.promise as never);
        const {view} = mountLinked(1);
        await waitFor(() => expect(reads()).toBe(1));
        byId.mockResolvedValue(byIdAnswer([event(2, '2023-10-01', 'second-linked')]));
        await view.rerender({value: 2});
        await waitFor(() => expect(trigger()).toHaveTextContent('second-linked'));

        settleOlder(older);
        await older.promise.catch(() => undefined);
        await tick();

        expect(trigger()).toHaveTextContent('second-linked');
        expect(phase('unread')).not.toBeInTheDocument();
    });
});
