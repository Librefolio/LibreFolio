// @vitest-environment jsdom
/**
 * The Tools block of Settings › About (`ToolAboutPanel.svelte`, administrators only): the read-only catalogue and,
 * behind a `<details>`, the diagnostics snapshot of the responding API process.
 *
 * The two reads are mocked at `./client` and the renderer lookup at `./registry`, as `ToolHost.test.ts` and
 * `ToolsHub.test.ts` do; the account is the real client session (`transitionClientSession`), so the panel's own
 * observer sees a sign-out or a switch as it would in the app. Every outcome is read from the panel's `data-state`, the
 * test ids and the published event (`notify`: name, detail, toast variant), never from a translated sentence.
 *
 * The gallery (`e2e/gallery.spec.ts`) drives only the happy path (catalogue ready, diagnostics opened once); this file
 * covers the rest: inactive and anonymous, the degraded and empty catalogue, the reload, every failure and its event,
 * an authentication failure on either read clearing both, the diagnostics refresh and close, and the answers that arrive
 * after the question changed (another account, the panel closed, the section closed, the component gone).
 *
 * The `<details>` is opened the way a browser does it: `open` set, then the `toggle` event. jsdom queues its own
 * `toggle` too; the handler reads the element's state, so the second one changes nothing.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {get} from 'svelte/store';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {t} from '$lib/i18n';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {ToolClientError, type ToolDiagnosticsResponse, type VerifiedToolCatalog} from './contracts';
import type {ToolRendererResolution} from './registry';
import ToolAboutPanel from './ToolAboutPanel.svelte';

const {fetchCatalogMock, fetchDiagnosticsMock, resolveRendererMock, notifyMock} = vi.hoisted(() => ({
    fetchCatalogMock: vi.fn(),
    fetchDiagnosticsMock: vi.fn(),
    resolveRendererMock: vi.fn(),
    notifyMock: vi.fn(),
}));

vi.mock('./client', () => ({fetchToolCatalog: fetchCatalogMock, fetchToolDiagnostics: fetchDiagnosticsMock}));
vi.mock('./registry', () => ({resolveToolRenderer: resolveRendererMock}));
vi.mock('$lib/stores/app/notify.svelte', () => ({notify: notifyMock}));

type Json = Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any

function descriptor(toolCode: string, documentationPath = `tools/${toolCode}`): Json {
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
        operations: [{operation: 'analyze'}],
        output_schema: {},
        ui: {kind: 'custom', component_key: toolCode, version: '2.0.0'},
    };
}

function catalog(items: Json[] = [descriptor('pac_allocator')], unavailable: Json[] = []): VerifiedToolCatalog {
    return {catalog_version: '2', items, unavailable, policy: {client_timeout_ms: 30_000}} as unknown as VerifiedToolCatalog;
}

function snapshot(runtimeId = 'runtime-a1', pool: Json = {}): ToolDiagnosticsResponse {
    return {
        scope: 'api_process',
        runtime_id: runtimeId,
        policy: {
            workers: 2,
            max_batch_items: 8,
            max_pending_items: 16,
            max_pending_per_principal: 4,
            max_batches_per_principal: 2,
            max_json_depth: 32,
            max_request_bytes: 1048576,
            max_parameter_bytes: 262144,
            max_result_bytes: 524288,
            max_response_bytes: 2097152,
            envelope_reserve_bytes: 65536,
            queue_timeout_ms: 15000,
            job_timeout_ms: 120000,
            soft_timeout_ms: 90000,
            output_reserve_ms: 5000,
            cleanup_timeout_ms: 3000,
            ingress_timeout_ms: 10000,
            response_reserve_ms: 2500,
            request_timeout_ms: 180000,
            client_timeout_ms: 200000,
        },
        loaded: [descriptor('pac_allocator')],
        failures: [],
        capabilities: {memory: {mode: 'process_tree_observed', observation_interval_ms: 100}},
        pool: {available: true, active: 0, queued: 0, pending: 0, degraded_lanes: 0, completed: 3, failed: 0, resources: {memory_capacity_bytes: 1, memory_reserved_bytes: 0}, ...pool},
    } as unknown as ToolDiagnosticsResponse;
}

const READY: ToolRendererResolution = {status: 'ready', binding: {} as Extract<ToolRendererResolution, {status: 'ready'}>['binding']};

function deferred<T>(): {promise: Promise<T>; resolve: (value: T) => void; reject: (reason: unknown) => void} {
    let resolve!: (value: T) => void;
    let reject!: (reason: unknown) => void;
    const promise = new Promise<T>((res, rej) => {
        resolve = res;
        reject = rej;
    });
    return {promise, resolve, reject};
}

let accountSequence = 0;

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    transitionClientSession(`tool-about-test-${++accountSequence}`);
    fetchCatalogMock.mockReset();
    fetchDiagnosticsMock.mockReset();
    resolveRendererMock.mockReset();
    notifyMock.mockReset();
    fetchCatalogMock.mockResolvedValue(catalog());
    fetchDiagnosticsMock.mockResolvedValue(snapshot());
    resolveRendererMock.mockReturnValue(READY);
});

afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
});

const panel = () => screen.getByTestId('tool-about-panel');
const details = () => screen.getByTestId('tool-about-diagnostics') as HTMLDetailsElement;
const settled = (state: string) => waitFor(() => expect(panel()).toHaveAttribute('data-state', state));
/** The `signal` the panel passed with its n-th call of a read. */
const signal = (mock: typeof fetchCatalogMock, call: number) => (mock.mock.calls[call][0] as {signal: AbortSignal}).signal;
const events = (name: string) => notifyMock.mock.calls.map(([event]) => event as Json).filter((event) => event.name === name);
const eventNames = (prefix: string) => notifyMock.mock.calls.map(([event]) => (event as Json).name as string).filter((name) => name.startsWith(prefix));

