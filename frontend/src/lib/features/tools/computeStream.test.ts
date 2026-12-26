/**
 * The line reader of the Tool streaming route (lot V1 of project 67): `POST /api/v1/tools/compute/stream` answers one
 * JSON object per line, progress lines first and the result line last. These cases drive the reader with a fake
 * `fetch` whose body arrives in awkward chunks; the progress codec is the generated one (`./dev.py api sync`).
 */
import {afterEach, describe, expect, it, vi} from 'vitest';

const {observeFetchAnswer} = vi.hoisted(() => ({observeFetchAnswer: vi.fn((_url: string, _answer: unknown) => null as unknown)}));

vi.mock('$lib/api', () => ({
    apiRequestHeaders: () => ({'Accept-Language': 'it'}),
    observeFetchAnswer,
}));

import {ToolClientError} from './contracts';
import {ROUND_ANSWER_MARGIN_MS, TOOL_COMPUTE_STREAM_PATH, postComputeStream, readStreamLines, type ToolClosedLine, type ToolProgress, type ToolRoundLine} from './computeStream';

const encoder = new TextEncoder();

function progress(phase: string, step: number | null = null, total: number | null = null): Record<string, unknown> {
    return {kind: 'progress', correlation_id: 'corr', phase, step, total};
}

const RESULT = {kind: 'result', response: {request_id: 'r', results: []}};

function body(chunks: (string | Uint8Array)[]): ReadableStream<Uint8Array> {
    return new ReadableStream({
        start(controller) {
            for (const chunk of chunks) controller.enqueue(typeof chunk === 'string' ? encoder.encode(chunk) : chunk);
            controller.close();
        },
    });
}

function answer(stream: ReadableStream<Uint8Array>, status = 200): Response {
    return new Response(stream, {status, headers: {'Content-Type': 'application/x-ndjson'}});
}

async function lines(chunks: (string | Uint8Array)[]): Promise<string[]> {
    const out: string[] = [];
    for await (const line of readStreamLines(body(chunks))) out.push(line);
    return out;
}

function run(fetchImpl: typeof fetch, options: {signal?: AbortSignal; timeoutMs?: number} = {}): {events: ToolProgress[]; done: Promise<unknown>} {
    vi.stubGlobal('fetch', fetchImpl);
    const events: ToolProgress[] = [];
    const done = postComputeStream('{"request_id":"r"}', {signal: options.signal ?? new AbortController().signal, timeoutMs: options.timeoutMs ?? 5_000, onProgress: (event) => events.push(event)});
    return {events, done};
}

afterEach(() => {
    vi.unstubAllGlobals();
    vi.useRealTimers();
    observeFetchAnswer.mockClear();
});

describe('readStreamLines', () => {
    it('joins a line split across chunks', async () => {
        expect(await lines(['{"a":', '1}\n{"b"', ':2}\n'])).toEqual(['{"a":1}', '{"b":2}']);
    });

    it('decodes a multi-byte character split across chunks once it is whole', async () => {
        const bytes = encoder.encode('{"t":"€π"}\n');
        expect(await lines([bytes.slice(0, 7), bytes.slice(7, 9), bytes.slice(9)])).toEqual(['{"t":"€π"}']);
    });

    it('keeps a last line without a newline, and everything sent in one chunk', async () => {
        expect(await lines(['{"a":1}\n{"b":2}'])).toEqual(['{"a":1}', '{"b":2}']);
    });

    it('skips empty lines', async () => {
        expect(await lines(['\n{"a":1}\n\n', '\n'])).toEqual(['{"a":1}']);
    });
});

