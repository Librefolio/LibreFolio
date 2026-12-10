<!--
  PromoteMergeModal.svelte — Stacked diff UI for resolving divergent fields
  when promoting two transactions into a paired type.

  F7 redesign: stacked layout (2 readonly boxes + 1 editable merge area below),
  TagInput for tags, textarea for description, global all-left/merge/right buttons.
  Works on both desktop and mobile.

  Plan D2 Step C5 + F7 redesign (2026-05-13).
  Plan D2 Bugfix 2 Step 6 — blue/pink sides, dirty guard (2026-05-13).
  Plan D2 Bugfix 3 Step 5 — removed green bg, top global buttons, no clickToSelect, textarea resize-none (2026-05-14).
  SP-C Step 5 — removed date/cost_basis sections, moved global buttons below fields (2026-05-15).
-->
<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import ConfirmModal from '$lib/components/ui/modals/ConfirmModal.svelte';
    import TagInput from '$lib/components/ui/input/TagInput.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {Link2, ArrowLeftRight} from 'lucide-svelte';
    import {getStringBadgeStyle} from '$lib/utils/colors';
    import {mergeStrings, mergeTagSets, textLength, TX_DESCRIPTION_MAX_LENGTH} from '$lib/features/transactions/bulk/promoteHelpers';
    import {formatFixed} from '$lib/utils/core/formatFixed';

    interface Props {
        open: boolean;
        txA?: {label: string; description: string; tags: string[]; date: string} | null;
        txB?: {label: string; description: string; tags: string[]; date: string} | null;
        targetTypeLabel: string;
        availableTags?: string[];
        onConfirm: (resolved: {description?: string; tags?: string[]}) => void;
        onCancel: () => void;
    }

    let {open, txA, txB, targetTypeLabel, availableTags = [], onConfirm, onCancel}: Props = $props();

    // Resolved values (editable merge area)
    let resDescription = $state('');
    let resTags: string[] = $state([]);

    // Dirty guard
    let showDiscardConfirm = $state(false);
    let initialSnapshot = $state('');
    let interacted = $state(false);

    // Divergence flags
    let diffDesc = $derived(txA?.description !== txB?.description);
    let diffTags = $derived(JSON.stringify(txA?.tags ?? []) !== JSON.stringify(txB?.tags ?? []));
    let hasDifferences = $derived(diffDesc || diffTags);

    // W-B70: the merged notes past the description's limit would be refused at save; the dialog counts them, as the
    // backend does (code points), and holds the confirmation until they fit.
    let descriptionLength = $derived(textLength(resDescription));
    let descriptionTooLong = $derived(diffDesc && descriptionLength > TX_DESCRIPTION_MAX_LENGTH);

    // All available tags for TagInput: union of both sides + availableTags prop
    let allTagSuggestions = $derived([...new Set([...(txA?.tags ?? []), ...(txB?.tags ?? []), ...availableTags])]);

    function currentSnapshot(): string {
        return JSON.stringify({resDescription, resTags});
    }

    let dirty = $derived(interacted || (initialSnapshot !== '' && currentSnapshot() !== initialSnapshot));

    // Reset resolved values when modal opens
    $effect(() => {
        if (!open || !txA || !txB) return;
        resDescription = mergeStrings(txA.description, txB.description);
        resTags = mergeTagSets(txA.tags, txB.tags);
        interacted = false;
        // Capture initial snapshot after values are set (next tick)
        setTimeout(() => {
            initialSnapshot = currentSnapshot();
        }, 0);
    });

    // Global actions
    function allLeft() {
        interacted = true;
        if (diffDesc) resDescription = txA?.description ?? '';
        if (diffTags) resTags = [...(txA?.tags ?? [])];
    }
    function allMerge() {
        interacted = true;
        if (diffDesc) resDescription = mergeStrings(txA?.description ?? '', txB?.description ?? '');
        if (diffTags) resTags = mergeTagSets(txA?.tags ?? [], txB?.tags ?? []);
    }
    function allRight() {
        interacted = true;
        if (diffDesc) resDescription = txB?.description ?? '';
        if (diffTags) resTags = [...(txB?.tags ?? [])];
    }

    function handleConfirm() {
        if (descriptionTooLong) return;
        const resolved: Record<string, unknown> = {};
        if (diffDesc) resolved.description = resDescription;
        if (diffTags) resolved.tags = resTags;
        onConfirm(resolved as {description?: string; tags?: string[]});
    }

    function handleCancel() {
        if (dirty) {
            showDiscardConfirm = true;
            return;
        }
        onCancel();
    }
