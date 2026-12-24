import {isAxiosError} from 'axios';
import {axiosInstance} from '$lib/api';
import {toolTransportSchemas} from '$lib/api/generated-tools';
import {isRecord} from '$lib/utils/core/guards';
import {
    ToolClientError,
    assertToolAccount,
    getToolAccountState,
    parseToolCodec,
    prepareToolRun,
    runToolSessionTask,
    validateToolCatalog,
    validateToolDiagnostics,
    type CompatibleToolDescriptor,
    type ToolBatchSummary,
    type ToolCode,
    type ToolComputeRequest,
    type ToolComputeResponse,
    type ToolDiagnosticsResponse,
    type ToolInput,
    type ToolItemMetrics,
    type ToolOutput,
    type ToolVersion,
    type ToolWireResult,
    type VerifiedToolCatalog,
} from './contracts';

import {postComputeStream, type ToolClosedLine, type ToolProgress, type ToolRoundLine} from './computeStream';

export {ToolClientError} from './contracts';
export type {ToolProgress} from './computeStream';

export interface ToolReadOptions {
    signal?: AbortSignal;
}

export interface ToolCatalogReadOptions extends ToolReadOptions {
    reload?: boolean;
}

/** Why a calculation that could pause searches no more, as the server says it. */
export type ToolClosedReason = ToolClosedLine['reason'];

/** The answer to a paused calculation: search for another round, or keep the result shown. */
export type ToolRoundAnswer = 'continue' | 'enough';

/** A round of a calculation that waits for an answer (lot PN-P3 of release 1.5): its result, checked and decoded like a final one. */
export interface ToolRound<C extends ToolCode, V extends ToolVersion<C>> {
    readonly executionId: string;
    readonly metrics: ToolItemMetrics;
    readonly result: ToolOutput<C, V>;
    readonly answerWithinMs: number;
    /** Sends the answer. `false`: the calculation is not paused any more, and nothing changed. Any other failure rejects. */
    readonly answer: (answer: ToolRoundAnswer) => Promise<boolean>;
}

export interface ToolRunOptions<C extends ToolCode, V extends ToolVersion<C>> {
    descriptor: CompatibleToolDescriptor<C, V>;
    correlationId: ToolComputeRequest['items'][number]['correlation_id'];
    parameters: ToolInput<C, V>;
    signal?: AbortSignal;
    /**
     * The calculation's progress (lot V1 of project 67): with it, the request goes to the streaming route and each
     * progress message of this item arrives here before the result; the result is the same as without it.
     */
    onProgress?: (event: ToolProgress) => void;
    /**
     * Lets the calculation pause between two rounds, on the streaming route: each paused round arrives here, and
     * `runTool` ends with the last result once the calculation searches no more. An operation that cannot pause never calls it.
     */
    onRound?: (round: ToolRound<C, V>) => void;
    /** The server closed the search, before the result: never called for a search that ended by itself. */
    onClosed?: (reason: ToolClosedReason) => void;
}

type ResultContext<C extends ToolCode, V extends ToolVersion<C>> = {
    readonly tool_code: C;
    readonly contract_version: V;
    readonly accountGeneration: number;
    readonly batch: ToolBatchSummary;
};

export type ToolItemResult<C extends ToolCode, V extends ToolVersion<C>> =
    | (Omit<Extract<ToolWireResult, {status: 'success'}>, 'tool_code' | 'contract_version' | 'result'> & ResultContext<C, V> & {readonly result: ToolOutput<C, V>})
    | (Omit<Extract<ToolWireResult, {status: 'error'}>, 'tool_code' | 'contract_version'> & ResultContext<C, V>);

type ExpectedBatch = Pick<ToolComputeRequest, 'request_id'> & {
    items: readonly Omit<ToolComputeRequest['items'][number], 'parameters'>[];
};

function assertResponseCurrent(accountGeneration: number, signal: AbortSignal): void {
    assertToolAccount(accountGeneration);
    if (signal.aborted) throw new ToolClientError('aborted', 'waiting_stopped');
}

/** The server's 503 for a request that did not arrive in time (`ToolRoute`, `api/v1/tools.py`): only its closed code is read. */
function uploadTimedOut(status: number, data: unknown): boolean {
    const detail = status === 503 && isRecord(data) ? data.detail : null;
    return isRecord(detail) && detail.code === 'request_not_received';
}

