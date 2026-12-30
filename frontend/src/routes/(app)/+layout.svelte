<script lang="ts">
    import {onMount, untrack, type Component, type Snippet} from 'svelte';
    import {browser} from '$app/environment';
    import {page} from '$app/stores';
    import {afterNavigate, beforeNavigate, goto, onNavigate, preloadCode} from '$app/navigation';
    import {_, i18nLoading, initI18n} from '$lib/i18n';
    import {syncCurrentLocation, trackNavigation} from '$lib/stores/app/navigationStore';
    import {pageBusy} from '$lib/stores/app/pageBusy.svelte';
    import {getEnd, getStart, seedFromUrl} from '$lib/stores/dateRangeStore.svelte';
    import {replaceHistoryDateRange} from '$lib/utils/url/dateRangeUrl';
    import {currentLanguage} from '$lib/stores/app/language';
    import {auth, isAuthenticated, isAuthInitialized, isSignOutRequested} from '$lib/stores/app/auth';
    import {appBootstrap} from '$lib/features/onboarding/appBootstrap.svelte';
    import {createOnboardingRouteSettlementCoordinator, runOwnedOnboardingRouteSettlement} from '$lib/features/onboarding/onboardingRouteSettlement';
    import {debug, isDebugEnabled} from '$lib/debug';
    import {getUserStorage} from '$lib/utils/storage';
    import Sidebar from '$lib/components/layout/Sidebar.svelte';
    import Header from '$lib/components/layout/Header.svelte';
    import ToastContainer from '$lib/components/ui/feedback/ToastContainer.svelte';
    import {donationPopup} from '$lib/stores/app/donationPopupStore.svelte';
    import {updateAvailable} from '$lib/features/update-check/updateCheckStore.svelte';
    import {checkForNewerRelease} from '$lib/features/update-check/updateCheck';
    import {zodiosApi} from '$lib/api';
    import {get} from 'svelte/store';
    import OnboardingBootstrapBlock from '$lib/features/onboarding/components/OnboardingBootstrapBlock.svelte';
    import OnboardingBootstrapBanner from '$lib/features/onboarding/components/OnboardingBootstrapBanner.svelte';
    import OnboardingOverlayHost from '$lib/features/onboarding/components/OnboardingOverlayHost.svelte';
    import DeferredAppPopups from '$lib/features/onboarding/components/DeferredAppPopups.svelte';
    import {onboardingGuide} from '$lib/features/onboarding/onboardingGuide.svelte';
    import {loginUrl} from '$lib/utils/internalPath';
    import ServerUnreachable from '$lib/components/layout/ServerUnreachable.svelte';
    import InstanceNotices from '$lib/features/instance/components/InstanceNotices.svelte';
    import {userLimit} from '$lib/features/instance/userLimit.svelte';
    import {instanceConfig} from '$lib/features/instance/instanceConfig.svelte';
    import {instanceBlock} from '$lib/features/instance/instanceBlock.svelte';

    let {children}: {children?: Snippet} = $props();

    // The static demo's bar (SD-3). `__LF_DEMO__` is false in every other build, which then holds none of its code.
    const demoBar = __LF_DEMO__ ? import('$lib/features/demo/DemoBar.svelte') : null;

    // Sidebar state for mobile
    let sidebarOpen = $state(false);

    // Sidebar collapsed state
    let sidebarCollapsed = $state(false);

    // Running app version, fetched for the admin-only update prompt (F14)
    let appVersion = $state('');
    // Intentionally non-reactive: releasing ownership must not replay the snapshot just settled.
    const onboardingRouteSettlement = createOnboardingRouteSettlementCoordinator();

    // Initialize i18n
    initI18n();

    // As in the root layout: only the first dictionary shows the loading screen. A later
    // language switch keeps the app mounted, so no page is rebuilt and no draft is lost.
    let i18nBooted = $state(false);
    $effect.pre(() => {
        if (!$i18nLoading) i18nBooted = true;
    });

    // The Refresh button waits for the big requests of its own page only (Y11): a new route drops the old page's
    // tokens before the new page mounts. A change of parameter on the same route (asset 1 → asset 2) keeps them.
    onNavigate((nav) => {
        if (nav.from?.route.id !== nav.to?.route.id) pageBusy.reset();
    });

    // The page being left may have changed its address behind SvelteKit's back (a bare history.replaceState for the
    // period): the stack records where it really is, so ← brings it back with its period and filters. The browser's
    // own Back/Forward already moved window.location, so those are left to trackNavigation.
    beforeNavigate((nav) => {
        if (nav.type === 'popstate' || nav.type === 'leave') return;
        syncCurrentLocation(window.location.pathname + window.location.search);
    });

    // Track SPA navigation depth for smart back-navigation
    afterNavigate((nav) => {
        const url = nav.to?.url;
        const from = nav.from?.url;
        trackNavigation(nav.type, url ? url.pathname + url.search : undefined, from ? from.pathname + from.search : undefined);
        // On fresh page load (enter = bookmark/refresh/direct link), seed global date range from URL
        if (nav.type === 'enter' && url) {
            if (seedFromUrl(url.searchParams)) replaceHistoryDateRange(getStart(), getEnd());
        }
    });

    onMount(async () => {
        debug.log('AppLayout', 'onMount started');

        // The public configuration of the instance: no session needed, and it never holds the start up
        void instanceConfig.load();

        // Sync language store with i18n after mount
        currentLanguage.init();

        // Load sidebar collapsed state from user-scoped localStorage
        if (browser) {
            const saved = getUserStorage('sidebar-collapsed', 'false');
            sidebarCollapsed = saved === 'true';
        }

        // Debug-only console command to force the donation popup open, without needing
        // 50 real logins. Not shipped in production builds (see $lib/debug).
        //   window.librefolioDebug.showDonationPopup()
        if (browser && isDebugEnabled()) {
            window.librefolioDebug = {
                ...window.librefolioDebug,
                showDonationPopup: () => donationPopup.forceShow(),
                // F14: force the update-available modal with a fake future release
                showUpdateModal: () => updateAvailable.show({version: '99.0.0', url: 'https://github.com/Librefolio/LibreFolio/releases', name: 'Debug test'}),
            };
            debug.log('AppLayout', 'Registered window.librefolioDebug.showDonationPopup()/.showUpdateModal()');
        }

        // Who is signed in: only a 401 leads to the login, and it keeps the page asked for.
        if (browser) await checkAuthAndStart();
    });

    /**
     * A server that has not answered after this long gets the retry panel. The check itself goes on: a
     * late answer still starts the app (or leads to the login), and Retry overtakes it.
     */
    const AUTH_SLOW_MS = 5000;
    // The retry panel is on screen: the server was slow, down or answering 5xx.
    let authUnreachable = $state(false);
    // A check younger than AUTH_SLOW_MS is in flight: Retry stays disabled, the panel busy.
    let authCheckBusy = $state(false);

    function currentPath(): string {
        const {pathname, search} = get(page).url;
        return pathname + search;
    }

    async function checkAuthAndStart(): Promise<void> {
        debug.log('AppLayout', 'Starting auth check');
        authCheckBusy = true;
        const slowTimer = setTimeout(() => {
            authUnreachable = true;
            authCheckBusy = false;
        }, AUTH_SLOW_MS);
        const outcome = await auth.checkAuth();
        clearTimeout(slowTimer);
        debug.log('AppLayout', 'Auth check result:', outcome);
        // A newer check (a Retry) owns the screen; this answer changes nothing.
        if (outcome === 'superseded') return;
        authCheckBusy = false;
        if (outcome === 'unreachable') {
            authUnreachable = true;
            return;
        }
        authUnreachable = false;
        if (outcome === 'unauthenticated') {
            debug.log('AppLayout', 'Not authenticated, redirecting to the login');
            goto(loginUrl(currentPath()));
            return;
        }
        await startAuthenticatedApp();
    }

    async function startAuthenticatedApp(): Promise<void> {
        debug.log('AppLayout', 'Loading authenticated app bootstrap');
        await loadAndSettleOnboardingRoute();

        // Preload JS for common routes in background so navigation
        // is instant — only code is prefetched, data is still lazy.
        Promise.all(['/dashboard', '/fx', '/assets', '/brokers', '/transactions', '/settings', '/files', '/tools'].map((r) => preloadCode(r).catch(() => {}))).catch(() => {});

        // F14: admins only — probe GitHub for a newer stable release
        // (throttled to once an hour, CHECK_INTERVAL_MS in updateCheck.ts;
        // silent on offline installs).
        if (get(auth).user?.is_superuser) {
            void (async () => {
                try {
                    const info = await zodiosApi.get_system_info_api_v1_system_info_get();
                    appVersion = info.app_version;
                    const release = await checkForNewerRelease(info.app_version);
                    if (release) updateAvailable.show(release);
                } catch {
                    // system info unreachable — no prompt
                }
            })();
        }
    }

    // Redirect when the session ends after initialization. A sign-out the user asked for goes to a plain login; a
    // session that ended on its own (a 401 seen by the store) keeps the page to come back to.
    $effect.pre(() => {
        if (!browser || !$isAuthInitialized || $isAuthenticated) return;
        const {pathname, search} = $page.url;
        untrack(() => {
            debug.log('AppLayout', 'Reactive redirect triggered');
            goto(isSignOutRequested() ? '/' : loginUrl(pathname + search));
        });
    });

    // The route gate follows the bootstrap when it settles. Everything else the destination reads (the guide, the
    // bootstrap's own resolver) is read untracked: it is asked again when the path, the welcome route or `ready` change,
    // not whenever its inner state moves under a page the user is already on.
    const bootstrapReady = $derived(appBootstrap.ready);
    const isWelcomeRoute = $derived($page.route.id === '/(app)/welcome');
    const requestedPath = $derived($page.url.pathname + $page.url.search);
    const onboardingDestination = $derived.by(() => {
        const ready = bootstrapReady;
        const welcome = isWelcomeRoute;
        const path = requestedPath;
        return untrack(() => {
            if (ready && welcome && onboardingGuide.active?.flow === 'intro_tour') return '/dashboard';
            return ready ? appBootstrap.resolveDestination(path) : path;
        });
    });
    const onboardingRouteReady = $derived(isWelcomeRoute || !bootstrapReady || onboardingDestination === requestedPath);

    // A navigation after the first settlement: claim it, then redirect or offer the intro tour. Only the values read
    // here are dependencies; what they lead to (the claim, `ready`, `state`) is read untracked.
    $effect.pre(() => {
        const authenticated = $isAuthenticated;
        const welcome = isWelcomeRoute;
        const path = requestedPath;
        const destination = onboardingDestination;
        const routeReady = onboardingRouteReady;
        untrack(() => {
            if (!browser || !authenticated || !appBootstrap.ready || welcome) return;
            if (!onboardingRouteSettlement.claimReactive({state: appBootstrap.state, currentPath: path, isWelcomeRoute: welcome, destination})) return;
            if (!routeReady) {
                void goto(destination, {replaceState: true});
            } else {
                onboardingGuide.maybeStartIntro();
            }
        });
    });

    function toggleSidebar() {
        sidebarOpen = !sidebarOpen;
    }

    function setSidebarOpen(open: boolean) {
        sidebarOpen = open;
    }

    async function loadAndSettleOnboardingRoute(force = false): Promise<void> {
        await runOwnedOnboardingRouteSettlement({
            coordinator: onboardingRouteSettlement,
            loadBootstrap: () => appBootstrap.load(force),
            readSettlementInput: (state) => ({
                state,
                currentPath: $page.url.pathname + $page.url.search,
                isWelcomeRoute: $page.route.id === '/(app)/welcome',
                resolveDestination: (path) => appBootstrap.resolveDestination(path),
                navigate: (destination, options) => goto(destination, options),
                startIntro: () => onboardingGuide.maybeStartIntro(),
            }),
        });
    }

    async function retryBootstrap(): Promise<void> {
        await loadAndSettleOnboardingRoute(true);
    }

    async function logout(): Promise<void> {
        await auth.logout();
    }
