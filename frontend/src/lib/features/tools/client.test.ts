/**
 * Regression tests for the Tools generated-codec and compute-request wire contracts.
 *
 * Codegen prerequisite: Vite must be able to resolve `$lib/api/generated-tools`
 * and `$lib/api/tool-contract-map.generated`, so their gitignored artifacts
 * must exist before Vitest collects this file. Runtime exports are mocked below
 * to keep these tests independent of the currently generated tool catalogue.
 */
import {AxiosError, AxiosHeaders, type InternalAxiosRequestConfig} from 'axios';
import {afterAll, afterEach, beforeAll, describe, expect, it, vi} from 'vitest';

// ---------------------------------------------------------------------------
// Hoisted shared fixtures. `vi.mock` factories are hoisted above ordinary
// `const` declarations, so anything a factory below needs to reference must
// itself be declared through `vi.hoisted` (plain `vi.fn()` mocks as well as
// plain data) — see e.g. `frontend/src/lib/stores/app/auth.test.ts`.
// ---------------------------------------------------------------------------
const {axiosGet, axiosPost} = vi.hoisted(() => ({axiosGet: vi.fn(), axiosPost: vi.fn()}));

/** Identity of the permissive compiled tool used by the transport-contract cases. */
const DEMO = vi.hoisted(() => {
    return {
        toolCode: 'demo_tool',
        contractVersion: 'v1',
        implementationVersion: 'impl-1',
        schemaFingerprint: 'fp-demo-v1',
        componentKey: 'DemoToolPanel',
        uiVersion: '1.0.0',
        operation: 'compute',
    } as const;
});

/** A tool with two operations of different limits: the client waits for each one its own (TURNI 5a of project 67). */
const TWO = vi.hoisted(() => {
    return {
        toolCode: 'two_operation_tool',
        contractVersion: 'v1',
        implementationVersion: 'impl-1',
        schemaFingerprint: 'fp-two-v1',
        componentKey: 'TwoOperationToolPanel',
        uiVersion: '1.0.0',
    } as const;
});

/** Identity of a strict compiled tool used to prove pre-flight input validation sees the snapshot. */
const STRICT = vi.hoisted(() => {
    return {
        toolCode: 'strict_snapshot_tool',
        contractVersion: 'v1',
        implementationVersion: 'impl-1',
        schemaFingerprint: 'fp-strict-v1',
        componentKey: 'StrictSnapshotToolPanel',
        uiVersion: '1.0.0',
        operation: 'compute',
    } as const;
});

// client.ts imports only `axiosInstance` from '$lib/api'. The real module
// re-exports from './generated' (gitignored codegen output), so an unmocked
// import would fail resolution in a fresh checkout — replaced wholesale here,
// same as txCommitApi.test.ts / auth.test.ts.
vi.mock('$lib/api', () => ({
    axiosInstance: {get: axiosGet, post: axiosPost},
    apiRequestHeaders: () => ({}),
    observeFetchAnswer: () => null,
}));

// Generated-module runtime mock. The source artifact must still exist so Vite
// can resolve the import during collection.
vi.mock('$lib/api/generated-tools', async () => {
    const {z} = await import('zod');

    const toolOperationSchema = z.object({operation: z.string(), client_timeout_ms: z.number()});
    const toolUiSchema = z.object({
        kind: z.literal('custom'),
        component_key: z.string(),
        version: z.string(),
    });
    const toolDescriptorSchema = z.object({
        tool_code: z.string(),
        contract_version: z.string(),
        implementation_version: z.string(),
        schema_fingerprint: z.string(),
        ui: toolUiSchema,
        operations: z.array(toolOperationSchema),
    });
    const toolUnavailableSchema = z.object({
        tool_code: z.string().nullable(),
        reason: z.string(),
    });
    const toolPolicySchema = z.object({client_timeout_ms: z.number()});
    const catalogSchema = z.object({
        catalog_version: z.literal('2'),
        items: z.array(toolDescriptorSchema),
        unavailable: z.array(toolUnavailableSchema),
        policy: toolPolicySchema,
    });
    const diagnosticsSchema = z.object({
        loaded: z.array(z.object({tool_code: z.string()})),
    });
    const computeItemSchema = z.object({
        correlation_id: z.string(),
        tool_code: z.string(),
        contract_version: z.string(),
        implementation_version: z.string(),
        schema_fingerprint: z.string(),
        parameters: z.unknown(),
    });
    const computeRequestSchema = z.object({
        request_id: z.string(),
        items: z.array(computeItemSchema),
        // Optional-with-default on purpose: this field is what the "parser
        // expanded defaults are never sent" test proves never reaches the wire.
        // client.ts never sets it, so parsing back the raw request would add
        // it — unless the wire body really is the pre-parse snapshot.
        protocol_hint: z.string().default('v1'),
    });
    const metricsSchema = z.object({duration_ms: z.number()}).nullable().optional();
    const wireResultBaseSchema = z.object({
        correlation_id: z.string(),
        tool_code: z.string(),
        contract_version: z.string(),
        implementation_version: z.string(),
        schema_fingerprint: z.string(),
        execution_id: z.string().nullable(),
        metrics: metricsSchema,
    });
    const wireResultSuccessSchema = wireResultBaseSchema.extend({
        status: z.literal('success'),
        result: z.unknown(),
    });
    const wireResultErrorSchema = wireResultBaseSchema.extend({
        status: z.literal('error'),
        error: z.object({
            issue_count: z.number(),
            issues: z.array(z.unknown()),
        }),
    });
    const computeResponseSchema = z.object({
        request_id: z.string(),
        results: z.array(z.discriminatedUnion('status', [wireResultSuccessSchema, wireResultErrorSchema])),
        success_count: z.number(),
        failed_count: z.number(),
        metrics: metricsSchema,
    });

    const progressStep = z.union([z.number().int().gte(1), z.null()]);
    const computeProgressSchema = z.object({kind: z.literal('progress'), correlation_id: z.string(), phase: z.string(), step: progressStep, total: progressStep}).strict();
    const computeRoundSchema = z.object({kind: z.literal('round'), answer_within_ms: z.number().positive(), result: wireResultSuccessSchema.extend({execution_id: z.string()})}).strict();
    const computeClosedSchema = z.object({kind: z.literal('closed'), correlation_id: z.string(), reason: z.enum(['accepted', 'unanswered', 'yielded', 'replaced', 'memory', 'failed', 'server_stopping'])}).strict();

    return {
        toolTransportSchemas: {
            computeProgress: computeProgressSchema,
            computeRound: computeRoundSchema,
            computeClosed: computeClosedSchema,
            catalog: catalogSchema,
            diagnostics: diagnosticsSchema,
            computeRequest: computeRequestSchema,
            computeResponse: computeResponseSchema,
        },
    };
});

