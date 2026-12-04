import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {AxiosError, AxiosHeaders, CanceledError, type AxiosResponse, type InternalAxiosRequestConfig} from 'axios';
import {ZodiosError} from '@zodios/core';

import {createEntityStore} from './entityStore';

interface Item {
    id: number;
    name: string;
}

function normalize(raw: Record<string, unknown>): Item {
    return {
        id: Number(raw.id),
        name: String(raw.name),
    };
}

describe('createEntityStore session reset', () => {
    it('clears loaded entries without starting another request', async () => {
        const loader = vi.fn().mockResolvedValue([{id: 1, name: 'User A broker'}]);
        const store = createEntityStore<Item, number>({
            loader,
            getId: (item) => item.id,
            normalize,
        });

        await store.ensureLoaded();
        expect(store.getAll()).toEqual([{id: 1, name: 'User A broker'}]);

        store.reset();
        expect(store.getAll()).toEqual([]);
        expect(store.isLoaded()).toBe(false);
        expect(loader).toHaveBeenCalledOnce();
    });

    it('discards a load that resolves after reset', async () => {
        let resolveFirst: (items: unknown[]) => void = () => undefined;
        const loader = vi
            .fn()
            .mockImplementationOnce(
                () =>
                    new Promise<unknown[]>((resolve) => {
                        resolveFirst = resolve;
                    }),
            )
            .mockResolvedValueOnce([{id: 2, name: 'User B broker'}]);
        const store = createEntityStore<Item, number>({
            loader,
            getId: (item) => item.id,
            normalize,
        });

        const staleLoad = store.ensureLoaded();
        store.reset();
        resolveFirst([{id: 1, name: 'User A broker'}]);
        await staleLoad;

        expect(store.getAll()).toEqual([]);
        await store.ensureLoaded();
        expect(store.getAll()).toEqual([{id: 2, name: 'User B broker'}]);
    });
});

/**
 * A failed load and the console (frontend rules, «API errors in the console»). The API client already writes every
 * unexpected API failure, one safe line (`lib/api/apiErrorConsole.ts`): the store adds nothing of its own for one, and
 * never prints an error object whole — an Axios error holds the request's body and configuration, a `ZodiosError`
 * message embeds the whole answer it refused. A failure that is not the API's (a defect in a loader or in `normalize`)
 * is written once, as text. Either way the load still fails quietly for the caller: `get()` is null, `loaded` stays
 * false, and the next `ensureLoaded()` asks again.
 *
 * Every console method is watched, not only `error`: a line moved to `warn` is still a line. The secret is a string
 * this test planted in the request body, the answer and the message: no argument of any call may carry it.
 */
