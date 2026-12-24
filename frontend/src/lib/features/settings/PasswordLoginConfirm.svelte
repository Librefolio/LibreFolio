<script lang="ts">
    /**
     * The confirmation of a narrower rule on passwords: what it risks («Nobody» only), whom it leaves out, by name, and
     * what happens to who is already in.
     */
    import {_} from '$lib/i18n';
    import InfoBanner from '$lib/components/ui/feedback/InfoBanner.svelte';
    import {ConfirmModal} from '$lib/components/table';
    import ReasonRemedy from '$lib/features/auth/ReasonRemedy.svelte';
    import type {Narrowing} from './passwordLoginMode';

    interface Props {
        /** The rule to confirm; `null` closes the dialog. */
        next: Narrowing | null;
        /** The usernames it leaves without a way in. */
        leftOut: string[];
        /** The provider's name, for `{provider}`. */
        provider: string;
        onConfirm: () => void;
        onCancel: () => void;
    }

    let {next, leftOut, provider, onConfirm, onCancel}: Props = $props();

    const mode = $derived(next ?? 'admins');
</script>

{#snippet words()}
    <div class="space-y-3 text-sm text-lf-primary">
        {#if mode === 'off'}
            <div data-testid="password-login-risk">
                <InfoBanner variant="warning">
                    <ReasonRemedy reason={$_('settings.passwordLogin.confirm.risk.reason', {values: {provider}})} remedy={$_('settings.passwordLogin.confirm.risk.remedy')} />
                </InfoBanner>
            </div>
        {/if}
        {#if leftOut.length > 0}
            <div data-count={leftOut.length} data-testid="password-login-left-out">
                <InfoBanner variant="warning">
                    <ReasonRemedy reason={$_('settings.passwordLogin.confirm.leftOut.reason', {values: {count: leftOut.length, provider}})} />
                    <ul class="my-1 list-inside list-disc break-words">
                        {#each leftOut as username (username)}
                            <li>{username}</li>
                        {/each}
                    </ul>
                    <p>{$_('settings.passwordLogin.confirm.leftOut.remedy')}</p>
                </InfoBanner>
            </div>
        {/if}
        <p>{$_(`settings.passwordLogin.confirm.${mode}.inside`, {values: {provider}})}</p>
        <p class="text-lf-secondary">{$_('settings.passwordLogin.confirm.sooner')}</p>
    </div>
{/snippet}

<ConfirmModal confirmText={$_(`settings.passwordLogin.confirm.${mode}.confirm`)} details={words} headerData={{'data-mode': mode}} message="" {onCancel} {onConfirm} open={next !== null} testId="password-login-confirm" title={$_(`settings.passwordLogin.confirm.${mode}.title`)} warning />
