/**
 * What reaches the browser console of a page, and whether a typed secret is in it (release 1.5, FM-13c).
 *
 * The text of a console message is not enough: a logged Axios error keeps the request's body in `config.data`, which its
 * text does not show. So the page's own console is wrapped before its first document loads, and every argument is read
 * there, at the moment of the call, as deep as `textsOf` of `src/__tests__/consoleSecrets.ts` follows it (that file imports
 * Vitest, so it cannot be used here). No handle is left to resolve later. An uncaught error and an unhandled rejection
 * count too: the browser prints them.
 *
 * The strings stay in the page. What leaves it names the console level and the path of the key, never a value or a line.
 * What could not be read is named too, and is a red, never a clean answer. A full page load starts a new, empty
 * collection: `read` says whether it is still answering for the document that was watched.
 */
import {expect, type Page} from './playwright';

const KEY = '__lfConsoleSecrets';

/** Where something was found: the console method and the path from its arguments, as `arg1.config.data`. */
interface Place {
    level: string;
    path: string;
}

interface Collected {
    id: string;
    strings: (Place & {text: string})[];
    unread: Place[];
}

/** What `read` answers when the watched document printed none of the secrets and everything it printed was read. */
export const NO_LEAK = {sameDocument: true, leaks: [] as Place[], unread: [] as Place[]};

/** Runs in the page, serialised: it may use nothing from this module. */
function collect(key: string): void {
    /** Deeper than anything the app prints; an argument that goes further is reported as not read. */
    const MAX_DEPTH = 50;
    const record: Collected = {id: `${Date.now()}-${Math.random()}`, strings: [], unread: []};
    Object.defineProperty(window, key, {value: record});

    /** Breadth first, each object once: cycles end, and a path is the shortest one. Never throws into the app. */
    const keep = (level: string, values: unknown[]): void => {
        const seen = new Set<unknown>();
        const queue = values.map((value, index) => ({value, path: `arg${index}`, depth: 0}));
        // The queue grows while it is walked.
        for (let next = 0; next < queue.length; next += 1) {
            const {value, path, depth} = queue[next];
            const follow = (child: unknown, name: string) => queue.push({value: child, path: `${path}.${name}`, depth: depth + 1});
            try {
                if (typeof value === 'string') record.strings.push({level, path, text: value});
                if (typeof value !== 'object' || value === null || seen.has(value) || value === window || value instanceof Node) continue;
                seen.add(value);
                if (depth >= MAX_DEPTH) {
                    record.unread.push({level, path});
                    continue;
                }
                if (value instanceof File) follow(value.name, 'name');
                if (value instanceof FormData || value instanceof URLSearchParams || value instanceof Map || value instanceof Set) {
                    Array.from((value as {entries(): Iterable<unknown[]>}).entries()).forEach((entry, index) => entry.forEach((part, side) => follow(part, `entries.${index}.${side}`)));
                }
                for (const name of Object.getOwnPropertyNames(value)) {
                    try {
                        follow((value as Record<string, unknown>)[name], name);
                    } catch {
                        record.unread.push({level, path: `${path}.${name}`});
                    }
                }
            } catch {
                record.unread.push({level, path});
            }
        }
    };

    for (const level of ['error', 'warn', 'log', 'info', 'debug', 'trace', 'group', 'dir', 'table'] as const) {
        const original = console[level].bind(console) as (...args: unknown[]) => void;
        console[level] = (...args: unknown[]) => {
            original(...args);
            keep(level, args);
        };
    }
    window.addEventListener('error', (event) => keep('uncaught', [event.message, event.error]));
    window.addEventListener('unhandledrejection', (event) => keep('unhandledrejection', [event.reason]));
}

/** Watch the console of every document `page` loads from now on: call it before the first `goto`. */
export async function watchPageConsole(page: Page) {
    await page.addInitScript(collect, KEY);

    /** Where the current document printed one of `secrets`, what it could not read, and whether it is still `watched`. */
    const read = (watched: string, secrets: readonly string[]) =>
        page.evaluate(
            ({key, id, wanted}) => {
                const record = (window as unknown as Record<string, Collected | undefined>)[key];
                if (!record) return {sameDocument: false, leaks: [], unread: []};
                const holds = (text: string) => wanted.some((secret) => text.includes(secret));
                /** Each place once, ten at most; a secret used as a key is not spelled out in the path. */
                const places = (found: Place[]) => {
                    const named = found.map(({level, path}) => ({level, path: wanted.reduce((shown, secret) => shown.split(secret).join('<secret>'), path)}));
                    return [...new Map(named.map((place) => [`${place.level} ${place.path}`, place])).values()].slice(0, 10);
                };
                return {sameDocument: record.id === id, leaks: places(record.strings.filter(({text}) => holds(text))), unread: places(record.unread)};
            },
            {key: KEY, id: watched, wanted: [...secrets]},
        );

    return {
        /** The document on screen, to read before the action under test. */
        async document(): Promise<string> {
            const id = await page.evaluate((key) => (window as unknown as Record<string, Collected | undefined>)[key]?.id ?? '', KEY);
            expect(id, 'Premise: the console of this document is watched').not.toBe('');
            return id;
        },
        read,
        /**
         * The control of a clean `read`: print what a real leak looks like, the secret inside the body an Axios error
         * keeps, and see it caught there. `secret` must not have been printed before.
         */
        async expectCaught(watched: string, secret: string, message: string): Promise<void> {
            await page.evaluate((password) => {
                const error = new Error('Request failed with status code 400') as Error & {config?: unknown};
                error.config = {data: JSON.stringify({password})};
                console.error('[console-secrets control]', error);
            }, secret);
            expect(await read(watched, [secret]), message).toEqual({...NO_LEAK, leaks: [{level: 'error', path: 'arg1.config.data'}]});
        },
    };
}
