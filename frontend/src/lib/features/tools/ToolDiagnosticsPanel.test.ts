// @vitest-environment jsdom
/**
 * The Tool diagnostics snapshot of Settings › About (`ToolDiagnosticsPanel.svelte`, administrators only).
 *
 * The panel is props in, DOM and one callback out: its parent (`ToolAboutPanel`) asks the server and passes the answer.
 * So the snapshot is built here, set apart field by field, and each state is mounted directly: loading, error, idle,
 * ready and degraded. The round trip of «Refresh» (a new request, the new answer shown) is the parent's and is tested in
 * `ToolAboutPanel.test.ts`; here the button only has to call back.
 *
 * Figures are compared with the formatter the panel uses (`Intl.NumberFormat` of the interface locale) and units with
 * the catalogue at their key; no translated sentence is read.
 */
import {get} from 'svelte/store';
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, setupI18n, within} from '$test/component';
import {t} from '$lib/i18n';
import {uiLocale} from '$lib/stores/app/uiLocale';
import {ToolClientError, type ToolDiagnosticsResponse} from './contracts';
import ToolDiagnosticsPanel from './ToolDiagnosticsPanel.svelte';

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => {
    cleanup();
});

type Json = Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any

function descriptor(toolCode: string, documentationPath: string): Json {
    return {
        tool_code: toolCode,
        contract_version: '7.4.1',
        implementation_version: 'impl-1',
        schema_fingerprint: 'f'.repeat(64),
        category: 'analysis',
        description: `${toolCode} description`,
        description_i18n_key: null,
        documentation: {path: documentationPath, version: '7.4.1'},
        icon_key: 'calculator',
        input_schema: {},
        name: `${toolCode} name`,
        name_i18n_key: null,
        operations: [{operation: 'analyze', deterministic: true, engine_timeout_ms: 4000, memory_limit_bytes: 268435456}],
        output_schema: {},
        ui: {kind: 'custom', component_key: toolCode, version: '2.0.0'},
    };
}

/** Every policy value distinct and above 999, so grouping shows and no row can borrow another's figure. */
const POLICY = {
    workers: 1004,
    max_batch_items: 1008,
    max_pending_items: 1016,
    max_pending_per_principal: 1032,
    max_batches_per_principal: 1064,
    max_json_depth: 1128,
    max_request_bytes: 1048576,
    max_parameter_bytes: 262144,
    max_result_bytes: 524288,
    max_response_bytes: 2097152,
    envelope_reserve_bytes: 65536,
    memory_limit_bytes: 1073741824,
    queue_timeout_ms: 15000,
    engine_timeout_ms: 80000,
    job_timeout_ms: 120000,
    soft_timeout_ms: 90000,
    output_reserve_ms: 5000,
    cleanup_timeout_ms: 3000,
    ingress_timeout_ms: 10000,
    response_reserve_ms: 2500,
    request_timeout_ms: 180000,
    client_timeout_ms: 200000,
} as const;

const UNITS: Record<keyof typeof POLICY, 'count' | 'bytes' | 'ms'> = {
    workers: 'count',
    max_batch_items: 'count',
    max_pending_items: 'count',
    max_pending_per_principal: 'count',
    max_batches_per_principal: 'count',
    max_json_depth: 'count',
    max_request_bytes: 'bytes',
    max_parameter_bytes: 'bytes',
    max_result_bytes: 'bytes',
    max_response_bytes: 'bytes',
    envelope_reserve_bytes: 'bytes',
    memory_limit_bytes: 'bytes',
    queue_timeout_ms: 'ms',
    engine_timeout_ms: 'ms',
    job_timeout_ms: 'ms',
    soft_timeout_ms: 'ms',
    output_reserve_ms: 'ms',
    cleanup_timeout_ms: 'ms',
    ingress_timeout_ms: 'ms',
    response_reserve_ms: 'ms',
    request_timeout_ms: 'ms',
    client_timeout_ms: 'ms',
};

