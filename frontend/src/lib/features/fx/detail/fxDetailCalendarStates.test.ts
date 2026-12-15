/**
 * The pure parts of the FX pair page's rolling return: the compared pairs and the compared lines by state. Invented data.
 */
import {describe, expect, it} from 'vitest';
import type {SignalConfig} from '$lib/features/signals';
import {fxAssetViewStates, fxPairTargets, fxPairViewStates} from './fxDetailCalendarStates';

const config = (id: string, signalType: string, params: Record<string, unknown> = {}) => ({id, signalType, params}) as unknown as SignalConfig;

describe('fxPairTargets', () => {
    it('keeps the fx-pair signals that name a pair, each the way its signal shows it', () => {
        const signals = [config('a', 'fx-pair', {pairSlug: 'GBP-USD', _inverted: true}), config('b', 'fx-pair', {pairSlug: 'CHF-USD'}), config('c', 'fx-pair', {}), config('d', 'ema', {pairSlug: 'JPY-USD'})];

        expect(fxPairTargets(signals)).toEqual([
            {configId: 'a', pairSlug: 'GBP-USD', inverted: true},
            {configId: 'b', pairSlug: 'CHF-USD', inverted: false},
        ]);
    });
});

describe('fxAssetViewStates', () => {
    it('groups the asset ids by state, ascending, and leaves out a view still loading', () => {
        const views = new Map([
            [12, {state: 'ready' as const}],
            [3, {state: 'ready' as const}],
            [5, {state: 'error' as const}],
            [7, {state: 'loading' as const}],
        ]);

        expect(fxAssetViewStates(views)).toEqual({ready: [3, 12], partial: [], unavailable: [], error: [5]});
    });
});

describe('fxPairViewStates', () => {
    it('groups the signals by the state of their view, without one on the page’s own pair', () => {
        const targets = [
            {configId: 'a', pairSlug: 'GBP-USD', inverted: false},
            {configId: 'own', pairSlug: 'EUR-USD', inverted: false},
            {configId: 'b', pairSlug: 'CHF-USD', inverted: false},
            {configId: 'unanswered', pairSlug: 'JPY-USD', inverted: false},
        ];
        const views = new Map([
            ['a', {state: 'partial' as const}],
            ['own', {state: 'ready' as const}],
            ['b', {state: 'unavailable' as const}],
        ]);

        expect(fxPairViewStates(targets, views, 'EUR-USD')).toEqual({ready: [], partial: ['a'], unavailable: ['b'], error: []});
    });
});
