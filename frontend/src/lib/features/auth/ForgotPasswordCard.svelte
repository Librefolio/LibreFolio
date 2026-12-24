<script lang="ts">
    import {onMount} from 'svelte';
    import {AlertTriangle, ArrowLeft, LogIn, Terminal, UserCog} from 'lucide-svelte';
    import {_} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import ForgotPasswordEmailForm from '$lib/features/email/ForgotPasswordEmailForm.svelte';
    import {instanceConfig} from '$lib/features/instance/instanceConfig.svelte';
    import {managedConfirmed} from '$lib/features/instance/profile';
    import {signInDoor} from './signInDoor';

    interface Props {
        ongotoLogin?: () => void;
    }

    let {ongotoLogin}: Props = $props();

    // Where not everyone may use a password there is nothing to reset: the card says whom to ask instead
    const door = $derived(signInDoor(instanceConfig.config));

    // Workstream E: with an email with a link able to go out, the reset link comes by email and the card shows no server
    // commands — the administrator's guide keeps them (developer's decision, 09/11/2026, lot UA1; it replaces the closed
    // panel of decision P1, 16/10). The sign-in page loads the configuration already: this shares its request.
    onMount(() => {
        void instanceConfig.load();
    });

    // Docker: the exec drops to the image's own user (gosu), so the files the command writes belong to the server's
    // user and not to root; the same line `./dev.py docker exec` runs (admin docs, «docker exec»).
    const DOCKER_RESET_COMMAND = 'docker compose exec librefolio sh -c \'exec gosu "${LIBREFOLIO_UID:-1000}:${LIBREFOLIO_GID:-1000}" python dev.py "$@"\' sh user reset <username> <new_password>';

    // The server commands are for whoever runs the server, when no reset link can go by email: shown once the server
    // said self-hosted. A managed instance's users have no terminal: they ask their administrator for a reset link
    // (F05). Before the answer, neither; when the request failed before any answer, the advice that holds for both
    // profiles: ask the administrator (FPM-08).
</script>

<div class="w-full max-w-lg bg-lf-card text-lf-primary border border-lf-raised rounded-2xl shadow-2xl shadow-lf-shadow overflow-hidden flex flex-col font-sans" data-testid="forgot-modal">
    <!-- Header Section (Dark Green) -->
    <div class="bg-lf-brand p-8 flex flex-col items-center justify-center space-y-2">
        <div class="flex items-center space-x-3 text-lf-on-brand">
            <div class="w-10 h-10 rounded-lg flex items-center justify-center p-1 bg-lf-logo">
                <img alt="LibreFolio" class="max-w-full max-h-full object-contain" src="/logo.png" />
            </div>
            <span class="text-2xl font-bold tracking-wide">LibreFolio</span>
        </div>
    </div>

    <!-- Body Section -->
    <div class="p-8 pt-6 space-y-4">
        {#snippet commands()}
            <div class="bg-lf-terminal border border-lf-terminal-line text-lf-terminal-prompt font-mono text-sm p-3 rounded-lg overflow-x-auto" data-testid="forgot-reset-commands">
                <code class="block whitespace-pre text-lf-terminal-comment"># Docker</code>
                <code class="block whitespace-pre">{DOCKER_RESET_COMMAND}</code>
                <code class="block whitespace-pre mt-2 text-lf-terminal-comment"># Manual install</code>
                <code class="block whitespace-pre">./dev.py user reset &lt;username&gt; &lt;new_password&gt;</code>
            </div>

            <p class="text-xs text-lf-muted">
                {$_('auth.contactAdministrator')}
            </p>
        {/snippet}

        {#snippet askAdmin()}
            <div class="bg-lf-panel rounded-lg p-4 flex items-start space-x-3 text-sm text-lf-secondary" data-testid="forgot-ask-admin">
                <UserCog class="text-lf-muted flex-shrink-0 mt-0.5" size={18} />
                <p>{$_('auth.askAdminToResetPassword')}</p>
            </div>
        {/snippet}

        {#snippet providerPanel(Icon: typeof LogIn, reason: string, remedy: string)}
            <div class="bg-lf-panel rounded-lg p-4 flex items-start space-x-3 text-sm text-lf-secondary" data-testid="forgot-provider">
                <Icon class="text-lf-muted flex-shrink-0 mt-0.5" size={18} />
                <div class="space-y-1 min-w-0">
                    <p class="font-medium text-lf-primary">{reason}</p>
                    <p>{remedy}</p>
                </div>
            </div>
        {/snippet}

        {#if door.mode !== 'on'}
            <h1 class="text-center text-lg font-bold text-lf-primary">{$_('auth.oidc.cantEnter')}</h1>
            {@render providerPanel(UserCog, $_('auth.oidc.help.reason', {values: {provider: door.label}}), $_('auth.oidc.help.remedy', {values: {provider: door.label}}))}
        {:else if instanceConfig.config.email?.links}
            <!-- Reset link by email (workstream E) -->
            <ForgotPasswordEmailForm />

            {#if managedConfirmed()}
                {@render askAdmin()}
            {/if}
        {:else if managedConfirmed() || (!instanceConfig.loaded && instanceConfig.failed)}
            {@render askAdmin()}
        {:else if instanceConfig.loaded}
            <!-- Warning Box -->
            <div class="bg-lf-warning-soft border border-lf-warning-line rounded-lg p-4 flex items-start space-x-3" data-testid="forgot-email-unavailable">
                <AlertTriangle class="text-lf-warning flex-shrink-0 mt-0.5" size={20} />
                <p class="text-sm text-lf-warning-on-soft">
                    {$_('auth.emailRecoveryNotAvailable')}
                </p>
            </div>

            <!-- Instructions Box -->
            <div class="bg-lf-panel rounded-lg p-4 space-y-3">
                <div class="flex items-center space-x-2 text-lf-secondary">
                    <Terminal size={18} />
                    <span class="font-medium text-sm">{$_('auth.serverTerminalInstructions')}</span>
                </div>

                {@render commands()}
            </div>
        {/if}

        {#if door.mode === 'on' && door.provider}
            {@render providerPanel(LogIn, $_('auth.oidc.forgot.reason', {values: {provider: door.label}}), $_('auth.oidc.forgot.remedy', {values: {provider: door.label}}))}
        {/if}

        <!-- Back to Login Button: secondary beside the form of an instance with a provider (the approved mockup) -->
        <Button label={$_('auth.backToLogin')} icon={ArrowLeft} variant={door.mode === 'on' && door.provider ? 'secondary' : 'primary'} size="lg" onclick={() => ongotoLogin?.()} data-testid="forgot-back-to-login" />
    </div>
</div>
