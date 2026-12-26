// @vitest-environment jsdom
/**
 * A ready PAC result renders (SLIP-D of project 67): the guard of the PAC's result view now that its rows are the
 * Rebalancer's (lot A2b: `asset_rows` are `RebalancerAssetPlanRow`, the `exposure_rows` still the PAC's own).
 *
 * The fixtures are engine answers, never edited (generator: the notes folder's `67-D-gen_pac_result_fixtures.py`, on the
 * requests of `test_pac_planner_slip.py`):
 *   - `pac-noroad-100.json`: a contribution of 100 € with cash that has no road (`slip-noroad-max`), the loss of the cash
 *     that cannot reach its targets;
 *   - `pac-top-up-noroad.json`: the same family with a rounding top-up of 0.01 € in the same plan, the free cash at −0.01 €;
 *   - `pac-trapped-only.json`: all the cash selected has no road, R = 0: a proven «no operation» (SLIP-D3b);
 *   - `pac-weighted-cash.json`: a target on a Broker's cash (PN-CASSA of release 1.5), 1 000 € as 600, 300 and 100, proven
 *     (generator: the notes folder's `pnv-gen_pac_weighted_cash_fixture.py`, on the requests of `test_pac_planner_pac_cash.py`).
 * Each request is parsed by the PAC's own codec, as the run does, and each result by its output codec. Every section is
 * opened («Expand all»): the exposures, the ledger and the proof render too. Nothing reads translated text.
 *
 * `echarts` is a recorder, not a renderer, as in `ResultView.rebalancer.test.ts`: jsdom has no canvas.
 */
import {flushSync, tick} from 'svelte';
import {beforeAll, describe, expect, it, vi} from 'vitest';

const {charts, echartsModule} = vi.hoisted(() => {
    const charts: {options: unknown[]}[] = [];
    function fakeChart(dom: unknown) {
        let disposed = false;
        const record = {options: [] as unknown[]};
        charts.push(record);
        return {
            setOption: (option: unknown) => {
                record.options.push(option);
            },
            getOption: () => record.options.at(-1) ?? {},
            getDom: () => dom,
            on: () => {},
            off: () => {},
            dispatchAction: () => {},
            resize: () => {},
            isDisposed: () => disposed,
            dispose: () => {
                disposed = true;
            },
        };
    }
    return {charts, echartsModule: {init: (dom: unknown) => fakeChart(dom), registerMap: () => {}}};
});

/**
 * The system's «reduce motion» preference, off unless a case turns it on. Installed before the imports, one stable
 * object per query with `matches` read live: whoever holds on to the list, at import time or later, sees the change.
 */
const motion = vi.hoisted(() => {
    const state = {reduced: false};
    const lists = new Map<string, MediaQueryList>();
    window.matchMedia = (query: string): MediaQueryList => {
        let list = lists.get(query);
        if (!list) {
            list = Object.defineProperties(new EventTarget(), {
                media: {value: query},
                matches: {get: () => query === '(prefers-reduced-motion: reduce)' && state.reduced},
                onchange: {value: null, writable: true},
                addListener: {value: () => {}},
                removeListener: {value: () => {}},
            }) as MediaQueryList;
            lists.set(query, list);
        }
        return list;
    };
    return state;
});

vi.mock('echarts', () => echartsModule);

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: () => vi.fn(async () => undefined)}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));

import {fireEvent, render, screen, setupI18n} from '$test/component';
import {toolContractMap} from '$lib/api/tool-contract-map.generated';
import ProfileHarness from '../../__tests__/ProfileHarness.svelte';
import {PlannerDraft} from '../draft.svelte';
import {PAC_PLANNER_PROFILE} from '../profile';
import type {RunOutcome} from '../run.svelte';
import noroad from './__fixtures__/pac-noroad-100.json';
import topUp from './__fixtures__/pac-top-up-noroad.json';
import trappedOnly from './__fixtures__/pac-trapped-only.json';
import targetFirst from './__fixtures__/pac-target-first.json';
import weightedCash from './__fixtures__/pac-weighted-cash.json';
import {catalogCurrencyDigits, formatExactMoneyPlain, formatExactPercent} from '../format';
import type {PlannerExactMoney} from '../types';
import {get} from 'svelte/store';
import {t} from '$lib/i18n';
import en from '$lib/i18n/en.json';
import ResultView from './ResultView.svelte';

