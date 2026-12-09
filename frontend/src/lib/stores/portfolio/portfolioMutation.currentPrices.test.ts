import {afterAll, beforeAll, beforeEach, describe, expect, it, onTestFinished, vi} from 'vitest';

import {getClientSessionUserId, transitionClientSession} from '$lib/stores/app/clientSession';

import {currentPricesChanged, forgetCurrentPrices} from './currentPriceChange';
import {isPortfolioAffectingMutation, notifyPortfolioMutation, notifyPricesCaughtUp, registerPortfolioMutationListener, requestPortfolioRefresh, type PortfolioMutation} from './portfolioMutation';

/**
 * The Dashboard asks `POST /api/v1/assets/prices/current` every 60 s. The bus used to take each answer as a write,
 * and every write marks the report, the risk answers and the lots as old. Now an answer is a signal only when a number
 * moved (`currentPricesChanged`), and any other signal makes the next answer count again (`forgetCurrentPrices`, run
 * before the listeners). The classifier `isPortfolioAffectingMutation` does not change: it is asserted here beside the
 * new rule so the cases cannot pass on the filter alone.
 */

const CURRENT = '/api/v1/assets/prices/current';
const SYNC = '/api/v1/assets/prices/sync';

type Entry = Record<string, unknown>;

function quote(assetId: number, value: string | number | null, asOf: string | null = '2026-12-04', extra: Entry = {}): Entry {
    return {asset_id: assetId, value, currency: 'USD', as_of_date: asOf, source: 'provider:mockprov', ...extra};
}

function answer(...results: Entry[]) {
    return {results, success_count: results.length, errors: []};
}

/** A bulk price sync answer; `changed` is the number of points it wrote. */
function syncAnswer(changed: number, events = 0) {
    return {
        results: [{asset_id: 1, status: 'ok', provider_used: 'mockprov', points_fetched: 20, points_changed: changed, events_changed: events, errors: [], changed_points: null}],
        success_count: 1,
        errors: [],
        date_range: {start: '2026-12-01', end: '2026-12-04'},
        total_points_changed: changed,
    };
}

/** One listener of the bus for the test, removed when the test ends. */
function listen(name = 'a'): ReturnType<typeof vi.fn<(signal: PortfolioMutation) => void>> {
    const listener = vi.fn<(signal: PortfolioMutation) => void>();
    const stop = registerPortfolioMutationListener(`portfolioMutation.currentPrices.test:${name}`, listener);
    onTestFinished(stop);
    return listener;
}

const CURRENT_SIGNAL = {kind: 'mutation', method: 'POST', path: CURRENT};

