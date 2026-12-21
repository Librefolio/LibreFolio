/**
 * Values the browser keeps in localStorage.
 *
 * A leaf module on purpose: it imports nothing, so a store the auth store itself depends on (the global settings) can use
 * it without an import cycle. The key is always the caller's: nothing here scopes or renames it, so a store that moves
 * onto these helpers keeps the key, and the value format, a browser already holds. `userStorageKey` writes the per-user
 * form of a key from the id the caller read; `utils/storage.ts` does it for the signed-in user.
 *
 * Every access is safe: with no storage (server, private window, blocked, quota) a read is `null` and a write does
 * nothing (it answers `false`).
 *
 * @module utils/storedValue
 */

/** `lf_{userId}_{baseKey}`; `anon` when nobody is signed in. */
export function userStorageKey(userId: number | string | null | undefined, baseKey: string): string {
    return `lf_${userId ?? 'anon'}_${baseKey}`;
}

/** The stored string; `null` when there is none, or no storage. */
export function readStorage(key: string): string | null {
    try {
        return localStorage.getItem(key);
    } catch {
        return null;
    }
}

/** Stores the string; `null` removes the key. `false` when the browser refused: the value then holds in memory only. */
export function writeStorage(key: string, value: string | null): boolean {
    try {
        if (value === null) localStorage.removeItem(key);
        else localStorage.setItem(key, value);
        return true;
    } catch {
        return false;
    }
}

/** A stored JSON value; `null` when there is none, or it does not parse. */
export function readStorageJson<T>(key: string): T | null {
    const raw = readStorage(key);
    if (raw === null) return null;
    try {
        return JSON.parse(raw) as T;
    } catch {
        return null;
    }
}

/** Stores a value as JSON. */
export function writeStorageJson(key: string, value: unknown): void {
    writeStorage(key, JSON.stringify(value));
}

interface StoredValue<T> {
    /** The value read from the stored string, or from `null` when there is none. */
    read(): T;
    write(value: T): void;
}

/**
 * One saved value, with its format in one place: `parse` turns the stored string (`null`: none) into the value, `serialize`
 * the value into the string (`null`: remove the key, the usual way to store a default). A key that depends on who is
 * signed in is passed as a function, asked at every read and write: a fixed string would keep the first account's.
 */
export function storedValue<T>({key, parse, serialize}: {key: string | (() => string); parse: (raw: string | null) => T; serialize: (value: T) => string | null}): StoredValue<T> {
    const resolve = typeof key === 'function' ? key : () => key;
    return {
        read: () => parse(readStorage(resolve())),
        write: (value) => void writeStorage(resolve(), serialize(value)),
    };
}
