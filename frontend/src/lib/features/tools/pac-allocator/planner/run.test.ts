/**
 * The run keeps the phase the calculation reports (V3 of project 67): the client hands each progress message of the run to
 * `onProgress`; the run keeps the last one, forgets it when the result comes, and ignores a message of a run it superseded.
 *
 * The pause (lot PN-P3 of release 1.5): a round that can still improve puts its plan on screen and waits for an answer.
 * The invariant behind most cases: a plan shown is never lost, and never replaced by an error. `runTool` is a stand-in the
 * test drives as the server would; it rejects as the client does when its signal is aborted.
 */
import {afterEach, describe, expect, it, vi} from 'vitest';

const {runTool, notify} = vi.hoisted(() => ({runTool: vi.fn(), notify: vi.fn()}));

vi.mock('../../client', () => ({runTool}));
vi.mock('$lib/stores/app/notify.svelte', () => ({notify}));
vi.mock('../../contracts', async (importOriginal) => ({...(await importOriginal<object>()), assertToolAccount: () => undefined}));

import {ToolClientError} from '../../contracts';
import type {BuiltRequest} from './request';
import {PlannerRun} from './run.svelte';

const BUILT = {request: {}, resolved: {}, ids: {}, revision: 3, fingerprint: 'f', counts: {assets: 0, operativeBrokers: 0, buyRoutes: 0, fxPairs: 0}} as unknown as BuiltRequest;
const SUCCESS = {status: 'success', result: {result_state: 'ready_no_op', issues: []}, metrics: {}, batch: {metrics: {}}, execution_id: 'x'};

function progress(phase: string): {kind: 'progress'; correlation_id: string; phase: string; step: null; total: null} {
    return {kind: 'progress', correlation_id: 'c', phase, step: null, total: null};
}

afterEach(() => {
    runTool.mockReset();
    notify.mockReset();
});

describe('the run keeps the phase', () => {
    it('the run keeps the last phase received, and forgets it at the result', async () => {
        const seen: (string | null)[] = [];
        let finish: (value: unknown) => void = () => {};
        runTool.mockImplementationOnce((_code, _version, options: {onProgress?: (event: unknown) => void}) => {
            options.onProgress?.(progress('validate'));
            seen.push(run.progress);
            options.onProgress?.(progress('model'));
            options.onProgress?.(progress('search'));
            seen.push(run.progress);
            return new Promise((resolve) => (finish = resolve));
        });
        const run = new PlannerRun(() => ({}) as never);
        expect(run.progress).toBeNull();
        const started = run.start(BUILT, 0);
        await Promise.resolve();
        expect(seen).toEqual(['validate', 'search']);
        expect(run.progress).toBe('search');
        finish(SUCCESS);
        await started;
        expect(run.progress).toBeNull();
    });

    it('a message of a run another one superseded is ignored', async () => {
        let late: (event: unknown) => void = () => {};
        runTool.mockImplementationOnce((_code, _version, options: {onProgress?: (event: unknown) => void}) => {
            late = options.onProgress ?? late;
            return new Promise(() => {});
        });
        runTool.mockImplementationOnce(() => new Promise(() => {}));
        const run = new PlannerRun(() => ({}) as never);
        void run.start(BUILT, 0);
        void run.start(BUILT, 0);
        await Promise.resolve();
        late(progress('verify'));
        expect(run.progress).toBeNull();
        run.dispose();
    });
});

/** Invented answers: only what the run reads. */
const plan = (id: string) => ({id, result_state: 'ready_incumbent', issues: []});
const success = (result: unknown) => ({status: 'success', result, metrics: {}, batch: {metrics: {server_processing_ms: 9}}, execution_id: 'x'});
const failure = () => ({status: 'error', error: {code: 'worker_failed', retryable: true, issue_count: 0}, metrics: {}, batch: {metrics: {}}, execution_id: 'x'});

const PAUSE_MS = 300_000;

interface Handlers {
    signal: AbortSignal;
    onProgress: (event: unknown) => void;
    onRound: (round: unknown) => void;
    onClosed: (reason: string) => void;
}

