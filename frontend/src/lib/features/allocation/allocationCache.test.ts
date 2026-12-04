/**
 * The session cache of the «Allocazione» answers (ALLOC-2), driven as the tab drives it: through controllers, the real
 * portfolio signal bus and the real session boundary. Only the backend is a mock, one for every controller, so a count of
 * its calls is a count of requests.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';
import type {PortfolioScope} from '$lib/features/portfolio-view/portfolioDataScope';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {notifyPortfolioMutation, notifyPricesCaughtUp, requestPortfolioRefresh} from '$lib/stores/portfolio/portfolioMutation';
import {resetAllocationCache} from './allocationCache';
import {createAllocationController, type AllocationControllerDeps} from './allocationController.svelte';
import {emptyFilters} from './allocationFilters';
import {makeView} from './allocation.fixture';
import type {AllocationAsk} from './allocationQuery';

const scope: PortfolioScope = {brokerIds: [1], start: '2025-11-23', end: '2026-11-23', currency: 'EUR', fullShare: false};
const ask = (overrides: Partial<AllocationAsk> = {}): AllocationAsk => ({scope, dimension: 'sector', filters: emptyFilters(), ...overrides});
const withHistory = () => ask({includeHistory: true});
const answer = (base: string) => makeView({base});
type View = ReturnType<typeof makeView>;

function deferred() {
    let resolve!: (value: View) => void;
    let reject!: (error: unknown) => void;
    const promise = new Promise<View>((res, rej) => ((resolve = res), (reject = rej)));
    return {promise, resolve, reject};
}

const fetch = vi.fn<AllocationControllerDeps['fetch']>();
/** A tab's controller: a new one is the tab opened again. */
const open = (create = createAllocationController) => create('allocation-filters:dashboard', {fetch, read: () => '', write: () => {}});

/** Puts an answer in the cache, as an earlier opening of the tab would have. */
async function answered(question: AllocationAsk, base: string): Promise<void> {
    fetch.mockResolvedValueOnce(answer(base));
    const tab = open();
    await tab.load(question);
    expect(tab.response?.base, 'premise: the question was answered by the backend').toBe(base);
    tab.dispose();
}

/** The next request stays on its way until the test answers it. */
function pendingRequest() {
    const pending = deferred();
    fetch.mockReturnValueOnce(pending.promise);
    return pending;
}

beforeEach(() => {
    resetAllocationCache();
    fetch.mockReset();
    // A request nobody announced is a failure of the test, not an answer.
    fetch.mockRejectedValue(new Error('unexpected request'));
});

describe('an answer is asked once', () => {
    it('shows the held answer at once to a tab opened again, and asks nothing', async () => {
        await answered(ask(), '100');

        const tab = open();
        const done = tab.load(ask());
        expect(tab.response?.base, 'on screen before anything is awaited').toBe('100');
        expect(tab.loading).toBe(false);
        await done;
        expect(tab.failed).toBe(false);
        expect(fetch).toHaveBeenCalledTimes(1);
    });

    it('holds one answer per question: another one is asked', async () => {
        await answered(ask(), '100');
        await answered(ask({dimension: 'type'}), '200');
        await answered(ask({scope: {...scope, currency: 'USD'}}), '300');

        const tab = open();
        await tab.load(ask());
        expect(tab.response?.base).toBe('100');
        expect(fetch).toHaveBeenCalledTimes(3);
    });

    it('a held answer takes the screen and the busy flag from an older request still on its way', async () => {
        await answered(ask(), '100');
        const pending = pendingRequest();
        const tab = open();
        const slow = tab.load(ask({dimension: 'type'}));
        expect(tab.loading).toBe(true);

        const hit = tab.load(ask());
        expect(tab.loading).toBe(false);
        expect(tab.response?.base).toBe('100');
        await hit;

        pending.resolve(answer('LATE'));
        await slow;
        expect(tab.response?.base, 'the older answer never takes the screen back').toBe('100');
        expect(tab.loading).toBe(false);

        // It is still the answer to its own question.
        await tab.load(ask({dimension: 'type'}));
        expect(tab.response?.base).toBe('LATE');
        expect(fetch).toHaveBeenCalledTimes(2);
    });
});