/** A healthy snapshot: pool available, no degraded lane, no failure, one Tool loaded. Counters all distinct. */
function snapshot(overrides: Json = {}): ToolDiagnosticsResponse {
    const base: Json = {
        scope: 'api_process',
        runtime_id: 'runtime-a1',
        policy: {...POLICY},
        loaded: [descriptor('pac_allocator', 'tools/pac-allocator')],
        failures: [],
        pool: {available: true, active: 1201, queued: 1302, pending: 1403, degraded_lanes: 0, completed: 1605, failed: 1706},
    };
    return {...base, ...overrides, pool: {...base.pool, ...(overrides.pool ?? {})}} as unknown as ToolDiagnosticsResponse;
}

interface Props {
    snapshot?: ToolDiagnosticsResponse | null;
    loading?: boolean;
    error?: ToolClientError | null;
}

function mount(props: Props = {}) {
    const onRefresh = vi.fn();
    const view = render(ToolDiagnosticsPanel, {snapshot: null, loading: false, error: null, onRefresh, ...props});
    return {onRefresh, view};
}

const panel = () => screen.getByTestId('tool-diagnostics-panel');
const number = (value: number) => new Intl.NumberFormat(uiLocale()).format(value);

describe('the diagnostics panel states', () => {
    // Pins `{#if loading}` first in the chain: a snapshot passed while loading is not shown.
    it('loading: a status, busy, and no snapshot even when one is given', () => {
        mount({loading: true, snapshot: snapshot()});
        expect(panel()).toHaveAttribute('data-state', 'loading');
        expect(panel()).toHaveAttribute('data-busy', 'true');
        expect(screen.getByTestId('tool-diagnostics-loading')).toBeInTheDocument();
        expect(screen.queryByTestId('tool-diagnostics-scope')).toBeNull();
    });

    // Pins `{:else if error && errorCopy}` (ahead of a snapshot) and the retry calling back.
    it('error: the code published, a retry that asks again, no snapshot', async () => {
        const {onRefresh} = mount({error: new ToolClientError('network', 'network_failed'), snapshot: snapshot()});
        expect(panel()).toHaveAttribute('data-state', 'error');
        expect(panel()).toHaveAttribute('data-busy', 'false');
        expect(screen.getByTestId('tool-diagnostics-error')).toHaveAttribute('data-error-code', 'network_failed');
        expect(screen.queryByTestId('tool-diagnostics-scope')).toBeNull();
        await fireEvent.click(screen.getByTestId('tool-diagnostics-retry'));
        expect(onRefresh).toHaveBeenCalledTimes(1);
    });

    // Pins the final `{:else}`: nothing loaded, nothing failed.
    it('idle: no snapshot and no error', () => {
        mount();
        expect(panel()).toHaveAttribute('data-state', 'idle');
        expect(screen.getByTestId('tool-diagnostics-idle')).toBeInTheDocument();
        expect(screen.queryByTestId('tool-diagnostics-pool')).toBeNull();
    });

    // Pins the refresh button: it calls back; a new snapshot passed in replaces the old one.
    it('refresh asks the parent, and the next snapshot replaces the shown one', async () => {
        const {onRefresh, view} = mount({snapshot: snapshot()});
        expect(screen.getByTestId('tool-diagnostics-runtime')).toHaveTextContent('runtime-a1');
        await fireEvent.click(screen.getByTestId('tool-diagnostics-refresh'));
        expect(onRefresh).toHaveBeenCalledTimes(1);
        await view.rerender({snapshot: snapshot({runtime_id: 'runtime-b2'})});
        expect(screen.getByTestId('tool-diagnostics-runtime')).toHaveTextContent('runtime-b2');
        expect(screen.getByTestId('tool-diagnostics-runtime')).not.toHaveTextContent('runtime-a1');
    });
});

