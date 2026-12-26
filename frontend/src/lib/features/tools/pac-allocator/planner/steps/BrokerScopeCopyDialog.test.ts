// @vitest-environment jsdom
/**
 * «Choose existing Brokers» and «Copy cash from Brokers»: which Brokers are read, which are offered, and what ticking
 * one and copying adds to the plan.
 *
 * The Broker scope answers two owned Brokers and one the user only views; the allocation source answers them as the
 * backend serialises them: Broker 7 with euro and dollar cash, Broker 8 with euro cash of which half is the user's.
 * The dialog only adds: what the plan already has is neither offered nor touched. A list that cannot be read is
 * `brokerListFailure.test.ts`. Driven through test ids, never a translated sentence.
 */
import {flushSync} from 'svelte';
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const allocationSource = vi.hoisted(() => vi.fn());
const scopeList = vi.hoisted(() => vi.fn());

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: (_target, key) => (key === 'get_portfolio_allocation_source_api_v1_portfolio_allocation_source_post' ? allocationSource : vi.fn(async () => undefined))}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));
vi.mock('../scope', () => ({
    loadCopyScope: scopeList,
    selectableIds: (scope: {id: number; selectable: boolean}[]) => scope.filter((broker) => broker.selectable).map((broker) => broker.id),
}));

import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {getClientSessionGeneration, transitionClientSession} from '$lib/stores/app/clientSession';
import {PlannerDraft} from '../draft.svelte';
import {formatPlannerMoneyPlain} from '../format';
import BrokerScopeCopyDialog from './BrokerScopeCopyDialog.svelte';

const GENERATED = '2026-11-14T09:30:00Z';
type Kind = 'brokers' | 'liquidity';
const PREFIX: Record<Kind, string> = {brokers: 'pac-planner-broker-copy', liquidity: 'pac-planner-liquidity-copy'};

const scoped = (id: number, role: 'OWNER' | 'VIEWER' = 'OWNER') => ({id, name: `Broker ${id}`, role, share: null, active: true, selectable: role === 'OWNER', iconUrl: null, portalIconUrl: null, pluginCode: null});

/** The snapshot of the Brokers asked for, as the backend answers it. `euroAt7` is what Broker 7 holds in euro. */
function response(brokerIds: number[], euroAt7 = '100') {
    const cash = (id: number, currency: string, amount: string, share: string, economic: string) => ({cash_id: `cash:broker:${id}:${currency}`, broker_id: `broker:${id}`, currency, custody_amount: amount, ownership_share: share, economic_amount: economic, provenance_id: 'source:broker'});
    return {
        snapshot: {as_of: '2026-11-14', target_currency: 'EUR', generated_at: GENERATED},
        provenance: [{provenance_id: 'source:broker', kind: 'domain_copy', domain: 'broker', source_ref: 'brokers', source_label: null, captured_at: GENERATED}],
        assets: [],
        brokers: brokerIds.map((id) => ({
            broker_id: `broker:${id}`,
            source_broker_id: id,
            name: `Broker ${id}`,
            icon_url: null,
            portal_url: null,
            default_import_plugin: null,
            access_role: 'OWNER',
            ownership_share: id === 8 ? '0.5' : '1',
            observed_currencies: id === 7 ? ['EUR', 'USD'] : [],
            active: true,
            operating_profile_status: 'not_available',
            operating_profile: null,
            provenance_id: 'source:broker',
        })),
        holdings: [],
        cash_balances: [cash(7, 'EUR', euroAt7, '1', euroAt7), cash(7, 'USD', '50', '1', '50'), cash(8, 'EUR', '30', '0.5', '15')].filter((row) => brokerIds.includes(Number(row.broker_id.split(':')[1]))),
        prices: [],
        classifications: [],
        fx_quotes: [],
        current_distribution: null,
        issues: [],
    };
}

beforeAll(async () => {
    await setupI18n();
});

let nextUser = 700;

beforeEach(() => {
    scopeList.mockReset();
    scopeList.mockResolvedValue([scoped(7), scoped(8), scoped(9, 'VIEWER')]);
    allocationSource.mockReset();
    allocationSource.mockImplementation(async (request: {broker_ids: number[]}) => response(request.broker_ids));
    transitionClientSession(++nextUser);
});

