<script lang="ts">
    import {page} from '$app/stores';
    import {browser} from '$app/environment';
    import {onDestroy, onMount} from 'svelte';
    import {_} from '$lib/i18n';
    import {auth} from '$lib/stores/app/auth';
    import {securityChecks} from '$lib/features/settings/security/securityChecks.svelte';
    import {getUserStorage, setUserStorage} from '$lib/utils/storage';
    import {userSettings} from '$lib/stores/app/settings';
    import {resetNavDepth} from '$lib/stores/app/navigationStore';
    import {ArrowRightLeft, BarChart3, Briefcase, Coins, Files, LayoutDashboard, LogOut, Settings, User, Wrench} from 'lucide-svelte';
    import {APP_VERSION} from '$lib/version';
    import {guideAnchor, guideAnchors} from '$lib/features/onboarding/guideAnchors.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import CloseButton from '$lib/components/ui/button/CloseButton.svelte';
    import {changelogModal} from '$lib/features/changelog/changelogModalStore.svelte';
    import {notify} from '$lib/stores/app/notify.svelte';
    import ConnectionSecurityIndicator from './ConnectionSecurityIndicator.svelte';
    import LegalLinks from '$lib/features/legal/LegalLinks.svelte';

    interface Props {
        /** Mobile sidebar state (bindable so the parent can control it). */
        isOpen?: boolean;
        /** Collapsed state (icons only), bindable and persisted in localStorage. */
        collapsed?: boolean;
    }

    let {isOpen = $bindable(false), collapsed = $bindable(false)}: Props = $props();

    // Current path for active state
    const currentPath = $derived($page.url.pathname);

    // Load collapsed state from user-scoped localStorage on mount
    onMount(() => {
        if (browser) {
            const saved = getUserStorage('sidebar-collapsed', 'false');
            collapsed = saved === 'true';
        }
    });

    // The app's one changelog window lives as long as the sidebar that mounts it (A-CL1)
    onDestroy(() => changelogModal.close());

    /** The window brings the changelog with it: loaded when first asked for, then kept (FS-A3). */
    let ChangelogModal = $state.raw<typeof import('./ChangelogModal.svelte').default | null>(null);
    $effect(() => {
        if (!changelogModal.open || ChangelogModal) return;
        import('./ChangelogModal.svelte').then(
            (module) => (ChangelogModal = module.default),
            () => {
                // Closed again, so that the next click asks once more.
                changelogModal.close();
                notify({name: 'app.changelog.load-failed', toast: {variant: 'error', message: $_('changelog.loadFailed')}});
            },
        );
    });

    // Navigation groups
    // Group 1: My Portfolio (user-specific data)
    const portfolioItems = [
        {href: '/dashboard', icon: LayoutDashboard, labelKey: 'nav.dashboard'},
        {href: '/brokers', icon: Briefcase, labelKey: 'brokers.title'},
        {href: '/transactions', icon: ArrowRightLeft, labelKey: 'transactions.title'},
        {href: '/tools', icon: Wrench, labelKey: 'tools.title'},
    ];

    // Group 2: Market Data (global/shared data)
    const marketDataItems = [
        {href: '/assets', icon: BarChart3, labelKey: 'common.assets'},
        {href: '/fx', icon: Coins, labelKey: 'fx.title'},
    ];

    // Group 3: Files & Settings
    const utilityItems = [
        {href: '/files', icon: Files, labelKey: 'uploads.title'},
        {href: '/settings', icon: Settings, labelKey: 'nav.settings'},
    ];

    // All items flat for active check
    const allNavItems = [...portfolioItems, ...marketDataItems, ...utilityItems];

    // Active item of the current path
    const activeHref = $derived(allNavItems.find((item) => currentPath === item.href || currentPath.startsWith(item.href + '/'))?.href ?? '');

    // CF-7d: an administrator's things to look at mark the «Settings» entry, where the path of dots begins. The
    // connection line below loads them.
    const settingsAttention = $derived($auth.user?.is_superuser === true ? securityChecks.totalCount : 0);
    const settingsSeverity = $derived(settingsAttention > 0 ? securityChecks.totalSeverity : null);

    // Get avatar URL safely from user settings
    const avatarUrl = $derived($userSettings?.avatar_url as string | null | undefined);
    // An avatar that cannot load gives way to the silhouette.
    let failedAvatar = $state<string | null>(null);

    async function handleLogout() {
        await auth.logout();
    }

    function toggleCollapsed() {
        collapsed = !collapsed;
        if (browser) {
            setUserStorage('sidebar-collapsed', String(collapsed));
        }
    }

    /** The connection-security details need the full width (plan 36). */
    function expandSidebar() {
        if (collapsed) toggleCollapsed();
    }

    function closeSidebar() {
        isOpen = false;
        resetNavDepth();
    }

    // The collapse toggle is a Button, and a component takes no action: it registers its own element as the guide's
    // anchor of the navigation step (the target is the button itself, `sidebar-collapse-toggle`).
    let collapseToggle = $state<HTMLElement>();

    $effect(() => {
        if (collapseToggle) return guideAnchors.register('nav.toggle.desktop', collapseToggle);
    });

    function navigationAnchorId(href: string): string {
        return `nav.${href.slice(1).replaceAll('/', '.')}`;
    }

    function navigationTestId(href: string): string {
        return `nav-${href.slice(1).replaceAll('/', '-')}`;
    }
