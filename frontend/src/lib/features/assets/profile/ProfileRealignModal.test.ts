// @vitest-environment jsdom
/**
 * ProfileRealignModal (87 B7, RA-1): «Riallinea» of the «Profilo» tab opens this small window, with the asset's
 * enrichers, a Timeout field, Cancel and Start, and the same «Arricchitori» section as «Sincronizza tutto».
 *
 * Pinned:
 * - opening it reads nothing from the enrichers: it only finds which the asset has (`GET /assets`);
 * - Start reads them, in one call for that asset, with the request limit of the Timeout field (20 s by default, the
 *   120 s floor of `syncRequestTimeoutMs`); then the section's rows, and the page is told (`after`);
 * - Start is off while it is still finding who has enrichers, and with its reason (`data-disabled-reason`) when the
 *   asset has none or that cannot be read;
 * - while it reads, Start is busy and the Timeout is off; after the end (done, server still running, failed) both are
 *   gone; Close is always there, closes, and never stops a read;
 * - it lists the asset's enrichers in the order of its binding, each with `data-state`: `ready`, `off` (not served by
 *   this instance), `not-configured`; with the catalogue unread, `ready` (unknown is not claimed as off);
 * - opened again while it reads, it shows that read and starts and asks nothing; after the end it is back to Start.
 *
 * Asserted on `data-testid`/`data-*`, never on translated text.
 */
import {beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {tick} from 'svelte';
import {fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';

vi.mock('$lib/api', () => ({
    zodiosApi: {
        read_assets_bulk_api_v1_assets_get: vi.fn(),
        refresh_profile_api_v1_assets_profile_refresh_post: vi.fn(),
        list_enrichers_api_v1_assets_enrichers_get: vi.fn(),
    },
}));

import {zodiosApi} from '$lib/api';
import ProfileRealignModal from './ProfileRealignModal.svelte';
import {createProfileBulkRefresh} from './profileBulkRefresh.svelte';
import {clearProfileSources} from './profileSources';

const readAssets = vi.mocked(zodiosApi.read_assets_bulk_api_v1_assets_get);
const refresh = vi.mocked(zodiosApi.refresh_profile_api_v1_assets_profile_refresh_post);
const listEnrichers = vi.mocked(zodiosApi.list_enrichers_api_v1_assets_enrichers_get);
const ASSET = {id: 5, display_name: 'Asset 5', icon_url: null};
const CATALOGUE = {enrichers: [{code: 'justetf', name: 'justETF', icon: null, configured: true}], default_order: {}};
const READ = {results: [{asset_id: 5, written: ['ter'], outcomes: [], error: null, enrichers_read: 1}]};

/** Asset 5 as `GET /assets` answers it, bound to these enrichers in this order. */
const bound = (...codes: string[]) => ({asset_id: 5, enrichers: {config: Object.fromEntries(codes.map((code) => [code, {identifier_type: 'ISIN', identifier: 'X'}]))}});
const section = () => screen.getByTestId('asset-sync-profile');
const startButton = () => screen.getByTestId('profile-realign-start');
const timeoutField = () => screen.getByTestId('profile-realign-timeout');
const closeButton = () => screen.getByTestId('profile-realign-close');
const enricherRows = () => [...screen.getByTestId('profile-realign-enrichers').querySelectorAll<HTMLElement>('[data-testid="profile-realign-enricher"]')];
const listed = () => enricherRows().map((row) => [row.dataset.code, row.dataset.state]);

/** The window has found that the asset has enrichers, and waits for the user. */
async function ready(): Promise<void> {
    await waitFor(() => expect(startButton()).toBeEnabled());
}

/** A run that ended: nothing left to start or to wait for, only Close. */
function expectOnlyClose(): void {
    expect(screen.queryByTestId('profile-realign-start')).toBeNull();
    expect(screen.queryByTestId('profile-realign-timeout')).toBeNull();
    expect(closeButton()).toBeEnabled();
}

function deferred<T>() {
    let resolve!: (value: T) => void;
    const promise = new Promise<T>((done) => (resolve = done));
    return {promise, resolve};
}

/** A refresh that answers when the test says so. */
function heldRefresh() {
    const held = deferred<unknown>();
    refresh.mockReturnValue(held.promise as never);
    return held;
}

function mount() {
    const after = vi.fn();
    const onclose = vi.fn();
    const run = createProfileBulkRefresh({after});
    return {after, onclose, run, ...render(ProfileRealignModal, {open: true, asset: ASSET, refresh: run, onclose})};
}

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    // The enrichers' catalogue is kept for the session: each case reads its own
    clearProfileSources();
    readAssets.mockReset().mockResolvedValue([bound('justetf')] as never);
    refresh.mockReset().mockResolvedValue(READ as never);
    listEnrichers.mockReset().mockResolvedValue(CATALOGUE as never);
});

