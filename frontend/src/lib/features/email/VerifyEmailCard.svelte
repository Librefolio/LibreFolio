<!--
  VerifyEmailCard — what the page of a verification link shows (workstream E, lots E5 and E-25): the click that confirms
  the address, the wait for the server, why the link cannot be used, or a check that failed, and the way back to the
  sign-in. A dead verification link is never the end: signing in offers a new one, so this card, unlike the
  invitation's, never sends anyone to an administrator.
-->
<script lang="ts">
    import {goto} from '$app/navigation';
    import {_} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import AuthCard from '$lib/features/auth/AuthCard.svelte';
    import {VERIFY_PAGE_KEYS, type VerifyPageStatus} from './emailText';

    interface Props {
        status: VerifyPageStatus;
        /** Spends the link: only the owner's click does, never the opening of the page (lot E-25). */
        onconfirm?: () => void;
        onretry?: () => void;
    }

    let {status, onconfirm, onretry}: Props = $props();
</script>

<AuthCard data-status={status} testId="verify-email-status">
    <div class="space-y-5 text-center">
        <p aria-live="polite" class="text-sm text-lf-primary" data-testid="verify-email-message">{$_(VERIFY_PAGE_KEYS[status])}</p>
        {#if status === 'ready' && onconfirm}
            <Button label={$_('email.verification.page.confirm')} variant="primary" size="lg" onclick={onconfirm} data-testid="verify-email-confirm" />
        {/if}
        {#if status === 'ready'}
            <!-- The only thing to do is confirm: whoever did not sign up just closes the page, so no way back here. -->
            <p class="text-xs text-lf-secondary" data-testid="verify-email-hint">{$_('email.verification.page.notSignedUp')}</p>
        {/if}
        {#if status === 'error' && onretry}
            <Button label={$_('common.retry')} variant="primary" size="lg" onclick={onretry} data-testid="verify-email-retry" />
        {/if}
        {#if status !== 'checking' && status !== 'ready'}
            <Button label={$_('auth.backToLogin')} variant="link" size="sm" dense onclick={() => goto('/')} data-testid="verify-email-goto-login" />
        {/if}
    </div>
</AuthCard>