// Two compiled contracts: one permissive harness tool for the transport-level
// adversarial cases, and one strict input contract that proves validation sees
// the post-snapshot plain JSON rather than the original object graph.
vi.mock('$lib/api/tool-contract-map.generated', async () => {
    const {z} = await import('zod');
    return {
        toolContractMap: {
            [DEMO.toolCode]: {
                [DEMO.contractVersion]: {
                    toolCode: DEMO.toolCode,
                    contractVersion: DEMO.contractVersion,
                    schemaFingerprint: DEMO.schemaFingerprint,
                    componentKey: DEMO.componentKey,
                    uiVersion: DEMO.uiVersion,
                    input: z.any(),
                    // A `plan` comes out marked: the mark proves an output went through this codec.
                    output: z.preprocess((value) => (value !== null && typeof value === 'object' && 'plan' in value ? {...value, decoded: true} : value), z.any()),
                    operations: [DEMO.operation],
                },
            },
            [TWO.toolCode]: {
                [TWO.contractVersion]: {
                    toolCode: TWO.toolCode,
                    contractVersion: TWO.contractVersion,
                    schemaFingerprint: TWO.schemaFingerprint,
                    componentKey: TWO.componentKey,
                    uiVersion: TWO.uiVersion,
                    input: z.any(),
                    output: z.any(),
                    operations: ['plan', 'preview'],
                },
            },
            [STRICT.toolCode]: {
                [STRICT.contractVersion]: {
                    toolCode: STRICT.toolCode,
                    contractVersion: STRICT.contractVersion,
                    schemaFingerprint: STRICT.schemaFingerprint,
                    componentKey: STRICT.componentKey,
                    uiVersion: STRICT.uiVersion,
                    input: z
                        .object({
                            mode: z.literal('plain'),
                            nested: z.object({value: z.string()}),
                        })
                        .strict(),
                    output: z.any(),
                    operations: [STRICT.operation],
                },
            },
        },
    };
});

import {toolTransportSchemas} from '$lib/api/generated-tools';
import {toolContractMap} from '$lib/api/tool-contract-map.generated';
import {getClientSessionUserId, transitionClientSession} from '$lib/stores/app/clientSession';
import {ToolClientError, fetchToolCatalog, invalidateToolCatalogCache, peekToolCatalog, runTool} from './client';
import {verifyToolDescriptor} from './contracts';

type DemoResult = {status: 'success'; correlation_id: string; result: unknown} | {status: 'error'; correlation_id: string};

const verifyDescriptorForTest = verifyToolDescriptor as unknown as (catalog: unknown, code: string, version: string) => unknown;
type ProgressForTest = {phase: string; step: number | null; total: number | null; correlation_id: string};
type RoundForTest = {executionId: string; metrics: unknown; result: unknown; answerWithinMs: number; answer: (answer: 'continue' | 'enough') => Promise<boolean>};
type RunOptionsForTest = {descriptor: unknown; correlationId: string; parameters: unknown; signal?: AbortSignal; onProgress?: (event: ProgressForTest) => void; onRound?: (round: RoundForTest) => void; onClosed?: (reason: string) => void};
const runToolForTest = runTool as unknown as (code: string, version: string, options: RunOptionsForTest) => Promise<DemoResult>;
const toolContractMapForTest = toolContractMap as unknown as Record<
    string,
    Record<
        string,
        {
            input: {safeParse: (value: unknown) => {success: boolean}};
        }
    >
>;

/** Raw `/api/v1/tools/catalog` payload describing the compatible tools exercised in this file. */
function rawCatalog() {
    return {
        catalog_version: '2' as const,
        items: [
            {
                tool_code: DEMO.toolCode,
                contract_version: DEMO.contractVersion,
                implementation_version: DEMO.implementationVersion,
                schema_fingerprint: DEMO.schemaFingerprint,
                ui: {
                    kind: 'custom' as const,
                    component_key: DEMO.componentKey,
                    version: DEMO.uiVersion,
                },
                operations: [{operation: DEMO.operation, client_timeout_ms: 7_000}],
            },
            {
                tool_code: STRICT.toolCode,
                contract_version: STRICT.contractVersion,
                implementation_version: STRICT.implementationVersion,
                schema_fingerprint: STRICT.schemaFingerprint,
                ui: {
                    kind: 'custom' as const,
                    component_key: STRICT.componentKey,
                    version: STRICT.uiVersion,
                },
                operations: [{operation: STRICT.operation, client_timeout_ms: 7_000}],
            },
            {
                tool_code: TWO.toolCode,
                contract_version: TWO.contractVersion,
                implementation_version: TWO.implementationVersion,
                schema_fingerprint: TWO.schemaFingerprint,
                ui: {
                    kind: 'custom' as const,
                    component_key: TWO.componentKey,
                    version: TWO.uiVersion,
                },
                operations: [
                    {operation: 'plan', client_timeout_ms: 9_000},
                    {operation: 'preview', client_timeout_ms: 3_000},
                ],
            },
        ],
        unavailable: [],
        policy: {client_timeout_ms: 5_000},
    };
}

function deferred<T>(): {promise: Promise<T>; resolve: (value: T) => void; reject: (reason: unknown) => void} {
    let resolve!: (value: T) => void;
    let reject!: (reason: unknown) => void;
    const promise = new Promise<T>((res, rej) => {
        resolve = res;
        reject = rej;
    });
    return {promise, resolve, reject};
}

