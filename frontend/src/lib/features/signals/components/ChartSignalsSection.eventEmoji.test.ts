// @vitest-environment jsdom
/**
 * ChartSignalsSection — the emoji of an event badge is the backend's (K7a L11, D0 duplicates).
 *
 * The card's badges count the events a signal drew (`eventCounts`: one badge per type). They kept a table of their own
 * (💎 interest, 🔧 adjustment, 📅 maturity) that disagreed with the backend's (📈, 📊, 🏁). They now ask the transaction type store
 * (`getEventTypeEmoji`), which the section also asks to load. The store is a stub that writes the type itself, so the test reads where
 * the emoji comes from.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {cleanup, render, screen, setupI18n, waitFor} from '$test/component';

const ensureTypesLoaded = vi.hoisted(() => vi.fn(async () => undefined));

vi.mock('$lib/stores/reference/currencyStore', () => ({
    currencyStoreVersion: {subscribe: vi.fn(() => () => {})},
    ensureCurrenciesLoaded: vi.fn(async () => undefined),
    getCurrencyInfo: vi.fn(() => ({flag_emoji: ''})),
}));

vi.mock('$lib/stores/reference/assetStore', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/stores/reference/assetStore')>()),
    ensureAssetsLoaded: vi.fn(async () => undefined),
}));

vi.mock('$lib/features/transactions/transactionTypeStore', async () => {
    const {writable} = await import('svelte/store');
    return {ensureTypesLoaded, getEventTypeEmoji: (type: string | null | undefined) => `<${type}>`, typesVersion: writable(0)};
});

import ChartSignalsSection, {type SignalDataSummary} from './ChartSignalsSection.svelte';
import type {SignalConfig} from '$lib/features/signals';

const SIGNAL: SignalConfig = {
    id: 'sig-1',
    signalType: 'sma',
    params: {window: 20},
    style: {color: '#3b82f6', lineWidth: 2, lineType: 'solid', markerStart: null, markerEnd: null},
};

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => cleanup());

describe('ChartSignalsSection — the event badges', () => {
    const summary: SignalDataSummary = {pointCount: 260, eventCounts: {INTEREST: 2, MATURITY_SETTLEMENT: 1}, firstDate: '2025-12-15', inputFirstDate: '2025-12-11'};

    it('write the store’s emoji of each type with its count', async () => {
        const {container} = render(ChartSignalsSection, {signals: [SIGNAL], definitions: [], signalSummaries: new Map([[SIGNAL.id, summary]]), signalsLoading: false, dateStart: '2025-12-13'});

        await screen.findByText('sma');
        const text = container.textContent ?? '';
        expect(text).toContain('<INTEREST>2');
        expect(text).toContain('<MATURITY_SETTLEMENT>1');
        expect(text).not.toMatch(/💎|🔧|📅/);
    });

    it('ask the store to load the types', async () => {
        render(ChartSignalsSection, {signals: [SIGNAL], definitions: [], signalSummaries: new Map([[SIGNAL.id, summary]]), signalsLoading: false, dateStart: '2025-12-13'});
        await waitFor(() => expect(ensureTypesLoaded).toHaveBeenCalled());
    });
});
