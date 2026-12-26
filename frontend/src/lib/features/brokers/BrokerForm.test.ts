// @vitest-environment jsdom
/**
 * BrokerForm — what it sends: the opening balances of a new broker, the fields an edit clears, and nothing while the name
 * or the balances are not acceptable (end-of-1.5 coverage, the broker page's branches). The icon preview is in
 * `BrokerForm.icons.test.ts`; the create, update and profile flows in `BrokerModal.test.ts`.
 *
 * The subject is the object handed to `onsubmit`.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import type {ComponentProps} from 'svelte';
import {get} from 'svelte/store';
import {_} from '$lib/i18n';
import {cleanup, fireEvent, render, screen, setupI18n, within} from '$test/component';
import {userSettings} from '$lib/stores/app/settings';
import BrokerForm from './BrokerForm.svelte';

vi.mock('$lib/api', () => ({
    // Every read answers nothing but the plugin list, which offers one synthetic plugin to choose.
    zodiosApi: new Proxy({}, {get: (_target, call) => vi.fn(async () => (call === 'list_plugins_api_v1_brokers_import_plugins_get' ? [{code: 'broker_probe', name: 'Probe plugin', description: 'synthetic'}] : []))}),
    axiosInstance: {},
}));
vi.mock('$lib/stores/reference/currencyStore', async () => {
    const info = (code: string) => ({code, name: `${code} fixture`, symbol: code, flag_emoji: '', country_codes: [], country_names: []});
    return {
        currencyStoreVersion: (await import('svelte/store')).writable(0),
        getCurrencyInfo: info,
        ensureCurrenciesLoaded: vi.fn(async () => undefined),
        getAllCurrencies: () => ['GBP', 'CHF'].map(info),
        suggestCurrency: vi.fn(async () => ({canonical: true, suggestion: null, candidates: []})),
    };
});
vi.mock('$lib/stores/reference/brokerStore', () => ({ensureBrokerIconFieldsLoaded: vi.fn()}));
vi.mock('$lib/stores/app/settings', async () => {
    const {writable} = await import('svelte/store');
    // Writable so that a test can mount the form before the settings were read.
    return {userSettings: {...writable<{base_currency: string} | null>({base_currency: 'GBP'}), load: vi.fn()}};
});

beforeAll(async () => {
    await setupI18n();
});

afterEach(cleanup);

type FormProps = Partial<ComponentProps<typeof BrokerForm>>;

function mount(props: FormProps = {}) {
    const onsubmit = vi.fn();
    const view = render(BrokerForm, {mode: 'create', initialData: {name: 'Probe'}, onsubmit, ...props});
    return {onsubmit, view};
}

const submitButton = () => screen.getByTestId('broker-form-submit');
const addCurrency = () => fireEvent.click(screen.getByRole('button', {name: get(_)('brokers.addCurrency')}));
const rows = () => screen.queryAllByTestId('broker-tour-currency');
const amount = (row: HTMLElement) => within(row).getByRole('spinbutton');

async function submitted(onsubmit: ReturnType<typeof vi.fn>) {
    await fireEvent.click(submitButton());
    expect(onsubmit).toHaveBeenCalledTimes(1);
    return onsubmit.mock.calls[0][0];
}

describe('BrokerForm — the opening balances of a new broker', () => {
    it('proposes the user’s own currency first, then one not used yet', async () => {
        const {onsubmit} = mount();
        await addCurrency();
        await addCurrency();
        for (const row of rows()) await fireEvent.input(amount(row), {target: {value: '10'}});

        expect((await submitted(onsubmit)).initial_balances).toEqual([
            {code: 'GBP', amount: 10},
            {code: 'EUR', amount: 10},
        ]);
    });

    it('asks for the settings when they were not read yet, and proposes EUR meanwhile', async () => {
        const settings = userSettings as unknown as {set: (value: {base_currency: string} | null) => void; load: () => Promise<void>};
        settings.set(null);
        vi.mocked(settings.load).mockClear();
        try {
            const {onsubmit} = mount();
            expect(settings.load).toHaveBeenCalledTimes(1);
            await addCurrency();
            await fireEvent.input(amount(rows()[0]), {target: {value: '10'}});

            expect((await submitted(onsubmit)).initial_balances).toEqual([{code: 'EUR', amount: 10}]);
        } finally {
            settings.set({base_currency: 'GBP'});
        }
    });

    it('sends the currency chosen for a row, not the one proposed', async () => {
        const {onsubmit} = mount();
        await addCurrency();
        await fireEvent.input(amount(rows()[0]), {target: {value: '10'}});

        await fireEvent.click(within(rows()[0]).getByRole('combobox'));
        await fireEvent.click(await screen.findByTestId('search-select-option-CHF'));

        expect((await submitted(onsubmit)).initial_balances).toEqual([{code: 'CHF', amount: 10}]);
    });

    it('sends only the balances above zero', async () => {
        const {onsubmit} = mount();
        for (let i = 0; i < 3; i++) await addCurrency();
        const [first, second, third] = rows();
        await fireEvent.input(amount(first), {target: {value: '250.5'}});
        await fireEvent.input(amount(second), {target: {value: '-3'}});
        await fireEvent.input(amount(third), {target: {value: '0'}});

        expect((await submitted(onsubmit)).initial_balances).toEqual([{code: 'GBP', amount: 250.5}]);
    });

    it('sends no balance key when none is above zero', async () => {
        const {onsubmit} = mount();
        await addCurrency();
        expect((await submitted(onsubmit)).initial_balances).toBeUndefined();
    });

    it('removes the row asked for', async () => {
        const {onsubmit} = mount();
        await addCurrency();
        await addCurrency();
        for (const row of rows()) await fireEvent.input(amount(row), {target: {value: '10'}});

        await fireEvent.click(within(rows()[1]).getByRole('button', {name: get(_)('brokers.removeBalance', {values: {currency: 'EUR'}})}));

        expect((await submitted(onsubmit)).initial_balances).toEqual([{code: 'GBP', amount: 10}]);
    });

    it('two rows in the same currency block the save', async () => {
        const {onsubmit} = mount();
        // The user's currency and the seven common ones are eight different codes: the ninth has to repeat one.
        for (let i = 0; i < 8; i++) await addCurrency();
        expect(submitButton()).toBeEnabled();
        await addCurrency();

        expect(rows()).toHaveLength(9);
        expect(submitButton()).toBeDisabled();
        // `click()`, unlike a dispatched event, does nothing on a disabled button, as a user's click does.
        (submitButton() as HTMLButtonElement).click();
        expect(onsubmit).not.toHaveBeenCalled();
    });

    it('the tour preview shows one row, takes it back when it ends, and offers no save', async () => {
        const {view} = mount({tourPreview: true});
        expect(rows()).toHaveLength(1);
        expect(screen.queryByTestId('broker-form-submit')).toBeNull();

        await view.rerender({tourPreview: false});
        expect(rows()).toHaveLength(0);
        expect(submitButton()).toBeInTheDocument();
    });

    it('an edit offers no opening balance', () => {
        mount({mode: 'edit'});
        expect(screen.queryByRole('button', {name: get(_)('brokers.addCurrency')})).toBeNull();
    });
});

describe('BrokerForm — the fields an edit clears', () => {
    const FILLED = {name: 'Probe', description: 'old', portal_url: 'https://portal.example.com', icon_url: '/api/v1/uploads/file/x', default_import_plugin: 'broker_x'};

    it('an edit sends an empty text for a cleared field, a new broker leaves it out', async () => {
        const edit = mount({mode: 'edit', initialData: {...FILLED, description: '', portal_url: '', icon_url: '', default_import_plugin: ''}});
        expect(await submitted(edit.onsubmit)).toMatchObject({description: '', portal_url: '', icon_url: '', default_import_plugin: ''});

        cleanup();
        const created = mount({initialData: {name: 'Probe'}});
        const sent = await submitted(created.onsubmit);
        for (const key of ['description', 'portal_url', 'icon_url', 'default_import_plugin'] as const) expect(sent[key], key).toBeUndefined();
    });

    it('sends the texts trimmed, and the stored values of an untouched edit', async () => {
        const {onsubmit} = mount({mode: 'edit', initialData: {...FILLED, name: '  Probe  ', description: '  old  '}});
        expect(await submitted(onsubmit)).toMatchObject({...FILLED, name: 'Probe'});
    });

    it.each<[string, string | null, string | undefined]>([
        ['an instant', '2024-03-05T00:00:00Z', '2024-03-05'],
        ['nothing', null, undefined],
        ['an unreadable text', 'soon', undefined],
    ])('an edit of a broker opened on %s sends that day, or none', async (_case, stored, sent) => {
        const {onsubmit} = mount({mode: 'edit', initialData: {name: 'Probe', opened_at: stored}});
        expect((await submitted(onsubmit)).opened_at).toBe(sent);
    });
});

describe('BrokerForm — the account’s state', () => {
    it.each<[string, boolean]>([
        ['closing an account', true],
        ['reopening one', false],
    ])('%s through the switch is what the edit sends', async (_case, stored) => {
        const {onsubmit} = mount({mode: 'edit', initialData: {name: 'Probe', is_active: stored}});
        const lever = screen.getByRole('switch', {name: get(_)('brokers.isActive')});
        expect(lever).toHaveAttribute('aria-checked', String(stored));

        await fireEvent.click(lever);

        expect((await submitted(onsubmit)).is_active).toBe(!stored);
    });
});

describe('BrokerForm — what the user fills in by hand is what is sent', () => {
    it('the description, the portal, the plugin, the opening day and the two trading options', async () => {
        const {onsubmit, view} = mount();
        const form = view.container.querySelector('form') as HTMLFormElement;
        await fireEvent.input(form.querySelector('#broker-description') as HTMLTextAreaElement, {target: {value: 'typed'}});
        await fireEvent.input(screen.getByTestId('broker-portal-input'), {target: {value: 'https://portal.example.com'}});
        await fireEvent.click(within(screen.getByTestId('import-plugin-select')).getByRole('combobox'));
        await fireEvent.click(await screen.findByTestId('search-select-option-broker_probe'));
        const day = within(screen.getByTestId('single-date-picker-root')).getByRole('textbox');
        await fireEvent.input(day, {target: {value: '2024-03-05'}});
        await fireEvent.blur(day);
        for (const name of ['brokers.allowOverdraft', 'brokers.allowShorting']) await fireEvent.click(screen.getByRole('checkbox', {name: get(_)(name)}));

        expect(await submitted(onsubmit)).toMatchObject({
            description: 'typed',
            portal_url: 'https://portal.example.com',
            default_import_plugin: 'broker_probe',
            opened_at: '2024-03-05',
            allow_cash_overdraft: true,
            allow_asset_shorting: true,
        });
    });
});

describe('BrokerForm — nothing is sent while it cannot be', () => {
    it.each<[string, FormProps]>([
        ['a name of spaces only', {initialData: {name: '   '}}],
        ['a save already running', {loading: true}],
    ])('%s: neither the button nor the form’s own submit sends', async (_case, props: FormProps) => {
        const {onsubmit, view} = mount(props);
        await fireEvent.click(submitButton());
        await fireEvent.submit(view.container.querySelector('form') as HTMLFormElement);
        expect(onsubmit).not.toHaveBeenCalled();
    });

    it('the form’s own submit sends what the button sends', async () => {
        const {onsubmit, view} = mount();
        await fireEvent.submit(view.container.querySelector('form') as HTMLFormElement);
        expect(onsubmit).toHaveBeenCalledTimes(1);
    });

    it.each([
        ['failed', 'broker-operating-profile-unavailable'],
        ['loading', 'broker-operating-profile-loading'],
    ] as const)('a profile whose read is %s is said, and left out of the save', async (state, testId) => {
        const {onsubmit} = mount({mode: 'edit', operatingProfileState: state});
        expect(screen.getByTestId(testId)).toBeInTheDocument();
        expect(await submitted(onsubmit)).not.toHaveProperty('operating_profile');
    });
});
