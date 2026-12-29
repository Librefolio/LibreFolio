// @vitest-environment jsdom
/**
 * A currency drawn before the list of currencies is in gets its flag, and its symbol, when the list arrives: what a page
 * opened directly shows, whose figures do not wait for the list.
 *
 * Read on the pieces that draw it, never on a helper alone: an amount as HTML and as plain text, a pair, the line of a
 * compared pair, the signals panel. The list is the real store's and stays for the whole file, so each case loads a list
 * in another language with currencies no earlier case has named.
 */
import {flushSync} from 'svelte';
import {beforeEach, expect, it, vi} from 'vitest';

const list = vi.hoisted(() => vi.fn());
vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: (_target, property) => (property === 'list_currencies_api_v1_utilities_currencies_get' ? list : vi.fn(async () => undefined))}),
}));

import {render, screen, setupI18n} from '$test/component';
import CurrencyAmount from '$lib/components/ui/display/CurrencyAmount.svelte';
import ShortPositionsNote from '$lib/features/dashboard/ShortPositionsNote.svelte';
import {renderCalendarPairComparisons} from '$lib/features/signals/chartSignalRendering';
import type {SignalConfig} from '$lib/features/signals/ChartSignal';
import ChartSignalsSection from '$lib/features/signals/components/ChartSignalsSection.svelte';
import {ensureCurrenciesLoaded} from '$lib/stores/reference/currencyStore';
import {formatCurrencyAmountPlain, formatCurrencyPairHtml} from './currencyFormat';

const STYLE: SignalConfig['style'] = {color: '#ec4899', lineWidth: 2, lineType: 'solid', markerStart: null, markerEnd: null};
const pairSignal = (pairSlug: string): SignalConfig => ({id: 'pair', signalType: 'fx-pair', params: {pairSlug}, style: STYLE});

/** A list on its way, asked in `language` by the page: it answers only when the case says so. A piece that asks for it too joins this one. */
function listOnItsWay(language: string, ...items: Array<[code: string, symbol: string, flag: string]>): () => Promise<void> {
    let answer = () => {};
    list.mockReturnValue(new Promise((resolve) => (answer = () => resolve({items: items.map(([code, symbol, flag_emoji]) => ({code, name: code, symbol, flag_emoji}))}))));
    const loaded = ensureCurrenciesLoaded(language);
    return async () => {
        answer();
        await loaded;
        flushSync();
    };
}

beforeEach(async () => {
    await setupI18n('en');
});

it('an amount and a pair get their symbol and flag, and read as if the list had been there from the start', async () => {
    const listArrives = listOnItsWay('en', ['USD', '$', '🇺🇸'], ['EUR', '€', '🇪🇺']);
    const amount = render(CurrencyAmount, {amount: 12, code: 'USD'}).container;
    render(ShortPositionsNote, {shorts: {total: '34'}, currency: 'USD', testId: 'owed'});
    let pair = '';
    const dispose = $effect.root(() => {
        const drawn = $derived(formatCurrencyPairHtml('USD', 'EUR'));
        $effect(() => {
            pair = drawn;
        });
    });
    flushSync();
    expect(amount.textContent, 'barrier: the amount is drawn before the list').toContain('USD');
    expect(amount.textContent).not.toContain('🇺🇸');

    await listArrives();

    expect(amount.textContent).toContain('$ 🇺🇸 USD');
    expect(screen.getByTestId('owed')).toHaveTextContent(formatCurrencyAmountPlain(34, 'USD'));
    expect(screen.getByTestId('owed')).toHaveTextContent('🇺🇸');
    expect(pair).toBe(formatCurrencyPairHtml('USD', 'EUR'));
    expect(pair).toContain('🇪🇺');
    dispose();
});

it('the line of a compared pair, on a card of a list, gets the two flags', async () => {
    const listArrives = listOnItsWay('it', ['CHF', 'CHF', '🇨🇭'], ['GBP', '£', '🇬🇧']);
    const labels: string[] = [];
    const dispose = $effect.root(() => {
        const lines = $derived(renderCalendarPairComparisons([pairSignal('CHF-GBP')], new Map([['pair', {state: 'ready', points: []}]]) as never));
        $effect(() => {
            labels.push(lines[0].label);
        });
    });
    flushSync();

    await listArrives();

    expect(labels).toEqual(['🏳️ CHF → 🏳️ GBP', '🇨🇭 CHF → 🇬🇧 GBP']);
    dispose();
});

it('the signals panel opened before the list gets the flags of its pair and of the compared asset', async () => {
    const listArrives = listOnItsWay('fr', ['JPY', '¥', '🇯🇵'], ['SEK', 'kr', '🇸🇪'], ['NOK', 'kr', '🇳🇴']);
    render(ChartSignalsSection, {
        signals: [pairSignal('JPY-SEK'), {id: 'asset', signalType: 'asset-comparison', params: {assetId: '7'}, style: STYLE}],
        availablePairs: ['JPY-SEK'],
        availableAssets: [{id: 7, display_name: 'Peer', currency: 'NOK'}],
    });
    expect(screen.getByTestId('signal-card-pair'), 'barrier: the pair is drawn before the list').toHaveTextContent('🏳️ JPY ↔ 🏳️ SEK');
    expect(screen.getByTestId('signal-card-asset')).toHaveTextContent('🏳️ NOK');

    await listArrives();

    expect(screen.getByTestId('signal-card-pair')).toHaveTextContent('🇯🇵 JPY ↔ 🇸🇪 SEK');
    expect(screen.getByTestId('signal-card-asset')).toHaveTextContent('🇳🇴 NOK');
});
