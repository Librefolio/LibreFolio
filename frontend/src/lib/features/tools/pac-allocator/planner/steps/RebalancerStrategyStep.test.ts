// @vitest-environment jsdom
/**
 * The Rebalancer's Strategy step (F3a of project 67, step 10b; M29–M33, decisioni-REB §7.3).
 *
 * Two strategies as cards: «Invest only» chosen by default, «Invest and sell» to choose (F3b). The target fidelity as five cards (M29): the three levels («Balanced» the default, with
 * its badge), «Target first», «Custom». «Custom» has one field, in euros, inside its card: the most the user accepts to
 * spend for the reference row; the preview class turns them into the draft's λ on the preview's total, at once on current
 * numbers (R1-F (b) of project 67; the draft keeps λ, never the euros). Empty, zero or negative: an error on the field and
 * a local problem of the step. Without the preview's total (one that cannot be counted yet) the field is off. The table
 * «Maximum acceptable cost» sits under the choices.
 * Both choices are `ChoiceCards` (G6-3): native radios, one group each; a choice is made on its radio. Nothing reads
 * translated text.
 */
import {flushSync, tick} from 'svelte';
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: () => vi.fn(async () => undefined)}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));

import {cleanup, fireEvent, render, screen, setupI18n, within} from '$test/component';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import ProfileHarness from '../../__tests__/ProfileHarness.svelte';
import {PlannerDraft} from '../draft.svelte';
import {defaultPolicy} from '../policies';
import {PlannerPreview, type PreviewReady} from '../preview.svelte';
import {PAC_PLANNER_PROFILE, REBALANCER_PLANNER_PROFILE} from '../profile';
import {localProblems} from '../request';
import {rebalancerStrategyName} from '../strategyText';
import RebalancerStrategyStep from './RebalancerStrategyStep.svelte';

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => {
    cleanup();
    setPrivacyEnabled(false);
});

const money = (value: string) => ({value: {kind: 'finite_decimal' as const, value}, currency: 'EUR'});
const number = (value: string) => ({kind: 'finite_decimal' as const, value});

/** A ready preview on 20 000 €: the reference row is 1 000 €, and λ 0.6 accepts 60 € for it. */
function ready(): PreviewReady {
    return {
        operation: 'preview',
        result_state: 'preview_ready',
        availability: 'ready',
        valuation_currency: 'EUR',
        total: money('20000'),
        issues: [],
        limit_problems: [],
        items: [],
        fidelity_level_weights: {cost_aware: number('0.25'), balanced: number('1'), faithful: number('4')},
    };
}

function setup(numbers: PreviewReady | null = ready(), state: PlannerPreview['state'] = 'ready') {
    const draft = new PlannerDraft('EUR', defaultPolicy(REBALANCER_PLANNER_PROFILE), REBALANCER_PLANNER_PROFILE);
    const preview = new PlannerPreview({call: vi.fn(), blocked: () => false});
    preview.state = state;
    preview.numbers = numbers;
    preview.reason = numbers ? null : 'allocation.price_missing';
    const sent = vi.spyOn(preview, 'setCustomEuros').mockImplementation(() => {});
    render(ProfileHarness, {props: {profile: REBALANCER_PLANNER_PROFILE, child: RebalancerStrategyStep, childProps: {draft, preview}}});
    flushSync();
    return {draft, preview, sent};
}

function choice(name: string): HTMLElement {
    const found = screen.getAllByTestId('rebalancer-planner-fidelity-choice').find((card) => card.getAttribute('data-choice') === name);
    if (!found) throw new Error(`no fidelity choice ${name}`);
    return found;
}

/** A choice is made on its card's radio. */
function pick(name: string): Promise<boolean> {
    return fireEvent.click(within(choice(name)).getByTestId('rebalancer-planner-fidelity-choice-radio'));
}

function chooseCustom(): Promise<boolean> {
    return pick('custom');
}