describe('postComputeStream', () => {
    it('hands every progress line over, then returns the response of the result line', async () => {
        const fetchMock = vi.fn(async () => answer(body([`${JSON.stringify(progress('validate'))}\n`, `${JSON.stringify(progress('search', 1, 2))}\n${JSON.stringify(RESULT)}\n`])));
        const {events, done} = run(fetchMock as unknown as typeof fetch);

        expect(await done).toEqual(RESULT.response);
        expect(events.map((event) => [event.phase, event.step, event.total])).toEqual([
            ['validate', null, null],
            ['search', 1, 2],
        ]);
        const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
        expect(url).toBe(TOOL_COMPUTE_STREAM_PATH);
        expect(init.method).toBe('POST');
        expect(init.body).toBe('{"request_id":"r"}');
        expect(init.credentials).toBe('same-origin');
        expect(init.headers).toMatchObject({'Content-Type': 'application/json', Accept: 'application/x-ndjson', 'Accept-Language': 'it'});
        expect(observeFetchAnswer).toHaveBeenCalledWith(TOOL_COMPUTE_STREAM_PATH, expect.objectContaining({status: 200}));
    });

    it('ignores a line of an unknown kind and a malformed progress line', async () => {
        const {events, done} = run((async () => answer(body([`{"kind":"later"}\n{"kind":"progress","phase":7}\n${JSON.stringify(RESULT)}\n`]))) as unknown as typeof fetch);
        expect(await done).toEqual(RESULT.response);
        expect(events).toEqual([]);
    });

    it('a stream that ends without its result line is a broken answer', async () => {
        const {done} = run((async () => answer(body([`${JSON.stringify(progress('validate'))}\n`]))) as unknown as typeof fetch);
        await expect(done).rejects.toMatchObject({kind: 'protocol', code: 'invalid_response'});
    });

    it('a line that is not JSON is a broken answer', async () => {
        const {done} = run((async () => answer(body(['not json\n']))) as unknown as typeof fetch);
        await expect(done).rejects.toMatchObject({kind: 'protocol', code: 'invalid_response'});
    });

    it('an HTTP refusal goes through the API error handling and comes back as its error', async () => {
        const refusal = new Error('handled');
        observeFetchAnswer.mockImplementationOnce(() => refusal);
        const {done} = run((async () => new Response(JSON.stringify({detail: {code: 'queue_full', retryable: true}}), {status: 429, headers: {'Content-Type': 'application/json'}})) as unknown as typeof fetch);
        await expect(done).rejects.toBe(refusal);
        expect(observeFetchAnswer).toHaveBeenCalledWith(TOOL_COMPUTE_STREAM_PATH, expect.objectContaining({status: 429, data: {detail: {code: 'queue_full', retryable: true}}}));
    });

    it('a call nothing answers is a network failure, reported like an Axios one', async () => {
        const {done} = run((async () => {
            throw new TypeError('Failed to fetch');
        }) as unknown as typeof fetch);
        await expect(done).rejects.toMatchObject({kind: 'network', code: 'network_failed'});
        expect(observeFetchAnswer).toHaveBeenCalledWith(TOOL_COMPUTE_STREAM_PATH, null);
    });

    it('the client timeout ends the wait as a timeout, not as a stop', async () => {
        vi.useFakeTimers();
        const fetchMock = vi.fn(
            (_url: string, init: RequestInit) =>
                new Promise<Response>((_resolve, reject) => {
                    init.signal?.addEventListener('abort', () => reject(new DOMException('aborted', 'AbortError')));
                }),
        );
        const {done} = run(fetchMock as unknown as typeof fetch, {timeoutMs: 1_000});
        const outcome = expect(done).rejects.toMatchObject({kind: 'timeout', code: 'transport_timeout'});
        await vi.advanceTimersByTimeAsync(1_000);
        await outcome;
    });

    it('a stop while reading cancels the stream and is a stop', async () => {
        const stop = new AbortController();
        let cancelled = false;
        const stream = new ReadableStream<Uint8Array>({
            start(controller) {
                controller.enqueue(encoder.encode(`${JSON.stringify(progress('validate'))}\n`));
            },
            cancel() {
                cancelled = true;
            },
        });
        const fetchMock = vi.fn(async (_url: string, init: RequestInit) => {
            init.signal?.addEventListener('abort', () => undefined);
            return answer(stream);
        });
        vi.stubGlobal('fetch', fetchMock);
        const done = postComputeStream('{}', {signal: stop.signal, timeoutMs: 5_000, onProgress: () => stop.abort()});
        await expect(done).rejects.toBeInstanceOf(ToolClientError);
        await expect(done).rejects.toMatchObject({kind: 'aborted', code: 'waiting_stopped'});
        expect(cancelled).toBe(true);
    });
});

