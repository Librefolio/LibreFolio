<script lang="ts">
    /**
     * Profile › Security, «SSO account»: the link between this account and the sign-in provider, and the one thing to do
     * with it. A button that is off has its reason beside it, in the row: a phone shows no tooltip.
     */
    import {Link, Unlink} from 'lucide-svelte';
    import {_} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import InfoBanner from '$lib/components/ui/feedback/InfoBanner.svelte';
    import ReasonRemedy from '$lib/features/auth/ReasonRemedy.svelte';
    import {uiLocaleStore} from '$lib/stores/app/uiLocale';
    import {linkedWords, type SsoLink, type SsoRow, type Words} from './ssoAccount';

    interface Props {
        link: SsoLink;
        row: SsoRow;
        /** The provider's name, for `{provider}`. */
        provider: string;
        onLink: () => void;
        onUnlink: () => void;
    }

    let {link, row, provider, onLink, onUnlink}: Props = $props();

    const since = $derived(row.state === 'linked' ? linkedWords(link, $uiLocaleStore) : null);

    const say = (words: Words) => ({reason: $_(words.reason, {values: {provider}}), remedy: words.remedy ? $_(words.remedy, {values: {provider}}) : undefined});
</script>

<div class="setting-row flex flex-col sm:flex-row sm:items-start sm:justify-between py-4 border-b border-lf-subtle gap-3" data-state={row.state} data-testid="sso-account">
    <div class="flex-1 min-w-0 space-y-1">
        <div class="text-sm font-medium text-lf-secondary">{$_('settings.sso.title')}</div>
        {#if since}
            <ReasonRemedy plain reason={$_(since.reason, {values: {provider, ...since.values}})} remedy={since.remedy ? $_(since.remedy) : undefined} />
        {/if}
        {#if row.words?.tone === 'warning'}
            <div class="pt-1" data-testid="sso-account-warning">
                <InfoBanner variant="warning"><ReasonRemedy {...say(row.words)} /></InfoBanner>
            </div>
        {:else if row.words}
            <ReasonRemedy plain {...say(row.words)} />
        {/if}
        {#if row.off}
            <div class="pt-1" data-testid="sso-account-off">
                <ReasonRemedy plain {...say(row.off)} />
            </div>
        {/if}
    </div>
    {#if row.action === 'link'}
        <Button label={$_('auth.oidc.link')} icon={Link} variant="primary" class="w-full sm:w-auto" disabled={!row.enabled} onclick={onLink} data-testid="sso-account-link" />
    {:else}
        <Button label={$_('settings.sso.unlink')} icon={Unlink} class="w-full sm:w-auto" disabled={!row.enabled} onclick={onUnlink} data-testid="sso-account-unlink" />
    {/if}
</div>
