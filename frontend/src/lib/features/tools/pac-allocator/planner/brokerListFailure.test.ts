// @vitest-environment jsdom
/**
 * A Broker list that could not be read is not «you own no Broker» (BRK-1).
 *
 * Subject. `ensureBrokersLoaded()` resolves also when its request fails, so `loadCopyScope` answered `[]`: the copy
 * dialogs said the user owns no Broker, the FX cards too, and the `catch` each caller already had never ran. It throws
 * now, and every caller shows the sentence it already had.
 *
 * Nothing between the screen and the request is stubbed: the real scope, the real Broker store, the real API client. The
 * list request fails as with the server off (`__tests__/noNetwork.ts`); where an answer is needed, only that one call is
 * answered. A stubbed `loadCopyScope` would prove nothing: the callers' `catch` always worked.
 *
 * Covered: the three copy dialogs, the FX step's reader and the reader of the added Assets, each on screen. Not covered:
 * the re-read before «Calcola» (`PlannerShell`, the shell has no component test), and the Targets step, which reads
 * rates without a notice of its own.
 *
 * States are read from test ids and `aria-busy`, never from a translation.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi, type MockInstance} from 'vitest';
import type {Component} from 'svelte';
import {zodiosApi} from '$lib/api';
import {cleanup, render, screen, setupI18n, waitFor} from '$test/component';
import {getClientSessionGeneration, transitionClientSession} from '$lib/stores/app/clientSession';
import {resetBrokerStore} from '$lib/stores/reference/brokerStore';
import {AddedAssetFacts} from './assetRead.svelte';
import {draftAssetFromInfo} from './copies';
import {PlannerDraft} from './draft.svelte';
import {FxRateReader} from './fxRead.svelte';
import {loadCopyScope, selectableIds} from './scope';
import AssetsStep from './steps/AssetsStep.svelte';
import BrokerScopeCopyDialog from './steps/BrokerScopeCopyDialog.svelte';
import DistributionDialog from './steps/DistributionDialog.svelte';
import FxStep from './steps/FxStep.svelte';
import OwnedAssetsDialog from './steps/OwnedAssetsDialog.svelte';

const SCOPE_ERROR_KEY = 'tools.pacAllocator.planner.copy.scopeError';
const EUR_USD = 'EUR/USD';

type ListAnswer = Awaited<ReturnType<typeof zodiosApi.list_brokers_api_v1_brokers_get>>;

function answer(...items: {id: number; name: string; user_role: string}[]): ListAnswer {
    return {items, inaccessible: []} as unknown as ListAnswer;
}

/** The list request. It goes out for real, and fails, until a test answers it. */
let listRead: MockInstance<typeof zodiosApi.list_brokers_api_v1_brokers_get>;
let nextUser = 900;

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    transitionClientSession(++nextUser);
    resetBrokerStore();
    // The API client writes each failed request; that is its job, not this file's subject.
    vi.spyOn(console, 'error').mockImplementation(() => {});
    listRead = vi.spyOn(zodiosApi, 'list_brokers_api_v1_brokers_get');
});

afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
});

function draftWithAnAsset(): PlannerDraft {
    const draft = new PlannerDraft('EUR');
    draft.addAsset(draftAssetFromInfo({id: 11, display_name: 'Apple', identifier_ticker: 'AAPL', asset_type: 'STOCK', icon_url: null, active: true}));
    return draft;
}

function draftNeedingARate(): PlannerDraft {
    const draft = new PlannerDraft('USD');
    draft.addContribution('EUR', 'EUR savings');
    expect(draft.requiredPairs, 'precondition: one pair to read').toEqual([EUR_USD]);
    return draft;
}

describe('loadCopyScope', () => {
    it('throws when the Broker list could not be read', async () => {
        await expect(loadCopyScope()).rejects.toThrow();
        expect(listRead).toHaveBeenCalledTimes(1);
        // The failure is the request's own: the API client wrote it.
        expect(console.error).toHaveBeenCalledWith('[API]', expect.stringContaining('/brokers'), expect.anything());
    });

    it('asks again after a failure, so «Retry» can succeed', async () => {
        await loadCopyScope().catch(() => undefined);
        listRead.mockResolvedValue(answer({id: 7, name: 'Broker probe', user_role: 'OWNER'}));
        expect(selectableIds(await loadCopyScope())).toEqual([7]);
        expect(listRead).toHaveBeenCalledTimes(2);
    });

    it('a user with no Broker gets an empty list, not an error', async () => {
        listRead.mockResolvedValue(answer());
        await expect(loadCopyScope()).resolves.toEqual([]);
    });

    it('a Broker the user does not own stays listed and not selectable', async () => {
        listRead.mockResolvedValue(answer({id: 8, name: 'Shared probe', user_role: 'VIEWER'}));
        const scope = await loadCopyScope();
        expect(scope.map((broker) => [broker.id, broker.selectable])).toEqual([[8, false]]);
    });
});