/** A paused round as the server writes it: the generated codec is strict, so every field is here. Invented figures. */
function roundLine(answerWithinMs = 60_000, plan: unknown = {plan: 1}): Record<string, unknown> {
    const metrics = Object.fromEntries(['cleanup_ms', 'compute_ms', 'execution_ms', 'input_validation_ms', 'output_validation_ms', 'queue_wait_ms', 'serialization_ms', 'startup_ms', 'total_ms'].map((name) => [name, 1]));
    return {
        kind: 'round',
        answer_within_ms: answerWithinMs,
        result: {correlation_id: 'corr', tool_code: 'demo_tool', contract_version: '1.0.0', implementation_version: '1.0.0', schema_fingerprint: 'a'.repeat(64), execution_id: 'exec', metrics, status: 'success', result: plan},
    };
}

/** An answer whose lines the test sends when it wants; an abort of the request breaks its body, as in a browser. */
function openAnswer() {
    let controller!: ReadableStreamDefaultController<Uint8Array>;
    let signal: AbortSignal | undefined;
    const stream = new ReadableStream<Uint8Array>({start: (given) => void (controller = given)});
    const fetchMock = vi.fn(async (_url: string, init: RequestInit) => {
        signal = init.signal ?? undefined;
        signal?.addEventListener('abort', () => controller.error(new DOMException('aborted', 'AbortError')));
        return answer(stream);
    });
    return {
        fetchMock,
        send: (...sent: unknown[]) => controller.enqueue(encoder.encode(sent.map((line) => `${JSON.stringify(line)}\n`).join(''))),
        end: () => controller.close(),
        /** The link drops: reading the body fails, as when the server or the network goes away. */
        drop: () => controller.error(new TypeError('network error')),
        aborted: () => signal?.aborted ?? false,
    };
}

function pausable(fetchImpl: unknown, timeoutMs = 5_000) {
    vi.stubGlobal('fetch', fetchImpl);
    const rounds: ToolRoundLine[] = [];
    const resumes: (() => void)[] = [];
    const closed: ToolClosedLine[] = [];
    const events: ToolProgress[] = [];
    const done = postComputeStream('{"request_id":"r"}', {
        signal: new AbortController().signal,
        timeoutMs,
        onProgress: (event) => events.push(event),
        onRound: (round, resume) => {
            rounds.push(round);
            resumes.push(resume);
        },
        onClosed: (line) => closed.push(line),
    });
    // A case that expects a rejection reads `done` later than it settles.
    done.catch(() => undefined);
    return {rounds, resumes, closed, events, done};
}