/** One calculation: what the page asked, and what the server does next. */
class Calculation {
    handlers!: Handlers;
    finish: (item: unknown) => void = () => {};
    fail: (error: unknown) => void = () => {};
    /** The answers the page gave, in order. */
    answers: string[] = [];
    /** The page's answer waits for these: the server's «accepted» (`true`), «not paused any more» (`false`), or an error. */
    #replies: {resolve: (accepted: boolean) => void; reject: (error: unknown) => void}[] = [];

    constructor() {
        runTool.mockImplementationOnce((_code, _version, options: Handlers) => {
            this.handlers = options;
            return new Promise((resolve, reject) => {
                this.finish = resolve;
                this.fail = reject;
                options.signal.addEventListener('abort', () => reject(new ToolClientError('aborted', 'waiting_stopped')));
            });
        });
    }

    round(result: unknown, answerWithinMs = PAUSE_MS): void {
        this.handlers.onRound({
            executionId: 'x',
            metrics: {},
            result,
            answerWithinMs,
            answer: (answer: string) => {
                this.answers.push(answer);
                return new Promise((resolve, reject) => this.#replies.push({resolve, reject}));
            },
        });
    }

    search(step = 1): void {
        this.handlers.onProgress({kind: 'progress', correlation_id: 'c', phase: 'search', step, total: 9});
    }

    #reply() {
        const reply = this.#replies.shift();
        if (!reply) throw new Error('the page gave no answer to reply to');
        return reply;
    }

    accepted(): void {
        this.#reply().resolve(true);
    }

    /** 409: the calculation is not paused any more. */
    refused(): void {
        this.#reply().resolve(false);
    }

    lost(): void {
        this.refuse(new ToolClientError('network', 'network_failed'));
    }

    refuse(error: ToolClientError): void {
        this.#reply().reject(error);
    }
}

/** Every promise already settled has told its followers. */
const settled = () => new Promise((resolve) => setTimeout(resolve, 0));

const events = () => notify.mock.calls.map(([event]) => (event as {name: string}).name);
const completed = () => events().filter((name) => name.endsWith('.completed')).length;

/** A run paused on its first round, with the plan on screen. */
async function paused(): Promise<{run: PlannerRun; calculation: Calculation; first: ReturnType<typeof plan>; outcome: PlannerRun['outcome']}> {
    const calculation = new Calculation();
    const run = new PlannerRun(() => ({}) as never);
    const started = run.start(BUILT, 0);
    calculation.search();
    const first = plan('first');
    calculation.round(first);
    await started;
    return {run, calculation, first, outcome: run.outcome};
}

/** The same run, one accepted «keep searching» later. */
async function searchingOn() {
    const state = await paused();
    const continued = state.run.continue();
    state.calculation.accepted();
    await continued;
    return state;
}

const screen = (run: PlannerRun) => ({busy: run.running, paused: run.paused !== null, answering: run.answering, closed: run.closed?.reason ?? null, stopped: run.stopped});
const AT_REST = {busy: false, paused: false, answering: false, closed: null, stopped: false};

