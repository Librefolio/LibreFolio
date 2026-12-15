<!--
  TxChargesActionModal.svelte — the rich confirmation of the linked charges (project 66, lot F6), sibling of
  TransactionActionModal (split and promote, which keep their hand-drawn tables).
  - mode='link' (Z): one parent and N charges chosen in the table's selection → «Link».
  - mode='unlink' (66 TL-9): the linked charges chosen in the table's selection → «Unlink». DLG-6: «Before» draws one tree
    per parent, with all its charges (`siblings`, read by the flow), «selected» on the ones being unlinked; a failed read
    leaves only the chosen charges, in a flat list, each «selected».
  - mode='deleteParent' (V1): one or more parents whose charges are not all deleted → «Cancel · Keep the charges ·
    Delete all (N)»; the choice goes to the Bulk. The Bulk opens it too (66 F7-c2), with new charges (id 0) among them.
  Every mode draws «The group» (lane 66, DLG-1, DLG-6): `TxGroupTree` lists from `txGroupRows`, 28rem wide with the ✕,
  the same shape at every width. deleteParent: one tree per parent («this row» on a single parent, «selected» on each of
  several; «already saved» on saved rows when `markSaved`, the Bulk). Link: the rows apart before, the group they make
  after (with the charges the parent already has, `linked`), inside the green box.
  Every row is named by one reference (`txRowRef`, 66 F7-d): `#123` for a saved one; for a new one the caller's
  (`parentRefs`/`chargeRefs`: the Bulk passes its row labels), or «new».
-->
<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import {Link2, Trash2, Unlink} from 'lucide-svelte';
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import CloseButton from '$lib/components/ui/button/CloseButton.svelte';
    import type {TXReadItem} from './types';
    import {txRowRef} from './chargeLinkRules';
    import {transactionTypeName} from './transactionTypeName';
    import TxGroupTree from './links/TxGroupTree.svelte';
    import {deleteBadges, groupTrees, linkTrees, unlinkTrees} from './links/txGroupRows';
    import {buttonsFit, type ButtonsLayout} from '$lib/actions/buttonsFit';

    interface Props {
        open: boolean;
        mode: 'link' | 'unlink' | 'deleteParent';
        parents: TXReadItem[];
        charges: TXReadItem[];
        loading?: boolean;
        /** Link and unlink mode: the user confirms. */
        onConfirm?: () => void;
        /** Delete mode: keep the charges (unlinked) or delete them too. */
        onChoose?: (choice: 'keep' | 'all') => void;
        /**
         * Delete mode: the rows that stay unlinked with «Keep the charges» and the rows «Delete all» deletes, as the
         * caller's intent counts them (`deleteIntent`). A mixed selection differs from parents + charges: a selected
         * charge is deleted anyway, an unrelated selected row is deleted too. Absent: parents + all their charges.
         */
        counts?: {keep: number; all: number};
        onCancel: () => void;
        /** Stacking level: above the Bulk when the Bulk opens it (66 F7-c2). */
        zIndex?: number;
        /** How the caller names each parent and charge, in the same order (66 F7-d: the Bulk names a new row by its
         *  label). Absent or empty at an index: `#id`, or «new» for a row not saved yet. */
        parentRefs?: (string | null)[];
        chargeRefs?: (string | null)[];
        /** Link mode: the charges the parent already has, drawn in «After» before the ones being linked (DLG-1). Absent:
         *  none (or they could not be read). Named like the others (`linkedRefs`). */
        linked?: TXReadItem[];
        linkedRefs?: (string | null)[];
        /** Delete mode: «already saved» on every saved row — the Bulk, where new and saved rows mix. */
        markSaved?: boolean;
        /** Unlink mode: every charge of `parents`, the chosen ones included, read by the flow (DLG-6). Absent: none. */
        siblings?: TXReadItem[];
    }

    let {open, mode, parents, charges, loading = false, onConfirm, onChoose, counts, onCancel, zIndex = 50, parentRefs, chargeRefs, linked = [], linkedRefs, markSaved = false, siblings = []}: Props = $props();

    /** The one reference of a row (`txRowRef`): the caller's label for a new row, `#id` for a saved one. */
    const refOf = (tx: TXReadItem, given: string | null | undefined): string => (tx.id > 0 ? txRowRef(tx.id, null, $t) : given || txRowRef(null, null, $t));

    /** «The group» (DLG-1): every parent and charge with its reference. */
    let parentSources = $derived(parents.map((p, pi) => ({tx: p, ref: refOf(p, parentRefs?.[pi])})));
    let chargeSources = $derived(charges.map((c, ci) => ({tx: c, ref: refOf(c, chargeRefs?.[ci])})));
    let deleteTrees = $derived(mode === 'deleteParent' ? deleteBadges(groupTrees(parentSources, chargeSources), {markSaved}) : []);
    let linkGroup = $derived(
        mode === 'link' && parentSources[0]
            ? linkTrees(
                  parentSources[0],
                  linked.map((c, li) => ({tx: c, ref: refOf(c, linkedRefs?.[li])})),
                  chargeSources,
              )
            : null,
    );
    /** Unlink (DLG-6): one tree per parent with all its charges, the chosen ones «selected»; no parent, a flat list. */
    let unlinkGroup = $derived(
        mode === 'unlink'
            ? unlinkTrees(
                  parentSources,
                  siblings.map((c) => ({tx: c, ref: refOf(c, null)})),
                  chargeSources,
              )
            : [],
    );

    const typeLabel = (type: string): string => transactionTypeName($t, type);

    let total = $derived(parents.length + charges.length);
    let chargeCount = $derived(charges.length);
    let keepCount = $derived(counts?.keep ?? chargeCount);
    let allCount = $derived(counts?.all ?? total);
    let firstParent = $derived(parents[0] ?? null);
    let firstParentRef = $derived(firstParent ? refOf(firstParent, parentRefs?.[0]) : '');
    /** DLG-2: the three buttons of «Delete … ?» on one row when they fit, in a column when they do not (`buttonsFit`).
     *  Their order is already the column's (Cancel, Keep, Delete all), so only the look changes. */
    let deleteLayout = $state<ButtonsLayout>('row');

    let title = $derived.by(() => {
        if (mode === 'link') return $t('transactions.chargesLink.title') || 'Link the charges';
        if (mode === 'unlink') return $t('transactions.bulk.unlinkSelected') || 'Unlink the charges';
        if (parents.length > 1) return $t('transactions.chargesDelete.titleMany', {values: {n: parents.length}}) || `Delete ${parents.length} transactions with charges?`;
        return firstParent ? $t('transactions.chargesDelete.title', {values: {type: typeLabel(firstParent.type), ref: firstParentRef}}) || `Delete ${typeLabel(firstParent.type)} ${firstParentRef}?` : '';
    });