/**
 * Queues one successful `/api/v1/tools/compute` response that echoes back
 * whatever identity fields were actually posted (the real `request_id` is
 * generated at random inside `runTool`, so it cannot be known up front).
 */
function mockSuccessfulCompute(resultPayload: unknown): void {
    axiosPost.mockImplementationOnce(async (_url: string, data: {request_id: string; items: Array<Record<string, unknown>>}) => {
        const item = data.items[0];
        return {
            data: {
                request_id: data.request_id,
                results: [
                    {
                        correlation_id: item.correlation_id,
                        tool_code: item.tool_code,
                        contract_version: item.contract_version,
                        implementation_version: item.implementation_version,
                        schema_fingerprint: item.schema_fingerprint,
                        execution_id: 'exec-1',
                        status: 'success',
                        result: resultPayload,
                    },
                ],
                success_count: 1,
                failed_count: 0,
            },
        };
    });
}

describe('tools client — generated codec regressions', () => {
    it('adapts a recursive integer schema through the real .safe() chain without breaking recursive type projection', async () => {
        const {adaptGeneratedToolSchemas} = await import('../../../../scripts/tools-codec-ast.mjs');

        const source = [
            'import { z } from "zod";',
            'export const RecursiveIntNode = z.lazy(() => z.object({',
            'count: z.number(),',
            'next: RecursiveIntNode.optional(),',
            '}));',
            'export const ToolCatalogResponse = z.object({items: z.array(z.string())});',
            'export const ToolComputeRequest = z.object({items: z.array(RecursiveIntNode)});',
            'export const ToolComputeResponse = z.object({results: z.array(RecursiveIntNode)});',
            'export const ToolDiagnosticsResponse = z.object({loaded: z.array(z.string())});',
        ].join('\n');
        const prepared = {
            schemas: {
                RecursiveIntNode: {
                    type: 'object',
                    properties: {
                        count: {type: 'integer'},
                        next: {$ref: '#/components/schemas/RecursiveIntNode'},
                    },
                    required: ['count'],
                    additionalProperties: false,
                },
                ToolCatalogResponse: {
                    type: 'object',
                    properties: {items: {type: 'array', items: {type: 'string'}}},
                    required: ['items'],
                    additionalProperties: false,
                },
                ToolComputeRequest: {
                    type: 'object',
                    properties: {items: {type: 'array', items: {$ref: '#/components/schemas/RecursiveIntNode'}}},
                    required: ['items'],
                    additionalProperties: false,
                },
                ToolComputeResponse: {
                    type: 'object',
                    properties: {results: {type: 'array', items: {$ref: '#/components/schemas/RecursiveIntNode'}}},
                    required: ['results'],
                    additionalProperties: false,
                },
                ToolDiagnosticsResponse: {
                    type: 'object',
                    properties: {loaded: {type: 'array', items: {type: 'string'}}},
                    required: ['loaded'],
                    additionalProperties: false,
                },
            },
            manifest: {
                transport: {
                    catalog: {schema: '#/components/schemas/ToolCatalogResponse'},
                    computeRequest: {schema: '#/components/schemas/ToolComputeRequest'},
                    computeResponse: {schema: '#/components/schemas/ToolComputeResponse'},
                    diagnostics: {schema: '#/components/schemas/ToolDiagnosticsResponse'},
                },
            },
            discriminatorOptions: new Map(),
        };
        const recordRuntime = [
            'function toolRecordCodec<Value extends z.ZodType<unknown, z.ZodTypeDef, unknown>>(',
            'record: z.ZodRecord<z.ZodString, Value>,',
            '): z.ZodType<z.output<typeof record>, z.ZodTypeDef, z.input<typeof record>> {',
            'return record as z.ZodType<z.output<typeof record>, z.ZodTypeDef, z.input<typeof record>>;',
            '}',
        ].join('\n');

        expect(source).not.toContain('.safe()');
        const adapted = adaptGeneratedToolSchemas(source, prepared, 'recursive-safe-regression', recordRuntime);

        expect(adapted).toContain('z.number().finite().int().safe()');
        expect(adapted).toContain('export type RecursiveIntNode = { "count": number; "next"?: (RecursiveIntNode | undefined) };');
        expect(adapted).toContain('export type RecursiveIntNodeInput = { "count": number; "next"?: (RecursiveIntNodeInput | undefined) };');
        expect(adapted).toContain('export const RecursiveIntNode: z.ZodType<RecursiveIntNode, z.ZodTypeDef, RecursiveIntNodeInput> =');
    });
});