afterEach(() => cleanup());

async function open(kind: Kind, draft: PlannerDraft = new PlannerDraft('EUR', 'proportional')) {
    const prefix = PREFIX[kind];
    const onclose = vi.fn();
    const oncopied = vi.fn();
    render(BrokerScopeCopyDialog, {props: {kind, draft, accountGeneration: getClientSessionGeneration(), onclose, oncopied}});
    await waitFor(() => expect(screen.queryByTestId(`${prefix}-loading`)).toBeNull());
    flushSync();
    const id = (suffix: string) => `${prefix}-${suffix}`;
    const offered = () => screen.queryAllByTestId(id('broker')).map((item) => [Number(item.getAttribute('data-broker-id')), item.getAttribute('data-selectable') === 'true']);
    const tile = (brokerId: number) => within(screen.getAllByTestId(id('broker')).find((item) => item.getAttribute('data-broker-id') === String(brokerId))!);
    const tick = async (brokerId: number) => {
        await fireEvent.click(tile(brokerId).getByTestId(id('check')));
        flushSync();
    };
    const apply = () => screen.getByTestId(id('apply'));
    const currencies = (brokerId: number) => [...tile(brokerId).getByTestId(id('cash')).querySelectorAll(':scope > span > [data-currency]')].map((row) => row.getAttribute('data-currency'));
    return {draft, prefix, id, onclose, oncopied, offered, tile, tick, apply, currencies};
}

/** Copies the ticked Brokers into `draft` through the dialog, then closes it and forgets the read. */
async function copyInto(draft: PlannerDraft, kind: Kind, ...brokerIds: number[]): Promise<void> {
    const dialog = await open(kind, draft);
    for (const brokerId of brokerIds) await dialog.tick(brokerId);
    await fireEvent.click(dialog.apply());
    cleanup();
    allocationSource.mockClear();
}

const request = () => allocationSource.mock.calls[0][0];

describe('what is read', () => {
    it('for «Choose existing Brokers»: the owned Brokers the plan does not have yet', async () => {
        const draft = new PlannerDraft('EUR', 'proportional');
        await copyInto(draft, 'brokers', 7);

        await open('brokers', draft);

        expect(request()).toMatchObject({requested_sections: ['brokers'], broker_ids: [8]});
    });

    it('for «Copy cash»: every owned Broker, the plan’s too, with the cash', async () => {
        const draft = new PlannerDraft('EUR', 'proportional');
        await copyInto(draft, 'brokers', 7);

        await open('liquidity', draft);

        expect(request()).toMatchObject({requested_sections: ['brokers', 'cash_balances'], broker_ids: [7, 8]});
    });

    it('with every owned Broker in the plan, nothing: it says so and offers none of them', async () => {
        const draft = new PlannerDraft('EUR', 'proportional');
        await copyInto(draft, 'brokers', 7, 8);

        const dialog = await open('brokers', draft);

        expect(allocationSource).not.toHaveBeenCalled();
        expect(screen.getByTestId(dialog.id('all-in-plan'))).toBeInTheDocument();
        expect(dialog.offered()).toEqual([[9, false]]);
        expect(dialog.apply()).toBeDisabled();
    });

    it('with no owned Broker, nothing: it says so', async () => {
        scopeList.mockResolvedValue([scoped(9, 'VIEWER')]);

        const dialog = await open('brokers');

        expect(allocationSource).not.toHaveBeenCalled();
        expect(screen.getByTestId(dialog.id('no-owner'))).toBeInTheDocument();
        expect(screen.queryByTestId(dialog.id('all-in-plan'))).toBeNull();
    });

    it('a failed read is said; no Broker can be ticked and nothing can be copied', async () => {
        allocationSource.mockRejectedValue(new Error('down'));

        const dialog = await open('brokers');

        expect(screen.getByTestId(dialog.id('error'))).toBeInTheDocument();
        expect(dialog.tile(7).getByTestId(dialog.id('check')), 'what it holds is unknown').toBeDisabled();
        expect(dialog.apply()).toBeDisabled();
    });
});

