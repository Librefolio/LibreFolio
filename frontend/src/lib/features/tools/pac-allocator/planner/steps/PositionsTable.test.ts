// @vitest-environment jsdom
/**
 * PositionsTable (F3a of project 67, step 5, the Rebalancer): an Asset's positions under its card, Broker by Broker.
 *
 * One row per position, in the project's `DataTable`. The quantity is the user's to change: an edit reaches the draft and
 * the row's badge turns from «copied» to «modified». The units in custody are personal: masked in privacy mode, and the
 * cell follows the switch both ways. A shared account also shows the user's share. Driven through test ids; nothing
 * reads translated text.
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
import {PlannerDraft, type DraftAsset, type DraftPosition, type DraftPrice} from '../draft.svelte';
import {REBALANCER_PLANNER_PROFILE} from '../profile';
import {fractionToPercent} from '$lib/utils/core/exactDecimal';
import {formatExactMoneyPlain, formatPlannerMoneyPlain, formatPlannerPercentUnits, formatPlannerQuantity} from '../format';
import {PlannerPreview} from '../preview.svelte';
import PositionsTable from './PositionsTable.svelte';

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => {
    cleanup();
    setPrivacyEnabled(false);
});

const ASSET = 'asset:11';

function position(broker: number, custody: string, share: string, quantity: string, accessRole: string | null = 'OWNER'): DraftPosition {
    return {
        key: `holding:asset:11:broker:${broker}`,
        assetKey: ASSET,
        brokerKey: `broker:${broker}`,
        sourceBrokerId: broker,
        brokerName: `Broker ${broker}`,
        brokerIconUrl: null,
        custody,
        ownershipShare: share,
        accessRole,
        quantity,
        copiedQuantity: quantity,
        copiedCostBasis: null,
        typedCostBasis: null,
        costBasisStamp: null,
        stamp: {copyId: 'copy:1', provenanceId: 'source:portfolio-ledger'},
        enteredAt: '2026-11-14T10:00:00.000Z',
    };
}

function mount(): PlannerDraft {
    const draft = new PlannerDraft('EUR', 'proportional');
    draft.data.positions.push(position(7, '1234', '1', '1234'), position(8, '12', '0.5', '6', 'EDITOR'), {...position(9, '3', '1', '3'), assetKey: 'asset:99'});
    render(PositionsTable, {draft, assetKey: ASSET, assetLabel: 'Apple'});
    flushSync();
    return draft;
}

const cells = () => screen.getAllByTestId('pac-planner-position-quantity-cell');
const cell = (broker: number) => cells().find((item) => item.getAttribute('data-position-key') === `holding:asset:11:broker:${broker}`) as HTMLElement;

describe('PositionsTable', () => {
    it("lists the Asset's positions only, one row per Broker", () => {
        mount();

        expect(screen.getByTestId('pac-planner-positions').getAttribute('data-asset-key')).toBe(ASSET);
        expect(cells().map((item) => item.getAttribute('data-position-key'))).toEqual(['holding:asset:11:broker:7', 'holding:asset:11:broker:8']);
        expect((within(cell(8)).getByTestId('pac-planner-position-quantity') as HTMLInputElement).value).toBe('6');
        expect(within(cell(8)).getByTestId('pac-planner-position-origin').getAttribute('data-modified')).toBe('false');
    });

    it('an edited quantity reaches the draft and reads modified', async () => {
        const draft = mount();

        await fireEvent.input(within(cell(8)).getByTestId('pac-planner-position-quantity'), {target: {value: '4'}});
        flushSync();

        expect(draft.positionsOf(ASSET).find((item) => item.sourceBrokerId === 8)?.quantity).toBe('4');
        expect(within(cell(8)).getByTestId('pac-planner-position-origin').getAttribute('data-modified')).toBe('true');
        expect(within(cell(7)).getByTestId('pac-planner-position-origin').getAttribute('data-modified')).toBe('false');
    });

    it('the quantities are masked in privacy mode, the field included, both ways', async () => {
        mount();
        const table = screen.getByTestId('pac-planner-positions');
        const shown = formatPlannerQuantity('1234');
        expect(table.textContent).toContain(shown);

        setPrivacyEnabled(true);
        flushSync();
        await tick();
        expect(table.textContent).toContain(PRIVACY_PLACEHOLDER);
        expect(table.textContent).not.toContain(shown);
        // The quantity field is a quantity in clear: it gives way to the masked text (an input's value is not textContent).
        expect(screen.queryAllByTestId('pac-planner-position-quantity')).toHaveLength(0);
        expect(within(cell(7)).getByTestId('pac-planner-position-quantity-masked').textContent).toContain(PRIVACY_PLACEHOLDER);

        setPrivacyEnabled(false);
        flushSync();
        await tick();
        expect(table.textContent).toContain(shown);
        expect((within(cell(7)).getByTestId('pac-planner-position-quantity') as HTMLInputElement).value).toBe('1234');
    });

    it("a shared account shows the user's share as the broker page's badge: its percentage and its role; a whole one shows none", () => {
        mount();
        // R1-D of project 67 (the developer, 20/11: «la quota del conto come badge con la corona e la percentuale,
        // similmente a come avviene in broker detail»).
        const badges = screen.getAllByTestId('pac-planner-position-quota');
        expect(badges.map((badge) => badge.getAttribute('data-position-key'))).toEqual(['holding:asset:11:broker:8']);
        expect(badges[0].getAttribute('data-role')).toBe('EDITOR');
        expect(badges[0].textContent).toContain(formatPlannerPercentUnits(fractionToPercent('0.5'), 0));
        expect(badges[0].querySelector('svg')).not.toBeNull();
        // The custody column says the units only: the share is the badge's.
        const custody = screen.getAllByText(formatPlannerQuantity('12'), {exact: false});
        expect(custody.every((node) => !node.textContent?.includes(formatPlannerPercentUnits(fractionToPercent('0.5'), 0)))).toBe(true);
    });

    it('a share with no role shows its percentage alone, never a crown', () => {
        const draft = new PlannerDraft('EUR', 'proportional');
        draft.data.positions.push(position(8, '12', '0.5', '6', null));
        render(PositionsTable, {draft, assetKey: ASSET, assetLabel: 'Apple'});
        flushSync();
        const badge = screen.getByTestId('pac-planner-position-quota');
        expect(badge.hasAttribute('data-role')).toBe(false);
        expect(badge.textContent).toContain(formatPlannerPercentUnits(fractionToPercent('0.5'), 0));
        expect(badge.querySelector('svg')).toBeNull();
    });

    // R2 (the developer, 23/12): «30%», «33,33%», never a useless «,00».
    it.each([
        ['0.3', 0],
        ['0.335', 1],
        ['0.333333', 2],
    ])('a share of %s shows the decimals it needs (%i)', (share, digits) => {
        const draft = new PlannerDraft('EUR', 'proportional');
        draft.data.positions.push(position(8, '12', share, '6'));
        render(PositionsTable, {draft, assetKey: ASSET, assetLabel: 'Apple'});
        flushSync();
        expect(screen.getByTestId('pac-planner-position-quota').textContent?.trim()).toBe(formatPlannerPercentUnits(fractionToPercent(share), digits));
    });

    // R2: icon, share badge and the scrolling name, on one line (the line itself is the gallery's to show).
    it("the Broker cell holds the Broker's icon, the share badge and its name, in this order, without wrapping", () => {
        // No Broker in the draft: the position's own facts draw the icon (a Broker removed from the step keeps its positions).
        const draft = new PlannerDraft('EUR', 'proportional');
        const name = 'A Broker with a very long name';
        draft.data.positions.push({...position(8, '12', '0.5', '6'), brokerName: name});
        render(PositionsTable, {draft, assetKey: ASSET, assetLabel: 'Apple'});
        flushSync();
        const box = screen.getByTestId('pac-planner-position-broker');
        const parts = [within(box).getByTestId('pac-planner-position-broker-icon'), within(box).getByTestId('pac-planner-position-quota'), within(box).getByTestId('pac-planner-position-broker-name')];
        expect(parts[0].compareDocumentPosition(parts[1]) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
        expect(parts[1].compareDocumentPosition(parts[2]) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
        expect(parts[2].textContent?.trim()).toBe(name);
        expect(parts[0].childElementCount).toBeGreaterThan(0);
        expect(box.classList.contains('flex-wrap')).toBe(false);
    });

    it('nothing is shown for an Asset without positions', () => {
        const draft = new PlannerDraft('EUR', 'proportional');
        render(PositionsTable, {draft, assetKey: ASSET, assetLabel: 'Apple'});
        flushSync();
        expect(screen.queryByTestId('pac-planner-positions')).toBeNull();
    });

    const costCell = (broker: number) => screen.getAllByTestId('pac-planner-position-cost-cell').find((item) => item.getAttribute('data-position-key') === `holding:asset:11:broker:${broker}`) as HTMLElement;
    const costField = (broker: number) => within(costCell(broker)).getByTestId('pac-planner-position-cost') as HTMLInputElement;

    function mountWithCost(): PlannerDraft {
        const draft = new PlannerDraft('EUR', 'proportional');
        draft.data.positions.push({...position(7, '40', '1', '40'), copiedCostBasis: {amount: '52.1', currency: 'EUR'}}, position(8, '12', '1', '12'));
        render(PositionsTable, {draft, assetKey: ASSET, assetLabel: 'Apple'});
        flushSync();
        return draft;
    }

    // F3b of project 67: the average cost, LibreFolio's («Auto») or the user's («Manual»).
    it("shows LibreFolio's average cost as Auto, and an empty Manual field where it has none", () => {
        mountWithCost();

        expect([costCell(7).getAttribute('data-mode'), costField(7).value]).toEqual(['auto', '52.1']);
        expect([costCell(8).getAttribute('data-mode'), costField(8).value]).toEqual(['manual', '']);
    });

    it('a typed cost is Manual; «Auto» brings back the copied one', async () => {
        const draft = mountWithCost();

        await fireEvent.input(costField(7), {target: {value: '50'}});
        flushSync();

        expect(draft.positionsOf(ASSET)[0].typedCostBasis).toEqual({amount: '50', currency: 'EUR'});
        expect(costCell(7).getAttribute('data-mode')).toBe('manual');

        await fireEvent.click(within(costCell(7)).getByTestId('pac-planner-position-cost-mode-auto'));
        flushSync();

        expect(draft.positionsOf(ASSET)[0].typedCostBasis).toBeNull();
        expect([costCell(7).getAttribute('data-mode'), costField(7).value]).toEqual(['auto', '52.1']);
    });

    it('the average cost is masked in privacy mode', () => {
        mountWithCost();

        setPrivacyEnabled(true);
        flushSync();

        expect(within(costCell(7)).queryByTestId('pac-planner-position-cost')).toBeNull();
        expect(within(costCell(7)).getByTestId('pac-planner-position-cost-masked').textContent).toContain(PRIVACY_PLACEHOLDER);
    });

    /**
     * PN-R2B (approved on 24/12/2026): the origin of the quantity is an icon inside the field, always in the same place,
     * with its tooltip; a changed quantity shows a yellow arrow that brings the copied one back. The currency of the average
     * cost is in the column's title, and both fields speed up when an arrow is held. With privacy on the quantity is the
     * masked number alone, no icon.
     */
    describe('the origin of the quantity is in its field (PN-R2B)', () => {
        const restore = (broker: number) => within(cell(broker)).queryByTestId('pac-planner-position-quantity-restore');
        const field = (broker: number) => within(cell(broker)).getByTestId('pac-planner-position-quantity') as HTMLInputElement;

        it('a copied quantity shows the icon and no button; a changed one the arrow, which restores field and draft', async () => {
            const draft = mount();
            expect(within(cell(8)).getByTestId('pac-planner-position-origin').getAttribute('data-origin')).toBe('copied');
            expect(restore(8)).toBeNull();

            await fireEvent.input(field(8), {target: {value: '4'}});
            await fireEvent.blur(field(8));
            flushSync();
            expect(restore(8)).not.toBeNull();
            expect(restore(7)).toBeNull();

            await fireEvent.click(restore(8) as HTMLElement);
            flushSync();
            await tick();
            expect(draft.positionsOf(ASSET).find((item) => item.sourceBrokerId === 8)?.quantity).toBe('6');
            expect(field(8).value).toBe('6');
            expect(within(cell(8)).getByTestId('pac-planner-position-origin').getAttribute('data-modified')).toBe('false');
            expect(restore(8)).toBeNull();
        });

        it('in privacy mode the quantity is masked and no icon is drawn', async () => {
            mount();
            setPrivacyEnabled(true);
            flushSync();
            await tick();
            expect(within(cell(8)).queryByTestId('pac-planner-position-origin')).toBeNull();
            expect(restore(8)).toBeNull();
            expect(within(cell(8)).getByTestId('pac-planner-position-quantity-masked').textContent).toContain(PRIVACY_PLACEHOLDER);
        });

        it('the currency of the average cost is in the column title, not beside every field', () => {
            mountWithCost();
            expect(screen.getByTestId('dt-header-costBasis').querySelector('.currency-code')?.textContent).toBe('EUR');
            expect(costCell(7).querySelector('[data-currency]')).toBeNull();
            expect(costCell(7).querySelector('.currency-code')).toBeNull();
        });

        /** The key held down: the first press, then the keyboard's repeats. */
        async function hold(input: HTMLElement, repeats = 40): Promise<void> {
            await fireEvent.keyDown(input, {key: 'ArrowUp'});
            for (let index = 0; index < repeats; index += 1) await fireEvent.keyDown(input, {key: 'ArrowUp', repeat: true});
            await fireEvent.keyUp(input, {key: 'ArrowUp'});
            flushSync();
        }

        it('a held arrow speeds up in the quantity and in the average cost', async () => {
            const draft = mountWithCost();
            const quantity = () => Number(draft.positionsOf(ASSET).find((item) => item.sourceBrokerId === 7)?.quantity);
            const cost = () => Number(draft.positionsOf(ASSET).find((item) => item.sourceBrokerId === 7)?.typedCostBasis?.amount);
            const before = quantity();
            await hold(field(7));
            // 41 presses of one unit would add 41.
            expect(quantity() - before).toBeGreaterThan(100);
            const input = costField(7);
            const start = Number(input.value);
            await hold(input);
            // 41 presses of one cent would add 0.41.
            expect(cost() - start).toBeGreaterThan(1);
        });
    });
});

