// @vitest-environment jsdom
/**
 * EnricherParamsForm — the parameters of an enricher's binding, drawn from its `params_schema`.
 *
 * A parameter typed `currency`, or a `select` whose options are currencies (CoinGecko's `vs_currency`), is the app's
 * searchable `CurrencySearchSelect`, as in the price providers' form (`ProviderAssignmentSection`), never free text nor a
 * plain list (87 FIX-1); any other parameter without options stays a text field.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, setupI18n, within} from '$test/component';
import EnricherParamsForm from './EnricherParamsForm.svelte';

// The currency list of the session store, as CurrencySearchSelect reads it: two entries, no request.
vi.mock('$lib/stores/reference/currencyStore', async (original) => ({
    ...(await original<typeof import('$lib/stores/reference/currencyStore')>()),
    ensureCurrenciesLoaded: vi.fn().mockResolvedValue(undefined),
    getAllCurrencies: () => [
        {code: 'EUR', name: 'Euro fixture', symbol: '€', flag_emoji: '🇪🇺', country_codes: ['EU'], country_names: ['Fixture Europe']},
        {code: 'JPY', name: 'Yen fixture', symbol: '¥', flag_emoji: '🇯🇵', country_codes: ['JP'], country_names: ['Fixture Japan']},
        {code: 'USD', name: 'Dollar fixture', symbol: '$', flag_emoji: '🇺🇸', country_codes: ['US'], country_names: ['Fixture United States']},
    ],
}));

const SCHEMA = [
    {key: 'quote_currency', type: 'currency', label: 'Quote currency'},
    {key: 'region', type: 'string', label: 'Region'},
    {key: 'vs_currency', type: 'select', label: 'Quote', options: ['EUR', 'USD']},
    {key: 'lang', type: 'select', label: 'Language', options: ['en', 'it']},
];

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => cleanup());

describe('EnricherParamsForm', () => {
    it('a currency parameter is chosen with the searchable currency select', async () => {
        const onchange = vi.fn();
        render(EnricherParamsForm, {code: 'demo', schema: SCHEMA, values: {quote_currency: 'EUR', region: 'eu'}, onchange});

        const field = screen.getByTestId('enricher-param-demo-quote_currency');
        await fireEvent.click(within(field).getByTestId('enricher-param-demo-quote_currency-trigger'));
        expect(within(field).getByTestId('enricher-param-demo-quote_currency-search'), 'a search field').toBeInTheDocument();
        await fireEvent.click(within(field).getByTestId('search-select-option-USD'));

        expect(onchange).toHaveBeenLastCalledWith({quote_currency: 'USD', region: 'eu'});
    });

    it('a select of currencies is the searchable currency select, restricted to its options', async () => {
        const onchange = vi.fn();
        render(EnricherParamsForm, {code: 'demo', schema: SCHEMA, values: {vs_currency: 'EUR'}, onchange});

        const field = screen.getByTestId('enricher-param-demo-vs_currency');
        await fireEvent.click(within(field).getByTestId('enricher-param-demo-vs_currency-trigger'));
        expect(within(field).queryByTestId('search-select-option-JPY'), 'only the currencies the enricher offers').toBeNull();
        await fireEvent.click(within(field).getByTestId('search-select-option-USD'));

        expect(onchange).toHaveBeenLastCalledWith({vs_currency: 'USD'});
        expect(screen.getByTestId('enricher-param-demo-lang-button'), 'any other select stays a plain one').toBeInTheDocument();
    });

    it('a parameter without options stays a text field', () => {
        render(EnricherParamsForm, {code: 'demo', schema: SCHEMA, values: {}, onchange: vi.fn()});

        expect((screen.getByTestId('enricher-param-demo-region') as HTMLInputElement).type).toBe('text');
    });
});