describe('ProfileRealignModal, before Start', () => {
    it('opening it reads nothing from the enrichers: it finds whether the asset has some, and waits', async () => {
        const {after, run} = mount();
        await ready();

        expect(readAssets).toHaveBeenCalledTimes(1);
        expect(readAssets).toHaveBeenCalledWith({queries: {asset_ids: [5]}});
        expect(refresh).not.toHaveBeenCalled();
        expect(run.run).toBe('idle');
        expect(after).not.toHaveBeenCalled();
        expect(closeButton()).toBeEnabled();
    });

    it('offers a Timeout of 20 seconds, from 10 to 600 by 10', async () => {
        mount();
        await ready();

        const field = timeoutField();
        expect(field).toHaveAttribute('type', 'number');
        expect(field).toHaveAttribute('min', '10');
        expect(field).toHaveAttribute('max', '600');
        expect(field).toHaveAttribute('step', '10');
        expect(field).toHaveValue(20);
        expect(field).toBeEnabled();
    });

    it('keeps Start off while it is still finding who has enrichers, and a click then starts nothing later', async () => {
        const who = deferred<unknown>();
        readAssets.mockReturnValue(who.promise as never);
        const {run} = mount();
        await waitFor(() => expect(readAssets).toHaveBeenCalledTimes(1));

        expect(startButton()).toBeDisabled();
        expect(['no-enrichers', 'enrichers-unknown'], 'still loading: it claims neither').not.toContain(startButton().getAttribute('data-disabled-reason'));
        // The element's own click: a natively disabled button takes none, as under a finger
        startButton().click();
        who.resolve([bound('justetf')]);
        await ready();
        expect(refresh).not.toHaveBeenCalled();
        expect(run.run).toBe('idle');
    });

    it.each([
        ['the asset has no enricher', () => readAssets.mockResolvedValue([{asset_id: 5, enrichers: null}] as never), 'no-enrichers'],
        ['who has enrichers cannot be read', () => readAssets.mockRejectedValue(new Error('invented: the read failed')), 'enrichers-unknown'],
    ])('keeps Start off, with its reason, when %s', async (_case, arrange, reason) => {
        arrange();
        const {run} = mount();

        await waitFor(() => expect(startButton()).toHaveAttribute('data-disabled-reason', reason));
        expect(startButton()).toBeDisabled();
        await fireEvent.click(startButton());
        await tick();
        expect(refresh).not.toHaveBeenCalled();
        expect(run.run).toBe('idle');
        expect(screen.queryAllByTestId('profile-realign-enricher')).toHaveLength(0);
        expect(closeButton()).toBeEnabled();
    });
});

describe('ProfileRealignModal, the enrichers of the asset', () => {
    it('lists them in the order of the binding, each with whether this instance can use it', async () => {
        readAssets.mockResolvedValue([bound('justetf', 'notinstalled', 'esma', 'borsa_italiana')] as never);
        listEnrichers.mockResolvedValue({
            enrichers: [
                {code: 'esma', name: 'ESMA', icon: null, configured: false},
                // `configured` left out: the server's default, configured
                {code: 'borsa_italiana', name: 'Borsa Italiana', icon: null},
                {code: 'unbound', name: 'Not bound to this asset', icon: null, configured: true},
                {code: 'justetf', name: 'justETF', icon: null, configured: true},
            ],
            default_order: {},
        } as never);
        mount();

        await waitFor(() =>
            expect(listed()).toEqual([
                ['justetf', 'ready'],
                ['notinstalled', 'off'],
                ['esma', 'not-configured'],
                ['borsa_italiana', 'ready'],
            ]),
        );
        for (const row of enricherRows()) expect(within(row).getByTestId(`enricher-tile-${row.dataset.code}`)).toBeInTheDocument();
        await ready();
        expect(refresh).not.toHaveBeenCalled();
    });

    it('claims none is off when the catalogue cannot be read', async () => {
        readAssets.mockResolvedValue([bound('justetf', 'notinstalled')] as never);
        listEnrichers.mockRejectedValue(new Error('invented: no catalogue'));
        mount();
        await ready();
        await waitFor(() => expect(listEnrichers).toHaveBeenCalled());
        await expect(listEnrichers.mock.results[0].value).rejects.toThrow('invented');
        await tick();

        expect(listed()).toEqual([
            ['justetf', 'ready'],
            ['notinstalled', 'ready'],
        ]);
    });
});

