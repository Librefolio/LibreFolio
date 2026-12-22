// @vitest-environment jsdom
/**
 * AssetEventPicker — a failed read of the events is said, not shown as «no results».
 *
 * The list says it could not load, keeps «no linked event» selectable, and asks again the next time it is opened.
 * Only the newest read counts. The network is a local spy and nothing asserts a translated text.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {tick} from 'svelte';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {axiosFailure, watchConsole} from '$test/consoleSecrets';
import {zodiosApi} from '$lib/api';

vi.mock('$lib/api', () => ({
    zodiosApi: {query_events_bulk_api_v1_assets_events_query_post: vi.fn()},
    ApiError: class ApiError extends Error {},
    axiosInstance: {},
}));

import AssetEventPicker from './AssetEventPicker.svelte';

const query = vi.mocked(zodiosApi.query_events_bulk_api_v1_assets_events_query_post);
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
 * The linked event outside the list is read on its own, over ± 365 days: the list's window starts in June 2024, the
 * wide one in 2023.
 */
describe('AssetEventPicker — the linked event cannot be read', () => {
    const linked = (id: number, notes: string) => ({id, date: '2023-10-01', type: 'DIVIDEND', value: {amount: '1', code: 'EUR'}, notes});
    const isWide = (body: unknown) => (body as Array<{date_range: {start: string}}>)[0].date_range.start < '2024-01-01';

    /** The list is always empty and fine; `read` answers the linked event's own request. */
    function serve(read: () => Promise<unknown>) {
        query.mockImplementation(((body: unknown) => (isWide(body) ? read() : Promise.resolve(answer([])))) as never);
    }
    const wideReads = () => query.mock.calls.filter(([body]) => isWide(body)).length;

    it('says so on the closed field, not «no linked event», and opening the list reads it again', async () => {
        let down = true;
        serve(async () => {
            if (down) throw refused();
            return answer([linked(1, 'first-linked')]);
        });
        const {onChange} = mount(1);
        // Both reads of the field as it opens have failed: from here only opening the list asks again.
        await waitFor(() => expect(wideReads()).toBe(2));
        await tick();
        expect(unread()).toBeInTheDocument();

        down = false;
        await fireEvent.click(trigger());

        await waitFor(() => expect(trigger()).toHaveTextContent('first-linked'));
        expect(unread()).not.toBeInTheDocument();
        expect(onChange).not.toHaveBeenCalled();
    });

    it('does not ask again by itself', async () => {
        vi.useFakeTimers();
        serve(async () => {
            throw refused();
        });
        mount(1);
        await vi.advanceTimersByTimeAsync(5_000);

        // Two, not a loop: one as the field opens, one once the list has answered without the linked event.
        expect(wideReads()).toBe(2);
    });

    it('never shows the event linked before', async () => {
        let down = false;
        serve(async () => {
            if (down) throw refused();
            return answer([linked(1, 'first-linked')]);
        });
        const {view} = mount(1);
        await waitFor(() => expect(trigger()).toHaveTextContent('first-linked'));

        down = true;
        await view.rerender({value: 2});

        await waitFor(() => expect(unread()).toBeInTheDocument());
        expect(trigger()).not.toHaveTextContent('first-linked');
    });

    it.each([
        ['fails', (request: ReturnType<typeof pending>) => request.reject(refused())],
        ['succeeds', (request: ReturnType<typeof pending>) => request.resolve(answer([linked(1, 'first-linked'), linked(2, 'second-linked')]))],
    ])('ignores an answer for the old value that %s late', async (_name, settleOlder) => {
        const older = pending();
        serve(() => older.promise);
        const {view} = mount(1);
        await waitFor(() => expect(wideReads()).toBe(1));
        serve(async () => answer([linked(2, 'second-linked')]));
        await view.rerender({value: 2});
        await waitFor(() => expect(trigger()).toHaveTextContent('second-linked'));

        settleOlder(older);
        await older.promise.catch(() => undefined);
        await tick();

        expect(trigger()).toHaveTextContent('second-linked');
        expect(unread()).not.toBeInTheDocument();
    });
});
