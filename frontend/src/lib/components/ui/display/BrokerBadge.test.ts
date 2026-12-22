// @vitest-environment jsdom
/**
 * BrokerBadge — U4 (C3): a badge for a broker without icon fields waits for the broker LIST, once, and
 * never asks `GET /brokers/{id}`.
 *
 * The contract (`ensureBrokerIconFieldsLoaded` in `brokerStore.ts`): the list
 * (`GET /brokers?include_inaccessible=true`) answers for every broker, so the icon never asks a broker
 * by id — that request was a 404 for another user's or a deleted broker, and useless for a listed one.
 * For a cached broker with none of `icon_url`, `portal_url`, `default_import_plugin` the store waits for
 * the list (the request in flight, or one it starts) and then settles the id.
 *
 * The defect this still guards, as a component: `BrokerBadge` derives a *new* `resolvedBroker` object
 * at every `brokerStoreVersion` bump, and `BrokerIcon` reads its props from it, so the icon's effect
 * re-runs at every bump and calls `ensureBrokerIconFieldsLoaded` again. A store that did not settle the
 * id would turn every bump into another request — on the Transactions page that was once ~60 requests
 * a second for one broker.
 *
 * The badge is mounted with the real store and the real icon; only the HTTP client is bounded. The
 * list and the by-id endpoint are counted `vi.fn()`s, both answering as the backend would: the by-id
 * one stays mocked only so that a regression to it is *counted* (and would even render the icon),
 * not thrown or filed as a stray. Any other endpoint is recorded as a stray and fails the test.
 *
 * Why rounds and not a wait: a loop would live entirely in microtasks (the mocked requests resolve at
 * once, Svelte flushes through `queueMicrotask`), so there is no moment at which "it has settled"
 * could be awaited. A fixed number of rounds — flush, then let the microtask queue advance several
 * steps — gives a looping implementation many chances to ask again, and a correct one none. The
 * counts after each round are kept, so a red shows how the requests grow.
 *
 * Every negative (`not.toHaveBeenCalled`) follows a presence barrier: the icon the answer drives is on
 * screen, and — where the list is expected — the list was asked exactly once, which a store asking by
 * id would never do.
 *
 * The component is unmounted inside each test, in `finally`: while a loop runs the microtask queue
 * never empties, and only destroying the badge's effects ends it.
 *
 * Nothing here reads a translated word, and the badge has no i18n to boot: the name is the one the
 * test passes in, and the elements are found by test id.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {flushSync, tick} from 'svelte';
import {render, screen} from '$test/component';

const api = vi.hoisted(() => ({
    getBroker: vi.fn(),
    listBrokers: vi.fn(),
    /** Endpoints the badge reached that this file does not own. Must stay empty. */
    stray: [] as string[],
}));

// vi.mock is hoisted — the factory runs before the imports below.
vi.mock('$lib/api', () => {
    const endpoints: Record<string, unknown> = {
        get_broker_api_v1_brokers__broker_id__get: api.getBroker,
        list_brokers_api_v1_brokers_get: api.listBrokers,
    };
    return {
        zodiosApi: new Proxy(endpoints, {
            get(target, key) {
                if (typeof key !== 'string') return undefined;
                if (key in target) return target[key];
                api.stray.push(key);
                return () => Promise.reject(new Error(`unexpected request in BrokerBadge tests: ${key}`));
            },
        }),
    };
});

import {mergeBrokers, resetBrokerStore} from '$lib/stores/reference/brokerStore';
import BrokerBadge from './BrokerBadge.svelte';

/** Rounds of re-rendering a looping badge gets to ask again. Fixed: the count, not a clock, decides. */
const ROUNDS = 10;
/** Microtask hops per round: each `tick()` is one hop followed by a synchronous flush. */
const HOPS_PER_ROUND = 5;

/** One round: flush pending effects, then let the microtask queue advance a few steps. */
async function round(): Promise<void> {
    flushSync();
    for (let hop = 0; hop < HOPS_PER_ROUND; hop++) await tick();
}

/** Run every round and return, after each one, the request counts as `list/byId`. */
async function countsAfterEachRound(): Promise<string[]> {
    const counts: string[] = [];
    for (let index = 0; index < ROUNDS; index++) {
        await round();
        counts.push(`${api.listBrokers.mock.calls.length}/${api.getBroker.mock.calls.length}`);
    }
    return counts;
}

/** The portal's icon as the API gives it: a path of the instance, not an address of the portal's site. */
const PORTAL_ICON = '/api/v1/icons/aHR0cHM6Ly9leGFtcGxlLmludmFsaWQvZmF2aWNvbi5pY28.e2e';

/** A broker as the backend's list and by-id answers carry it: every icon field present, `null` when unset. */
function brokerAnswer(id: number, name: string, portalUrl: string | null) {
    return {id, name, icon_url: null, portal_url: portalUrl, portal_icon_url: portalUrl ? PORTAL_ICON : null, default_import_plugin: null, user_role: 'OWNER'};
}

