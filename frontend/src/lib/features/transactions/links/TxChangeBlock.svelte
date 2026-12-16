<!--
  TxChangeBlock.svelte — «The change» of the linked-charges windows (lane 66, DLG-4; DLG-5 reuses it). The label, with
  the row's name as a badge beside it when the row has one (`rowRef`; a row of «Add row» has none), then a box:
    - a type change: the logo and name of the type before, «→», the logo and name of the new one, on one line (it wraps
      as a whole after the arrow, never inside a name);
    - a field change: the row's type, then the field's label with the value before and, under it, «→» and the new one
      (always one under the other, at every width); an absent value reads «none».
  Selectors: `tx-link-change-label`, `tx-link-change-ref`, `tx-link-change` (`data-kind`, `data-field`, `data-from`,
  `data-to`; no `data-from` / `data-to` for an absent value), `tx-link-change-type` / `-type-icon`, `tx-link-change-field`,
  `tx-link-change-from` (`data-none` for an absent value), `tx-link-change-to`.
-->
<script lang="ts" module>
    /** What changed on the row: its type, or one field (the values are display names, `null` when absent). */
    export type TxChange = {kind: 'type'; from: string; to: string} | {kind: 'field'; type: string; field: string; from: string | null; to: string | null};
</script>

<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import {getTransactionTypeIconUrl} from '../transactionTypeStore';
    import {transactionTypeName} from '../transactionTypeName';

    interface Props {
        change: TxChange;
        /** The row's name (`#1040`, «row 2»); absent for a row that has none. */
        rowRef?: string;
    }

    let {change, rowRef}: Props = $props();

    const typeLabel = (type: string): string => transactionTypeName($t, type);
    const none = $derived($t('transactions.links.none') || 'none');
</script>

{#snippet typeName(type: string)}
    <span class="inline-flex items-center gap-1.5 whitespace-nowrap">
        <img src={getTransactionTypeIconUrl(type)} alt="" class="w-5 h-5 object-contain shrink-0" data-testid="tx-link-change-type-icon" />
        <span class="font-medium" data-testid="tx-link-change-type">{typeLabel(type)}</span>
    </span>
{/snippet}

<div class="flex flex-col gap-1.5">
    <div class="text-xs font-semibold text-lf-muted uppercase tracking-wide" data-testid="tx-link-change-label">
        {$t('transactions.links.change') || 'The change'}
        {#if rowRef}
            <span class="ml-1.5 inline-flex items-center rounded-full px-2 text-xs font-medium leading-5 whitespace-nowrap normal-case tracking-normal align-middle bg-lf-neutral text-lf-secondary" data-testid="tx-link-change-ref">{rowRef}</span>
        {/if}
    </div>
    <div
        class="flex flex-col gap-1.5 rounded-lg border border-lf-subtle bg-lf-panel px-2.5 py-2 text-sm text-lf-primary"
        data-testid="tx-link-change"
        data-kind={change.kind}
        data-field={change.kind === 'field' ? change.field : undefined}
        data-from={change.from ?? undefined}
        data-to={change.to ?? undefined}
    >
        {#if change.kind === 'type'}
            <div class="flex flex-wrap items-center gap-x-2 gap-y-1.5">
                {@render typeName(change.from)}
                <span class="inline-flex items-center gap-2 whitespace-nowrap"><span class="text-lf-secondary" aria-hidden="true">→</span>{@render typeName(change.to)}</span>
            </div>
        {:else}
            <div class="flex flex-wrap items-center gap-x-2 gap-y-1.5">{@render typeName(change.type)}</div>
            <div class="grid grid-cols-[auto_1fr] items-center gap-x-2 gap-y-1">
                <span class="text-xs text-lf-secondary" data-testid="tx-link-change-field">{$t(`transactions.fields.${change.field}`) || change.field}</span>
                <span class="min-w-0 break-words {change.from === null ? 'text-lf-muted' : ''}" data-testid="tx-link-change-from" data-none={change.from === null ? 'true' : undefined}>{change.from ?? none}</span>
                <span class="text-right text-lf-secondary" aria-hidden="true">→</span>
                <span class="min-w-0 break-words {change.to === null ? 'text-lf-muted' : ''}" data-testid="tx-link-change-to" data-none={change.to === null ? 'true' : undefined}>{change.to ?? none}</span>
            </div>
        {/if}
    </div>
</div>