async function setDiagnosticsOpen(open: boolean): Promise<void> {
    const element = details();
    element.open = open;
    await fireEvent(element, new Event('toggle'));
}

function mount(active = true) {
    return render(ToolAboutPanel, {active});
}

describe('before the catalogue is read', () => {
    // Pins `{#if !active}` and the effect's `visible` guard: nothing is read until the panel is opened, then it is.
    it('inactive: no read, the refresh off; opening the panel reads the catalogue', async () => {
        const view = mount(false);
        expect(panel()).toHaveAttribute('data-state', 'inactive');
        expect(screen.getByTestId('tool-about-inactive')).toBeInTheDocument();
        expect(screen.getByTestId('tool-about-refresh')).toBeDisabled();
        expect(screen.queryByTestId('tool-about-diagnostics')).toBeNull();
        expect(fetchCatalogMock).not.toHaveBeenCalled();

        await view.rerender({active: true});
        await settled('ready');
        expect(fetchCatalogMock).toHaveBeenCalledTimes(1);
        expect(fetchCatalogMock.mock.calls[0][0]).toMatchObject({reload: false});
        expect(screen.getByTestId('tool-about-entry-pac_allocator')).toBeInTheDocument();
    });

    // Pins `{:else if !account.authenticated}` and the effect's `authenticated` guard.
    it('anonymous: the sign-in notice, no read', () => {
        transitionClientSession(null);
        mount();
        expect(panel()).toHaveAttribute('data-state', 'anonymous');
        expect(screen.getByTestId('tools-auth-required')).toBeInTheDocument();
        expect(screen.getByTestId('tool-about-refresh')).toBeDisabled();
        expect(fetchCatalogMock).not.toHaveBeenCalled();
    });
});

