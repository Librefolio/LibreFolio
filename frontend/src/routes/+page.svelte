<script lang="ts">
    import {onMount} from 'svelte';
    import {_} from '$lib/i18n';
    import {browser} from '$app/environment';
    import {goto} from '$app/navigation';
    import AnimatedBackground from '$lib/components/ui/AnimatedBackground.svelte';
    import AuthPageFrame from '$lib/features/auth/AuthPageFrame.svelte';
    import LoginCard from '$lib/features/auth/LoginCard.svelte';
    import RegisterCard from '$lib/features/auth/RegisterCard.svelte';
    import ForgotPasswordCard from '$lib/features/auth/ForgotPasswordCard.svelte';
    import {replaceAddress} from '$lib/features/auth/addressBar';
    import {takeAuthFlash, takeAuthFlashTone} from '$lib/features/auth/authFlash';
    import {takeAuthOutcome, type SignInOutcome} from '$lib/features/auth/oidcErrors';
    import {instanceConfig} from '$lib/features/instance/instanceConfig.svelte';
    import {auth} from '$lib/stores/app/auth';
    import {isAuthenticated} from '$lib/stores/app/auth';
    import {endedProviderSession} from '$lib/stores/app/providerSession';
    import {appBootstrap} from '$lib/features/onboarding/appBootstrap.svelte';
    import OnboardingBootstrapBlock from '$lib/features/onboarding/components/OnboardingBootstrapBlock.svelte';
    import {page} from '$app/stores';
    import {safeInternalPath} from '$lib/utils/internalPath';

    // Auth view state (modals)
    type AuthView = 'login' | 'register' | 'forgot-password';
    let currentView: AuthView = $state('login');

    // Success message: from the registration card, or left by a link page (invitation, password reset)
    let successMessage = $state(takeAuthFlash());
    // and how it is drawn: a warning when the account was created but its activation email was held
    let successTone: 'success' | 'warning' = $state(takeAuthFlashTone());

    // What the sign-in provider left to say, until the user moves on
    let outcome: SignInOutcome | null = $state(null);

    // Loading state while checking auth
    let checkingAuth = $state(true);

    // Where to go after signing in: the page the user was on (`?redirect=`), when it is an in-app path.
    const redirectTo = $derived(safeInternalPath($page.url.searchParams.get('redirect')));

    async function routeAuthenticated(requestedPath: string): Promise<void> {
        checkingAuth = true;
        const state = await appBootstrap.load();
        if (state === 'blocked') {
            checkingAuth = false;
            return;
        }
        if (state === 'ready' || state === 'degraded') {
            await goto(appBootstrap.resolveDestination(requestedPath), {
                replaceState: true,
            });
        }
    }

    /** How long the page waits to know its ways in: then it opens on today's form, and follows the answer when it lands. */
    const INSTANCE_WAIT_MS = 1000;

    // The instance says whether a password form belongs here at all: drawing it first and taking it away would be a trap
    function instanceKnown(): Promise<unknown> {
        let timer: ReturnType<typeof setTimeout>;
        const late = new Promise((resolve) => (timer = setTimeout(resolve, INSTANCE_WAIT_MS)));
        return Promise.race([instanceConfig.load(), late]).finally(() => clearTimeout(timer));
    }

    // Check if already authenticated and redirect. Any other answer shows the login, as before: here the
    // page asked for is the login itself.
    onMount(async () => {
        if (browser) {
            const round = takeAuthOutcome(new URL(window.location.href), replaceAddress);
            const known = instanceKnown();
            const session = await auth.checkAuth();
            if (session === 'authenticated') {
                await routeAuthenticated(redirectTo);
                return;
            }
            if (round.error !== null) outcome = {kind: 'error', code: round.error, fromLink: round.fromLink};
            else if (round.linked) outcome = {kind: 'linked'};
            else if (session === 'unauthenticated' && !successMessage && endedProviderSession()) outcome = {kind: 'ended'};
            await known;
        }
        checkingAuth = false;
    });

    // Handle navigation between modals
    function handleGotoRegister() {
        auth.clearError();
        outcome = null;
        successMessage = '';
        successTone = 'success';
        currentView = 'register';
    }

    function handleGotoForgot() {
        auth.clearError();
        outcome = null;
        successMessage = '';
        successTone = 'success';
        currentView = 'forgot-password';
    }

    function handleGotoLogin(data: {message?: string; tone?: 'warning'}) {
        auth.clearError();
        outcome = null;
        successMessage = data.message || '';
        successTone = data.tone ?? 'success';
        currentView = 'login';
    }

    function handleGotoLoginSimple() {
        auth.clearError();
        outcome = null;
        successMessage = '';
        successTone = 'success';
        currentView = 'login';
    }

    async function retryBootstrap(): Promise<void> {
        checkingAuth = true;
        const state = await appBootstrap.load(true);
        if (state === 'ready' || state === 'degraded') {
            await goto(appBootstrap.resolveDestination(redirectTo), {
                replaceState: true,
            });
            return;
        }
        checkingAuth = false;
    }

    async function logout(): Promise<void> {
        await auth.logout();
        checkingAuth = false;
    }
</script>

<AnimatedBackground />

{#if checkingAuth}
    <!-- Loading while checking authentication -->
    <div class="min-h-screen flex items-center justify-center" data-testid="auth-loading">
        <div class="text-lf-link text-xl">{$_('common.loading')}</div>
    </div>
{:else if $isAuthenticated && appBootstrap.state === 'blocked'}
    <OnboardingBootstrapBlock error={appBootstrap.error} onretry={retryBootstrap} onlogout={logout} />
{:else}
    <AuthPageFrame testId="login-page">
        <!-- Card Container - instant swap, no transition -->
        {#if currentView === 'login'}
            <LoginCard {redirectTo} {successMessage} {successTone} {outcome} onAuthenticated={routeAuthenticated} ongotoRegister={handleGotoRegister} ongotoForgot={handleGotoForgot} />
        {:else if currentView === 'register'}
            <RegisterCard ongotoLogin={handleGotoLogin} />
        {:else if currentView === 'forgot-password'}
            <ForgotPasswordCard ongotoLogin={handleGotoLoginSimple} />
        {/if}
    </AuthPageFrame>
{/if}
