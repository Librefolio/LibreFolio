// @vitest-environment jsdom
/**
 * BackendTimingBar — the colour of each phase (round 5, D4), component test.
 *
 * The phases are a series of their own, one family of colour each: six hues, each on the role of a kind the app already
 * has, and the two greys that are no phase of the calculation. They are no states, so none takes a state's role: a garnet
 * «Output validation» is not an error. Read on the drawn segments, and on their legend entries: the two never differ.
 *
 * Registered in `scripts/test_runner/_frontend_utility.py`, `front_component_unit` (action `component-unit`).
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: () => vi.fn(async () => undefined)}),
}));

import {cleanup, render, screen, setupI18n} from '$test/component';
import {PAC_PLANNER_PROFILE, testId} from '../profile';
import BackendTimingBar from './BackendTimingBar.svelte';

/** Every phase measured, and 100 ms of the total that none of them holds. */
const METRICS = {
    queue_wait_ms: 10,
    startup_ms: 240,
    input_validation_ms: 20,
    compute_ms: 500,
    serialization_ms: 30,
    output_validation_ms: 40,
    cleanup_ms: 60,
    execution_ms: 890,
    total_ms: 1000,
};

/** The phases in the order they run, each with the fill of its family. */
const FILLS = {
    queue_wait_ms: 'bg-lf-muted',
    startup_ms: 'bg-lf-cat-etf',
    input_validation_ms: 'bg-lf-cat-stock',
    compute_ms: 'bg-lf-cat-fund',
    serialization_ms: 'bg-lf-cat-crypto',
    output_validation_ms: 'bg-lf-kind-garnet',
    cleanup_ms: 'bg-lf-cat-commodity',
    unattributed: 'bg-lf-neutral',
};

/** The background roles among an element's classes. */
const fillOf = (element: Element): string => [...element.classList].filter((name) => /^(?:dark:)?bg-/.test(name)).join(' ');

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => cleanup());

describe('BackendTimingBar — one role per phase', () => {
    it('the segments, in order, and the legend beside them', () => {
        render(BackendTimingBar, {props: {metrics: METRICS}});

        const segments = screen.getAllByTestId(testId('timing-segment', PAC_PLANNER_PROFILE));
        expect(segments.map((segment) => [segment.dataset.segment, fillOf(segment)])).toEqual(Object.entries(FILLS));

        const entries = screen.getAllByTestId(testId('timing-item', PAC_PLANNER_PROFILE));
        expect(entries.map((entry) => [entry.dataset.segment, fillOf(entry.firstElementChild as Element)])).toEqual(Object.entries(FILLS));
    });
});
