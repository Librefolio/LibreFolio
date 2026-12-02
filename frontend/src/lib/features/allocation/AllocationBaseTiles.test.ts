// @vitest-environment jsdom
/**
 * AllocationBaseTiles — the three boxes (Vitest + jsdom): every number is the backend's, amounts are masked under privacy
 * (and shown again when it is turned off), percentages never are.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it} from 'vitest';
import {cleanup, render, screen, setupI18n, waitFor, within} from '$test/component';
import {TWEEN_HYDRATION_CONTEXT} from '$lib/components/ui/TweenedValue.svelte';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import AllocationBaseTiles from './AllocationBaseTiles.svelte';
import {makeView} from './allocation.fixture';

beforeAll(async () => {
    await setupI18n();
});
beforeEach(() => setPrivacyEnabled(false));
afterEach(() => {
    cleanup();
    setPrivacyEnabled(false);
});

const text = (id: string) => screen.getByTestId(id).textContent ?? '';

/**
 * Mounted under the context the page sets once it holds a report (`setTweenHydration`): the amounts and the share are
 * tweened (ANIM 1b) and start at their value, so a read right after mounting sees them.
 */
function renderTiles(props: {view: ReturnType<typeof makeView>; testId: string}) {
    return render(AllocationBaseTiles, {props, context: new Map([[TWEEN_HYDRATION_CONTEXT, () => true]])});
}

describe('the base box', () => {
    it('shows the base, its share of the portfolio and the bar', () => {
        renderTiles({view: makeView(), testId: 't'});
        expect(text('t-base-amount')).toContain('36');
        expect(text('t-base-share')).toContain('46');
        expect(text('t-base-share'), 'the net worth, as the backend gave it').toContain('80');
        expect(screen.getByTestId('t-base-bar')).toHaveAttribute('data-share', '46.10');
    });

    it('a missing share (base at or below zero) draws an empty bar and no percentage', () => {
        renderTiles({view: makeView({base_share_of_portfolio: null}), testId: 't'});
        expect(screen.getByTestId('t-base-bar')).toHaveAttribute('data-share', '');
        expect(text('t-base-share')).not.toContain('%');
        expect(screen.getByTestId('t-base-bar').firstElementChild).toHaveStyle({width: '0%'});
    });
});

describe('the outside and excluded boxes', () => {
    it('lists every class left outside, none summed into an «others»', () => {
        renderTiles({view: makeView(), testId: 't'});
        const classes = screen.getAllByTestId('t-outside-class').map((el) => el.getAttribute('data-class'));
        expect(classes).toEqual(['BOND', 'FUND', 'Liquidity', 'CRYPTO', 'COMMODITY']);
    });

    it('says «nothing» when the filter leaves nothing out', () => {
        renderTiles({view: makeView({outside: {amount: '0.00', by_class: []}}), testId: 't'});
        expect(screen.queryAllByTestId('t-outside-class')).toHaveLength(0);
    });

    it('lists the excluded buckets and assets by name, and a fixed row only with an amount', () => {
        const view = makeView({
            excluded: {
                amount: '9000.00',
                by_bucket: [{key: 'Unknown', amount: '4120.00'}],
                by_asset: [{asset_id: 2, amount: '4000.00'}],
                unattributable: [
                    {reason: 'in_transit', amount: '0.00'},
                    {reason: 'no_country', amount: '880.00'},
                ],
            },
        });
        renderTiles({view, testId: 't'});
        expect(screen.getByTestId('t-excluded-bucket')).toHaveAttribute('data-key', 'Unknown');
        expect(within(screen.getByTestId('t-excluded-asset')).getByText(/Apple Inc\./)).toBeInTheDocument();
        const fixed = screen.getAllByTestId('t-excluded-unattributable').map((el) => el.getAttribute('data-reason'));
        expect(fixed, 'a zero row is not drawn').toEqual(['no_country']);
    });
});

describe('privacy', () => {
    it('masks every amount and keeps the percentages, in both directions, in place', async () => {
        renderTiles({view: makeView(), testId: 't'});
        const everyAmount = () => ['t-base-amount', 't-outside-amount', 't-excluded-amount'].map(text);
        for (const shown of everyAmount()) expect(shown).not.toContain(PRIVACY_PLACEHOLDER);

        setPrivacyEnabled(true);
        await Promise.resolve();
        for (const shown of everyAmount()) expect(shown).toContain(PRIVACY_PLACEHOLDER);
        expect(text('t-base-amount')).not.toContain('36');
        expect(text('t-base-share'), 'the percentage stays').toContain('46');
        expect(text('t-base-share'), 'the net worth in the line is an amount: masked').toContain(PRIVACY_PLACEHOLDER);
        expect(screen.getAllByTestId('t-outside-class')[0].textContent).toContain(PRIVACY_PLACEHOLDER);

        setPrivacyEnabled(false);
        await Promise.resolve();
        for (const shown of everyAmount()) expect(shown).not.toContain(PRIVACY_PLACEHOLDER);
        expect(text('t-base-amount')).toContain('36');
    });
});

/**
 * ANIM 1b (01/12/2026, the developer's «every number of the dashboard»): after a refresh or a filter change the figures
 * of the boxes move from the value on screen to the new one instead of jumping — the base, its share, the net worth, what
 * stays outside and what is excluded, with their rows. Right after the change no animation frame has run: a figure that
 * already reads its new value jumped. The new values are read from a fresh mount of the new answer, so the test assumes
 * no format.
 */
describe('after a new answer every figure moves, none jumps (ANIM)', () => {
    const IDS = ['t-base-amount', 't-base-share', 't-outside-amount', 't-excluded-amount', 't-compact'];
    const read = () => Object.fromEntries([...IDS.map((id) => [id, text(id)]), ['outside-class', screen.getAllByTestId('t-outside-class')[0].textContent ?? '']]);
    const AFTER = makeView({
        portfolio_total: '90000.00',
        base: '50000.00',
        base_share_of_portfolio: '55.55',
        outside: {...makeView().outside, amount: '30000.00', by_class: makeView().outside.by_class.map((row, index) => (index === 0 ? {...row, amount: '12345.00'} : row))},
        excluded: {...makeView().excluded, amount: '10000.00'},
    });

    it('the base, its share, the net worth, the outside and the excluded amounts move to their new values', async () => {
        renderTiles({view: AFTER, testId: 't'});
        const after = read();
        cleanup();

        const {rerender} = renderTiles({view: makeView(), testId: 't'});
        const before = read();
        for (const id of Object.keys(before)) expect(before[id], `control: ${id} differs between the two answers`).not.toBe(after[id]);

        await rerender({view: AFTER, testId: 't'});

        expect(read(), 'a figure jumped to its new value: no animation').toEqual(before);
        await waitFor(() => expect(read()).toEqual(after), {timeout: 3000});
    });
});

/**
 * ANIM 1c (02/12/2026): a figure that moves keeps the width of its digits (`tabular-nums`), so while it counts it does not
 * shake, nor push the words beside it.
 */
describe('the moving figures keep their width (ANIM)', () => {
    it.each(['base-amount', 'base-share', 'outside-amount', 'excluded-amount'])('%s has tabular digits', (id) => {
        renderTiles({view: makeView(), testId: 't'});
        expect(screen.getByTestId(`t-${id}`)).toHaveClass('tabular-nums');
    });
});
