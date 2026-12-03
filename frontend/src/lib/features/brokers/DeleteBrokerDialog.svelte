<script lang="ts">
    /**
     * DeleteBrokerDialog - Confirmation dialog for broker deletion
     */
    import {createEventDispatcher} from 'svelte';
    import {_} from '$lib/i18n';
    import {AlertTriangle} from 'lucide-svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import CloseButton from '$lib/components/ui/button/CloseButton.svelte';
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import InfoBanner from '$lib/components/ui/feedback/InfoBanner.svelte';

    type DispatchEvents = {
        confirm: {force: boolean};
        cancel: void;
        viewTransactions: void;
    };
    const dispatch = createEventDispatcher<DispatchEvents>();

    // Props
    export let isOpen = false;
    export let brokerName = '';
    export let transactionCount = 0;
    export let blocked = false;
    export let loading = false;

    $: isBlocked = blocked && transactionCount > 0;

    function handleConfirm(force: boolean) {
        dispatch('confirm', {force});
    }

    function handleCancel() {
        if (!loading) {
            dispatch('cancel');
        }
    }

    function handleViewTransactions() {
        if (!loading) {
            dispatch('viewTransactions');
        }
    }
</script>

<ModalBase closeOnBackdropClick={!loading} closeOnEscape={!loading} maxWidth="md" onRequestClose={handleCancel} open={isOpen} testId="delete-broker-dialog" zIndex={60}>
    <!-- Header -->
    <div class="flex items-center justify-between p-4 border-b border-lf-subtle">
        <div class="flex items-center space-x-2 text-lf-danger">
            <AlertTriangle size={24} />
            <h2 class="text-xl font-semibold">{isBlocked ? $_('brokers.deleteBlockedTitle') : $_('brokers.deleteBroker')}</h2>
        </div>
        <CloseButton disabled={loading} onclick={handleCancel} />
    </div>

    <!-- Content -->
    <div class="p-4">
        {#if isBlocked}
            <p class="text-lf-secondary mb-4">
                {$_('brokers.deleteBlockedMessage', {values: {count: transactionCount}})}
            </p>
            <InfoBanner variant="warning" showIcon={false}>
                <span class="text-sm">{$_('brokers.confirmDeleteWithTransactions', {values: {n: transactionCount}})}</span>
            </InfoBanner>
        {:else}
            <p class="text-lf-secondary">
                {$_('brokers.confirmDelete')}
            </p>
            <p class="mt-2 font-medium text-lf-primary">{brokerName}</p>
        {/if}
    </div>

    <!-- Actions -->
    <div class="flex items-center justify-end space-x-3 p-4 border-t border-lf-subtle">
        <Button label={$_('common.cancel')} disabled={loading} onclick={handleCancel} data-testid="delete-broker-cancel" />
        {#if isBlocked}
            <Button label={$_('brokers.goToTransactions')} disabled={loading} onclick={handleViewTransactions} data-testid="delete-broker-view-transactions" />
            <Button label={$_('brokers.forceCascadeDelete')} variant="danger-solid" busy={loading} busyLabel={$_('common.loading')} onclick={() => handleConfirm(true)} data-testid="delete-broker-force-delete" />
        {:else}
            <Button label={$_('common.delete')} variant="danger-solid" busy={loading} busyLabel={$_('common.loading')} onclick={() => handleConfirm(false)} data-testid="delete-broker-confirm" />
        {/if}
    </div>
</ModalBase>
