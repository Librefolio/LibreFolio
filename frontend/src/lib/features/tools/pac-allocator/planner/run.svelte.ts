/**
 * One calculation at a time (C4, D7, D15).
 *
 * The run keeps the request it sent, so the result is always shown against
 * the draft revision it describes. Stopping closes the stream, which ends the
 * calculation on the server; a late answer is discarded.
 *
 * A plan not proven the best may pause the calculation after a round (lot PN-P3 of release 1.5): the plan is shown at
 * once, and the user searches on or keeps it. From then on a plan is on screen and is never lost: whatever ends the
 * search later (no answer, the server, an error, the user) leaves it there, with the reason in `closed`.
 */
import {runTool, type ToolClosedReason, type ToolProgress, type ToolRound} from '../../client';
import {ToolClientError, assertToolAccount, type CompatibleToolDescriptor, type ToolBatchMetrics, type ToolItemMetrics} from '../../contracts';
import {notify} from '$lib/stores/app/notify.svelte';
import {PAC_PLANNER_PROFILE, type PlannerProfile} from './profile';
import type {BuiltRequest} from './request';
import type {PlannerResult, PlannerContractVersion, PlannerToolCode} from './types';

export type PlannerDescriptor = CompatibleToolDescriptor<PlannerToolCode, PlannerContractVersion>;

export type RunOutcome =
    | {kind: 'result'; built: BuiltRequest; result: PlannerResult; metrics: ToolItemMetrics; /** `null` after a pause: the request's own time would count the wait for the answer. */ batch: ToolBatchMetrics | null; executionId: string | null}
    | {kind: 'tool_error'; built: BuiltRequest; error: {code: string; retryable: boolean; issue_count: number}; metrics: ToolItemMetrics; batch: ToolBatchMetrics; executionId: string | null}
    | {kind: 'client_error'; built: BuiltRequest; error: ToolClientError};

/** The calculation waits for an answer: how long, from when the plan came. */
export interface RunPause {
    readonly answerWithinMs: number;
}

/**
 * Why a further round that ended on `error` searches no more. A link that dropped is the page's own reason: the server
 * cannot send it, and it is not the search that failed.
 */
const endedOn = (error: unknown): RunClosed['reason'] => (error instanceof ToolClientError && (error.kind === 'network' || error.connectionLost) ? 'connection_lost' : 'failed');

/**
 * Why the search ended with its plan still open to improvement: the server's reason (`accepted` is the user's own answer,
 * never told back), or one of the page's own: `configuration`, the user going back to the draft, and `connection_lost`.
 */
export interface RunClosed {
    readonly reason: Exclude<ToolClosedReason, 'accepted'> | 'configuration' | 'connection_lost';
    /** How long a pause of this search waits, `null` when it never paused. */
    readonly answerWithinMs: number | null;
}

export class PlannerRun {
    /** The request being searched; `null` when idle and during a pause. Raw: replaced whole, never edited in place. */
    busy = $state.raw<BuiltRequest | null>(null);
    /** The last plan or answer that came, a paused round's included. A stopped wait leaves the previous one in place. Raw: immutable. */
    outcome = $state.raw<RunOutcome | null>(null);
    /** Set when the user stopped the calculation; cleared by the next run. */
    stopped = $state(false);
    /**
     * The phase the calculation last reported (V3 of project 67), as the service names it; `null` before the first message,
     * once the answer is in, and for a Tool that reports none. Only the current run's messages count.
     */
    progress = $state<string | null>(null);
    /** Where the search is, as last reported: `step` of `total` over every turn of the searches; `null` when not told. */
    steps = $state.raw<{step: number; total: number} | null>(null);
    /** The last round begun; the first is 1. A round given up leaves the plan of the one before on screen. */
    round = $state(1);
    /** The calculation waits for an answer on the plan in `outcome`. */
    paused = $state.raw<RunPause | null>(null);
    /** «Keep searching» is on its way to the server. */
    answering = $state(false);
    closed = $state.raw<RunClosed | null>(null);

