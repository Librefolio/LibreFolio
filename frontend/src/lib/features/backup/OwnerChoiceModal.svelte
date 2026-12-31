<!--
  OwnerChoiceModal — which user of an uploaded backup becomes the paying administrator (lot A5-2; mounted by the restore of
  workstream B, on a managed instance only).

  The chosen account gets the owner's email (`LIBREFOLIO_ADMIN_EMAIL`), is made an administrator and protected. A user who
  already has the owner's email is selected at once and the choice is forced; otherwise the person chooses.

  How that account signs in afterwards, two ways, each with its notice (`data-way`):
  - `link`: its password is reset, and a new one is chosen from the link sent to the owner's email;
  - `password`, only with `mayUsePassword` and an account that has one: its password in the backup is typed here and stays.
    «I do not have this password» goes to the link.

  The modal calls no server: it answers with the user's id, and the password when there is one. It then waits for the
  answer, and says a refusal about that password itself (`OWNER_PASSWORD_KEYS`); the password is kept nowhere.
-->
<script lang="ts">
    import {tick, untrack} from 'svelte';
    import {CircleX, Crown, KeyRound, ShieldCheck, UserX} from 'lucide-svelte';
    import {_} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import PasswordInput from '$lib/components/ui/input/PasswordInput.svelte';
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import {sameEmail} from '$lib/features/auth/emailCase';
    import {OWNER_PASSWORD_KEYS} from './restoreText';

    /** A user of the backup. `id` is the one in the restored database. */
    export interface OwnerCandidate {
        id: number;
        username: string;
        email: string;
        is_superuser: boolean;
        is_active: boolean;
        /** Whether the backup keeps a password of it: without one it signed in with a provider only. */
        has_password: boolean;
    }

    /** The longest password the server takes with a confirmation (`RestoreConfirmRequest.owner_password`): past it, it refuses the whole request. */
    const OWNER_PASSWORD_MAX_LENGTH = 1024;

    interface Props {
        open: boolean;
        /** The owner's email (`LIBREFOLIO_ADMIN_EMAIL`): the notice names it. */
        ownerEmail: string;
        users: OwnerCandidate[];
        /** Whoever confirms may choose with the password of the backup: the owner of now, and nobody else. */
        mayUsePassword?: boolean;
        /** «Confirm» with a choice made: the id of the user, and its password when one was typed. The answer to a password is
         * a refusal the window says (a code of `OWNER_PASSWORD_KEYS`), or `null`. */
        onConfirm: (userId: number, password?: string) => void | Promise<string | null>;
        /** «Cancel», Escape, a click outside: the restore does not go on. */
        onCancel: () => void;
        /** The restore is working: every control is off. */
        busy?: boolean;
    }

    let {open, ownerEmail, users, mayUsePassword = false, onConfirm, onCancel, busy = false}: Props = $props();

    const uid = $props.id();
    let chosen = $state<number | null>(null);

    // The account that already has the owner's email, in any A–Z case: the choice is forced
    const holder = $derived(users.find((user) => sameEmail(user.email, ownerEmail)) ?? null);
    const locked = $derived(holder !== null);
    const selected = $derived(holder ? holder.id : chosen);
    const account = $derived(users.find((user) => user.id === selected) ?? null);

    let password = $state('');
    /** «I do not have this password», said of the chosen account. */
    let byLink = $state(false);
    let refusal = $state<string | null>(null);
    /** The password is out to the server: everything is off until it answers. */
    let sending = $state(false);
    // What the server said since the report was read, true however many times the window opens
    let notOwner = $state(false);
    let foundWithout = $state<number[]>([]);

    const off = $derived(busy || sending);
    const byPassword = $derived(mayUsePassword && !notOwner);
    const keepsPassword = (user: OwnerCandidate): boolean => user.has_password && !foundWithout.includes(user.id);
    const hasPassword = $derived(account !== null && keepsPassword(account));
    /** The opening words ask for a password: an account that may be chosen has one. */
    const speaksOfPassword = $derived(byPassword && (holder ? [holder] : users).some(keepsPassword));
    /** The password of the chosen account is asked. */
    const asks = $derived(byPassword && hasPassword && !byLink);
    const ready = $derived(selected !== null && (!asks || password !== ''));

    let list = $state<HTMLElement>();
    let passwordPart = $state<HTMLElement>();

    /** Forget what was typed and what was said about it. */
    function clear(): void {
        password = '';
        refusal = null;
    }

    $effect(() => {
        const opened = open;
        untrack(() => {
            clear();
            byLink = false;
            if (opened) chosen = null;
        });
    });

    async function choose(user: OwnerCandidate): Promise<void> {
        if (off || locked || user.id === chosen) {
            return;
        }
        chosen = user.id;
        byLink = false;
        clear();
        await showPasswordPart();
    }

    /** Bring what is asked or said about the password in sight: on a short screen it is under the list, past the edge. */
    async function showPasswordPart(): Promise<void> {
        await tick();
        passwordPart?.scrollIntoView?.({block: 'nearest'});
    }

    async function switchWay(): Promise<void> {
        byLink = !byLink;
        clear();
        await tick();
        passwordPart?.querySelector('input')?.focus();
    }

    async function confirm(): Promise<void> {
        if (off || !ready || selected === null) {
            return;
        }
        if (!asks) {
            void onConfirm(selected);
            return;
        }
        const userId = selected;
        let refused: string | null = null;
        sending = true;
        try {
            const answer = await onConfirm(userId, password);
            if (typeof answer === 'string') refused = answer;
        } finally {
            clear();
            sending = false;
        }
        if (refused !== null) await say(refused, userId);
    }

    /** A refusal about the password: the field again, or the way of the link when the password cannot be used. */
    async function say(code: string, userId: number): Promise<void> {
        if (code === 'owner_no_password') foundWithout = [...foundWithout, userId];
        else refusal = code;
        if (code === 'owner_password_not_owner') notOwner = true;
        await tick();
        // Without the field the focus goes to the account, never to a button that would confirm without a password
        (passwordPart?.querySelector('input') ?? list?.querySelector<HTMLElement>('[aria-checked="true"]'))?.focus({preventScroll: true});
        await showPasswordPart();
    }