describe('the catalogue', () => {
    // Pins `catalogPending` (loading, busy) and the ready branch: an entry, its compatible interface, its documentation
    // link, no warning, and a silent loaded event.
    it('loading, then the Tools with their interface and documentation', async () => {
        const read = deferred<VerifiedToolCatalog>();
        fetchCatalogMock.mockReturnValueOnce(read.promise);
        mount();
        await waitFor(() => expect(screen.getByTestId('tool-about-catalog-loading')).toBeInTheDocument());
        expect(panel()).toHaveAttribute('data-state', 'loading');
        expect(panel()).toHaveAttribute('data-busy', 'true');

        read.resolve(catalog());
        await settled('ready');
        expect(panel()).toHaveAttribute('data-busy', 'false');
        const entry = screen.getByTestId('tool-about-entry-pac_allocator');
        expect(within(entry).getByTestId('tool-about-ui-compatible')).toBeInTheDocument();
        expect(within(entry).getByTestId('tool-about-docs-pac_allocator')).toBeInTheDocument();
        expect(screen.queryByTestId('tool-about-degraded')).toBeNull();
        expect(screen.queryByTestId('tool-about-unavailable-entries')).toBeNull();
        expect(events('tool.about.catalog.loaded')).toEqual([{name: 'tool.about.catalog.loaded', detail: {loaded: 1, unavailable: 0, incompatible: 0}, toast: undefined}]);
    });

    // Pins the degraded branches: both lines of the warning, an interface missing in this build with its reason, a
    // documentation path the guide cannot serve, the backend's unavailable entries (an unnamed one by its fallback),
    // and the degraded event with a warning toast.
    it('degraded: unavailable backend entries and a missing interface', async () => {
        fetchCatalogMock.mockResolvedValue(
            catalog(
                [descriptor('pac_allocator'), descriptor('odd_tool', 'mkdocs/odd')],
                [
                    {tool_code: 'gone_tool', reason: 'unavailable'},
                    {tool_code: null, reason: 'unavailable'},
                ],
            ),
        );
        resolveRendererMock.mockImplementation((_catalog: unknown, toolCode: string) => (toolCode === 'odd_tool' ? {status: 'unavailable', reason: 'renderer_missing'} : READY));
        mount();
        await settled('degraded');

        expect(screen.getByTestId('tool-about-degraded').querySelectorAll('p')).toHaveLength(2);
        const odd = screen.getByTestId('tool-about-entry-odd_tool');
        expect(within(odd).getByTestId('tool-about-ui-unavailable')).toHaveAttribute('data-reason', 'renderer_missing');
        expect(within(odd).getByTestId('tool-docs-unavailable')).toBeInTheDocument();
        expect(within(odd).queryByTestId('tool-about-docs-odd_tool')).toBeNull();
        expect(within(screen.getByTestId('tool-about-entry-pac_allocator')).getByTestId('tool-about-ui-compatible')).toBeInTheDocument();
        const unavailable = [...screen.getByTestId('tool-about-unavailable-entries').querySelectorAll('li')].map((item) => item.textContent?.trim());
        expect(unavailable).toEqual(['gone_tool', get(t)('tools.catalog.unknownTool')]);

        const [event] = events('tool.about.catalog.degraded');
        expect(event).toMatchObject({detail: {loaded: 2, unavailable: 2, incompatible: 1}, toast: {variant: 'warning'}});
        expect(events('tool.about.catalog.loaded')).toHaveLength(0);
    });

    // Pins the inner `{#if incompatibleCount > 0}` alone: one warning line, no unavailable-entries block.
    it('degraded by a missing interface only', async () => {
        resolveRendererMock.mockReturnValue({status: 'unavailable', reason: 'contract_mismatch'});
        mount();
        await settled('degraded');
        expect(screen.getByTestId('tool-about-degraded').querySelectorAll('p')).toHaveLength(1);
        expect(screen.queryByTestId('tool-about-unavailable-entries')).toBeNull();
        expect(screen.getByTestId('tool-about-ui-unavailable')).toHaveAttribute('data-reason', 'contract_mismatch');
    });

    // Pins `{#if entries.length === 0}` and the `empty` state.
    it('empty: no Tool installed', async () => {
        fetchCatalogMock.mockResolvedValue(catalog([]));
        mount();
        await settled('empty');
        expect(screen.getByTestId('tool-about-catalog-empty')).toBeInTheDocument();
        expect(screen.queryByTestId('tool-about-catalog')).toBeNull();
    });

    // Pins `refreshCatalog(true)` from the header: a reload is asked and its answer replaces the list.
    it('refresh reloads the catalogue and shows the new answer', async () => {
        mount();
        await settled('ready');
        fetchCatalogMock.mockResolvedValueOnce(catalog([descriptor('portfolio_rebalancer')]));
        await fireEvent.click(screen.getByTestId('tool-about-refresh'));
        await waitFor(() => expect(screen.getByTestId('tool-about-entry-portfolio_rebalancer')).toBeInTheDocument());
        expect(fetchCatalogMock).toHaveBeenCalledTimes(2);
        expect(fetchCatalogMock.mock.calls[1][0]).toMatchObject({reload: true});
        expect(screen.queryByTestId('tool-about-entry-pac_allocator')).toBeNull();
    });

    // Pins the catch of `refreshCatalog` and `reportReadFailure`: the error panel with its code, the failed event with
    // an error toast, and the retry reading again with a reload.
    it('a failed read: the error, its event, and a retry that recovers', async () => {
        fetchCatalogMock.mockRejectedValueOnce(new ToolClientError('network', 'network_failed'));
        mount();
        await settled('error');
        expect(screen.getByTestId('tool-about-catalog-error')).toHaveAttribute('data-error-code', 'network_failed');
        expect(events('tool.about.catalog.failed')).toEqual([expect.objectContaining({detail: {code: 'network_failed', kind: 'network', issueCount: 0}, toast: expect.objectContaining({variant: 'error'})})]);

        await fireEvent.click(screen.getByTestId('tool-about-catalog-retry'));
        await settled('ready');
        expect(fetchCatalogMock.mock.calls[1][0]).toMatchObject({reload: true});
        expect(screen.queryByTestId('tool-about-catalog-error')).toBeNull();
    });

    // Pins `toolViewError`: anything that is not a ToolClientError is reported as an unexpected UI error.
    it('an unexpected failure is reported as such', async () => {
        fetchCatalogMock.mockRejectedValueOnce(new Error('boom'));
        mount();
        await settled('error');
        expect(screen.getByTestId('tool-about-catalog-error')).toHaveAttribute('data-error-code', 'unexpected_ui_error');
        expect(events('tool.about.catalog.failed')[0]).toMatchObject({detail: {code: 'unexpected_ui_error', kind: 'internal'}});
    });
});

