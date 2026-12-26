<script lang="ts">
    /**
     * The form of a password-reset link: a new password, twice, for the account the link belongs to.
     *
     * The rules are the app's own, read from PasswordStrength (`bind:valid`): this card keeps no copy of them. The server
     * checks the link again when the form is sent: a link that stopped working meanwhile ends in `oninvalid`.
     *
     * With `providerLink` the link has a second use: it links the account to the sign-in provider, beside the form or,
     * where the account cannot use a password (`passwordAllowed` false), in its place.
     */
    import {isAxiosError} from 'axios';
    import {Lock} from 'lucide-svelte';
    import {zodiosApi} from '$lib/api';
    import {_} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import InfoBanner from '$lib/components/ui/feedback/InfoBanner.svelte';
    import PasswordInput from '$lib/components/ui/input/PasswordInput.svelte';
    import PasswordStrength from '$lib/components/ui/input/PasswordStrength.svelte';
    import {instanceConfig} from '$lib/features/instance/instanceConfig.svelte';
    import AuthCard from './AuthCard.svelte';
    import {describeRoundRefusal, errorCodeOf, PASSWORD_CLOSED_NOTICE, type OidcNotice, type RoundRefusal} from './oidcErrors';
    import OrLine from './OrLine.svelte';
    import ProviderNotice from './ProviderNotice.svelte';
    import ProviderRoundButton from './ProviderRoundButton.svelte';
    import ReasonRemedy from './ReasonRemedy.svelte';
    import {signInDoor} from './signInDoor';

    interface Props {
        token: string;
        username: string | null;
        passwordAllowed?: boolean;
        providerLink?: boolean;
        ondone: () => void;
        oninvalid: () => void;
    }

    let {token, username, passwordAllowed = true, providerLink = false, ondone, oninvalid}: Props = $props();

    let newPassword = $state('');
    let confirmPassword = $state('');
    let rulesMet = $state(false);
    let error = $state('');
    let loading = $state(false);
    /** The rule on passwords changed while the form was open. */
    let passwordClosed = $state(false);
    /** Why the last round through the provider could not start; the link is still good. */
    let refusal = $state<RoundRefusal | null>(null);

    const door = $derived(signInDoor(instanceConfig.config));
    const ways: OidcNotice = $derived({tone: 'info', reason: 'auth.oidc.back.reason', remedy: passwordAllowed ? 'auth.oidc.back.remedyBoth' : 'auth.oidc.back.remedy'});

    function startRound(): Promise<{authorization_url: string}> {
        refusal = null;
        return zodiosApi.start_with_reset_link_api_v1_auth_oidc_reset_link_post({token});
    }

    function handleRefused(failure: unknown): void {
        const refused = describeRoundRefusal(failure, door.mode);
        if (refused.spent) oninvalid();
        else refusal = refused;
    }

    async function handleSubmit(event: SubmitEvent): Promise<void> {
        event.preventDefault();
        error = '';
        passwordClosed = false;
        if (!rulesMet) {
            error = $_('auth.validation.passwordTooWeak');
            return;
        }
        if (newPassword !== confirmPassword) {
            error = $_('auth.validation.passwordsNoMatch');
            return;
        }
        loading = true;
        try {
            await zodiosApi.reset_password_with_link_api_v1_auth_password_reset_post({token, new_password: newPassword});
            ondone();
        } catch (e: unknown) {
            const response = isAxiosError(e) ? e.response : undefined;
            if (response?.status === 400 && response.data?.detail?.error_code === 'TOKEN_INVALID') {
                oninvalid();
                return;
            }
            if (errorCodeOf(e) === 'PASSWORD_LOGIN_CLOSED') {
                passwordClosed = true;
                return;
            }
            const weak = response?.status === 422 || (response?.status === 400 && response.data?.detail?.error_code === 'PASSWORD_TOO_WEAK');
            error = $_(weak ? 'auth.validation.passwordTooWeak' : 'auth.resetPassword.failed');
        } finally {
            loading = false;
        }
    }
</script>

<AuthCard testId="reset-password-modal">
    <div class="space-y-4">
        <div class="text-center space-y-1">
            <h1 class="text-lg font-bold text-lf-primary">{$_(providerLink ? 'auth.oidc.back.title' : 'auth.resetPassword.title')}</h1>
            {#if username}
                <p class="text-sm text-lf-secondary" data-testid="reset-password-account">{$_('auth.resetPassword.account')} <span class="font-semibold text-lf-primary">{username}</span></p>
            {/if}
        </div>

        {#if refusal}
            <ProviderNotice address={refusal.address} notice={refusal.notice} provider={door.label} testId="round-refused" />
        {:else if passwordClosed}
            <ProviderNotice notice={PASSWORD_CLOSED_NOTICE} provider={door.label} testId="password-closed" />
        {:else if providerLink}
            <ProviderNotice notice={ways} provider={door.label} testId="reset-password-ways" />
        {/if}

        {#if passwordAllowed}
            <form class="space-y-4" data-testid="reset-password-form" onsubmit={handleSubmit}>
                {#if username}
                    <!-- Tells the browser's password manager which saved account the new password belongs to. -->
                    <input autocomplete="username" hidden name="username" readonly type="text" value={username} />
                {/if}
                {#if error}
                    <div data-testid="reset-password-error">
                        <InfoBanner dismissible message={error} ondismiss={() => (error = '')} variant="error" />
                    </div>
                {/if}

                <div>
                    <label class="sr-only" for="reset-password-new">{$_('settings.newPassword')}</label>
                    <PasswordInput autocomplete="new-password" bind:value={newPassword} disabled={loading} icon={Lock} id="reset-password-new" name="new-password" placeholder={$_('settings.newPassword')} testId="reset-password-new" />
                    <PasswordStrength bind:valid={rulesMet} password={newPassword} />
                </div>

                <div>
                    <label class="sr-only" for="reset-password-confirm">{$_('auth.confirmPassword')}</label>
                    <PasswordInput autocomplete="new-password" bind:value={confirmPassword} disabled={loading} icon={Lock} id="reset-password-confirm" name="confirm-password" placeholder={$_('auth.confirmPassword')} testId="reset-password-confirm" />
                </div>

                <Button label={$_('auth.resetPassword.submit')} variant="primary" size="lg" type="submit" busy={loading} busyLabel={$_('common.loading')} class="mt-2" data-testid="reset-password-submit" />
            </form>
        {/if}

        {#if providerLink}
            {#if passwordAllowed}<OrLine />{/if}
            <div class="space-y-2">
                <ProviderRoundButton label={$_('auth.oidc.link')} onrefused={handleRefused} primary={!passwordAllowed} start={startRound} testId="reset-password-provider" />
                <ReasonRemedy plain reason={$_('auth.oidc.back.replaces')} remedy={$_('auth.oidc.back.replacesHint', {values: {provider: door.label}})} />
            </div>
        {/if}
    </div>
</AuthCard>