export function safeToolTransportError(error: unknown, accountGeneration: number): ToolClientError {
    assertToolAccount(accountGeneration);
    if (error instanceof ToolClientError) return error;
    if (isAxiosError<unknown>(error)) {
        if (error.code === 'ERR_CANCELED') return new ToolClientError('aborted', 'waiting_stopped');
        if (error.code === 'ECONNABORTED' || error.code === 'ETIMEDOUT') {
            return new ToolClientError('timeout', 'transport_timeout');
        }
        const status = error.response?.status;
        if (status === 401) return new ToolClientError('authentication', 'authentication_required', {httpStatus: status});
        if (status === 403) return new ToolClientError('authentication', 'access_denied', {httpStatus: status});
        if (status !== undefined && uploadTimedOut(status, error.response?.data)) return new ToolClientError('timeout', 'upload_timeout', {httpStatus: status});
        if (status !== undefined && Number.isInteger(status) && status >= 100 && status <= 599) {
            return new ToolClientError('http', 'request_rejected', {httpStatus: status});
        }
        return new ToolClientError('network', 'network_failed');
    }
    // Never retain the Axios error, response body, message, headers or request config.
    return new ToolClientError('internal', 'unexpected_transport_error');
}

let catalogGeneration = -1;
let catalogValue: VerifiedToolCatalog | null = null;
let catalogInflight: Promise<VerifiedToolCatalog> | null = null;
let catalogRequestToken: object | null = null;

function alignCatalogGeneration(generation: number): void {
    if (catalogGeneration === generation) return;
    catalogGeneration = generation;
    catalogValue = null;
    catalogInflight = null;
    catalogRequestToken = null;
}

function waitForCaller<T>(promise: Promise<T>, signal?: AbortSignal): Promise<T> {
    if (!signal) return promise;
    if (signal.aborted) return Promise.reject(new ToolClientError('aborted', 'waiting_stopped'));
    return new Promise<T>((resolve, reject) => {
        const stop = () => reject(new ToolClientError('aborted', 'waiting_stopped'));
        signal.addEventListener('abort', stop, {once: true});
        promise.then(
            (value) => {
                signal.removeEventListener('abort', stop);
                resolve(value);
            },
            (error: unknown) => {
                signal.removeEventListener('abort', stop);
                reject(error);
            },
        );
    });
}

export function peekToolCatalog(): VerifiedToolCatalog | null {
    const {generation} = getToolAccountState();
    alignCatalogGeneration(generation);
    if (!catalogValue) return null;
    assertToolAccount(generation);
    return catalogValue;
}

export function invalidateToolCatalogCache(): void {
    const {generation} = getToolAccountState();
    alignCatalogGeneration(generation);
    catalogValue = null;
    catalogInflight = null;
    catalogRequestToken = null;
}

export async function fetchToolCatalog({signal, reload = false}: ToolCatalogReadOptions = {}): Promise<VerifiedToolCatalog> {
    const {generation} = getToolAccountState();
    alignCatalogGeneration(generation);
    if (reload) {
        catalogValue = null;
        catalogInflight = null;
        catalogRequestToken = null;
    } else if (catalogValue) {
        assertToolAccount(generation);
        return catalogValue;
    } else if (catalogInflight) {
        return waitForCaller(catalogInflight, signal);
    }

    const token = {};
    catalogRequestToken = token;
    const request = runToolSessionTask(generation, async (requestSignal) => {
        const response = await axiosInstance.get<unknown>('/api/v1/tools/catalog', {signal: requestSignal});
        assertResponseCurrent(generation, requestSignal);
        return validateToolCatalog(response.data, generation);
    })
        .then((catalog) => {
            if (catalogGeneration === generation && catalogRequestToken === token) {
                catalogValue = catalog;
            }
            return catalog;
        })
        .catch((error: unknown) => {
            throw safeToolTransportError(error, generation);
        })
        .finally(() => {
            if (catalogGeneration === generation && catalogRequestToken === token) {
                catalogInflight = null;
                catalogRequestToken = null;
            }
        });
    catalogInflight = request;
    return waitForCaller(request, signal);
}

export async function fetchToolDiagnostics({signal}: ToolReadOptions = {}): Promise<ToolDiagnosticsResponse> {
    const {generation} = getToolAccountState();
    try {
        return await runToolSessionTask(
            generation,
            async (requestSignal) => {
                const response = await axiosInstance.get<unknown>('/api/v1/tools/diagnostics', {signal: requestSignal});
                assertResponseCurrent(generation, requestSignal);
                return validateToolDiagnostics(response.data, generation);
            },
            signal,
        );
    } catch (error) {
        throw safeToolTransportError(error, generation);
    }
}

function newRequestId(): string {
    try {
        // Unlike randomUUID(), getRandomValues() also works on self-hosted HTTP origins.
        const bytes = globalThis.crypto.getRandomValues(new Uint8Array(16));
        return Array.from(bytes, (byte) => byte.toString(16).padStart(2, '0')).join('');
    } catch {
        throw new ToolClientError('environment', 'request_id_unavailable');
    }
}

