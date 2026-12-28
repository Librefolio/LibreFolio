// @vitest-environment jsdom
/**
 * The Cash step of the PAC: the cards of the money to invest, what «All» writes, when the amount is refused, what a new
 * contribution is called and what a removal takes with it.
 *
 * The draft is filled as the step's own sources fill it; the copy from the Brokers is `BrokerScopeCopyDialog.test.ts`,
 * the Rebalancer's line with no money `LiquidityStep.rebalancer.test.ts`. Driven through test ids; the only texts
 * compared are the ones the step writes into the draft.
 */
import {flushSync} from 'svelte';
import {get} from 'svelte/store';
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: () => vi.fn(async () => undefined)}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));
vi.mock('../scope', () => ({
    loadCopyScope: vi.fn(async () => []),
    selectableIds: () => [],
}));

import {t} from '$lib/i18n';
import {cleanup, fireEvent, render, screen, setupI18n, within} from '$test/component';
import {applyLiquidityCopy, newCopyRecord} from '../copies';
import {liquidityEntryKey, PlannerDraft} from '../draft.svelte';
import type {PlannerSource, SourceCash} from '../source';
import LiquidityStep from './LiquidityStep.svelte';

const COPIED_KEY = 'cash:broker:7:EUR';

beforeAll(async () => {
    await setupI18n();
});

afterEach(cleanup);

/** A draft holding the euro cash of an owned Broker, read with `custody` available. */
function withCopiedCash(custody = '100'): PlannerDraft {
    const draft = new PlannerDraft('EUR', 'proportional');
    const cash: SourceCash = {cash_id: COPIED_KEY, broker_id: 'broker:7', currency: 'EUR', custody_amount: custody, ownership_share: '1', economic_amount: custody, provenance_id: 'p:cash'};
    const source: PlannerSource = {
        asOf: draft.data.asOf,
        targetCurrency: 'EUR',
        generatedAt: '2026-09-16T10:00:00Z',
        provenance: [],
        assets: [],
        brokers: [{broker_id: 'broker:7', source_broker_id: 7, name: 'Broker probe', icon_url: null, access_role: 'OWNER', ownership_share: '1', observed_currencies: ['EUR'], active: true, operating_profile_status: 'not_available', operating_profile: null, provenance_id: 'p:broker'}],
        holdings: [],
        cash: [cash],
        prices: [],
        classifications: [],
        fxQuotes: [],
        currentDistribution: null,
        issues: [],
    };
    applyLiquidityCopy(draft, source, newCopyRecord(draft, 'liquidity', source), [7]);
    return draft;
}

const ID = (suffix: string) => `pac-planner-${suffix}`;

function mount(draft: PlannerDraft = new PlannerDraft('EUR', 'proportional')) {
    render(LiquidityStep, {props: {draft, accountGeneration: 0}});
    flushSync();
    return draft;
}

async function click(testid: string): Promise<void> {
    await fireEvent.click(screen.getByTestId(testid));
    flushSync();
}

const cashCards = () => screen.queryAllByTestId(ID('cash'));
const contributionCards = () => screen.queryAllByTestId(ID('contribution'));
const selectedInput = () => screen.getByTestId(ID('cash-selected')) as HTMLInputElement;
const labelOf = (n: number) => get(t)('tools.pacAllocator.planner.contribution.defaultLabel', {values: {n: String(n)}});

describe('the sources', () => {
    it('with no money yet, says so; a source added takes that place', async () => {
        mount();
        expect(screen.getByTestId(ID('liquidity-empty'))).toBeInTheDocument();

        await click(ID('contribution-add'));

        expect(screen.queryByTestId(ID('liquidity-empty'))).toBeNull();
        expect(contributionCards()).toHaveLength(1);
    });

    it('a contribution starts in the valuation currency, with the first free number as its name', async () => {
        const draft = mount(new PlannerDraft('CHF', 'proportional'));
        await click(ID('contribution-add'));
        await click(ID('contribution-add'));
        expect(draft.data.contributions.map((item) => [item.label, item.currency])).toEqual([
            [labelOf(1), 'CHF'],
            [labelOf(2), 'CHF'],
        ]);

        draft.removeContribution(draft.data.contributions[0].key);
        flushSync();
        await click(ID('contribution-add'));

        expect(draft.data.contributions.map((item) => item.label)).toEqual([labelOf(2), labelOf(3)]);
    });

    it('the Broker copy waits for a valuation currency', () => {
        mount(new PlannerDraft('', 'proportional'));

        expect(screen.getByTestId(ID('liquidity-copy-open'))).toBeDisabled();
        expect(screen.getByTestId(ID('copy-needs-currency'))).toBeInTheDocument();
    });

    it.each<[string, string, string]>([
        ['the Broker copy', 'liquidity-copy-open', 'liquidity-copy-body'],
        ['the external account form', 'manual-account-open', 'manual-account-name'],
    ])('opens %s', async (_case, button, opened) => {
        mount();
        expect(screen.queryByTestId(ID('copy-needs-currency'))).toBeNull();
        expect(screen.queryByTestId(ID(opened))).toBeNull();

        await click(ID(button));

        expect(screen.getByTestId(ID(opened))).toBeInTheDocument();
    });

    it('lists the cards in the order of the draft', () => {
        const draft = withCopiedCash();
        draft.addContribution('EUR', 'Saving probe');
        draft.reorderLiquidity([liquidityEntryKey('contribution', draft.data.contributions[0].key)]);

        mount(draft);

        const cards = [...screen.getByTestId(ID('liquidity')).querySelectorAll('[data-cash-key], [data-contribution-key]')].map((card) => card.getAttribute('data-cash-key') ?? card.getAttribute('data-contribution-key'));
        expect(cards).toEqual([draft.data.contributions[0].key, COPIED_KEY]);
    });
});