describe('the bus: a live price answer is a signal only when a number moved', () => {
    const previousSession = getClientSessionUserId();

    beforeAll(() => {
        transitionClientSession('alloc2-bus-user');
    });
    afterAll(() => {
        transitionClientSession(previousSession);
    });
    beforeEach(() => forgetCurrentPrices());

    it('keeps POST prices/current a bus write for the classifier (a guard of what stays)', () => {
        expect(isPortfolioAffectingMutation('POST', CURRENT, answer(quote(1, '10')))).toBe(true);
        expect(isPortfolioAffectingMutation('POST', CURRENT, answer())).toBe(true);
        expect(isPortfolioAffectingMutation('POST', CURRENT, undefined)).toBe(true);
    });

    it('the rhythm: the Dashboard idle, 5 answers with the same value and date are one signal, the first one', () => {
        const listener = listen();

        for (let round = 0; round < 5; round += 1) notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5', '2026-12-04')));

        expect(
            listener.mock.calls.map(([signal]) => signal),
            'one signal for the first view, none for the four repetitions',
        ).toEqual([CURRENT_SIGNAL]);
    });

    it('sends no signal to any listener when nothing changed, not even to a second one', () => {
        const first = listen('first');
        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));
        const second = listen('second');

        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));

        expect(first, 'the first answer only').toHaveBeenCalledTimes(1);
        expect(second, 'a listener added later never sees the unchanged answer').not.toHaveBeenCalled();
    });

    it('sends the one signal to every listener', () => {
        const first = listen('first');
        const second = listen('second');

        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));

        expect(first.mock.calls.map(([signal]) => signal)).toEqual([CURRENT_SIGNAL]);
        expect(second.mock.calls.map(([signal]) => signal)).toEqual([CURRENT_SIGNAL]);
    });

    it('a value that changes in the middle of the series is a signal, and the next equal ones are not', () => {
        const listener = listen();

        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));
        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));
        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.7')));
        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.7')));
        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.7')));

        expect(listener.mock.calls.map(([signal]) => signal)).toEqual([CURRENT_SIGNAL, CURRENT_SIGNAL]);
    });

    it('a new date with the same value is a signal', () => {
        const listener = listen();

        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5', '2026-12-04')));
        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5', '2026-12-07')));

        expect(listener).toHaveBeenCalledTimes(2);
    });

    it('two assets, one moving, is one signal for the answer', () => {
        const listener = listen();
        notifyPortfolioMutation('POST', CURRENT, answer(quote(1, '10'), quote(2, '20')));
        listener.mockClear();

        notifyPortfolioMutation('POST', CURRENT, answer(quote(1, '10'), quote(2, '20')));
        expect(listener, 'precondition: unchanged is silent').not.toHaveBeenCalled();

        notifyPortfolioMutation('POST', CURRENT, answer(quote(1, '10'), quote(2, '21')));
        expect(listener).toHaveBeenCalledTimes(1);
    });

    it('db:last_known for 5 rounds is no signal at all, not even for the first view of the asset', () => {
        const listener = listen();

        for (let round = 0; round < 5; round += 1) notifyPortfolioMutation('POST', CURRENT, answer(quote(9, '55', '2026-12-04', {source: 'db:last_known'})));

        expect(listener).not.toHaveBeenCalled();
    });

    it('db:last_known after a provider quote is silent for 5 rounds, and the provider quote of before is still the memory', () => {
        const listener = listen();
        notifyPortfolioMutation('POST', CURRENT, answer(quote(9, '55', '2026-12-04')));
        listener.mockClear();

        for (let round = 0; round < 5; round += 1) notifyPortfolioMutation('POST', CURRENT, answer(quote(9, '54', '2026-12-03', {source: 'db:last_known'})));
        notifyPortfolioMutation('POST', CURRENT, answer(quote(9, '55', '2026-12-04')));

        expect(listener).not.toHaveBeenCalled();
    });

    it('a RATE_LIMITED round and a round with an error are silent', () => {
        const listener = listen();
        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));
        listener.mockClear();

        notifyPortfolioMutation('POST', CURRENT, answer({asset_id: 6, value: null, error: 'slow down', error_code: 'RATE_LIMITED'}));
        notifyPortfolioMutation('POST', CURRENT, answer({asset_id: 6, value: null, error: 'No price data available'}));
        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));

        expect(listener).not.toHaveBeenCalled();
    });

    it('an empty answer is silent', () => {
        const listener = listen();

        notifyPortfolioMutation('POST', CURRENT, answer());

        expect(listener).not.toHaveBeenCalled();
    });

    it('an answer it cannot read is a signal every time, as for the other syncs, and does not touch the memory', () => {
        const listener = listen();
        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));
        listener.mockClear();

        for (const body of [undefined, null, 'ok', {success_count: 1}]) notifyPortfolioMutation('POST', CURRENT, body);
        expect(listener, 'one signal for each unreadable answer').toHaveBeenCalledTimes(4);

        listener.mockClear();
        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));
        expect(listener, 'the quote seen before is still the memory').not.toHaveBeenCalled();
    });

    it('is the same for the URL spelled with a query string, a trailing slash, an absolute host and a lowercase method', () => {
        const listener = listen();
        const spellings: Array<[string, string]> = [
            ['POST', `${CURRENT}?range_start=2026-12-01`],
            ['POST', `${CURRENT}/`],
            ['POST', `${CURRENT}/?range_start=2026-12-01`],
            ['post', CURRENT],
            ['post', `http://librefolio.local${CURRENT}/?x=1`],
        ];

        for (const [method, url] of spellings) {
            forgetCurrentPrices();
            listener.mockClear();

            notifyPortfolioMutation(method, url, answer(quote(6, '101.5')));
            expect(
                listener.mock.calls.map(([signal]) => signal),
                `first answer through ${method} ${url}`,
            ).toEqual([CURRENT_SIGNAL]);

            notifyPortfolioMutation(method, url, answer(quote(6, '101.5')));
            notifyPortfolioMutation(method, url, answer(quote(6, '101.5')));
            expect(listener, `repetitions through ${method} ${url}`).toHaveBeenCalledTimes(1);
        }
    });

    it('the spellings share one memory: a lowercase answer after an uppercase one is not a first view', () => {
        const listener = listen();

        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));
        notifyPortfolioMutation('post', `${CURRENT}/?range_start=2026-12-01`, answer(quote(6, '101.5')));

        expect(listener).toHaveBeenCalledTimes(1);
    });

    it('does not filter DELETE on the same path: it is a signal whatever the body says', () => {
        const listener = listen();

        notifyPortfolioMutation('DELETE', CURRENT, answer(quote(6, '101.5')));
        notifyPortfolioMutation('DELETE', CURRENT, answer(quote(6, '101.5')));
        notifyPortfolioMutation('DELETE', CURRENT, undefined);
        notifyPortfolioMutation('delete', `${CURRENT}/`, answer());

        expect(listener.mock.calls.map(([signal]) => signal)).toEqual([
            {kind: 'mutation', method: 'DELETE', path: CURRENT},
            {kind: 'mutation', method: 'DELETE', path: CURRENT},
            {kind: 'mutation', method: 'DELETE', path: CURRENT},
            {kind: 'mutation', method: 'DELETE', path: CURRENT},
        ]);
    });
});

