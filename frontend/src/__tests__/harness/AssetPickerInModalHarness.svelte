<!--
  AssetPickerInModalHarness — test-only host for a single-mode AssetPickerPanel inside a ModalBase (Vitest + jsdom).

  The transaction form, «Merge assets» and the import's review step all mount the picker inside a ModalBase, which
  closes on an Escape that bubbles up to its backdrop. Both handlers are Svelte's delegated ones, so only the real
  ModalBase shows whether the picker consumes its own Escape.
  Lives under `src/__tests__/`, which `vitest.config.ts` excludes from coverage.
-->
<script lang="ts">
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import AssetPickerPanel from '$lib/components/ui/select/AssetPickerPanel.svelte';
    import type {PickerAsset} from '$lib/components/ui/select/assetPicker';

    interface Props {
        assets: readonly PickerAsset[];
        onRequestClose: () => void;
    }

    let {assets, onRequestClose}: Props = $props();
</script>

<ModalBase open={true} {onRequestClose} testId="asset-picker-modal">
    <AssetPickerPanel mode="single" {assets} blockedLabel="" testId="modal-picker" createLabel="probe: create" onCreateNew={() => {}} />
</ModalBase>
