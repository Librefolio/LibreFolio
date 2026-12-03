// @vitest-environment jsdom
/**
 * A ready PAC result renders (SLIP-D of project 67): the guard of the PAC's result view now that its rows are the
 * Rebalancer's (lot A2b: `asset_rows` are `RebalancerAssetPlanRow`, the `exposure_rows` still the PAC's own).
 *
 * The fixtures are engine answers, never edited (generator: the notes folder's `67-D-gen_pac_result_fixtures.py`, on the
 * requests of `test_pac_planner_slip.py`):
 *   - `pac-noroad-100.json`: a contribution of 100 € with cash that has no road (`slip-noroad-max`), the loss of the cash
 *     that cannot reach its targets (`trapped_loss`);
 *   - `pac-top-up-noroad.json`: the same family with a rounding top-up of 0.01 € in the same plan, the free cash at −0.01 €;
 *   - `pac-trapped-only.json`: all the cash selected has no road, R = 0: a proven «no operation» (SLIP-D3b).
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
import {formatExactPercent} from '../format';
import ResultView from './ResultView.svelte';

beforeAll(async () => {
    await setupI18n();
});

const contract = toolContractMap.pac_allocator['2.0.0'];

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
    resources: {memory: {mode: 'process_tree_observed', limit_bytes: 1073741824, peak_observed_bytes: 90406912}},
    worker_exit_code: null,
};

function mounted(fixture: {request: unknown; result: unknown}): void {
    charts.length = 0;
    const draft = new PlannerDraft('EUR', '', PAC_PLANNER_PROFILE);
    const outcome = {
        kind: 'result',
        built: {
            request: fixture.request,
            resolved: contract.input.parse(fixture.request),
            ids: {routes: new Map(), funding: new Map(), capabilities: new Map(), provenance: new Map()},
            revision: 1,
            fingerprint: draft.fingerprint,
            counts: {assets: 0, operativeBrokers: 0, buyRoutes: 0, fxPairs: 0},
        },
        result: contract.output.parse(fixture.result),
        metrics: METRICS,
        batch: {server_processing_ms: 925},
        executionId: null,
    } as unknown as RunOutcome;
    const handlers = {ongoto: vi.fn(), onedit: vi.fn(), oncalculate: vi.fn(), onretry: vi.fn(), ondiscard: vi.fn()};
    render(ProfileHarness, {props: {profile: PAC_PLANNER_PROFILE, child: ResultView, childProps: {outcome, draft, apiVersion: '2.0.0', busy: false, ...handlers}}});
    flushSync();
}

describe('a ready PAC result renders', () => {
    it.each([
        ['a contribution with cash that has no road', noroad, 'ready_incumbent'],
        ['a top-up and the loss of cash with no road in one plan', topUp, 'ready_incumbent'],
        // SLIP-D3b: the PAC's own «no operation», all the cash selected with no road (R = 0, F = 2 000 €).
        ['nothing to invest: all the cash has no road', trappedOnly, 'ready_no_op'],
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
 * The PAC's Asset rows are the Rebalancer's since lot A2b: their weights are plain numbers, no longer «available or not».
 * Each row shows the formatter's own output for its published ideal and final weights, in their own columns.
 */
describe('the PAC Asset table', () => {
    it.each([
        ['a contribution with cash that has no road', noroad],
        ['a top-up and the loss of cash with no road in one plan', topUp],
    ])('shows each published weight: %s', (_name, fixture) => {
        mounted(fixture);
        const rows = fixture.result.primary_solution.asset_rows;
        for (const row of rows) {
            const cell = document.querySelector(`[data-testid="pac-planner-assets-row"][data-asset="${row.asset_id}"]`);
            const line = cell?.closest('tr');
            expect(line, row.asset_id).toBeTruthy();
            for (const [column, value] of [
                ['target', row.target_weight],
                ['final', row.final_weight],
            ] as const) {
                const shown = line!.querySelector(`td[data-column-id="${column}"]`)?.textContent ?? '';
                expect(shown, `${row.asset_id} ${column}`).toContain(formatExactPercent(value as Parameters<typeof formatExactPercent>[0]));
            }
        }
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