describe('the bus: any other signal makes the next answer count again', () => {
    const previousSession = getClientSessionUserId();

    beforeAll(() => {
        transitionClientSession('alloc2-bus-reset-user');
    });
    afterAll(() => {
        transitionClientSession(previousSession);
    });
    beforeEach(() => forgetCurrentPrices());

    const OTHER_SIGNALS: Array<[string, () => void, PortfolioMutation]> = [
        ['a price sync that wrote', () => notifyPortfolioMutation('POST', SYNC, syncAnswer(3)), {kind: 'mutation', method: 'POST', path: SYNC}],
        ['a price sync that wrote only events', () => notifyPortfolioMutation('POST', SYNC, syncAnswer(0, 2)), {kind: 'mutation', method: 'POST', path: SYNC}],
        ['a transactions commit', () => notifyPortfolioMutation('POST', '/api/v1/transactions/commit', {}), {kind: 'mutation', method: 'POST', path: '/api/v1/transactions/commit'}],
        ['a DELETE on prices/current', () => notifyPortfolioMutation('DELETE', CURRENT, undefined), {kind: 'mutation', method: 'DELETE', path: CURRENT}],
        ['requestPortfolioRefresh()', () => requestPortfolioRefresh(), {kind: 'refresh'}],
        ['notifyPricesCaughtUp()', () => notifyPricesCaughtUp(), {kind: 'prices'}],
    ];

    it.each(OTHER_SIGNALS)('%s: one more signal, and the next answer with the same value counts again, then stops counting', (_name, fire, expected) => {
        const listener = listen();
        for (let round = 0; round < 5; round += 1) notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));
        expect(
            listener.mock.calls.map(([signal]) => signal),
            'precondition: the five answers made one signal',
        ).toEqual([CURRENT_SIGNAL]);

        fire();
        expect(
            listener.mock.calls.map(([signal]) => signal),
            'the other signal reached the listener as it is',
        ).toEqual([CURRENT_SIGNAL, expected]);

        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));
        expect(listener.mock.calls.at(-1)?.[0], 'the memory was emptied: the same quote is a first view again').toEqual(CURRENT_SIGNAL);
        expect(listener).toHaveBeenCalledTimes(3);

        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));
        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));
        expect(listener, 'and it is remembered again').toHaveBeenCalledTimes(3);
    });

    it.each(OTHER_SIGNALS)('%s: the memory is already empty when the listeners run', (_name, fire) => {
        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));
        const seen: boolean[] = [];
        const listener = vi.fn((signal: PortfolioMutation) => {
            if (signal.kind !== 'mutation' || signal.method !== 'POST' || signal.path !== CURRENT) seen.push(currentPricesChanged(answer(quote(6, '101.5'))));
        });
        onTestFinished(registerPortfolioMutationListener('portfolioMutation.currentPrices.test:order', listener));

        fire();

        expect(seen, 'a listener that reads a price answer while it handles the signal must find the memory already forgotten').toEqual([true]);
    });

    it('a price sync that wrote nothing is no signal and keeps the memory', () => {
        const listener = listen();
        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));
        listener.mockClear();

        expect(isPortfolioAffectingMutation('POST', SYNC, syncAnswer(0, 0)), 'precondition: this sync is not a bus write').toBe(false);
        notifyPortfolioMutation('POST', SYNC, syncAnswer(0, 0));
        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));

        expect(listener, 'no signal for the sync, none for the answer that is still the same').not.toHaveBeenCalled();
    });

    it('an FX sync that wrote nothing is no signal and keeps the memory', () => {
        const listener = listen();
        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));
        listener.mockClear();
        const fxNothing = {results: [{pair: 'EUR-USD', status: 'ok', provider_used: 'ECB', points_fetched: 20, points_changed: 0, errors: []}], success_count: 1, errors: [], total_points_changed: 0};

        expect(isPortfolioAffectingMutation('POST', '/api/v1/fx/currencies/sync', fxNothing), 'precondition: this sync is not a bus write').toBe(false);
        notifyPortfolioMutation('POST', '/api/v1/fx/currencies/sync', fxNothing);
        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));

        expect(listener).not.toHaveBeenCalled();
    });

    it('a request the bus does not consider (a read) does not empty the memory', () => {
        const listener = listen();
        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));
        listener.mockClear();

        expect(isPortfolioAffectingMutation('POST', '/api/v1/assets/prices/query'), 'precondition: a price query is not a bus write').toBe(false);
        notifyPortfolioMutation('POST', '/api/v1/assets/prices/query', {});
        notifyPortfolioMutation('GET', '/api/v1/transactions', {});
        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));

        expect(listener).not.toHaveBeenCalled();
    });

    it('a mid-series change, then a sync that wrote, then the same value again: the sync forgets what the change had stored', () => {
        const listener = listen();

        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));
        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.7')));
        notifyPortfolioMutation('POST', SYNC, syncAnswer(2));
        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.7')));
        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.7')));

        expect(listener.mock.calls.map(([signal]) => signal.kind)).toEqual(['mutation', 'mutation', 'mutation', 'mutation']);
        expect(listener.mock.calls.map(([signal]) => (signal.kind === 'mutation' ? signal.path : signal.kind))).toEqual([CURRENT, CURRENT, SYNC, CURRENT]);
    });

    it('a listener that throws does not leave the memory full or stop the others', () => {
        const errors = vi.spyOn(console, 'error').mockImplementation(() => {});
        onTestFinished(() => errors.mockRestore());
        onTestFinished(
            registerPortfolioMutationListener('portfolioMutation.currentPrices.test:thrower', () => {
                throw new Error('listener failed');
            }),
        );
        const listener = listen('after');
        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));
        listener.mockClear();

        requestPortfolioRefresh();

        expect(listener, 'the listener after the thrower still got the refresh').toHaveBeenCalledWith({kind: 'refresh'});
        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));
        expect(listener.mock.calls.at(-1)?.[0], 'the memory was forgotten before the thrower ran').toEqual(CURRENT_SIGNAL);
    });
});

describe('the bus: a change of account', () => {
    const previousSession = getClientSessionUserId();
    let session = 0;

    beforeAll(() => {
        transitionClientSession('alloc2-bus-account-0');
    });
    afterAll(() => {
        transitionClientSession(previousSession);
    });

    it('the first answer of the next account is a signal again, whatever the previous one saw', () => {
        const listener = listen();
        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));
        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));
        expect(listener, 'precondition: the repetition is silent').toHaveBeenCalledTimes(1);

        expect(transitionClientSession(`alloc2-bus-account-${(session += 1)}`), 'precondition: the account changed').toBe(true);
        notifyPortfolioMutation('POST', CURRENT, answer(quote(6, '101.5')));

        expect(listener).toHaveBeenCalledTimes(2);
    });
});