beforeAll(async () => {
    await setupI18n();
});

const contract = toolContractMap.pac_allocator['2.1.0'];

/** The figures of a run as the Tools API reports them; the result views show them, nothing is computed from them. */
const METRICS = {
    queue_wait_ms: 1,
    startup_ms: 240,
    input_validation_ms: 2,
    compute_ms: 51,
    output_validation_ms: 0,
    serialization_ms: 1,
    execution_ms: 850,
    cleanup_ms: 70,
    total_ms: 920,
};

/** What a case sets apart from a finished run: the view's own props, and the run's (`batch` is `null` after a pause). */
interface View {
    props?: Record<string, unknown>;
    batch?: {server_processing_ms: number} | null;
    /** The plan of another draft than the one on screen. */
    stale?: boolean;
}

function mounted(fixture: {request: unknown; result: unknown}, {props = {}, batch = {server_processing_ms: 925}, stale = false}: View = {}) {
    charts.length = 0;
    const draft = new PlannerDraft('EUR', '', PAC_PLANNER_PROFILE);
    const outcome = {
        kind: 'result',
        built: {
            request: fixture.request,
            resolved: contract.input.parse(fixture.request),
            ids: {routes: new Map(), funding: new Map(), capabilities: new Map(), provenance: new Map()},
            revision: 1,
            fingerprint: stale ? `${draft.fingerprint}-before` : draft.fingerprint,
            counts: {assets: 0, operativeBrokers: 0, buyRoutes: 0, fxPairs: 0},
        },
        result: contract.output.parse(fixture.result),
        metrics: METRICS,
        batch,
        executionId: null,
    } as unknown as RunOutcome;
    const handlers = {ongoto: vi.fn(), onedit: vi.fn(), oncalculate: vi.fn(), onretry: vi.fn(), ondiscard: vi.fn()};
    const childProps = {outcome, draft, apiVersion: '2.1.0', busy: false, ...handlers};
    const view = render(ProfileHarness, {props: {profile: PAC_PLANNER_PROFILE, child: ResultView, childProps: {...childProps, ...props}}});
    flushSync();
    return {
        handlers,
        /** The same plan, with other props: what the run publishes next. */
        async show(next: Record<string, unknown>): Promise<void> {
            await view.rerender({childProps: {...childProps, ...next}});
            flushSync();
            await tick();
        },
    };
}

describe('a ready PAC result renders', () => {
    it.each([
        ['a contribution with cash that has no road', noroad, 'ready_incumbent'],
        ['a top-up and the loss of cash with no road in one plan', topUp, 'ready_incumbent'],
        // SLIP-D3b: the PAC's own «no operation», all the cash selected with no road (R = 0, F = 2 000 €).
        ['nothing to invest: all the cash has no road', trappedOnly, 'ready_no_op'],
        ['a target on a cash', weightedCash, 'ready_incumbent'],
    ])('%s', async (_name, fixture, state) => {
        expect(() => mounted(fixture)).not.toThrow();
        const root = screen.getByTestId('pac-planner-result');
        expect(root.getAttribute('data-state')).toBe(state);
        const errors: unknown[] = [];
        const onError = (event: ErrorEvent) => errors.push(event.error);
        window.addEventListener('error', onError);
        try {
            await fireEvent.click(screen.getByTestId('pac-planner-result-toggle-all'));
            flushSync();
            await tick();
        } finally {
            window.removeEventListener('error', onError);
        }
        expect(errors).toEqual([]);
        expect(charts.some((chart) => chart.options.length > 0)).toBe(true);
        const sections = screen.getAllByTestId('pac-planner-result-section');
        expect(sections.length).toBeGreaterThan(1);
        expect(sections.map((section) => section.querySelector('[data-testid="pac-planner-result-section-toggle"]')?.getAttribute('aria-expanded'))).toEqual(sections.map(() => 'true'));
        expect(document.body.textContent ?? '').not.toContain('NaN');
    });
});

/**
 * SLIP-D3c of project 67 (the developer's principle of 03/12: the PAC as the Rebalancer): the PAC's allocation is the
 * Rebalancer's table. Its rows: the Assets, the cash entries with a limit, then the uninvested row's two parts. The shares
 * are on R; each Asset shows the formatter's own output for its published target and final share. A PAC cash row with no
 * target publishes its value and limits only: its shares, ideal value and gap read «—», and a line under the table says
 * such rows are not parts of the 100 %. One with a target (PN-CASSA) shows its figures as an Asset does, and needs no
 * line. «Today» has no column in the PAC (every Asset at 0 by construction).
 */
