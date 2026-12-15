<!--
  The acknowledgement between the analysis and the review: the parser's notices, grouped by severity and by file.
  The wizard decides when it is owed (`goNext`) and what it holds.
-->
<script lang="ts">
    import {AlertTriangle, Info} from 'lucide-svelte';
    import {_ as t} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import CloseButton from '$lib/components/ui/button/CloseButton.svelte';
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import BrimNoticeList from '$lib/features/transactions/import/BrimNoticeList.svelte';
    import type {NoticeSeverity, NoticeTally} from '$lib/features/transactions/import/importNotices';
    import type {BrimNotice} from '$lib/types';

    interface Props {
        open: boolean;
        /** At least one notice is a warning: the dialog takes the warning's colours and wording. */
        hasWarningSeverity: boolean;
        tally: NoticeTally;
        /** One section per severity that has notices, each with its files. */
        sections: {severity: NoticeSeverity; files: {fileName: string; fileId: string; pluginCode?: string; warnings: BrimNotice[]}[]}[];
        openPreview: (fileId: string, callerZIndex?: number, highlightRows?: number[]) => void;
        onClose: () => void;
        onConfirm: () => void;
    }

    let {open, hasWarningSeverity, tally, sections, openPreview, onClose, onConfirm}: Props = $props();
</script>

<!-- Step 3 → 4: parser notice acknowledgement (custom modal with accordion).
     Shown for both `info` and `warning` notices: an `info` is a deliberate plugin
     decision the user should see before the data lands, not noise to skip. -->
<ModalBase {open} maxWidth="4xl" zIndex={85} onRequestClose={onClose}>
    <!-- Header -->
    <div class="flex items-center gap-3 p-4 border-b border-lf-subtle">
        <div class="p-2 {hasWarningSeverity ? 'bg-lf-warning-soft' : 'bg-lf-info-soft'} rounded-full shrink-0">
            {#if hasWarningSeverity}
                <AlertTriangle size={18} class="text-lf-warning" />
            {:else}
                <Info size={18} class="text-lf-info" />
            {/if}
        </div>
        <div class="flex-1 min-w-0">
            <h2 class="text-base font-semibold text-lf-primary">{hasWarningSeverity ? $t('importWizard.warningConfirmTitle') : $t('importWizard.noticeConfirmTitle')}</h2>
            <p class="text-xs text-lf-muted mt-0.5">
                {hasWarningSeverity ? $t('importWizard.warningConfirmMessage', {values: {n: tally.warnings}}) : $t('importWizard.noticeConfirmMessage', {values: {n: tally.notes}})}
            </p>
        </div>
        <CloseButton onclick={onClose} />
    </div>
    <!-- Body: one block per severity, accordion by file inside -->
    <div class="p-4 space-y-4 max-h-[55vh] overflow-y-auto">
        {#each sections as section}
            <div class="space-y-2">
                {#if sections.length > 1}
                    <h3 class="flex items-center gap-1.5 text-xs font-semibold {section.severity === 'info' ? 'text-lf-info' : 'text-lf-warning'}">
                        {#if section.severity === 'info'}
                            <Info size={13} class="shrink-0" />
                        {:else}
                            <AlertTriangle size={13} class="shrink-0" />
                        {/if}
                        {section.severity === 'info' ? $t('importWizard.noticeSectionInfo') : $t('importWizard.noticeSectionWarning')}
                    </h3>
                {/if}
                {#each section.files as group}
                    <details open class="border {section.severity === 'info' ? 'border-lf-info-line' : 'border-lf-warning-line'} rounded-lg overflow-hidden">
                        <summary class="flex items-center justify-between px-3 py-2 cursor-pointer {section.severity === 'info' ? 'bg-lf-info-soft hover:bg-lf-info-line' : 'bg-lf-warning-soft hover:bg-lf-warning-line'} transition-colors list-none">
                            <!-- No file-preview button here: every notice below carries its own
                                 "open at row N" jump, which lands on the rows that matter. -->
                            <span class="text-xs font-medium {section.severity === 'info' ? 'text-lf-info-on-soft' : 'text-lf-warning-on-soft'} truncate flex-1 mr-2">
                                {group.fileName} <span class="opacity-70">({group.warnings.length})</span>
                            </span>
                        </summary>
                        <div class="px-4 py-2 bg-lf-card">
                            <BrimNoticeList notices={group.warnings} dense collapsibleEvidence pluginCodeOf={() => group.pluginCode} onGotoRow={(lines) => openPreview(group.fileId, 85, lines)} />
                        </div>
                    </details>
                {/each}
            </div>
        {/each}
    </div>
    <!-- Footer -->
    <div class="flex justify-end gap-2 p-4 border-t border-lf-subtle">
        <Button label={$t('common.cancel')} onclick={onClose} />
        <Button label={$t('importWizard.warningConfirmOk')} variant={hasWarningSeverity ? 'warning' : 'primary'} onclick={onConfirm} data-testid="import-wizard-warning-confirm" />
    </div>
</ModalBase>
