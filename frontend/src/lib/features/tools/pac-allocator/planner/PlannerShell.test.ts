// @vitest-environment jsdom
/**
 * The planner's shell: the walk through the steps, what «Calcola» does before and around the run, the re-read of the copied
 * facts, the stop, where the focus lands and the question before leaving.
 *
 * The shell only orchestrates, so what it asks others is answered here: which problems a draft has and what its request
 * holds (`request*.test.ts`), which copied facts are read again and what that changes (`copies.*.test.ts`), the Broker
 * scope, the Tool runs and SvelteKit's navigation. The draft is the shell's own, recorded as it is built. The result view
 * is the real one, shown a run that failed (the plans are `result/ResultView.*.test.ts`). Driven through test ids.
 */
import {flushSync} from 'svelte';
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const h = vi.hoisted(() => {
    // jsdom has no media queries: a wide page, so the steps are all listed.
    window.matchMedia = (query: string): MediaQueryList =>
        Object.defineProperties(new EventTarget(), {
            media: {value: query},
            matches: {get: () => query.includes('min-width')},
            onchange: {value: null, writable: true},
            addListener: {value: () => {}},
            removeListener: {value: () => {}},
        }) as MediaQueryList;
    return {
        problems: [] as unknown[],
        refusal: [] as unknown[],
        plan: null as object | null,
        copied: null as object | null,
        brokerIds: [7] as number[],
        owners: vi.fn(async () => [{id: 7, selectable: true}]),
        settings: null as {base_currency: string} | null,
        stored: null as {base_currency: string} | null,
        runTool: vi.fn(),
        load: vi.fn(),
        drafts: [] as unknown[],
        allocationSource: vi.fn(),
        refreshCopiedFacts: vi.fn(),
        refreshQuery: vi.fn(),
        buildRequest: vi.fn(),
        before: (() => {}) as (navigation: unknown) => void,
        after: () => {},
        goto: vi.fn(async () => undefined),
    };
});

vi.mock('$app/navigation', () => ({
    beforeNavigate: (callback: (navigation: unknown) => void) => (h.before = callback),
    afterNavigate: (callback: () => void) => (h.after = callback),
    goto: h.goto,
    invalidate: vi.fn(),
    invalidateAll: vi.fn(),
    pushState: vi.fn(),
    replaceState: vi.fn(),
    preloadData: vi.fn(),
    onNavigate: vi.fn(),
}));
vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: (_target, key) => (key === 'get_portfolio_allocation_source_api_v1_portfolio_allocation_source_post' ? h.allocationSource : vi.fn(async () => undefined))}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));
vi.mock('$lib/stores/app/settings', async (importOriginal) => {
    const actual = await importOriginal<typeof import('$lib/stores/app/settings')>();
    const userSettings = Object.assign(Object.create(actual.userSettings), {get: () => h.settings, load: h.load});
    return {...actual, userSettings};
});
vi.mock('../../client', async (importOriginal) => ({...(await importOriginal<typeof import('../../client')>()), runTool: h.runTool}));
vi.mock('./draft.svelte', async (importOriginal) => {
    const actual = await importOriginal<typeof import('./draft.svelte')>();
    class Recorded extends actual.PlannerDraft {
        constructor(...args: ConstructorParameters<typeof actual.PlannerDraft>) {
            super(...args);
            h.drafts.push(this);
        }
    }
    return {...actual, PlannerDraft: Recorded};
});
vi.mock('./request', async (importOriginal) => ({
    ...(await importOriginal<typeof import('./request')>()),
    // Reading the draft makes the shell ask again when the draft changes, as the real rules do.
    localProblems: vi.fn((draft: {fingerprint: string}) => {
        void draft.fingerprint;
        return h.problems;
    }),
    buildRequest: h.buildRequest,
}));
vi.mock('./copies', async (importOriginal) => ({
    ...(await importOriginal<typeof import('./copies')>()),
    refreshPlan: vi.fn(() => h.plan),
    copiedOnly: vi.fn(() => h.copied),
    refreshQuery: h.refreshQuery,
    refreshCopiedFacts: h.refreshCopiedFacts,
}));
vi.mock('./scope', async (importOriginal) => ({...(await importOriginal<typeof import('./scope')>()), loadCopyScope: h.owners}));

