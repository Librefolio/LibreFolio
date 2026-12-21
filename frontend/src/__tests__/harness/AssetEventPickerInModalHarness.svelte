<!--
  AssetEventPickerInModalHarness — test-only host for the transaction form's event picker inside a ModalBase (Vitest + jsdom).

  The transaction form mounts the picker inside a ModalBase, which closes on an Escape that bubbles up to its backdrop.
  Both handlers are Svelte's delegated ones, so only the real ModalBase shows whether the picker consumes its own Escape.
  Lives under `src/__tests__/`, which `vitest.config.ts` excludes from coverage.
-->
<script lang="ts">
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import AssetEventPicker from '$lib/features/transactions/events/AssetEventPicker.svelte';

    interface Props {
        onRequestClose: () => void;
        onCreateNew?: () => void;
    }

    let {onRequestClose, onCreateNew}: Props = $props();
</script>

<ModalBase open={true} {onRequestClose} testId="event-picker-modal">
    <AssetEventPicker assetId={7} txDate="2024-06-10" value={null} onChange={() => {}} {onCreateNew} />
</ModalBase>
