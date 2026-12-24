<script lang="ts">
    import {onMount} from 'svelte';
    import {_} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {auth, authError, isAuthLoading} from '$lib/stores/app/auth';
    import {instanceConfig} from '$lib/features/instance/instanceConfig.svelte';
    import {goto} from '$app/navigation';
    import {Lock, LogIn, User} from 'lucide-svelte';
    import PasswordInput from '$lib/components/ui/input/PasswordInput.svelte';
    import VerificationNotice from '$lib/features/email/VerificationNotice.svelte';
    import {describeSignInError, SESSION_ENDED_NOTICE, WRONG_PASSWORD_NOTICE, type SignInOutcome} from './oidcErrors';
    import OrLine from './OrLine.svelte';
    import ProviderNotice from './ProviderNotice.svelte';
    import ReasonRemedy from './ReasonRemedy.svelte';
    import {signInDoor} from './signInDoor';

    interface Props {
        redirectTo?: string;
        successMessage?: string;
        /** `warning` draws the message as a notice (an account created whose activation email was held), else as a success. */
        successTone?: 'success' | 'warning';
        /** What brought the browser here from the sign-in provider, or from a session it had opened. */
        outcome?: SignInOutcome | null;
        onAuthenticated?: (requestedPath: string) => Promise<void>;
        ongotoRegister?: () => void;
        ongotoForgot?: () => void;
    }

    let {redirectTo = '/dashboard', successMessage = '', successTone = 'success', outcome = null, onAuthenticated, ongotoRegister, ongotoForgot}: Props = $props();

    let username = $state('');
    let password = $state('');
    /** A password was tried: its answer is the one notice of the card from now on. */
    let passwordTried = $state(false);
    /** The administrators' form, where only they may use a password: closed until asked for. */
    let adminDoorOpen = $state(false);

    const door = $derived(signInDoor(instanceConfig.config));
    const startHref = $derived(door.startHref(redirectTo) ?? undefined);
    const passwordForm = $derived(door.mode === 'on' || (door.mode === 'admins' && adminDoorOpen));
    const roundOutcome = $derived(passwordTried ? null : outcome);
    // While anyone may register, or while the instance has no account (its first account can be created in any mode,
    // decision 36). Not before the instance answered (its default, open, would flash the link on an invitation-only
    // instance); when the request failed, the default stands. Where not everyone may use a password an account is born
    // from the provider's button, but for the first: it is an administrator's.
    const mayRegister = $derived.by(() => {
        if (!instanceConfig.loaded && !instanceConfig.failed) return false;
        const {registration_mode, first_account_open} = instanceConfig.config.accounts;
        if (door.mode === 'on') return registration_mode === 'open' || first_account_open === true;
        return door.mode === 'admins' && first_account_open === true;
    });

    // The public configuration of the instance: whether anyone may register decides the register link below.
    onMount(() => {
        void instanceConfig.load();
    });

    function handleSubmitForm(event: SubmitEvent) {
        event.preventDefault();
        void handleSubmit();
    }

    async function handleSubmit() {
        passwordTried = true;
        username = username.trim();
        const success = await auth.login(username, password);
        if (success) {
            if (onAuthenticated) {
                await onAuthenticated(redirectTo);
            } else {
                await goto(redirectTo);
            }
        }
    }
</script>

