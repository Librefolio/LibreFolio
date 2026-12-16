/**
 * What the asset and FX pages do to get the signal catalogue of their domain: the store's definitions, or, when the
 * server cannot give them, the local ones with a line in the console. It never throws.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import type {SignalDefinition} from './ChartSignal';
import {loadSignalCatalog} from './loadSignalCatalog';
import {getLocalSignalDefinitions} from './registry';

const {load} = vi.hoisted(() => ({load: vi.fn()}));

vi.mock('./signalCatalogStore.svelte', () => ({signalCatalogStore: {load}}));

const DEFINITIONS = [{type: 'synthetic-signal', source: 'backend'}] as unknown as SignalDefinition[];

beforeEach(() => {
    load.mockReset();
    load.mockResolvedValue(DEFINITIONS);
    vi.spyOn(console, 'error').mockImplementation(() => undefined);
});

afterEach(() => {
    vi.restoreAllMocks();
});

describe.each(['asset', 'fx'] as const)('loadSignalCatalog — %s', (domain) => {
    it('gives the definitions of the store, not forced unless asked', async () => {
        await expect(loadSignalCatalog(domain)).resolves.toEqual({definitions: DEFINITIONS, failed: false});

        expect(load.mock.calls).toEqual([[domain, false]]);
        expect(console.error).not.toHaveBeenCalled();
    });

    it('asks the store to read again when forced', async () => {
        await loadSignalCatalog(domain, true);

        expect(load.mock.calls).toEqual([[domain, true]]);
    });
});

describe('loadSignalCatalog — a catalogue the server cannot give', () => {
    it.each([
        {domain: 'fx' as const, message: 'Failed to load FX signal catalog:'},
        {domain: 'asset' as const, message: 'Failed to load Asset signal catalog:'},
    ])('keeps the local definitions and says so in the console, for $domain', async ({domain, message}) => {
        const failure = new Error('synthetic catalogue failure');
        load.mockRejectedValue(failure);

        const answer = await loadSignalCatalog(domain);

        expect(answer).toEqual({definitions: getLocalSignalDefinitions(), failed: true});
        expect(answer.definitions.length, 'the local registry is not empty').toBeGreaterThan(0);
        expect(vi.mocked(console.error).mock.calls).toEqual([[message, failure]]);
    });
});