describe('a cash card', () => {
    it('a copied one shows the balance read; a typed one asks for name and balance', () => {
        const draft = withCopiedCash();
        draft.addManualAccount({name: 'Bank probe', currency: 'EUR', available: '50', selected: ''});

        mount(draft);

        const [copied, typed] = cashCards();
        expect([copied.getAttribute('data-origin'), typed.getAttribute('data-origin')]).toEqual(['copied', 'manual']);
        expect(within(copied).getByTestId(ID('cash-available'))).toBeInTheDocument();
        expect(within(copied).queryByTestId(ID('cash-declared'))).toBeNull();
        expect((within(typed).getByTestId(ID('cash-declared')) as HTMLInputElement).value).toBe('50');
        expect((within(typed).getByTestId(ID('cash-name')) as HTMLInputElement).value).toBe('Bank probe');
    });

    it('«All» writes the whole balance into the amount to use', async () => {
        const draft = withCopiedCash('100.50');
        draft.cashRow(COPIED_KEY)!.selected = '1';
        mount(draft);

        await click(ID('cash-use-all'));

        expect(draft.cashRow(COPIED_KEY)!.selected).toBe('100.5');
        expect(selectedInput().value).toBe('100.5');
    });

    it.each<[string, string]>([
        ['nothing', '0'],
        ['an overdraft', '-5'],
        ['a balance not typed yet', ''],
    ])('«All» is off with %s to use', (_case, available) => {
        const draft = new PlannerDraft('EUR', 'proportional');
        draft.addManualAccount({name: 'Bank probe', currency: 'EUR', available, selected: ''});

        mount(draft);

        expect(screen.getByTestId(ID('cash-use-all'))).toBeDisabled();
    });

    it.each<[string, string, boolean]>([
        ['more than the balance', '100.01', true],
        ['the whole balance', '100', false],
    ])('refuses an amount to use of %s: %s', async (_case, typed, refused) => {
        mount(withCopiedCash());

        await fireEvent.input(selectedInput(), {target: {value: typed}});
        flushSync();

        expect(screen.queryByTestId(ID('cash-exceeds')) !== null).toBe(refused);
    });
});

describe('a removal', () => {
    const confirm = () => click('confirm-modal-confirm');

    /** An operative Broker fed by the copied cash, a typed account and a contribution. */
    function funded() {
        const draft = withCopiedCash();
        const broker = draft.addManualBroker('Second probe').key;
        const account = draft.addManualAccount({name: 'Bank probe', currency: 'EUR', available: '50', selected: '50'});
        draft.addContribution('EUR', 'Saving probe');
        const sources = () =>
            draft
                .broker(broker)!
                .funding.map((item) => (item.source.kind === 'cash' ? item.source.cashKey : item.source.contributionKey))
                .sort();
        const contribution = draft.data.contributions[0].key;
        expect(sources(), 'every source feeds the Broker before the removal').toEqual([COPIED_KEY, account.key, contribution].sort());
        return {draft, account, contribution, sources};
    }

    it('asks first, and «Cancel» keeps the card', async () => {
        const {draft, sources} = funded();
        const before = sources();
        mount(draft);

        await fireEvent.click(within(cashCards()[0]).getByTestId(ID('cash-remove')));
        flushSync();
        expect(screen.getByTestId(ID('liquidity-removal'))).toBeInTheDocument();
        expect(cashCards(), 'nothing removed before the answer').toHaveLength(2);

        await click('confirm-modal-cancel');

        expect(cashCards()).toHaveLength(2);
        expect(sources()).toEqual(before);
    });

    it('of a copied cash row takes the row and its transfers, and keeps its Broker', async () => {
        const {draft, account, contribution, sources} = funded();
        mount(draft);

        await fireEvent.click(within(cashCards()[0]).getByTestId(ID('cash-remove')));
        flushSync();
        await confirm();

        expect(draft.data.cash.map((row) => row.key)).toEqual([account.key]);
        expect(sources()).toEqual([account.key, contribution].sort());
        expect(draft.broker('broker:7')).toBeDefined();
    });

    it('of an external account takes the account itself, its cash and its transfers', async () => {
        const {draft, account, contribution, sources} = funded();
        mount(draft);

        await fireEvent.click(within(cashCards()[1]).getByTestId(ID('cash-remove')));
        flushSync();
        await confirm();

        expect(draft.broker(account.brokerKey)).toBeUndefined();
        expect(draft.data.cash.map((row) => row.key)).toEqual([COPIED_KEY]);
        expect(sources()).toEqual([COPIED_KEY, contribution].sort());
    });

    it('of a contribution takes its transfers', async () => {
        const {draft, account, sources} = funded();
        mount(draft);

        await click(ID('contribution-remove'));
        await confirm();

        expect(draft.data.contributions).toEqual([]);
        expect(sources()).toEqual([COPIED_KEY, account.key].sort());
    });
});