describe('the Rebalancer Strategy step', () => {
    it('«Invest only» is the strategy by default; «Invest and sell» can be chosen, and left again (F3b)', async () => {
        const {draft} = setup();
        const cards = screen.getAllByTestId('rebalancer-planner-strategy-card');
        const chosen = () => cards.map((card) => [card.getAttribute('data-strategy'), card.getAttribute('data-selected')]);
        const radio = (card: HTMLElement) => within(card).getByTestId('rebalancer-planner-strategy-radio') as HTMLInputElement;
        expect(chosen()).toEqual([
            ['invest_only', 'true'],
            ['invest_and_sell', 'false'],
        ]);
        expect(radio(cards[1]).disabled).toBe(false);
        expect(cards[1].getAttribute('data-disabled')).toBe('false');
        expect(screen.queryByTestId('rebalancer-planner-strategies-badge'), 'nothing is «coming soon»').toBeNull();

        await fireEvent.click(radio(cards[1]));
        flushSync();
        expect(draft.data.policy).toBe('invest_and_sell');
        expect(draft.selling).toBe(true);
        expect(chosen()).toEqual([
            ['invest_only', 'false'],
            ['invest_and_sell', 'true'],
        ]);

        await fireEvent.click(radio(cards[0]));
        flushSync();
        expect(draft.data.policy).toBe('invest_only');
        expect(draft.selling).toBe(false);
    });

    it('the Review and the side panel name both strategies: never the contract code', () => {
        const named = (policy: string) => rebalancerStrategyName((key) => key, policy);
        expect(['invest_only', 'invest_and_sell'].map(named)).toEqual(['tools.portfolioRebalancer.planner.strategy.investOnly', 'tools.portfolioRebalancer.planner.strategy.investAndSell']);
    });

    it('with no money, choosing «Invest and sell» answers the step: it can sell in order to buy (PN §9.8)', async () => {
        const {draft} = setup();
        const stops = () => localProblems(draft).filter((problem) => problem.key.endsWith('noLiquidityInvestOnly'));
        expect(stops()).toHaveLength(1);

        await fireEvent.click(within(screen.getAllByTestId('rebalancer-planner-strategy-card')[1]).getByTestId('rebalancer-planner-strategy-radio'));
        flushSync();

        expect(stops()).toHaveLength(0);
    });

    it('five fidelity choices, «Balanced» the default with its badge; a choice goes to the draft', async () => {
        const {draft} = setup();
        expect(screen.getAllByTestId('rebalancer-planner-fidelity-choice').map((card) => card.getAttribute('data-choice'))).toEqual(['cost_aware', 'balanced', 'faithful', 'target_first', 'custom']);
        expect(choice('balanced').getAttribute('data-selected')).toBe('true');
        expect(choice('balanced').querySelector('[data-testid="rebalancer-planner-fidelity-choices-default"]')).not.toBeNull();
        // One radio group: the arrow keys move the choice (M6).
        const radios = screen.getAllByTestId('rebalancer-planner-fidelity-choice-radio') as HTMLInputElement[];
        expect(new Set(radios.map((radio) => radio.name)).size).toBe(1);
        expect(radios.map((radio) => radio.checked)).toEqual([false, true, false, false, false]);
        expect(choice('target_first').querySelector('[data-tone="warning"]')).not.toBeNull();

        await pick('faithful');
        expect(draft.data.fidelity).toEqual({kind: 'level', level: 'faithful'});
        await pick('target_first');
        expect(draft.data.fidelity).toEqual({kind: 'target_first'});
        expect(choice('target_first').getAttribute('data-selected')).toBe('true');
    });

    it('«Custom»: the euros go to the preview class; empty or zero is an error on the field and a problem of the step', async () => {
        const {draft, sent} = setup();
        await chooseCustom();
        expect(draft.data.fidelity).toEqual({kind: 'custom', lambda: ''});
        const field = screen.getByTestId('rebalancer-planner-fidelity-custom-input') as HTMLInputElement;
        expect(field.disabled).toBe(false);
        // The field sits in «Custom»'s card, outside its radio's label; its unit in the project's form (G6-5).
        expect(field.closest('label')).toBeNull();
        expect(field.closest('[data-testid="rebalancer-planner-fidelity-choice"]')).toBe(choice('custom'));
        expect(screen.getByTestId('rebalancer-planner-fidelity-custom-unit').getAttribute('data-currency')).toBe('EUR');

        await fireEvent.input(field, {target: {value: '60'}});
        expect(sent).toHaveBeenLastCalledWith(draft, '60');
        expect(screen.queryByTestId('rebalancer-planner-fidelity-custom-error')).toBeNull();

        await fireEvent.input(field, {target: {value: '0'}});
        expect(screen.getByTestId('rebalancer-planner-fidelity-custom-error')).toBeTruthy();
        expect(draft.data.fidelity).toEqual({kind: 'custom', lambda: ''});
        expect(localProblems(draft).map((problem) => `${problem.step}:${problem.key}`)).toContain('strategy:fidelityCustomMissing');
    });

    it("typing new euros clears the draft's λ until they are converted; a cleared field drops the euros waiting", async () => {
        const draft = new PlannerDraft('EUR', defaultPolicy(REBALANCER_PLANNER_PROFILE), REBALANCER_PLANNER_PROFILE);
        draft.data.fidelity = {kind: 'custom', lambda: '0.6'};
        const preview = new PlannerPreview({call: vi.fn(), blocked: () => false});
        preview.state = 'ready';
        preview.numbers = ready();
        const sent = vi.spyOn(preview, 'setCustomEuros').mockImplementation(() => {});
        render(ProfileHarness, {props: {profile: REBALANCER_PLANNER_PROFILE, child: RebalancerStrategyStep, childProps: {draft, preview}}});
        flushSync();
        const field = screen.getByTestId('rebalancer-planner-fidelity-custom-input') as HTMLInputElement;

        // The λ of 60 must not travel with 600 on screen.
        await fireEvent.input(field, {target: {value: '600'}});
        expect(draft.data.fidelity).toEqual({kind: 'custom', lambda: ''});
        expect(sent).toHaveBeenLastCalledWith(draft, '600');

        await fireEvent.input(field, {target: {value: ''}});
        expect(sent).toHaveBeenLastCalledWith(draft, '');
        expect(draft.data.fidelity).toEqual({kind: 'custom', lambda: ''});
    });

    it('«Custom» with a λ shows its euros on the preview total; the table is under the choices', () => {
        const draft = new PlannerDraft('EUR', defaultPolicy(REBALANCER_PLANNER_PROFILE), REBALANCER_PLANNER_PROFILE);
        draft.data.fidelity = {kind: 'custom', lambda: '0.6'};
        const preview = new PlannerPreview({call: vi.fn(), blocked: () => false});
        preview.state = 'ready';
        preview.numbers = ready();
        render(ProfileHarness, {props: {profile: REBALANCER_PLANNER_PROFILE, child: RebalancerStrategyStep, childProps: {draft, preview}}});
        flushSync();
        expect((screen.getByTestId('rebalancer-planner-fidelity-custom-input') as HTMLInputElement).value).toBe('60');
        expect(screen.getByTestId('rebalancer-planner-fidelity')).toBeTruthy();
        expect(localProblems(draft).map((problem) => problem.key)).not.toContain('fidelityCustomMissing');
    });

    it('a figure typed on current numbers is λ at once: the field keeps the figure, the column shows it (R1-F b)', async () => {
        const draft = new PlannerDraft('EUR', defaultPolicy(REBALANCER_PLANNER_PROFILE), REBALANCER_PLANNER_PROFILE);
        const preview = new PlannerPreview({call: vi.fn(), blocked: () => false});
        preview.state = 'ready';
        preview.numbers = ready();
        render(ProfileHarness, {props: {profile: REBALANCER_PLANNER_PROFILE, child: RebalancerStrategyStep, childProps: {draft, preview}}});
        flushSync();
        await chooseCustom();
        const field = screen.getByTestId('rebalancer-planner-fidelity-custom-input') as HTMLInputElement;
        await fireEvent.input(field, {target: {value: '80'}});
        flushSync();
        // 80·20 000/(2·1 000²) = 0.8.
        expect(draft.data.fidelity).toEqual({kind: 'custom', lambda: '0.8'});
        expect(field.value).toBe('80');
        const custom = screen.getAllByTestId('rebalancer-planner-fidelity-cell').filter((cell) => cell.getAttribute('data-level') === 'custom');
        expect(custom).toHaveLength(4);
        expect(localProblems(draft).map((problem) => problem.key)).not.toContain('fidelityCustomMissing');
    });

    describe('the «Custom» column stays for comparison once another choice is made (TL-1)', () => {
        function mountOn(draft: PlannerDraft, preview: PlannerPreview) {
            const view = render(ProfileHarness, {props: {profile: REBALANCER_PLANNER_PROFILE, child: RebalancerStrategyStep, childProps: {draft, preview}}});
            flushSync();
            return view;
        }

        function customCells(): HTMLElement[] {
            return screen.getAllByTestId('rebalancer-planner-fidelity-cell').filter((cell) => cell.getAttribute('data-level') === 'custom');
        }

        async function typedThenBalanced() {
            const draft = new PlannerDraft('EUR', defaultPolicy(REBALANCER_PLANNER_PROFILE), REBALANCER_PLANNER_PROFILE);
            const preview = new PlannerPreview({call: vi.fn(), blocked: () => false});
            preview.state = 'ready';
            preview.numbers = ready();
            const view = mountOn(draft, preview);
            await chooseCustom();
            await fireEvent.input(screen.getByTestId('rebalancer-planner-fidelity-custom-input'), {target: {value: '80'}});
            flushSync();
            const fingerprints = [draft.fingerprint, draft.previewFingerprint];
            await pick('balanced');
            flushSync();
            return {draft, preview, view, fingerprints};
        }

        it('a figure typed, then «Balanced»: the column keeps its figures, not highlighted; the plan reads «Balanced»', async () => {
            const {draft} = await typedThenBalanced();
            expect(draft.data.fidelity).toEqual({kind: 'level', level: 'balanced'});
            // 2·0.8·d²/20 000 on the rows 200, 500, 1 000, 2 000: 3.2, 20, 80, 320.
            expect(customCells()).toHaveLength(4);
            expect(customCells().map((cell) => cell.getAttribute('data-highlight'))).toEqual(['false', 'false', 'false', 'false']);
        });

        it('the figure remembered moves no fingerprint: a result does not go stale, the preview asks nothing', async () => {
            const {draft, fingerprints} = await typedThenBalanced();
            const level = new PlannerDraft('EUR', defaultPolicy(REBALANCER_PLANNER_PROFILE), REBALANCER_PLANNER_PROFILE);
            level.data.fidelity = {kind: 'level', level: 'balanced'};
            // The same facts and «Balanced», with or without a figure remembered: the same keys.
            expect([draft.fingerprint, draft.previewFingerprint]).toEqual([level.fingerprint, level.previewFingerprint]);
            expect(draft.previewFingerprint).toBe(fingerprints[1]);
        });

        it('back to «Custom»: the figure is there again, and λ with it', async () => {
            const {draft} = await typedThenBalanced();
            await chooseCustom();
            flushSync();
            expect(draft.data.fidelity).toEqual({kind: 'custom', lambda: '0.8'});
            expect((screen.getByTestId('rebalancer-planner-fidelity-custom-input') as HTMLInputElement).value).toBe('80');
            expect(customCells().map((cell) => cell.getAttribute('data-highlight'))).toEqual(['true', 'true', 'true', 'true']);
        });

        it('leaving the step and coming back: the column is still there, and «Custom» gives the figure back', async () => {
            const {draft, preview, view} = await typedThenBalanced();
            view.unmount();
            mountOn(draft, preview);
            expect(customCells()).toHaveLength(4);
            expect(customCells().map((cell) => cell.getAttribute('data-highlight'))).toEqual(['false', 'false', 'false', 'false']);
            await chooseCustom();
            flushSync();
            expect(draft.data.fidelity).toEqual({kind: 'custom', lambda: '0.8'});
            expect((screen.getByTestId('rebalancer-planner-fidelity-custom-input') as HTMLInputElement).value).toBe('80');
        });

        it('a «Custom» λ that came from elsewhere is remembered too when another choice is made (a guard)', async () => {
            const draft = new PlannerDraft('EUR', defaultPolicy(REBALANCER_PLANNER_PROFILE), REBALANCER_PLANNER_PROFILE);
            draft.data.fidelity = {kind: 'custom', lambda: '0.6'};
            const preview = new PlannerPreview({call: vi.fn(), blocked: () => false});
            preview.state = 'ready';
            preview.numbers = ready();
            mountOn(draft, preview);
            expect(draft.customLambdaMemory).toBe('');
            await pick('balanced');
            flushSync();
            expect(draft.customLambdaMemory).toBe('0.6');
            expect(customCells().map((cell) => cell.getAttribute('data-highlight'))).toEqual(['false', 'false', 'false', 'false']);
        });

        it('never a figure: no column, whatever the choice', async () => {
            const {draft} = setup();
            await chooseCustom();
            await pick('faithful');
            flushSync();
            expect(draft.data.fidelity).toEqual({kind: 'level', level: 'faithful'});
            expect(screen.getAllByTestId('rebalancer-planner-fidelity-cell').filter((cell) => cell.getAttribute('data-level') === 'custom')).toEqual([]);
        });

        it('a cleared field forgets the figure: another choice then shows no column', async () => {
            const draft = new PlannerDraft('EUR', defaultPolicy(REBALANCER_PLANNER_PROFILE), REBALANCER_PLANNER_PROFILE);
            const preview = new PlannerPreview({call: vi.fn(), blocked: () => false});
            preview.state = 'ready';
            preview.numbers = ready();
            mountOn(draft, preview);
            await chooseCustom();
            const field = screen.getByTestId('rebalancer-planner-fidelity-custom-input');
            await fireEvent.input(field, {target: {value: '80'}});
            await fireEvent.input(field, {target: {value: ''}});
            await pick('balanced');
            flushSync();
            expect(customCells()).toEqual([]);
        });
    });

    // R2 (the developer, 23/12): «Personalizzata» steps with the arrows, faster when held, and the table follows at once.
    describe('the arrows on the «Custom» field', () => {
        function mountAt(lambda: string) {
            const draft = new PlannerDraft('EUR', defaultPolicy(REBALANCER_PLANNER_PROFILE), REBALANCER_PLANNER_PROFILE);
            draft.data.fidelity = {kind: 'custom', lambda};
            const call = vi.fn();
            const preview = new PlannerPreview({call, blocked: () => false});
            preview.state = 'ready';
            preview.numbers = ready();
            render(ProfileHarness, {props: {profile: REBALANCER_PLANNER_PROFILE, child: RebalancerStrategyStep, childProps: {draft, preview}}});
            flushSync();
            return {draft, call, field: screen.getByTestId('rebalancer-planner-fidelity-custom-input') as HTMLInputElement};
        }

        const press = async (field: HTMLElement, key: string, repeats = 0) => {
            await fireEvent.keyDown(field, {key});
            for (let index = 0; index < repeats; index += 1) await fireEvent.keyDown(field, {key, repeat: true});
            await fireEvent.keyUp(field, {key});
            flushSync();
        };

        it('one arrow is one euro, λ follows at once and no call is made', async () => {
            const {draft, call, field} = mountAt('0.6');
            await press(field, 'ArrowUp');
            expect(field.value).toBe('61');
            expect(draft.data.fidelity).toEqual({kind: 'custom', lambda: '0.61'});
            expect(call).not.toHaveBeenCalled();
        });

        it('a held arrow speeds up', async () => {
            const {draft, field} = mountAt('0.6');
            await press(field, 'ArrowUp', 40);
            // 60 + 41 single steps would be 101.
            expect(Number(field.value)).toBeGreaterThan(101);
            expect(draft.data.fidelity.kind === 'custom' && Number(draft.data.fidelity.lambda)).toBeCloseTo(Number(field.value) / 100, 10);
        });

        it('going down stops before zero; a figure below one is still typed by hand', async () => {
            const {field} = mountAt('0.01');
            expect(field.value).toBe('1');
            await press(field, 'ArrowDown', 5);
            expect(field.value).toBe('1');

            await fireEvent.input(field, {target: {value: '0.5'}});
            flushSync();
            expect(field.getAttribute('aria-invalid')).toBe('false');
            await press(field, 'ArrowDown');
            expect(field.value).toBe('0.5');
            await press(field, 'ArrowUp');
            expect(field.value).toBe('1.5');
        });

        it('a typed minus stays a mistake, never its figure', async () => {
            const {draft, field} = mountAt('0.6');
            await fireEvent.input(field, {target: {value: '-5'}});
            flushSync();
            expect(field.value).toBe('-5');
            expect(field.getAttribute('aria-invalid')).toBe('true');
            expect(screen.getByTestId('rebalancer-planner-fidelity-custom-error')).toBeTruthy();
            expect(draft.data.fidelity).toEqual({kind: 'custom', lambda: ''});
        });

        it('the same figure written another way, then tidied on leaving, keeps its λ', async () => {
            const {draft, field} = mountAt('0.6');
            await fireEvent.input(field, {target: {value: '60.'}});
            flushSync();
            expect(draft.data.fidelity).toEqual({kind: 'custom', lambda: '0.6'});
            await fireEvent.blur(field);
            flushSync();
            expect(field.value).toBe('60');
            expect(draft.data.fidelity).toEqual({kind: 'custom', lambda: '0.6'});
        });
    });

    it('without the preview total (one that cannot be counted yet) the «Custom» field is off', async () => {
        setup(null, 'error');
        await chooseCustom();
        expect((screen.getByTestId('rebalancer-planner-fidelity-custom-input') as HTMLInputElement).disabled).toBe(true);
        expect(screen.getByTestId('rebalancer-planner-fidelity-reason')).toBeTruthy();
    });

    it('in privacy mode the «Custom» figures are masked, the field gives way to its mask; back again when privacy is off', async () => {
        const draft = new PlannerDraft('EUR', defaultPolicy(REBALANCER_PLANNER_PROFILE), REBALANCER_PLANNER_PROFILE);
        draft.data.fidelity = {kind: 'custom', lambda: '0.6'};
        const preview = new PlannerPreview({call: vi.fn(), blocked: () => false});
        preview.state = 'ready';
        preview.numbers = ready();
        render(ProfileHarness, {props: {profile: REBALANCER_PLANNER_PROFILE, child: RebalancerStrategyStep, childProps: {draft, preview}}});
        flushSync();
        const card = () => choice('custom');

        setPrivacyEnabled(true);
        flushSync();
        await tick();
        expect(screen.queryByTestId('rebalancer-planner-fidelity-custom-input')).toBeNull();
        expect(screen.getByTestId('rebalancer-planner-fidelity-custom-masked').textContent).toContain(PRIVACY_PLACEHOLDER);
        // The reference row's figure in the sentence is masked too.
        expect(card().textContent).not.toMatch(/1[.,]?000/);

        setPrivacyEnabled(false);
        flushSync();
        await tick();
        expect((screen.getByTestId('rebalancer-planner-fidelity-custom-input') as HTMLInputElement).value).toBe('60');
        expect(card().textContent).toMatch(/1[.,]?000/);
    });
});

