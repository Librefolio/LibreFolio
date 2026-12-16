<!--
  TxFormSideModals — the windows the form opens beside itself: a new broker, asset or event (W39) and the FX sync for
  the pairs the average cost misses. `TransactionFormModal` owns every value.
-->
<script lang="ts">
    import AssetModal from '$lib/features/assets/AssetModal.svelte';
    import BrokerModal from '$lib/features/brokers/BrokerModal.svelte';
    import FxSyncModal from '$lib/features/fx/FxSyncModal.svelte';
    import {getAssetInfo} from '$lib/stores/reference/assetStore';
    import EventCreateMiniModal from '../events/EventCreateMiniModal.svelte';
    import {eventTypesForTx} from '../events/eventTypes';
    import type {FormDraft} from './txFormTypes';

    interface Props {
        /** The form's z-index: its windows sit above it. */
        zIndex: number;
        createBrokerOpen: boolean;
        createAssetOpen: boolean;
        createEventOpen: boolean;
        onBrokerCreated: (broker: {id: number}) => void;
        onAssetCreated: (assetId: number) => void;
        draft: FormDraft;
        onEventCreated: (eventId: number) => void;
        showFxSyncModal: boolean;
        fxSyncDateStart: string;
        fxSyncDateEnd: string;
        fxSyncPairs: string[];
        onFxSynced: () => void;
    }

    let {zIndex, createBrokerOpen = $bindable(), createAssetOpen = $bindable(), createEventOpen = $bindable(), onBrokerCreated, onAssetCreated, draft, onEventCreated, showFxSyncModal = $bindable(), fxSyncDateStart, fxSyncDateEnd, fxSyncPairs, onFxSynced}: Props = $props();

    /**
     * The «new event» window's starting amount (DF-8i): the draft's cash, which is money. A type that can link a SPLIT
     * gets none: the window reads its suggestion as the split ratio, and a cash amount is never one.
     */
    let suggestedEventAmount = $derived(eventTypesForTx(draft.type).includes('SPLIT') ? '' : draft.cash?.amount || '');
</script>

<!-- W39: Inline broker creation modal. -->
<BrokerModal isOpen={createBrokerOpen} mode="create" zIndex={zIndex + 10} oncreated={(d) => onBrokerCreated(d)} onclose={() => (createBrokerOpen = false)} />

<!-- W39: Inline asset creation modal. AssetModal is Svelte 5 (runes). -->
<AssetModal bind:open={createAssetOpen} zIndex={zIndex + 10} oncreated={onAssetCreated} onclose={() => (createAssetOpen = false)} />

<!-- Inline event creation mini-modal -->
{#if draft.asset_id != null}
    <EventCreateMiniModal
        open={createEventOpen}
        assetId={draft.asset_id}
        assetName={getAssetInfo(draft.asset_id)?.display_name || ''}
        assetCurrency={getAssetInfo(draft.asset_id)?.currency || 'USD'}
        defaultDate={draft.date}
        suggestedAmount={suggestedEventAmount}
        defaultEventType={draft.type}
        zIndex={zIndex + 10}
        oncreated={(eventId) => {
            onEventCreated(eventId);
            createEventOpen = false;
        }}
        onclose={() => (createEventOpen = false)}
    />
{/if}

<!-- FxSyncModal for WAC missing pairs -->
{#if showFxSyncModal}
    <FxSyncModal
        bind:open={showFxSyncModal}
        dateStart={fxSyncDateStart}
        dateEnd={fxSyncDateEnd}
        pairs={fxSyncPairs}
        zIndex={zIndex + 10}
        onsynced={onFxSynced}
        onclose={() => {
            showFxSyncModal = false;
        }}
    />
{/if}