/** The list endpoint's answer shape: the loader reads `items` and `inaccessible`. */
function listAnswer(...items: ReturnType<typeof brokerAnswer>[]) {
    return {items, inaccessible: []};
}

beforeEach(() => {
    resetBrokerStore();
    api.getBroker.mockReset();
    api.listBrokers.mockReset();
    api.stray.length = 0;
});

afterEach(() => {
    expect(api.stray, 'the badge reached an endpoint these tests do not own').toEqual([]);
});

describe('BrokerBadge — broker icon hydration (C3)', () => {
    it('U4 · a badge for a broker without icon fields waits for one list request and never asks GET /brokers/{id}, however many re-renders follow; the icon the list answers is shown', async () => {
        mergeBrokers([{id: 1, name: 'Listed portal'}]);
        api.listBrokers.mockResolvedValue(listAnswer(brokerAnswer(1, 'Listed portal', 'https://example.invalid')));
        // Answers as the backend would, so a store asking by id would render the same icon: only the
        // by-id count below tells the two contracts apart.
        api.getBroker.mockResolvedValue(brokerAnswer(1, 'Listed portal', 'https://example.invalid'));

        const {unmount} = render(BrokerBadge, {broker: {id: 1, name: 'Listed portal'}});
        let counts: string[] = [];
        let iconSrc: string | null | undefined;
        try {
            expect(screen.getByTestId('broker-badge-1'), 'precondition: the badge is mounted').toBeInTheDocument();
            counts = await countsAfterEachRound();
            iconSrc = screen.getByTestId('broker-badge-1').querySelector('img')?.getAttribute('src');
        } finally {
            unmount();
        }

        // Presence barriers for the negative below: the list was asked — exactly once, over every
        // re-render its own merge caused — and its portal icon reached the icon.
        expect(iconSrc, 'the portal_icon_url the list answered drives the icon').toBe(PORTAL_ICON);
        expect(api.listBrokers, `list/byId counts after each of ${ROUNDS} rounds: [${counts.join(', ')}]`).toHaveBeenCalledTimes(1);
        expect(api.listBrokers, 'the list is the broad one, inaccessible brokers included').toHaveBeenCalledWith(expect.objectContaining({queries: {include_inaccessible: true}}));
        expect(api.getBroker, `list/byId counts after each of ${ROUNDS} rounds: [${counts.join(', ')}]`).not.toHaveBeenCalled();
    });

    it('U4 no icon · when the list answers the broker without icon fields too, it is still one list request and no GET /brokers/{id}, over the same rounds', async () => {
        mergeBrokers([{id: 3, name: 'No icons'}]);
        api.listBrokers.mockResolvedValue(listAnswer(brokerAnswer(3, 'No icons', null)));
        api.getBroker.mockResolvedValue(brokerAnswer(3, 'No icons', null));

        const {unmount} = render(BrokerBadge, {broker: {id: 3, name: 'No icons'}});
        let counts: string[] = [];
        try {
            expect(screen.getByTestId('broker-badge-3'), 'precondition: the badge is mounted').toBeInTheDocument();
            counts = await countsAfterEachRound();
        } finally {
            unmount();
        }

        // Barrier: the list was asked, once — the answer settled the id, so the re-renders its merge
        // caused asked nothing more.
        expect(api.listBrokers, `list/byId counts after each of ${ROUNDS} rounds: [${counts.join(', ')}]`).toHaveBeenCalledTimes(1);
        expect(api.getBroker, `list/byId counts after each of ${ROUNDS} rounds: [${counts.join(', ')}]`).not.toHaveBeenCalled();
    });

    it('U4 control · a badge whose cached broker has a portal icon asks nothing, neither the list nor by id, over the same rounds', async () => {
        mergeBrokers([{id: 2, name: 'With portal', portal_url: 'https://example.invalid', portal_icon_url: PORTAL_ICON}]);
        api.listBrokers.mockResolvedValue(listAnswer(brokerAnswer(2, 'With portal', 'https://example.invalid')));
        api.getBroker.mockResolvedValue(brokerAnswer(2, 'With portal', 'https://example.invalid'));

        const {unmount} = render(BrokerBadge, {broker: {id: 2, name: 'With portal'}});
        let counts: string[] = [];
        try {
            counts = await countsAfterEachRound();
            // Presence barrier for the negatives below: the cached portal reached BrokerIcon — the
            // very prop its effect reads — because the favicon it derives is on screen.
            const badge = screen.getByTestId('broker-badge-2');
            expect(badge.querySelector('img')?.getAttribute('src'), 'the cached portal_icon_url drives the icon').toBe(PORTAL_ICON);
        } finally {
            unmount();
        }

        expect(api.listBrokers, `list/byId counts after each of ${ROUNDS} rounds: [${counts.join(', ')}]`).not.toHaveBeenCalled();
        expect(api.getBroker, `list/byId counts after each of ${ROUNDS} rounds: [${counts.join(', ')}]`).not.toHaveBeenCalled();
    });
});