describe('PositionsTable: the missing average cost (F3b of project 67)', () => {
    function mountSelling(policy: 'invest_only' | 'invest_and_sell') {
        const draft = new PlannerDraft('EUR', policy, REBALANCER_PLANNER_PROFILE);
        const broker = draft.addManualBroker('First');
        draft.data.positions.push({...position(7, '10', '1', '10'), brokerKey: broker.key});
        render(ProfileHarness, {props: {profile: REBALANCER_PLANNER_PROFILE, child: PositionsTable, childProps: {draft, assetKey: ASSET, assetLabel: 'Apple'}}});
        flushSync();
        return {draft, brokerKey: broker.key};
    }
    const missing = () => screen.queryAllByTestId('rebalancer-planner-position-cost-missing');

    it('a line says it only where the plan would sell: «Sell» on, under «Invest and sell»', async () => {
        const {draft, brokerKey} = mountSelling('invest_and_sell');
        expect(missing().map((item) => item.getAttribute('data-position-key'))).toEqual(['holding:asset:11:broker:7']);

        draft.setSale(ASSET, brokerKey, {enabled: false});
        flushSync();
        expect(missing()).toHaveLength(0);

        draft.setSale(ASSET, brokerKey, {enabled: true});
        flushSync();
        await fireEvent.input(screen.getByTestId('rebalancer-planner-position-cost'), {target: {value: '5'}});
        flushSync();
        expect(missing()).toHaveLength(0);
    });

    it('«Invest only» reads no cost and says nothing', () => {
        mountSelling('invest_only');

        expect(missing()).toHaveLength(0);
    });
});