import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {getClientSessionGeneration, transitionClientSession} from '$lib/stores/app/clientSession';
import {get} from 'svelte/store';
import {t} from '$lib/i18n';
import {ToolClientError} from '../../contracts';
import type {PlannerDraft} from './draft.svelte';
import type {LocalProblem} from './request';
import PlannerShell from './PlannerShell.svelte';
import ProfileHarness from '../__tests__/ProfileHarness.svelte';
import {REBALANCER_PLANNER_PROFILE, type PlannerProfile} from './profile';
import {PlannerRun} from './run.svelte';
import type {PlannerDescriptor} from './run.svelte';
import type {PlannerStep} from './types';

const ID = (suffix: string) => `pac-planner-${suffix}`;
const DESCRIPTOR = {contract_version: '2.0.0', ui: {version: '1.0.0'}, operations: [{operation: 'plan', engine_timeout_ms: 1000, progress_phases: []}]} as unknown as PlannerDescriptor;
const WALK: PlannerStep[] = ['scenario', 'liquidity', 'brokers', 'assets', 'routing', 'targets', 'strategy', 'review'];

const problem = (step: PlannerStep, id = `probe:${step}`): LocalProblem => ({id, step, key: 'valuationCurrency', fallback: 'probe', values: {}, entity: null});

interface RunOptions {
    correlationId: string;
    parameters: unknown;
    signal: AbortSignal;
}
const failedRun = {status: 'error', error: {code: 'engine_failed', retryable: true, issue_count: 0}, metrics: {}, batch: {metrics: {}}, execution_id: null};
const isPreview = (options: RunOptions) => options.correlationId.includes('-preview-');
/** The calculations asked for; the previews the draft's changes ask for are not counted. */
const runs = () => h.runTool.mock.calls.map((call) => call[2] as RunOptions).filter((options) => !isPreview(options));

/** A call that waits until the test answers it. */
function deferred<T>() {
    let resolve: (value: T) => void = () => {};
    let reject: (error: unknown) => void = () => {};
    const promise = new Promise<T>((yes, no) => {
        resolve = yes;
        reject = no;
    });
    return {promise, resolve, reject};
}

/** The calculation waits for the answer, and ends as a stopped one does when its signal is aborted. */
function runNeverAnswers(): void {
    h.runTool.mockImplementation((_code: string, _version: string, options: RunOptions) => {
        if (isPreview(options)) return Promise.resolve(failedRun);
        const call = deferred<unknown>();
        options.signal.addEventListener('abort', () => call.reject(new ToolClientError('aborted', 'request_aborted')));
        return call.promise;
    });
}

const snapshot = () => ({
    snapshot: {as_of: '2026-11-14', target_currency: 'EUR', generated_at: '2026-11-14T09:30:00Z'},
    provenance: [],
    assets: [],
    brokers: [],
    holdings: [],
    cash_balances: [],
    prices: [],
    classifications: [],
    fx_quotes: [],
    current_distribution: null,
    issues: [],
});

beforeAll(async () => {
    await setupI18n();
});

let nextUser = 1500;

beforeEach(() => {
    Object.assign(h, {problems: [], refusal: [], plan: null, copied: null, brokerIds: [7], settings: {base_currency: 'EUR'}, stored: null});
    h.owners.mockReset();
    h.owners.mockResolvedValue([{id: 7, selectable: true}]);
    h.runTool.mockReset();
    h.runTool.mockResolvedValue(failedRun);
    h.allocationSource.mockReset();
    h.allocationSource.mockImplementation(async () => snapshot());
    h.refreshCopiedFacts.mockReset();
    h.refreshCopiedFacts.mockReturnValue({readAt: '2026-11-14T09:30:00Z', prices: 1, fx: 0, cash: 0, positions: 0, closedPositions: 0, unchanged: 0, missing: [], issues: []});
    h.refreshQuery.mockReset();
    h.refreshQuery.mockImplementation(() => ({asOf: '2026-11-14', targetCurrency: 'EUR', sections: ['prices'], brokerIds: h.brokerIds, assetIds: [1], fxPairs: []}));
    h.buildRequest.mockReset();
    h.buildRequest.mockImplementation((draft: PlannerDraft) =>
        h.refusal.length > 0
            ? {ok: false, problems: h.refusal}
            : {ok: true, built: {request: {probe: draft.revision}, revision: draft.revision, fingerprint: draft.fingerprint, resolved: {target_fidelity: {kind: 'balanced'}}, counts: {assets: 0, operativeBrokers: 0, buyRoutes: 0, sellRoutes: 0, fxPairs: 0}, ids: {}}},
    );
    h.goto.mockClear();
    h.load.mockReset();
    h.load.mockImplementation(async () => {
        h.settings = h.stored;
    });
    h.drafts.length = 0;
    transitionClientSession(++nextUser);
});

afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
});

function mount(profile: PlannerProfile | null = null) {
    const props = {descriptor: DESCRIPTOR, accountGeneration: getClientSessionGeneration()};
    if (profile) render(ProfileHarness, {props: {profile, child: PlannerShell, childProps: props}});
    else render(PlannerShell, {props});
    flushSync();
    return h.drafts[0] as PlannerDraft;
}

const root = () => screen.getByTestId('pac-planner');
const where = () => ({view: root().dataset.view, step: root().dataset.step, state: root().dataset.state, busy: root().dataset.busy});
const navSteps = (testid = ID('nav-step')) => screen.getAllByTestId(testid).map((item) => item.dataset.step);

async function click(testid: string): Promise<void> {
    await fireEvent.click(screen.getByTestId(testid));
    flushSync();
}

async function goTo(step: PlannerStep): Promise<void> {
    await fireEvent.click(screen.getAllByTestId(ID('nav-step')).find((item) => item.dataset.step === step)!);
    flushSync();
}

async function calculate(): Promise<void> {
    await goTo('review');
    await click(ID('calculate'));
}

const resultShown = () => waitFor(() => expect(screen.getByTestId(ID('platform-error'))).toBeInTheDocument());

/** Something typed by the user, so the draft is dirty and its fingerprint moves. */
function edit(draft: PlannerDraft): void {
    draft.addContribution('EUR', 'probe');
    flushSync();
}

describe('the walk through the steps', () => {
    it('starts on the scenario; Continue and Back walk the steps the plan shows, and the review has no Continue', async () => {
        mount();
        expect(where()).toEqual({view: 'wizard', step: 'scenario', state: 'idle', busy: 'false'});
        expect(screen.queryByTestId(ID('back'))).toBeNull();
        expect(navSteps()).toEqual(WALK);

        for (const step of WALK.slice(1)) {
            await click(ID('continue'));
            expect(root().dataset.step).toBe(step);
            expect(screen.getByTestId(ID('step')).dataset.step).toBe(step);
        }
        expect(screen.queryByTestId(ID('continue'))).toBeNull();

        await click(ID('back'));

        expect(root().dataset.step).toBe('strategy');
    });

    it('Continue stays on a step with problems and lists only that step’s; once fixed, it goes on', async () => {
        h.problems = [problem('scenario'), problem('assets')];
        const draft = mount();
        expect(screen.queryByTestId(ID('step-alert')), 'nothing is said before Continue').toBeNull();

        await click(ID('continue'));

        expect(root().dataset.step).toBe('scenario');
        expect(within(screen.getByTestId(ID('step-alert'))).getAllByRole('listitem')).toHaveLength(1);

        h.problems = [problem('assets')];
        edit(draft);
        expect(screen.queryByTestId(ID('step-alert'))).toBeNull();
        await click(ID('continue'));

        expect(root().dataset.step).toBe('liquidity');
    });

    it('leaving a step drops its alert', async () => {
        h.problems = [problem('scenario')];
        mount();
        await click(ID('continue'));

        await goTo('liquidity');
        await goTo('scenario');

        expect(screen.queryByTestId(ID('step-alert'))).toBeNull();
    });

    it('the exchange rates are a step only when something about them must be seen', () => {
        h.problems = [problem('fx')];
        const draft = mount();
        expect(navSteps()).toContain('fx');

        h.problems = [];
        edit(draft);

        expect(navSteps()).toEqual(WALK);
    });

    it('the exchange rates stay a step while they are open, their problem solved', async () => {
        h.problems = [problem('fx')];
        const draft = mount();
        await goTo('fx');

        h.problems = [];
        edit(draft);
        expect([root().dataset.step, navSteps().includes('fx')]).toEqual(['fx', true]);
        await goTo('scenario');

        expect(navSteps()).toEqual(WALK);
    });

    it('the Tax step comes with a plan that sells, the other steps being listed for a rate or not', () => {
        h.problems = [problem('fx')];
        const draft = mount(REBALANCER_PLANNER_PROFILE);
        const listed = () => navSteps('rebalancer-planner-nav-step').filter((step) => step === 'fx' || step === 'tax');
        expect(listed()).toEqual(['fx']);

        draft.data.policy = 'invest_and_sell';
        flushSync();

        expect(listed()).toEqual(['fx', 'tax']);
    });

    it('the summary opens under the steps on request', async () => {
        mount();
        expect(screen.queryByTestId(ID('summary'))).toBeNull();

        await click(ID('summary-toggle'));
        expect(screen.getByTestId(ID('summary'))).toBeInTheDocument();
        await click(ID('summary-toggle'));

        expect(screen.queryByTestId(ID('summary'))).toBeNull();
    });

    it('the valuation currency is the one of the settings already loaded, not asked for again', () => {
        h.settings = {base_currency: 'CHF'};

        const draft = mount();

        expect([draft.data.valuationCurrency, h.load.mock.calls.length]).toEqual(['CHF', 0]);
    });

    it.each<[string, {base_currency: string} | null, string]>([
        ['the settings loaded after give it', {base_currency: 'GBP'}, 'GBP'],
        ['with no settings it is the euro', null, 'EUR'],
    ])('the valuation currency: %s', async (_case, stored, currency) => {
        h.settings = null;
        h.stored = stored;

        const draft = mount();

        await waitFor(() => expect(draft.data.valuationCurrency).toBe(currency));
    });
});

