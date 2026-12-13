<script lang="ts">
    import {_} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';

    interface Props {
        error?: string | null;
        onretry: () => void;
    }

    let {error = null, onretry}: Props = $props();
</script>

<aside class="mb-4 flex flex-col gap-3 rounded-xl border border-lf-warning-line bg-lf-warning-soft px-4 py-3 text-sm text-lf-warning-on-soft sm:flex-row sm:items-center sm:justify-between" data-testid="onboarding-bootstrap-degraded" role="status">
    <span>{error ?? $_('onboarding.errors.degraded')}</span>
    <!-- Retry is a button inside a warning banner: the banner chip of round 3 (proposal a). -->
    <Button label={$_('common.retry')} variant="chip" tone="warning" compact onclick={onretry} data-testid="onboarding-bootstrap-banner-retry" />
</aside>
