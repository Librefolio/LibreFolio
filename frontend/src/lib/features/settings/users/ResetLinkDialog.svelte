<!--
ResetLinkDialog — an administrator creates a single-use password-reset link for an account (the links created before
for it stop working), then shares it through LinkShare. For an account that has no password, or may not use one, the same
link is a way back in, and says what it can do (`purpose`, from `accountDoor.ts`).
-->
<script lang="ts">
    import {untrack} from 'svelte';
    import {_} from '$lib/i18n';
    import {zodiosApi} from '$lib/api';
    import {notify} from '$lib/stores/app/notify.svelte';
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import ReasonRemedy from '$lib/features/auth/ReasonRemedy.svelte';
    import type {LinkPurpose} from './accountDoor';
    import LinkShare from './LinkShare.svelte';
    import {accountErrorText, describeAccountError, type AccountError} from './accountErrors';

    interface ResetLink {
        token: string;
        path: string;
        url?: string | null;
        expires_at: string;
    }

    interface Props {
        open: boolean;
        account: {id: number; username: string};
        purpose?: LinkPurpose;
        /** The sign-in provider's name, for `{provider}`. */
        provider?: string;
        onClose: () => void;
    }

    let {open, account, purpose = 'reset', provider = 'SSO', onClose}: Props = $props();

    const uid = $props.id();
    let creating = $state(false);
    let error = $state<AccountError | null>(null);
    let created = $state<ResetLink | null>(null);

    $effect(() => {
        if (open) {
            untrack(() => {
                creating = false;
                error = null;
                created = null;
            });
        }
    });

    async function create() {
        if (creating) {
            return;
        }
        creating = true;
        error = null;
        try {
            created = (await zodiosApi.create_password_reset_link_api_v1_users__user_id__password_reset_link_post(undefined, {params: {user_id: account.id}})) as ResetLink;
            notify({
                name: 'accounts.reset-link.created',
                detail: {user_id: account.id},
                toast: {variant: 'success', message: $_(purpose === 'reset' ? 'settings.usersTab.toasts.resetLinkCreated' : 'settings.usersTab.toasts.backLinkCreated', {values: {username: account.username}})},
            });
        } catch (e) {
            error = describeAccountError(e);
            notify({name: 'accounts.action.failed', detail: {action: 'reset-link', code: error.code, user_id: account.id}, toast: {variant: 'error', message: accountErrorText(error, $_)}});
        } finally {
            creating = false;
        }
    }
</script>

<ModalBase labelledBy="{uid}-title" maxWidth="lg" onRequestClose={onClose} {open} testId="users-reset-dialog" trapFocus>
    <div class="space-y-4 p-5 text-lf-primary">
        <h2 class="text-lg font-semibold" id="{uid}-title">{$_(purpose === 'reset' ? 'settings.usersTab.reset.title' : 'settings.usersTab.back.title', {values: {username: account.username}})}</h2>

        {#if created === null}
            {#if purpose === 'reset'}
                <p class="text-sm text-lf-secondary">{$_('settings.usersTab.reset.message')}</p>
            {:else}
                <div class="space-y-2" data-purpose={purpose} data-testid="users-reset-purpose">
                    <ReasonRemedy reason={$_(`settings.usersTab.back.${purpose}.reason`, {values: {provider, username: account.username}})} remedy={$_(`settings.usersTab.back.${purpose}.remedy`, {values: {provider, username: account.username}})} />
                    <p class="text-xs text-lf-muted">{$_('settings.usersTab.back.once')}</p>
                </div>
            {/if}
            {#if error}
                <p class="rounded-md border border-lf-danger-line bg-lf-danger-soft px-3 py-2 text-sm text-lf-danger-on-soft" data-error-code={error.code ?? ''} data-testid="users-reset-error" role="alert">
                    {accountErrorText(error, $_)}
                </p>
            {/if}
            <div class="flex justify-end gap-2">
                <Button label={$_('common.cancel')} compact onclick={onClose} data-testid="users-reset-cancel" />
                <Button label={$_('settings.usersTab.reset.create')} variant="primary" compact busy={creating} onclick={create} data-testid="users-reset-create" />
            </div>
        {:else}
            <p class="text-sm text-lf-secondary">{$_('settings.usersTab.reset.ready', {values: {username: account.username}})}</p>
            <LinkShare context={{username: account.username, userId: account.id}} expiresAt={created.expires_at} path={created.path} purpose="password_reset" url={created.url ?? null} />
            <div class="flex justify-end">
                <Button label={$_('settings.usersTab.done')} variant="primary" compact onclick={onClose} data-testid="users-reset-close" />
            </div>
        {/if}
    </div>
</ModalBase>
