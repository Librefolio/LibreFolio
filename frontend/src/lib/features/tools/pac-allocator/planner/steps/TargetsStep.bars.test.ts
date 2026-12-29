// @vitest-environment jsdom
/**
 * The bars of the Targets table (question 12 of release 1.5): between the target and the limits, and hidden by default while
 * the table's card has no room for them. The card's width is the test's: jsdom lays nothing out, so `clientWidth` and
 * `ResizeObserver` answer what it sets. A choice made in «Columns» wins at any width.
 */
import {flushSync} from 'svelte';
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

/** The card's width, and the observers told when it changes. Set before Svelte builds its shared observer. */
const card = vi.hoisted(() => {
    const observers = new Set<{callback: ResizeObserverCallback; targets: Set<Element>}>();
    globalThis.ResizeObserver = class {
        entry: {callback: ResizeObserverCallback; targets: Set<Element>};
        constructor(callback: ResizeObserverCallback) {
            this.entry = {callback, targets: new Set()};
            observers.add(this.entry);
        }
        observe(target: Element) {
            this.entry.targets.add(target);
        }
        unobserve(target: Element) {
            this.entry.targets.delete(target);
        }
        disconnect() {
            this.entry.targets.clear();
        }
    } as unknown as typeof ResizeObserver;
    return {width: 0, observers};
});

vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy({}, {get: () => vi.fn(async () => undefined)}),
    axiosInstance: {get: vi.fn(), post: vi.fn()},
}));

import {cleanup, fireEvent, render, screen, setupI18n, within} from '$test/component';
import ProfileHarness from '../../__tests__/ProfileHarness.svelte';
import {PlannerDraft, type DraftAsset} from '../draft.svelte';
import {PAC_PLANNER_PROFILE, REBALANCER_PLANNER_PROFILE, type PlannerProfile} from '../profile';
import TargetsStep from './TargetsStep.svelte';
import {BARS_AND_ACTIONS, TICKS_AND_BORDERS, barsLackRoom, barsNeed} from './targetsTable';

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    // Node's own `localStorage` answers undefined here: the choices of «Columns» need one, new for each test.
    const held = new Map<string, string>();
    vi.stubGlobal('localStorage', {getItem: (key: string) => held.get(key) ?? null, setItem: (key: string, value: string) => void held.set(key, value), removeItem: (key: string) => void held.delete(key)});
    card.width = 0;
    vi.spyOn(Element.prototype, 'clientWidth', 'get').mockImplementation(function (this: Element) {
        return this.getAttribute('data-testid')?.endsWith('-targets-table') ? card.width : 0;
    });
});

afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
});

const ASSET: DraftAsset = {
    key: 'asset:probe',
    origin: 'manual',
    sourceAssetId: null,
    name: 'ETF probe',
    ticker: 'PRB',
    assetClass: 'etf',
    iconUrl: null,
    active: true,
    price: {amount: '10', currency: 'EUR', quoteBaseQuantity: '1', referenceDate: '2026-11-14'},
    priceManual: false,
    copiedPrice: null,
    priceStamp: null,
    priceSource: null,
    exposures: [],
    copiedExposures: null,
    exposureStamp: null,
    enteredAt: '2026-11-14T10:00:00Z',
};

function mount(profile: PlannerProfile, width: number): void {
    card.width = width;
    const draft = new PlannerDraft('EUR', 'proportional', profile);
    draft.addManualBroker('Broker probe');
    draft.addAsset({...ASSET});
    draft.data.targets[ASSET.key] = '90';
    render(ProfileHarness, {props: {profile, child: TargetsStep, childProps: {draft, accountGeneration: 0}}});
    flushSync();
}

function resize(width: number): void {
    card.width = width;
    for (const {callback, targets} of card.observers) {
        const entries = [...targets].map((target) => ({target}) as ResizeObserverEntry);
        if (entries.length > 0) callback(entries, {} as ResizeObserver);
    }
    flushSync();
}

/** The columns on screen, left to right. */
const headers = () => screen.getAllByTestId(/^dt-header-/).map((header) => header.getAttribute('data-testid')!.replace('dt-header-', ''));