function validUnicode(value: string): boolean {
    for (let index = 0; index < value.length; index += 1) {
        const unit = value.charCodeAt(index);
        if (unit >= 0xd800 && unit <= 0xdbff) {
            if (index + 1 >= value.length) return false;
            const next = value.charCodeAt(index + 1);
            if (next < 0xdc00 || next > 0xdfff) return false;
            index += 1;
        } else if (unit >= 0xdc00 && unit <= 0xdfff) {
            return false;
        }
    }
    return true;
}

function clonePlainJson(value: unknown, seen = new Set<object>()): unknown {
    if (value === null || typeof value === 'boolean') return value;
    if (typeof value === 'string') {
        if (!validUnicode(value)) throw new ToolClientError('validation', 'invalid_request');
        return value;
    }
    if (typeof value === 'number') {
        if (!Number.isFinite(value) || (Number.isInteger(value) && !Number.isSafeInteger(value))) {
            throw new ToolClientError('validation', 'invalid_request');
        }
        return value;
    }
    if (typeof value !== 'object' || seen.has(value)) {
        throw new ToolClientError('validation', 'invalid_request');
    }
    seen.add(value);
    try {
        if (Array.isArray(value)) {
            if (Object.getPrototypeOf(value) !== Array.prototype) throw new ToolClientError('validation', 'invalid_request');
            const clone: unknown[] = [];
            for (let index = 0; index < value.length; index += 1) {
                const descriptor = Object.getOwnPropertyDescriptor(value, String(index));
                if (!descriptor || !('value' in descriptor) || !descriptor.enumerable) {
                    throw new ToolClientError('validation', 'invalid_request');
                }
                clone.push(clonePlainJson(descriptor.value, seen));
            }
            return clone;
        }
        const prototype = Object.getPrototypeOf(value);
        if (prototype !== Object.prototype && prototype !== null) throw new ToolClientError('validation', 'invalid_request');
        if (Object.getOwnPropertySymbols(value).length) throw new ToolClientError('validation', 'invalid_request');
        const clone: Record<string, unknown> = Object.create(null);
        for (const [key, descriptor] of Object.entries(Object.getOwnPropertyDescriptors(value))) {
            if (!validUnicode(key) || !('value' in descriptor) || !descriptor.enumerable) {
                throw new ToolClientError('validation', 'invalid_request');
            }
            clone[key] = clonePlainJson(descriptor.value, seen);
        }
        return clone;
    } finally {
        seen.delete(value);
    }
}

function snapshotRequest(request: unknown): {body: string; value: unknown} {
    try {
        const encoded = JSON.stringify(clonePlainJson(request));
        if (typeof encoded === 'string') return {body: encoded, value: JSON.parse(encoded)};
    } catch {
        throw new ToolClientError('validation', 'invalid_request');
    }
    throw new ToolClientError('validation', 'invalid_request');
}

function describesItem(result: ToolWireResult | ToolRoundLine['result'], item: ExpectedBatch['items'][number] | undefined): boolean {
    return item !== undefined && result.correlation_id === item.correlation_id && result.tool_code === item.tool_code && result.contract_version === item.contract_version && result.implementation_version === item.implementation_version && result.schema_fingerprint === item.schema_fingerprint;
}

function validateBatchResponse(raw: unknown, expected: ExpectedBatch): ToolComputeResponse {
    const batch = parseToolCodec(toolTransportSchemas.computeResponse, raw, 'protocol', 'invalid_response');
    if (batch.request_id !== expected.request_id) {
        throw new ToolClientError('protocol', 'response_identity_mismatch');
    }
    if (batch.results.length !== expected.items.length) {
        throw new ToolClientError('protocol', 'response_count_mismatch');
    }
    const executions = new Set<string>();
    for (const [index, result] of batch.results.entries()) {
        if (!describesItem(result, expected.items[index])) {
            throw new ToolClientError('protocol', 'response_identity_mismatch');
        }
        if (result.execution_id !== null) {
            if (executions.has(result.execution_id)) {
                throw new ToolClientError('protocol', 'response_identity_mismatch');
            }
            executions.add(result.execution_id);
        }
        if (result.status === 'error' && result.error.issue_count < result.error.issues.length) {
            throw new ToolClientError('protocol', 'invalid_response');
        }
    }
    const successes = batch.results.filter((result) => result.status === 'success').length;
    if (batch.success_count !== successes || batch.failed_count !== batch.results.length - successes) {
        throw new ToolClientError('protocol', 'response_count_mismatch');
    }
    return batch;
}

/** An answer is a plain request: it is short, or it is lost. */
const ROUND_ANSWER_TIMEOUT_MS = 15_000;

