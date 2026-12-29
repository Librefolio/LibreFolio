// @vitest-environment jsdom
/**
 * currencyFlag — a flag read before the list of currencies is in turns into the currency's own when the list arrives, with
 * nothing to watch for whoever reads it (jsdom: effects run, as `seriesRoles.reactive.svelte.test.ts` explains).
 */
import {flushSync} from 'svelte';
import {expect, it, vi} from 'vitest';

const list = vi.hoisted(() => vi.fn());
vi.mock('$lib/api', () => ({zodiosApi: {list_currencies_api_v1_utilities_currencies_get: list}}));

import {ensureCurrenciesLoaded} from '$lib/stores/reference/currencyStore';
import {currencyFlag} from './currencyFlag.svelte';

it('follows the list of currencies when it arrives; a code the list does not know keeps the white flag', async () => {
    list.mockResolvedValue({items: [{code: 'USD', name: 'US Dollar', symbol: '$', flag_emoji: '🇺🇸'}]});
    const seen: string[] = [];
    const dispose = $effect.root(() => {
        const flags = $derived(`${currencyFlag('USD')} ${currencyFlag('XXQ')}`);
        $effect(() => {
            seen.push(flags);
        });
    });
    flushSync();

    await ensureCurrenciesLoaded('en');
    flushSync();

    expect(seen).toEqual(['🏳️ 🏳️', '🇺🇸 🏳️']);
    dispose();
});