describe('the pause between two rounds', () => {
    it('a checkpoint pauses the run with its result', async () => {
        // `paused()` awaits `start`: a pause does not hold it back.
        const {run, first} = await paused();
        expect(screen(run)).toEqual({...AT_REST, paused: true});
        expect(run.paused).toEqual({answerWithinMs: PAUSE_MS});
        expect(run.outcome).toMatchObject({kind: 'result', built: BUILT, executionId: 'x'});
        expect(run.outcome?.kind === 'result' && run.outcome.result).toBe(first);
        // The request's own time would count the wait for the answer.
        expect(run.outcome?.kind === 'result' && run.outcome.batch).toBeNull();
        expect([run.round, run.progress, run.steps, run.kept]).toEqual([1, null, null, null]);
        expect(completed()).toBe(1);
        await run.landed;
        run.dispose();
    });

    it('continue sends the command and goes back to busy', async () => {
        const {run, calculation, first, outcome} = await paused();
        const continued = run.continue();
        expect(calculation.answers).toEqual(['continue']);
        expect(screen(run)).toEqual({...AT_REST, paused: true, answering: true});

        calculation.accepted();
        await continued;
        expect(screen(run)).toEqual({...AT_REST, busy: true});
        expect([run.busy, run.round]).toEqual([BUILT, 2]);
        // The plan already found is still there, and the wait has something to resolve on.
        expect(run.outcome).toBe(outcome);
        expect(run.kept).toBe(first);
        const landed = vi.fn();
        void run.landed.then(landed);
        await settled();
        expect(landed).not.toHaveBeenCalled();

        calculation.search(4);
        expect([run.progress, run.steps, run.round]).toEqual(['search', {step: 4, total: 9}, 2]);
        const second = plan('second');
        calculation.round(second);
        await settled();
        expect(landed).toHaveBeenCalledTimes(1);
        expect(run.paused).not.toBeNull();
        expect([run.round, run.outcome?.kind === 'result' && run.outcome.result]).toEqual([2, second]);
        expect(completed()).toBe(2);
        run.dispose();
    });

    it('a second click on «keep searching» sends nothing', async () => {
        const {run, calculation} = await paused();
        const [first, second] = [run.continue(), run.continue()];
        await second;
        calculation.accepted();
        await first;
        // Nothing is paused any more: a third one neither.
        await run.continue();
        expect(calculation.answers).toEqual(['continue']);
        expect(run.round).toBe(2);
        run.dispose();
    });

    it.each(['progress', 'round'] as const)('a %s line of the next round that overtakes the answer’s «accepted» counts one round', async (line) => {
        const {run, calculation, outcome} = await paused();
        const continued = run.continue();
        calculation.search(1);
        expect([run.running, run.round]).toEqual([true, 2]);
        expect(run.outcome).toBe(outcome);
        if (line === 'round') calculation.round(plan('second'));
        calculation.accepted();
        await continued;
        // A round already ended is not searched again.
        expect(screen(run)).toEqual({...AT_REST, busy: line === 'progress', paused: line === 'round'});
        expect(run.round).toBe(2);
        run.dispose();
    });

    // Progress messages may be dropped: the plan of the next round must not depend on one.
    it.each(['round', 'result'] as const)('a next round told only by its %s, before the answer’s «accepted», is shown', async (line) => {
        const {run, calculation} = await paused();
        const continued = run.continue();
        const second = plan('second');
        if (line === 'round') calculation.round(second);
        else calculation.finish(success(second));
        await settled();
        calculation.accepted();
        await continued;
        expect(run.outcome?.kind === 'result' && run.outcome.result).toBe(second);
        expect(screen(run)).toEqual({...AT_REST, paused: line === 'round'});
        expect([run.round, completed()]).toEqual([2, 2]);
        run.dispose();
    });

    it('a search the server closed while «keep searching» was on its way has no further round', async () => {
        const {run, calculation, first} = await paused();
        const continued = run.continue();
        calculation.handlers.onClosed('unanswered');
        calculation.finish(success(plan('same plan, decoded again')));
        await settled();
        calculation.refused();
        await continued;
        expect(run.outcome?.kind === 'result' && run.outcome.result).toBe(first);
        expect(screen(run)).toEqual({...AT_REST, closed: 'unanswered'});
        expect([run.round, completed()]).toEqual([1, 1]);
        run.dispose();
    });

    it('the last round’s result ends the run, with no time of the whole request', async () => {
        const {run, calculation} = await searchingOn();
        const last = plan('last');
        calculation.finish(success(last));
        await run.landed;
        expect(screen(run)).toEqual(AT_REST);
        expect(run.outcome).toMatchObject({kind: 'result', batch: null});
        expect(run.outcome?.kind === 'result' && run.outcome.result).toBe(last);
        expect(completed()).toBe(2);
    });

    it('a calculation that never paused has the time of its request', async () => {
        const calculation = new Calculation();
        const run = new PlannerRun(() => ({}) as never);
        const started = run.start(BUILT, 0);
        calculation.finish(success(plan('only')));
        await started;
        expect(run.outcome).toMatchObject({kind: 'result', batch: {server_processing_ms: 9}});
        expect(completed()).toBe(1);
    });
});