describe('a ready snapshot', () => {
    // Pins `degraded` false (no warning), every pool counter on its own field, availability, the loaded list with its
    // documentation link and the empty-failures line.
    it('shows the process, the pool counters, the loaded Tools and no failure', () => {
        mount({snapshot: snapshot()});
        expect(panel()).toHaveAttribute('data-state', 'ready');
        expect(screen.queryByTestId('tool-diagnostics-degraded')).toBeNull();
        expect(screen.getByTestId('tool-diagnostics-scope')).toHaveTextContent('api_process');
        expect(screen.getByTestId('tool-diagnostics-runtime')).toHaveTextContent('runtime-a1');

        for (const [field, value] of [
            ['active', 1201],
            ['queued', 1302],
            ['pending', 1403],
            ['degraded_lanes', 0],
            ['completed', 1605],
            ['failed', 1706],
        ] as const) {
            expect(screen.getByTestId(`tool-pool-${field}`).textContent?.trim(), field).toBe(number(value));
        }
        expect(screen.getByTestId('tool-pool-available').textContent?.trim()).toBe(get(t)('tools.status.available'));

        const entries = screen.getAllByTestId('tool-diagnostics-loaded-entry');
        expect(entries).toHaveLength(1);
        expect(entries[0]).toHaveTextContent('pac_allocator');
        expect(within(entries[0]).getByTestId('tool-diagnostics-docs-pac_allocator')).toBeInTheDocument();
        expect(screen.queryByTestId('tool-diagnostics-loaded-empty')).toBeNull();
        expect(screen.getByTestId('tool-diagnostics-failures-empty')).toBeInTheDocument();
        expect(screen.queryAllByTestId('tool-diagnostic-failure')).toHaveLength(0);
    });

    // Pins `policyValue`: a count is the bare number, bytes carry the unit at `common.bytes`, durations go through
    // `tools.metrics.milliseconds`. The rows are in the DOM with the `<details>` closed.
    it('shows every platform limit in its unit', () => {
        mount({snapshot: snapshot()});
        const translate = get(t);
        for (const [field, value] of Object.entries(POLICY) as [keyof typeof POLICY, number][]) {
            const unit = UNITS[field];
            const expected = unit === 'bytes' ? `${number(value)} ${translate('common.bytes')}` : unit === 'ms' ? translate('tools.metrics.milliseconds', {values: {value: number(value)}}) : number(value);
            expect(screen.getByTestId(`tool-policy-${field}`).textContent?.trim(), field).toBe(expected);
        }
        expect(screen.getByTestId('tool-diagnostics-policy')).not.toHaveAttribute('open');
    });

    // CF-7a: each loaded Tool lists its operations, closed by default: the name, whether it is deterministic, its engine
    // time and its memory, in the platform rows' own units so the two compare at a glance.
    it('lists each operation of a loaded Tool with its determinism and its limits, in the platform units', () => {
        const tool = descriptor('pac_allocator', 'tools/pac-allocator');
        tool.operations = [
            {operation: 'plan', deterministic: false, engine_timeout_ms: 40000, memory_limit_bytes: 536870912},
            {operation: 'preview', deterministic: true, engine_timeout_ms: 8000, memory_limit_bytes: 268435456},
        ];
        mount({snapshot: snapshot({loaded: [tool]})});
        const translate = get(t);
        const block = screen.getByTestId('tool-diagnostics-operations-pac_allocator');
        expect(block).not.toHaveAttribute('open');
        expect(within(block).getByTestId('tool-diagnostics-operations-toggle-pac_allocator').textContent?.trim()).toBe(translate('tools.diagnostics.operations.title', {values: {count: number(2)}}));
        for (const operation of tool.operations) {
            const row = within(block).getByTestId(`tool-operation-pac_allocator-${operation.operation}`);
            expect(row).toHaveAttribute('data-deterministic', String(operation.deterministic));
            expect(within(row).getByTestId('tool-operation-deterministic').textContent?.trim()).toBe(translate(operation.deterministic ? 'tools.diagnostics.operations.yes' : 'tools.diagnostics.operations.no'));
            expect(within(row).getByTestId('tool-operation-engine_timeout_ms').textContent?.trim()).toBe(translate('tools.metrics.milliseconds', {values: {value: number(operation.engine_timeout_ms)}}));
            expect(within(row).getByTestId('tool-operation-memory_limit_bytes').textContent?.trim()).toBe(`${number(operation.memory_limit_bytes)} ${translate('common.bytes')}`);
        }
    });

    // Pins the documentation `{#if}` false: a path the guide cannot serve gives no link (the entry stays).
    it('a loaded Tool with an unusable documentation path has no link', () => {
        mount({snapshot: snapshot({loaded: [descriptor('pac_allocator', 'tools/pac-allocator'), descriptor('odd_tool', 'mkdocs/odd')]})});
        const entries = screen.getAllByTestId('tool-diagnostics-loaded-entry');
        expect(entries.map((entry) => entry.textContent?.includes('odd_tool'))).toEqual([false, true]);
        expect(screen.getByTestId('tool-diagnostics-docs-pac_allocator')).toBeInTheDocument();
        expect(screen.queryByTestId('tool-diagnostics-docs-odd_tool')).toBeNull();
    });

    // Pins `{#if snapshot.loaded.length === 0}`.
    it('no Tool loaded says so', () => {
        mount({snapshot: snapshot({loaded: []})});
        expect(screen.getByTestId('tool-diagnostics-loaded-empty')).toBeInTheDocument();
        expect(screen.queryAllByTestId('tool-diagnostics-loaded-entry')).toHaveLength(0);
    });
});