describe('postComputeStream with a pause (lot PN-P3 of release 1.5)', () => {
    it('asks for the pause only when somebody listens to the rounds', async () => {
        const reply = async () => answer(body([`${JSON.stringify(RESULT)}\n`]));
        const plain = vi.fn(reply);
        await run(plain as unknown as typeof fetch).done;
        const listening = vi.fn(reply);
        await pausable(listening).done;
        const urls = [plain, listening].map((mock) => new URL((mock.mock.calls[0] as unknown as [string])[0], 'http://localhost'));
        expect(urls.map((url) => [url.pathname, url.searchParams.get('pausable')])).toEqual([
            [TOOL_COMPUTE_STREAM_PATH, null],
            [TOOL_COMPUTE_STREAM_PATH, 'true'],
        ]);
    });

    it('a checkpoint line reaches the listener and the stream goes on', async () => {
        const open = openAnswer();
        const {rounds, events, done} = pausable(open.fetchMock);
        open.send(progress('search', 1, 3), roundLine(60_000, {plan: 'first'}));
        await vi.waitFor(() => expect(rounds).toHaveLength(1));
        expect([rounds[0].answer_within_ms, rounds[0].result.result]).toEqual([60_000, {plan: 'first'}]);

        open.send({kind: 'waiting'}, progress('search', 2, 3), RESULT);
        expect(await done).toEqual(RESULT.response);
        expect(events.map((event) => event.step)).toEqual([1, 2]);
    });

    it('a stream that ends after a checkpoint is a broken answer, once the checkpoint was handed over', async () => {
        // The plan is kept by who listens: `a stream that ends after a checkpoint keeps the checkpoint`, planner/run.test.ts.
        const open = openAnswer();
        const {rounds, done} = pausable(open.fetchMock);
        open.send(roundLine());
        open.end();
        await expect(done).rejects.toMatchObject({kind: 'protocol', code: 'invalid_response'});
        expect(rounds).toHaveLength(1);
    });

    it.each([
        ['no time to answer', {...roundLine(), answer_within_ms: 0}],
        ['no result', {kind: 'round', answer_within_ms: 60_000}],
        ['a field the contract has not', {...roundLine(), later: true}],
    ])('an invalid round line is a broken answer: %s', async (_name, line) => {
        const open = openAnswer();
        const {rounds, done} = pausable(open.fetchMock);
        // The result after it must not hide the round nobody could answer.
        open.send(line, RESULT);
        await expect(done).rejects.toMatchObject({kind: 'protocol', code: 'invalid_response'});
        expect(rounds).toEqual([]);
    });

    it('what the round listener throws ends the wait', async () => {
        const refusal = new ToolClientError('protocol', 'response_identity_mismatch');
        vi.stubGlobal('fetch', async () => answer(body([`${JSON.stringify(roundLine())}\n${JSON.stringify(RESULT)}\n`])));
        const done = postComputeStream('{}', {
            signal: new AbortController().signal,
            timeoutMs: 5_000,
            onProgress: () => undefined,
            onRound: () => {
                throw refusal;
            },
        });
        await expect(done).rejects.toBe(refusal);
    });

    it('says why the calculation searches no more; `waiting` and an unknown reason are skipped', async () => {
        const open = openAnswer();
        const {closed, done} = pausable(open.fetchMock);
        open.send(roundLine(), {kind: 'waiting'}, {kind: 'closed', correlation_id: 'corr', reason: 'later'}, {kind: 'closed', correlation_id: 'corr', reason: 'yielded'}, RESULT);
        expect(await done).toEqual(RESULT.response);
        expect(closed.map((line) => line.reason)).toEqual(['yielded']);
    });
});