describe('the diagnostics section', () => {
    // Pins `toggleDiagnostics` opening, `refreshDiagnostics` (the snapshot shown, the silent loaded event) and the
    // panel's refresh wired to it: a second read whose answer replaces the first.
    it('opening reads a snapshot; its refresh reads again and shows the new one', async () => {
        mount();
        await settled('ready');
        expect(details().open).toBe(false);
        expect(screen.queryByTestId('tool-diagnostics-panel')).toBeNull();
        fetchDiagnosticsMock.mockResolvedValueOnce(snapshot('runtime-a1')).mockResolvedValueOnce(snapshot('runtime-b2'));

        await setDiagnosticsOpen(true);
        await waitFor(() => expect(screen.getByTestId('tool-diagnostics-runtime')).toHaveTextContent('runtime-a1'));
        expect(screen.getByTestId('tool-diagnostics-panel')).toHaveAttribute('data-state', 'ready');
        expect(panel()).toHaveAttribute('data-state', 'ready');
        expect(events('tool.diagnostics.loaded')).toEqual([{name: 'tool.diagnostics.loaded', detail: {scope: 'api_process', loaded: 1, failures: 0, degradedLanes: 0, poolAvailable: true}, toast: undefined}]);

        await fireEvent.click(screen.getByTestId('tool-diagnostics-refresh'));
        await waitFor(() => expect(screen.getByTestId('tool-diagnostics-runtime')).toHaveTextContent('runtime-b2'));
        expect(fetchDiagnosticsMock).toHaveBeenCalledTimes(2);
        expect(events('tool.diagnostics.loaded')).toHaveLength(2);
    });

    // Pins the degraded snapshot: the warning event, and `diagnosticsDegraded` making the whole block degraded.
    it('a degraded snapshot raises a warning and degrades the block', async () => {
        fetchDiagnosticsMock.mockResolvedValue(snapshot('runtime-a1', {degraded_lanes: 2}));
        mount();
        await settled('ready');
        await setDiagnosticsOpen(true);
        await settled('degraded');
        expect(screen.getByTestId('tool-diagnostics-degraded')).toBeInTheDocument();
        expect(events('tool.diagnostics.degraded')[0]).toMatchObject({detail: {degradedLanes: 2, poolAvailable: true}, toast: {variant: 'warning'}});
    });

    // Pins the catch of `refreshDiagnostics` for an ordinary failure: the error inside the section, the failed event,
    // the block degraded (`diagnosticsError && diagnosticsOpen`), the catalogue kept.
    it('a failed snapshot: the error in the section, the catalogue kept', async () => {
        fetchDiagnosticsMock.mockRejectedValueOnce(new ToolClientError('timeout', 'transport_timeout'));
        mount();
        await settled('ready');
        await setDiagnosticsOpen(true);
        await waitFor(() => expect(screen.getByTestId('tool-diagnostics-error')).toHaveAttribute('data-error-code', 'transport_timeout'));
        expect(panel()).toHaveAttribute('data-state', 'degraded');
        expect(events('tool.diagnostics.failed')[0]).toMatchObject({detail: {code: 'transport_timeout', kind: 'timeout'}, toast: {variant: 'error'}});
        expect(screen.getByTestId('tool-about-entry-pac_allocator')).toBeInTheDocument();
    });

    // Pins the `authentication` branch of the diagnostics catch: both snapshots cleared, the section closed, the
    // catalogue's error showing why.
    it('an authentication failure on the snapshot clears the catalogue too', async () => {
        fetchDiagnosticsMock.mockRejectedValueOnce(new ToolClientError('authentication', 'authentication_required'));
        mount();
        await settled('ready');
        await setDiagnosticsOpen(true);
        await settled('error');
        expect(screen.getByTestId('tool-about-catalog-error')).toHaveAttribute('data-error-code', 'authentication_required');
        expect(screen.queryByTestId('tool-about-entry-pac_allocator')).toBeNull();
        expect(details().open).toBe(false);
        expect(screen.queryByTestId('tool-diagnostics-panel')).toBeNull();
        expect(events('tool.diagnostics.failed')).toHaveLength(1);
    });

    // Pins `clearDiagnostics` on close (the read aborted, the section emptied) and the `!diagnosticsOpen` guard after
    // the await: the late answer is dropped; reopening reads again.
    it('closing while reading drops the answer; reopening reads again', async () => {
        mount();
        await settled('ready');
        const late = deferred<ToolDiagnosticsResponse>();
        fetchDiagnosticsMock.mockReturnValueOnce(late.promise).mockResolvedValueOnce(snapshot('runtime-b2'));

        await setDiagnosticsOpen(true);
        await waitFor(() => expect(screen.getByTestId('tool-diagnostics-loading')).toBeInTheDocument());
        await setDiagnosticsOpen(false);
        expect(signal(fetchDiagnosticsMock, 0).aborted).toBe(true);
        expect(screen.queryByTestId('tool-diagnostics-panel')).toBeNull();

        // The late answer lands before the second one: its continuation runs first, so when the second is shown the
        // first has been handled.
        late.resolve(snapshot('runtime-a1'));
        await setDiagnosticsOpen(true);
        await waitFor(() => expect(screen.getByTestId('tool-diagnostics-runtime')).toHaveTextContent('runtime-b2'));
        expect(fetchDiagnosticsMock).toHaveBeenCalledTimes(2);
        expect(eventNames('tool.diagnostics.')).toEqual(['tool.diagnostics.loaded']);
    });

    // Pins the `authentication` branch of the catalogue catch: an open section is closed with it. A failure of another
    // kind leaves it open.
    it.each([
        ['authentication', 'authentication_required', false],
        ['network', 'network_failed', true],
    ] as const)('a %s failure of the catalogue (%s): the open diagnostics stay open = %s', async (kind, code, staysOpen) => {
        const read = deferred<VerifiedToolCatalog>();
        fetchCatalogMock.mockReturnValueOnce(read.promise);
        mount();
        await waitFor(() => expect(screen.getByTestId('tool-about-catalog-loading')).toBeInTheDocument());
        await setDiagnosticsOpen(true);
        await waitFor(() => expect(screen.getByTestId('tool-diagnostics-runtime')).toHaveTextContent('runtime-a1'));

        read.reject(new ToolClientError(kind, code));
        await settled('error');
        expect(screen.getByTestId('tool-about-catalog-error')).toHaveAttribute('data-error-code', code);
        expect(details().open).toBe(staysOpen);
        if (staysOpen) expect(screen.getByTestId('tool-diagnostics-runtime')).toHaveTextContent('runtime-a1');
        else expect(screen.queryByTestId('tool-diagnostics-panel')).toBeNull();
    });
});

