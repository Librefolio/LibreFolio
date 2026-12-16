<script lang="ts">
    /**
     * When the link of an invitation, a password reset or an administrator's setup stops working (CF-7b): the
     * `expires_at` the token's check answers for a valid link, under the card. Nothing without one.
     */
    import {_} from '$lib/i18n';
    import {formatDateTime} from '$lib/utils/core/formatDateTime';

    interface Props {
        expiresAt: string | null | undefined;
    }

    let {expiresAt}: Props = $props();
</script>

{#if expiresAt}
    <p class="mt-3 w-full max-w-lg text-center text-xs text-lf-muted" data-testid="link-expires-at" data-expires-at={expiresAt}>{$_('auth.link.expiresAt', {values: {date: formatDateTime(expiresAt)}})}</p>
{/if}
