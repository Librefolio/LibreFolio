// @vitest-environment jsdom
/**
 * `(app)` layout — the onboarding route gate of workstream J follows the bootstrap when it settles.
 *
 * The layout reads `appBootstrap` from the template and from `$derived` state. Before the runes migration it was a
 * legacy component whose `$:` statements did not track the bootstrap: when `ready` flipped the template left
 * `app-bootstrap-loading` while `onboardingRouteReady` kept the `true` it had computed during loading, and the requested
 * page's `app-shell` painted until the owned settlement's redirect landed (measured live: `onboarding-redirecting` mounted
 * in 0 of 40 runs). Now `ready` is a `$derived` the route gate depends on.
 *
 * The window-title reset this file also tested is dead code under the rule that no page changes
 * the browser tab title (K, step 12c); that rule is guarded by `src/routes/documentTitle.guard.test.ts`
 * and `e2e/layout/document-title.spec.ts`.
 *
 * Only the gate is under test, so everything around it is held still:
 *   - `appBootstrap` is a fake with the real object's shape, enumerable getters over `$state`
 *     (`reactiveBox`), which is exactly what `deep_read_state` reads. The spec flips its state and
 *     flushes with `tick()`; `resolveDestination` is scripted per test.
 *   - `$app/environment` reports `browser: false`. The gate reads nothing from it, and it keeps
 *     both navigation paths inert: `onMount`'s auth race (a real 5 s timer) and the owned
 *     settlement never start, and the reactive redirect effect is guarded by `browser`. `goto` and
 *     the settlement are mocks too, and every gate test asserts that neither ran, so a branch
 *     change can only have come from the template gate.
 *   - every child component is a no-op, and every store or API the layout touches is a stub. None
 *     of them is the subject, and each would otherwise start network, storage or observer work. Two are
 *     real, for the toast cases at the end: `ToastContainer` and `OnboardingBootstrapBlock`.
 *   - `page` is a writable that every case starts at `/dashboard`; only the welcome case moves it.
 *   - `i18nLoading` is a writable that every case starts at `false` (the dictionary is ready); only
 *     the workstream O case below flips it, to stand for a later catalogue load.
 *   - `instanceBlock` (workstream H, CP6) is a fake of the real store's shape, an enumerable getter over
 *     `$state` (`reactiveBox`), off unless a case turns it on; `InstanceBlockedPage` is
 *     `InstanceBlockedPageStub`, one element with a testid of its own that calls the `onlogout` it is handed.
 *   - `userLimit` (A5-7) is the same kind of fake, and `UserLimitPage` is `UserLimitPageStub`. The two instance pages are
 *     loaded on demand (FS-A4), so a case waits for the page rather than reading the DOM at once.
 *
 * Assertions read `data-testid` only: the stubbed `$_` returns keys, and nothing reads text.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {tick} from 'svelte';
import type {AppBootstrapState} from '$lib/features/onboarding/appBootstrap.svelte';

const mocks = await vi.hoisted(async () => {
    const {reactiveBox} = await import('$test/runes.svelte');
    const {writable} = await import('svelte/store');
    return {
        bootstrap: reactiveBox<{state: AppBootstrapState}>({state: 'loading'}),
        // The instance block of workstream H (CP6): off unless a case turns it on.
        block: reactiveBox<{blocked: boolean}>({blocked: false}),
        // The account limit (A5-7): off unless a case turns it on.
        limit: reactiveBox<{exceeded: boolean}>({exceeded: false}),
        authLogout: vi.fn(() => Promise.resolve(true)).mockName('auth.logout'),
        i18nLoading: writable(false),
        page: writable({route: {id: '/(app)/dashboard'}, url: new URL('http://librefolio.test/dashboard')}),
        resolveDestination: vi.fn<(path: string) => string>(),
        goto: vi.fn(() => Promise.resolve()),
        // Never settles: were it ever started, it still could not navigate behind the assertions.
        runOwnedSettlement: vi.fn(() => new Promise<void>(() => {})),
        noopComponent: () => {},
        afterNavigate: vi.fn<(landed: (navigation: {type: string; to: {url: URL}; from: null}) => void) => void>(),
        seedFromUrl: vi.fn<(params: URLSearchParams) => boolean>(),
    };
});

vi.mock('$app/environment', () => ({browser: false, dev: true, building: false, version: 'test'}));
vi.mock('$app/navigation', () => ({goto: mocks.goto, afterNavigate: mocks.afterNavigate, beforeNavigate: vi.fn(), onNavigate: vi.fn(), preloadCode: vi.fn(() => Promise.resolve())}));
vi.mock('$app/stores', () => ({page: mocks.page}));
vi.mock('$lib/i18n', async () => {
    const {readable} = await import('svelte/store');
    return {_: readable((key: string) => key), i18nLoading: mocks.i18nLoading, initI18n: vi.fn()};
});
vi.mock('$lib/stores/app/auth', async () => {
    const {readable} = await import('svelte/store');
    return {
        auth: {checkAuth: vi.fn(() => new Promise<boolean>(() => {})), logout: mocks.authLogout},
        isAuthenticated: readable(true),
        isAuthInitialized: readable(true),
        // The redirect effect names it, so this must exist; `browser: false` keeps it from being called.
        isSignOutRequested: () => false,
    };
});
// ⚠️ Fragile by construction: this fake must keep the real `appBootstrap`'s SHAPE — a plain object
// whose state is exposed through enumerable getters over `$state` (`reactiveBox`). A legacy template
// tracks it only through `$.deep_read_state`, a `for…in` over those getters. If production turns
// `appBootstrap` into a class instance (prototype getters) or a Proxy, this fake stops mirroring how
// the real object is tracked, and the test can pass or fail for a reason that is not the gate:
// change the fake with the object, and re-run the negative control (pre-fix `$:` lines → red).
vi.mock('$lib/features/onboarding/appBootstrap.svelte', () => ({
    appBootstrap: {
        get state() {
            return mocks.bootstrap.state;
        },
        get error() {
            return null;
        },
        get loadedUserId() {
            return 'gate-user';
        },
        get ready() {
            return mocks.bootstrap.state === 'ready' || mocks.bootstrap.state === 'degraded';
        },
        load: vi.fn(() => new Promise<AppBootstrapState>(() => {})),
        resolveDestination: mocks.resolveDestination,
        reset: vi.fn(),
    },
}));
vi.mock('$lib/features/onboarding/onboardingRouteSettlement', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/features/onboarding/onboardingRouteSettlement')>()),
    runOwnedOnboardingRouteSettlement: mocks.runOwnedSettlement,
}));
vi.mock('$lib/features/onboarding/onboardingGuide.svelte', () => ({onboardingGuide: {active: null, maybeStartIntro: vi.fn()}}));
vi.mock('$lib/stores/app/navigationStore', () => ({trackNavigation: vi.fn(), syncCurrentLocation: vi.fn()}));
vi.mock('$lib/stores/dateRangeStore.svelte', () => ({seedFromUrl: mocks.seedFromUrl, getStart: () => '2025-12-30', getEnd: () => '2026-12-30'}));
vi.mock('$lib/stores/app/language', () => ({currentLanguage: {init: vi.fn()}}));
vi.mock('$lib/debug', () => ({debug: {log: vi.fn(), warn: vi.fn(), error: vi.fn(), info: vi.fn()}, isDebugEnabled: () => false}));
vi.mock('$lib/utils/storage', () => ({getUserStorage: vi.fn(() => 'false')}));
vi.mock('$lib/stores/app/donationPopupStore.svelte', () => ({donationPopup: {forceShow: vi.fn()}}));
vi.mock('$lib/features/update-check/updateCheckStore.svelte', () => ({updateAvailable: {show: vi.fn()}}));
vi.mock('$lib/features/update-check/updateCheck', () => ({checkForNewerRelease: vi.fn(() => Promise.resolve(null))}));
vi.mock('$lib/api', () => ({zodiosApi: {get_system_info_api_v1_system_info_get: vi.fn(() => new Promise(() => {}))}}));
vi.mock('$lib/features/instance/instanceConfig.svelte', () => ({instanceConfig: {load: vi.fn(() => new Promise<void>(() => {}))}}));
vi.mock('$lib/components/layout/Sidebar.svelte', () => ({default: mocks.noopComponent}));
vi.mock('$lib/components/layout/Header.svelte', () => ({default: mocks.noopComponent}));
vi.mock('$lib/features/onboarding/components/OnboardingBootstrapBanner.svelte', () => ({default: mocks.noopComponent}));
vi.mock('$lib/features/onboarding/components/OnboardingOverlayHost.svelte', () => ({default: mocks.noopComponent}));
vi.mock('$lib/features/onboarding/components/DeferredAppPopups.svelte', () => ({default: mocks.noopComponent}));
vi.mock('$lib/features/instance/components/InstanceNotices.svelte', () => ({default: mocks.noopComponent}));
// The instance block (H, CP6): the same shape as the real store, a plain object with an enumerable getter over `$state`,
// which is what the legacy template's `$.deep_read_state` reads; the page is a stub with a testid of its own.
vi.mock('$lib/features/instance/instanceBlock.svelte', () => ({
    instanceBlock: {
        get blocked() {
            return mocks.block.blocked;
        },
        markBlocked: vi.fn(),
        clear: vi.fn(),
    },
}));
vi.mock('$lib/features/instance/components/InstanceBlockedPage.svelte', async () => ({default: (await import('$test/harness/InstanceBlockedPageStub.svelte')).default}));
vi.mock('$lib/features/instance/userLimit.svelte', () => ({
    userLimit: {
        get exceeded() {
            return mocks.limit.exceeded;
        },
    },
}));
vi.mock('$lib/features/instance/components/UserLimitPage.svelte', async () => ({default: (await import('$test/harness/UserLimitPageStub.svelte')).default}));

import {cleanup, fireEvent, render, screen, waitFor, within} from '$test/component';
import {assertEffectsRun} from '$test/runes.svelte';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import AppLayoutGateHarness from '$test/harness/AppLayoutGateHarness.svelte';
import layoutSource from './+layout.svelte?raw';

const REQUESTED_PATH = '/dashboard';
const WELCOME_REDIRECT = '/welcome?returnTo=%2Fdashboard';

/** Mount at `/dashboard` while the bootstrap is still loading, and prove the gate is holding. */
async function mountWhileLoading(): Promise<void> {
    render(AppLayoutGateHarness);
    await tick();
    expect(screen.getByTestId('app-bootstrap-loading')).toBeInTheDocument();
    expect(screen.queryByTestId('app-shell')).toBeNull();
    // Not ready yet: the gate has not asked where to go, it holds the requested path.
    expect(mocks.resolveDestination).not.toHaveBeenCalled();
}