describe('createEntityStore — a failed load and the console', () => {
    const SECRET = 'secret-0f9c-do-not-print';
    const METHODS = ['error', 'warn', 'log', 'info', 'debug'] as const;
    type Line = {method: (typeof METHODS)[number]; args: unknown[]};

    let lines: Line[] = [];

    beforeEach(() => {
        lines = [];
        for (const method of METHODS) {
            vi.spyOn(console, method).mockImplementation((...args: unknown[]) => {
                lines.push({method, args});
            });
        }
    });

    afterEach(() => {
        vi.restoreAllMocks();
    });

    /** What a line holds, for a red's message: the type of each argument, and whether one carries the secret. */
    function describeLines(): string {
        return JSON.stringify(lines.map(({method, args}) => ({method, args: args.map((arg) => (typeof arg === 'string' ? arg : `<${arg === null ? 'null' : typeof arg}${arg instanceof Error ? ` ${arg.name}` : ''}>`))})));
    }

    /** Does any argument of any line carry the secret? An object is searched through its own text and its JSON. */
    function secretPrinted(): boolean {
        return lines.some(({args}) =>
            args.some((arg) => {
                if (typeof arg === 'string') return arg.includes(SECRET);
                let text = String(arg);
                try {
                    text += JSON.stringify(arg);
                } catch {
                    // A circular object: its text is all there is to search.
                }
                if (arg instanceof Error) text += arg.message;
                return text.includes(SECRET);
            }),
        );
    }

    function storeWith(loader: () => Promise<unknown[]>, normalizeItem: (raw: Record<string, unknown>) => Item = normalize) {
        return createEntityStore<Item, number>({loader, getId: (item) => item.id, normalize: normalizeItem});
    }

    /** A 404 as axios rejects with it (lib/core/settle.js): the request body and the answer both carry the secret. */
    function axios404(): AxiosError {
        const config = {headers: new AxiosHeaders(), method: 'get', url: '/api/v1/brokers', data: JSON.stringify({token: SECRET})} as InternalAxiosRequestConfig;
        const response: AxiosResponse = {status: 404, statusText: 'Not Found', headers: {}, config, request: {}, data: {detail: `nothing here for ${SECRET}`}};
        return new AxiosError('Request failed with status code 404', AxiosError.ERR_BAD_REQUEST, config, {}, response);
    }

    /**
     * A request canceled as axios rejects it. At run time `CanceledError` takes `(message, config, request)` and sets
     * `ERR_CANCELED` itself (lib/cancel/CanceledError.js); its declaration only inherits AxiosError's constructor, hence
     * the cast to the real signature.
     */
    function canceled(): AxiosError {
        const Canceled = CanceledError as unknown as new (message: string, config: InternalAxiosRequestConfig, request: unknown) => AxiosError;
        const error = new Canceled(`canceled while sending ${SECRET}`, {headers: new AxiosHeaders(), data: JSON.stringify({token: SECRET})} as InternalAxiosRequestConfig, {});
        expect(error.code, 'premise: the error is a cancellation').toBe(AxiosError.ERR_CANCELED);
        return error;
    }

    /** The API's failures: what the API client has already written its own line for (a cancellation: none is owed). */
    const apiFailures: Array<[string, () => Error]> = [
        ['an AxiosError carrying a 404 answer', axios404],
        ['a canceled request (CanceledError, ERR_CANCELED)', canceled],
        ['a ZodiosError whose message embeds the refused answer', () => new ZodiosError(`Zodios: Invalid response from endpoint 'get /api/v1/brokers' received: {"name":"${SECRET}"}`, undefined, {name: SECRET})],
    ];

    for (const [what, failure] of apiFailures) {
        it(`${what}: the store writes nothing to the console, and the load fails quietly`, async () => {
            const loader = vi.fn(() => Promise.reject(failure()));
            const store = storeWith(loader);

            // The barrier: the load has run to its end, catch included, before the absence is read.
            await expect(store.ensureLoaded()).resolves.toBeUndefined();
            expect(loader, 'the loader was asked').toHaveBeenCalledOnce();
            expect(store.isLoaded(), 'a failed load leaves the store not loaded').toBe(false);
            expect(store.get(1)).toBeNull();

            expect(secretPrinted(), `no console argument carries the secret: ${describeLines()}`).toBe(false);
            expect(
                lines.every(({args}) => args.every((arg) => typeof arg === 'string')),
                `no error object is printed whole: ${describeLines()}`,
            ).toBe(true);
            expect(lines, `the API client already wrote this failure: the store adds no line of its own: ${describeLines()}`).toEqual([]);
        });
    }

    const defects: Array<[string, string, () => ReturnType<typeof storeWith>]> = [
        [
            'the loader throws a TypeError',
            'boom from the loader',
            () =>
                storeWith(() => {
                    throw new TypeError('boom from the loader');
                }),
        ],
        [
            'normalize throws',
            'boom from normalize',
            () =>
                storeWith(
                    () => Promise.resolve([{id: 1, name: 'A broker'}]),
                    () => {
                        throw new TypeError('boom from normalize');
                    },
                ),
        ],
    ];

    for (const [what, message, build] of defects) {
        it(`${what} (not the API's failure): one console line, every argument a string, the message in it`, async () => {
            const store = build();

            await expect(store.ensureLoaded()).resolves.toBeUndefined();
            expect(store.isLoaded()).toBe(false);

            const mine = lines.filter(({args}) => typeof args[0] === 'string' && args[0].startsWith('[entityStore]'));
            expect(mine, `exactly one [entityStore] line: ${describeLines()}`).toHaveLength(1);
            expect(lines, `and no other console line: ${describeLines()}`).toHaveLength(1);
            const [line] = mine;
            expect(line.method, 'the line is an error').toBe('error');
            expect(
                line.args.every((arg) => typeof arg === 'string'),
                `every argument is a string, never the error object: ${describeLines()}`,
            ).toBe(true);
            expect(
                line.args.some((arg) => typeof arg === 'string' && arg.includes(message)),
                `the error's message is in the line: ${describeLines()}`,
            ).toBe(true);
        });
    }

    it('after a failure, the next ensureLoaded asks the loader again, and a success loads', async () => {
        const loader = vi
            .fn<() => Promise<unknown[]>>()
            .mockImplementationOnce(() => Promise.reject(axios404()))
            .mockResolvedValueOnce([{id: 1, name: 'A broker'}]);
        const store = storeWith(loader);

        await store.ensureLoaded();
        expect(store.isLoaded()).toBe(false);
        expect(store.get(1)).toBeNull();

        await store.ensureLoaded();
        expect(loader, 'the second ensureLoaded asked again').toHaveBeenCalledTimes(2);
        expect(store.isLoaded()).toBe(true);
        expect(store.get(1)).toEqual({id: 1, name: 'A broker'});
    });
});
