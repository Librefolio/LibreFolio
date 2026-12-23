/**
 * What reaches the browser console, and whether a secret is in it.
 *
 * A console keeps the objects it is given and opens them on demand, so an argument is followed as DevTools would follow
 * it: every own property of an object (`cause`, `originalError` and an Axios error's `config.data` among them), the
 * entries of a form or of a collection, the name of a file.
 *
 * Every value here is invented.
 */
import {AxiosError, AxiosHeaders, type AxiosResponse, type InternalAxiosRequestConfig} from 'axios';
import {vi} from 'vitest';

const METHODS = ['error', 'warn', 'log', 'info', 'debug', 'trace'] as const;

/** A failed call as Axios rejects it once the server has answered: it holds the request's body and the answer's. */
export function axiosFailure(status: number, answer: unknown, body: unknown): AxiosError {
    const config = {method: 'post', url: '/api/v1/synthetic', data: body, headers: new AxiosHeaders()} as InternalAxiosRequestConfig;
    const response = {status, statusText: 'Synthetic', data: answer, headers: {}, config} as AxiosResponse;
    return new AxiosError(`Request failed with status code ${status}`, AxiosError.ERR_BAD_REQUEST, config, {}, response);
}

function textsOf(value: unknown, seen: Set<unknown>, found: string[]): void {
    if (typeof value === 'string') found.push(value);
    if (typeof value !== 'object' || value === null || seen.has(value)) return;
    seen.add(value);
    if (typeof File !== 'undefined' && value instanceof File) found.push(value.name);
    if ((typeof FormData !== 'undefined' && value instanceof FormData) || value instanceof URLSearchParams || value instanceof Map || value instanceof Set) {
        for (const entry of value.entries()) for (const part of entry) textsOf(part, seen, found);
    }
    for (const name of Object.getOwnPropertyNames(value)) textsOf((value as Record<string, unknown>)[name], seen, found);
}

/** Spy (and silence) every console method; call it before the action under test. */
export function watchConsole() {
    const spies = METHODS.map((method) => ({method, spy: vi.spyOn(console, method).mockImplementation(() => {})}));
    for (const {spy} of spies) spy.mockClear();

    /** Every console call so far, the method first. */
    const calls = (): unknown[][] => spies.flatMap(({method, spy}) => spy.mock.calls.map((args) => [method, ...args]));

    return {
        calls,
        /** The secrets that some argument of some call holds, at any depth: empty when nothing leaked. */
        leaked(secrets: readonly string[]): string[] {
            const found: string[] = [];
            textsOf(calls(), new Set(), found);
            return secrets.filter((secret) => found.some((text) => text.includes(secret)));
        },
    };
}
