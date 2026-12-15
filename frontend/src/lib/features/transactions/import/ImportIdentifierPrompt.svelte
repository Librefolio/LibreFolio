<!--
  Identifier prompt. Two shapes: a plain confirmation when the asset holds no code of that type,
  the primary chooser when it already holds a different one — because the answer to two ISINs for
  one bond is never to throw one away.
-->
<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import IdentifierPrimaryChooser from '$lib/features/assets/IdentifierPrimaryChooser.svelte';
    import {escapeHtml} from '$lib/utils/core/escapeHtml';
    import {sanitizeHtml} from '$lib/utils/core/sanitizeHtml';

    interface Props {
        open: boolean;
        /** The asset already holds another code of this type: the user picks which one is primary. */
        isConflict: boolean;
        existingValue: string | null;
        /** The codes the report gave. */
        values: string[];
        assetName: string | null;
        field: 'identifier_ticker' | 'identifier_isin' | null;
        /** The other keys that are stored as well. */
        extraOther: string[];
        labels: {cancel: string; skip: string; confirm: string};
        saving: boolean;
        primary: string | null;
        zIndex: number;
        onCancel: () => void;
        onSkip: () => void;
        onConfirm: () => void;
    }

    let {open, isConflict, existingValue, values, assetName, field, extraOther, labels, saving, primary = $bindable(), zIndex, onCancel, onSkip, onConfirm}: Props = $props();
</script>

<ModalBase {open} maxWidth="lg" onRequestClose={onCancel} {zIndex}>
    <div class="p-6">
        {#if isConflict}
            <IdentifierPrimaryChooser
                choices={[...(existingValue ? [{value: existingValue, origin: 'stored' as const}] : []), ...values.map((v) => ({value: v, origin: 'report' as const}))]}
                assetName={assetName ?? ''}
                typeLabel={field === 'identifier_ticker' ? 'Ticker' : 'ISIN'}
                isIsin={field === 'identifier_isin'}
                bind:primary
                testid="identifier-prompt-chooser"
            />
        {:else}
            <h2 class="text-base font-semibold text-lf-primary mb-3">
                {$t('importWizard.addIdentifier.title')}
            </h2>
            <p class="text-sm text-lf-secondary leading-relaxed" data-testid="identifier-prompt-body">
                {@html sanitizeHtml(
                    $t('importWizard.addIdentifier.body', {
                        values: {
                            asset: `<strong>${escapeHtml(assetName ?? '')}</strong>`,
                            value: `<strong>${escapeHtml(values[0] ?? '')}</strong>`,
                            type: field === 'identifier_ticker' ? 'Ticker' : 'ISIN',
                        },
                    }),
                )}
            </p>
        {/if}

        {#if extraOther.length > 0}
            <p class="mt-3 text-xs text-lf-muted" data-testid="identifier-prompt-extra-keys">
                {$t('importWizard.addIdentifier.alsoKeys', {values: {keys: extraOther.join(', ')}})}
            </p>
        {/if}

        <!-- Three buttons that never shrink: on a phone, in the longer languages, the row wraps (85 BTN-4). -->
        <div class="flex flex-wrap justify-end gap-2 mt-5">
            <Button label={labels.cancel} compact onclick={onCancel} data-testid="identifier-prompt-cancel" />
            <Button label={labels.skip} compact onclick={onSkip} data-testid="identifier-prompt-skip" />
            <Button label={labels.confirm} variant="primary" compact busy={saving} onclick={onConfirm} data-testid="identifier-prompt-confirm" />
        </div>
    </div>
</ModalBase>
