<script lang="ts">
    import {_} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import ToastContainer from '$lib/components/ui/feedback/ToastContainer.svelte';

    interface Props {
        error?: string | null;
        onretry: () => void;
        onlogout: () => void;
    }

    let {error = null, onretry, onlogout}: Props = $props();
</script>

<div class="flex min-h-screen items-center justify-center bg-lf-page p-4 text-lf-primary" data-testid="onboarding-bootstrap-blocked">
    <section class="w-full max-w-lg rounded-2xl border border-lf-danger-line bg-lf-card p-6 shadow-xl shadow-lf-shadow" role="alert">
        <h1 class="text-xl font-semibold text-lf-primary">
            {$_('onboarding.errors.loadTitle')}
        </h1>
        <p class="mt-2 text-sm text-lf-secondary">
            {error ?? $_('onboarding.errors.loadDescription')}
        </p>
        <div class="mt-5 flex justify-end gap-2">
            <Button label={$_('onboarding.welcome.logout')} variant="ghost-strong" onclick={onlogout} data-testid="onboarding-bootstrap-logout" />
            <Button label={$_('common.retry')} variant="primary" onclick={onretry} data-testid="onboarding-bootstrap-retry" />
        </div>
    </section>
    <!-- This screen replaces the app shell, and its container: a sign-out that fails has to be seen here too -->
    <ToastContainer />
</div>
