/**
 * bulkContext.ts — the one context the Bulk editor hands its modules (1.5, FS-E10b): each piece of its state as a
 * property read and written through the editor's own getter and setter, so a module always reads the live value (and a
 * `$derived` or an `$effect` of a module tracks it as the editor's own would), and the editor's helpers beside them.
 *
 * Each module declares the part it uses (`BulkOpenContext`, `BulkRowActionsContext`…): this one object satisfies them
 * all. A field given without a setter is read-only.
 */

/** A piece of the editor's state: its getter, and its setter when the modules may write it. */
type Field = readonly [get: () => unknown, set?: (value: never) => void];

/** The state as properties: each holds what its getter returns. */
export type BulkFields<S extends Record<string, Field>> = {-readonly [K in keyof S]: S[K] extends readonly [() => infer T, ...unknown[]] ? T : never};

/** The context: `fields` become accessor properties (never copied), `helpers` are taken as they are. */
export function createBulkContext<S extends Record<string, Field>, H extends object>(fields: S, helpers: H): BulkFields<S> & H {
    const ctx = {...helpers} as Record<string, unknown>;
    for (const [key, [get, set]] of Object.entries(fields)) Object.defineProperty(ctx, key, {get, set: set as ((value: unknown) => void) | undefined, enumerable: true});
    return ctx as BulkFields<S> & H;
}