describe('a degraded snapshot', () => {
    // Pins each disjunct of `degraded` alone: failures, the pool unavailable, a degraded lane.
    it.each([
        ['a discovery failure', {failures: [{tool_code: 'broken_tool', filename: 'broken_tool/plugin.py', reason: 'import_failed'}]}],
        ['the pool unavailable', {pool: {available: false}}],
        ['a degraded lane', {pool: {degraded_lanes: 2}}],
    ])('%s is a degraded snapshot', (_case, overrides) => {
        mount({snapshot: snapshot(overrides)});
        expect(panel()).toHaveAttribute('data-state', 'degraded');
        expect(screen.getByTestId('tool-diagnostics-degraded')).toBeInTheDocument();
    });

    // Pins the availability `{:else}` word (not the «available» one).
    it('an unavailable pool says so', () => {
        mount({snapshot: snapshot({pool: {available: false}})});
        const word = screen.getByTestId('tool-pool-available').textContent?.trim();
        expect(word).toBe(get(t)('tools.status.unavailable'));
        expect(word).not.toBe(get(t)('tools.status.available'));
    });

    // Pins the failures list: one row per failure with its reason and file; a failure with no Tool code and no file
    // falls back to the catalogue's words for them.
    it('lists every failure with its reason, file and Tool, or their fallbacks', () => {
        mount({
            snapshot: snapshot({
                failures: [
                    {tool_code: 'broken_tool', filename: 'broken_tool/plugin.py', reason: 'import_failed'},
                    {tool_code: null, filename: '', reason: 'duplicate_code'},
                ],
            }),
        });
        expect(screen.queryByTestId('tool-diagnostics-failures-empty')).toBeNull();
        const rows = screen.getAllByTestId('tool-diagnostic-failure');
        expect(rows.map((row) => row.getAttribute('data-reason'))).toEqual(['import_failed', 'duplicate_code']);
        // The first line of a row is the Tool's code.
        const tool = (row: HTMLElement) => row.querySelector('p')?.textContent?.trim();
        expect(tool(rows[0])).toBe('broken_tool');
        expect(within(rows[0]).getByTestId('tool-diagnostic-failure-filename').textContent?.trim()).toBe('broken_tool/plugin.py');
        expect(tool(rows[1])).toBe(get(t)('tools.catalog.unknownTool'));
        expect(within(rows[1]).getByTestId('tool-diagnostic-failure-filename').textContent?.trim()).toBe(get(t)('common.noData'));
    });
});
