<script lang="ts">
    /**
     * «Link SSO account»: the LibreFolio password first, then the round through the provider, which comes back to Profile.
     *
     * A refusal stays here, with the password typed only when it was not the one refused.
     */
    import {_} from '$lib/i18n';
    import {zodiosApi} from '$lib/api';
    import Button from '$lib/components/ui/button/Button.svelte';
    import CloseButton from '$lib/components/ui/button/CloseButton.svelte';
    import InfoBanner from '$lib/components/ui/feedback/InfoBanner.svelte';
    import PasswordInput from '$lib/components/ui/input/PasswordInput.svelte';
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import {errorCodeOf, type PasswordLogin} from '$lib/features/auth/oidcErrors';
    import ProviderNotice from '$lib/features/auth/ProviderNotice.svelte';
    import ProviderRoundButton from '$lib/features/auth/ProviderRoundButton.svelte';
    import ReasonRemedy from '$lib/features/auth/ReasonRemedy.svelte';
    import {currentUser} from '$lib/stores/app/auth';
    import {settingsTabHref} from './settingsPaths';
    import {describeProfileRefusal} from './ssoAccount';

    interface Props {
        open: boolean;
        /** The provider's name, for `{provider}`. */
        provider: string;
        mode: PasswordLogin;
        onClose: () => void;
    }

    let {open, provider, mode, onClose}: Props = $props();

    const FORM = 'link-sso-form';

    /** The refusals of the password itself, worded as in the rest of Profile. */
    const PASSWORD_REFUSALS = new Map([
        ['CURRENT_PASSWORD_INVALID', 'settings.currentPasswordIncorrect'],
        ['TOO_MANY_ATTEMPTS', 'settings.tooManyPasswordAttempts'],
    ]);

    let password = $state('');
    let busy = $state(false);
    let refusal = $state<unknown>(null);
    let round = $state<ReturnType<typeof ProviderRoundButton>>();

    const code = $derived(refusal === null ? null : errorCodeOf(refusal));
    const passwordError = $derived(PASSWORD_REFUSALS.get(code ?? ''));
    const problem = $derived(refusal === null || passwordError ? null : describeProfileRefusal(refusal, mode));

    function close(): void {
        password = '';
        refusal = null;
        onClose();
    }

    function start(): Promise<{authorization_url: string}> {
        refusal = null;
        return zodiosApi.start_link_api_v1_auth_oidc_link_post({current_password: password, redirect: settingsTabHref('profile')});
    }

    function handleRefused(error: unknown): void {
        refusal = error;
        if (errorCodeOf(error) === 'CURRENT_PASSWORD_INVALID') password = '';
    }

    function handleSubmit(event: SubmitEvent): void {
        event.preventDefault();
        void round?.begin();
    }
</script>

<ModalBase labelledBy="link-sso-title" maxWidth="md" onRequestClose={close} {open} testId="link-sso-modal" zIndex={50}>
    <div class="bg-lf-card rounded-xl w-full text-lf-primary">
        <div class="flex items-center justify-between p-4 border-b border-lf-subtle">
            <h2 class="text-lg font-semibold text-lf-primary" id="link-sso-title">{$_('auth.oidc.link')}</h2>
            <CloseButton onclick={close} />
        </div>

        <form class="p-4 space-y-4" id={FORM} onsubmit={handleSubmit}>
            <!-- Tells the browser's password manager which saved account the password belongs to. -->
            <input autocomplete="username" hidden name="username" readonly type="text" value={$currentUser?.username ?? ''} />
            {#if passwordError}
                <div data-code={code} data-testid="link-sso-error"><InfoBanner message={$_(passwordError)} variant="error" /></div>
            {:else if problem}
                <ProviderNotice address={problem.address} code={problem.code} notice={problem.notice} {provider} testId="link-sso-error" />
            {/if}
            <ReasonRemedy reason={$_('settings.sso.ask.reason')} remedy={$_('settings.sso.ask.remedy', {values: {provider}})} />
            <div class="space-y-2">
                <label class="block text-sm font-medium text-lf-secondary" for="link-sso-password">{$_('settings.currentPassword')}</label>
                <PasswordInput autocomplete="current-password" bind:value={password} disabled={busy} id="link-sso-password" name="current-password" placeholder={$_('settings.currentPassword')} testId="link-sso-password" />
            </div>
        </form>

        <div class="flex flex-wrap justify-end gap-3 p-4 border-t border-lf-subtle">
            <Button label={$_('common.cancel')} disabled={busy} onclick={close} data-testid="link-sso-cancel" />
            <ProviderRoundButton bind:this={round} bind:busy disabled={password === ''} form={FORM} label={$_('auth.oidc.continueWith', {values: {provider}})} onrefused={handleRefused} primary size="md" {start} testId="link-sso-continue" />
        </div>
    </div>
</ModalBase>
