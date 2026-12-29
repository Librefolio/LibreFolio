// @vitest-environment jsdom
/**
 * The risk laboratory over the demo's `fetch`: it opens with a selection nobody recorded.
 *
 * The panel, its stores and the API client are the app's; only the address they reach is replaced, as the demo's first
 * script does. The recording is made here by the panel itself, open on the first selection; then the same panel is opened
 * on another one. The answers of the first come back, cut to the assets chosen, with the bar's notice, and the page shows no
 * failure. With the recording of a wider set too, the chosen assets it holds have their rows. All ids and figures are
 * invented.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

// jsdom has no canvas.
vi.mock('echarts', () => ({init: (dom: unknown) => ({setOption: () => {}, getOption: () => ({}), getDom: () => dom, on: () => {}, off: () => {}, dispatchAction: () => {}, resize: () => {}, isDisposed: () => false, dispose: () => {}}), registerMap: () => {}}));

import {AxiosError, AxiosHeaders, type AxiosAdapter} from 'axios';
import {cleanup, render, screen, setupI18n, waitFor} from '$test/component';
import {axiosInstance} from '$lib/api';
import AssetSetRiskPanel from '$lib/features/risk/AssetSetRiskPanel.svelte';
import {writePersistedSelection} from '$lib/features/risk/assetSetSelection';
import {invalidateRisk} from '$lib/features/risk/riskStore.svelte';
import {transitionClientSession} from '$lib/stores/app/clientSession';
import {createDemoBackend} from './demoBackend';
import type {DemoNotice} from './demoNotice';
import {readQuestion, type DemoFrame} from './demoQuestion';

const FRAME: DemoFrame = {recordedOn: '2027-02-11', periods: [{name: '1Y', start: '2026-02-11'}]};
const ASSETS = [1, 2, 3, 4].map((id) => ({id, display_name: `Invented fund ${id}`, currency: 'EUR'}));
/** The set the page opens with, and the wide one the recorder asks besides. */
const RECORDED_SET = [1, 2, 3];
const WIDE_SET = [1, 2, 3, 4];

interface Asked {
    asset_ids?: number[];
    scope?: {asset_ids: number[]};
    analytics?: Array<{instance_id: string; analytic_code: string}>;
}

const OUTPUTS: Record<string, (ids: number[]) => unknown> = {
    correlation: (asset_ids) => ({kind: 'matrix', asset_ids, cells: asset_ids.flatMap((row) => asset_ids.map((column) => ({row_asset_id: row, column_asset_id: column, value: row === column ? 1 : 0.4, status: 'ok', observations: 250, coverage: 1})))}),
    asset_set_var: (ids) => ({kind: 'var_cvar_set', confidence_level: 0.95, observations: 250, items: ids.map((asset_id) => ({asset_id, value_at_risk: 0.02, conditional_value_at_risk: 0.03}))}),
    asset_set_kpi: (ids) => ({kind: 'kpi_set', drawdown_confidence_level: 0.95, items: ids.map((asset_id) => ({asset_id, volatility: 0.2, max_drawdown: -0.2, max_drawdown_duration_days: 90, sharpe: 0.6, sortino: 0.9}))}),
    asset_set_drawdown: (ids) => ({
        kind: 'drawdown_set',
        return_basis: 'price_only',
        items: ids.map((asset_id) => ({asset_id, current_drawdown: -0.05, current_peak_date: '2026-11-02', current_drawdown_duration_days: 101, maximum_drawdown: -0.2, maximum_drawdown_recovery_status: 'open', maximum_drawdown_duration_days: 101, remaining_to_peak_ratio: 0.05})),
    }),
    asset_set_risk_return: (ids) => ({kind: 'risk_return_set', items: ids.map((asset_id) => ({asset_id, volatility: 0.2, expected_annual_return: 0.07}))}),
};

/** The live app's answers, for the recording. */
const LIVE: Record<string, (body: Asked) => unknown> = {
    'GET /api/v1/risk/catalog': () => ({items: Object.keys(OUTPUTS).map((analytic_code) => ({analytic_code, supported_scopes: ['asset_set'], supported_modes: ['historical']}))}),
    'GET /api/v1/risk/scenario-catalog': () => ({items: [], geography_groups: [], warnings: []}),
    'POST /api/v1/risk/eligibility': ({asset_ids}) => ({items: asset_ids?.map((asset_id) => ({asset_id, level: 'eligible', reasons: [], first_quote: '2020-01-02', last_quote: FRAME.recordedOn, quotes_in_period: 250})), min_quotes: 20, stale_days: 7}),
    'POST /api/v1/risk/query': ({scope, analytics}) => ({items: analytics?.map(({instance_id, analytic_code}) => ({instance_id, analytic_code, status: 'ok', output: OUTPUTS[analytic_code](scope!.asset_ids)}))}),
};

const liveOf = (method: string | undefined, url: string) => LIVE[`${method} ${url.split('?')[0]}`];
/** The catalogues the panel reads too are not what these tests are about: nobody has them, live or recorded. */
const notHere = () => Response.json({detail: 'not here'}, {status: 404});

