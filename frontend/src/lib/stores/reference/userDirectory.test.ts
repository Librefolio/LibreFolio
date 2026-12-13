/**
 * userDirectory — who uploaded what: the user directory (`GET /users/search?q=`) asked once per session (PERF-1).
 *
 * Pinned:
 *   - `loadUserDirectory()` asks once; concurrent and later callers share the answer;
 *   - `loadUserDirectory(requiredIds)`: an id the answer does not hold (0, the system, excepted) is worth one more read,
 *     and never another one for that id in this session, found or not;
 *   - a failed read is not kept;
 *   - `invalidateUserDirectory()`, «Aggiorna» and deleting an account (`DELETE /api/v1/users/{id}`) ask again; other
 *     writes do not;
 *   - an account change forgets the answer and the ids already tried, and the old account's directory is never handed
 *     over afterwards.
 *
 * Node environment. `$lib/api` is mocked with the one alias; `clientSession` and the mutation bus are real. Each case
 * starts on an account of its own; `beforeAll` consumes the first transition, which runs no resetter.
 */
import {beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {notifyPortfolioMutation, notifyPricesCaughtUp, requestPortfolioRefresh} from '$lib/stores/portfolio/portfolioMutation';
import {invalidateUserDirectory, loadUserDirectory} from './userDirectory';

const searchUsers = vi.hoisted(() => vi.fn());

vi.mock('$lib/api', () => ({zodiosApi: {search_users_endpoint_api_v1_users_search_get: searchUsers}, ApiError: class ApiError extends Error {}}));

const user = (id: number) => ({id, username: `perf1-user-${id}`, avatar_url: null});
const directory = (...ids: number[]) => ({items: ids.map(user)});

function deferred<T>() {
    let resolve!: (value: T) => void;
    let reject!: (reason: unknown) => void;
    const promise = new Promise<T>((yes, no) => {
        resolve = yes;
        reject = no;
    });
    return {promise, resolve, reject};
}

let accounts = 0;
const nextAccount = () => transitionClientSession(`user-directory-${++accounts}`);

beforeAll(() => {
    nextAccount();
});

beforeEach(() => {
    nextAccount();
    searchUsers.mockReset().mockResolvedValue(directory(7, 41));
});

describe('userDirectory — one read per session', () => {
    it('asks GET /users/search with an empty query once; concurrent and later callers share the answer', async () => {
        const [first, second] = await Promise.all([loadUserDirectory(), loadUserDirectory()]);
        const third = await loadUserDirectory();

        for (const answer of [first, second, third]) expect(answer).toEqual(directory(7, 41));
        expect(searchUsers.mock.calls).toEqual([[{queries: {q: ''}}]]);
    });

    it('required ids the answer holds, and the system’s id 0, ask nothing more', async () => {
        await loadUserDirectory();

        await expect(loadUserDirectory([7, 41, 0])).resolves.toEqual(directory(7, 41));
        await expect(loadUserDirectory([0])).resolves.toEqual(directory(7, 41));

        expect(searchUsers).toHaveBeenCalledTimes(1);
    });

    it('a failed read rejects, is not kept, and the next call asks again', async () => {
        searchUsers.mockRejectedValueOnce(new Error('offline'));
        await expect(loadUserDirectory()).rejects.toThrow('offline');

        await expect(loadUserDirectory()).resolves.toEqual(directory(7, 41));

        expect(searchUsers).toHaveBeenCalledTimes(2);
    });
});

describe('userDirectory — an id the directory does not know', () => {
    it('on a directory already held: exactly one more read, and never another for that id', async () => {
        await loadUserDirectory();
        searchUsers.mockResolvedValue(directory(7, 41, 91));

        // 99 is in neither answer.
        await expect(loadUserDirectory([7, 99])).resolves.toEqual(directory(7, 41, 91));
        expect(searchUsers).toHaveBeenCalledTimes(2);

        await expect(loadUserDirectory([99])).resolves.toEqual(directory(7, 41, 91));
        await expect(loadUserDirectory([99, 7])).resolves.toEqual(directory(7, 41, 91));
        expect(searchUsers).toHaveBeenCalledTimes(2);
    });

    it('on the first call of the session: the read and one more, never a third', async () => {
        searchUsers.mockResolvedValueOnce(directory(7)).mockResolvedValue(directory(7, 41));

        await expect(loadUserDirectory([99])).resolves.toEqual(directory(7, 41));
        expect(searchUsers).toHaveBeenCalledTimes(2);

        await loadUserDirectory([99]);
        expect(searchUsers).toHaveBeenCalledTimes(2);
    });

    it('an id the second read finds is simply known from then on', async () => {
        await loadUserDirectory();
        searchUsers.mockResolvedValue(directory(7, 41, 99));

        await expect(loadUserDirectory([99])).resolves.toEqual(directory(7, 41, 99));
        await expect(loadUserDirectory([99])).resolves.toEqual(directory(7, 41, 99));

        expect(searchUsers).toHaveBeenCalledTimes(2);
    });

    it('another unknown id earns one read of its own', async () => {
        await loadUserDirectory();
        await loadUserDirectory([99]);
        expect(searchUsers).toHaveBeenCalledTimes(2);

        await loadUserDirectory([99, 100]);
        await loadUserDirectory([100]);

        expect(searchUsers).toHaveBeenCalledTimes(3);
    });

    it('concurrent callers asking for the same unknown id share the one extra read', async () => {
        await loadUserDirectory();
        const extra = deferred<ReturnType<typeof directory>>();
        searchUsers.mockReturnValueOnce(extra.promise);

        const both = Promise.all([loadUserDirectory([99]), loadUserDirectory([99])]);
        extra.resolve(directory(7, 99));

        const [first, second] = await both;
        expect(first).toEqual(directory(7, 99));
        expect(second).toEqual(directory(7, 99));
        expect(searchUsers).toHaveBeenCalledTimes(2);
    });
});

describe('userDirectory — what asks it again', () => {
    it.each<[string, () => void]>([
        ['invalidateUserDirectory', () => invalidateUserDirectory()],
        ['«Aggiorna»', () => requestPortfolioRefresh()],
        ['deleting an account', () => notifyPortfolioMutation('DELETE', '/api/v1/users/41')],
    ])('after %s the next call asks again and hands over the new answer', async (_label, signal) => {
        await loadUserDirectory();
        searchUsers.mockResolvedValue(directory(7));

        signal();

        await expect(loadUserDirectory()).resolves.toEqual(directory(7));
        expect(searchUsers).toHaveBeenCalledTimes(2);
    });

    it('a transaction commit, a broker write and a price catch-up ask nothing', async () => {
        await loadUserDirectory();

        notifyPortfolioMutation('POST', '/api/v1/transactions/commit');
        notifyPortfolioMutation('POST', '/api/v1/brokers');
        notifyPortfolioMutation('PUT', '/api/v1/brokers/3/access');
        notifyPricesCaughtUp();

        await loadUserDirectory();
        expect(searchUsers).toHaveBeenCalledTimes(1);
    });
});

describe('userDirectory — another account', () => {
    it('forgets the answer and the ids already tried', async () => {
        await loadUserDirectory();
        await loadUserDirectory([99]);
        expect(searchUsers, 'precondition: 99 has had its one extra read').toHaveBeenCalledTimes(2);

        nextAccount();
        searchUsers.mockReset().mockResolvedValue(directory(5));

        await expect(loadUserDirectory()).resolves.toEqual(directory(5));
        await loadUserDirectory([99]);
        expect(searchUsers, 'the new account reads its own, and 99 is untried again').toHaveBeenCalledTimes(2);
    });

    it('a read out across an account change never hands over the old directory, and the new account asks its own', async () => {
        const older = deferred<ReturnType<typeof directory>>();
        searchUsers.mockReturnValueOnce(older.promise).mockResolvedValue(directory(5));
        const old = loadUserDirectory().then(
            (value) => ({value}),
            (error: unknown) => ({error}),
        );

        nextAccount();
        const mine = loadUserDirectory();
        await expect(mine).resolves.toEqual(directory(5));
        older.resolve(directory(7, 41));

        const ended = await old;
        expect('value' in ended ? ended.value : undefined, 'the previous account’s directory').not.toEqual(directory(7, 41));
        await expect(loadUserDirectory()).resolves.toEqual(directory(5));
        expect(searchUsers).toHaveBeenCalledTimes(2);
    });
});