async function answerRound(executionId: string, answer: ToolRoundAnswer, accountGeneration: number, signal: AbortSignal): Promise<boolean> {
    try {
        await axiosInstance.post<unknown>(`/api/v1/tools/rounds/${encodeURIComponent(executionId)}`, {answer}, {signal, timeout: ROUND_ANSWER_TIMEOUT_MS});
    } catch (error) {
        if (isAxiosError<unknown>(error) && error.response?.status === 409) return false;
        throw safeToolTransportError(error, accountGeneration);
    }
    assertResponseCurrent(accountGeneration, signal);
    return true;
}

/** A stopped wait is not a server cancellation acknowledgement. No retries or toasts are performed here. */
export async function runTool<const C extends ToolCode, const V extends ToolVersion<C>>(code: C, version: V, options: ToolRunOptions<NoInfer<C>, NoInfer<V>>): Promise<ToolItemResult<C, V>> {
    const {descriptor, correlationId, parameters, signal, onProgress, onRound, onClosed} = options;
    if (signal?.aborted) throw new ToolClientError('aborted', 'waiting_stopped');
    const context = prepareToolRun(code, version, descriptor);
    const request = {
        request_id: newRequestId(),
        items: [
            {
                correlation_id: correlationId,
                tool_code: code,
                contract_version: version,
                implementation_version: descriptor.implementation_version,
                schema_fingerprint: descriptor.schema_fingerprint,
                parameters,
            },
        ],
    };
    // Snapshot plain JSON once, validate that exact wire value, then reuse its bytes.
    const snapshot = snapshotRequest(request);
    const validatedRequest = parseToolCodec(toolTransportSchemas.computeRequest, snapshot.value, 'validation', 'invalid_request');
    context.validateInput(validatedRequest.items[0]?.parameters);
    // The client waits for the operation the sent parameters name (TURNI 5a), read from the validated snapshot like every
    // other value of the request, never from the caller's object; not the platform's ceiling.
    const sent = validatedRequest.items[0]?.parameters;
    const operation = sent !== null && typeof sent === 'object' && typeof (sent as {operation?: unknown}).operation === 'string' ? (sent as {operation: string}).operation : undefined;
    const clientTimeoutMs = context.clientTimeoutFor(operation);
    const expected: ExpectedBatch = {
        request_id: validatedRequest.request_id,
        items: validatedRequest.items.map((item) => ({
            correlation_id: item.correlation_id,
            tool_code: item.tool_code,
            contract_version: item.contract_version,
            implementation_version: item.implementation_version,
            schema_fingerprint: item.schema_fingerprint,
        })),
    };
    try {
        return await runToolSessionTask(
            context.accountGeneration,
            async (requestSignal) => {
                let raw: unknown;
                if (onProgress || onRound) {
                    raw = await postComputeStream(snapshot.body, {
                        signal: requestSignal,
                        timeoutMs: clientTimeoutMs,
                        onProgress: (event) => {
                            if (event.correlation_id === correlationId && !requestSignal.aborted) onProgress?.(event);
                        },
                        onRound: onRound
                            ? ({result: item, answer_within_ms}, resume) => {
                                  assertResponseCurrent(context.accountGeneration, requestSignal);
                                  if (!describesItem(item, expected.items[0])) throw new ToolClientError('protocol', 'response_identity_mismatch');
                                  onRound({
                                      executionId: item.execution_id,
                                      metrics: item.metrics,
                                      result: context.decodeOutput(item.result),
                                      answerWithinMs: answer_within_ms,
                                      answer: async (answer) => {
                                          const accepted = await answerRound(item.execution_id, answer, context.accountGeneration, requestSignal);
                                          if (accepted && answer === 'continue') resume();
                                          return accepted;
                                      },
                                  });
                              }
                            : undefined,
                        onClosed: (closed) => {
                            if (closed.correlation_id === correlationId && !requestSignal.aborted) onClosed?.(closed.reason);
                        },
                    });
                } else {
                    const response = await axiosInstance.post<unknown>('/api/v1/tools/compute', snapshot.value, {
                        signal: requestSignal,
                        timeout: clientTimeoutMs,
                        headers: {'Content-Type': 'application/json'},
                        // Keep the raw-wire snapshot stable across asynchronous request interceptors.
                        transformRequest: [() => snapshot.body],
                    });
                    raw = response.data;
                }
                assertResponseCurrent(context.accountGeneration, requestSignal);
                const {results, ...batch} = validateBatchResponse(raw, expected);
                const item = results[0];
                if (!item) throw new ToolClientError('protocol', 'response_count_mismatch');
                const identity = {
                    tool_code: code,
                    contract_version: version,
                    accountGeneration: context.accountGeneration,
                    batch,
                };
                if (item.status === 'success') {
                    return {...item, ...identity, result: context.decodeOutput(item.result)};
                }
                return {...item, ...identity};
            },
            signal,
        );
    } catch (error) {
        throw safeToolTransportError(error, context.accountGeneration);
    }
}