/** Settle the bootstrap the way `load()` does, then flush: a flush, not a clock wait. */
async function settleBootstrap(): Promise<void> {
    mocks.bootstrap.state = 'ready';
    await tick();
}

/** Isolation: nothing navigated, so whatever the DOM shows was chosen by the template gate. */
function expectNothingNavigated(): void {
    expect(mocks.goto).not.toHaveBeenCalled();
    expect(mocks.runOwnedSettlement).not.toHaveBeenCalled();
}

beforeEach(() => {
    // Negative assertions below would pass vacuously in an environment where effects never run.
    assertEffectsRun();
    mocks.bootstrap.state = 'loading';
    mocks.block.blocked = false;
    mocks.limit.exceeded = false;
    mocks.authLogout.mockClear();
    mocks.i18nLoading.set(false);
    mocks.page.set({route: {id: '/(app)/dashboard'}, url: new URL('http://librefolio.test/dashboard')});
    toasts.clear();
    mocks.resolveDestination.mockReset();
    mocks.goto.mockClear();
    mocks.runOwnedSettlement.mockClear();
});

afterEach(() => {
    cleanup();
    toasts.clear();
});

// A badge («1Y») rolls on when the page is loaded again on another day; the address still holds the dates it had, and left
// there they would read as somebody's link at the next reload.
describe('(app) layout — the period in the address of a page just loaded', () => {
    it.each([
        {behind: true, search: '?q=x&start=2025-12-30&end=2026-12-30'},
        {behind: false, search: '?q=x&start=2025-12-29&end=2026-12-29'},
    ])('the store says it is behind: $behind', async ({behind, search}) => {
        history.replaceState(null, '', '/assets?q=x&start=2025-12-29&end=2026-12-29');
        mocks.seedFromUrl.mockReturnValue(behind);
        render(AppLayoutGateHarness);
        const landed = mocks.afterNavigate.mock.lastCall![0];
        landed({type: 'enter', to: {url: new URL(window.location.href)}, from: null});
        expect(mocks.seedFromUrl).toHaveBeenCalledTimes(1);
        expect(window.location.search).toBe(search);
        history.replaceState(null, '', '/');
        mocks.seedFromUrl.mockReset();
    });
});