<div class="w-full max-w-lg bg-lf-card text-lf-primary border border-lf-raised rounded-2xl shadow-2xl shadow-lf-shadow overflow-hidden flex flex-col font-sans" data-instance={instanceConfig.loaded || instanceConfig.failed ? 'ready' : 'pending'} data-testid="login-modal">
    <!-- Header Section (brand green) -->
    <div class="bg-lf-brand p-8 flex flex-col items-center justify-center space-y-3">
        <div class="flex items-center space-x-3 text-lf-on-brand">
            <div class="w-10 h-10 rounded-lg flex items-center justify-center p-1 bg-lf-logo">
                <img alt="LibreFolio" class="max-w-full max-h-full object-contain" src="/logo.png" />
            </div>
            <span class="text-2xl font-bold tracking-wide">LibreFolio</span>
        </div>
    </div>

    <!-- Body Section -->
    <div class="p-8 pt-10">
        <div class="space-y-5">
            <!-- Success Message (from registration, or an account just linked to the provider) -->
            {#if successMessage || roundOutcome?.kind === 'linked'}
                <div class="border px-4 py-2 rounded-lg text-sm {successTone === 'warning' ? 'bg-lf-warning-soft border-lf-warning-line text-lf-warning-on-soft' : 'bg-lf-success-soft border-lf-success-line text-lf-success-on-soft'}" data-testid="login-success" data-tone={successTone}>
                    {#if successMessage}
                        {successMessage}
                    {:else}
                        <ReasonRemedy reason={$_('auth.oidc.linked', {values: {provider: door.label}})} remedy={$_('auth.oidc.linkedRemedy', {values: {provider: door.label}})} />
                    {/if}
                </div>
            {/if}

            <!-- Error Message -->
            {#if $authError?.key === 'email.verification.loginRequired'}
                <!-- An account waiting for its email verification (workstream E): «send the link again» with these credentials -->
                <VerificationNotice {password} {username} />
            {:else if $authError?.key === 'auth.invalidCredentials' && door.mode === 'admins'}
                <ProviderNotice notice={WRONG_PASSWORD_NOTICE} provider={door.label} testId="login-error" />
            {:else if $authError}
                <div class="bg-lf-danger-soft border border-lf-danger-line text-lf-danger-on-soft px-4 py-2 rounded-lg text-sm" data-testid="login-error">
                    {$_($authError.key)}
                </div>
            {:else if roundOutcome?.kind === 'error'}
                <ProviderNotice code={roundOutcome.code} notice={describeSignInError(roundOutcome.code, door.mode, roundOutcome.fromLink)} provider={door.label} testId="login-provider-notice">
                    {#if roundOutcome.code === 'EMAIL_NOT_VERIFIED' && startHref}
                        <!-- Without a password there is nothing to resend with: a new round sends a new link -->
                        <Button label={$_('auth.oidc.resend')} variant="chip" tone="info" compact href={startHref} data-sveltekit-reload data-testid="login-provider-resend" />
                    {/if}
                </ProviderNotice>
            {:else if roundOutcome?.kind === 'ended' && door.provider}
                <ProviderNotice code="session-ended" notice={SESSION_ENDED_NOTICE} provider={door.label} testId="login-provider-notice" />
            {/if}

            {#snippet passwordFields()}
                <form class="space-y-5" data-testid="login-form" onsubmit={handleSubmitForm}>
                    <!-- Username Input -->
                    <div class="relative group">
                        <label class="sr-only" for="login-username">{$_('auth.usernameOrEmail')}</label>
                        <User aria-hidden="true" class="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-lf-muted group-focus-within:text-lf-primary transition-colors" data-testid="login-username-icon" size={20} />
                        <input
                            autocapitalize="none"
                            autocomplete="username"
                            bind:value={username}
                            class="w-full pl-12 pr-4 py-3 rounded-lg border border-lf-input hover:border-lf-input-hover bg-lf-field text-lf-primary placeholder:text-lf-placeholder focus:outline-none focus:border-lf-focus focus:ring-1 focus:ring-lf-focus transition-all disabled:opacity-50"
                            data-testid="login-username"
                            disabled={$isAuthLoading}
                            id="login-username"
                            name="username"
                            placeholder={$_('auth.usernameOrEmail')}
                            spellcheck="false"
                            type="text"
                        />
                    </div>

                    <!-- Password Input -->
                    <div>
                        <label class="sr-only" for="login-password">{$_('auth.password')}</label>
                        <PasswordInput autocomplete="current-password" bind:value={password} disabled={$isAuthLoading} icon={Lock} id="login-password" name="password" placeholder={$_('auth.password')} testId="login-password" />
                    </div>

                    <!-- Forgot Password Link -->
                    <div class="flex justify-end">
                        <Button label={$_('auth.forgotPassword')} variant="link" size="sm" dense onclick={() => ongotoForgot?.()} data-testid="goto-forgot" />
                    </div>

                    <!-- Login Button: the main action only where the password is everyone's way in -->
                    <Button label={$_('auth.login')} variant={door.mode === 'on' ? 'primary' : 'secondary'} size="lg" type="submit" busy={$isAuthLoading} busyLabel={$_('common.loading')} data-testid="login-submit" />
                </form>
            {/snippet}

            {#snippet providerButton()}
                <!-- A link the browser follows itself: the address belongs to the API, not to a page of the app -->
                <Button label={$_('auth.oidc.signIn', {values: {provider: door.label}})} icon={LogIn} variant={door.mode === 'on' ? 'secondary' : 'primary'} size="lg" wrap class="text-center" href={startHref} data-sveltekit-reload data-testid="login-provider" />
            {/snippet}

            {#if door.mode === 'on'}
                {@render passwordFields()}
                {#if door.provider}
                    <OrLine testId="login-or" />
                    {@render providerButton()}
                {/if}
            {:else}
                {@render providerButton()}
                <div class="text-center">
                    <Button label={$_('auth.oidc.cantEnter')} variant="link" size="sm" dense wrap onclick={() => ongotoForgot?.()} data-testid="login-cant-enter" />
                </div>
                {#if passwordForm}
                    <div class="space-y-5 border-t border-lf-subtle pt-5">
                        <p class="text-sm font-medium text-lf-secondary">{$_('auth.oidc.adminDoorTitle')}</p>
                        {@render passwordFields()}
                    </div>
                {:else if door.mode === 'admins'}
                    <div class="border-t border-lf-subtle pt-4 text-center">
                        <Button label={$_('auth.oidc.adminDoor')} variant="link" size="sm" dense wrap onclick={() => (adminDoorOpen = true)} data-testid="login-admin-door" />
                    </div>
                {/if}
            {/if}

            {#if mayRegister}
                <div class="text-center pt-2 text-xs text-lf-secondary">
                    <span>{$_('auth.noAccount')} </span>
                    <Button label={$_('auth.registerHere')} variant="link" size="sm" dense onclick={() => ongotoRegister?.()} data-testid="goto-register" />
                </div>
            {/if}
        </div>
    </div>
</div>
