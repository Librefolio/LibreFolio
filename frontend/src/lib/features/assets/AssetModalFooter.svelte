<!--
  AssetModalFooter — the footer of AssetModal: the Active and Benchmark switches, Cancel and Save.
  Svelte 5 runes.
-->
<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import {Button} from '$lib/components/ui/button';
    import ExplainLabel from '$lib/components/ui/feedback/ExplainLabel.svelte';
    import Switch from '$lib/components/ui/input/Switch.svelte';

    interface Props {
        active: boolean;
        isBenchmark: boolean;
        saving: boolean;
        isValid: boolean;
        /** Tour-only preview: no Save button. */
        tourPreview: boolean;
        editMode: boolean;
        oncancel: () => void;
        onsave: () => void;
    }

    let {active = $bindable(), isBenchmark = $bindable(), saving, isValid, tourPreview, editMode, oncancel, onsave}: Props = $props();
</script>

<!-- Footer: switches and buttons share a row when they fit; on a phone the buttons wrap
     under the switches (right-aligned), and each group can wrap in longer locales. Below `sm`
     the switches fill their row, justified: each with its label (which explains itself) is one piece, Active
     on the left edge, Benchmark on the right one — also when it wraps. -->
<div class="flex flex-wrap items-center justify-between gap-3 px-6 py-4 border-t border-lf-subtle">
    <div class="flex w-full flex-wrap items-center gap-2 sm:w-auto">
        <div class="flex shrink-0 items-center gap-1.5 sm:gap-2">
            <!-- R1 (85 BTN-9): the switch's name explains itself; the switch keeps it through `labelledby`. -->
            <span id="asset-active-label" class="text-sm font-medium text-lf-secondary">
                <ExplainLabel text={active ? $t('common.active') : $t('assets.edit.status.inactive')} help={$t('assets.modal.activeTooltip')} />
            </span>
            <Switch checked={active} labelledby="asset-active-label" testId="asset-active-toggle" disabled={saving} dim={false} onchange={(next) => (active = next)} />
        </div>

        <span class="mx-1 hidden h-5 w-px bg-lf-subtle sm:block"></span>

        <div class="ml-auto flex shrink-0 items-center gap-1.5 sm:gap-2">
            <span id="asset-benchmark-label" class="text-sm font-medium text-lf-secondary">
                <ExplainLabel text={$t('assets.modal.benchmark')} help={$t('assets.modal.benchmarkTooltip')} />
            </span>
            <Switch checked={isBenchmark} labelledby="asset-benchmark-label" testId="asset-benchmark-toggle" disabled={saving} dim={false} onchange={(next) => (isBenchmark = next)} />
        </div>
    </div>

    <div class="flex flex-wrap items-center justify-end gap-3 ml-auto">
        <Button label={$t('common.cancel')} disabled={saving} data-testid="asset-modal-cancel" onclick={oncancel} />
        {#if !tourPreview}
            <Button label={editMode ? $t('assets.modal.saveChanges') : $t('assets.modal.createAsset')} variant="primary" busy={saving} busyLabel={$t('common.saving')} disabled={!isValid} data-testid="asset-modal-save" onclick={onsave} />
        {/if}
    </div>
</div>
