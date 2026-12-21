/**
 * stateContext.ts — the one context a large component hands the modules its script was split into (1.5, FS-E10b for
 * the Bulk editor, FS-E7 for the transaction form): each piece of its state as a property read and written through the
 * component's own getter and setter, so a module always reads the live value (and a `$derived` or an `$effect` of a
 * module tracks it as the component's own would), and the component's helpers beside them.
 *
 * Each module declares the part it uses (`BulkOpenContext`, `TxFormValidateContext`…): this one object satisfies them
 * all. A field given without a setter is read-only.
 */

/** A piece of the component's state: its getter, and its setter when the modules may write it. */
type Field = readonly [get: () => unknown, set?: (value: never) => void];

/** The state as properties: each holds what its getter returns. */
export type StateFields<S extends Record<string, Field>> = {-readonly [K in keyof S]: S[K] extends readonly [() => infer T, ...unknown[]] ? T : never};

/** The context: `fields` become accessor properties (never copied), `helpers` are taken as they are. */
export function createStateContext<S extends Record<string, Field>, H extends object>(fields: S, helpers: H): StateFields<S> & H {
    const ctx = {...helpers} as Record<string, unknown>;
    for (const [key, [get, set]] of Object.entries(fields)) Object.defineProperty(ctx, key, {get, set: set as ((value: unknown) => void) | undefined, enumerable: true});
    return ctx as StateFields<S> & H;
}