describe('a signal of the portfolio bus marks the answers stale, and keeps them', () => {
    const signals: Array<[string, () => void]> = [
        ['a committed transaction', () => notifyPortfolioMutation('POST', '/api/v1/transactions/commit')],
        ['a profile refresh that saved a voice', () => notifyPortfolioMutation('POST', '/api/v1/assets/profile/refresh', {results: [{asset_id: 1, written: ['sectors']}]})],
        ['«Aggiorna»', () => requestPortfolioRefresh()],
        ['a price catch-up', () => notifyPricesCaughtUp()],
    ];

    it.each(signals)('after %s: the old answer on screen at once, asked again once, replaced by the new one', async (_name, signal) => {
        await answered(ask(), '100');
        await answered(ask({dimension: 'type'}), '110');
        signal();
        expect(fetch, 'a signal asks nothing by itself').toHaveBeenCalledTimes(2);

        const pending = pendingRequest();
        const tab = open();
        const done = tab.load(ask());
        expect(tab.response?.base).toBe('100');
        expect(tab.loading).toBe(true);
        expect(fetch).toHaveBeenCalledTimes(3);
        pending.resolve(answer('200'));
        await done;
        expect(tab.response?.base).toBe('200');
        expect(tab.loading).toBe(false);

        await tab.load(ask());
        expect(fetch, 'the new answer is fresh').toHaveBeenCalledTimes(3);

        // Every answer was marked, not only the first one asked again.
        fetch.mockResolvedValueOnce(answer('210'));
        await tab.load(ask({dimension: 'type'}));
        expect(tab.response?.base).toBe('210');
        expect(fetch).toHaveBeenCalledTimes(4);
    });

    it('a request that writes nothing marks nothing', async () => {
        await answered(ask(), '100');
        notifyPortfolioMutation('POST', '/api/v1/assets/profile/refresh', {results: [{asset_id: 1, written: []}]});
        notifyPortfolioMutation('POST', '/api/v1/transactions/validate');

        await open().load(ask());
        expect(fetch).toHaveBeenCalledTimes(1);
    });

    it('a failed re-ask keeps the old answer and says it failed; a retry asks again', async () => {
        await answered(ask(), '100');
        requestPortfolioRefresh();

        fetch.mockRejectedValueOnce(new Error('boom'));
        const tab = open();
        await tab.load(ask());
        expect(tab.failed).toBe(true);
        expect(tab.loading).toBe(false);
        expect(tab.response?.base).toBe('100');

        fetch.mockResolvedValueOnce(answer('200'));
        const retry = tab.load(ask());
        expect(tab.failed).toBe(false);
        await retry;
        expect(tab.response?.base).toBe('200');
        expect(fetch).toHaveBeenCalledTimes(3);
    });

    it('a first failure stores nothing: the question is asked again', async () => {
        fetch.mockRejectedValueOnce(new Error('boom'));
        const tab = open();
        await tab.load(ask());
        expect(tab.failed).toBe(true);
        expect(tab.response).toBeNull();

        fetch.mockResolvedValueOnce(answer('100'));
        await tab.load(ask());
        expect(tab.response?.base).toBe('100');
        expect(fetch).toHaveBeenCalledTimes(2);
    });
});

describe('a question without the history and the answer with it', () => {
    it('is served by the answer with the history', async () => {
        await answered(withHistory(), 'WITH');

        const tab = open();
        await tab.load(ask());
        expect(tab.response?.base).toBe('WITH');
        expect(fetch).toHaveBeenCalledTimes(1);
    });

    it('takes the fresher of the two: the answer with the history, asked after a write', async () => {
        await answered(ask(), 'OWN-OLD');
        requestPortfolioRefresh();
        await answered(withHistory(), 'WITH-NEW');

        const tab = open();
        await tab.load(ask());
        expect(tab.response?.base).toBe('WITH-NEW');
        expect(tab.loading).toBe(false);
        expect(fetch).toHaveBeenCalledTimes(2);
    });

    it('takes the fresher of the two: its own answer, asked after a write', async () => {
        await answered(withHistory(), 'WITH-OLD');
        requestPortfolioRefresh();
        // Shown the old answer with the history, it still asks: that one is stale.
        const pending = pendingRequest();
        const first = open();
        const done = first.load(ask());
        expect(first.response?.base).toBe('WITH-OLD');
        pending.resolve(answer('OWN-NEW'));
        await done;

        const tab = open();
        await tab.load(ask());
        expect(tab.response?.base).toBe('OWN-NEW');
        expect(fetch).toHaveBeenCalledTimes(2);
    });

    it('never serves a question with the history by an answer without it', async () => {
        await answered(ask(), 'OWN');

        const pending = pendingRequest();
        const tab = open();
        const done = tab.load(withHistory());
        expect(tab.response, 'nothing held answers it').toBeNull();
        expect(tab.loading).toBe(true);
        expect(fetch).toHaveBeenCalledTimes(2);
        expect(fetch.mock.calls[1][0]).toMatchObject({include_history: true});
        pending.resolve(answer('WITH'));
        await done;
        expect(tab.response?.base).toBe('WITH');
    });
});

