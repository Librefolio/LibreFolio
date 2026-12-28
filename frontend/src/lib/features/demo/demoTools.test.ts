// @vitest-environment jsdom
/**
 * The recorded plan, read by the app: the Tools' own client and result page, over the demo's `fetch`.
 *
 * Whatever draft the visitor writes, «Calculate» answers the one plan recorded for that Tool. So the client must take it as
 * the answer to its own request, and the result page must open with a draft that knows nothing of the plan's assets, cash
 * and brokers. Requests and plans are the engine's (`planner/result/__fixtures__`), each pair of an asked draft and a
 * recorded plan coming from two different scenarios.
 *
 * `echarts` is a recorder, not a renderer: jsdom has no canvas.
 */
import {flushSync, tick} from 'svelte';
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const echartsModule = vi.hoisted(() => {
    const chart = (dom: unknown) => ({setOption: () => {}, getOption: () => ({}), getDom: () => dom, on: () => {}, off: () => {}, dispatchAction: () => {}, resize: () => {}, isDisposed: () => false, dispose: () => {}});
    window.matchMedia = (query: string) => Object.assign(new EventTarget(), {media: query, matches: false, onchange: null, addListener: () => {}, removeListener: () => {}}) as unknown as MediaQueryList;
    return {init: chart, registerMap: () => {}};
});
vi.mock('echarts', () => echartsModule);

import {AxiosHeaders} from 'axios';
import {fireEvent, render, screen, setupI18n, within} from '$test/component';
import {axiosInstance} from '$lib/api';
import {toolTransportSchemas} from '$lib/api/generated-tools';
import {toolContractMap} from '$lib/api/tool-contract-map.generated';
import {getToolAccountState, validateToolCatalog, verifyToolDescriptor} from '$lib/features/tools/contracts';
import ProfileHarness from '$lib/features/tools/pac-allocator/__tests__/ProfileHarness.svelte';
import {PlannerDraft} from '$lib/features/tools/pac-allocator/planner/draft.svelte';
import {PAC_PLANNER_PROFILE, REBALANCER_PLANNER_PROFILE, testId} from '$lib/features/tools/pac-allocator/planner/profile';
import pacAsked from '$lib/features/tools/pac-allocator/planner/result/__fixtures__/pac-weighted-cash.json';
import pacRecorded from '$lib/features/tools/pac-allocator/planner/result/__fixtures__/pac-noroad-100.json';
import rebalancerRecorded from '$lib/features/tools/pac-allocator/planner/result/__fixtures__/rebalancer-browser.json';
import rebalancerAsked from '$lib/features/tools/pac-allocator/planner/result/__fixtures__/rebalancer-t4.json';
import ResultView from '$lib/features/tools/pac-allocator/planner/result/ResultView.svelte';
import {PlannerRun} from '$lib/features/tools/pac-allocator/planner/run.svelte';
import {runTool} from '$lib/features/tools/client';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {createDemoBackend} from './demoBackend';
import type {DemoNotice} from './demoNotice';
import {readQuestion} from './demoQuestion';

const RECORDED_ON = '2027-02-11';
const COMPUTE = '/api/v1/tools/compute';

const TOOLS = [
    {name: 'the PAC Planner', profile: PAC_PLANNER_PROFILE, contract: toolContractMap.pac_allocator['2.1.0'], recorded: pacRecorded, asked: pacAsked},
    {name: 'the Rebalancer', profile: REBALANCER_PLANNER_PROFILE, contract: toolContractMap.portfolio_rebalancer['2.1.0'], recorded: rebalancerRecorded, asked: rebalancerAsked},
];
type Case = (typeof TOOLS)[number];

const IMPLEMENTATION = '1.0.0';
const identity = ({contract}: Case) => ({tool_code: contract.toolCode, contract_version: contract.contractVersion, implementation_version: IMPLEMENTATION, schema_fingerprint: contract.schemaFingerprint});

/** The catalogue the app read, with this Tool alone; the limits are of no interest here, and all alike. */
function descriptorOf(one: Case) {
    const {contract} = one;
    const {policy, items} = toolTransportSchemas.catalog.shape;
    const limits = (shape: object) => Object.fromEntries(Object.keys(shape).map((name) => [name, 1_000_000]));
    const operations = contract.operations.map((operation) => ({...limits(items.element.shape.operations.element.shape), operation, deterministic: true, progress_phases: []}));
    const catalog = validateToolCatalog(
        {
            catalog_version: '2',
            policy: {...limits(policy.shape), max_batch_items: 1, max_batches_per_principal: 1, max_json_depth: 64},
            unavailable: [],
            items: [
                {
                    ...identity(one),
                    category: 'planning',
                    name: 'Tool',
                    description: 'Tool',
                    name_i18n_key: null,
                    description_i18n_key: null,
                    icon_key: 'calculator',
                    documentation: {path: 'user/tools/', version: '1.0.0'},
                    input_schema: {},
                    output_schema: {},
                    ui: {kind: 'custom', component_key: contract.componentKey, version: contract.uiVersion},
                    operations,
                },
            ],
        },
        getToolAccountState().generation,
    );
    return verifyToolDescriptor(catalog, contract.toolCode, contract.contractVersion as never);
}

const METRICS = {queue_wait_ms: 1, startup_ms: 240, input_validation_ms: 2, compute_ms: 51, output_validation_ms: 0, serialization_ms: 1, execution_ms: 850, cleanup_ms: 70, total_ms: 920};

/** The answer as the recorder kept it, with the names the recorder's own request had. */
const recordedAnswer = (one: Case) => ({
    request_id: 'recorder',
    results: [{...identity(one), correlation_id: 'recorder-1', status: 'success', execution_id: 'recorded', metrics: METRICS, result: one.recorded.result}],
    success_count: 1,
    failed_count: 0,
    metrics: {server_processing_ms: 925},
});