describe('a first search with no plan yet', () => {
    it('the server that stops answers with an error of the Tool, to be tried again: not a broken stream', async () => {
        const calculation = new Calculation();
        const run = new PlannerRun(() => ({}) as never);
        const started = run.start(BUILT, 0);
        calculation.search();
        calculation.finish({...failure(), error: {code: 'service_unavailable', retryable: true, issue_count: 0}});
        await started;
        await settled();
        expect(run.outcome).toMatchObject({kind: 'tool_error', built: BUILT, error: {code: 'service_unavailable', retryable: true}});
        expect(screen(run)).toEqual(AT_REST);
        expect(events()).toEqual(['tool.pac-plan.failed']);
    });
});

describe('the plan on screen is the answer', () => {
    it('accept ends the run and keeps the result', async () => {
        const {run, calculation, outcome} = await paused();
        run.accept();
        expect(calculation.answers).toEqual(['enough']);
        expect(screen(run)).toEqual(AT_REST);
        expect(run.outcome).toBe(outcome);
        // The stream stays open while the answer travels, then nobody reads it.
        expect(calculation.handlers.signal.aborted).toBe(false);
        // What the server still says is about a calculation the page is done with.
        calculation.handlers.onClosed('accepted');
        calculation.accepted();
        await settled();
        expect(calculation.handlers.signal.aborted).toBe(true);
        calculation.finish(success(plan('first')));
        await settled();
        expect(screen(run)).toEqual(AT_REST);
        expect(run.outcome).toBe(outcome);
        expect(completed()).toBe(1);
    });

    it('`accepted` is the user’s own answer: never told back as a reason', async () => {
        const {run, calculation, outcome} = await paused();
        calculation.handlers.onClosed('accepted');
        expect(screen(run)).toEqual({...AT_REST, paused: true});
        calculation.finish(success(plan('first')));
        await settled();
        expect(run.closed).toBeNull();
        expect(run.outcome).toBe(outcome);
        run.dispose();
    });

    it('an «enough» that never arrives still closes the calculation, and nobody is told', async () => {
        const {run, calculation, outcome} = await paused();
        run.accept();
        calculation.lost();
        await settled();
        expect(calculation.handlers.signal.aborted).toBe(true);
        expect(screen(run)).toEqual(AT_REST);
        expect(run.outcome).toBe(outcome);
    });

    it.each(['accept', 'stop'] as const)('%s during a further round ends it and keeps the plan: not a stopped wait', async (action) => {
        const {run, calculation, outcome} = await searchingOn();
        run[action]();
        await run.landed;
        await settled();
        expect(calculation.handlers.signal.aborted).toBe(true);
        expect(calculation.answers, 'nothing is paused: there is no question to answer').toEqual(['continue']);
        expect(screen(run)).toEqual(AT_REST);
        expect(run.outcome).toBe(outcome);
        expect(events()).toEqual(['tool.pac-plan.completed']);
    });

    it('a stop in the first round is a stopped wait, with nothing shown', async () => {
        const calculation = new Calculation();
        const run = new PlannerRun(() => ({}) as never);
        const started = run.start(BUILT, 0);
        run.stop();
        await started;
        expect(calculation.handlers.signal.aborted).toBe(true);
        await settled();
        expect(screen(run)).toEqual({...AT_REST, stopped: true});
        expect(run.outcome).toBeNull();
        expect(events()).toEqual([]);
    });
});