describe("the PAC allocation, the Rebalancer's table (SLIP-D3c)", () => {
    const column = (line: Element, id: string) => line.querySelector(`td[data-column-id="${id}"]`)?.textContent?.trim() ?? '';

    it.each([
        ['a contribution with cash that has no road', noroad],
        ['a top-up and the loss of cash with no road in one plan', topUp],
        ['«Target first»', targetFirst],
        ['nothing to invest: all the cash has no road', trappedOnly],
        ['a target on a cash', weightedCash],
    ])('%s', (_name, fixture) => {
        mounted(fixture);
        const table = screen.getByTestId('pac-planner-allocation-table');
        const solution = fixture.result.primary_solution;
        const ids = [...table.querySelectorAll('tbody tr[data-row-id]')].map((line) => line.getAttribute('data-row-id'));
        expect(ids).toEqual([...solution.asset_rows.map((row) => row.asset_id), ...solution.cash_rows.map((row) => `cash:${row.broker_id}:${row.currency}`), 'untargeted_cash', 'costs']);
        for (const row of solution.asset_rows) {
            const line = table.querySelector(`tbody tr[data-row-id="${row.asset_id}"]`) as Element;
            for (const [id, value] of [
                ['target', row.target_weight],
                ['final', row.final_weight],
            ] as const)
                expect(column(line, id), `${row.asset_id} ${id}`).toBe(formatExactPercent(value as Parameters<typeof formatExactPercent>[0]));
        }
        for (const row of solution.cash_rows) {
            const line = table.querySelector(`tbody tr[data-row-id="cash:${row.broker_id}:${row.currency}"]`) as Element;
            if ('target_weight' in row) {
                for (const [id, value] of [
                    ['target', row.target_weight],
                    ['final', row.final_weight],
                ] as const)
                    expect(column(line, id), `${row.broker_id} ${row.currency} ${id}`).toBe(formatExactPercent(value as Parameters<typeof formatExactPercent>[0]));
                for (const id of ['targetValue', 'residual']) expect(column(line, id), `${row.broker_id} ${row.currency} ${id}`).not.toBe('—');
            } else {
                for (const id of ['target', 'final', 'targetValue', 'residual']) expect(column(line, id), `${row.broker_id} ${row.currency} ${id}`).toBe('—');
            }
            // A limit the entry does not set is empty, as on an Asset row: «—» only marks a field the row does not publish.
            for (const id of ['minimum', 'maximum'] as const) if (row[id] === null) expect(column(line, id), `${row.broker_id} ${row.currency} ${id}`).toBe('');
        }
        expect(table.querySelector('td[data-column-id="beforeShare"], td[data-column-id="beforeValue"]')).toBeNull();
        expect(screen.queryAllByTestId('pac-planner-allocation-cash-note')).toHaveLength(solution.cash_rows.some((row) => !('target_weight' in row)) ? 1 : 0);
        expect(screen.queryByTestId('pac-planner-assets-table')).toBeNull();
        // The two parts have the PAC's own names (the coordinator, 03/12: one name, one number): «Free cash» as its chip,
        // «Costs of the base», never the Rebalancer's «Cash with no target» and «Costs and fees» of the tile.
        const catalogue = en as Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any
        const partName = (kind: string) => table.querySelector(`tbody tr[data-row-id="${kind}"] [data-kind="${kind}"]`)?.textContent?.trim();
        expect(partName('untargeted_cash')).toBe(catalogue.tools.pacAllocator.planner.result.kpi.parts.freeCash);
        expect(partName('costs')).toBe(catalogue.tools.pacAllocator.planner.result.allocation.costs);
        expect(partName('costs')).not.toBe(catalogue.tools.pacAllocator.planner.result.kpi.explicitCost);
        expect(document.body.textContent ?? '').not.toContain('NaN');
    });
});

/**
 * SLIP-D3 of project 67: the header's notes badge. It sat beside the PAC's old objective badges (`fixed_l2`, `shortfall`),
 * gone with A2b's cascade: the PAC lost it with them. It is shown whatever the objectives, with the published count.
 */
