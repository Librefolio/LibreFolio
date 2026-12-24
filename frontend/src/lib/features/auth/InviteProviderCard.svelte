<script lang="ts">
    /** The page of an invitation where its account cannot use a password: the provider is the only way in. */
    import type {Snippet} from 'svelte';
    import {_} from '$lib/i18n';
    import InfoBanner from '$lib/components/ui/feedback/InfoBanner.svelte';
    import AuthCard from './AuthCard.svelte';
    import type {OidcNotice} from './oidcErrors';
    import ProviderNotice from './ProviderNotice.svelte';

    interface Props {
        provider: string;
        grantsAdmin: boolean;
        /** Why the last round could not start, in place of the invitation's own notice. */
        refusal?: Snippet;
        /** The button that starts the round, with its small text. */
        way: Snippet;
    }

    let {provider, grantsAdmin, refusal, way}: Props = $props();

    const INVITED: OidcNotice = {tone: 'info', reason: 'auth.oidc.invite.reason', remedy: 'auth.oidc.invite.remedy'};
</script>

<AuthCard testId="invite-provider-card">
    <div class="space-y-4">
        {#if refusal}
            {@render refusal()}
        {:else}
            <ProviderNotice notice={INVITED} {provider} testId="invite-provider-notice" />
        {/if}
        {#if grantsAdmin}
            <div data-testid="register-invite-admin-notice">
                <InfoBanner message={$_('auth.invite.adminNotice')} variant="warning" />
            </div>
        {/if}
        {@render way()}
    </div>
</AuthCard>