describe('(app) layout route gate — the bootstrap settling re-runs the gate (workstream J)', () => {
    it('shows onboarding-redirecting, not the requested page, when the settled bootstrap resolves a redirect', async () => {
        mocks.resolveDestination.mockImplementation((path) => (path === REQUESTED_PATH ? WELCOME_REDIRECT : path));
        await mountWhileLoading();

        await settleBootstrap();

        expect(screen.queryByTestId('app-shell'), 'the requested page shell painted while a redirect is due').toBeNull();
        expect(screen.getByTestId('onboarding-redirecting')).toBeInTheDocument();
        expect(screen.queryByTestId('app-bootstrap-loading')).toBeNull();
        expect(screen.queryByTestId('app-layout-requested-page')).toBeNull();
        expect(mocks.resolveDestination).toHaveBeenCalledWith(REQUESTED_PATH);
        expectNothingNavigated();
    });

    it('control: paints the requested page when the settled bootstrap resolves the same path', async () => {
        mocks.resolveDestination.mockImplementation((path) => path);
        await mountWhileLoading();

        await settleBootstrap();

        expect(screen.queryByTestId('onboarding-redirecting')).toBeNull();
        expect(screen.queryByTestId('app-bootstrap-loading')).toBeNull();
        const shell = screen.getByTestId('app-shell');
        expect(within(shell).getByTestId('app-layout-requested-page')).toBeInTheDocument();
        // The page is let through because the gate asked and got the same path back, not because it never re-ran.
        expect(mocks.resolveDestination).toHaveBeenCalledWith(REQUESTED_PATH);
        expectNothingNavigated();
    });
});