/** The app's requests, sent to a `fetch`: what replacing `XMLHttpRequest` does in the browser. */
function reach(backend: typeof fetch): void {
    const adapter: AxiosAdapter = async (config) => {
        const response = await backend(axiosInstance.getUri(config), {method: config.method?.toUpperCase(), body: config.data});
        const text = await response.text();
        const answer = {data: text, status: response.status, statusText: '', headers: new AxiosHeaders(), config};
        if (response.ok) return answer;
        throw new AxiosError(`Request failed with status code ${response.status}`, AxiosError.ERR_BAD_REQUEST, config, null, answer);
    };
    axiosInstance.defaults.adapter = adapter;
}

const stored = new Map<string, string>();
let account = 100;

async function openPanel(selection: number[]): Promise<void> {
    transitionClientSession(++account);
    invalidateRisk();
    writePersistedSelection(selection);
    render(AssetSetRiskPanel, {props: {assets: ASSETS, dateStart: FRAME.periods[0].start, dateEnd: FRAME.recordedOn, targetCurrency: 'EUR'}});
    await waitFor(() => expect(screen.getByTestId('risk-selected-count').getAttribute('data-selected')).toBe(String(selection.length)), {timeout: 5_000});
    await waitFor(() => expect(screen.getByTestId('risk-correlation-content').getAttribute('data-busy')).toBe('false'), {timeout: 5_000});
}

/** The recording the panel makes when it opens on a selection, added to what is recorded already. */
async function record(selection: number[], files: Record<string, unknown> = {}, answers: Record<string, string> = {}) {
    reach(async (input, init) => {
        const url = String(input);
        const body = typeof init?.body === 'string' ? JSON.parse(init.body) : null;
        const live = liveOf(init?.method, url);
        if (!live) return notHere();
        const answer = live(body);
        const {pieces} = readQuestion({method: init!.method!, url, body}, FRAME);
        for (const piece of pieces) {
            const name = `${Object.keys(files).length}.json`;
            files[name] = piece.keep(live(piece.ask.body as Asked));
            answers[piece.key] = name;
        }
        return Response.json(answer);
    });
    await openPanel(selection);
    cleanup();
    return {files, answers};
}

beforeAll(async () => {
    await setupI18n('en');
});
beforeEach(() => {
    stored.clear();
    vi.stubGlobal('localStorage', {getItem: (key: string) => stored.get(key) ?? null, setItem: (key: string, value: string) => void stored.set(key, value), removeItem: (key: string) => void stored.delete(key)});
});
afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
});

describe('the laboratory', () => {
    /** The panel on a selection, over the recordings of the sets, the opening one first. */
    async function openDemo(selection: number[], sets: number[][] = [RECORDED_SET]) {
        const {files, answers} = await record(sets[0]);
        for (const set of sets.slice(1)) await record(set, files, answers);
        const told: Array<DemoNotice | null> = [];
        const backend = createDemoBackend({
            manifest: {recordedOn: FRAME.recordedOn, periods: [...FRAME.periods], answers},
            visitorToday: '2027-06-01',
            origin: 'https://demo.example',
            nativeFetch: async (input) => Response.json(files[String(input)]),
            filesPath: '',
            onNotice: (notice) => told.push(notice),
        });
        reach(async (input, init) => (liveOf(init?.method, String(input)) ? backend.fetch(input, init) : notHere()));
        await openPanel(selection);
        return {log: backend.log, told};
    }
    const measured = (figure: string) => screen.getAllByTestId(`risk-asset-set-l1-${figure}`).map((cell) => cell.getAttribute('data-measured'));
    const matrix = () => screen.getByTestId('risk-correlation-heatmap').getAttribute('data-asset-order')!.split(',').map(Number).toSorted();
    const failures = () => ['risk-correlation-error', 'risk-correlation-empty', 'risk-asset-set-l1-error', 'risk-asset-set-l3-error', 'risk-asset-set-empty', 'risk-eligibility-failed'].filter((id) => screen.queryByTestId(id));

    it('opens on the recorded selection with nothing to tell', async () => {
        const {told} = await openDemo(RECORDED_SET);
        await waitFor(() => expect(measured('badDay')).toEqual(['true', 'true', 'true']));
        expect(failures()).toEqual([]);
        expect(told).toEqual([]);
    });

    it('opens on another selection with the recorded figures of the assets chosen, and says they are an example', async () => {
        const {told, log} = await openDemo([2, 3, 4]);
        await waitFor(() => expect(matrix()).toEqual([2, 3]));
        for (const figure of ['badDay', 'worstFall']) await waitFor(() => expect(measured(figure).toSorted(), figure).toEqual(['false', 'true', 'true']));
        expect(failures()).toEqual([]);
        expect(told.at(-1)).toEqual({kind: 'example'});
        const questions = log.filter(({url}) => url === '/api/v1/risk/query');
        expect(questions.length).toBeGreaterThan(0);
        expect(questions.every(({outcome}) => outcome === 'nearest')).toBe(true);
    });

    it('has the row of every asset chosen that the wide recording holds, and no other', async () => {
        const {told} = await openDemo([2, 4], [RECORDED_SET, WIDE_SET]);
        await waitFor(() => expect(matrix()).toEqual([2, 4]));
        for (const figure of ['badDay', 'worstFall']) await waitFor(() => expect(measured(figure), figure).toEqual(['true', 'true']));
        expect(failures()).toEqual([]);
        expect(told.at(-1)).toEqual({kind: 'example'});
    });
});