describe('the PAC header', () => {
    it.each([
        ['a contribution with cash that has no road', noroad],
        ['a top-up and the loss of cash with no road in one plan', topUp],
    ])('shows the notes badge: %s', (_name, fixture) => {
        mounted(fixture);
        const notes = screen.getAllByTestId('pac-planner-outcome-notes');
        expect(notes).toHaveLength(1);
        // PREMISE: these answers carry no note, so the badge is neutral; its tone follows the notes' severities.
        expect(fixture.result.issues).toEqual([]);
        expect(notes[0].getAttribute('data-tone')).toBe('neutral');
    });
});

describe('«Proof and timings» brings the proof into view', () => {
    it.each([
        ['smoothly', false, 'smooth'],
        ['at once when the system asks for less motion', true, 'auto'],
    ] as const)('%s', async (_name, reduced, behavior) => {
        motion.reduced = reduced;
        mounted(noroad);
        const scroll = vi.spyOn(Element.prototype, 'scrollIntoView');
        try {
            await fireEvent.click(screen.getByTestId('pac-planner-goto-proof'));

            await vi.waitFor(() => expect(scroll).toHaveBeenCalled());
            expect(scroll.mock.calls).toEqual([[{behavior, block: 'start'}]]);
            expect(scroll.mock.contexts[0]).toHaveAttribute('data-section', 'proof');
        } finally {
            scroll.mockRestore();
            motion.reduced = false;
        }
    });
});

/**
 * The pause of a search (lot PN-P3 of release 1.5), on the engine's answer `pac-top-up-noroad.json`, not proven, stopped
 * at the time limit here (the file untouched; the codec accepts it).
 */
