/**
 * Reads the FX rates LibreFolio stores for the pairs the scenario needs (R9.4),
 * so an «Auto» pair never waits on an explicit copy. Like `AddedAssetFacts` it
 * calls no provider and fills only a rate still waiting for its first read;
 * `refreshPlan` reads copied rates again just before the calculation.
 *
 * The FX step reads when it opens. A step before it that needs a rate to count
 * calls `follow` (the Assets step's gains, PN §9.10; the Targets step's preview,
 * PN §9.73).
 */
import {onDestroy, untrack} from 'svelte';
import {SvelteSet} from 'svelte/reactivity';
import {applyAwaitingFxRates, newCopyRecord, rateAwaitsRead} from './copies';
import type {PlannerDraft} from './draft.svelte';
import {forgetFxPairIssues, fxPairIssues, rememberFxPairIssues} from './fxIssues';
import {loadCopyScope, selectableIds} from './scope';
import type {SourceIssue} from './source';
import {SourceLoad, type SourceLoadError} from './sourceLoad.svelte';
import {isCurrencyCode} from '$lib/utils/currency/currencyCode';

const SCOPE_ERROR: SourceLoadError = {key: 'tools.pacAllocator.planner.copy.scopeError', fallback: 'The Broker list could not be loaded. Nothing was copied.'};

/** What a read learned, kept per draft so it survives leaving and re-entering the step. */
interface FxMemory {
    /** Pairs read at least once: the step does not read them again on its own. */
    attempted: SvelteSet<string>;
    /** Pairs read with no stored rate. */
    missed: SvelteSet<string>;
    /** Pairs that could not be read: LibreFolio reads only for a user who owns a Broker. */
    ownerless: SvelteSet<string>;
}

const memories = new WeakMap<PlannerDraft, FxMemory>();

function memoryOf(draft: PlannerDraft): FxMemory {
    let memory = memories.get(draft);
    if (!memory) {
        memory = {attempted: new SvelteSet(), missed: new SvelteSet(), ownerless: new SvelteSet()};
        memories.set(draft, memory);
    }
    return memory;
}

function awaits(draft: PlannerDraft, pair: string): boolean {
    const fx = draft.fx(pair);
    return !fx || rateAwaitsRead(fx);
}

export class FxRateReader {
    readonly load = new SourceLoad();
    /** Pairs waiting for the running read. */
    waiting = $state<string[]>([]);
    busy = $state(false);
    error = $state<SourceLoadError | null>(null);

    #sequence = 0;
    /** Pairs of the last failed read, for «Retry». */
    #failed = $state<string[]>([]);
    /** Pairs `follow` asked while its step is open: a failed read is repeated by «Retry», or along with a new pair, never on its own. */
    readonly #asked = new SvelteSet<string>();

    isReading(pair: string): boolean {
        return this.busy && this.waiting.includes(pair);
    }

    notStored(draft: PlannerDraft, pair: string): boolean {
        return memoryOf(draft).missed.has(pair);
    }

    ownerless(draft: PlannerDraft, pair: string): boolean {
        return memoryOf(draft).ownerless.has(pair);
    }

    /** What the last read said about the pair (X-R45b): this step's read, or the re-read before «Calcola». */
    issues(draft: PlannerDraft, pair: string): SourceIssue[] {
        return fxPairIssues(draft, pair);
    }

    /** Needed pairs never read in this session and still waiting for a rate. */
    pending(draft: PlannerDraft): string[] {
        const memory = memoryOf(draft);
        return draft.requiredPairs.filter((pair) => !memory.attempted.has(pair) && awaits(draft, pair));
    }

    /**
     * A newer call supersedes an older one and carries its pairs too; the pairs
     * are taken only after the Broker scope is known, so none is lost in between.
     */
    async read(draft: PlannerDraft, pairs: readonly string[], accountGeneration: number): Promise<void> {
        if (pairs.length === 0) return;
        const memory = memoryOf(draft);
        const sequence = ++this.#sequence;
        this.waiting = [...new Set([...this.waiting, ...pairs])];
        for (const pair of pairs) {
            memory.missed.delete(pair);
            memory.ownerless.delete(pair);
        }
        forgetFxPairIssues(draft, pairs);
        this.busy = true;
        this.error = null;
        let owners: number[];
        try {
            owners = selectableIds(await loadCopyScope());
        } catch {
            if (sequence === this.#sequence) this.#finish(SCOPE_ERROR, this.waiting);
            return;
        }
        if (sequence !== this.#sequence) return;
        const needed = new Set(draft.requiredPairs);
        const wanted = this.waiting.filter((pair) => needed.has(pair) && awaits(draft, pair));
        if (wanted.length === 0 || !isCurrencyCode(draft.data.valuationCurrency)) {
            this.#finish(null, []);
            return;
        }
        if (owners.length === 0) {
            for (const pair of wanted) {
                memory.ownerless.add(pair);
                memory.attempted.add(pair);
            }
            this.#finish(null, []);
            return;
        }
        draft.refreshAsOf();
        const source = await this.load.load({asOf: draft.data.asOf, targetCurrency: draft.data.valuationCurrency, sections: ['fx_quotes'], brokerIds: owners, assetIds: [], fxPairs: wanted}, accountGeneration);
        if (sequence !== this.#sequence) return;
        if (!source) {
            if (this.load.status === 'error') this.#finish(this.load.error, wanted);
            else this.#finish(null, []);
            return;
        }
        const outcome = applyAwaitingFxRates(draft, source, newCopyRecord(draft, 'fx', source), wanted);
        for (const pair of outcome.missing) memory.missed.add(pair);
        rememberFxPairIssues(draft, wanted, outcome.issues);
        for (const pair of wanted) memory.attempted.add(pair);
        this.#finish(null, []);
    }

    /**
     * Reads the pending pairs while a step is open, the ones that appear meanwhile too, and stops with it. Call it while
     * the step's component is created.
     */
    follow(draft: () => PlannerDraft, accountGeneration: () => number): void {
        $effect(() => {
            const current = draft();
            const pending = this.pending(current);
            const required = current.requiredPairs;
            untrack(() => {
                // A pair no longer needed may come back: it is asked again then.
                for (const pair of this.#asked) if (!required.includes(pair)) this.#asked.delete(pair);
                if (pending.every((pair) => this.#asked.has(pair))) return;
                // Every pending pair travels: a new read drops the error, so the failed ones must be in it.
                for (const pair of pending) this.#asked.add(pair);
                void this.read(current, pending, accountGeneration());
            });
        });
        onDestroy(() => this.stop());
    }

    /** True while a rate `follow` reads is still to come: until then nothing says whether LibreFolio has it. */
    awaited(draft: PlannerDraft): boolean {
        return this.busy || this.pending(draft).some((pair) => !this.#asked.has(pair));
    }

    /** Reads again the pairs of the last failed read. */
    retry(draft: PlannerDraft, accountGeneration: number): void {
        const pairs = [...this.#failed];
        this.#failed = [];
        void this.read(draft, pairs, accountGeneration);
    }

    get canRetry(): boolean {
        return this.error !== null && this.#failed.length > 0;
    }

    stop(): void {
        this.#sequence += 1;
        this.load.stop();
        this.#finish(null, []);
    }

    dismiss(): void {
        this.error = null;
        this.#failed = [];
    }

    #finish(error: SourceLoadError | null, failed: readonly string[]): void {
        this.#failed = error ? [...failed] : [];
        this.busy = false;
        this.waiting = [];
        this.error = error;
    }
}
