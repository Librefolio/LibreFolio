/**
 * The two plans of the public demo (`scripts/demo/plans.mjs`): after «Calculate» every visitor sees them, whatever the draft.
 * The app refuses an answer with another contract's fingerprint, so an old plan would leave both Tools with an error.
 */
import {mkdtempSync, rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {afterEach, beforeEach, describe, expect, it} from 'vitest';
import {checkPlans, toolFingerprints} from '../../../../scripts/demo/plans.mjs';
import {openSection, readRecording} from '../../../../scripts/demo/recording.mjs';
import type {DemoRequest, Json} from './demoKey';
import {readQuestion} from './demoQuestion';

const FRAME = {recordedOn: '2027-02-11', periods: []};
const TOOLS = {pac_allocator: 'p1', portfolio_rebalancer: 'r1'};
const PAC = [{kind: 'buy'}, {kind: 'buy'}];
const REBALANCER = [...PAC, {kind: 'sell'}];

let folder: string;
beforeEach(() => (folder = mkdtempSync(path.join(tmpdir(), 'lf-plans-'))));
afterEach(() => rmSync(folder, {recursive: true, force: true}));

const plan = (orders: Json[], proof = 'optimal_proven') => ({operation: 'plan', result_state: 'ready_incumbent', proof: {kind: proof}, primary_solution: {order_rows: orders}});
const PREVIEW = {operation: 'preview', result_state: 'preview_ready'};
type One = [tool: string, fingerprint: string, result: Json, status?: string];
const GOOD: One[] = [
    ['pac_allocator', 'p1', plan(PAC)],
    ['pac_allocator', 'p1', PREVIEW],
    ['portfolio_rebalancer', 'r1', plan(REBALANCER)],
    ['portfolio_rebalancer', 'r1', PREVIEW],
];

function check(all: One[], catalog = TOOLS): void {
    const section = openSection(folder, {...FRAME, api: 'abc', version: 'v1', database: `${FRAME.recordedOn}T10:00:00`, whole: (ask: DemoRequest) => ask.body});
    const keep = (request: DemoRequest, answer: unknown) => section.keep(readQuestion(request, FRAME).pieces[0], answer, 'backend');
    keep({method: 'GET', url: '/api/v1/tools/catalog', body: null}, {items: Object.entries(catalog).map(([tool_code, schema_fingerprint]) => ({tool_code, schema_fingerprint}))});
    for (const [tool_code, schema_fingerprint, result, status = 'success'] of all) {
        const identity = {tool_code, schema_fingerprint, correlation_id: 'a'};
        keep({method: 'POST', url: '/api/v1/tools/compute', body: {request_id: 'r', items: [{...identity, parameters: {operation: result.operation}}]}}, {results: [{...identity, status, result}]});
    }
    section.close();
    checkPlans(readRecording([folder]), TOOLS);
}
const but = (index: number, one: One) => GOOD.map((good, at) => (at === index ? one : good));

describe('the plans of the demo', () => {
    it('are a proven plan and its preview for each Tool', () => {
        expect(() => check(GOOD)).not.toThrow();
    });

    it('stop everything when one was recorded with another contract than the build has', () => {
        expect(() => check(but(0, ['pac_allocator', 'old', plan(PAC)]))).toThrow(/pac_allocator.*contract/);
        expect(() => check(but(3, ['portfolio_rebalancer', 'old', PREVIEW]))).toThrow(/portfolio_rebalancer.*contract/);
        expect(() => check(GOOD, {...TOOLS, pac_allocator: 'old'})).toThrow(/catalogue.*pac_allocator/);
    });

    it('stop everything when one is missing or failed', () => {
        for (const index of GOOD.keys()) expect(() => check(GOOD.filter((_one, at) => at !== index))).toThrow(/no (plan|preview)/);
        expect(() => check(but(0, ['pac_allocator', 'p1', plan(PAC), 'failed']))).toThrow(/no plan/);
    });

    it('stop everything when the plan is not the best proven, or shows too little', () => {
        expect(() => check(but(0, ['pac_allocator', 'p1', plan(PAC, 'not_proven')]))).toThrow(/not_proven/);
        expect(() => check(but(0, ['pac_allocator', 'p1', plan([{kind: 'buy'}])]))).toThrow(/two purchases/);
        expect(() => check(but(2, ['portfolio_rebalancer', 'r1', plan(PAC)]))).toThrow(/sale/);
    });
});

it('the fingerprints of the build come from the contracts it was made with', () => {
    const text = JSON.stringify({'x-librefolio-tools': {tools: [{toolCode: 'pac_allocator', schemaFingerprint: 'p1'}]}});
    expect(toolFingerprints(text)).toEqual({pac_allocator: 'p1'});
});