</script>

<ModalBase {open} maxWidth="2xl" onRequestClose={handleCancel} testId="promote-merge-modal">
    <div class="flex flex-col max-h-[80vh] rounded-lg" data-testid="promote-merge-modal-content">
        <!-- Sticky Header -->
        <div class="p-5 pb-3 border-b border-lf-subtle shrink-0">
            <div class="flex items-center gap-2 text-lg font-semibold text-lf-primary">
                <Link2 size={20} class="text-lf-success" />
                <span>{$t('transactions.promote.mergeTitle', {values: {type: targetTypeLabel}})}</span>
            </div>
        </div>

        <!-- Scrollable Body -->
        <div class="p-5 py-4 space-y-4 overflow-y-auto flex-1 min-h-0">
            {#if hasDifferences && txA && txB}
                <p class="text-sm text-lf-muted">
                    {$t('transactions.promote.mergeSubtitle')}
                </p>

                <div class="space-y-4">
                    <!-- Description (B10: textarea for newlines) -->
                    {#if diffDesc}
                        <div class="border border-lf-subtle rounded-lg p-3" data-testid="promote-merge-field-description">
                            <div class="flex items-center justify-between mb-2">
                                <div class="text-xs font-semibold text-lf-muted">{$t('common.description')}</div>
                                <Button
                                    label={$t('transactions.promote.concat')}
                                    icon={ArrowLeftRight}
                                    variant="secondary"
                                    size="xs"
                                    onclick={() => {
                                        interacted = true;
                                        resDescription = mergeStrings(txA?.description ?? '', txB?.description ?? '');
                                    }}
                                />
                            </div>
                            <!-- 2 readonly boxes side by side — clickable to select -->
                            <div class="grid grid-cols-2 gap-2 mb-2">
                                <!-- The side's colour is the box around the button (A blue, B pink): no button variant draws a side. -->
                                <div class="rounded-lg border bg-lf-info-soft border-lf-info-line">
                                    <Button
                                        label={$t('transactions.promote.useSideDescription', {values: {label: txA.label}})}
                                        variant="ghost-strong"
                                        size="sm"
                                        spread
                                        wrap
                                        class="w-full min-h-10"
                                        onclick={() => {
                                            interacted = true;
                                            resDescription = txA?.description ?? '';
                                        }}
                                        data-testid="promote-merge-desc-left"
                                    >
                                        <span class="text-[10px] text-lf-muted block mb-0.5">{$t('transactions.promote.transactionLabel', {values: {label: txA.label}})}</span>
                                        <span class="block break-words whitespace-pre-wrap font-normal">{txA.description || '—'}</span>
                                    </Button>
                                </div>
                                <div class="rounded-lg border bg-pink-50 dark:bg-pink-900/20 border-pink-200 dark:border-pink-800">
                                    <Button
                                        label={$t('transactions.promote.useSideDescription', {values: {label: txB.label}})}
                                        variant="ghost-strong"
                                        size="sm"
                                        spread
                                        wrap
                                        class="w-full min-h-10"
                                        onclick={() => {
                                            interacted = true;
                                            resDescription = txB?.description ?? '';
                                        }}
                                        data-testid="promote-merge-desc-right"
                                    >
                                        <span class="text-[10px] text-lf-muted block mb-0.5">{$t('transactions.promote.transactionLabel', {values: {label: txB.label}})}</span>
                                        <span class="block break-words whitespace-pre-wrap font-normal">{txB.description || '—'}</span>
                                    </Button>
                                </div>
                            </div>
                            <textarea
                                rows={2}
                                class="w-full text-xs px-2 py-1.5 rounded border border-lf-input hover:border-lf-input-hover aria-invalid:border-lf-danger bg-lf-field text-lf-primary resize-none overflow-y-auto"
                                style="field-sizing: content; max-height: 8rem; white-space: pre-wrap"
                                bind:value={resDescription}
                                aria-invalid={descriptionTooLong}
                                aria-describedby="promote-merge-desc-counter"
                                data-testid="promote-merge-desc-input"
                            ></textarea>
                            <div class="mt-1 flex items-start justify-between gap-2">
                                {#if descriptionTooLong}
                                    <p class="text-xs text-lf-danger" data-testid="promote-merge-desc-too-long" data-max={TX_DESCRIPTION_MAX_LENGTH}>
                                        {$t('transactions.promote.descriptionTooLong', {values: {max: formatFixed(TX_DESCRIPTION_MAX_LENGTH, 0)}})}
                                    </p>
                                {/if}
                                <p id="promote-merge-desc-counter" class="ml-auto text-xs tabular-nums {descriptionTooLong ? 'text-lf-danger' : 'text-lf-muted'}" data-testid="promote-merge-desc-counter" data-state={descriptionTooLong ? 'over' : 'ok'}>
                                    {formatFixed(descriptionLength, 0)} / {formatFixed(TX_DESCRIPTION_MAX_LENGTH, 0)}
                                </p>
                            </div>
                        </div>
                    {/if}

                    <!-- Tags (DD-BF5: use TagInput component) -->
                    {#if diffTags}
                        <div class="border border-lf-subtle rounded-lg p-3" data-testid="promote-merge-field-tags">
                            <div class="flex items-center justify-between mb-2">
                                <div class="text-xs font-semibold text-lf-muted">{$t('transactions.promote.fieldTags')}</div>
                                <Button
                                    label={$t('transactions.promote.union')}
                                    icon={ArrowLeftRight}
                                    variant="secondary"
                                    size="xs"
                                    onclick={() => {
                                        interacted = true;
                                        resTags = mergeTagSets(txA?.tags ?? [], txB?.tags ?? []);
                                    }}
                                />
                            </div>
                            <!-- 2 readonly tag boxes — clickable to select -->
                            <div class="grid grid-cols-2 gap-2 mb-2">
                                <div class="rounded-lg border bg-lf-info-soft border-lf-info-line">
                                    <Button
                                        label={$t('transactions.promote.useSideTags', {values: {label: txA.label}})}
                                        variant="ghost-strong"
                                        size="sm"
                                        spread
                                        wrap
                                        class="w-full min-h-10"
                                        onclick={() => {
                                            interacted = true;
                                            resTags = [...(txA?.tags ?? [])];
                                        }}
                                        data-testid="promote-merge-tags-left"
                                    >
                                        <span class="text-[10px] text-lf-muted block mb-0.5">{$t('transactions.promote.transactionLabel', {values: {label: txA.label}})}</span>
                                        {#if (txA.tags ?? []).length > 0}
                                            <span class="flex flex-wrap gap-1 font-normal"
                                                >{#each txA.tags as tag}<span class="merge-tag-badge inline-block px-1.5 py-0.5 text-[10px] rounded" style={getStringBadgeStyle(tag)}>{tag}</span>{/each}</span
                                            >
                                        {:else}
                                            —
                                        {/if}
                                    </Button>
                                </div>
                                <div class="rounded-lg border bg-pink-50 dark:bg-pink-900/20 border-pink-200 dark:border-pink-800">
                                    <Button
                                        label={$t('transactions.promote.useSideTags', {values: {label: txB.label}})}
                                        variant="ghost-strong"
                                        size="sm"
                                        spread
                                        wrap
                                        class="w-full min-h-10"
                                        onclick={() => {
                                            interacted = true;
                                            resTags = [...(txB?.tags ?? [])];
                                        }}
                                        data-testid="promote-merge-tags-right"
                                    >
                                        <span class="text-[10px] text-lf-muted block mb-0.5">{$t('transactions.promote.transactionLabel', {values: {label: txB.label}})}</span>
                                        {#if (txB.tags ?? []).length > 0}
                                            <span class="flex flex-wrap gap-1 font-normal"
                                                >{#each txB.tags as tag}<span class="merge-tag-badge inline-block px-1.5 py-0.5 text-[10px] rounded" style={getStringBadgeStyle(tag)}>{tag}</span>{/each}</span
                                            >
                                        {:else}
                                            —
                                        {/if}
                                    </Button>
                                </div>
                            </div>
                            <TagInput value={resTags} availableTags={allTagSuggestions} onchange={(v) => (resTags = v)} />
                        </div>
                    {/if}
                </div>

                <!-- Global actions — below fields, above footer -->
                <div class="flex justify-between gap-2">
                    <Button label={$t('transactions.promote.allLeft')} variant="secondary" size="sm" onclick={allLeft} data-testid="promote-merge-all-left">
                        {$t('transactions.promote.allLeft')} <span aria-hidden="true">▶</span>
                    </Button>
                    <Button label={$t('transactions.promote.concat')} icon={ArrowLeftRight} display="icon" variant="secondary" size="sm" onclick={allMerge} data-testid="promote-merge-all-merge" />
                    <Button label={$t('transactions.promote.allRight')} variant="secondary" size="sm" onclick={allRight} data-testid="promote-merge-all-right">
                        <span aria-hidden="true">◀</span>
                        {$t('transactions.promote.allRight')}
                    </Button>
                </div>
            {:else}
                <p class="text-sm text-lf-muted">{$t('transactions.promote.mergeConfirm')}</p>
            {/if}
        </div>

        <!-- Sticky Footer -->
        <div class="p-5 pt-3 border-t border-lf-subtle shrink-0">
            <div class="flex justify-between gap-2">
                <Button label={$t('common.cancel')} variant="secondary" onclick={handleCancel} data-testid="promote-merge-cancel" />
                <Button
                    label={$t('transactions.promote.mergeConfirm')}
                    icon={Link2}
                    variant="primary"
                    disabled={descriptionTooLong}
                    reason={descriptionTooLong ? $t('transactions.promote.descriptionTooLong', {values: {max: formatFixed(TX_DESCRIPTION_MAX_LENGTH, 0)}}) : undefined}
                    reasonCode="description-too-long"
                    onclick={handleConfirm}
                    data-testid="promote-merge-confirm"
                />
            </div>
        </div>
    </div>
</ModalBase>

<!-- Dirty guard discard confirm -->
<ConfirmModal
    open={showDiscardConfirm}
    title={$t('common.discardChanges')}
    message={$t('common.discardChangesMessage')}
    confirmText={$t('common.discard') || 'Discard'}
    warning={true}
    onConfirm={() => {
        showDiscardConfirm = false;
        onCancel();
    }}
    onCancel={() => {
        showDiscardConfirm = false;
    }}
/>

<style>
    .merge-tag-badge {
        background: var(--badge-bg, var(--lf-surface-neutral));
        color: var(--badge-text, var(--lf-text-secondary));
    }
    :global(html.dark) .merge-tag-badge {
        background: var(--badge-dark-bg, var(--lf-surface-neutral));
        color: var(--badge-dark-text, var(--lf-text-secondary));
    }
</style>