describe('a search that ends by itself after a pause', () => {
    it.each(['unanswered', 'yielded', 'replaced', 'memory', 'failed', 'server_stopping'] as const)('a closed calculation keeps the result and says why: %s', async (reason) => {
        const {run, calculation, outcome} = await paused();
        calculation.handlers.onClosed(reason);
        expect(screen(run)).toEqual({...AT_REST, closed: reason});
        expect(run.closed?.answerWithinMs).toBe(PAUSE_MS);
        // The result line repeats the plan on screen: the object stays, or the page would be drawn again under the reader.
        calculation.finish(success(plan('first')));
        await settled();
        expect(screen(run)).toEqual({...AT_REST, closed: reason});
        expect(run.outcome).toBe(outcome);
        expect(completed()).toBe(1);
    });

    it('a lost connection after a checkpoint keeps it, and is not called an error of the search', async () => {
        const {run, calculation, outcome} = await paused();
        calculation.fail(new ToolClientError('protocol', 'invalid_response', {connectionLost: true}));
        await settled();
        expect(screen(run)).toEqual({...AT_REST, closed: 'connection_lost'});
        expect(run.closed?.answerWithinMs).toBe(PAUSE_MS);
        expect(run.outcome).toBe(outcome);
        expect(events()).toEqual(['tool.pac-plan.completed']);
    });

    it('the server’s reason stays when the connection drops after it', async () => {
        const {run, calculation} = await searchingOn();
        calculation.handlers.onClosed('server_stopping');
        calculation.fail(new ToolClientError('protocol', 'invalid_response', {connectionLost: true}));
        await run.landed;
        expect(screen(run)).toEqual({...AT_REST, closed: 'server_stopping'});
    });

    it('a connection lost before the first plan is the error it was: there is no plan to keep', async () => {
        const calculation = new Calculation();
        const run = new PlannerRun(() => ({}) as never);
        const started = run.start(BUILT, 0);
        calculation.fail(new ToolClientError('protocol', 'invalid_response', {connectionLost: true}));
        await started;
        await settled();
        expect(run.closed).toBeNull();
        expect(run.outcome).toMatchObject({kind: 'client_error', error: {kind: 'protocol', code: 'invalid_response'}});
    });

    it('a stream that ends after a checkpoint keeps the checkpoint', async () => {
        const {run, calculation, outcome} = await paused();
        calculation.fail(new ToolClientError('protocol', 'invalid_response'));
        await settled();
        expect(screen(run)).toEqual({...AT_REST, closed: 'failed'});
        expect(run.outcome).toBe(outcome);
        expect(events()).toEqual(['tool.pac-plan.completed']);
    });

    it.each([
        ['a broken stream', (calculation: Calculation) => calculation.fail(new ToolClientError('timeout', 'transport_timeout'))],
        ['an error of the Tool', (calculation: Calculation) => calculation.finish(failure())],
        ['an error nobody expected', (calculation: Calculation) => calculation.fail(new Error('broken'))],
    ])('a further round that ends with %s keeps the plan, and never shows the error', async (_name, end) => {
        const {run, calculation, outcome} = await searchingOn();
        end(calculation);
        await run.landed;
        expect(screen(run)).toEqual({...AT_REST, closed: 'failed'});
        expect(run.closed?.answerWithinMs).toBe(PAUSE_MS);
        expect(run.outcome).toBe(outcome);
        expect(events()).toEqual(['tool.pac-plan.completed']);
    });

    it('the server’s reason during a further round stays, whatever ends the stream after it', async () => {
        const {run, calculation, outcome} = await searchingOn();
        calculation.handlers.onClosed('replaced');
        // The result line is still to come.
        expect(run.running).toBe(true);
        calculation.finish(failure());
        await run.landed;
        expect(screen(run)).toEqual({...AT_REST, closed: 'replaced'});
        expect(run.outcome).toBe(outcome);
    });

    it('an answer that comes too late closes the search, then the server says why', async () => {
        const {run, calculation, outcome} = await paused();
        const continued = run.continue();
        calculation.refused();
        await continued;
        expect(screen(run)).toEqual({...AT_REST, closed: 'failed'});
        expect([run.outcome, run.round]).toEqual([outcome, 1]);

        calculation.handlers.onClosed('unanswered');
        calculation.finish(success(plan('first')));
        await settled();
        expect(run.closed).toEqual({reason: 'unanswered', answerWithinMs: PAUSE_MS});
        expect(run.outcome).toBe(outcome);
        expect(completed()).toBe(1);
    });

    it('a server’s reason that came before the refusal is not replaced by it', async () => {
        const {run, calculation, outcome} = await paused();
        const continued = run.continue();
        calculation.handlers.onClosed('unanswered');
        calculation.refused();
        await continued;
        expect(run.closed).toEqual({reason: 'unanswered', answerWithinMs: PAUSE_MS});
        expect(run.outcome).toBe(outcome);
        run.dispose();
    });

    it.each([
        ['an answer the server refused', new ToolClientError('http', 'request_rejected', {httpStatus: 500})],
        ['an answer that timed out', new ToolClientError('timeout', 'transport_timeout')],
    ])('%s closes the search as an error, not as a lost connection', async (_name, error) => {
        const {run, calculation} = await paused();
        const continued = run.continue();
        calculation.refuse(error);
        await continued;
        expect(screen(run)).toEqual({...AT_REST, closed: 'failed'});
    });

    it('an answer that never arrives closes the search and leaves the server', async () => {
        const {run, calculation, outcome} = await paused();
        const continued = run.continue();
        calculation.lost();
        await continued;
        expect(screen(run)).toEqual({...AT_REST, closed: 'connection_lost'});
        expect(run.closed?.answerWithinMs).toBe(PAUSE_MS);
        expect(calculation.handlers.signal.aborted).toBe(true);
        await settled();
        expect(screen(run)).toEqual({...AT_REST, closed: 'connection_lost'});
        expect(run.outcome).toBe(outcome);
    });

    it('no memory for a further round, with no pause at all: the plan is the result line’s', async () => {
        const calculation = new Calculation();
        const run = new PlannerRun(() => ({}) as never);
        const started = run.start(BUILT, 0);
        calculation.handlers.onClosed('memory');
        expect([run.running, run.outcome]).toEqual([true, null]);
        const only = plan('only');
        calculation.finish(success(only));
        await started;
        expect(run.outcome?.kind === 'result' && run.outcome.result).toBe(only);
        expect(run.closed).toEqual({reason: 'memory', answerWithinMs: null});
        expect(completed()).toBe(1);
    });
});