describe('ProfileRealignModal, from Start on', () => {
    it('reads the enrichers of this asset in one call, within the default limit, and tells the page when it ends', async () => {
        const {after, run} = mount();
        await ready();

        await fireEvent.click(startButton());
        await waitFor(() => expect(section()).toHaveAttribute('data-run', 'done'));
        expect(refresh).toHaveBeenCalledTimes(1);
        expect(refresh).toHaveBeenCalledWith([5], {timeout: 120_000});
        expect(run.run).toBe('done');
        expect(section().querySelector('[data-testid="asset-sync-profile-row"][data-asset-id="5"]')).toHaveAttribute('data-outcome', 'written');
        await waitFor(() => expect(after).toHaveBeenCalledTimes(1));
        expectOnlyClose();
    });

    it.each([
        [300, 305_000],
        [600, 605_000],
    ])('gives the request the limit of a Timeout of %i s: %i ms', async (seconds, limitMs) => {
        mount();
        await ready();

        await fireEvent.input(timeoutField(), {target: {value: String(seconds)}});
        expect(timeoutField()).toHaveValue(seconds);
        await fireEvent.click(startButton());
        await waitFor(() => expect(section()).toHaveAttribute('data-run', 'done'));
        expect(refresh).toHaveBeenCalledWith([5], {timeout: limitMs});
    });

    it('while it reads, Start is busy and the Timeout off; Close closes and leaves the read going', async () => {
        const held = heldRefresh();
        const {onclose, run} = mount();
        await ready();

        await fireEvent.click(startButton());
        await waitFor(() => expect(section()).toHaveAttribute('data-run', 'running'));
        expect(startButton()).toHaveAttribute('aria-busy', 'true');
        expect(startButton()).toBeDisabled();
        expect(timeoutField()).toBeDisabled();
        await fireEvent.click(startButton());
        expect(refresh).toHaveBeenCalledTimes(1);

        await fireEvent.click(closeButton());
        expect(onclose).toHaveBeenCalledTimes(1);
        expect(run.run, 'closing does not stop the read').toBe('running');
        held.resolve(READ);
        await waitFor(() => expect(section()).toHaveAttribute('data-run', 'done'));
        expectOnlyClose();
    });

    it.each([
        ['the wait ends first: the server goes on', {code: 'ECONNABORTED'}, 'serverRunning'],
        ['the call is refused', {response: {status: 500}}, 'failed'],
    ])('leaves only Close when %s', async (_case, error, end) => {
        refresh.mockRejectedValue(error);
        const {after, onclose} = mount();
        await ready();

        await fireEvent.click(startButton());
        await waitFor(() => expect(section()).toHaveAttribute('data-run', end));
        expectOnlyClose();
        await waitFor(() => expect(after).toHaveBeenCalledTimes(1));
        await fireEvent.click(closeButton());
        expect(onclose).toHaveBeenCalledTimes(1);
    });
});

describe('ProfileRealignModal, opened again', () => {
    it('while it reads, shows that read and starts and asks nothing, also in a window drawn anew', async () => {
        const held = heldRefresh();
        const {rerender, unmount, run, onclose} = mount();
        await ready();
        await fireEvent.click(startButton());
        await waitFor(() => expect(section()).toHaveAttribute('data-run', 'running'));

        const expectTheSameRead = async () => {
            await tick();
            expect(section()).toHaveAttribute('data-run', 'running');
            expect(startButton()).toHaveAttribute('aria-busy', 'true');
            expect(timeoutField()).toBeDisabled();
            expect(readAssets).toHaveBeenCalledTimes(1);
            expect(refresh).toHaveBeenCalledTimes(1);
        };
        await rerender({open: false});
        await rerender({open: true});
        await expectTheSameRead();
        // The page drops the window with its tab; the run is the page's and stays
        unmount();
        render(ProfileRealignModal, {open: true, asset: ASSET, refresh: run, onclose});
        await expectTheSameRead();

        held.resolve(READ);
        await waitFor(() => expect(section()).toHaveAttribute('data-run', 'done'));
        expectOnlyClose();
    });

    it('after the end, is back to Start, which reads again only when clicked', async () => {
        const {rerender, run} = mount();
        await ready();
        await fireEvent.click(startButton());
        await waitFor(() => expect(section()).toHaveAttribute('data-run', 'done'));

        await rerender({open: false});
        await rerender({open: true});
        await ready();
        expect(run.run).toBe('idle');
        expect(timeoutField()).toBeEnabled();
        expect(refresh).toHaveBeenCalledTimes(1);

        await fireEvent.click(startButton());
        await waitFor(() => expect(section()).toHaveAttribute('data-run', 'done'));
        expect(refresh).toHaveBeenCalledTimes(2);
    });
});