/** Name, component, its own props and the test id it draws under the PAC's profile. */
const DIALOGS: [string, Component<any>, Record<string, unknown>, string][] = [
    ['«Choose existing Brokers»', BrokerScopeCopyDialog, {kind: 'brokers', oncopied: vi.fn()}, 'pac-planner-broker-copy'],
    ['«Copy cash from Brokers»', BrokerScopeCopyDialog, {kind: 'liquidity', oncopied: vi.fn()}, 'pac-planner-liquidity-copy'],
    ['«Add the Assets you hold»', OwnedAssetsDialog, {onadded: vi.fn()}, 'pac-planner-owned-assets'],
    ['«Copy current distribution»', DistributionDialog, {}, 'pac-planner-distribution'],
];

describe.each(DIALOGS)('%s', (_name, dialog, props, testid) => {
    function open(): void {
        render(dialog, {props: {...props, draft: draftWithAnAsset(), accountGeneration: getClientSessionGeneration(), onclose: vi.fn()}});
    }

    it('says the list could not be read, and is not left busy', async () => {
        open();
        await screen.findByTestId(`${testid}-scope-error`);
        expect(screen.queryByTestId(`${testid}-no-owner`)).toBeNull();
        expect(screen.getByTestId(`${testid}-body`)).toHaveAttribute('aria-busy', 'false');
        expect(screen.getByTestId(`${testid}-apply`)).toBeDisabled();
    });

    it('a user who really owns no Broker is still told so', async () => {
        listRead.mockResolvedValue(answer());
        open();
        await screen.findByTestId(`${testid}-no-owner`);
        expect(screen.queryByTestId(`${testid}-scope-error`)).toBeNull();
    });
});

describe('the FX step', () => {
    it('keeps the pair to be read, and does not call the user ownerless', async () => {
        const draft = draftNeedingARate();
        const reader = new FxRateReader();
        await reader.read(draft, [EUR_USD], getClientSessionGeneration());
        expect(reader.error?.key).toBe(SCOPE_ERROR_KEY);
        expect([reader.busy, reader.canRetry, reader.ownerless(draft, EUR_USD)]).toEqual([false, true, false]);
        expect(reader.pending(draft)).toEqual([EUR_USD]);
    });

    it('a user with no Broker is still marked ownerless, with no error', async () => {
        listRead.mockResolvedValue(answer());
        const draft = draftNeedingARate();
        const reader = new FxRateReader();
        await reader.read(draft, [EUR_USD], getClientSessionGeneration());
        expect([reader.error, reader.busy, reader.ownerless(draft, EUR_USD)]).toEqual([null, false, true]);
    });

    it('shows the sentence with «Retry», and is not left busy', async () => {
        render(FxStep, {props: {draft: draftNeedingARate(), accountGeneration: getClientSessionGeneration()}});
        await screen.findByTestId('pac-planner-fx-read-error');
        expect(screen.getByTestId('pac-planner-fx-read-retry')).toBeInTheDocument();
        expect(screen.getByTestId('pac-planner-fx')).toHaveAttribute('data-busy', 'false');
    });
});

describe('the Assets added by search', () => {
    it('keeps the Asset to be read again', async () => {
        const reader = new AddedAssetFacts();
        await reader.read(draftWithAnAsset(), [11], getClientSessionGeneration());
        expect(reader.error?.key).toBe(SCOPE_ERROR_KEY);
        expect([reader.busy, reader.canRetry, reader.waiting.length]).toEqual([false, true, 0]);
    });

    it('the step shows the sentence with «Retry»', async () => {
        render(AssetsStep, {props: {draft: draftWithAnAsset(), accountGeneration: getClientSessionGeneration()}});
        await screen.findByTestId('pac-planner-assets-price-error');
        expect(screen.getByTestId('pac-planner-assets-read-retry')).toBeInTheDocument();
        await waitFor(() => expect(screen.getByTestId('pac-planner-assets-read-retry')).toBeEnabled());
    });
});
