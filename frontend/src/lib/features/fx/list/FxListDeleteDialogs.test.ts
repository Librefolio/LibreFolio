// @vitest-environment jsdom
/**
 * The two confirmations that delete FX pairs from the list, without the page: what is asked of the server for each pair, what
 * the page is told was deleted, and that a failure in the middle of a bulk deletion never moves another pair's outcome.
 * Invented pairs. The text is not asserted: the dialogs are found by their test ids.
 */
import {beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import FxListDeleteDialogs from './FxListDeleteDialogs.svelte';

const {deleteRoutes, deleteRates, dropStore, toastOk, toastFail} = vi.hoisted(() => ({deleteRoutes: vi.fn(), deleteRates: vi.fn(), dropStore: vi.fn(), toastOk: vi.fn(), toastFail: vi.fn()}));

vi.mock('$lib/api', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/api')>()),
    zodiosApi: {delete_routes_bulk_api_v1_fx_providers_routes_delete: deleteRoutes, delete_rates_endpoint_api_v1_fx_currencies_rate_delete: deleteRates},
}));
vi.mock('$lib/features/fx/fxStoreRegistry', async (importOriginal) => ({...(await importOriginal<typeof import('$lib/features/fx/fxStoreRegistry')>()), removeFxStore: dropStore}));
vi.mock('$lib/stores/app/toastStore.svelte', () => ({toasts: {success: toastOk, error: toastFail}}));

const A = {base: 'AAA', quote: 'BBB', slug: 'AAA-BBB'};
const B = {base: 'CCC', quote: 'DDD', slug: 'CCC-DDD'};
const C = {base: 'EEE', quote: 'FFF', slug: 'EEE-FFF'};

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    for (const mock of [deleteRoutes, deleteRates, dropStore, toastOk, toastFail]) mock.mockReset();
    deleteRoutes.mockResolvedValue({});
    deleteRates.mockResolvedValue({results: [{deleted_count: 3}]});
    vi.spyOn(console, 'error').mockImplementation(() => undefined);
});

function mount() {
    const ondeleted = vi.fn();
    const onbulkclosed = vi.fn();
    const {component} = render(FxListDeleteDialogs, {props: {ondeleted, onbulkclosed}}) as unknown as {component: {askOne: (pair: typeof A) => void; askMany: (rows: (typeof A)[]) => void}};
    return {ondeleted, onbulkclosed, ask: component};
}

describe('one pair', () => {
    it('asks nothing until it is confirmed, and nothing at all when it is cancelled', async () => {
        const {ask, ondeleted} = mount();
        ask.askOne(A);
        await fireEvent.click(await screen.findByTestId('confirm-modal-cancel'));
        expect(deleteRoutes).not.toHaveBeenCalled();
        expect(ondeleted).not.toHaveBeenCalled();
    });

    it('drops the routes, then the rates, then the pair’s store, and tells the page', async () => {
        const {ask, ondeleted} = mount();
        ask.askOne(A);
        await fireEvent.click(await screen.findByTestId('confirm-modal-confirm'));
        await waitFor(() => expect(ondeleted).toHaveBeenCalledWith([A.slug]));
        expect(deleteRoutes).toHaveBeenCalledWith([{base: 'AAA', quote: 'BBB'}]);
        expect(deleteRates).toHaveBeenCalledWith([{from: 'AAA', to: 'BBB', delete_all: true}]);
        expect(dropStore).toHaveBeenCalledWith(A.slug);
        expect(toastOk).toHaveBeenCalledTimes(1);
    });

    it('tells the page nothing and says the failure when the server refuses', async () => {
        const {ask, ondeleted} = mount();
        deleteRates.mockRejectedValue(new Error('refused'));
        ask.askOne(A);
        await fireEvent.click(await screen.findByTestId('confirm-modal-confirm'));
        await waitFor(() => expect(toastFail).toHaveBeenCalledTimes(1));
        expect(ondeleted).not.toHaveBeenCalled();
        expect(dropStore).not.toHaveBeenCalled();
    });
});

describe('several pairs', () => {
    it('deletes each pair in turn and tells the page the pairs that went', async () => {
        const {ask, ondeleted} = mount();
        ask.askMany([A, B]);
        await fireEvent.click(await screen.findByTestId('confirm-modal-confirm'));
        await waitFor(() => expect(ondeleted).toHaveBeenCalledWith([A.slug, B.slug]));
        expect(deleteRates).toHaveBeenCalledTimes(2);
    });

    it('names the pairs that went when one in the middle fails, never the failed one', async () => {
        const {ask, ondeleted} = mount();
        deleteRates.mockImplementation(async (items: Array<{from: string}>) => {
            if (items[0].from === B.base) throw new Error('refused');
            return {results: [{deleted_count: 1}]};
        });
        ask.askMany([A, B, C]);
        await fireEvent.click(await screen.findByTestId('confirm-modal-confirm'));
        await waitFor(() => expect(ondeleted).toHaveBeenCalledTimes(1));
        expect(ondeleted).toHaveBeenCalledWith([A.slug, C.slug]);
        expect(dropStore.mock.calls.map((call) => call[0])).toEqual([A.slug, C.slug]);
    });

    it('tells the page no pair when every one fails', async () => {
        const {ask, ondeleted} = mount();
        deleteRoutes.mockRejectedValue(new Error('refused'));
        ask.askMany([A, B]);
        await fireEvent.click(await screen.findByTestId('confirm-modal-confirm'));
        await waitFor(() => expect(ondeleted).toHaveBeenCalledWith([]));
        expect(dropStore).not.toHaveBeenCalled();
    });

    it('tells the page the dialog was closed, once its results have been read', async () => {
        const {ask, onbulkclosed} = mount();
        ask.askMany([A]);
        await fireEvent.click(await screen.findByTestId('confirm-modal-confirm'));
        await fireEvent.click(await screen.findByTestId('confirm-modal-close'));
        expect(onbulkclosed).toHaveBeenCalledTimes(1);
    });
});
