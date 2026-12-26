<!--
  RetryNotice — something could not be loaded: what it was (the children), and «Retry», busy while it asks again.

  `error` when the failure leaves nothing to show, `warning` when something stays on screen. The caller wraps it in its
  own test id and passes `retryTestId` to the button.
-->
<script lang="ts">
    import type {Snippet} from 'svelte';
    import {_} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import InfoBanner from '$lib/components/ui/feedback/InfoBanner.svelte';

    interface Props {
        variant?: 'error' | 'warning';
        /** `md` for a notice that stands in place of a page's contents. */
        size?: 'sm' | 'md';
        onretry: () => unknown;
        retryTestId: string;
        children: Snippet;
    }

    let {variant = 'error', size = 'md', onretry, retryTestId, children}: Props = $props();

    let retrying = $state(false);

    async function retry() {
        retrying = true;
        try {
            await onretry();
        } finally {
            retrying = false;
        }
    }
</script>

<InfoBanner {variant} {size}>
    {@render children()}
    <Button label={$_('common.retry')} variant="chip" tone={variant === 'warning' ? 'warning' : 'danger'} size="sm" class="mt-2" busy={retrying} onclick={() => void retry()} data-testid={retryTestId} />
</InfoBanner>
