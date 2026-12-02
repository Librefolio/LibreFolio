// @vitest-environment jsdom
/**
 * ProfileRealignModal (87 B7): «Riallinea» of the «Profilo» tab opens this small window, with the same «Arricchitori»
 * section as «Sincronizza tutto» and nothing else. The click is the action, so the read starts at once.
 *
 * Pinned:
 * - opened on an asset, it finds whether it has enrichers and reads them at once, in one call for that asset;
 * - it shows the section's rows, and tells the page when the read ends (`after`);
 * - no dates, no timeout, no Start: only Close, which closes and leaves the read going;
 * - opened again while it reads, it starts nothing new.
 *
 * Asserted on `data-testid`/`data-*`, never on translated text.
 */
import {beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {fireEvent, render, screen, setupI18n, waitFor} from '$test/component';

vi.mock('$lib/api', () => ({
    zodiosApi: {
        read_assets_bulk_api_v1_assets_get: vi.fn(),
        refresh_profile_api_v1_assets_profile_refresh_post: vi.fn(),
        list_enrichers_api_v1_assets_enrichers_get: vi.fn().mockResolvedValue({enrichers: [{code: 'justetf', name: 'justETF', icon: null}], default_order: {}}),
    },
}));

import {zodiosApi} from '$lib/api';
import ProfileRealignModal from './ProfileRealignModal.svelte';
import {createProfileBulkRefresh} from './profileBulkRefresh.svelte';

const readAssets = vi.mocked(zodiosApi.read_assets_bulk_api_v1_assets_get);
const refresh = vi.mocked(zodiosApi.refresh_profile_api_v1_assets_profile_refresh_post);
const ASSET = {id: 5, display_name: 'Asset 5', icon_url: null};
const bound = (id: number) => ({asset_id: id, enrichers: {config: {justetf: {identifier_type: 'ISIN', identifier: 'X'}}}});
const section = () => screen.getByTestId('asset-sync-profile');

function mount(props: Record<string, unknown> = {}) {
    const after = vi.fn();
    const onclose = vi.fn();
    const run = createProfileBulkRefresh({after});
    return {after, onclose, run, ...render(ProfileRealignModal, {open: true, asset: ASSET, refresh: run, onclose, ...props})};
}

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    readAssets.mockReset();
    refresh.mockReset();
});

describe('ProfileRealignModal', () => {
    it('opened on an asset, reads its enrichers at once and tells the page when it ends', async () => {
        readAssets.mockResolvedValue([bound(5)] as never);
        refresh.mockResolvedValue({results: [{asset_id: 5, written: ['ter'], outcomes: [], error: null, enrichers_read: 1}]} as never);
        const {after} = mount();

        await waitFor(() => expect(section()).toHaveAttribute('data-run', 'done'));
        expect(readAssets).toHaveBeenCalledWith({queries: {asset_ids: [5]}});
        expect(refresh).toHaveBeenCalledTimes(1);
        expect(refresh.mock.calls[0][0]).toEqual([5]);
        expect(section().querySelector('[data-testid="asset-sync-profile-row"][data-asset-id="5"]')).toHaveAttribute('data-outcome', 'written');
        expect(after).toHaveBeenCalledTimes(1);
    });

    it('has no dates, no timeout and no Start: only Close, which leaves the read going', async () => {
        readAssets.mockResolvedValue([bound(5)] as never);
        let answer: (value: unknown) => void = () => {};
        refresh.mockReturnValue(new Promise((resolve) => (answer = resolve)) as never);
        const {onclose, run} = mount();
        await waitFor(() => expect(section()).toHaveAttribute('data-run', 'running'));

        expect(screen.queryByTestId('sync-modal-start')).toBeNull();
        expect(screen.queryByTestId('sync-modal-timeout')).toBeNull();
        expect(screen.queryByTestId('sync-modal-count')).toBeNull();
        await fireEvent.click(screen.getByTestId('profile-realign-close'));
        expect(onclose).toHaveBeenCalledTimes(1);
        expect(run.run, 'closing does not stop the read').toBe('running');
        answer({results: [{asset_id: 5, written: [], outcomes: [], error: null, enrichers_read: 1}]});
        await waitFor(() => expect(run.run).toBe('done'));
    });

    it('opened again while it reads, starts nothing new', async () => {
        readAssets.mockResolvedValue([bound(5)] as never);
        let answer: (value: unknown) => void = () => {};
        refresh.mockReturnValue(new Promise((resolve) => (answer = resolve)) as never);
        const {rerender} = mount();
        await waitFor(() => expect(section()).toHaveAttribute('data-run', 'running'));

        await rerender({open: false});
        await rerender({open: true});
        expect(refresh).toHaveBeenCalledTimes(1);
        expect(readAssets).toHaveBeenCalledTimes(1);
        answer({results: [{asset_id: 5, written: [], outcomes: [], error: null, enrichers_read: 1}]});
        await waitFor(() => expect(section()).toHaveAttribute('data-run', 'done'));
    });
});