// svelte-i18n 4 reports a language switch whose catalogue is still in flight after its 200 ms
// `loadingDelay` as loading. The layout swapped its whole content for the placeholder on every such
// report, so the requested page was torn down and rebuilt, and the rebuild re-read persisted state: a
// language picked in Welcome was lost (`e2e/auth.spec.ts`, 3c). Only the first dictionary may hold
// the app back; this mounts after it, with the dictionary ready.
describe('(app) layout — a later catalogue load keeps the requested page mounted (workstream O)', () => {
    it('keeps the very same requested-page node through a catalogue load that starts after i18n was ready', async () => {
        mocks.resolveDestination.mockImplementation((path) => path);
        mocks.bootstrap.state = 'ready';
        render(AppLayoutGateHarness);
        await tick();
        const requestedPage = within(screen.getByTestId('app-shell')).getByTestId('app-layout-requested-page');

        mocks.i18nLoading.set(true);
        await tick();
        expect(requestedPage, 'a later catalogue load tore the requested page down').toBeInTheDocument();

        mocks.i18nLoading.set(false);
        await tick();
        expect(screen.getByTestId('app-layout-requested-page'), 'the requested page was rebuilt after the load').toBe(requestedPage);
        expectNothingNavigated();
    });
});

// The hosting provider blocked the instance (workstream H, CP6): the first `423 instance_blocked` turns
// `instanceBlock.blocked` on, and the layout shows the block page instead of the app, before every bootstrap branch,
// so that the app shell never starts and its requests never pile up refusals.
describe('(app) layout — the instance block wins over the bootstrap (workstream H, CP6)', () => {
    /** The block page is the one branch on screen: no bootstrap wrapper, no shell, no requested page. */
    async function expectOnlyTheBlockPage(): Promise<void> {
        expect(await screen.findByTestId('instance-blocked-page-stub')).toBeInTheDocument();
        for (const testId of ['app-bootstrap-loading', 'onboarding-redirecting', 'welcome-shell', 'app-shell', 'app-layout-requested-page']) {
            expect(screen.queryByTestId(testId), `${testId} is on screen beside the block page`).toBeNull();
        }
        // The page holds its own toast container (its stand-in here holds none): the layout adds no second one.
        expect(screen.queryAllByTestId('toast-region')).toHaveLength(0);
    }

    it.each(['loading', 'blocked', 'ready', 'degraded'] as const)('shows the block page, not the app, while the bootstrap is %s', async (state) => {
        mocks.resolveDestination.mockImplementation((path) => path);
        mocks.bootstrap.state = state;
        mocks.block.blocked = true;

        render(AppLayoutGateHarness);
        await tick();

        await expectOnlyTheBlockPage();
        expectNothingNavigated();
    });

    it('replaces the running app at the first refusal, and gives it back when the flag is cleared', async () => {
        mocks.resolveDestination.mockImplementation((path) => path);
        mocks.bootstrap.state = 'ready';
        render(AppLayoutGateHarness);
        await tick();
        expect(within(screen.getByTestId('app-shell')).getByTestId('app-layout-requested-page'), 'Barrier: the app runs').toBeInTheDocument();
        expect(screen.queryByTestId('instance-blocked-page-stub')).toBeNull();

        mocks.block.blocked = true;
        await tick();
        await expectOnlyTheBlockPage();

        mocks.block.blocked = false;
        await tick();
        expect(within(screen.getByTestId('app-shell')).getByTestId('app-layout-requested-page')).toBeInTheDocument();
        expect(screen.queryByTestId('instance-blocked-page-stub')).toBeNull();
        expectNothingNavigated();
    });

    it("hands the block page the layout's logout", async () => {
        mocks.bootstrap.state = 'ready';
        mocks.block.blocked = true;
        render(AppLayoutGateHarness);
        await tick();

        await fireEvent.click(await screen.findByTestId('instance-blocked-page-stub'));

        expect(mocks.authLogout, 'the logout button of the block page signs the user out').toHaveBeenCalledTimes(1);
    });
});

