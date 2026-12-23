// @vitest-environment jsdom
/**
 * The icon preview of the broker form (PV-I4): opening a form asks no other site; a portal or an address being typed is
 * the one case where the browser asks it, before the save.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import BrokerForm from './BrokerForm.svelte';

vi.mock('$lib/api', () => ({
    zodiosApi: {list_plugins_api_v1_brokers_import_plugins_get: vi.fn(async () => [])},
    axiosInstance: {},
}));
vi.mock('$lib/stores/reference/brokerStore', () => ({ensureBrokerIconFieldsLoaded: vi.fn()}));
vi.mock('$lib/stores/app/settings', async () => {
    const {readable} = await import('svelte/store');
    return {userSettings: {...readable({base_currency: 'EUR'}), load: vi.fn()}};
});

/** What the API gives for an address of another site: a path of the instance. */
const served = (address: string) => `/api/v1/icons/${Buffer.from(address).toString('base64url')}.e2e`;

const ICON = 'https://cdn.example.org/mark.png';
const PORTAL = 'https://broker.example.org/login';
const STORED = {
    name: 'Desk',
    portal_url: PORTAL,
    portal_icon_url: served('https://broker.example.org/favicon.ico'),
    opened_at: '2020-01-02',
};

beforeAll(async () => {
    await setupI18n();
});

afterEach(cleanup);

const previewSrc = () => screen.getByTestId('broker-icon-trigger').querySelector('img')?.getAttribute('src') ?? null;

describe('BrokerForm icon preview', () => {
    it('a saved icon is previewed through the instance and shown as the address the user wrote', () => {
        render(BrokerForm, {mode: 'create', initialData: {...STORED, icon_url: served(ICON)}});

        expect(previewSrc()).toBe(served(ICON));
        expect(screen.getByTestId('broker-icon-address').textContent?.trim()).toBe(ICON);
    });

    it('a saved portal is previewed by the icon the instance serves', () => {
        render(BrokerForm, {mode: 'create', initialData: STORED});

        expect(previewSrc()).toBe(STORED.portal_icon_url);
    });

    it('a portal being typed is previewed by asking its own site, and nothing is asked for an unusable one', async () => {
        render(BrokerForm, {mode: 'create', initialData: STORED});
        const portal = screen.getByTestId('broker-portal-input');

        await fireEvent.input(portal, {target: {value: 'https://other.example.org/app'}});
        await waitFor(() => expect(previewSrc()).toBe('https://other.example.org/favicon.ico'));

        await fireEvent.input(portal, {target: {value: 'other.example.org'}});
        await waitFor(() => expect(previewSrc()).toBeNull());
    });
});
