<!--
  BrokerSharingModal - Modal wrapper for managing broker access sharing

  Thin wrapper around BrokerSharingPanel.svelte (the actual sharing UI: donut
  chart, add/edit/remove users, save) — adds modal chrome only (title, X
  close button, unsaved-changes confirmation on close). The broker detail
  page's "Info" tab embeds BrokerSharingPanel directly, without this wrapper.

  Uses ModalBase for consistent modal behavior.
-->
<script lang="ts">
    import {_} from '$lib/i18n';
    import {Users} from 'lucide-svelte';
    import CloseButton from '$lib/components/ui/button/CloseButton.svelte';
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import {ConfirmModal} from '$lib/components/table';
    import BrokerSharingPanel from './BrokerSharingPanel.svelte';

    interface Props {
        open?: boolean;
        brokerId: number;
        brokerName?: string;
        readOnly?: boolean;
        onClose?: () => void;
        onChanged?: () => void;
    }

    let {open = false, brokerId, brokerName = '', readOnly = false, onClose = () => {}, onChanged}: Props = $props();

    let hasChanges = $state(false);
    let confirmCloseOpen = $state(false);

    function handleRequestClose() {
        if (!readOnly && hasChanges) {
            confirmCloseOpen = true;
        } else {
            doClose();
        }
    }

    function doClose() {
        confirmCloseOpen = false;
        onClose();
    }

    function confirmDiscard() {
        confirmCloseOpen = false;
        doClose();
    }
</script>

<ModalBase maxWidth="2xl" onRequestClose={handleRequestClose} {open} testId="broker-sharing-modal" zIndex={50}>
    <div class="bg-lf-card rounded-xl w-full flex flex-col max-h-[85vh]">
        <!-- Header -->
        <div class="p-4 border-b border-lf-subtle shrink-0">
            <div class="flex items-center justify-between">
                <div class="flex items-center gap-2">
                    <Users class="text-lf-link" size={20} />
                    <h2 class="text-lg font-semibold text-lf-primary">
                        {$_('brokers.sharing.title')} — {brokerName}
                    </h2>
                </div>
                <CloseButton onclick={handleRequestClose} />
            </div>
        </div>

        <!-- Body (scrollable) -->
        <div class="flex-1 overflow-y-auto p-4">
            <BrokerSharingPanel {brokerId} {readOnly} {onChanged} onCancel={handleRequestClose} bind:hasChanges />
        </div>
    </div>
</ModalBase>

<!-- Confirm Discard Changes Dialog -->
<ConfirmModal confirmText={$_('common.discardAndClose')} danger={false} message={$_('brokers.unsavedChanges')} onCancel={() => (confirmCloseOpen = false)} onConfirm={confirmDiscard} open={confirmCloseOpen} title={$_('common.discardChanges')} warning={true} zIndex={60} />
