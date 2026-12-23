// @vitest-environment jsdom
/**
 * TaxStep (F3b of project 67, the Rebalancer with «Invest and sell»; Vitest + jsdom).
 *
 * Subject. With no sale route the step says so and asks nothing. Otherwise: each selling Broker with its regime,
 * «declarative» marked as the default, «Edit» opening the Broker window; the two ways gains and losses offset, baskets
 * and carried losses only under «Custom»; the rate and the foreign withholding per Asset, 26 % prefilled, and «Apply to
 * all», which first says how many rows change and how many were written by hand. Carried losses are personal: masked in
 * privacy mode.
 *
 * Driven through test ids; nothing talks to a server and nothing reads translated text.
 */
import {flushSync, tick} from 'svelte';
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: () => vi.fn(async () => undefined)}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));

import {cleanup, fireEvent, render, screen, setupI18n, within} from '$test/component';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import ProfileHarness from '../../__tests__/ProfileHarness.svelte';
import {PlannerDraft, type DraftAsset, type DraftPosition} from '../draft.svelte';
import {REBALANCER_PLANNER_PROFILE} from '../profile';
import TaxStep from './TaxStep.svelte';

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => {
    cleanup();
    setPrivacyEnabled(false);
});

const T = 'rebalancer-planner-tax';

function asset(key: string, name: string): DraftAsset {
    return {
        key,
        origin: 'manual',
        sourceAssetId: null,
        name,
        ticker: '',
        assetClass: 'etf',
        iconUrl: null,
        active: true,
        price: {amount: '10', currency: 'EUR', quoteBaseQuantity: '1', referenceDate: '2026-12-22'},
        priceManual: false,
        copiedPrice: null,
        priceStamp: null,
        priceSource: null,
        exposures: [],
        copiedExposures: null,
        exposureStamp: null,
        enteredAt: '2026-12-22T10:00:00.000Z',
    };
}

function position(assetKey: string, brokerKey: string): DraftPosition {
    return {
        key: `holding:${assetKey}:${brokerKey}`,
        assetKey,
        brokerKey,
        sourceBrokerId: 1,
        brokerName: 'Broker',
        brokerIconUrl: null,
        custody: '10',
        ownershipShare: '1',
        accessRole: 'OWNER',
        quantity: '10',
        copiedQuantity: '10',
        copiedCostBasis: null,
        typedCostBasis: null,
        costBasisStamp: null,
        stamp: {copyId: 'copy:1', provenanceId: 'p'},
        enteredAt: '2026-12-22T10:00:00.000Z',
    };
}

/** Two Assets held at one Broker, or nothing held: nothing to sell. */
function mount(held = true) {
    const draft = new PlannerDraft('EUR', 'invest_and_sell', REBALANCER_PLANNER_PROFILE);
    draft.addAsset(asset('asset:1', 'Alpha'));
    draft.addAsset(asset('asset:2', 'Beta'));
    const broker = draft.addManualBroker('First').key;
    if (held) draft.data.positions.push(position('asset:1', broker), position('asset:2', broker));
    render(ProfileHarness, {props: {profile: REBALANCER_PLANNER_PROFILE, child: TaxStep, childProps: {draft}}});
    flushSync();
    return {draft, broker};
}

const rate = (index: number) => screen.getAllByTestId(`${T}-rate`)[index] as HTMLInputElement;
const count = () => screen.getByTestId(`${T}-apply-count`);

/** The key held down: the first press, then the keyboard's repeats. */
async function hold(field: HTMLElement, key: string, repeats: number): Promise<void> {
    await fireEvent.keyDown(field, {key});
    for (let index = 0; index < repeats; index += 1) await fireEvent.keyDown(field, {key, repeat: true});
    await fireEvent.keyUp(field, {key});
    flushSync();
}

async function chooseCustom(): Promise<void> {
    await fireEvent.click(screen.getAllByTestId(`${T}-preset-radio`)[1]);
    flushSync();
}