describe('tools client — account-scoped catalog cache', () => {
    let accountSequence = 0;

    function useFreshAccount(): void {
        accountSequence += 1;
        transitionClientSession(`catalog-cache-user-${accountSequence}`);
        invalidateToolCatalogCache();
        axiosGet.mockReset();
    }

    afterEach(() => {
        transitionClientSession(`catalog-cache-cleanup-${++accountSequence}`);
        invalidateToolCatalogCache();
        axiosGet.mockReset();
    });

    it('reuses one successful catalogue object for the current account generation', async () => {
        useFreshAccount();
        axiosGet.mockResolvedValueOnce({data: rawCatalog()});

        const first = await fetchToolCatalog();
        const second = await fetchToolCatalog();

        expect(axiosGet).toHaveBeenCalledTimes(1);
        expect(second).toBe(first);
        expect(peekToolCatalog()).toBe(first);
    });

    it('deduplicates concurrent callers onto one in-flight request', async () => {
        useFreshAccount();
        const response = deferred<{data: ReturnType<typeof rawCatalog>}>();
        axiosGet.mockImplementationOnce(() => response.promise);

        const first = fetchToolCatalog();
        const second = fetchToolCatalog();
        await vi.waitFor(() => expect(axiosGet).toHaveBeenCalledTimes(1));

        response.resolve({data: rawCatalog()});

        const [firstCatalog, secondCatalog] = await Promise.all([first, second]);
        expect(secondCatalog).toBe(firstCatalog);
        expect(peekToolCatalog()).toBe(firstCatalog);
    });

    it('reload bypasses a successful cache and replaces it with the fresh response', async () => {
        useFreshAccount();
        axiosGet.mockResolvedValueOnce({data: rawCatalog()}).mockResolvedValueOnce({data: rawCatalog()});

        const cached = await fetchToolCatalog();
        const reloaded = await fetchToolCatalog({reload: true});

        expect(axiosGet).toHaveBeenCalledTimes(2);
        expect(reloaded).not.toBe(cached);
        expect(peekToolCatalog()).toBe(reloaded);
    });

    it('drops the successful cache when the authenticated account changes', async () => {
        useFreshAccount();
        axiosGet.mockResolvedValueOnce({data: rawCatalog()});
        const previous = await fetchToolCatalog();
        expect(peekToolCatalog()).toBe(previous);

        transitionClientSession(`catalog-cache-other-${++accountSequence}`);
        expect(peekToolCatalog()).toBeNull();

        axiosGet.mockResolvedValueOnce({data: rawCatalog()});
        const current = await fetchToolCatalog();
        expect(axiosGet).toHaveBeenCalledTimes(2);
        expect(current).not.toBe(previous);
        expect(peekToolCatalog()).toBe(current);
    });

    it('lets one caller stop waiting without aborting the shared catalogue fetch', async () => {
        useFreshAccount();
        const response = deferred<{data: ReturnType<typeof rawCatalog>}>();
        axiosGet.mockImplementationOnce(() => response.promise);
        const caller = new AbortController();

        const stopped = fetchToolCatalog({signal: caller.signal});
        const survivor = fetchToolCatalog();
        await vi.waitFor(() => expect(axiosGet).toHaveBeenCalledTimes(1));
        const sharedSignal = axiosGet.mock.calls[0]?.[1]?.signal as AbortSignal;

        caller.abort();
        await expect(stopped).rejects.toMatchObject({kind: 'aborted', code: 'waiting_stopped'});
        expect(sharedSignal.aborted).toBe(false);

        response.resolve({data: rawCatalog()});
        const catalog = await survivor;
        expect(peekToolCatalog()).toBe(catalog);
        expect(axiosGet).toHaveBeenCalledTimes(1);
    });

    it('does not permanently cache a failed request and allows the next caller to retry', async () => {
        useFreshAccount();
        axiosGet.mockRejectedValueOnce(new Error('fixture failure'));

        await expect(fetchToolCatalog()).rejects.toMatchObject({kind: 'internal', code: 'unexpected_transport_error'});
        expect(peekToolCatalog()).toBeNull();

        axiosGet.mockResolvedValueOnce({data: rawCatalog()});
        const retried = await fetchToolCatalog();
        expect(peekToolCatalog()).toBe(retried);
        expect(axiosGet).toHaveBeenCalledTimes(2);
    });
});

