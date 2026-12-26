/**
 * For `npm run check:e2e` alone: modules plain `tsc` cannot read. The components are typed by `svelte-check`; the demo's
 * scripts carry their types as JSDoc, which `svelte-check` reads through the unit tests that import them.
 */
declare module '*.svelte' {
    /** The two types `datePresets.ts` takes from its picker. */
    export type QuickPreset = '1W' | '1M' | '3M' | '6M' | '1Y' | '2Y' | 'YTD' | 'MAX' | '3Y' | '5Y' | '10Y' | 'MTD' | 'QTD' | 'WTD';
    export type Granularity = 'days' | 'weeks' | 'months' | 'years';
}
declare module '*.mjs';