</script>

<!-- A page that takes the whole app's place in a rare state: its code is asked for only then, so no other load carries
     it (FS-A4; the block page brings the backups and their table). -->
{#snippet instancePage(loading: Promise<{default: Component<{onlogout: () => Promise<void>}>}>)}
    {#await loading}
        <div class="min-h-screen flex items-center justify-center bg-lf-app" data-testid="app-instance-page-loading">
            <div class="text-lf-link text-xl">{$_('common.loading')}</div>
        </div>
    {:then { default: InstancePage }}
        <InstancePage onlogout={logout} />
    {:catch}
        <!-- The code did not arrive (server gone, or a newer release): a reload asks for the current files -->
        <ServerUnreachable busy={false} onretry={() => window.location.reload()} />
    {/await}
{/snippet}

{#if !i18nBooted}
    <!-- Loading screen while the first translations load -->
    <div class="min-h-screen flex items-center justify-center bg-lf-app">
        <div class="text-lf-link text-xl">{$_('common.loading')}</div>
    </div>
{:else if $isAuthenticated && instanceBlock.blocked}
    <!-- The hosting provider blocked this instance: the block page instead of the app, before its bootstrap -->
    {@render instancePage(import('$lib/features/instance/components/InstanceBlockedPage.svelte'))}
{:else if $isAuthenticated && userLimit.exceeded}
    <!-- More active accounts than the plan holds (A5-7): the choice for an administrator, the wait for anyone else, before the app's bootstrap -->
    {@render instancePage(import('$lib/features/instance/components/UserLimitPage.svelte'))}
{:else if $isAuthenticated && appBootstrap.state === 'blocked'}
    <OnboardingBootstrapBlock error={appBootstrap.error} onretry={retryBootstrap} onlogout={logout} />
{:else if $isAuthenticated && !appBootstrap.ready}
    <div class="min-h-screen flex items-center justify-center bg-lf-app" data-testid="app-bootstrap-loading">
        <div class="text-lf-link text-xl">{$_('common.loading')}</div>
    </div>
{:else if $isAuthenticated && !onboardingRouteReady}
    <div class="min-h-screen flex items-center justify-center bg-lf-app" data-testid="onboarding-redirecting">
        <div class="text-lf-link text-xl">{$_('common.loading')}</div>
    </div>
{:else if $isAuthenticated && isWelcomeRoute}
    <div class="min-h-screen bg-lf-app" data-testid="welcome-shell">
        {@render children?.()}
    </div>
    <ToastContainer />
{:else if $isAuthenticated}
    <div class="min-h-screen bg-lf-app" inert={onboardingGuide.active?.flow === 'intro_tour'} data-guide-inert={onboardingGuide.active?.flow === 'intro_tour' ? 'true' : 'false'} data-testid="app-shell">
        {#if demoBar}{#await demoBar then { default: DemoBar }}<DemoBar />{/await}{/if}

        <!-- Sidebar -->
        <Sidebar bind:isOpen={sidebarOpen} bind:collapsed={sidebarCollapsed} />

        <!-- Main Content Area -->
        <div class="min-h-screen flex flex-col transition-all duration-300 {sidebarCollapsed ? 'lg:ml-16 lg:[--lf-content-left:4rem]' : 'lg:ml-64 lg:[--lf-content-left:16rem]'}">
            <!-- Header -->
            <Header onToggleSidebar={toggleSidebar} {sidebarOpen} guideActive={onboardingGuide.active !== null} routeKey={$page.url.pathname + $page.url.search} />

            <!-- Page Content -->
            <main class="flex-1 p-4 lg:p-6">
                {#if appBootstrap.state === 'degraded'}
                    <OnboardingBootstrapBanner error={appBootstrap.error} onretry={retryBootstrap} />
                {/if}
                <InstanceNotices />
                {@render children?.()}
            </main>
            <!-- Room for the floating selection bar of the tables (DataTableToolbar, `--lf-selbar-space`): the last row is never hidden behind it. -->
            <div class="shrink-0" aria-hidden="true" style="height: var(--lf-selbar-space, 0px)"></div>
        </div>
    </div>
    <ToastContainer />
    <OnboardingOverlayHost currentPath={$page.url.pathname + $page.url.search} onrequestsidebar={setSidebarOpen} />
    <DeferredAppPopups guideActive={onboardingGuide.active !== null} currentVersion={appVersion} />
{:else if authUnreachable}
    <ServerUnreachable busy={authCheckBusy} onretry={() => void checkAuthAndStart()} />
{:else}
    <!-- Loading while checking auth -->
    <div class="min-h-screen flex items-center justify-center bg-lf-app" data-testid="app-auth-checking">
        <div class="text-lf-link text-xl">{$_('nav.checkingAuthentication')}</div>
    </div>
{/if}