describe('one request in flight per question', () => {
    it('is joined by the tab opened again while it is on its way', async () => {
        const pending = pendingRequest();
        const first = open();
        const a = first.load(ask());
        first.dispose();
        const second = open();
        const b = second.load(ask());
        expect(second.loading).toBe(true);
        expect(fetch).toHaveBeenCalledTimes(1);

        pending.resolve(answer('100'));
        await Promise.all([a, b]);
        expect(second.response?.base).toBe('100');
        expect(second.loading).toBe(false);
        expect(first.response, 'the tab that is gone takes nothing').toBeNull();
        expect(fetch).toHaveBeenCalledTimes(1);
    });

    it('its failure reaches the caller that joined it', async () => {
        const pending = pendingRequest();
        const first = open();
        const second = open();
        const a = first.load(ask());
        const b = second.load(ask());
        pending.reject(new Error('boom'));
        await Promise.all([a, b]);
        expect(first.failed).toBe(true);
        expect(second.failed).toBe(true);
        expect(fetch).toHaveBeenCalledTimes(1);
    });

    it.each(['the newer answer first', 'the older answer first'])('is not joined after a write, and the older answer never overwrites the newer: %s', async (order) => {
        const older = pendingRequest();
        const before = open();
        const a = before.load(ask());
        notifyPortfolioMutation('POST', '/api/v1/transactions/commit');
        const newer = pendingRequest();
        const after = open();
        const b = after.load(ask());
        expect(fetch, 'a question that left before the write cannot answer for after it').toHaveBeenCalledTimes(2);

        if (order === 'the newer answer first') {
            newer.resolve(answer('NEW'));
            await b;
            older.resolve(answer('OLD'));
            await a;
        } else {
            older.resolve(answer('OLD'));
            await a;
            expect(after.loading, 'the newer request is still awaited').toBe(true);
            newer.resolve(answer('NEW'));
            await b;
        }
        expect(after.response?.base).toBe('NEW');

        const reopened = open();
        await reopened.load(ask());
        expect(reopened.response?.base).toBe('NEW');
        expect(reopened.loading).toBe(false);
        expect(fetch).toHaveBeenCalledTimes(2);
    });
});

describe('a change of account', () => {
    // The first resolution of the identity runs no resetter: only the user in the key keeps what was asked before it away.
    // It happens once per module instance, hence fresh modules.
    it('at the first resolution of the identity, serves nothing asked before it, in flight included', async () => {
        vi.resetModules();
        const session = await import('$lib/stores/app/clientSession');
        const controllers = await import('./allocationController.svelte');
        const early = () => open(controllers.createAllocationController);

        fetch.mockResolvedValueOnce(answer('NOBODY'));
        await early().load(ask());
        const pending = pendingRequest();
        const asking = early();
        const inFlight = asking.load(ask({dimension: 'type'}));

        session.transitionClientSession('first-user');

        const held = pendingRequest();
        const tab = early();
        const done = tab.load(ask());
        expect(tab.response, 'an answer asked before the account was known').toBeNull();
        held.resolve(answer('MINE'));
        await done;

        const own = pendingRequest();
        const other = early();
        const typed = other.load(ask({dimension: 'type'}));
        expect(fetch, 'the request in flight is not joined').toHaveBeenCalledTimes(4);
        pending.resolve(answer('LATE'));
        await inFlight;
        expect(asking.response).toBeNull();
        expect(other.response).toBeNull();
        own.resolve(answer('MINE-TYPE'));
        await typed;
        expect(other.response?.base).toBe('MINE-TYPE');
    });

    it('never serves one account the answer of another, and forgets it', async () => {
        transitionClientSession('user-a');
        await answered(ask(), 'A');

        transitionClientSession('user-b');
        const pending = pendingRequest();
        const b = open();
        const done = b.load(ask());
        expect(b.response).toBeNull();
        expect(fetch).toHaveBeenCalledTimes(2);
        pending.resolve(answer('B'));
        await done;
        expect(b.response?.base).toBe('B');

        // Back to the first account: the user in the key would still match, so this is the reset.
        transitionClientSession('user-a');
        const again = pendingRequest();
        const a = open();
        const asked = a.load(ask());
        expect(a.response, 'a change of account forgets everything').toBeNull();
        expect(fetch).toHaveBeenCalledTimes(3);
        again.resolve(answer('A-AGAIN'));
        await asked;
        expect(a.response?.base).toBe('A-AGAIN');
    });

    it.each(['answers', 'fails'])('drops a request in flight when the account changes, whether it %s', async (outcome) => {
        transitionClientSession('user-c');
        const stale = pendingRequest();
        const before = open();
        const a = before.load(ask());

        transitionClientSession('user-d');
        const own = pendingRequest();
        const after = open();
        const b = after.load(ask());
        expect(fetch, 'not joined').toHaveBeenCalledTimes(2);

        if (outcome === 'answers') stale.resolve(answer('C'));
        else stale.reject(new Error('boom'));
        await a;
        expect(before.response).toBeNull();
        expect(before.failed).toBe(false);
        expect(after.response).toBeNull();
        expect(after.loading).toBe(true);

        own.resolve(answer('D'));
        await b;
        expect(after.response?.base).toBe('D');

        const reopened = open();
        await reopened.load(ask());
        expect(reopened.response?.base).toBe('D');
        expect(fetch).toHaveBeenCalledTimes(2);
    });
});