/** A priced manual Asset, the one the positions below are of. */
function pricedAsset(price: DraftPrice | null): DraftAsset {
    return {
        key: ASSET,
        origin: 'manual',
        sourceAssetId: null,
        name: 'Probe',
        ticker: '',
        assetClass: 'etf',
        iconUrl: null,
        active: true,
        price,
        priceManual: false,
        copiedPrice: null,
        priceStamp: null,
        priceSource: null,
        exposures: [],
        copiedExposures: null,
        exposureStamp: null,
        enteredAt: '2026-11-14T10:00:00.000Z',
    };
}

describe('PositionsTable: the value of a position (F3b of project 67, D3)', () => {
    const price = (amount: string, quoteBaseQuantity = '1'): DraftPrice => ({amount, currency: 'USD', quoteBaseQuantity, referenceDate: '2026-11-14'});
    const value = () => screen.getByTestId('pac-planner-position-value');
    const usd = (amount: string) => formatPlannerMoneyPlain(amount, 'USD', {minorUnit: true});

    function mountPriced(assetPrice: DraftPrice | null, quantity = '20'): PlannerDraft {
        const draft = new PlannerDraft('EUR', 'proportional');
        draft.data.assets.push(pricedAsset(assetPrice));
        draft.data.positions.push(position(7, quantity, '1', quantity));
        render(PositionsTable, {draft, assetKey: ASSET, assetLabel: 'Apple'});
        flushSync();
        return draft;
    }

    it('is the quantity × the price, in the currency of the price, and follows both while they are typed', async () => {
        const draft = mountPriced(price('316.16'));
        expect(value().getAttribute('data-position-key')).toBe('holding:asset:11:broker:7');
        expect(value().textContent).toContain(usd('6323.2'));
        // Exact to the cent: no «≈».
        expect(value().textContent).not.toContain('≈');

        await fireEvent.input(screen.getByTestId('pac-planner-position-quantity'), {target: {value: '4'}});
        flushSync();
        expect(value().textContent).toContain(usd('1264.64'));

        draft.asset(ASSET)!.price!.amount = '10';
        flushSync();
        expect(value().textContent).toContain(usd('40'));
    });

    it('is shown to the cent, and says «≈» when the product has more', () => {
        mountPriced(price('316.165'), '3');

        // 948.495: rounded half away from zero, as the planner shows its amounts.
        expect(value().textContent).toContain(`≈${usd('948.5')}`);
    });

    it('reads the quote base: a price per 100 nominal, and a base that is not a whole number', () => {
        mountPriced(price('99.5', '100'), '5000');
        expect(value().textContent).toContain(usd('4975'));
        cleanup();

        mountPriced(price('2', '0.5'), '3');
        expect(value().textContent).toContain(usd('12'));
    });

    it('is «—» without a price, or while the price, the base or the quantity is not a figure it can read', () => {
        for (const [assetPrice, quantity] of [
            [null, '20'],
            [price(''), '20'],
            [price('10', '0'), '20'],
            [price('10'), ''],
            [price('10'), '-1'],
        ] as const) {
            mountPriced(assetPrice, quantity);
            expect(value().textContent?.trim()).toBe('—');
            cleanup();
        }
    });

    it('is masked in privacy mode, both ways', async () => {
        mountPriced(price('316.16'));

        setPrivacyEnabled(true);
        flushSync();
        await tick();
        expect(value().textContent).toContain(PRIVACY_PLACEHOLDER);
        expect(value().textContent).not.toContain('323');

        setPrivacyEnabled(false);
        flushSync();
        await tick();
        expect(value().textContent).toContain(usd('6323.2'));
    });
});

