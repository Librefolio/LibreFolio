<!--
UserRow — one account of the Users tab: who it is, and the administrator's actions, in a panel that opens under it.

The backend decides every action (it refuses the last active administrator, a protected account, a full instance);
the row only turns off, with the reason, what would certainly be refused. One's own account has no action here: it is
managed from the Profile tab.

An account that asked for a new address from its Profile wears the badge «Email change pending» (release 1.4, project 71):
the address shown is still the old one, and the link waits in the account links, where it can be revoked.

An account waiting for its email verification wears an information icon beside its badge (E7-Q4, 23/10/2026): its
explanation opens in a tooltip on hover, focus, click and tap (a plain `Tooltip` named «About …», R3/R4 of project 85).
The icon is outside the toggle button, which cannot hold another control.

How the account gets in, with a sign-in provider (release 1.5): the badge «No way in», the last sign-in from the
provider, and in the panel a note above the actions. `accountDoor.ts` picks the words, and says when the reset link is a
link to get back in.

The toggle and the actions are the standard `Button` (project 85). An action turned off carries its reason
(`reason`, `reasonCode` = the reason's code, published as `data-disabled-reason`).
-->
<script lang="ts">
    import {ChevronRight, Clock, Info, KeyRound, Link2Off, LogOut, RotateCcw, ShieldCheck, ShieldOff, Trash2, UserCheck, UserX} from 'lucide-svelte';
    import {_} from '$lib/i18n';
    import {formatDateTime} from '$lib/utils/core/formatDateTime';
    import UserAvatar from '$lib/components/ui/media/UserAvatar.svelte';
    import Tooltip from '$lib/components/ui/feedback/Tooltip.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import InfoBanner from '$lib/components/ui/feedback/InfoBanner.svelte';
    import type {PasswordLogin} from '$lib/features/auth/oidcErrors';
    import ReasonRemedy from '$lib/features/auth/ReasonRemedy.svelte';
    import {accountDoor} from './accountDoor';
    import type {AdminAccount, UserAction} from './types';
    import {settingsTabHref} from '$lib/features/settings/settingsPaths';

    interface Props {
        account: AdminAccount;
        isSelf: boolean;
        /** The account is the only active administrator of the instance. */
        isOnlyActiveAdmin: boolean;
        /** The instance has no free place. */
        full: boolean;
        /** The sign-in provider's name, for `{provider}`, and who may use a password here. */
        provider?: string;
        mode?: PasswordLogin;
        onAction: (action: UserAction, account: AdminAccount) => void;
    }

    let {account, isSelf, isOnlyActiveAdmin, full, provider = 'SSO', mode = 'on', onAction}: Props = $props();

    type Reason = 'protected' | 'last-admin' | 'limit' | 'demote-first' | 'pending-setup';

    const REASON_KEY: Record<Reason, string> = {
        protected: 'settings.usersTab.reasons.protected',
        'last-admin': 'settings.usersTab.reasons.lastAdmin',
        limit: 'settings.usersTab.reasons.limit',
        'demote-first': 'settings.usersTab.reasons.demoteFirst',
        'pending-setup': 'settings.usersTab.reasons.pendingSetup',
    };

    const uid = $props.id();
    let expanded = $state(false);

    // The initial administrator waiting for its setup (F02) activates through its link only: no reactivation, no reason
    // for one; it keeps its role until then, and deleting it needs no demotion (A-43)
    const pendingSetup = $derived(account.pending_setup === true);
    // An account waiting for its email verification, its link live or expired (E-7): badged instead of «Deactivated»; its
    // actions are a deactivated account's. The setup's wait comes first, and an active account never waits
    const pendingVerification = $derived(account.pending_verification === true && !account.is_active && !pendingSetup);
    // A change of address the account asked for from its Profile waits for its link (project 71): a sign beside the
    // account's state, whatever that is, so it never replaces another badge
    const pendingEmailChange = $derived(account.pending_email_change === true);
    const deactivateReason = $derived<Reason | null>(account.protected ? 'protected' : account.is_superuser && isOnlyActiveAdmin ? 'last-admin' : null);
    // An account waiting for its email verification with a live link already holds its place (workstream E)
    const reactivateReason = $derived<Reason | null>(full && !account.holds_place ? 'limit' : null);
    const cancelReason = $derived<Reason | null>(account.protected ? 'protected' : null);
    const demoteReason = $derived<Reason | null>(account.protected ? 'protected' : pendingSetup ? 'pending-setup' : account.is_active && isOnlyActiveAdmin ? 'last-admin' : null);
    const deleteReason = $derived<Reason | null>(account.protected ? 'protected' : account.is_superuser && !pendingSetup ? 'demote-first' : null);
    const door = $derived(accountDoor(account, mode));
    const doorValues = $derived({values: {provider, username: account.username}});
    // Nobody else resets the password of a protected account or signs it out (A5-1): the server answers 409, and the row says so first
    const protectedReason = $derived<Reason | null>(account.protected ? 'protected' : null);
    const reasons = $derived([...new Set([account.is_active ? deactivateReason : pendingSetup ? cancelReason : reactivateReason, account.is_superuser ? demoteReason : null, deleteReason].filter((reason): reason is Reason => reason !== null))]);

    /** The reason's sentence, for an action turned off; nothing for one that is on. */
    const reasonText = (reason: Reason | null): string | undefined => (reason ? $_(REASON_KEY[reason]) : undefined);
</script>

<li
    class="py-3 text-lf-primary"
    data-active={String(account.is_active)}
    data-admin={String(account.is_superuser)}
    data-pending-setup={String(pendingSetup)}
    data-pending-email-change={String(pendingEmailChange)}
    data-pending-verification={String(pendingVerification)}
    data-protected={String(account.protected)}
    data-self={String(isSelf)}
    data-no-way-in={String(door.noWayIn)}
    data-testid="users-row"
    data-user-id={account.id}
    data-username={account.username}
>
    <div class="flex items-center gap-2">
        <!-- A disclosure named by the account; the chevron stays before the avatar, so `aria-expanded` is passed as it is
             (the `expanded` prop would draw its ▾ after the word) -->
        <Button label={account.username} variant="ghost" spread wrap class="min-w-0 flex-1" aria-controls="{uid}-panel" aria-expanded={expanded} onclick={() => (expanded = !expanded)} data-testid="users-row-toggle">
            {#snippet leading()}
                <span class="flex items-center gap-3">
                    <ChevronRight class="h-4 w-4 shrink-0 text-lf-muted transition-transform {expanded ? 'rotate-90' : ''}" />
                    <UserAvatar username={account.username} avatarUrl={account.avatar_url ?? null} testId="users-row-avatar" />
                </span>
            {/snippet}
            <span class="block min-w-0 font-normal">
                <span class="flex flex-wrap items-center gap-1.5">
                    <span class="font-medium wrap-anywhere text-lf-primary">{account.username}</span>
                    {#if isSelf}
                        <span class="rounded-full border border-lf-subtle bg-lf-selected px-2 py-0.5 text-xs text-lf-primary">{$_('settings.usersTab.badges.you')}</span>
                    {/if}
                    {#if account.is_superuser}
                        <span class="rounded-full border border-lf-info-line bg-lf-info-soft px-2 py-0.5 text-xs text-lf-info-on-soft">{$_('settings.usersTab.badges.admin')}</span>
                    {/if}
                    {#if pendingSetup}
                        <span class="rounded-full border border-lf-subtle bg-lf-neutral px-2 py-0.5 text-xs text-lf-secondary" data-testid="users-badge-pending-setup">{$_('settings.usersTab.badges.pendingSetup')}</span>
                    {:else if pendingVerification}
                        <span class="rounded-full border border-lf-subtle bg-lf-neutral px-2 py-0.5 text-xs text-lf-secondary" data-testid="users-badge-pending-verification">{$_('settings.usersTab.badges.pendingVerification')}</span>
                    {:else if !account.is_active}
                        <span class="rounded-full border border-lf-subtle bg-lf-neutral px-2 py-0.5 text-xs text-lf-secondary" data-testid="users-badge-inactive">{$_('settings.usersTab.badges.inactive')}</span>
                    {/if}
                    {#if door.noWayIn}
                        <span class="rounded-full border border-lf-warning-line bg-lf-warning-soft px-2 py-0.5 text-xs text-lf-warning-on-soft" data-testid="users-badge-no-way-in">{$_('settings.usersTab.badges.noWayIn')}</span>
                    {/if}
                    {#if pendingEmailChange}
                        <span class="inline-flex items-center gap-1 rounded-full border border-lf-info-line bg-lf-info-soft px-2 py-0.5 text-xs text-lf-info-on-soft" data-testid="users-badge-pending-email-change">
                            <Clock aria-hidden="true" class="h-3 w-3" />{$_('settings.usersTab.badges.pendingEmailChange')}
                        </span>
                    {/if}
                    {#if account.protected}
                        <span class="rounded-full border border-lf-warning-line bg-lf-warning-soft px-2 py-0.5 text-xs text-lf-warning-on-soft">{$_('settings.usersTab.badges.protected')}</span>
                    {/if}
                </span>
                <span class="block text-xs wrap-anywhere text-lf-muted">
                    {account.email} · {$_('settings.usersTab.createdOn', {values: {date: formatDateTime(account.created_at)}})}
                </span>
                {#if account.provider_linked && account.provider_last_login_at}
                    <span class="block text-xs text-lf-muted" data-testid="users-last-sso">{$_('settings.usersTab.lastSso', {values: {date: formatDateTime(account.provider_last_login_at)}})}</span>
                {/if}
            </span>
        </Button>
        {#if pendingVerification}
            <Tooltip label={$_('common.aboutLabel', {values: {label: $_('settings.usersTab.badges.pendingVerification')}})} maxWidth="320px" position="left" testId="users-pending-verification-info" text={$_('settings.usersTab.pendingVerificationHint')} wrapperClass="shrink-0">
                <span class="block p-1 text-lf-muted hover:text-lf-primary">
                    <Info aria-hidden="true" class="h-4 w-4" />
                </span>
            </Tooltip>
        {/if}
    </div>

    {#if expanded}
        <div class="mt-3 pl-7" id="{uid}-panel">
            {#if isSelf}
                <p class="text-sm text-lf-muted" data-testid="users-self-hint">
                    {$_('settings.usersTab.selfHint')}
                    <a class="text-lf-link hover:underline" href={settingsTabHref('profile')}>{$_('settings.profile')}</a>
                </p>
            {:else}
                {#if door.note}
                    <div class="mb-3" data-testid="users-door" data-tone={door.note.tone}>
                        {#if door.note.tone === 'warning'}
                            <InfoBanner variant="warning"><ReasonRemedy reason={$_(door.note.reason, doorValues)} remedy={door.note.remedy && $_(door.note.remedy, doorValues)} /></InfoBanner>
                        {:else}
                            <ReasonRemedy plain reason={$_(door.note.reason, doorValues)} remedy={door.note.remedy && $_(door.note.remedy, doorValues)} />
                        {/if}
                    </div>
                {/if}
                <div class="flex flex-wrap gap-2">
                    {#if account.is_active}
                        <Button label={$_('settings.usersTab.actions.deactivate')} icon={UserX} size="sm" reason={reasonText(deactivateReason)} reasonCode={deactivateReason ?? undefined} onclick={() => onAction('deactivate', account)} data-testid="users-action-deactivate" />
                    {:else if pendingSetup}
                        <!-- The waiting initial administrator's setup link revoked: the cancellation (A-43) -->
                        <Button label={$_('settings.usersTab.actions.cancelSetup')} icon={Link2Off} size="sm" reason={reasonText(cancelReason)} reasonCode={cancelReason ?? undefined} onclick={() => onAction('cancel-setup', account)} data-testid="users-action-cancel-setup" />
                    {:else}
                        <Button label={$_('settings.usersTab.actions.reactivate')} icon={UserCheck} size="sm" reason={reasonText(reactivateReason)} reasonCode={reactivateReason ?? undefined} onclick={() => onAction('reactivate', account)} data-testid="users-action-reactivate" />
                    {/if}
                    {#if account.is_superuser}
                        <Button label={$_('settings.usersTab.actions.demote')} icon={ShieldOff} size="sm" reason={reasonText(demoteReason)} reasonCode={demoteReason ?? undefined} onclick={() => onAction('demote', account)} data-testid="users-action-demote" />
                    {:else}
                        <Button label={$_('settings.usersTab.actions.promote')} icon={ShieldCheck} size="sm" onclick={() => onAction('promote', account)} data-testid="users-action-promote" />
                    {/if}
                    <Button
                        label={$_(door.link === 'reset' ? 'settings.usersTab.actions.resetLink' : 'settings.usersTab.actions.backLink')}
                        icon={KeyRound}
                        size="sm"
                        reason={reasonText(protectedReason)}
                        reasonCode={protectedReason ?? undefined}
                        onclick={() => onAction('reset-link', account)}
                        data-testid="users-action-reset-link"
                    />
                    <Button label={$_('settings.usersTab.actions.signOut')} icon={LogOut} size="sm" reason={reasonText(protectedReason)} reasonCode={protectedReason ?? undefined} onclick={() => onAction('sign-out', account)} data-testid="users-action-sign-out" />
                    <Button label={$_('settings.usersTab.actions.restartGuides')} icon={RotateCcw} size="sm" onclick={() => onAction('restart-guides', account)} data-testid="users-action-restart-guides" />
                    <Button label={$_('common.delete')} icon={Trash2} variant="danger" size="sm" reason={reasonText(deleteReason)} reasonCode={deleteReason ?? undefined} onclick={() => onAction('delete', account)} data-testid="users-action-delete" />
                </div>
                {#if pendingSetup}
                    <p class="mt-2 text-xs text-lf-muted" data-testid="users-pending-setup-hint">{$_('settings.usersTab.pendingSetupHint')}</p>
                {/if}
                {#each reasons as reason (reason)}
                    <p class="mt-2 text-xs text-lf-muted">{$_(REASON_KEY[reason])}</p>
                {/each}
            {/if}
        </div>
    {/if}
</li>
