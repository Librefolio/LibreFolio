/**
 * A planner calculation that pauses between two rounds (lot PN-P3 of release 1.5), driven by the test.
 *
 * A pause needs a stream that stays open while the page answers: `route.fulfill` hands a whole body over at once, and the
 * engine pauses only on a plan it cannot prove within its time limit, which no small scenario can promise. So the page's own
 * `fetch` is wrapped, for the streaming route only (`addInitScript`, before the app loads): the request goes to the real
 * server without `pausable`, its whole answer is kept, and the page gets an open stream whose lines the test sends. The
 * lines are the real answer's, with the proof and the rounds set apart here: ids, versions and fingerprint match by
 * construction, and the page's codec reads a real plan.
 *
 * The page's answers (`POST /tools/rounds/{execution_id}`) are plain requests: a route records them and accepts each one.
 *
 * Only types are imported: nothing here needs the Playwright runtime.
 */

import type {Page} from '@playwright/test';

const STREAM_PATH = '/api/v1/tools/compute/stream';
const ROUNDS_PATH = '/api/v1/tools/rounds/';

/** The margin of the paused plans: an invented figure, the same in every case. */
export const PAUSED_MARGIN = {amount: '4.25', scale_end: '10', currency: 'EUR'};
export const PAUSED_ANSWER_MS = 300_000;

type Json = Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any

/** What the wrapped `fetch` publishes on the page, for the last calculation asked. */
export type HeldCompute = {
    /** The page asked for the pause (`?pausable=true`). */
    pausable: boolean;
    /** The server's whole answer; `null` while the engine works. */
    answer: string | null;
    /** The page closed the request. */
    aborted: boolean;
    send: (text: string, last: boolean) => void;
};

type HeldWindow = Window & {__lfSpecHeldCompute?: HeldCompute};

/** Runs in the page, before the app: self-contained, it closes over nothing of this module. */
export function wrapComputeFetch(path: string): void {
    const native = window.fetch;
    window.fetch = async function (input: RequestInfo | URL, init?: RequestInit): Promise<Response> {
        const url = new URL(input instanceof Request ? input.url : String(input), window.location.href);
        if (url.pathname !== path) return native.call(window, input, init);
        let controller!: ReadableStreamDefaultController<Uint8Array>;
        const held: HeldCompute = {
            pausable: url.searchParams.get('pausable') === 'true',
            answer: null,
            aborted: false,
            send: (text, last) => {
                controller.enqueue(new TextEncoder().encode(text));
                if (last) controller.close();
            },
        };
        (window as HeldWindow).__lfSpecHeldCompute = held;
        url.searchParams.delete('pausable');
        const response = await native.call(window, url.href, init);
        if (!response.ok) return response;
        const answer = await response.text();
        const stream = new ReadableStream<Uint8Array>({start: (given) => void (controller = given)});
        init?.signal?.addEventListener('abort', () => {
            held.aborted = true;
            try {
                controller.error(new DOMException('The request was aborted', 'AbortError'));
            } catch {
                // The stream has already ended.
            }
        });
        held.answer = answer;
        return new Response(stream, {status: response.status, headers: {'Content-Type': 'application/x-ndjson'}});
    };
}

/** The lines the test sends, made from the server's whole answer. */
export function pausedLines(answer: string): {executionId: string; round: Json; search: (step: number, total: number) => Json; result: (rounds: number) => Json} {
    const lines = answer
        .split('\n')
        .filter((line) => line.trim() !== '')
        .map((line) => JSON.parse(line) as Json);
    const last = lines.at(-1);
    const item = last?.kind === 'result' ? (last.response.results[0] as Json) : null;
    if (!last || item?.status !== 'success' || item.result.result_state !== 'ready_incumbent') throw new Error(`the seed must give a plan to pause on: ${answer.slice(-2_000)}`);

    // The same plan, as the search shows it when its time runs out: not proven, at most `PAUSED_MARGIN` from the best.
    const open = structuredClone(item);
    open.result.stop_reason = 'time_limit';
    open.result.proof = {kind: 'not_proven', reason_code: 'allocation.exact_proof_not_established', margin: PAUSED_MARGIN};
    return {
        executionId: item.execution_id as string,
        round: {kind: 'round', answer_within_ms: PAUSED_ANSWER_MS, result: open},
        search: (step, total) => ({kind: 'progress', correlation_id: item.correlation_id, phase: 'search', step, total}),
        result: (rounds) => {
            const closing = structuredClone(last);
            for (const stage of closing.response.results[0].result.solver_evidence.stages as Json[]) stage.settings.push({name: 'rounds', value: String(rounds)});
            return closing;
        },
    };
}

export type PausedCompute = {
    /** The engine answered: the lines to send, made from its answer. */
    answered: (timeoutMs: number) => Promise<ReturnType<typeof pausedLines>>;
    /** Sends lines on the open stream; with `last`, the stream ends after them. */
    send: (lines: readonly Json[], options?: {last?: boolean}) => Promise<void>;
    state: () => Promise<{pausable: boolean; aborted: boolean}>;
    /** The page's answers to the pauses, in order. */
    answers: ReadonlyArray<{executionId: string; answer: string}>;
};

/** Install before the page's first load: the wrapper is there from the next navigation on. */
export async function holdCompute(page: Page): Promise<PausedCompute> {
    const answers: Array<{executionId: string; answer: string}> = [];
    await page.addInitScript(wrapComputeFetch, STREAM_PATH);
    await page.route(
        (url) => url.pathname.startsWith(ROUNDS_PATH),
        async (route) => {
            const executionId = decodeURIComponent(new URL(route.request().url()).pathname.slice(ROUNDS_PATH.length));
            const {answer} = route.request().postDataJSON() as {answer: string};
            answers.push({executionId, answer});
            await route.fulfill({status: 200, json: {execution_id: executionId, answer}});
        },
    );
    return {
        answers,
        answered: async (timeoutMs) => {
            const answer = await page.waitForFunction(() => (window as HeldWindow).__lfSpecHeldCompute?.answer ?? null, null, {timeout: timeoutMs});
            return pausedLines((await answer.jsonValue()) as string);
        },
        send: async (lines, {last = false} = {}) => {
            const text = lines.map((line) => `${JSON.stringify(line)}\n`).join('');
            await page.evaluate(
                ([sent, ends]) => {
                    const held = (window as HeldWindow).__lfSpecHeldCompute;
                    if (!held) throw new Error('no calculation was asked: the wrapper of `fetch` saw no request');
                    held.send(sent, ends);
                },
                [text, last] as const,
            );
        },
        state: () =>
            page.evaluate(() => {
                const held = (window as HeldWindow).__lfSpecHeldCompute;
                return {pausable: held?.pausable ?? false, aborted: held?.aborted ?? false};
            }),
    };
}