describe('the client timeout of a calculation that pauses', () => {
    const TIMEOUT = 1_000;
    const ANSWER = 60_000;

    it('the client timeout starts again at every round', async () => {
        vi.useFakeTimers();
        const open = openAnswer();
        const {rounds, resumes, done} = pausable(open.fetchMock, TIMEOUT);
        await vi.advanceTimersByTimeAsync(TIMEOUT - 1);

        // The pause: the time to answer, not what was left of the round.
        open.send(roundLine(ANSWER));
        await vi.advanceTimersByTimeAsync(ANSWER);
        expect([rounds.length, open.aborted()]).toEqual([1, false]);

        // The second round, begun by the accepted «continue», and the third, begun by the server's first line.
        resumes[0]();
        await vi.advanceTimersByTimeAsync(TIMEOUT - 1);
        expect(open.aborted()).toBe(false);
        open.send(roundLine(ANSWER));
        await vi.advanceTimersByTimeAsync(ANSWER);
        open.send(progress('search', 1, 3));
        await vi.advanceTimersByTimeAsync(TIMEOUT - 1);
        expect([rounds.length, open.aborted()]).toEqual([2, false]);

        const outcome = expect(done).rejects.toMatchObject({kind: 'timeout', code: 'transport_timeout'});
        await vi.advanceTimersByTimeAsync(1);
        await outcome;
    });

    it('nobody answers and the server says nothing: the pause ends after the time to answer and its margin', async () => {
        vi.useFakeTimers();
        const open = openAnswer();
        const {rounds, done} = pausable(open.fetchMock, TIMEOUT);
        open.send(roundLine(ANSWER));
        await vi.advanceTimersByTimeAsync(ANSWER);
        // A line that only keeps the connection alive gives no more time.
        open.send({kind: 'waiting'});
        await vi.advanceTimersByTimeAsync(ROUND_ANSWER_MARGIN_MS - 1);
        expect([rounds.length, open.aborted()]).toEqual([1, false]);

        const outcome = expect(done).rejects.toMatchObject({kind: 'timeout', code: 'transport_timeout'});
        await vi.advanceTimersByTimeAsync(1);
        await outcome;
    });

    it('a round has its timeout once: neither its progress nor a late «resume» gives it more', async () => {
        vi.useFakeTimers();
        const open = openAnswer();
        const {resumes, done} = pausable(open.fetchMock, TIMEOUT);
        open.send(roundLine(ANSWER));
        await vi.advanceTimersByTimeAsync(0);
        // The next round's first line overtakes the answer's «accepted».
        open.send(progress('search', 1, 3));
        await vi.advanceTimersByTimeAsync(TIMEOUT / 2);
        open.send(progress('search', 2, 3));
        await vi.advanceTimersByTimeAsync(0);
        resumes[0]();
        await vi.advanceTimersByTimeAsync(TIMEOUT / 2 - 1);
        expect(open.aborted()).toBe(false);

        const outcome = expect(done).rejects.toMatchObject({kind: 'timeout', code: 'transport_timeout'});
        await vi.advanceTimersByTimeAsync(1);
        await outcome;
    });
});

/*
 * A search closed by a server that is stopping says so itself; a link that drops is only seen by the client, which marks
 * it apart from an answer it could read and refused.
 */
describe('a dropped link, and the reason of a server that is stopping', () => {
    it('hands over `server_stopping`, read by the generated codec', async () => {
        const open = openAnswer();
        const {closed, done} = pausable(open.fetchMock);
        open.send(roundLine(), {kind: 'closed', correlation_id: 'corr', reason: 'server_stopping'}, RESULT);
        await done;
        expect(closed.map((line) => line.reason)).toEqual(['server_stopping']);
    });

    it.each([
        ['reading the body fails', (open: ReturnType<typeof openAnswer>) => open.drop()],
        ['the body ends without its result line', (open: ReturnType<typeof openAnswer>) => open.end()],
    ])('marks the failure as a lost connection when %s', async (_name, cut) => {
        const open = openAnswer();
        const {rounds, done} = pausable(open.fetchMock);
        const failed = expect(done).rejects.toMatchObject({kind: 'protocol', code: 'invalid_response', connectionLost: true});
        open.send(roundLine());
        await vi.waitFor(() => expect(rounds).toHaveLength(1));
        cut(open);
        await failed;
    });

    it.each([
        ['a line that is not JSON', 'not json\n'],
        ['an invalid round line', `${JSON.stringify({kind: 'round', answer_within_ms: 60_000})}\n`],
    ])('does not mark %s as a lost connection', async (_name, text) => {
        const {done} = pausable((async () => answer(body([text]))) as unknown as ReturnType<typeof openAnswer>['fetchMock']);
        await expect(done).rejects.toMatchObject({kind: 'protocol', code: 'invalid_response', connectionLost: false});
    });
});
