<!--
  TxFormParentSection — «Linked to»: the transaction a charge belongs to, in the charge's form (project 66, issue #25).

  One line for the parent (its type, its id, its date and its amount) with «Open», which shows it in the same window,
  and «Unlink» where the charges can be edited. The form owns the state; this component draws it. A parent that is a new
  row of the Bulk (`handed`, 66 TL-11) has no id: it is named by its row, and nothing is read. So is a new row of the Bulk
  picked here (`pending` with `_bulkKey`, 66 PARENT-PICK).
-->
<script lang="ts">
    import {transactionTypeName} from '$lib/features/transactions/transactionTypeName';
    import {Eye, Link2Off} from 'lucide-svelte';
    import {_ as t} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {formatExactCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
    import type {TXReadItem} from '../types';
    import type {HandedNewParent} from './txCharges';

    interface Props {
        /** The saved parent's id; `null` when the charge has none (F4: the section offers to link one). */
        parentId: number | null;
        /** The parent as the API returns it, once loaded. */
        parent: TXReadItem | null;
        loadState: 'loading' | 'ready' | 'error';
        /** 66 TL-11: the parent, when it is a new row of the Bulk. */
        handed?: HandedNewParent | null;
        /** 66 TL-11: open that new row in the same window, by its key; `null` hides «Open» on it. */
        onOpenHanded?: ((key: string) => void) | null;
        /** F4: the transaction picked in this form, to be linked when saved. 66 PARENT-PICK: a new row of the Bulk comes
         *  with its key (`_bulkKey`) and its name (`_rowRef`), and no id of its own. */
        pending?: (TXReadItem & {_bulkKey?: string; _rowRef?: string}) | null;
        /** F4: «Link to a transaction…»; `null` hides it. */
        onLink?: (() => void) | null;
        /** F4: drop the picked transaction. */
        onUndo?: (() => void) | null;
        /** The user unlinked the charge in this form (it will be saved by the host). */
        unlinked: boolean;
        /** Open the parent in the same window; `null` hides «Open». */
        onOpen: ((id: number) => void) | null;
        /** Unlink the charge; `null` hides «Unlink». */
        onUnlink: (() => void) | null;
        /** 66 DLG-3: the read of the saved parent's other charges, and how many came; published only (`data-group-*`). */
        groupState?: 'none' | 'loading' | 'ready' | 'error';
        groupCount?: number;
    }

    let {parentId, parent, loadState, unlinked, onOpen, onUnlink, handed = null, onOpenHanded = null, pending = null, onLink = null, onUndo = null, groupState = 'none', groupCount = 0}: Props = $props();

    const state = $derived(pending ? 'pending' : parentId === null && !handed ? 'empty' : unlinked ? 'unlinked' : handed ? 'ready' : loadState);
    const pendingKey = $derived(pending?._bulkKey ?? null);
    const shownId = $derived(pending ? (pendingKey ? null : pending.id) : parentId);
    const shownKey = $derived(pending ? (pendingKey ?? undefined) : handed?.key);
    const shown = $derived(handed ? handed.row : parent);
    const open = $derived(handed ? (onOpenHanded ? () => onOpenHanded(handed.key) : null) : onOpen && parentId !== null ? () => onOpen(parentId) : null);
</script>

<section class="border border-lf-subtle rounded-lg px-4 py-3 text-sm text-lf-primary" data-testid="tx-form-parent" data-parent-id={shownId ?? ''} data-parent-key={shownKey} data-state={state} data-group-state={groupState} data-group-count={groupCount}>
    <h3 class="text-xs font-semibold uppercase tracking-wide text-lf-muted">{$t('transactions.form.parent.title')}</h3>
    {#if pending}
        <div class="mt-2 flex flex-wrap items-center gap-2">
            <span class="grow min-w-0" data-testid="tx-form-parent-summary">
                <span class="font-medium">{transactionTypeName($t, pending.type)}</span>
                <span class="text-lf-muted">{pendingKey ? (pending._rowRef ?? '') : `#${pending.id}`}</span>
                <span class="text-lf-secondary">· {pending.date}</span>
                {#if pending.cash}
                    <span class="text-lf-secondary">· {formatExactCurrencyAmountPlain(pending.cash.amount, pending.cash.code, {sensitivity: 'personal'})}</span>
                {/if}
            </span>
            {#if onUndo}
                <Button label={$t('transactions.form.parent.undo')} size="sm" data-testid="tx-form-parent-link-undo" onclick={() => onUndo?.()} />
            {/if}
        </div>
        <p class="mt-1 text-xs text-lf-secondary">{$t('transactions.form.parent.pending')}</p>
    {:else if parentId === null && !handed}
        {#if onLink}
            <Button label={$t('transactions.form.parent.link')} dashed class="mt-2 w-full" data-testid="tx-form-parent-link" onclick={() => onLink?.()} />
        {/if}
    {:else if unlinked}
        <p class="mt-2 text-xs text-lf-secondary" data-testid="tx-form-parent-unlinked">{$t('transactions.form.parent.unlinked')}</p>
    {:else if !handed && loadState === 'loading'}
        <p class="mt-2 text-xs text-lf-muted">{$t('transactions.form.parent.loading')}</p>
    {:else if (!handed && loadState === 'error') || !shown}
        <p class="mt-2 text-xs text-lf-danger" data-testid="tx-form-parent-error">{$t('transactions.form.parent.loadError')}</p>
    {:else}
        <div class="mt-2 flex flex-wrap items-center gap-2">
            <span class="grow min-w-0" data-testid="tx-form-parent-summary">
                <span class="font-medium">{transactionTypeName($t, shown.type)}</span>
                <span class="text-lf-muted">{handed ? handed.ref : `#${shown.id}`}</span>
                <span class="text-lf-secondary">· {shown.date}</span>
                {#if shown.cash}
                    <span class="text-lf-secondary">· {formatExactCurrencyAmountPlain(shown.cash.amount, shown.cash.code, {sensitivity: 'personal'})}</span>
                {/if}
            </span>
            <span class="inline-flex gap-1.5">
                {#if open}
                    <Button label={$t('transactions.form.charges.open')} icon={Eye} display="icon" size="sm" data-testid="tx-form-parent-open" onclick={() => open()} />
                {/if}
                {#if onUnlink}
                    <Button label={$t('transactions.form.charges.unlink')} icon={Link2Off} display="icon" size="sm" data-testid="tx-form-parent-unlink" onclick={() => onUnlink?.()} />
                {/if}
            </span>
        </div>
    {/if}
</section>