    #descriptor: () => PlannerDescriptor;
    /** The Tool this run is for (F1 of project 67): its correlation prefix and its event names. */
    #profile: PlannerProfile;
    #controller: AbortController | null = null;
    #sequence = 0;
    /** The last round the server delivered in this run: its plan is on screen, and it carries the way to answer. */
    #shown: ToolRound<PlannerToolCode, PlannerContractVersion> | null = null;
    #landed: Promise<void> = Promise.resolve();
    #land: () => void = () => {};

    /** A getter: the renderer props are read when a run starts, never captured. The PAC when no profile is given. */
    constructor(descriptor: () => PlannerDescriptor, profile: PlannerProfile = PAC_PLANNER_PROFILE) {
        this.#descriptor = descriptor;
        this.#profile = profile;
    }

    get running(): boolean {
        return this.busy !== null;
    }

    /** The plan a further round can only improve; `null` in the first round. */
    get kept(): PlannerResult | null {
        return this.busy !== null && this.round > 1 && this.outcome?.kind === 'result' ? this.outcome.result : null;
    }

    /** Resolves once the search in progress has something to show, a paused round or its end. Never rejects. */
    get landed(): Promise<void> {
        return this.#landed;
    }

    /** A reply for an older run or another account session is dropped (D16). */
    #current(sequence: number, accountGeneration: number): boolean {
        if (sequence !== this.#sequence) return false;
        try {
            assertToolAccount(accountGeneration);
            return true;
        } catch {
            return false;
        }
    }