describe('«Choose existing Brokers»', () => {
    it('offers the Brokers to tick; the one only viewed is listed and cannot be ticked', async () => {
        const dialog = await open('brokers');

        expect(dialog.offered()).toEqual([
            [7, true],
            [8, true],
            [9, false],
        ]);
        expect(dialog.tile(9).getByTestId(dialog.id('check'))).toBeDisabled();
        expect(dialog.tile(7).getByTestId(dialog.id('check'))).toBeEnabled();
    });

    it('can be copied only with a Broker ticked', async () => {
        const dialog = await open('brokers');
        expect(dialog.apply()).toBeDisabled();

        await dialog.tick(7);
        expect(dialog.apply()).toBeEnabled();
        await dialog.tick(7);

        expect(dialog.apply()).toBeDisabled();
    });

    it('copies the ticked Brokers into the plan, reports the copy and closes', async () => {
        const dialog = await open('brokers');
        await dialog.tick(8);

        await fireEvent.click(dialog.apply());

        expect(dialog.draft.data.brokers.map((broker) => [broker.key, broker.origin])).toEqual([['broker:8', 'copied']]);
        expect(dialog.draft.data.cash).toEqual([]);
        expect(dialog.oncopied).toHaveBeenCalledOnce();
        expect(dialog.oncopied.mock.calls[0][0]).toMatchObject({kind: 'brokers', applied: 1});
        expect(dialog.onclose).toHaveBeenCalledOnce();
    });

    it('«Cancel» copies nothing', async () => {
        const dialog = await open('brokers');
        await dialog.tick(8);

        await fireEvent.click(screen.getByTestId(dialog.id('cancel')));

        expect(dialog.draft.data.brokers).toEqual([]);
        expect(dialog.oncopied).not.toHaveBeenCalled();
        expect(dialog.onclose).toHaveBeenCalledOnce();
    });
});

describe('«Copy cash from Brokers»', () => {
    it('shows each Broker’s cash by currency, with the user’s part where it is not all theirs', async () => {
        const dialog = await open('liquidity');

        expect([dialog.currencies(7), dialog.currencies(8)]).toEqual([['EUR', 'USD'], ['EUR']]);
        const shared = dialog.tile(8).getByTestId(dialog.id('cash')).textContent;
        expect(shared).toContain(formatPlannerMoneyPlain('30', 'EUR'));
        expect(shared).toContain(formatPlannerMoneyPlain('15', 'EUR', {minorUnit: true}));
    });

    it('leaves out a Broker whose cash is all in the plan, and offers only the currencies missing of another', async () => {
        const draft = new PlannerDraft('EUR', 'proportional');
        await copyInto(draft, 'liquidity', 7, 8);
        draft.removeCash('cash:broker:7:USD');

        const dialog = await open('liquidity', draft);

        expect(dialog.offered().map(([brokerId]) => brokerId)).toEqual([7, 9]);
        expect(dialog.currencies(7)).toEqual(['USD']);
    });

    it('copies only the cash the plan does not have, leaving its rows as they are', async () => {
        const draft = new PlannerDraft('EUR', 'proportional');
        await copyInto(draft, 'liquidity', 7);
        draft.removeCash('cash:broker:7:USD');
        draft.cashRow('cash:broker:7:EUR')!.selected = '40';
        // The balance moved since: the dialog still does not touch the row the plan has.
        allocationSource.mockImplementation(async (asked: {broker_ids: number[]}) => response(asked.broker_ids, '999'));

        const dialog = await open('liquidity', draft);
        await dialog.tick(7);
        await fireEvent.click(dialog.apply());

        expect(draft.data.cash.map((row) => [row.key, row.available, row.selected])).toEqual([
            ['cash:broker:7:EUR', '100', '40'],
            ['cash:broker:7:USD', '50', '50'],
        ]);
        expect(dialog.oncopied.mock.calls[0][0]).toMatchObject({kind: 'liquidity', applied: 1, unchanged: 0, conflicts: []});
        // The source handed to the step holds no row the plan already had.
        const handed = dialog.oncopied.mock.calls[0][1].cash.map((row: {cash_id: string}) => row.cash_id);
        expect(handed).toContain('cash:broker:7:USD');
        expect(handed).not.toContain('cash:broker:7:EUR');
    });
});