async function chooseBars(profile: PlannerProfile): Promise<void> {
    // The list stays open after a choice: opened once.
    if (!screen.queryByTestId('column-visibility-item-bar')) {
        await fireEvent.click(within(screen.getByTestId(profile === PAC_PLANNER_PROFILE ? 'pac-planner-targets-columns' : 'rebalancer-planner-targets-columns')).getByTestId('column-visibility-toggle'));
    }
    await fireEvent.click(await screen.findByTestId('column-visibility-item-bar'));
    flushSync();
}

const TOOLS = [
    {name: 'Rebalancer', profile: REBALANCER_PLANNER_PROFILE, showNow: true, narrow: 702, all: ['asset', 'now', 'target', 'bar', 'limits'], bare: ['asset', 'now', 'target', 'limits']},
    {name: 'PAC', profile: PAC_PLANNER_PROFILE, showNow: false, narrow: 660, all: ['asset', 'target', 'bar', 'limits'], bare: ['asset', 'target', 'limits']},
];

describe.each(TOOLS)('the bars of the targets table, $name', ({profile, showNow, narrow, all, bare}) => {
    it('with room they stand between the target and the limits', () => {
        mount(profile, 862);
        expect(headers()).toEqual(all);
    });

    it('in a card without room they start hidden, from the first draw', () => {
        mount(profile, narrow);
        expect(headers()).toEqual(bare);
    });

    it('the room they need: the minimums the other columns are drawn with, the ticks, the bars and the actions', () => {
        mount(profile, 2000);
        const minimums = screen
            .getAllByTestId(/^dt-header-/)
            .filter((header) => header.getAttribute('data-testid') !== 'dt-header-bar')
            .map((header) => Number.parseFloat(header.style.minWidth));
        expect(minimums).toHaveLength(bare.length);
        expect(barsNeed(showNow)).toBe(minimums.reduce((sum, width) => sum + width, TICKS_AND_BORDERS + BARS_AND_ACTIONS));
    });

    it('they follow the card, at the same width on the way down and on the way back', () => {
        const need = barsNeed(showNow);
        mount(profile, need);
        expect(headers()).toEqual(all);
        resize(need - 1);
        expect(headers()).toEqual(bare);
        resize(need);
        expect(headers()).toEqual(all);
    });

    it('turned on in «Columns» they stay, however narrow the card; turned off they stay off, however wide', async () => {
        mount(profile, narrow);
        await chooseBars(profile);
        expect(headers()).toEqual(all);
        resize(600);
        expect(headers()).toEqual(all);

        await chooseBars(profile);
        resize(2000);
        expect(headers()).toEqual(bare);
    });

    it('a card not drawn yet has no width: the bars are not hidden for that', () => {
        mount(profile, 0);
        expect(headers()).toEqual(all);
    });
});

describe('the 702 px card of a 1280 px screen', () => {
    it('holds the bars of the PAC, not those of the Rebalancer, which has «Now» too', () => {
        mount(PAC_PLANNER_PROFILE, 702);
        expect(headers()).toEqual(['asset', 'target', 'bar', 'limits']);
        cleanup();
        mount(REBALANCER_PLANNER_PROFILE, 702);
        expect(headers()).toEqual(['asset', 'now', 'target', 'limits']);
    });
});

describe('the bars on a phone', () => {
    it('start hidden whatever the card measures', () => {
        vi.spyOn(window, 'matchMedia').mockImplementation((query: string) => ({matches: query.includes('max-width: 768px'), media: query, onchange: null, addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {}, dispatchEvent: () => false}) as MediaQueryList);
        mount(REBALANCER_PLANNER_PROFILE, 2000);
        expect(headers()).toEqual(['asset', 'target', 'limits']);
    });
});

describe('barsLackRoom', () => {
    it('789 px with «Now», 701 without', () => {
        expect([barsNeed(true), barsNeed(false)]).toEqual([789, 701]);
        expect([0, 660, 702, 862].map((width) => barsLackRoom(width, true))).toEqual([false, true, true, false]);
        expect([0, 660, 702, 862].map((width) => barsLackRoom(width, false))).toEqual([false, true, false, false]);
    });
});