describe('«Calcola»', () => {
    it('sends the request built from the draft, and shows how it ended', async () => {
        const answer = deferred<unknown>();
        h.runTool.mockImplementation((_code: string, _version: string, options: RunOptions) => (isPreview(options) ? Promise.resolve(failedRun) : answer.promise));
        const draft = mount();

        await calculate();
        await waitFor(() => expect(runs()).toHaveLength(1));
        flushSync();

        expect(where()).toMatchObject({view: 'result', state: 'busy', busy: 'true'});
        expect(screen.getByTestId(ID('busy')).dataset.phase).toBe('compute');
        expect(runs()[0].parameters).toEqual({probe: draft.revision});

        answer.resolve(failedRun);
        await resultShown();

        expect(where()).toMatchObject({view: 'result', state: 'tool_error', busy: 'false'});
    });

    it('leaving the page ends the calculation on its way', async () => {
        runNeverAnswers();
        mount();
        await calculate();
        await waitFor(() => expect(runs()).toHaveLength(1));
        expect(runs()[0].signal.aborted).toBe(false);

        cleanup();

        expect(runs()[0].signal.aborted).toBe(true);
    });

    it('a request the draft refuses goes to the review with why, until the draft changes', async () => {
        const draft = mount();
        h.refusal = [problem('review', 'probe:refused')];

        await calculate();

        expect(where()).toMatchObject({view: 'wizard', step: 'review'});
        expect(within(screen.getByTestId(ID('review-problems'))).getAllByRole('listitem')).toHaveLength(1);
        expect(runs()).toEqual([]);

        h.refusal = [];
        edit(draft);

        expect(screen.queryByTestId(ID('review-problems'))).toBeNull();
    });

    it('a failed run can be sent again as it was, or thrown away', async () => {
        const draft = mount();
        await calculate();
        await resultShown();
        const sent = runs()[0].parameters;
        edit(draft);

        await click(ID('platform-retry'));
        await waitFor(() => expect(runs()).toHaveLength(2));
        await resultShown();
        expect(runs()[1].parameters, 'the same request, not the draft of now').toEqual(sent);

        await click(ID('stale-discard'));

        expect(where()).toMatchObject({view: 'wizard', step: 'review', state: 'idle'});
        expect(screen.queryByTestId(ID('show-result'))).toBeNull();
    });

    it('«Edit configuration» goes back to the review, where the last result is still at hand', async () => {
        mount();
        await calculate();
        await resultShown();

        const leavePause = vi.spyOn(PlannerRun.prototype, 'leavePause');

        await click(ID('platform-edit'));
        expect(where()).toMatchObject({view: 'wizard', step: 'review'});
        expect(leavePause, 'a paused search ends').toHaveBeenCalledOnce();
        await click(ID('show-result'));

        expect(root().dataset.view).toBe('result');
        expect(screen.getByTestId(ID('platform-error'))).toBeInTheDocument();
    });

    it('«Stop» ends the wait: the configuration stands, and it can be calculated again', async () => {
        runNeverAnswers();
        mount();
        await calculate();
        await waitFor(() => expect(runs()).toHaveLength(1));
        flushSync();

        await click(ID('busy-stop'));
        await screen.findByTestId(ID('stopped'));
        expect(where()).toMatchObject({view: 'result', state: 'stopped', busy: 'false'});

        await click(ID('stopped-calculate'));
        await waitFor(() => expect(runs()).toHaveLength(2));
        flushSync();
        await click(ID('busy-stop'));
        await screen.findByTestId(ID('stopped'));
        await click(ID('stopped-edit'));

        expect(where()).toMatchObject({view: 'wizard', step: 'review'});
    });

    it('a stopped calculation leaves the previous result on screen, and says so', async () => {
        mount();
        await calculate();
        await resultShown();
        runNeverAnswers();
        await click(ID('platform-edit'));
        await click(ID('calculate'));
        await waitFor(() => expect(runs()).toHaveLength(2));
        flushSync();

        await click(ID('busy-stop'));

        await screen.findByTestId(ID('stopped-previous'));
        expect(screen.getByTestId(ID('platform-error'))).toBeInTheDocument();
    });

    it.each<[string, boolean]>([
        ['starts when the preview on its way has landed', false],
        ['does not start at all if stopped while it waits', true],
    ])(
        'waits for the preview: the run %s',
        async (_case, stopped) => {
            const preview = deferred<unknown>();
            h.runTool.mockImplementation((_code: string, _version: string, options: RunOptions) => (isPreview(options) ? preview.promise : Promise.resolve(failedRun)));
            mount();
            await waitFor(() => expect(h.runTool).toHaveBeenCalled(), {timeout: 10_000});

            await calculate();
            expect(screen.getByTestId(ID('busy'))).toBeInTheDocument();
            expect([root().dataset.busy, runs().length]).toEqual(['true', 0]);
            if (stopped) await click(ID('busy-stop'));
            preview.resolve(failedRun);

            await waitFor(() => expect(root().dataset.busy).toBe('false'));
            await new Promise<void>((resolve) => queueMicrotask(resolve));
            expect(runs()).toHaveLength(stopped ? 0 : 1);
        },
        30_000,
    );
});