describe('TaxStep', () => {
    it('with no sale route says the plan will not sell and asks nothing', () => {
        mount(false);

        expect(screen.getByTestId(`${T}-no-sales`)).toBeTruthy();
        expect(screen.queryByTestId(`${T}-brokers`)).toBeNull();
        expect(screen.queryByTestId(`${T}-assets`)).toBeNull();
    });

    it('lists each selling Broker with its regime, «declarative» as the default, and opens its window', async () => {
        const {draft, broker} = mount();
        const row = screen.getByTestId(`${T}-broker`);
        expect(row.getAttribute('data-broker-key')).toBe(broker);
        expect(row.getAttribute('data-regime')).toBe('declarative');
        expect(within(row).getByTestId(`${T}-regime-default`)).toBeTruthy();

        await fireEvent.click(within(row).getByTestId(`${T}-broker-edit`));
        await vi.waitFor(() => expect(screen.getAllByTestId('rebalancer-planner-tax-regime-radio').length).toBeGreaterThan(0));
        expect(draft.broker(broker)?.taxRegime ?? null).toBeNull();
    });

    it('baskets and carried losses are «Custom» only; «Custom» starts with one basket at 26 %', async () => {
        const {draft} = mount();
        expect(screen.queryByTestId(`${T}-baskets`)).toBeNull();
        expect(screen.queryByTestId(`${T}-carried`)).toBeNull();
        expect(rate(0).value).toBe('26');

        await chooseCustom();

        expect(screen.getAllByTestId(`${T}-basket`)).toHaveLength(1);
        expect(draft.data.tax.baskets[0].ratePercent).toBe('26');
        expect(screen.getAllByTestId(`${T}-carried-row`).map((row) => row.getAttribute('data-scope'))).toEqual(['declared']);
    });

    // R2 (the developer, 23/12): «Apply to all» sits top right of the section, one row per item, the foreign withholding
    // among them. Each row starts empty and an empty row changes nothing (PN's choice, open to his veto).
    const applyRow = (field: string) => screen.getAllByTestId(`${T}-apply-row`).find((row) => row.getAttribute('data-field') === field) as HTMLElement;
    const counted = (field: string) => {
        const line = within(applyRow(field)).getByTestId(`${T}-apply-count`);
        return [line.dataset.changing, line.dataset.typed];
    };
    const confirm = () => screen.getByTestId(`${T}-apply-confirm`) as HTMLButtonElement;

    async function openApply(): Promise<void> {
        await fireEvent.click(screen.getByTestId(`${T}-apply-all`));
        flushSync();
        await tick();
    }

    it('«Apply to all» is above the table, and its window has one empty row per item', async () => {
        mount();
        expect(screen.getByTestId(`${T}-apply-all`).compareDocumentPosition(rate(0)) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();

        await openApply();

        expect(screen.getAllByTestId(`${T}-apply-row`).map((row) => row.getAttribute('data-field'))).toEqual(['ratePercent', 'withholdingPercent']);
        expect([(screen.getByTestId(`${T}-apply-rate`) as HTMLInputElement).value, (screen.getByTestId(`${T}-apply-withholding`) as HTMLInputElement).value]).toEqual(['', '']);
        expect([counted('ratePercent'), counted('withholdingPercent')]).toEqual([
            ['0', '0'],
            ['0', '0'],
        ]);
        expect(confirm().disabled).toBe(true);
    });

    it('a row says how many rows it changes and how many of those were written by hand, then writes them', async () => {
        const {draft} = mount();
        await fireEvent.input(rate(0), {target: {value: '12.5'}});
        flushSync();
        await openApply();

        // 26 %: only the row written by hand differs.
        await fireEvent.input(screen.getByTestId(`${T}-apply-rate`), {target: {value: '26'}});
        flushSync();
        expect(counted('ratePercent')).toEqual(['1', '1']);
        await fireEvent.input(screen.getByTestId(`${T}-apply-rate`), {target: {value: '20'}});
        flushSync();
        expect(counted('ratePercent')).toEqual(['2', '1']);
        expect(draft.assetTax('asset:2').ratePercent).toBe('26');

        await fireEvent.click(confirm());
        flushSync();

        expect([draft.assetTax('asset:1').ratePercent, draft.assetTax('asset:2').ratePercent]).toEqual(['20', '20']);
        // The empty row left its column alone.
        expect(['asset:1', 'asset:2'].map((key) => draft.data.tax.assets[key]?.withholdingPercent)).toEqual([undefined, undefined]);
    });

    it('the foreign withholding goes to every row without touching the rates', async () => {
        const {draft} = mount();
        await openApply();

        await fireEvent.input(screen.getByTestId(`${T}-apply-withholding`), {target: {value: '15'}});
        flushSync();
        expect([counted('withholdingPercent'), counted('ratePercent')]).toEqual([
            ['2', '0'],
            ['0', '0'],
        ]);
        await fireEvent.click(confirm());
        flushSync();

        expect(['asset:1', 'asset:2'].map((key) => draft.assetTax(key).withholdingPercent)).toEqual(['15', '15']);
        expect(['asset:1', 'asset:2'].map((key) => draft.data.tax.assets[key]?.ratePercent)).toEqual([undefined, undefined]);
    });

    it('a text that is not a number, or one that changes nothing, leaves «Apply» off', async () => {
        const {draft} = mount();
        await openApply();

        await fireEvent.input(screen.getByTestId(`${T}-apply-rate`), {target: {value: '26'}});
        flushSync();
        expect(confirm().disabled).toBe(true);

        await fireEvent.input(screen.getByTestId(`${T}-apply-withholding`), {target: {value: '15'}});
        await fireEvent.input(screen.getByTestId(`${T}-apply-rate`), {target: {value: '.'}});
        flushSync();
        expect(confirm().disabled).toBe(true);
        await fireEvent.input(screen.getByTestId(`${T}-apply-rate`), {target: {value: '120'}});
        flushSync();
        expect(confirm().disabled).toBe(true);
        expect(draft.assetTax('asset:1').withholdingPercent).toBe('0');
    });

    it('a held arrow speeds up on a rate, and stops at 100', async () => {
        mount();
        await hold(rate(0), 'ArrowUp', 40);
        // 26 + 41 single steps would be 67; a rate has no figure above 100.
        expect(rate(0).value).toBe('100');
    });

    it('a basket rate and the rows of «Apply to all» stop at 100 too', async () => {
        mount();
        await chooseCustom();
        const basketRate = screen.getByTestId(`${T}-basket-rate`) as HTMLInputElement;
        await hold(basketRate, 'ArrowUp', 60);
        expect(basketRate.value).toBe('100');

        await openApply();
        for (const id of ['apply-rate', 'apply-withholding']) {
            const field = screen.getByTestId(`${T}-${id}`) as HTMLInputElement;
            await hold(field, 'ArrowUp', 60);
            expect(field.value).toBe('100');
        }
    });

    it('a carried loss reaches the draft and is masked in privacy mode', async () => {
        const {draft} = mount();
        await chooseCustom();
        const basket = draft.data.tax.baskets[0].key;
        await fireEvent.input(screen.getByTestId(`${T}-carried-amount`), {target: {value: '400'}});
        flushSync();
        expect(draft.carriedLoss('declared', basket)).toBe('400');

        setPrivacyEnabled(true);
        flushSync();
        await tick();
        expect(screen.queryByTestId(`${T}-carried-amount`)).toBeNull();
        expect(screen.getByTestId(`${T}-carried-masked`).textContent).not.toContain('400');
    });

    it('the basket of an Asset is chosen in its row', async () => {
        const {draft} = mount();
        await chooseCustom();
        const basket = draft.data.tax.baskets[0].key;

        await fireEvent.click(screen.getAllByTestId(`${T}-loss-basket-button`)[0]);
        await fireEvent.click(await screen.findByTestId(`${T}-loss-basket-option-${basket}`));
        flushSync();

        expect([draft.assetTax('asset:1').lossBasket, draft.assetTax('asset:1').gainBasket, draft.assetTax('asset:2').lossBasket]).toEqual([basket, null, null]);
    });
});
