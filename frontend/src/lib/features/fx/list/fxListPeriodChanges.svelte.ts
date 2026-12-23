/**
 * fxListPeriodChanges.svelte.ts — the Δ columns of the FX list (1D … 5Y) and the Δ over the range on its cards and rows, from the
 * backend (X-R53, X-R59).
 *
 * Kept apart from the rate flow: the page asks them with the rates, or alone for one pair after its sync. Which answer is
 * kept while several are in flight, the two ledgers say (X-R60). The functions are used by their bare names
 * (`const {loadPeriodChanges} = periodChanges`).
 *
 * @module features/fx/list/fxListPeriodChanges
 */

import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
import {fetchFxPeriodChanges, PeriodChangesLedger, visiblePeriodColumns, type PeriodDeltas, type PeriodSpec} from '$lib/utils/periodChanges';
import {rangeKey, type RangeDelta} from '$lib/utils/rangeChange';
import {logLocalError} from '$lib/api/apiErrorConsole';

/** What the page holds and the Δ columns read: getters, so that each read sees the page as it is now. */
export interface FxListPeriodChangesDeps {
    /** The pairs the list shows, in order. */
    pairs: () => ReadonlyArray<{config: {slug: string; base: string; quote: string}}>;
    /** The period on screen. */
    period: () => {start: string; end: string};
    /** Whether the page is still on screen. */
    alive: () => boolean;
}

const pairKey = (base: string, quote: string) => `${base}/${quote}`;

export function createFxListPeriodChanges(deps: FxListPeriodChangesDeps) {
    // The Δ columns (1D … 5Y): the backend computes them up to the end of the range, both ways, and lists the
    // periods (X-R53). Which answer is kept while several are in flight, the ledger says (X-R60); `periodChangesLoading`
    // copies its `busy`, one-pair requests included.
    let periodSpecs = $state<PeriodSpec[]>([]);
    let periodDeltas = $state<Map<string, {direct: PeriodDeltas; inverse: PeriodDeltas}>>(new Map());
    let periodChangesLoading = $state(false);
    const periodChangesLedger = new PeriodChangesLedger<string>();
    // The Δ over the whole range (the table's Δ Abs and Δ %, the card's), both ways, comes in the same answer (X-R59),
    // kept by a ledger of its own: it belongs to the range's first day too, so a failed request keeps only the values
    // of the same range (`rangeKey`).
    let rangeDeltas = $state<Map<string, {direct: RangeDelta; inverse: RangeDelta}>>(new Map());
    const rangeDeltaLedger = new PeriodChangesLedger<string>();

    // Which delta periods are visible for the selected date range
    const visiblePeriods = $derived(visiblePeriodColumns(periodSpecs, deps.period().start, deps.period().end));

    /** The Δ columns of every configured pair up to the end of the range, and each pair's Δ over the range, both ways, from the backend (X-R53, X-R59). */
    async function loadPeriodChanges(silent = false) {
        const sessionGeneration = getClientSessionGeneration();
        const current = () => deps.alive() && isClientSessionCurrent(sessionGeneration);
        if (!current() || deps.pairs().length === 0) return;
        const ticket = periodChangesLedger.begin(deps.period().end, true);
        const rangeStart = deps.period().start;
        const rangeTicket = rangeDeltaLedger.begin(rangeKey(rangeStart, ticket.asOf), true);
        if (!silent) periodChangesLoading = periodChangesLedger.busy || rangeDeltaLedger.busy;
        try {
            const result = await fetchFxPeriodChanges(
                deps.pairs().map((pair) => ({base: pair.config.base, quote: pair.config.quote})),
                ticket.asOf,
                rangeStart,
            );
            if (!current()) return;
            const nextRange = rangeDeltaLedger.settle(rangeTicket, rangeDeltas, result.rangeDeltasByPair);
            if (nextRange !== null) rangeDeltas = nextRange;
            const next = periodChangesLedger.settle(ticket, periodDeltas, result.deltasByPair);
            if (next === null) return;
            if (result.periods.length > 0) periodSpecs = result.periods;
            periodDeltas = next;
        } catch (requestError) {
            if (!current()) return;
            // The Δ computed up to the same day stay: only those of another range go (X-R60); the range's Δ, only for the same range.
            const nextRange = rangeDeltaLedger.fail(rangeTicket, rangeDeltas);
            if (nextRange !== null) rangeDeltas = nextRange;
            const next = periodChangesLedger.fail(ticket, periodDeltas);
            if (next === null) return;
            logLocalError('Failed to fetch FX period changes:', requestError);
            periodDeltas = next;
        } finally {
            periodChangesLedger.end(ticket);
            rangeDeltaLedger.end(rangeTicket);
            periodChangesLoading = periodChangesLedger.busy || rangeDeltaLedger.busy;
        }
    }

    /**
     * One pair's Δ columns and Δ over the range from the backend, merged into the others' (after its sync, or once
     * added). The page stays busy while it is in flight, and a full answer asked before it can no longer overwrite the
     * pair (X-R60).
     */
    async function loadPairPeriodChanges(index: number) {
        const pair = deps.pairs()[index];
        if (!pair) return;
        const sessionGeneration = getClientSessionGeneration();
        const current = () => deps.alive() && isClientSessionCurrent(sessionGeneration);
        const ticket = periodChangesLedger.begin(deps.period().end, false);
        const rangeStart = deps.period().start;
        const rangeTicket = rangeDeltaLedger.begin(rangeKey(rangeStart, ticket.asOf), false);
        periodChangesLoading = periodChangesLedger.busy || rangeDeltaLedger.busy;
        try {
            const result = await fetchFxPeriodChanges([{base: pair.config.base, quote: pair.config.quote}], ticket.asOf, rangeStart);
            if (!current()) return;
            const nextRange = rangeDeltaLedger.settle(rangeTicket, rangeDeltas, result.rangeDeltasByPair);
            if (nextRange !== null) rangeDeltas = nextRange;
            const next = periodChangesLedger.settle(ticket, periodDeltas, result.deltasByPair);
            if (next === null) return;
            if (result.periods.length > 0) periodSpecs = result.periods;
            periodDeltas = next;
        } catch (requestError) {
            if (current()) logLocalError(`Failed to fetch the period changes of ${pair.config.slug}:`, requestError);
        } finally {
            periodChangesLedger.end(ticket);
            rangeDeltaLedger.end(rangeTicket);
            periodChangesLoading = periodChangesLedger.busy || rangeDeltaLedger.busy;
        }
    }

    return {
        /** Whether a request for the Δ columns, or for the Δ over the range, is on its way. */
        get loading() {
            return periodChangesLoading;
        },
        /** The Δ columns the selected range shows. */
        get visiblePeriods() {
            return visiblePeriods;
        },
        /** One pair's Δ columns, both ways, or `undefined` while the backend has not answered for it. */
        deltasOf: (base: string, quote: string) => periodDeltas.get(pairKey(base, quote)),
        /** One pair's Δ over the range, both ways, or `undefined`. */
        rangeDeltasOf: (base: string, quote: string) => rangeDeltas.get(pairKey(base, quote)),
        loadPeriodChanges,
        loadPairPeriodChanges,
    };
}