</script>

<ModalBase closeOnBackdropClick={!off} closeOnEscape={!off} labelledBy="{uid}-title" maxWidth="lg" {open} onRequestClose={onCancel}>
    <!-- The frame cuts what is taller than the screen: the whole content scrolls, and nothing inside it on its own. -->
    <div class="max-h-[85vh] space-y-4 overflow-y-auto p-6 text-lf-primary" data-locked={String(locked)} data-testid="owner-choice-modal">
        <div class="space-y-1">
            <h2 class="text-lg font-semibold" id="{uid}-title">{$_('backup.ownerChoice.title')}</h2>
            <p class="text-sm text-lf-secondary">{$_(speaksOfPassword ? 'backup.ownerChoice.introPassword' : 'backup.ownerChoice.intro')}</p>
            {#if locked}
                <p class="text-xs text-lf-muted">{$_('backup.ownerChoice.locked')}</p>
            {/if}
        </div>

        {#if users.length === 0}
            <p class="rounded-md border border-lf-subtle bg-lf-panel px-3 py-2 text-sm text-lf-muted" data-testid="owner-choice-empty">{$_('backup.ownerChoice.empty')}</p>
        {:else}
            <div bind:this={list} aria-labelledby="{uid}-title" class="space-y-2" role="radiogroup">
                {#each users as user (user.id)}
                    {@const matches = holder !== null && user.id === holder.id}
                    <button
                        aria-checked={selected === user.id}
                        class="flex w-full flex-wrap items-center gap-x-3 gap-y-1.5 rounded-md border px-3 py-2 text-left text-sm focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-lf-focus disabled:cursor-not-allowed disabled:opacity-50 {selected === user.id
                            ? 'border-lf-focus bg-lf-selected'
                            : 'border-lf-input bg-lf-card hover:bg-lf-hover'}"
                        data-active={String(user.is_active)}
                        data-admin={String(user.is_superuser)}
                        data-matches-owner={String(matches)}
                        data-selected={String(selected === user.id)}
                        data-testid="owner-choice-option"
                        data-user-id={user.id}
                        disabled={off || (locked && !matches)}
                        onclick={() => void choose(user)}
                        role="radio"
                        type="button"
                    >
                        <!-- The badges stand beside the name and the address only where both fit whole, otherwise under them. -->
                        <span class="min-w-0 max-w-full flex-auto">
                            <span class="block break-words font-medium" data-testid="owner-choice-name">{user.username}</span>
                            <span class="block break-words text-xs {selected === user.id ? 'text-lf-secondary' : 'text-lf-muted'}" data-testid="owner-choice-email">{user.email}</span>
                        </span>
                        {#if matches || user.is_superuser || !user.is_active}
                            <span class="flex flex-wrap gap-1.5">
                                {#if matches}
                                    <span class="inline-flex items-center gap-1 rounded-full border border-lf-subtle bg-lf-neutral px-2 py-0.5 text-xs text-lf-secondary" data-testid="owner-choice-badge"><Crown aria-hidden="true" class="h-3 w-3" />{$_('backup.ownerChoice.ownerBadge')}</span>
                                {/if}
                                {#if user.is_superuser}
                                    <span class="inline-flex items-center gap-1 rounded-full border border-lf-info-line bg-lf-info-soft px-2 py-0.5 text-xs text-lf-info-on-soft" data-testid="owner-choice-badge"
                                        ><ShieldCheck aria-hidden="true" class="h-3 w-3" />{$_('backup.ownerChoice.adminBadge')}</span
                                    >
                                {/if}
                                {#if !user.is_active}
                                    <span class="inline-flex items-center gap-1 rounded-full border border-lf-subtle bg-lf-neutral px-2 py-0.5 text-xs text-lf-secondary" data-testid="owner-choice-badge"><UserX aria-hidden="true" class="h-3 w-3" />{$_('backup.ownerChoice.inactiveBadge')}</span>
                                {/if}
                            </span>
                        {/if}
                    </button>
                {/each}
            </div>
        {/if}

        {#if account !== null && (byPassword || refusal !== null)}
            <div bind:this={passwordPart} class="space-y-1">
                {#if byPassword && !hasPassword}
                    <p class="flex items-start gap-2 text-sm text-lf-secondary" data-testid="owner-choice-without-password" role="status">
                        <KeyRound aria-hidden="true" class="mt-0.5 shrink-0 text-lf-muted" size={16} />
                        <span class="min-w-0 break-words">{$_('backup.ownerChoice.withoutPassword', {values: {username: account.username}})}</span>
                    </p>
                {/if}
                {#if asks}
                    <label class="block break-words text-xs font-medium text-lf-secondary" for="{uid}-password">{$_('backup.ownerChoice.passwordLabel', {values: {username: account.username}})}</label>
                    <PasswordInput
                        neverSaved
                        bind:value={password}
                        disabled={off}
                        hasError={refusal !== null}
                        id="{uid}-password"
                        maxlength={OWNER_PASSWORD_MAX_LENGTH}
                        oninput={() => (refusal = null)}
                        onkeydown={(event) => {
                            if (event.key === 'Enter') void confirm();
                        }}
                        testId="owner-choice-password"
                    />
                {/if}
                {#if refusal !== null}
                    <p class="flex items-start gap-2 text-sm text-lf-danger" data-code={refusal} data-testid="owner-choice-refusal" role="alert">
                        <CircleX aria-hidden="true" class="mt-0.5 shrink-0" size={16} />
                        <span class="min-w-0 break-words">{$_(OWNER_PASSWORD_KEYS[refusal], {values: {username: account.username}})}</span>
                    </p>
                {/if}
                {#if byPassword && hasPassword}
                    <p><Button label={$_(byLink ? 'backup.ownerChoice.havePassword' : 'backup.ownerChoice.noPassword')} variant="link" size="sm" dense wrap disabled={off} onclick={() => void switchWay()} data-testid="owner-choice-password-toggle" /></p>
                {/if}
            </div>
        {/if}

        {#if asks && account !== null}
            <div class="break-words rounded-md border border-lf-info-line bg-lf-info-soft px-3 py-2 text-sm text-lf-info-on-soft" data-testid="owner-choice-notice" data-way="password" role="note">
                {$_('backup.ownerChoice.keepsNotice', {values: {username: account.username, email: ownerEmail}})}
            </div>
        {:else if !byPassword || account !== null}
            <div class="rounded-md border border-lf-warning-line bg-lf-warning-soft px-3 py-2 text-sm text-lf-warning-on-soft" data-testid="owner-choice-notice" data-way="link" role="note">
                {$_('backup.ownerChoice.notice', {values: {email: ownerEmail}})}
            </div>
        {/if}

        <div class="flex flex-wrap justify-end gap-2">
            <Button label={$_('common.cancel')} compact disabled={off} onclick={onCancel} data-testid="owner-choice-cancel" />
            <Button label={$_('backup.ownerChoice.confirm')} variant="primary" compact busy={sending} disabled={off || !ready} onclick={() => void confirm()} data-testid="owner-choice-confirm" />
        </div>
    </div>
</ModalBase>
