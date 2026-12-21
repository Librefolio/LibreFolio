<!--
  TxFormSideModals — the windows the form opens beside itself: a new broker, asset or event (W39) and the FX sync for
  the pairs the average cost misses. `TransactionFormModal` owns every value.
-->
<script lang="ts">
    import AssetModal from '$lib/features/assets/AssetModal.svelte';
    import BrokerModal from '$lib/features/brokers/BrokerModal.svelte';
    import FxSyncModal from '$lib/features/fx/FxSyncModal.svelte';
    import {getAssetInfo} from '$lib/stores/reference/assetStore';
    import {txStoreGet} from '../txStore.svelte';
    import {loadEventValueBasis, type EventValueBasis} from '../events/eventValueBasis';
    import {bulkTouchesPosition, proposedEventValue, type BulkContext} from '../events/eventValue';
    import EventCreateMiniModal from '../events/EventCreateMiniModal.svelte';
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
        /** Inside the Bulk: its drafts (this row left out). They change the quantity held in a way the backend does not see (PF-E1). */
        getBulkContext?: () => BulkContext;
        onEventCreated: (eventId: number) => void;
        showFxSyncModal: boolean;
        fxSyncDateStart: string;
        fxSyncDateEnd: string;
        fxSyncPairs: string[];
        onFxSynced: () => void;
    }

    let {zIndex, createBrokerOpen = $bindable(), createAssetOpen = $bindable(), createEventOpen = $bindable(), onBrokerCreated, onAssetCreated, draft, getBulkContext, onEventCreated, showFxSyncModal = $bindable(), fxSyncDateStart, fxSyncDateEnd, fxSyncPairs, onFxSynced}: Props = $props();

    // PF-E1: the value «+ Nuovo evento» proposes for a dividend or an interest is the income per unit on the price axis
    // (`eventValue.ts`). The backend sends what it is made of for the broker, the asset and the day the user chose; it is asked
    // as soon as they are (the type is an income), so that it is there when the window opens.
    const INCOME_TYPES = ['DIVIDEND', 'INTEREST'];
    let basis = $state<{key: string; value: EventValueBasis | null} | null>(null);
    let basisKey = $derived(draft.asset_id != null && draft.broker_id > 0 && draft.date && INCOME_TYPES.includes(draft.type) ? `${draft.broker_id}|${draft.asset_id}|${draft.date}` : '');

    $effect(() => {
        const key = basisKey;
        if (!key) return;
        const [brokerId, assetId, date] = key.split('|');
        let current = true;
        void loadEventValueBasis(Number(brokerId), Number(assetId), date).then((value) => {
            if (current) basis = {key, value};
        });
        return () => {
            current = false;
        };
    });

    /** Read as the window opens: the drafts of the Bulk are not reactive, and they cannot change while the window is up. */
    let suggestedValue = $derived.by(() => {
        void createEventOpen;
        if (basis === null || basis.key !== basisKey || basis.value === null || draft.asset_id == null) return '';
        if (bulkTouchesPosition(getBulkContext?.(), draft.broker_id, draft.asset_id, txStoreGet)) return '';
        return proposedEventValue({
            type: draft.type,
            income: draft.cash?.amount,
            incomeCurrency: draft.cash?.code,
            assetCurrency: getAssetInfo(draft.asset_id)?.currency,
            heldQuantity: basis.value.heldQuantity,
            quoteBaseQuantity: basis.value.quoteBaseQuantity,
        });
    });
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
        suggestedAmount={suggestedValue}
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