describe('a plan whose search is paused', () => {
    const PAUSE = {answerWithinMs: 5 * 60_000};
    const open = {request: topUp.request, result: {...topUp.result, stop_reason: 'time_limit'}};
    const strip = () => screen.queryByTestId('pac-planner-pause');
    const closed = () => screen.queryByTestId('pac-planner-pause-closed');
    const heading = () => document.getElementById('pac-planner-result-title') as HTMLElement;
    const follows = (first: Element, second: Element) => (first.compareDocumentPosition(second) & Node.DOCUMENT_POSITION_FOLLOWING) !== 0;
    /** What a screen reader adds to a button's name: the text its `aria-describedby` points at. */
    const description = (id: string) =>
        (screen.getByTestId(id).getAttribute('aria-describedby') ?? '')
            .split(/\s+/)
            .map((ref) => document.getElementById(ref)?.textContent ?? '')
            .join(' ')
            .trim();

    it('shows the whole plan, the strip between the header and the plan, and says it is paused', async () => {
        const errors: unknown[] = [];
        const onError = (event: ErrorEvent) => errors.push(event.error);
        window.addEventListener('error', onError);
        try {
            const {handlers, show} = mounted(open, {props: {pause: PAUSE, round: 2}, batch: null});
            const root = screen.getByTestId('pac-planner-result');
            expect([root.dataset.paused, root.dataset.round, root.dataset.state]).toEqual(['true', '2', 'ready_incumbent']);
            expect(follows(heading(), strip() as Element)).toBe(true);
            expect(follows(strip() as Element, screen.getByTestId('pac-planner-allocation-table'))).toBe(true);
            // The two buttons of the header still act, and say that they close the pause.
            await fireEvent.click(screen.getByTestId('pac-planner-edit'));
            await fireEvent.click(screen.getByTestId('pac-planner-recalculate'));
            expect([handlers.onedit.mock.calls.length, handlers.oncalculate.mock.calls.length]).toEqual([1, 1]);
            const helps = ['pac-planner-edit', 'pac-planner-recalculate'].map(description);
            expect(helps.every((help) => help !== '')).toBe(true);
            expect(helps[0]).not.toBe(helps[1]);
            // Every section opens: the proof too, with no time of the whole request.
            await fireEvent.click(screen.getByTestId('pac-planner-result-toggle-all'));
            flushSync();
            await tick();
            expect(screen.getByTestId('tool-metrics-server_processing_ms').textContent).not.toMatch(/\d/);

            await show({pause: null});
            expect(root.dataset.paused).toBe('false');
            expect([strip(), closed()]).toEqual([null, null]);
            expect(['pac-planner-edit', 'pac-planner-recalculate'].map(description)).toEqual(['', '']);
        } finally {
            window.removeEventListener('error', onError);
        }
        expect(errors).toEqual([]);
    });

    it('its two buttons are the page’s', async () => {
        const [oncontinue, onaccept] = [vi.fn(), vi.fn()];
        mounted(open, {props: {pause: PAUSE, oncontinue, onaccept}});
        await fireEvent.click(screen.getByTestId('pac-planner-pause-continue'));
        await fireEvent.click(screen.getByTestId('pac-planner-pause-accept'));
        expect([oncontinue.mock.calls.length, onaccept.mock.calls.length]).toEqual([1, 1]);
    });

    it.each(['pac-planner-pause-accept', 'pac-planner-pause-continue'])('a pause that ends under the focus (%s) hands it to the plan’s title', async (id) => {
        const {show} = mounted(open, {props: {pause: PAUSE}});
        screen.getByTestId(id).focus();
        expect(document.activeElement).toBe(screen.getByTestId(id));
        await show({pause: null, closed: {reason: 'unanswered', answerWithinMs: PAUSE.answerWithinMs}});
        await vi.waitFor(() => expect(document.activeElement).toBe(heading()));
    });

    it('a pause that ends elsewhere leaves the focus where the user is', async () => {
        const {show} = mounted(open, {props: {pause: PAUSE}});
        const reading = screen.getByTestId('pac-planner-result-toggle-all');
        reading.focus();
        await show({pause: null, closed: {reason: 'unanswered', answerWithinMs: PAUSE.answerWithinMs}});
        expect(closed()?.dataset.reason).toBe('unanswered');
        await tick();
        expect(document.activeElement).toBe(reading);
    });

    it.each(['unanswered', 'yielded', 'replaced', 'memory', 'failed'])('closed by the server (%s): one line where the strip was, the plan below', (reason) => {
        mounted(open, {props: {closed: {reason, answerWithinMs: PAUSE.answerWithinMs}}});
        expect([strip(), closed()?.dataset.reason]).toEqual([null, reason]);
        expect(follows(heading(), closed() as Element)).toBe(true);
        expect(follows(closed() as Element, screen.getByTestId('pac-planner-allocation-table'))).toBe(true);
        expect(screen.getAllByTestId('pac-planner-pause-closed')).toHaveLength(1);
    });

    it('closed by a change of the draft: the reason comes first, then what the change means for the plan', () => {
        mounted(open, {props: {closed: {reason: 'configuration', answerWithinMs: PAUSE.answerWithinMs}}, stale: true});
        const banner = screen.getByTestId('pac-planner-stale');
        expect(screen.getByTestId('pac-planner-result').dataset.stale).toBe('true');
        expect(follows(closed() as Element, banner)).toBe(true);
        expect(follows(banner, heading())).toBe(true);
        expect(screen.getAllByTestId('pac-planner-pause-closed')).toHaveLength(1);
    });

    it('a search that never paused has neither the strip nor the line', () => {
        mounted(open);
        expect(screen.getByTestId('pac-planner-result').dataset.paused).toBe('false');
        expect([strip(), closed()]).toEqual([null, null]);
    });
});

/*
 * Plan §9.69 (release 1.5): the sentence under the cash table says «in total», so it reads the figure of the «Left in cash»
 * card (`plan_accounts.final_cash`), which counts the cash the plan cannot use too. `accounting.free_cash` leaves it out.
 */
describe('the cash left in total, under the cash table (plan §9.69)', () => {
    it.each([
        ['the cash has no road and nothing is invested', trappedOnly, true],
        ['part of the cash has no road', noroad, true],
        ['a target on a cash: no cash is out of reach', weightedCash, false],
    ])('%s', async (_name, fixture, differs) => {
        const solution = fixture.result.primary_solution;
        const digits = catalogCurrencyDigits(fixture.result.catalogs.currencies);
        const money = (amount: unknown) => formatExactMoneyPlain(amount as PlannerExactMoney, {digits});
        const total = money(solution.plan_accounts.final_cash);
        // PREMISE: whether the plan has cash it cannot use, the case where the two published figures part.
        expect(total !== money(solution.accounting.free_cash)).toBe(differs);
        mounted(fixture);
        await fireEvent.click(screen.getByTestId('pac-planner-result-toggle-all'));
        flushSync();
        await tick();
        expect(screen.getByTestId('pac-planner-ledger-free-cash').textContent?.trim()).toBe(get(t)('tools.pacAllocator.planner.result.ledger.freeCash', {values: {amount: total}}));
    });
});