// A sign-out that fails leaves the user where they were and says so with a toast: each screen of the layout that can
// ask for one needs a toast container, and two would show the message twice.
describe('(app) layout — one toast container on each screen that signs out', () => {
    async function expectOneToast(): Promise<void> {
        toasts.error('owned fixture');

        expect(screen.queryAllByTestId('toast-region'), 'one toast container on this screen').toHaveLength(1);
        await waitFor(() => expect(screen.queryAllByTestId('toast-error')).toHaveLength(1));
    }

    it('on the welcome screen', async () => {
        mocks.resolveDestination.mockImplementation((path) => path);
        mocks.page.set({route: {id: '/(app)/welcome'}, url: new URL('http://librefolio.test/welcome')});
        mocks.bootstrap.state = 'ready';
        render(AppLayoutGateHarness);
        await tick();
        expect(within(screen.getByTestId('welcome-shell')).getByTestId('app-layout-requested-page'), 'premise: the welcome branch is on screen').toBeInTheDocument();

        await expectOneToast();
    });

    it('on the screen of a setup that cannot be loaded', async () => {
        mocks.bootstrap.state = 'blocked';
        render(AppLayoutGateHarness);
        await tick();
        expect(screen.getByTestId('onboarding-bootstrap-blocked'), 'premise: the blocked screen is on screen').toBeInTheDocument();

        await expectOneToast();
    });

    it('in the running app', async () => {
        mocks.resolveDestination.mockImplementation((path) => path);
        mocks.bootstrap.state = 'ready';
        render(AppLayoutGateHarness);
        await tick();
        expect(screen.getByTestId('app-shell'), 'premise: the app shell is on screen').toBeInTheDocument();

        await expectOneToast();
    });
});

// The two pages replace the app in rare states only, and the block page carries the backups and their table: the
// layout, which every page loads, names them with `import()` alone.
describe('(app) layout — the instance pages are loaded only when they are shown (FS-A4)', () => {
    const PAGES = ['InstanceBlockedPage', 'UserLimitPage'] as const;

    it.each(PAGES)('names %s with a dynamic import and with no static one', (name) => {
        const specifier = `\\$lib/features/instance/components/${name}\\.svelte`;

        expect(layoutSource).not.toMatch(new RegExp(`^[ \\t]*import\\s+(?!type\\s)[^;(]*?['"]${specifier}['"]`, 'm'));
        expect(layoutSource).toMatch(new RegExp(`import\\(\\s*['"]${specifier}['"]\\s*\\)`));
    });

    it('shows the account-limit page, not the app, once it has loaded', async () => {
        mocks.resolveDestination.mockImplementation((path) => path);
        mocks.bootstrap.state = 'ready';
        mocks.limit.exceeded = true;

        render(AppLayoutGateHarness);

        expect(await screen.findByTestId('user-limit-page-stub')).toBeInTheDocument();
        expect(screen.queryByTestId('instance-blocked-page-stub')).toBeNull();
        expect(screen.queryAllByTestId('toast-region'), 'the page holds its own toast container: the layout adds none').toHaveLength(0);
        expect(screen.queryByTestId('app-shell')).toBeNull();
        expectNothingNavigated();
    });

    it('offers a reload, not an endless spinner, when a page cannot be fetched', async () => {
        vi.resetModules();
        vi.doMock('$lib/features/instance/components/UserLimitPage.svelte', () => {
            throw new Error('the chunk is not there');
        });
        mocks.bootstrap.state = 'ready';
        mocks.limit.exceeded = true;

        render(AppLayoutGateHarness);

        expect(await screen.findByTestId('server-unreachable-retry')).toBeInTheDocument();
        expect(screen.queryByTestId('app-instance-page-loading')).toBeNull();
        expect(screen.queryByTestId('app-shell')).toBeNull();
        vi.doUnmock('$lib/features/instance/components/UserLimitPage.svelte');
    });
});