/** The PAC's ready preview: its total is R, the cash a route can bring to a purchase (SLIP-C of project 67). */
function pacReady(total: string): PreviewReady {
    return {...ready(), total: money(total), items: undefined};
}

function setupPac(numbers: PreviewReady | null) {
    const draft = new PlannerDraft('EUR', defaultPolicy(PAC_PLANNER_PROFILE), PAC_PLANNER_PROFILE);
    const preview = new PlannerPreview({call: vi.fn(), blocked: () => false});
    preview.state = 'ready';
    preview.numbers = numbers;
    vi.spyOn(preview, 'setCustomEuros').mockImplementation(() => {});
    render(ProfileHarness, {props: {profile: PAC_PLANNER_PROFILE, child: RebalancerStrategyStep, childProps: {draft, preview}}});
    flushSync();
    return {draft, preview};
}

describe("the PAC's Strategy step (SLIP-C of project 67: the developer's S1, «come il Ribilanciatore»)", () => {
    it('its contract strategy, chosen; no «Invest and sell», a PAC has nothing to sell', () => {
        const {draft} = setupPac(pacReady('5000'));
        const cards = screen.getAllByTestId('pac-planner-strategy-card');
        expect(cards.map((card) => [card.getAttribute('data-strategy'), card.getAttribute('data-selected')])).toEqual([['proportional', 'true']]);
        expect(draft.data.policy).toBe('proportional');
    });

    it("the five fidelity choices, «Balanced» the default; a choice goes to the PAC's draft", async () => {
        const {draft} = setupPac(pacReady('5000'));
        expect(screen.getAllByTestId('pac-planner-fidelity-choice').map((card) => card.getAttribute('data-choice'))).toEqual(['cost_aware', 'balanced', 'faithful', 'target_first', 'custom']);
        const faithful = screen.getAllByTestId('pac-planner-fidelity-choice').find((card) => card.getAttribute('data-choice') === 'faithful') as HTMLElement;
        await fireEvent.click(within(faithful).getByTestId('pac-planner-fidelity-choice-radio'));
        expect(draft.data.fidelity).toEqual({kind: 'level', level: 'faithful'});
    });

    it('the table «Maximum acceptable cost» on R, the total of its preview', () => {
        setupPac(pacReady('5000'));
        // Four rows around the round reference nearest to 5 % of 5 000 € (100 €): 20, 50, 100 and 200 €.
        const misplaced = screen.getAllByTestId('pac-planner-fidelity-cell').filter((cell) => cell.getAttribute('data-level') === 'misplaced');
        expect(misplaced.map((cell) => cell.getAttribute('data-row'))).toEqual(['0', '1', '2', '3']);
        expect(screen.queryByTestId('pac-planner-fidelity-reason')).toBeNull();
    });

    it('R = 0: no table, and a line says why; the «Custom» field is off', async () => {
        setupPac(pacReady('0'));
        expect(screen.queryAllByTestId('pac-planner-fidelity-cell')).toEqual([]);
        expect(screen.getByTestId('pac-planner-fidelity-reason').getAttribute('data-reason')).toBe('no_total');
        const custom = screen.getAllByTestId('pac-planner-fidelity-choice').find((card) => card.getAttribute('data-choice') === 'custom') as HTMLElement;
        await fireEvent.click(within(custom).getByTestId('pac-planner-fidelity-choice-radio'));
        expect((screen.getByTestId('pac-planner-fidelity-custom-input') as HTMLInputElement).disabled).toBe(true);
    });
});