function openDemo() {
    const notices: Array<DemoNotice | null> = [];
    const keyOf = (one: Case) => readQuestion({method: 'POST', url: COMPUTE, body: {request_id: 'recorder', items: [{...identity(one), correlation_id: 'recorder-1', parameters: one.recorded.request}]}}, {recordedOn: RECORDED_ON, periods: []}).pieces[0].key;
    const backend = createDemoBackend({
        manifest: {recordedOn: RECORDED_ON, periods: [], answers: Object.fromEntries(TOOLS.map((one, index) => [keyOf(one), `${index}.json`]))},
        visitorToday: '2027-08-01',
        origin: location.origin,
        nativeFetch: async (input) => Response.json(recordedAnswer(TOOLS[Number(/(\d)\.json$/.exec(String(input))?.[1])])),
        filesPath: '/demo/answers/',
        onNotice: (notice) => notices.push(notice),
    });
    vi.stubGlobal('fetch', backend.fetch);
    return {...backend, notices};
}

beforeAll(async () => {
    await setupI18n();
});
beforeEach(() => transitionClientSession(7));
afterEach(() => {
    vi.unstubAllGlobals();
    transitionClientSession(null);
});

/** What the page asks for, from the draft on screen. */
function builtFrom(one: Case, request: unknown, draft: PlannerDraft) {
    return {
        request,
        resolved: one.contract.input.parse(request),
        ids: {routes: new Map(), funding: new Map(), capabilities: new Map(), provenance: new Map()},
        revision: draft.revision,
        fingerprint: draft.fingerprint,
        counts: {assets: 0, operativeBrokers: 0, buyRoutes: 0, fxPairs: 0},
    } as never;
}

describe.each(TOOLS)('$name', (one) => {
    it.each([
        {draft: 'the recorded draft', request: one.recorded.request, notice: undefined},
        {draft: 'another draft', request: one.asked.request, notice: {kind: 'example'}},
    ])('takes the recorded plan as its own answer, from $draft', async ({request, notice}) => {
        const {notices} = openDemo();
        const phases: string[] = [];
        const item = await runTool(one.contract.toolCode, one.contract.contractVersion as never, {descriptor: descriptorOf(one) as never, correlationId: 'page-3', parameters: request as never, onProgress: ({phase}) => phases.push(phase)});
        expect(item).toMatchObject({status: 'success', correlation_id: 'page-3', execution_id: 'recorded'});
        expect(phases).toHaveLength(1);
        expect(notices.at(-1)).toEqual(notice);
    });

    it('takes it from the address without progress too, as the preview asks', async () => {
        const {fetch: backend} = openDemo();
        // What replacing `XMLHttpRequest` does in the browser: the API client goes through `fetch`.
        axiosInstance.defaults.adapter = async (config) => {
            const response = await backend(axiosInstance.getUri(config), {method: config.method?.toUpperCase(), body: config.data});
            return {data: await response.text(), status: response.status, statusText: '', headers: new AxiosHeaders(), config};
        };
        const item = await runTool(one.contract.toolCode, one.contract.contractVersion as never, {descriptor: descriptorOf(one) as never, correlationId: 'preview-9', parameters: one.asked.request as never});
        expect(item).toMatchObject({status: 'success', correlation_id: 'preview-9', execution_id: 'recorded'});
    });

    // It mounts the whole result page: a loaded machine takes longer than the limit of the other tests.
    it('opens its result page on the recorded plan, from another draft', async () => {
        const {notices} = openDemo();
        const errors: unknown[] = [];
        const onError = (event: ErrorEvent) => errors.push(event.error);
        window.addEventListener('error', onError);
        const draft = new PlannerDraft('EUR', '', one.profile);
        const run = new PlannerRun(() => descriptorOf(one) as never, one.profile);
        await run.start(builtFrom(one, one.asked.request, draft), getToolAccountState().generation);
        expect(run.outcome?.kind).toBe('result');

        const handlers = {ongoto: vi.fn(), onedit: vi.fn(), oncalculate: vi.fn(), onretry: vi.fn(), ondiscard: vi.fn()};
        render(ProfileHarness, {props: {profile: one.profile, child: ResultView, childProps: {outcome: run.outcome, draft, apiVersion: one.contract.contractVersion, busy: false, ...handlers}}});
        flushSync();
        const result = screen.getByTestId(testId('result', one.profile));
        expect(result.getAttribute('data-state')).toBe(one.recorded.result.result_state);
        await fireEvent.click(screen.getByTestId(testId('result-toggle-all', one.profile)));
        flushSync();
        await tick();
        // Every order says what it is about, one after the other: the lines the draft knows nothing of are left out.
        const menus = screen.getAllByTestId(testId('plan-orders', one.profile)).flatMap((block) => within(block).queryAllByTestId(/^row-actions-/));
        expect(menus.length).toBeGreaterThan(0);
        for (const menu of menus) {
            // jsdom has no layout: the menu closes on an anchor of no size.
            vi.spyOn(menu, 'getBoundingClientRect').mockReturnValue(new DOMRect(10, 10, 24, 24));
            await fireEvent.click(menu);
            flushSync();
            await fireEvent.click(await screen.findByTestId(testId('plan-order-detail', one.profile)));
            flushSync();
            expect(await screen.findByTestId(testId('order-detail-facts', one.profile))).toBeTruthy();
            await fireEvent.click(screen.getByTestId(testId('order-detail-done', one.profile)));
            flushSync();
            await tick();
        }
        window.removeEventListener('error', onError);
        expect(errors).toEqual([]);
        expect(notices.at(-1)).toEqual({kind: 'example'});
        run.dispose();
    }, 20_000);
});