    #search(built: BuiltRequest): void {
        this.#land();
        this.#landed = new Promise((resolve) => (this.#land = resolve));
        this.busy = built;
        this.paused = null;
        this.answering = false;
        this.progress = null;
        this.steps = null;
    }

    #rest(): void {
        this.busy = null;
        this.paused = null;
        this.answering = false;
        this.progress = null;
        this.steps = null;
        this.#land();
    }

    /** The page is done with the calculation: nothing it still sends counts. Returns what ends it on the server. */
    #leave(): AbortController | null {
        const controller = this.#controller;
        this.#sequence += 1;
        this.#controller = null;
        this.#shown = null;
        this.#rest();
        return controller;
    }

    #close(reason: RunClosed['reason']): void {
        this.closed = {reason, answerWithinMs: this.#shown?.answerWithinMs ?? null};
    }

    #resultIn(built: BuiltRequest, outcome: Extract<RunOutcome, {kind: 'result'}>): void {
        this.outcome = outcome;
        // Signal for specs and diagnostics: states and counts only, never an amount. A paused round's plan counts: it is on screen.
        notify({name: this.#profile.events.completed, detail: {resultState: outcome.result.result_state, revision: built.revision, issues: outcome.result.issues.length}});
    }

    /** Resolves with the first plan or answer on screen: a pause does not hold it back. */
    start(built: BuiltRequest, accountGeneration: number): Promise<void> {
        this.#controller?.abort();
        const controller = new AbortController();
        const sequence = ++this.#sequence;
        this.#controller = controller;
        this.#shown = null;
        this.stopped = false;
        this.closed = null;
        this.round = 1;
        this.#search(built);
        void this.#run(built, accountGeneration, sequence, controller.signal);
        return this.#landed;
    }

    async #run(built: BuiltRequest, accountGeneration: number, sequence: number, signal: AbortSignal): Promise<void> {
        try {
            const item = await runTool(this.#profile.toolCode, this.#profile.contractVersion, {
                descriptor: this.#descriptor(),
                correlationId: `${this.#profile.correlationPrefix}-${built.revision}-${sequence}`,
                parameters: built.request,
                signal,
                onProgress: (event) => {
                    if (sequence === this.#sequence) this.#advance(built, event);
                },
                onRound: (round) => {
                    if (sequence !== this.#sequence) return;
                    if (this.paused) this.#nextRound(built);
                    this.#shown = round;
                    this.#resultIn(built, {kind: 'result', built, result: round.result as PlannerResult, metrics: round.metrics, batch: null, executionId: round.executionId});
                    this.#rest();
                    this.paused = {answerWithinMs: round.answerWithinMs};
                },
                onClosed: (reason) => {
                    if (sequence !== this.#sequence || reason === 'accepted') return;
                    this.#close(reason);
                    // During a pause this is the end; during a round the result line is still to come.
                    if (this.busy === null) this.#rest();
                },
            });
            if (!this.#current(sequence, accountGeneration)) return;
            if (item.status === 'success') {
                // The round asked for has ended before anything told that it had begun.
                if (this.answering) this.#nextRound(built);
                // At rest, the plan of the answer is the one on screen: replacing it would redraw it under the reader.
                if (this.busy === null) return;
                this.#resultIn(built, {kind: 'result', built, result: item.result as PlannerResult, metrics: item.metrics, batch: this.#shown ? null : item.batch.metrics, executionId: item.execution_id ?? null});
            } else if (this.#shown) {
                if (this.closed === null) this.#close('failed');
            } else {
                this.outcome = {kind: 'tool_error', built, error: item.error, metrics: item.metrics, batch: item.batch.metrics, executionId: item.execution_id ?? null};
                notify({name: this.#profile.events.failed, detail: {code: item.error.code, retryable: item.error.retryable, revision: built.revision}});
            }
        } catch (caught) {
            if (!this.#current(sequence, accountGeneration)) return;
            const error = caught instanceof ToolClientError ? caught : new ToolClientError('internal', 'unexpected_ui_error');
            if (error.kind === 'aborted') {
                this.stopped = true;
                return;
            }
            // A session change tears the renderer down; nothing to show.
            if (error.kind === 'session' || error.kind === 'authentication') return;
            if (this.#shown) {
                if (this.closed === null) this.#close(endedOn(error));
                return;
            }
            this.outcome = {kind: 'client_error', built, error};
            notify({name: this.#profile.events.failed, detail: {kind: error.kind, code: error.code, revision: built.revision}});
        } finally {
            if (sequence === this.#sequence) {
                this.#controller = null;
                this.#shown = null;
                this.#rest();
            }
        }
    }

    #advance(built: BuiltRequest, event: ToolProgress): void {
        // A line of the next round may arrive before the answer's own «accepted»: its result too (`#run`).
        if (this.paused) this.#nextRound(built);
        this.progress = event.phase;
        if (event.step !== null && event.total !== null) this.steps = {step: event.step, total: event.total};
    }

    #nextRound(built: BuiltRequest): void {
        this.round += 1;
        this.#search(built);
    }

    /** «Keep searching»: resolves when the next round has begun, or cannot. A second click changes nothing. */
    async continue(): Promise<void> {
        const pause = this.paused;
        const outcome = this.outcome;
        if (!pause || this.answering || !this.#shown || !outcome) return;
        const sequence = this.#sequence;
        this.answering = true;
        try {
            const accepted = await this.#shown.answer('continue');
            // The next round may have begun already, and even ended: then this pause is over.
            if (sequence !== this.#sequence || this.paused !== pause) return;
            if (accepted) {
                this.#nextRound(outcome.built);
                return;
            }
            // Not paused any more: the server is about to say why, and its line replaces this reason.
            this.#close('failed');
            this.#rest();
        } catch (error) {
            if (sequence !== this.#sequence || this.paused !== pause) return;
            this.#close(endedOn(error));
            this.#leave()?.abort();
        }
    }

    /** «This is fine»: the plan on screen is the answer, during a pause or while a further round is searched. */
    accept(): void {
        const round = this.paused ? this.#shown : null;
        const controller = this.#leave();
        if (round)
            void round
                .answer('enough')
                .then(undefined, () => undefined)
                .finally(() => controller?.abort());
        else controller?.abort(); // no pause to answer: closing the stream ends the calculation
    }

    /** The user goes back to the configuration, or changed it: a paused search ends. */
    leavePause(): void {
        if (!this.paused) return;
        this.#close('configuration');
        this.#leave()?.abort();
    }

    /** Stops the wait; with a plan already on screen, keeps it. */
    stop(): void {
        if (this.#shown) this.accept();
        else this.#controller?.abort();
    }

    discard(): void {
        if (this.paused) this.accept();
        this.closed = null;
        this.outcome = null;
    }

    dispose(): void {
        this.#leave()?.abort();
    }
}