describe('answers that arrive after the question changed', () => {
    // Pins the observer's `clearSnapshots` (the read aborted) and the sequence guard after the await: the old account's
    // answer is dropped, the new account's read is shown, and only one loaded event is published.
    it('another account mid-read: the old answer is dropped', async () => {
        const old = deferred<VerifiedToolCatalog>();
        const fresh = deferred<VerifiedToolCatalog>();
        fetchCatalogMock.mockReturnValueOnce(old.promise).mockReturnValueOnce(fresh.promise);
        mount();
        await waitFor(() => expect(fetchCatalogMock).toHaveBeenCalledTimes(1));

        transitionClientSession(`tool-about-other-${accountSequence}`);
        await waitFor(() => expect(fetchCatalogMock).toHaveBeenCalledTimes(2));
        expect(signal(fetchCatalogMock, 0).aborted).toBe(true);
        expect(signal(fetchCatalogMock, 1).aborted).toBe(false);

        // The stale answer first, then the fresh one (see the closing test): once the fresh one shows, both were handled.
        old.resolve(catalog([descriptor('pac_allocator')]));
        fresh.resolve(catalog([descriptor('portfolio_rebalancer')]));
        await waitFor(() => expect(screen.getByTestId('tool-about-entry-portfolio_rebalancer')).toBeInTheDocument());
        expect(screen.queryByTestId('tool-about-entry-pac_allocator')).toBeNull();
        expect(events('tool.about.catalog.loaded')).toHaveLength(1);
    });

    // Pins the effect's `clearSnapshots` when the panel closes: the read aborted, its late answer dropped.
    it('the panel closed mid-read: the read is aborted and its answer dropped', async () => {
        const late = deferred<VerifiedToolCatalog>();
        fetchCatalogMock.mockReturnValueOnce(late.promise);
        const view = mount();
        await waitFor(() => expect(fetchCatalogMock).toHaveBeenCalledTimes(1));

        await view.rerender({active: false});
        await settled('inactive');
        expect(signal(fetchCatalogMock, 0).aborted).toBe(true);

        late.resolve(catalog([descriptor('odd_tool')]));
        await view.rerender({active: true});
        await settled('ready');
        expect(screen.getByTestId('tool-about-entry-pac_allocator')).toBeInTheDocument();
        expect(screen.queryByTestId('tool-about-entry-odd_tool')).toBeNull();
        expect(events('tool.about.catalog.loaded')).toHaveLength(1);
    });

    // Pins the destroy callback: an unmounted panel aborts what it was reading.
    it('unmounting aborts the read in flight', async () => {
        fetchCatalogMock.mockReturnValueOnce(deferred<VerifiedToolCatalog>().promise);
        const view = mount();
        await waitFor(() => expect(fetchCatalogMock).toHaveBeenCalledTimes(1));
        view.unmount();
        expect(signal(fetchCatalogMock, 0).aborted).toBe(true);
    });
});