describe('tools client — compute request wire contract', () => {
    // Populated once in beforeAll: a real, branded CompatibleToolDescriptor.
    // Its branding symbol is private to contracts.ts, so it must come from the
    // real fetchToolCatalog()/verifyToolDescriptor() path.
    const previousSession = getClientSessionUserId();
    let demoDescriptor: unknown;
    let strictDescriptor: unknown;
    let twoDescriptor: unknown;

    beforeAll(async () => {
        transitionClientSession('demo-user');
        axiosGet.mockResolvedValueOnce({data: rawCatalog()});
        const catalog = await fetchToolCatalog();
        demoDescriptor = verifyDescriptorForTest(catalog, DEMO.toolCode, DEMO.contractVersion);
        strictDescriptor = verifyDescriptorForTest(catalog, STRICT.toolCode, STRICT.contractVersion);
        twoDescriptor = verifyDescriptorForTest(catalog, TWO.toolCode, TWO.contractVersion);
    });

    afterEach(() => {
        axiosPost.mockReset();
    });

    afterAll(() => {
        transitionClientSession(previousSession);
    });

    /**
     * Runs `runTool` with the shared descriptor and asserts it rejects with a
     * `validation`/`invalid_request` `ToolClientError` *before* axios.post is
     * ever invoked — the defining behaviour of every case below.
     */
    function runDemo(parameters: unknown, correlationId: string): Promise<DemoResult> {
        return runToolForTest(DEMO.toolCode, DEMO.contractVersion, {descriptor: demoDescriptor, correlationId, parameters});
    }

    function runStrict(parameters: unknown, correlationId: string): Promise<DemoResult> {
        return runToolForTest(STRICT.toolCode, STRICT.contractVersion, {descriptor: strictDescriptor, correlationId, parameters});
    }

    /** `/compute` answers `status` with `data`; the error the caller of `runTool` receives. */
    async function errorOfRefusal(status: number, data: unknown): Promise<unknown> {
        const config = {headers: new AxiosHeaders()} as InternalAxiosRequestConfig;
        axiosPost.mockRejectedValueOnce(new AxiosError('refused', AxiosError.ERR_BAD_RESPONSE, config, undefined, {status, statusText: '', headers: {}, config, data}));
        return runDemo({label: 'ok'}, 'corr-refused').catch((caught: unknown) => caught);
    }

    it('a 503 for a request that did not arrive in time is a slow upload, with nothing of the answer in it', async () => {
        const error = await errorOfRefusal(503, {detail: {code: 'request_not_received', retryable: true, note: 'BODY_SENTINEL'}});

        expect(axiosPost, 'barrier: the request went out').toHaveBeenCalledOnce();
        expect(error).toBeInstanceOf(ToolClientError);
        expect(error).toMatchObject({kind: 'timeout', code: 'upload_timeout', httpStatus: 503});
        const kept = JSON.stringify(Object.fromEntries(Object.getOwnPropertyNames(error).map((name) => [name, (error as Record<string, unknown>)[name]])));
        expect(kept).toContain('upload_timeout');
        expect(kept).not.toContain('BODY_SENTINEL');
        expect(kept).not.toContain('request_not_received');
    });

    it.each([
        ['today’s sentence', 503, {detail: 'Tool request deadline exceeded'}],
        ['the code as a sentence', 503, {detail: 'request_not_received'}],
        ['another code', 503, {detail: {code: 'service_unavailable', retryable: true}}],
        ['a code that is not a text', 503, {detail: {code: ['request_not_received']}}],
        ['a detail that is a list', 503, {detail: [{code: 'request_not_received'}]}],
        ['no detail', 503, {code: 'request_not_received'}],
        ['a null detail', 503, {detail: null}],
        ['a page of a proxy', 503, '<html>request_not_received</html>'],
        ['no body', 503, undefined],
        ['the code on another status', 500, {detail: {code: 'request_not_received', retryable: true}}],
    ])('any other refusal stays a rejected request: %s', async (_case, status, data) => {
        expect(await errorOfRefusal(status, data)).toMatchObject({kind: 'http', code: 'request_rejected', httpStatus: status});
    });

    async function expectRejectedBeforeAxios(parameters: unknown, correlationId: string): Promise<void> {
        let error: unknown;
        try {
            await runDemo(parameters, correlationId);
        } catch (caught) {
            error = caught;
        }

        expect(error).toBeInstanceOf(ToolClientError);
        expect(error).toMatchObject({kind: 'validation', code: 'invalid_request'});
        expect(axiosPost).not.toHaveBeenCalled();
    }

    it('baseline: resolves with the decoded result when parameters are ordinary — establishes the harness works before the negative-path tests', async () => {
        mockSuccessfulCompute({echoed: true});

        const result = await runDemo({label: 'ok'}, 'corr-baseline');

        expect(axiosPost).toHaveBeenCalledTimes(1);
        expect(result.status).toBe('success');
        expect(result.correlation_id).toBe('corr-baseline');
        if (result.status === 'success') {
            expect(result.result).toEqual({echoed: true});
        }
    });

    // -------------------------------------------------------------------
    // Rejected before axios: getter, toJSON, Proxy/non-plain object, cycle,
    // lone surrogate, unsafe integer, symbol.
    // -------------------------------------------------------------------

    it('rejects a getter-valued parameter before axios is ever called', async () => {
        const parameters: Record<string, unknown> = {visible: 1};
        const getter = vi.fn(() => 'leaked');
        Object.defineProperty(parameters, 'secret', {get: getter, enumerable: true, configurable: true});

        await expectRejectedBeforeAxios(parameters, 'corr-getter');
        expect(getter).not.toHaveBeenCalled();
    });

    it('rejects a parameter object exposing its own toJSON before axios is ever called', async () => {
        // A plain object with an own `toJSON` would silently substitute this
        // payload if the request were ever handed to the native JSON.stringify
        // path instead of clonePlainJson's manual walk.
        const toJSON = vi.fn(() => ({tampered: true}));
        const parameters = {toJSON};

        await expectRejectedBeforeAxios(parameters, 'corr-tojson');
        expect(toJSON).not.toHaveBeenCalled();
    });

    it('rejects a Proxy that spoofs a plain-object prototype before axios is ever called', async () => {
        // The target is plain; the reflective trap makes the observed object
        // non-plain and must fail closed.
        const proxy = new Proxy({value: 1}, {getPrototypeOf: () => ({})});

        await expectRejectedBeforeAxios(proxy, 'corr-proxy');
    });

    it('rejects a non-plain object instance before axios is ever called', async () => {
        // A built-in class instance (prototype !== Object.prototype), no Proxy
        // involved — the plain "this isn't a JSON-object" rejection.
        await expectRejectedBeforeAxios(new Date(), 'corr-nonplain');
    });

    it('rejects a circular parameter structure before axios is ever called', async () => {
        const cyclic: Record<string, unknown> = {name: 'loop'};
        cyclic.self = cyclic;

        await expectRejectedBeforeAxios(cyclic, 'corr-cycle');
    });

    it.each([
        ['a lone high surrogate', '\uD800'],
        ['a lone low surrogate', '\uDC00'],
    ])('rejects %s before axios is ever called', async (_label, text) => {
        await expectRejectedBeforeAxios({text}, 'corr-surrogate');
    });

    it.each([
        ['an unsafe integer beyond Number.MAX_SAFE_INTEGER', Number.MAX_SAFE_INTEGER + 1],
        ['NaN', NaN],
        ['Infinity', Infinity],
    ])('rejects %s before axios is ever called', async (_label, value) => {
        await expectRejectedBeforeAxios({value}, 'corr-number');
    });

    it('rejects a parameter object carrying an own symbol-keyed property before axios is ever called', async () => {
        // Confirms the current contract really does check for symbol keys
        // (clonePlainJson: `Object.getOwnPropertySymbols(value).length`) before
        // exercising the rejection.
        const parameters: Record<PropertyKey, unknown> = {visible: 1};
        parameters[Symbol('hidden')] = 'nope';

        await expectRejectedBeforeAxios(parameters, 'corr-symbol');
    });

    it('validates the descriptor-snapshotted plain parameters, not the original Proxy, before axios is ever called', async () => {
        const strictInput = toolContractMapForTest[STRICT.toolCode]?.[STRICT.contractVersion]?.input;
        expect(strictInput).toBeDefined();
        if (!strictInput) throw new Error('Strict test contract missing from toolContractMap mock');

        const target = {
            mode: 'plain',
            nested: {value: 'kept-from-get-trap'},
        };
        const snapshottedParameters = {mode: 'plain', nested: 7};
        const parameters = new Proxy(target, {
            get: (current, key, receiver) => Reflect.get(current, key, receiver),
            getOwnPropertyDescriptor(current, key) {
                if (key === 'nested') {
                    return {
                        value: snapshottedParameters.nested,
                        enumerable: true,
                        configurable: true,
                        writable: true,
                    };
                }
                return Reflect.getOwnPropertyDescriptor(current, key);
            },
        });

        expect(strictInput.safeParse(parameters).success).toBe(true);
        expect(strictInput.safeParse(snapshottedParameters).success).toBe(false);

        const safeParseInput = vi.spyOn(strictInput, 'safeParse');
        try {
            let error: unknown;
            try {
                await runStrict(parameters, 'corr-snapshot-contract');
            } catch (caught) {
                error = caught;
            }

            expect(error).toBeInstanceOf(ToolClientError);
            expect(error).toMatchObject({kind: 'validation', code: 'invalid_parameters'});
            expect(safeParseInput).toHaveBeenCalledTimes(1);
            expect(safeParseInput.mock.calls[0]?.[0]).toEqual(snapshottedParameters);
            expect(safeParseInput.mock.calls[0]?.[0]).not.toBe(parameters);
            expect(axiosPost).not.toHaveBeenCalled();
        } finally {
            safeParseInput.mockRestore();
        }
    });

    // -------------------------------------------------------------------
    // Wire-body semantics: one exact JSON body reused for transport and
    // validation; omission/null/raw-text preserved; defaults never sent.
    // -------------------------------------------------------------------

    it('sends exactly one JSON body reused for both axios transport and its own validation, preserving null and raw-text parameter values exactly', async () => {
        const parseRequest = vi.spyOn(toolTransportSchemas.computeRequest, 'safeParse');
        try {
            mockSuccessfulCompute({ok: true});
            const parameters = {
                nullableField: null,
                rawText: 'quote:" backslash:\\ newline:\n unicode:\u03c0 emoji:\ud83d\ude80',
                // 'omittedField' is intentionally never set at all.
            };

            const result = await runDemo(parameters, 'corr-body');

            expect(axiosPost).toHaveBeenCalledTimes(1);
            expect(parseRequest).toHaveBeenCalledTimes(1);
            expect(result.status).toBe('success');
            const [url, data, config] = axiosPost.mock.calls[0];
            expect(url).toBe('/api/v1/tools/compute');
            expect(data).toBe(parseRequest.mock.calls[0][0]);
            expect(typeof config.transformRequest[0]).toBe('function');

            // The literal string real axios would put on the wire — client.ts's
            // transformRequest ignores its own (data, headers) arguments and
            // returns the pre-parse snapshot unconditionally.
            const wireBody: string = config.transformRequest[0]();
            expect(typeof wireBody).toBe('string');
            const parsedWire = JSON.parse(wireBody);

            // Transport and validation share one snapshot, while the transform
            // reuses the bytes encoded before any asynchronous interceptor.
            expect(wireBody).toBe(JSON.stringify(data));
            expect(parsedWire).toEqual(data);

            const sentParameters = parsedWire.items[0].parameters;
            expect(sentParameters).toEqual(parameters);
            expect(sentParameters.nullableField).toBeNull();
            expect(sentParameters.rawText).toBe(parameters.rawText);
            expect(Object.hasOwn(sentParameters, 'omittedField')).toBe(false);
        } finally {
            parseRequest.mockRestore();
        }
    });

    it('never lets a schema-expanded default leak onto the wire, even for a field the mocked schema would fill in', async () => {
        // First prove the schema really does expand a default for the omitted
        // `protocol_hint` field — otherwise this test would pass for the wrong
        // reason (there being no default to leak in the first place).
        const directlyParsed = toolTransportSchemas.computeRequest.parse({
            request_id: 'probe-request',
            items: [
                {
                    correlation_id: 'probe-item',
                    tool_code: DEMO.toolCode,
                    contract_version: DEMO.contractVersion,
                    implementation_version: DEMO.implementationVersion,
                    schema_fingerprint: DEMO.schemaFingerprint,
                    parameters: {},
                },
            ],
        });
        expect(Reflect.get(directlyParsed, 'protocol_hint')).toBe('v1');

        mockSuccessfulCompute({ok: true});
        await runDemo({}, 'corr-default');

        const [, data, config] = axiosPost.mock.calls[0];
        const wireBody: string = config.transformRequest[0]();
        const parsedWire = JSON.parse(wireBody);
        expect(Object.hasOwn(data, 'protocol_hint')).toBe(false);
        expect(Object.hasOwn(parsedWire, 'protocol_hint')).toBe(false);
    });

    // -------------------------------------------------------------------
    // Progress (lot V1 of project 67): with onProgress the same request goes
    // to the streaming route, read line by line with fetch.
    // -------------------------------------------------------------------

    const encoder = new TextEncoder();

    function progressLine(correlationId: string, phase: string, step: number | null = null, total: number | null = null): string {
        return `${JSON.stringify({kind: 'progress', correlation_id: correlationId, phase, step, total})}\n`;
    }

    function resultLine(request: {request_id: string; items: Array<Record<string, unknown>>}, result: unknown): string {
        const item = request.items[0];
        const response = {
            request_id: request.request_id,
            results: [
                {
                    correlation_id: item.correlation_id,
                    tool_code: item.tool_code,
                    contract_version: item.contract_version,
                    implementation_version: item.implementation_version,
                    schema_fingerprint: item.schema_fingerprint,
                    execution_id: 'exec-stream',
                    status: 'success',
                    result,
                },
            ],
            success_count: 1,
            failed_count: 0,
        };
        return `${JSON.stringify({kind: 'result', response})}\n`;
    }

    it('runTool with onProgress reads progress lines then the result', async () => {
        const fetchMock = vi.fn(async (_url: string, init: RequestInit) => {
            const request = JSON.parse(String(init.body));
            const correlationId = request.items[0].correlation_id;
            const chunks = [progressLine(correlationId, 'validate'), progressLine('another-item', 'search', 1, 2) + progressLine(correlationId, 'search', 1, 2), resultLine(request, {streamed: true})];
            return new Response(
                new ReadableStream({
                    start(controller) {
                        for (const chunk of chunks) controller.enqueue(encoder.encode(chunk));
                        controller.close();
                    },
                }),
                {status: 200, headers: {'Content-Type': 'application/x-ndjson'}},
            );
        });
        vi.stubGlobal('fetch', fetchMock);
        const events: ProgressForTest[] = [];
        try {
            const result = await runToolForTest(DEMO.toolCode, DEMO.contractVersion, {descriptor: demoDescriptor, correlationId: 'corr-stream', parameters: {label: 'ok'}, onProgress: (event) => events.push(event)});

            expect(axiosPost).not.toHaveBeenCalled();
            expect(fetchMock).toHaveBeenCalledTimes(1);
            expect(fetchMock.mock.calls[0][0]).toBe('/api/v1/tools/compute/stream');
            expect(events.map((event) => [event.phase, event.step, event.total])).toEqual([
                ['validate', null, null],
                ['search', 1, 2],
            ]);
            expect(result.status).toBe('success');
            expect(result.correlation_id).toBe('corr-stream');
            if (result.status === 'success') expect(result.result).toEqual({streamed: true});
        } finally {
            vi.unstubAllGlobals();
        }
    });

    it('runTool with onProgress aborts the stream on Stop', async () => {
        const stop = new AbortController();
        let cancelled = false;
        let fetchSignal: AbortSignal | undefined;
        const fetchMock = vi.fn(async (_url: string, init: RequestInit) => {
            fetchSignal = init.signal ?? undefined;
            const correlationId = JSON.parse(String(init.body)).items[0].correlation_id;
            return new Response(
                new ReadableStream({
                    start(controller) {
                        controller.enqueue(encoder.encode(progressLine(correlationId, 'validate')));
                    },
                    cancel() {
                        cancelled = true;
                    },
                }),
                {status: 200, headers: {'Content-Type': 'application/x-ndjson'}},
            );
        });
        vi.stubGlobal('fetch', fetchMock);
        try {
            const run = runToolForTest(DEMO.toolCode, DEMO.contractVersion, {descriptor: demoDescriptor, correlationId: 'corr-stop', parameters: {}, signal: stop.signal, onProgress: () => stop.abort()});

            await expect(run).rejects.toMatchObject({kind: 'aborted', code: 'waiting_stopped'});
            expect(fetchSignal?.aborted).toBe(true);
            await vi.waitFor(() => expect(cancelled).toBe(true));
        } finally {
            vi.unstubAllGlobals();
        }
    });

    it('the client waits for each operation its own limit, never the platform ceiling (TURNI 5a)', async () => {
        // The platform's ceiling (5 s here, 136 s in a real catalog) holds the longest operation of any Tool; a call waits
        // for its own operation's limit, as the catalog declares it.
        const timeouts: unknown[] = [];
        for (const operation of ['plan', 'preview']) {
            mockSuccessfulCompute({operation});
            await runToolForTest(TWO.toolCode, TWO.contractVersion, {descriptor: twoDescriptor, correlationId: `corr-${operation}`, parameters: {operation}});
            timeouts.push((axiosPost.mock.calls.at(-1)?.[2] as {timeout?: number}).timeout);
        }
        expect(timeouts).toEqual([9_000, 3_000]);

        // Parameters that name no operation wait for the longest of the tool's operations.
        mockSuccessfulCompute({plain: true});
        await runDemo({}, 'corr-no-operation');
        expect((axiosPost.mock.calls.at(-1)?.[2] as {timeout?: number}).timeout).toBe(7_000);
    });

    it('the operation is read from the sent snapshot: a getter is refused before axios, never read (TURNI 5a)', async () => {
        let reads = 0;
        const hostile = {
            get operation() {
                reads += 1;
                return reads === 1 ? 'preview' : 'plan';
            },
        };
        let error: unknown;
        try {
            await runToolForTest(TWO.toolCode, TWO.contractVersion, {descriptor: twoDescriptor, correlationId: 'corr-hostile', parameters: hostile});
        } catch (caught) {
            error = caught;
        }
        expect(error).toMatchObject({kind: 'validation', code: 'invalid_request'});
        expect(reads).toBe(0);
        expect(axiosPost).not.toHaveBeenCalled();
    });

    it('an operation the descriptor lacks is refused before axios (TURNI 5a)', async () => {
        let error: unknown;
        try {
            await runToolForTest(TWO.toolCode, TWO.contractVersion, {descriptor: twoDescriptor, correlationId: 'corr-unknown', parameters: {operation: 'unknown'}});
        } catch (caught) {
            error = caught;
        }
        expect(error).toMatchObject({kind: 'compatibility', code: 'operation_mismatch'});
        expect(axiosPost).not.toHaveBeenCalled();
    });

    it('runTool without onProgress still posts to compute', async () => {
        const fetchMock = vi.fn();
        vi.stubGlobal('fetch', fetchMock);
        try {
            mockSuccessfulCompute({plain: true});
            const result = await runDemo({}, 'corr-plain');

            expect(fetchMock).not.toHaveBeenCalled();
            expect(axiosPost).toHaveBeenCalledTimes(1);
            expect(axiosPost.mock.calls[0][0]).toBe('/api/v1/tools/compute');
            expect(result.status).toBe('success');
        } finally {
            vi.unstubAllGlobals();
        }
    });

    // -------------------------------------------------------------------
    // The pause (lot PN-P3 of release 1.5): with onRound a paused round comes
    // decoded and carries the way to answer it, a plain request through Axios.
    // -------------------------------------------------------------------

    type WireRequest = {request_id: string; items: Array<Record<string, unknown>>};

    /** The stream of one calculation, its lines sent by the test. */
    function pausedCalculation(correlationId: string) {
        let controller!: ReadableStreamDefaultController<Uint8Array>;
        let request!: WireRequest;
        const stream = new ReadableStream<Uint8Array>({start: (given) => void (controller = given)});
        const fetchMock = vi.fn(async (_url: string, init: RequestInit) => {
            request = JSON.parse(String(init.body)) as WireRequest;
            return new Response(stream, {status: 200, headers: {'Content-Type': 'application/x-ndjson'}});
        });
        vi.stubGlobal('fetch', fetchMock);
        const rounds: RoundForTest[] = [];
        const reasons: string[] = [];
        const done = runToolForTest(DEMO.toolCode, DEMO.contractVersion, {
            descriptor: demoDescriptor,
            correlationId,
            parameters: {},
            onRound: (round) => rounds.push(round),
            onClosed: (reason) => reasons.push(reason),
        });
        // A case that expects a rejection reads `done` later than it settles.
        done.catch(() => undefined);
        const send = (line: string) => controller.enqueue(encoder.encode(line));
        return {
            fetchMock,
            rounds,
            reasons,
            done,
            /** The round line of the item asked, or of another one (`identity`). */
            async round(plan: unknown, identity: Record<string, unknown> = {}): Promise<void> {
                await vi.waitFor(() => expect(request).toBeDefined());
                const {parameters: _parameters, ...item} = request.items[0];
                send(`${JSON.stringify({kind: 'round', answer_within_ms: 90_000, result: {...item, execution_id: 'exec/1', metrics: null, status: 'success', result: plan, ...identity}})}\n`);
            },
            closed: (reason: string, of = correlationId) => send(`${JSON.stringify({kind: 'closed', correlation_id: of, reason})}\n`),
            result: (plan: unknown) => send(resultLine(request, plan)),
            /** The body ends with no result line: the connection was cut. */
            end: () => controller.close(),
        };
    }

    function refusal(status: number): AxiosError {
        const config = {headers: new AxiosHeaders()} as InternalAxiosRequestConfig;
        return new AxiosError('refused', AxiosError.ERR_BAD_REQUEST, config, undefined, {status, statusText: '', headers: {}, config, data: {detail: 'the body of a refusal is never kept'}});
    }

    describe('runTool with a pause', () => {
        afterEach(() => {
            vi.unstubAllGlobals();
        });

        it('a round comes checked and decoded, then the calculation ends with its result', async () => {
            const calculation = pausedCalculation('corr-round');
            await calculation.round({plan: 'first'});
            await vi.waitFor(() => expect(calculation.rounds).toHaveLength(1));
            expect(calculation.rounds[0]).toMatchObject({executionId: 'exec/1', answerWithinMs: 90_000, result: {plan: 'first', decoded: true}});
            expect(new URL(String(calculation.fetchMock.mock.calls[0][0]), 'http://localhost').searchParams.get('pausable')).toBe('true');

            calculation.result({plan: 'last'});
            const result = await calculation.done;
            expect(result).toMatchObject({status: 'success', result: {plan: 'last', decoded: true}});
        });

        it.each(['continue', 'enough'] as const)('«%s» is posted to the round’s execution', async (answer) => {
            const calculation = pausedCalculation(`corr-${answer}`);
            await calculation.round({plan: 1});
            await vi.waitFor(() => expect(calculation.rounds).toHaveLength(1));
            axiosPost.mockResolvedValueOnce({data: {}});

            expect(await calculation.rounds[0].answer(answer)).toBe(true);
            expect(axiosPost).toHaveBeenCalledTimes(1);
            expect(axiosPost.mock.calls[0].slice(0, 2)).toEqual(['/api/v1/tools/rounds/exec%2F1', {answer}]);
        });

        it('a calculation not paused any more (409) says so, and goes on', async () => {
            const calculation = pausedCalculation('corr-late');
            await calculation.round({plan: 1});
            await vi.waitFor(() => expect(calculation.rounds).toHaveLength(1));
            axiosPost.mockRejectedValueOnce(refusal(409));

            expect(await calculation.rounds[0].answer('continue')).toBe(false);
            calculation.result({plan: 1});
            await expect(calculation.done).resolves.toMatchObject({status: 'success'});
        });

        it('an accepted «continue» gives the round the operation’s own timeout again; one refused does not', async () => {
            const CLIENT_TIMEOUT_MS = 7_000; // the descriptor's, `rawCatalog`
            for (const [name, accepted] of [
                ['accepted', true],
                ['refused', false],
            ] as const) {
                vi.useFakeTimers();
                try {
                    const calculation = pausedCalculation(`corr-timeout-${name}`);
                    await calculation.round({plan: 1});
                    await vi.advanceTimersByTimeAsync(0);
                    expect(calculation.rounds).toHaveLength(1);
                    if (accepted) axiosPost.mockResolvedValueOnce({data: {}});
                    else axiosPost.mockRejectedValueOnce(refusal(409));
                    await calculation.rounds[0].answer('continue');

                    const settled = vi.fn();
                    void calculation.done.then(settled, settled);
                    await vi.advanceTimersByTimeAsync(CLIENT_TIMEOUT_MS - 1);
                    expect(settled, name).not.toHaveBeenCalled();
                    const signal = (calculation.fetchMock.mock.calls[0][1] as RequestInit).signal as AbortSignal;
                    await vi.advanceTimersByTimeAsync(1);
                    expect(signal.aborted, name).toBe(accepted);
                } finally {
                    vi.useRealTimers();
                }
            }
        });

        it('any other failure of the answer rejects, with nothing of the refusal in it', async () => {
            const calculation = pausedCalculation('corr-broken');
            await calculation.round({plan: 1});
            await vi.waitFor(() => expect(calculation.rounds).toHaveLength(1));
            axiosPost.mockRejectedValueOnce(refusal(500));

            const error = await calculation.rounds[0].answer('continue').catch((caught: unknown) => caught);
            expect(error).toBeInstanceOf(ToolClientError);
            expect(error).toMatchObject({kind: 'http', code: 'request_rejected', httpStatus: 500});
            expect(JSON.stringify(error)).not.toContain('refusal');
        });

        it.each([
            ['another item', {correlation_id: 'corr-other'}],
            ['another contract version', {contract_version: 'v2'}],
            ['another schema', {schema_fingerprint: 'fp-other'}],
        ])('a round of %s is refused and never shown', async (_name, identity) => {
            const calculation = pausedCalculation('corr-identity');
            await calculation.round({plan: 1}, identity);
            await expect(calculation.done).rejects.toMatchObject({kind: 'protocol', code: 'response_identity_mismatch'});
            expect(calculation.rounds).toEqual([]);
        });

        it('a connection cut after a round is still marked when `runTool` hands the error over', async () => {
            const calculation = pausedCalculation('corr-cut');
            await calculation.round({plan: 1});
            await vi.waitFor(() => expect(calculation.rounds).toHaveLength(1));
            calculation.end();
            await expect(calculation.done).rejects.toMatchObject({kind: 'protocol', code: 'invalid_response', connectionLost: true});
        });

        it('forwards why this item’s calculation closed, not another’s', async () => {
            const calculation = pausedCalculation('corr-closed');
            await calculation.round({plan: 1});
            calculation.closed('failed', 'corr-other');
            calculation.closed('unanswered');
            calculation.result({plan: 1});
            await calculation.done;
            expect(calculation.reasons).toEqual(['unanswered']);
        });
    });
});