</script>

<ModalBase {open} maxWidth="md" onRequestClose={onCancel} testId="tx-charges-modal" {zIndex}>
    <div class="flex flex-col max-h-[80vh]" data-testid="tx-charges-modal-content" data-mode={mode}>
        <div class="p-6 pb-3 border-b border-lf-subtle shrink-0">
            <div class="flex items-center gap-2 text-lg font-semibold text-lf-primary">
                {#if mode === 'link'}
                    <Link2 size={20} class="text-lf-success" />
                {:else if mode === 'unlink'}
                    <Unlink size={20} class="text-lf-warning" />
                {:else}
                    <Trash2 size={20} class="text-lf-danger" />
                {/if}
                <span class="flex-1 min-w-0">{title}</span>
                <CloseButton onclick={onCancel} data-testid="tx-charges-modal-close" />
            </div>
        </div>

        <div class="p-6 py-4 space-y-4 overflow-y-auto flex-1 min-h-0">
            {#if mode === 'link' && firstParent}
                <p class="text-sm text-lf-secondary">
                    {$t('transactions.chargesLink.subtitle', {values: {n: total, type: typeLabel(firstParent.type)}}) || `${total} separate rows → 1 ${typeLabel(firstParent.type)} with its charges`}
                </p>
            {:else if mode === 'deleteParent' && firstParent}
                <p class="text-sm text-lf-secondary">
                    {$t('transactions.chargesDelete.lead', {values: {n: chargeCount}}) || `${chargeCount} linked charges`}
                </p>
            {/if}

            {#if mode === 'deleteParent'}
                <div class="text-xs font-semibold text-lf-muted uppercase tracking-wide">{$t('transactions.links.group') || 'The group'}</div>
                <div class="space-y-3">
                    {#each deleteTrees as tree, ti (ti)}
                        <TxGroupTree rows={tree.rows} />
                    {/each}
                </div>
            {:else if mode === 'link' && linkGroup}
                <div class="text-xs font-semibold text-lf-muted uppercase tracking-wide">{$t('common.before') || 'Before'}</div>
                <TxGroupTree rows={linkGroup.before.rows} part="before" flat />
            {:else if mode === 'unlink'}
                <div class="text-xs font-semibold text-lf-muted uppercase tracking-wide">{$t('common.before') || 'Before'}</div>
                <div class="space-y-3">
                    {#each unlinkGroup as tree, ti (ti)}
                        <TxGroupTree rows={tree.rows} part="before" flat={tree.rows[0]?.role !== 'parent'} />
                    {/each}
                </div>
            {/if}

            {#if mode === 'link' && linkGroup}
                <div class="text-xs font-semibold text-lf-muted uppercase tracking-wide">{$t('common.after') || 'After'}</div>
                <div class="rounded-lg border border-lf-success-line bg-lf-success-soft p-3 text-lf-success-on-soft" data-testid="tx-charges-modal-target">
                    <TxGroupTree rows={linkGroup.after.rows} part="after" boxed />
                </div>
                <p class="text-xs text-lf-muted flex items-start gap-1.5">
                    <span>⚠️</span>
                    <span>{$t('transactions.chargesLink.note') || 'The charges stay transactions of their own: only the link changes.'}</span>
                </p>
            {:else if mode === 'unlink'}
                <div class="rounded-lg border border-lf-warning-line bg-lf-warning-soft p-3 text-sm text-lf-warning-on-soft" data-testid="tx-charges-modal-target">
                    {$t('transactions.chargesUnlink.target', {values: {n: chargeCount}}) || `${chargeCount} charges no longer linked: each stays a transaction of its own`}
                </div>
                <p class="text-xs text-lf-muted flex items-start gap-1.5">
                    <span>⚠️</span>
                    <span>{$t('transactions.chargesLink.note') || 'The charges stay transactions of their own: only the link changes.'}</span>
                </p>
            {:else if mode === 'deleteParent'}
                <div class="text-xs font-semibold text-lf-muted uppercase tracking-wide">{$t('common.after') || 'After'}</div>
                <ul class="space-y-1 text-sm text-lf-secondary">
                    <li data-testid="tx-charges-modal-keep-after">
                        <span class="font-medium text-lf-primary">{$t('transactions.chargesDelete.keep') || 'Keep the charges'}</span>: {$t('transactions.chargesDelete.keepAfter', {values: {n: keepCount}}) || 'the charges stay, as rows of their own no longer linked'}
                    </li>
                    <li data-testid="tx-charges-modal-all-after"><span class="font-medium text-lf-primary">{$t('transactions.chargesDelete.allShort') || 'Delete all'}</span>: {$t('transactions.chargesDelete.allAfter', {values: {n: allCount}}) || `none of the ${allCount} rows stays`}</li>
                </ul>
            {/if}
        </div>

        <div class="p-6 pt-3 border-t border-lf-subtle shrink-0">
            {#if mode !== 'deleteParent'}
                <div class="flex flex-wrap justify-end gap-3">
                    <Button label={$t('common.cancel')} onclick={onCancel} data-testid="tx-charges-modal-cancel" />
                    <Button
                        label={mode === 'unlink' ? $t('transactions.form.charges.unlink') || 'Unlink' : $t('transactions.chargesLink.confirm') || 'Link'}
                        icon={mode === 'unlink' ? Unlink : Link2}
                        variant={mode === 'unlink' ? 'warning' : 'primary'}
                        busy={loading}
                        busyLabel={$t('common.saving') || 'Saving...'}
                        onclick={() => onConfirm?.()}
                        data-testid="tx-charges-modal-confirm"
                    />
                </div>
            {:else}
                {@const keepLabel = $t('transactions.chargesDelete.keep') || 'Keep the charges'}
                {@const allLabel = $t('transactions.chargesDelete.all', {values: {n: allCount}}) || `Delete all (${allCount})`}
                {@const wide = deleteLayout === 'column' ? 'w-full' : ''}
                <!-- The gap is the same in both layouts: the measure reads it, and a different one could flip the layout back. -->
                <div
                    class="flex gap-3 {deleteLayout === 'column' ? 'flex-col' : 'flex-row flex-nowrap justify-end'}"
                    data-testid="tx-charges-modal-footer"
                    data-layout={deleteLayout}
                    use:buttonsFit={{onchange: (next) => (deleteLayout = next), key: [$t('common.cancel'), keepLabel, allLabel].join('|')}}
                >
                    <Button label={$t('common.cancel')} class={wide} onclick={onCancel} data-testid="tx-charges-modal-cancel" />
                    <Button label={keepLabel} class={wide} disabled={loading} onclick={() => onChoose?.('keep')} data-testid="tx-charges-modal-keep" />
                    <Button label={allLabel} variant="danger-solid" class={wide} disabled={loading} onclick={() => onChoose?.('all')} data-testid="tx-charges-modal-all" />
                </div>
            {/if}
        </div>
    </div>
</ModalBase>
