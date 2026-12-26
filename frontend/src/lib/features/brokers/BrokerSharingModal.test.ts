// @vitest-environment jsdom
/**
 * BrokerSharingModal — closing the sharing window over a change not saved yet.
 *
 * The window is the guard of the permissions draft: the panel inside keeps the change, the window decides whether a
 * close asks first. Both ways out are driven, the panel's own «Cancel» and Escape, over the real panel; only the API and
 * the donut (a canvas, which jsdom lacks) are replaced. Never a translated word: buttons are found by the catalogue's
 * own names.
 */
import {get} from 'svelte/store';
import {beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

vi.mock('$lib/api', () => {
    const rows = [
        {user_id: 1, username: 'alice', avatar_url: null, role: 'OWNER', share_percentage: '1'},
        {user_id: 2, username: 'bob', avatar_url: null, role: 'VIEWER', share_percentage: '0'},
    ];
    return {zodiosApi: {list_broker_access_api_v1_brokers__broker_id__access_get: vi.fn(async () => ({items: rows}))}, ApiError: class ApiError extends Error {}, axiosInstance: {}};
});
vi.mock('$app/navigation', () => ({goto: vi.fn()}));
vi.mock('$lib/components/charts/SemiDonutChart.svelte', async () => ({default: (await import('$test/harness/SemiDonutChartStub.svelte')).default}));

import {fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {_} from '$lib/i18n';
import BrokerSharingModal from './BrokerSharingModal.svelte';

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
});

async function openWindow() {
    const onClose = vi.fn();
    render(BrokerSharingModal, {open: true, brokerId: 7, brokerName: 'Coverage broker', onClose});
    const panel = await screen.findByTestId('broker-sharing-panel');
    await waitFor(() => expect(panel).toHaveAttribute('data-access-state', 'ready'));
    return {window_: screen.getByTestId('broker-sharing-modal'), panel, onClose};
}

/** Makes bob an editor in the panel's draft: something the window would lose. */
async function changeBob(panel: HTMLElement) {
    await fireEvent.click(within(panel).getByTestId('access-entry-2'));
    const dialog = await screen.findByTestId('sharing-edit-user-modal');
    await fireEvent.click(within(dialog).getByTestId('sharing-edit-role-trigger'));
    await fireEvent.click(within(dialog).getByTestId('sharing-edit-role-option-EDITOR'));
    await fireEvent.click(within(dialog).getByTestId('sharing-confirm-edit'));
    await waitFor(() => expect(within(panel).getByTestId('sharing-save-btn')).toBeEnabled());
}

const cancelButton = (panel: HTMLElement) => within(panel).getByRole('button', {name: get(_)('common.cancel')});

describe('BrokerSharingModal — closing', () => {
    it('with nothing changed closes at once, without a question', async () => {
        const {panel, onClose} = await openWindow();

        await fireEvent.click(cancelButton(panel));

        expect(onClose).toHaveBeenCalledTimes(1);
        expect(screen.queryByTestId('confirm-modal-confirm')).toBeNull();
    });

    it('over a change asks first; saying no keeps the window and the change', async () => {
        const {panel, onClose} = await openWindow();
        await changeBob(panel);

        await fireEvent.click(cancelButton(panel));
        await fireEvent.click(await screen.findByTestId('confirm-modal-cancel'));

        await waitFor(() => expect(screen.queryByTestId('confirm-modal-confirm')).toBeNull());
        expect(onClose).not.toHaveBeenCalled();
        expect(within(panel).getByTestId('sharing-save-btn')).toBeEnabled();
    });

    it('over a change closes once the change is given up, from Escape too', async () => {
        const {window_, panel, onClose} = await openWindow();
        await changeBob(panel);

        await fireEvent.keyDown(window_, {key: 'Escape'});
        expect(onClose).not.toHaveBeenCalled();
        await fireEvent.click(await screen.findByTestId('confirm-modal-confirm'));

        expect(onClose).toHaveBeenCalledTimes(1);
        await waitFor(() => expect(screen.queryByTestId('confirm-modal-confirm')).toBeNull());
    });
});
