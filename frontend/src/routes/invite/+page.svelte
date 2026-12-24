<script lang="ts">
    /**
     * The page of an invitation link, `/invite#token=…`.
     *
     * The token leaves the address bar at once; the server says what it is worth. A valid invitation opens the
     * registration form, with the role it grants and the address the administrator wrote (a suggestion: it can be
     * changed). A closed registration refuses even a valid invitation, so the page says so before the form.
     *
     * With a sign-in provider the invitation can also be used there: beside the form, or in its place where the new
     * account could not use a password.
     */
    import {onMount} from 'svelte';
    import {goto} from '$app/navigation';
    import {zodiosApi} from '$lib/api';
    import {_} from '$lib/i18n';
    import AnimatedBackground from '$lib/components/ui/AnimatedBackground.svelte';
    import AuthPageFrame from '$lib/features/auth/AuthPageFrame.svelte';
    import InviteProviderCard from '$lib/features/auth/InviteProviderCard.svelte';
    import LinkStatusCard from '$lib/features/auth/LinkStatusCard.svelte';
    import OrLine from '$lib/features/auth/OrLine.svelte';
    import ProviderNotice from '$lib/features/auth/ProviderNotice.svelte';
    import ProviderRoundButton from '$lib/features/auth/ProviderRoundButton.svelte';
    import RegisterCard from '$lib/features/auth/RegisterCard.svelte';
    import {replaceAddress} from '$lib/features/auth/addressBar';
    import {setAuthFlash} from '$lib/features/auth/authFlash';
    import {inspectLinkToken, takeLinkToken, type LinkInspection, type LinkPageStatus} from '$lib/features/auth/linkToken';
    import {describeRoundRefusal, type RoundRefusal} from '$lib/features/auth/oidcErrors';
    import {signInDoor} from '$lib/features/auth/signInDoor';
    import LinkExpiry from '$lib/features/auth/LinkExpiry.svelte';
    import {instanceConfig} from '$lib/features/instance/instanceConfig.svelte';

    let token = $state<string | null>(null);
    let status = $state<LinkPageStatus | 'form'>('checking');
    let invitation = $state<LinkInspection | null>(null);
    /** Why the last round through the provider could not start; the invitation is still good. */
    let refusal = $state<RoundRefusal | null>(null);

    const door = $derived(signInDoor(instanceConfig.config));
    /** Whether the account of this invitation could use the password it chooses. */
    const passwordForm = $derived(door.mode === 'on' || (door.mode === 'admins' && invitation?.grants_admin === true));

    async function check(): Promise<void> {
        if (!token) {
            status = 'missing';
            return;
        }
        status = 'checking';
        refusal = null;
        try {
            const [inspection] = await Promise.all([inspectLinkToken(token, 'invite'), instanceConfig.load()]);
            if (inspection.status !== 'valid') {
                status = inspection.status;
                return;
            }
            if (instanceConfig.config.accounts.registration_mode === 'disabled') {
                status = 'closed';
                return;
            }
            invitation = inspection;
            status = 'form';
        } catch {
            status = 'error';
        }
    }

    onMount(() => {
        token = takeLinkToken(new URL(window.location.href), replaceAddress);
        void check();
        // A link pasted into a tab already on this page changes only the fragment: no reload, so read it here
        const onHashChange = (): void => {
            const next = takeLinkToken(new URL(window.location.href), replaceAddress);
            if (next === null) return;
            token = next;
            void check();
        };
        window.addEventListener('hashchange', onHashChange);
        return () => window.removeEventListener('hashchange', onHashChange);
    });

    function startRound(): Promise<{authorization_url: string}> {
        refusal = null;
        return zodiosApi.start_with_invite_api_v1_auth_oidc_invite_post({invite_token: token ?? ''});
    }

    function handleRefused(error: unknown): void {
        const refused = describeRoundRefusal(error, door.mode);
        if (refused.spent) status = 'unknown';
        else refusal = refused;
    }

    function handleGotoLogin(data: {message?: string; tone?: 'warning'}): void {
        if (data.message) {
            // the tone only when it is not the default, so a plain success is left exactly as before
            if (data.tone) setAuthFlash(data.message, data.tone);
            else setAuthFlash(data.message);
        }
        void goto('/');
    }
</script>

<svelte:head>
    <meta content="no-referrer" name="referrer" />
</svelte:head>

<AnimatedBackground />

<AuthPageFrame testId="invite-page">
    {#if status === 'form' && invitation}
        {#snippet refused()}
            {#if refusal}
                <ProviderNotice address={refusal.address} notice={refusal.notice} provider={door.label} testId="round-refused" />
            {/if}
        {/snippet}
        {#snippet way()}
            <ProviderRoundButton label={$_('auth.oidc.continueWith', {values: {provider: door.label}})} onrefused={handleRefused} primary={!passwordForm} start={startRound} testId="invite-provider" />
            <p class="text-center text-xs text-lf-muted" data-testid="invite-provider-email">{$_('auth.oidc.invite.email', {values: {provider: door.label}})}</p>
        {/snippet}
        {#snippet otherWay()}
            {#if door.provider}
                <OrLine />
                {@render way()}
            {/if}
        {/snippet}
        {#if passwordForm}
            <RegisterCard grantsAdmin={invitation.grants_admin ?? false} initialEmail={invitation.email ?? ''} inviteToken={token} notice={refused} {otherWay} ongotoLogin={handleGotoLogin} />
        {:else}
            <InviteProviderCard grantsAdmin={invitation.grants_admin ?? false} provider={door.label} refusal={refusal ? refused : undefined} {way} />
        {/if}
        <LinkExpiry expiresAt={invitation.expires_at} />
    {:else}
        <LinkStatusCard onretry={check} status={status === 'form' ? 'checking' : status} />
    {/if}
</AuthPageFrame>