describe('the re-read of the copied facts before «Calcola»', () => {
    const PLAN = {assetIds: [1], cashBrokerIds: [], fxPairs: [], positionKeys: []};

    it('reads them, applies what came, then calculates and says what changed', async () => {
        h.plan = PLAN;
        const read = deferred<unknown>();
        h.allocationSource.mockImplementation(() => read.promise);
        const draft = mount();

        await calculate();
        await waitFor(() => expect(h.allocationSource).toHaveBeenCalled());
        flushSync();
        expect(where()).toMatchObject({view: 'result', state: 'refreshing', busy: 'true'});
        expect(screen.getByTestId(ID('busy')).dataset.phase).toBe('refresh');
        expect(runs(), 'not before the read').toEqual([]);

        read.resolve(snapshot());
        await resultShown();

        expect(h.refreshCopiedFacts).toHaveBeenCalledOnce();
        expect(h.refreshCopiedFacts.mock.calls[0][0]).toBe(draft);
        expect(h.refreshCopiedFacts.mock.calls[0][2]).toEqual(PLAN);
        expect(h.refreshQuery.mock.calls[0][2]).toEqual([7]);
        expect(runs()).toHaveLength(1);
        expect(screen.getByTestId(ID('refresh-notice')).dataset.prices).toBe('1');
    });

    it('a Broker list that fails stops before the run: retry, calculate with the copies, or edit', async () => {
        h.plan = PLAN;
        h.owners.mockRejectedValue(new Error('down'));
        mount();

        await calculate();
        await screen.findByTestId(ID('refresh-failed'));
        expect(where()).toMatchObject({view: 'result', state: 'refresh_failed', busy: 'false'});
        expect(runs()).toEqual([]);

        await click(ID('refresh-retry'));
        await waitFor(() => expect(h.owners).toHaveBeenCalledTimes(2));
        await screen.findByTestId(ID('refresh-failed'));

        await click(ID('refresh-proceed'));
        await resultShown();

        expect([h.allocationSource.mock.calls.length, runs().length]).toEqual([0, 1]);
        expect(screen.queryByTestId(ID('refresh-notice'))).toBeNull();
    });

    it('a failed read is said, and «Edit configuration» goes to the review', async () => {
        h.plan = PLAN;
        h.allocationSource.mockRejectedValue(new Error('down'));
        mount();

        await calculate();
        await screen.findByTestId(ID('refresh-failed'));
        await click(ID('refresh-edit'));

        expect(where()).toMatchObject({view: 'wizard', step: 'review'});
        expect(runs()).toEqual([]);
    });

    it('a problem found on «retry» goes to the review instead of reading', async () => {
        h.plan = PLAN;
        h.owners.mockRejectedValue(new Error('down'));
        const draft = mount();
        await calculate();
        await screen.findByTestId(ID('refresh-failed'));
        h.problems = [problem('review')];
        edit(draft);

        await click(ID('refresh-retry'));

        expect(where()).toMatchObject({view: 'wizard', step: 'review'});
        expect(h.owners).toHaveBeenCalledOnce();
    });

    it('with no owned Broker and nothing copied to read, calculates without reading', async () => {
        h.plan = PLAN;
        h.owners.mockResolvedValue([]);
        h.copied = null;
        mount();

        await calculate();
        await resultShown();

        expect([h.allocationSource.mock.calls.length, h.refreshQuery.mock.calls.length, runs().length]).toEqual([0, 0, 1]);
    });

    it('with no owned Broker and copies that only an owner can read again, stops and says so', async () => {
        h.plan = PLAN;
        h.copied = PLAN;
        h.brokerIds = [];
        h.owners.mockResolvedValue([]);
        mount();

        await calculate();
        await screen.findByTestId(ID('refresh-failed'));

        expect([h.allocationSource.mock.calls.length, runs().length]).toEqual([0, 0]);
    });

    it.each<[string]>([['the Broker list'], ['the copied facts']])('«Stop» while %s are read goes back to the review; a late answer changes nothing', async (stage) => {
        h.plan = PLAN;
        const late = deferred<unknown>();
        const call = stage === 'the Broker list' ? h.owners : h.allocationSource;
        call.mockImplementation(() => late.promise as Promise<never>);
        mount();
        await calculate();
        await waitFor(() => expect(call).toHaveBeenCalled());
        flushSync();

        await click(ID('busy-stop'));
        expect(where()).toMatchObject({view: 'wizard', step: 'review', busy: 'false'});
        late.resolve(stage === 'the Broker list' ? [{id: 7, selectable: true}] : snapshot());
        await late.promise;
        await new Promise((resolve) => setTimeout(resolve, 0));

        expect([h.allocationSource.mock.calls.length, h.refreshCopiedFacts.mock.calls.length, runs().length]).toEqual([stage === 'the Broker list' ? 0 : 1, 0, 0]);
    });

    it('the notice of a re-read is not shown above a result calculated before it', async () => {
        const draft = mount();
        await calculate();
        await resultShown();
        await click(ID('platform-edit'));
        edit(draft);
        h.plan = PLAN;
        h.refusal = [problem('review')];

        await click(ID('calculate'));
        await waitFor(() => expect(h.refreshCopiedFacts).toHaveBeenCalled());
        await waitFor(() => expect(where()).toMatchObject({view: 'wizard', step: 'review'}));
        await click(ID('show-result'));

        expect(screen.getByTestId(ID('platform-error'))).toBeInTheDocument();
        expect(screen.queryByTestId(ID('refresh-notice'))).toBeNull();
    });
});