describe('PositionsTable: the unrealized gain (PN-PL)', () => {
    const key = (broker: number) => `holding:asset:11:broker:${broker}`;
    const money = (value: string) => ({value: {kind: 'finite_decimal' as const, value}, currency: 'EUR'});
    const gain = (broker: number) => screen.getAllByTestId('rebalancer-planner-position-gain').find((item) => item.getAttribute('data-position-key') === key(broker)) as HTMLElement;

    function withPreview(): PlannerPreview {
        const draft = new PlannerDraft('EUR', 'invest_only', REBALANCER_PLANNER_PROFILE);
        draft.data.positions.push(position(7, '20', '1', '20'), position(8, '3', '1', '3'));
        const preview = new PlannerPreview({call: vi.fn(), blocked: () => false});
        render(ProfileHarness, {props: {profile: REBALANCER_PLANNER_PROFILE, child: PositionsTable, childProps: {draft, assetKey: ASSET, assetLabel: 'Apple', preview}}});
        flushSync();
        return preview;
    }

    function answer(preview: PlannerPreview, ...rows: Record<string, unknown>[]): void {
        preview.positions = rows as never;
        preview.state = 'ready';
        flushSync();
    }

    it("shows the server's figure, signed and in its colour; «—» before an answer", () => {
        const preview = withPreview();
        expect(gain(7).textContent?.trim()).toBe('—');

        answer(preview, {holding_id: key(7), unrealized_gain: {kind: 'available', value: money('1427.834')}}, {holding_id: key(8), unrealized_gain: {kind: 'available', value: money('-3.5')}});

        expect(gain(7).textContent?.trim()).toBe(formatExactMoneyPlain(money('1427.834'), {signed: true}));
        expect(gain(7).textContent).toContain('+');
        expect(gain(7).className).toContain('text-lf-gain');
        expect(gain(8).textContent?.trim()).toBe(formatExactMoneyPlain(money('-3.5'), {signed: true}));
        expect(gain(8).className).toContain('text-lf-loss');
    });

    it('«—» with its reason when the server has no figure', () => {
        const preview = withPreview();
        answer(preview, {holding_id: key(7), unrealized_gain: {kind: 'unavailable', reason: 'allocation.fx_rate_missing'}});

        expect(gain(7).getAttribute('data-reason')).toBe('allocation.fx_rate_missing');
        expect(within(gain(7)).getByRole('button').textContent?.trim()).toBe('—');
        // A row the answer does not name has no figure and no reason.
        expect(gain(8).textContent?.trim()).toBe('—');
        expect(gain(8).getAttribute('data-reason')).toBeNull();
    });

    it('is muted while a newer draft waits, and masked in privacy mode', () => {
        const preview = withPreview();
        answer(preview, {holding_id: key(7), unrealized_gain: {kind: 'available', value: money('1427.834')}});

        preview.state = 'waiting';
        flushSync();
        expect(gain(7).getAttribute('data-stale')).toBe('true');
        expect(gain(7).className).toContain('text-lf-muted');

        setPrivacyEnabled(true);
        flushSync();
        expect(gain(7).textContent).toContain(PRIVACY_PLACEHOLDER);
        expect(gain(7).textContent).not.toContain('427');
        setPrivacyEnabled(false);
        flushSync();
        expect(gain(7).textContent).toContain('427');
    });
});
