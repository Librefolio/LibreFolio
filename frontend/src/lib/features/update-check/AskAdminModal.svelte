<!--
  AskAdminModal — round 7: shown to NON-admin users when a newer LibreFolio
  release exists. Lists the administrators (username + email, when available)
  with the shared EmailContact (mailto link + copy button).
-->
<script lang="ts">
    import {_} from '$lib/i18n';
    import {Mail} from 'lucide-svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import EmailContact from '$lib/components/ui/display/EmailContact.svelte';
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';

    interface AdminEntry {
        username: string;
        email: string | null;
    }

    interface Props {
        open: boolean;
        admins: AdminEntry[];
        onClose: () => void;
    }

    let {open, admins, onClose}: Props = $props();
</script>

<ModalBase {open} onRequestClose={onClose} maxWidth="md" testId="ask-admin-modal">
    <div class="px-6 py-6 flex flex-col gap-3 bg-lf-card">
        <div class="flex items-center gap-3">
            <Mail size={24} class="text-lf-warning shrink-0" />
            <h2 class="text-lg font-semibold text-lf-primary">{$_('changelog.askAdminTitle')}</h2>
        </div>
        <p class="text-sm text-lf-secondary leading-relaxed" data-testid="ask-admin-message">
            {$_('changelog.askAdmin')}
        </p>
        <div class="flex flex-col gap-2" data-testid="ask-admin-list">
            {#each admins as admin (admin.username)}
                <div class="flex items-center justify-between gap-2 rounded-lg border border-lf-warning-line bg-lf-panel px-3 py-2" data-testid="ask-admin-row">
                    <span class="text-sm font-medium text-lf-primary">{admin.username}</span>
                    <EmailContact email={admin.email} testIdPrefix="ask-admin" />
                </div>
            {/each}
        </div>
    </div>
    <div class="px-6 py-4 bg-lf-card border-t border-lf-subtle">
        <Button label={$_('common.close')} variant="primary" size="lg" onclick={onClose} data-testid="ask-admin-close" />
    </div>
</ModalBase>