describe('where the focus lands', () => {
    const landsOn = (part: string) => waitFor(() => expect(document.activeElement?.id).toBe(ID(part)));

    it('on the title of the step gone to, then on the alert that holds Continue', async () => {
        h.problems = [problem('liquidity')];
        mount();

        await click(ID('continue'));
        await landsOn('step-title');
        await click(ID('continue'));

        await landsOn('step-alert');
    });

    it('on the title of what «Calcola» ends with: a failed re-read, a stop, a result', async () => {
        h.plan = {assetIds: [1], cashBrokerIds: [], fxPairs: [], positionKeys: []};
        h.owners.mockRejectedValueOnce(new Error('down'));
        runNeverAnswers();
        mount();
        await calculate();
        await landsOn('refresh-failed-title');

        await click(ID('refresh-proceed'));
        await waitFor(() => expect(runs()).toHaveLength(1));
        await landsOn('busy-title');
        await click(ID('busy-stop'));
        await landsOn('stopped-title');

        h.runTool.mockResolvedValue(failedRun);
        h.plan = null;
        await click(ID('stopped-calculate'));

        await resultShown();
        await landsOn('result-title');
    });
});

describe('leaving with a configuration', () => {
    const to = (url: string, type = 'link') => ({type, to: {url: new URL(url)}, willUnload: false, delta: type === 'popstate' ? -1 : undefined, cancel: vi.fn()});
    const HREF = 'http://localhost/assets';

    function navigate(navigation: ReturnType<typeof to>): boolean {
        h.before(navigation);
        flushSync();
        return navigation.cancel.mock.calls.length > 0;
    }

    const asked = () => screen.queryByTestId(ID('leave-confirm')) !== null;

    it('an untouched one is left without a question', () => {
        mount();

        expect([navigate(to(HREF)), asked()]).toEqual([false, false]);
    });

    it('a changed one is held: «Continue editing» stays, «Leave» goes where the user was going', async () => {
        edit(mount());

        expect([navigate(to(HREF)), asked()]).toEqual([true, true]);
        await click('confirm-modal-cancel');
        expect([asked(), h.goto.mock.calls.length]).toEqual([false, 0]);

        navigate(to(HREF));
        await click('confirm-modal-confirm');
        expect(h.goto).toHaveBeenCalledWith(new URL(HREF));
        expect(navigate(to(HREF)), 'the navigation just allowed is not asked about again').toBe(false);

        h.after();
        expect(navigate(to(HREF))).toBe(true);
    });

    it.each<[string, PlannerProfile | null, string, string]>([
        ['the PAC', null, 'pac-planner', 'tools.pacAllocator.planner.leave.title'],
        ['the Rebalancer', REBALANCER_PLANNER_PROFILE, 'rebalancer-planner', 'tools.portfolioRebalancer.planner.leave.title'],
    ])('%s asks in its own words, and counts what would be lost', (_tool, profile, prefix, title) => {
        const draft = mount(profile);
        draft.addManualAccount({name: 'probe', currency: 'EUR', available: '1', selected: '1'});
        edit(draft);

        navigate(to(HREF));

        expect(screen.getByTestId(`${prefix}-leave-confirm`), 'the header of the dialog').toHaveTextContent(get(t)(title));
        expect(screen.getByTestId('confirm-modal-message')).toHaveTextContent(get(t)('tools.pacAllocator.planner.leave.message', {values: {assets: 0, sources: 2}}));
    });

    it('a step back in the history is repeated as one', async () => {
        const go = vi.spyOn(window.history, 'go').mockImplementation(() => {});
        edit(mount());

        navigate(to(HREF, 'popstate'));
        await click('confirm-modal-confirm');

        expect(go).toHaveBeenCalledWith(-1);
        expect(h.goto).not.toHaveBeenCalled();
    });

    it('closing the page is held for the browser to ask, with no dialog of ours', () => {
        edit(mount());

        expect([navigate(to(HREF, 'leave')), asked()]).toEqual([true, false]);
    });

    it('a change of account is never held', () => {
        edit(mount());
        transitionClientSession(++nextUser);

        expect([navigate(to(HREF)), asked()]).toEqual([false, false]);
    });
});