</script>

<!-- Mobile Overlay -->
{#if isOpen}
    <div class="fixed inset-0 bg-lf-overlay z-40 lg:hidden" onclick={closeSidebar} onkeydown={(e) => e.key === 'Escape' && closeSidebar()} role="button" tabindex="-1" aria-label={$_('nav.closeSidebar')}></div>
{/if}

<!-- Sidebar -->
<nav
    class="fixed left-0 top-0 h-screen bg-lf-bar text-lf-bar-text flex flex-col z-50 transform transition-all duration-300 ease-in-out overflow-hidden safe-top
		{collapsed ? 'w-16' : 'w-64'}
		{isOpen ? 'translate-x-0' : '-translate-x-full'} lg:translate-x-0"
>
    <!-- Logo Header: one with the green sidebar (D-T17); the logo keeps its white tile (N1). The row's padding plus the
         toggle's own keep the logo where it was (16 px from the edges). -->
    <div class="px-1 py-2 flex items-center text-lf-on-brand {collapsed ? 'justify-center' : 'justify-between'}" data-testid="sidebar-brand">
        <!-- The logo is the collapse toggle: named by its action, the wordmark is its rich word (85 BTN-2d, C1 + C6). The
             wordmark is in view, so the action shows as the help of a mouse rest; collapsed, the name itself shows. -->
        <Button
            bind:element={collapseToggle}
            variant="bar-ghost"
            label={collapsed ? $_('nav.expandSidebar') : $_('nav.collapseSidebar')}
            display={collapsed ? 'icon' : 'icon-text'}
            help={collapsed ? undefined : $_('nav.collapseSidebar')}
            tipPosition="right"
            onclick={toggleCollapsed}
            data-testid="sidebar-collapse-toggle"
        >
            {#snippet leading()}
                <span class="w-8 h-8 flex-shrink-0 rounded-lg flex items-center justify-center p-1 bg-lf-logo">
                    <img alt="" class="max-w-full max-h-full object-contain" src="/logo.png" />
                </span>
            {/snippet}
            {#snippet children()}
                <span class="ml-1.5 text-xl font-bold tracking-wide text-lf-on-brand">LibreFolio</span>
            {/snippet}
        </Button>
        <!-- Mobile close button -->
        {#if !collapsed}
            <div class="lg:hidden pr-2.5">
                <CloseButton variant="bar-ghost" size="lg" label={$_('nav.closeSidebar')} onclick={closeSidebar} />
            </div>
        {/if}
    </div>

    <!-- Navigation: the pages scroll when they do not fit (a strong zoom, a phone), with the bar hidden (SIDEBAR-SB of
         project 67): the shared `scrollbar-hidden` of app.css. The wheel, touch and Tab still scroll it. -->
    <div class="scrollbar-hidden flex-1 py-4 overflow-y-auto overflow-x-hidden" data-testid="sidebar-nav-scroll">
        <!-- Portfolio Group -->
        <ul>
            {#each portfolioItems as item (item.href)}
                {@const Icon = item.icon}
                <li>
                    <a
                        href={item.href}
                        data-testid={navigationTestId(item.href)}
                        use:guideAnchor={navigationAnchorId(item.href)}
                        onclick={() => {
                            closeSidebar();
                            resetNavDepth();
                        }}
                        class="flex items-center px-4 py-3 transition-all relative group focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-lf-bar-focus
						{collapsed ? 'justify-center' : 'space-x-3'}
						{activeHref === item.href ? 'bg-lf-bar-active text-lf-on-bar-active border-l-4 border-lf-bar-indicator' : 'text-lf-bar-text hover:bg-lf-bar-hover'}"
                        title={collapsed ? $_(item.labelKey) : ''}
                    >
                        <Icon size={20} class="flex-shrink-0" />
                        {#if !collapsed}
                            <span class="whitespace-nowrap">{$_(item.labelKey)}</span>
                        {/if}
                        {#if collapsed}
                            <span class="absolute left-full ml-2 px-2 py-1 bg-lf-inverse text-lf-on-inverse text-sm rounded opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap pointer-events-none z-50">
                                {$_(item.labelKey)}
                            </span>
                        {/if}
                    </a>
                </li>
            {/each}
        </ul>

        <!-- Divider -->
        <div class="my-3 mx-4 border-t border-lf-bar-line"></div>

        <!-- Market Data Group -->
        <ul>
            {#each marketDataItems as item (item.href)}
                {@const Icon = item.icon}
                <li>
                    <a
                        href={item.href}
                        data-testid={navigationTestId(item.href)}
                        use:guideAnchor={navigationAnchorId(item.href)}
                        onclick={() => {
                            closeSidebar();
                            resetNavDepth();
                        }}
                        class="flex items-center px-4 py-3 transition-all relative group focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-lf-bar-focus
						{collapsed ? 'justify-center' : 'space-x-3'}
						{activeHref === item.href ? 'bg-lf-bar-active text-lf-on-bar-active border-l-4 border-lf-bar-indicator' : 'text-lf-bar-text hover:bg-lf-bar-hover'}"
                        title={collapsed ? $_(item.labelKey) : ''}
                    >
                        <Icon size={20} class="flex-shrink-0" />
                        {#if !collapsed}
                            <span class="whitespace-nowrap">{$_(item.labelKey)}</span>
                        {/if}
                        {#if collapsed}
                            <span class="absolute left-full ml-2 px-2 py-1 bg-lf-inverse text-lf-on-inverse text-sm rounded opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap pointer-events-none z-50">
                                {$_(item.labelKey)}
                            </span>
                        {/if}
                    </a>
                </li>
            {/each}
        </ul>

        <!-- Divider -->
        <div class="my-3 mx-4 border-t border-lf-bar-line"></div>

        <!-- Files & Settings Group -->
        <ul>
            {#each utilityItems as item (item.href)}
                {@const Icon = item.icon}
                <li>
                    <a
                        href={item.href}
                        data-testid={navigationTestId(item.href)}
                        use:guideAnchor={navigationAnchorId(item.href)}
                        onclick={() => {
                            closeSidebar();
                            resetNavDepth();
                        }}
                        class="flex items-center px-4 py-3 transition-all relative group focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-lf-bar-focus
						{collapsed ? 'justify-center' : 'space-x-3'}
						{activeHref === item.href ? 'bg-lf-bar-active text-lf-on-bar-active border-l-4 border-lf-bar-indicator' : 'text-lf-bar-text hover:bg-lf-bar-hover'}"
                        title={collapsed ? $_(item.labelKey) : ''}
                    >
                        {#if item.href === '/settings' && settingsSeverity}
                            <span class="relative flex shrink-0">
                                <Icon size={20} />
                                <span class="absolute -right-1 -top-1 h-2 w-2 rounded-full ring-2 ring-lf-bar {settingsSeverity === 'error' ? 'bg-lf-bar-danger' : 'bg-lf-bar-warning'}" data-testid="sidebar-settings-attention-dot" data-severity={settingsSeverity} aria-hidden="true"></span>
                            </span>
                        {:else}
                            <Icon size={20} class="flex-shrink-0" />
                        {/if}
                        {#if !collapsed}
                            <span class="whitespace-nowrap">{$_(item.labelKey)}</span>
                        {/if}
                        {#if collapsed}
                            <span class="absolute left-full ml-2 px-2 py-1 bg-lf-inverse text-lf-on-inverse text-sm rounded opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap pointer-events-none z-50">
                                {$_(item.labelKey)}
                            </span>
                        {/if}
                        {#if item.href === '/settings' && settingsSeverity}
                            <span class="sr-only">{$_('settings.attention.count', {values: {count: settingsAttention}})}</span>
                        {/if}
                    </a>
                </li>
            {/each}
        </ul>
    </div>

    <!-- Bottom Section -->
    <div class="border-t border-lf-bar-line {collapsed ? 'p-2' : 'p-4'} space-y-2">
        <!-- User Avatar & Info -->
        <a
            class="flex items-center gap-3 px-2 py-2 rounded-lg hover:bg-lf-bar-hover transition-colors focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-lf-bar-focus
                {collapsed ? 'justify-center' : ''}"
            data-testid="sidebar-user-avatar"
            href="/settings"
            onclick={closeSidebar}
            title={collapsed ? $auth.user?.username || $_('settings.userPreferences') : ''}
        >
            {#if avatarUrl && failedAvatar !== avatarUrl}
                <img src={avatarUrl} alt="Avatar" class="w-8 h-8 rounded-full object-cover border border-lf-bar-line flex-shrink-0" onerror={() => (failedAvatar = avatarUrl)} />
            {:else}
                <div class="w-8 h-8 rounded-full bg-lf-bar-active flex items-center justify-center flex-shrink-0">
                    <User size={16} class="text-lf-bar-text" />
                </div>
            {/if}
            {#if !collapsed}
                <div class="flex-1 min-w-0">
                    <div class="text-sm font-medium text-lf-on-bar-active truncate">
                        {$auth.user?.username || $_('common.user')}
                    </div>
                    <div class="text-xs text-lf-bar-muted truncate">
                        {$auth.user?.email || ''}
                    </div>
                </div>
            {/if}
        </a>

        <!-- Logout Button: the word hides while the sidebar is collapsed, the name then shows by long press, rest or Tab -->
        <Button variant="bar-solid" icon={LogOut} label={$_('auth.logout')} display="auto" hideWord={collapsed} tipPosition="right" class="w-full" onclick={handleLogout} data-testid="logout-button" />

        <!-- How safely this browser talks to LibreFolio (plan 36) -->
        <ConnectionSecurityIndicator {collapsed} onExpand={expandSidebar} />

        <!-- Version — click opens the bundled changelog (F12) -->
        {#if !collapsed}
            <Button variant="bar-link" size="sm" label="LibreFolio {APP_VERSION} — {$_('changelog.title')}" shortLabel={APP_VERSION} class="w-full mt-2" busy={changelogModal.open && !ChangelogModal} onclick={() => changelogModal.show()} data-testid="sidebar-version" />
            <!-- The compact legal notice of the instance (F09, workstream A) -->
            <div class="px-2 text-center" data-testid="sidebar-legal-links">
                <LegalLinks tone="bar" />
            </div>
        {/if}
    </div>
</nav>

<!-- The app's one changelog window (A-CL1): every entry point opens it through changelogModal.show().
     Rendered OUTSIDE <nav>: the sidebar's transform/overflow-hidden would trap
     the modal's fixed positioning inside the narrow drawer (F12 round-2). -->
{#if ChangelogModal}
    <ChangelogModal open={changelogModal.open} onClose={changelogModal.close} currentVersion={APP_VERSION} />
{/if}