describe('the user leaves a paused search', () => {
    it('a draft change while paused ends the calculation', async () => {
        const {run, calculation, outcome} = await paused();
        run.leavePause();
        expect(screen(run)).toEqual({...AT_REST, closed: 'configuration'});
        expect(calculation.handlers.signal.aborted).toBe(true);
        expect(calculation.answers, 'closing the stream is the answer').toEqual([]);
        await settled();
        expect(screen(run)).toEqual({...AT_REST, closed: 'configuration'});
        expect(run.outcome).toBe(outcome);
        expect(completed()).toBe(1);
    });

    it('with nothing paused, going back to the configuration ends nothing', async () => {
        const {run, calculation} = await searchingOn();
        run.leavePause();
        expect(screen(run)).toEqual({...AT_REST, busy: true});
        expect(calculation.handlers.signal.aborted).toBe(false);
        run.dispose();
        expect(calculation.handlers.signal.aborted).toBe(true);
    });

    it('a new calculation starts clean: the old pause and its reason are gone, its late lines count for nothing', async () => {
        const {run, calculation} = await searchingOn();
        calculation.round(plan('second'));
        const next = new Calculation();
        const started = run.start(BUILT, 0);
        expect(calculation.handlers.signal.aborted).toBe(true);
        expect([screen(run), run.round, run.kept]).toEqual([{...AT_REST, busy: true}, 1, null]);
        calculation.handlers.onClosed('replaced');
        calculation.round(plan('late'));
        calculation.search(5);
        await settled();
        expect([screen(run), run.round, run.steps]).toEqual([{...AT_REST, busy: true}, 1, null]);

        // Its own first round fails with no plan of its own on screen: the error is shown, as before.
        next.finish(failure());
        await started;
        expect(run.outcome?.kind).toBe('tool_error');
        expect(run.closed).toBeNull();
    });

    it('discarding a paused plan ends the calculation and leaves nothing on screen', async () => {
        const {run, calculation} = await paused();
        run.discard();
        expect(calculation.answers).toEqual(['enough']);
        calculation.accepted();
        await settled();
        expect(calculation.handlers.signal.aborted).toBe(true);
        expect([screen(run), run.outcome]).toEqual([AT_REST, null]);
    });
});
