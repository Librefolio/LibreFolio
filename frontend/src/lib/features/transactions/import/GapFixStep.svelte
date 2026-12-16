<!--
  GapFixStep.svelte — "Align with the bank", the import wizard's step after the review for report sets.

  Per broker and plugin (one gap-fix request): a summary card for each truth point, in date order —
  a checkpoint with the cash LibreFolio lacks and the positions that differ, a verification with
  whether it holds. A card is the group's active point: it opens that point's full comparison (what
  LibreFolio will have next to what the bank states, and where the difference comes from), and a
  checkpoint also narrows the table to its own corrections; a second click clears it. Below, one
  table of the group's corrections, selected by default (D-S14), with the review's commands. The
  verifications are only compared, never corrected. A controlled component: the wizard owns the
  selection, and the step only asks to flip a key, or to set several at once.

  Plain Svelte text, no {@html}. Money goes through CurrencyAmount (privacy), from the decimal text the backend sends,
  never through a double (DF-8h-0): every digit in a point's card and details, compact in the corrections' table. A position's quantity
  sits next to the bank's figures and is masked (D5′); a correction's quantity is a transaction's,
  and stays visible.

  Design: LibreFolio_developer_journal/librefolio/Release_2/phases/Phase_1.1-1.2/26_brimDanskeBank/design-phase00BrimReportSets.md, §4.6;
  layout U4-B of the developer's review (plan, F2.0).
-->
<script lang="ts">
    import {translateOr} from '$lib/utils/core/translateOr';
    import {transactionTypeName} from '$lib/features/transactions/transactionTypeName';
    import {_ as t} from '$lib/i18n';
    import {AlertTriangle, CheckCircle, CheckSquare, Info, ListChecks, Square, XCircle} from 'lucide-svelte';
    import {formatCompactQuantityHtml} from '$lib/utils/core/quantityHtml';
    import CurrencyAmount from '$lib/components/ui/display/CurrencyAmount.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import DataTable from '$lib/components/table/DataTable.svelte';
    import type {ColumnDef} from '$lib/components/table/types';
    import GapFixToggle from '$lib/features/transactions/import/GapFixToggle.svelte';
    import {maskableQuantity} from '$lib/utils/privacy/maskable';
    import {escapeHtml} from '$lib/utils/core/escapeHtml';
    import {alignedMinFraction, compactDecimalParts, formatExactDecimal} from '$lib/utils/core/formatFixed';
    import {formatIsoDay} from '$lib/features/transactions/import/importReportSets';
    import {getTransactionTypeIconUrl} from '$lib/features/transactions/transactionTypeStore';
    import {gapFixProposalCount, gapFixSelectedCount, type GapFixAmount, type GapFixCashRow, type GapFixCheckpoint, type GapFixGroup, type GapFixNote, type GapFixProposal, type GapFixVerification, type GapFixView} from '$lib/features/transactions/import/gapFixModel';

    interface Props {
        view: GapFixView;
        selected: ReadonlySet<string>;
        onToggle: (key: string) => void;
        /** Keep or drop several corrections at once: select all, select visible, deselect all. */
        onSetSelected: (keys: string[], selected: boolean) => void;
        assetName: (assetId: number) => string;
        brokerName: (brokerId: number) => string;
    }

    let {view, selected, onToggle, onSetSelected, assetName, brokerName}: Props = $props();

    let proposalCount = $derived(gapFixProposalCount(view));
    let selectedCount = $derived(gapFixSelectedCount(view, selected));

    const P = 'importWizard.reportSet.gapFix.';

    /** A truth point of a group, as its summary card shows it. */
    type Point = {kind: 'checkpoint'; key: string; asOf: string; checkpoint: GapFixCheckpoint} | {kind: 'verification'; key: string; asOf: string; verification: GapFixVerification};

    /** One correction, as its table row shows it. */
    interface ProposalRow {
        key: string;
        pointKey: string;
        pointKind: string;
        type: string;
        date: string;
        assetId: number | null;
        quantity: string | null;
        cash: {code: string; amount: string} | null;
        needsCost: boolean;
        selected: boolean;
    }

    /** The active point of each group, by group key. */
    let activeByGroup = $state<Record<string, string | null>>({});
    let tables = $state<Record<string, DataTable<ProposalRow> | undefined>>({});

    /**
     * A quantity with every decimal it has (DF-8g): the figure is a REAL of 15 significant digits, no longer a column of ten
     * decimals, so a cut at the tenth would hide the end of a small quantity. 30 is above any a 15-digit value can need.
     */
    function quantity(value: string): string {
        return formatExactDecimal(value, {minFrac: 0, maxFrac: 30});
    }

    /**
     * A correction's quantity as a table cell: compact (DF-8e), signed, the whole value in `data-copy-text` when digits are dropped.
     * The point's own rows above keep every digit: that is the detail, this is the list.
     */
    function signedQuantityHtml(value: string, alignTo?: number): string {
        if (compactDecimalParts(value, {minFraction: 0}) === null) return escapeHtml(signedQuantity(value));
        // DF-8h-4b: lined up with its column on the page, a quantity of 1 or more pads to the column's decimals.
        return formatCompactQuantityHtml(value, {showSign: true, minFraction: alignTo === undefined ? 0 : alignedMinFraction(value, alignTo)});
    }

    function signedQuantity(value: string): string {
        const formatted = quantity(value);
        return Number(value) > 0 ? `+${formatted}` : formatted;
    }

    function nonZero(list: GapFixAmount[]): GapFixAmount[] {
        return list.filter((item) => Number(item.amount) !== 0);
    }

    function differences(rows: GapFixCashRow[]): GapFixCashRow[] {
        return rows.filter((row) => Number(row.difference) !== 0);
    }

    function noteText(note: GapFixNote): string {
        const key = `${P}note.${note.code}`;
        return translateOr($t, key, note.message);
    }

    function typeLabel(type: string): string {
        return transactionTypeName($t, type);
    }

    function pointLabel(kind: string): string {
        if (kind === 'opening') return $t(`${P}pointOpening`);
        if (kind === 'gap') return $t(`${P}pointGap`);
        return kind;
    }

    function checkpointTitle(checkpoint: GapFixCheckpoint): string {
        return $t(checkpoint.kind === 'opening' ? `${P}checkpointOpening` : `${P}checkpointGap`, {values: {date: formatIsoDay(checkpoint.asOf)}});
    }

    function proposalFacts(proposal: GapFixProposal) {
        const tx = proposal.tx;
        const cash = typeof tx.cash === 'object' && tx.cash !== null && !Array.isArray(tx.cash) ? (tx.cash as {code?: unknown; amount?: unknown}) : null;
        return {
            type: String(tx.type ?? ''),
            date: String(tx.date ?? '').slice(0, 10),
            assetId: typeof tx.asset_id === 'number' ? tx.asset_id : null,
            quantity: tx.quantity !== null && tx.quantity !== undefined && Number(tx.quantity) !== 0 ? String(tx.quantity) : null,
            cash: cash && typeof cash.code === 'string' && cash.amount !== null && cash.amount !== undefined ? {code: cash.code, amount: String(cash.amount)} : null,
        };
    }

    /** The truth points of a group in date order; on a shared date the checkpoint comes first. */
    function pointsOf(group: GapFixGroup): Point[] {
        const points: Point[] = [
            ...group.checkpoints.map((checkpoint): Point => ({kind: 'checkpoint', key: checkpoint.key, asOf: checkpoint.asOf, checkpoint})),
            ...group.verifications.map((verification): Point => ({kind: 'verification', key: verification.key, asOf: verification.asOf, verification})),
        ];
        return points.sort((a, b) => {
            if (a.asOf !== b.asOf) return a.asOf < b.asOf ? -1 : 1;
            if (a.kind === b.kind) return 0;
            return a.kind === 'checkpoint' ? -1 : 1;
        });
    }

    function activePointOf(group: GapFixGroup): Point | null {
        const key = activeByGroup[group.key] ?? null;
        return key === null ? null : (pointsOf(group).find((point) => point.key === key) ?? null);
    }

    function toggleActive(group: GapFixGroup, key: string) {
        activeByGroup = {...activeByGroup, [group.key]: activeByGroup[group.key] === key ? null : key};
    }

    /** A summary card's own text colour, only while it is idle: pressed, the card is the checked fill and its text the fill's (85 BTN-4). */
    function ink(active: boolean, colour: string): string {
        return active ? '' : colour;
    }

    function changedPositions(checkpoint: GapFixCheckpoint): number {
        return checkpoint.positions.filter((position) => Number(position.difference) !== 0).length;
    }

    /** The group's corrections; a checkpoint, when active, keeps only its own (a verification corrects nothing). */
    function rowsOf(group: GapFixGroup, active: Point | null): ProposalRow[] {
        const only = active?.kind === 'checkpoint' ? active.key : null;
        return group.checkpoints
            .filter((checkpoint) => only === null || checkpoint.key === only)
            .flatMap((checkpoint) =>
                checkpoint.proposals.map((proposal) => ({
                    ...proposalFacts(proposal),
                    key: proposal.key,
                    pointKey: checkpoint.key,
                    pointKind: checkpoint.kind,
                    needsCost: proposal.needsCost,
                    selected: selected.has(proposal.key),
                })),
            );
    }

    function groupKeys(group: GapFixGroup): string[] {
        return group.checkpoints.flatMap((checkpoint) => checkpoint.proposals.map((proposal) => proposal.key));
    }

    function groupSelectedCount(group: GapFixGroup): number {
        return groupKeys(group).filter((key) => selected.has(key)).length;
    }

    /** The rows of the table's current page, filter and sort included, as the review's command does. */
    function selectVisible(group: GapFixGroup) {
        const keys = tables[group.key]?.getPageRowIds() ?? [];
        if (keys.length > 0) onSetSelected(keys, true);
    }

    let columns = $derived<ColumnDef<ProposalRow>[]>([
        {
            id: 'selected',
            header: '',
            type: 'custom',
            sortable: false,
            filterable: false,
            width: 52,
            minWidth: 52,
            cell: (row) => ({type: 'custom', component: GapFixToggle, props: {pressed: row.selected, label: $t(`${P}toggle`), proposalKey: row.key, type: row.type, date: row.date, point: row.pointKey, onToggle: () => onToggle(row.key)}}),
        },
        {id: 'point', header: () => $t(`${P}column.point`), type: 'text', sortable: true, filterable: false, width: 140, minWidth: 110, getValue: (row) => `${row.date}:${row.pointKind}`, cell: (row) => pointLabel(row.pointKind)},
        {id: 'date', header: () => $t('common.date'), type: 'date', sortable: true, filterable: false, width: 110, minWidth: 100, getValue: (row) => row.date, cell: (row) => ({type: 'date', value: row.date, format: 'date'})},
        {id: 'type', header: () => $t('common.type'), type: 'text', sortable: true, filterable: false, minWidth: 140, getValue: (row) => typeLabel(row.type), cell: (row) => ({type: 'image', src: getTransactionTypeIconUrl(row.type), alt: '', text: typeLabel(row.type), size: 20})},
        {id: 'asset', header: () => $t('common.asset'), type: 'text', sortable: true, filterable: false, minWidth: 140, getValue: (row) => (row.assetId !== null ? assetName(row.assetId) : ''), cell: (row) => (row.assetId !== null ? assetName(row.assetId) : '—')},
        {
            id: 'quantity',
            header: () => $t('common.quantity'),
            type: 'number',
            sortable: false,
            filterable: false,
            width: 110,
            minWidth: 90,
            cell: (row, ctx) => (row.quantity !== null ? {type: 'html', html: signedQuantityHtml(row.quantity, ctx?.fractionDigits)} : '—'),
            alignDecimals: (row) => row.quantity,
        },
        {
            id: 'cash',
            header: () => $t('common.cash'),
            type: 'custom',
            sortable: false,
            filterable: false,
            minWidth: 140,
            cell: (row) => (row.cash !== null ? {type: 'custom', component: CurrencyAmount, props: {text: row.cash.amount, form: 'compact', code: row.cash.code, options: {showSign: true}}} : '—'),
        },
        {
            id: 'tag',
            header: () => $t('common.tags'),
            type: 'text',
            sortable: false,
            filterable: false,
            width: 140,
            minWidth: 110,
            cell: (row) => (row.needsCost ? {type: 'badge', text: $t(`${P}costToEnter`), variant: 'warning'} : {type: 'badge', text: 'gap_fix', variant: 'default'}),
        },
    ]);
</script>

{#snippet amountList(list: GapFixAmount[])}
    {#each list as item, index (index)}
        <span class="whitespace-nowrap font-mono"
            >{#if index > 0}·{/if}
            <CurrencyAmount text={item.amount} form="exact" code={item.currency} /></span
        >
    {/each}
{/snippet}

{#snippet checkpointDetails(checkpoint: GapFixCheckpoint)}
    {@const explanation = checkpoint.explanation}
    {@const openingCash = nonZero(explanation.openingCash)}
    <div data-testid="gapfix-checkpoint" data-as-of={checkpoint.asOf} data-kind={checkpoint.kind}>
        <h4 class="border-b border-lf-subtle px-3 py-2 text-sm font-medium text-lf-primary">{checkpointTitle(checkpoint)}</h4>

        {#if checkpoint.cash.length > 0 || checkpoint.positions.length > 0}
            <div class="overflow-x-auto px-3 py-2">
                <table class="w-full text-sm">
                    <thead>
                        <tr class="text-xs text-lf-muted">
                            <th class="py-1 text-left font-normal"></th>
                            <th class="py-1 text-right font-normal">LibreFolio</th>
                            <th class="py-1 text-right font-normal">{$t(`${P}bank`)}</th>
                            <th class="py-1 text-right font-normal">{$t(`${P}difference`)}</th>
                        </tr>
                    </thead>
                    <tbody>
                        {#each checkpoint.cash as row, index (index)}
                            <tr data-testid="gapfix-cash-row" data-currency={row.currency} data-difference={row.difference}>
                                <td class="py-1 pr-3 text-lf-secondary">{$t(`${P}cashLabel`, {values: {currency: row.currency}})}</td>
                                <td class="py-1 text-right font-mono"><CurrencyAmount text={row.librefolio} form="exact" code={row.currency} /></td>
                                <td class="py-1 text-right font-mono"><CurrencyAmount text={row.bank} form="exact" code={row.currency} /></td>
                                <td class="py-1 text-right font-mono"><CurrencyAmount text={row.difference} form="exact" code={row.currency} options={{showSign: true}} /></td>
                            </tr>
                        {/each}
                        {#each checkpoint.positions as position, index (index)}
                            <tr data-testid="gapfix-position-row" data-asset-id={position.assetId} data-exactness={position.exactness}>
                                <td class="py-1 pr-3 text-lf-secondary">{assetName(position.assetId)}</td>
                                <td class="py-1 text-right font-mono">{maskableQuantity(quantity(position.librefolio))}</td>
                                <td class="py-1 text-right font-mono">
                                    {#if position.exactness === 'at_least'}
                                        {$t(`${P}atLeast`, {values: {quantity: maskableQuantity(quantity(position.bank))}})}
                                    {:else}
                                        {maskableQuantity(quantity(position.bank))}
                                    {/if}
                                </td>
                                <td class="py-1 text-right font-mono">{maskableQuantity(signedQuantity(position.difference))}</td>
                            </tr>
                        {/each}
                    </tbody>
                </table>
            </div>
        {/if}

        {#if explanation.absorbedCount > 0 || openingCash.length > 0 || explanation.unexplainedCash.length > 0 || explanation.notes.length > 0}
            <div class="space-y-1 border-t border-lf-subtle px-3 py-2 text-xs text-lf-secondary" data-testid="gapfix-explanation">
                {#if explanation.absorbedCount > 0}
                    <p>
                        {$t(`${P}absorbed`, {values: {n: explanation.absorbedCount}})}
                        {#if explanation.absorbedMissingCount > 0}
                            {$t(`${P}absorbedMissing`, {values: {n: explanation.absorbedMissingCount}})}
                            {@render amountList(explanation.absorbedMissingCash)}
                        {/if}
                    </p>
                {/if}
                {#if openingCash.length > 0}
                    <p>{$t(`${P}openingCash`)} {@render amountList(openingCash)}</p>
                {/if}
                {#if explanation.unexplainedCash.length > 0}
                    <p>{$t(`${P}unexplained`)} {@render amountList(explanation.unexplainedCash)}</p>
                {/if}
                {#each explanation.notes as note, index (index)}
                    <p class="flex items-start gap-1.5 text-lf-warning" data-testid="gapfix-note" data-code={note.code}><AlertTriangle size={12} class="mt-0.5 shrink-0" /> {noteText(note)}</p>
                {/each}
            </div>
        {/if}
    </div>
{/snippet}

{#snippet verificationDetails(verification: GapFixVerification)}
    <div class="px-3 py-2 text-sm" data-testid="gapfix-verification" data-as-of={verification.asOf} data-ok={String(verification.ok)}>
        <div class="flex flex-wrap items-center justify-between gap-2">
            <span class="text-lf-primary">{$t(`${P}verificationTitle`, {values: {date: formatIsoDay(verification.asOf)}})}</span>
            {#if verification.ok}
                <span class="inline-flex items-center gap-1 text-xs font-semibold text-lf-success"><CheckCircle size={14} /> {$t(`${P}verificationOk`)}</span>
            {:else}
                <span class="inline-flex items-center gap-1 text-xs font-semibold text-lf-danger"><XCircle size={14} /> {$t(`${P}verificationKo`)}</span>
            {/if}
        </div>
        {#if !verification.ok}
            <table class="mt-2 w-full text-sm">
                <tbody>
                    {#each verification.cash as row, index (index)}
                        <tr data-testid="gapfix-verification-cash-row" data-currency={row.currency} data-difference={row.difference}>
                            <td class="py-1 pr-3 text-lf-secondary">{$t(`${P}cashLabel`, {values: {currency: row.currency}})}</td>
                            <td class="py-1 text-right font-mono">LibreFolio <CurrencyAmount text={row.librefolio} form="exact" code={row.currency} /></td>
                            <td class="py-1 text-right font-mono">{$t(`${P}bank`)} <CurrencyAmount text={row.bank} form="exact" code={row.currency} /></td>
                            <td class="py-1 text-right font-mono"><CurrencyAmount text={row.difference} form="exact" code={row.currency} options={{showSign: true}} /></td>
                        </tr>
                    {/each}
                </tbody>
            </table>
            <p class="mt-1 text-xs text-lf-secondary">{$t(`${P}verificationKoHint`)}</p>
        {/if}
    </div>
{/snippet}

<div class="space-y-4" data-testid="import-wizard-gapfix" data-proposal-count={proposalCount} data-selected-count={selectedCount}>
    <p class="text-sm text-lf-secondary">{$t(`${P}intro`)}</p>

    {#each view.groups as group (group.key)}
        {@const points = pointsOf(group)}
        {@const active = activePointOf(group)}
        {@const rows = rowsOf(group, active)}
        <section class="rounded-lg border border-lf-subtle" data-testid="gapfix-group" data-broker-id={group.brokerId} data-plugin-code={group.pluginCode}>
            <header class="border-b border-lf-subtle bg-lf-panel px-4 py-2 text-sm font-semibold text-lf-primary">{brokerName(group.brokerId)}</header>

            {#if group.error !== null}
                <div role="alert" class="m-4 rounded-lg border border-lf-danger-line bg-lf-danger-soft p-3 text-sm text-lf-danger" data-testid="gapfix-error">
                    <p class="flex items-center gap-1.5 font-medium"><AlertTriangle size={14} /> {$t(`${P}error`)}</p>
                    <p class="mt-1 break-words font-mono text-xs">{group.error}</p>
                    <p class="mt-1 text-xs">{$t(`${P}errorContinue`)}</p>
                </div>
            {:else}
                <div class="space-y-3 p-4">
                    {#if points.length > 0}
                        <p class="text-xs text-lf-muted">{$t(`${P}filterHint`)}</p>
                        <div class="flex flex-wrap gap-2">
                            {#each points as point (point.key)}
                                {@const isActive = active?.key === point.key}
                                {#if point.kind === 'checkpoint'}
                                    {@const checkpoint = point.checkpoint}
                                    {@const positions = changedPositions(checkpoint)}
                                    <Button
                                        label={checkpointTitle(checkpoint)}
                                        pressed={isActive}
                                        spread
                                        wrap
                                        class="min-w-44"
                                        onclick={() => toggleActive(group, point.key)}
                                        data-testid="gapfix-summary"
                                        data-key={point.key}
                                        data-kind={checkpoint.kind}
                                        data-as-of={checkpoint.asOf}
                                        data-proposals={checkpoint.proposals.length}
                                        data-positions={positions}
                                        data-notes={checkpoint.explanation.notes.length}
                                    >
                                        <span class="block text-xs font-semibold {ink(isActive, 'text-lf-primary')}">{checkpointTitle(checkpoint)}</span>
                                        {#each differences(checkpoint.cash) as row, index (index)}
                                            <span class="block font-mono text-xs font-normal {ink(isActive, 'text-lf-secondary')}">{$t(`${P}cashLabel`, {values: {currency: row.currency}})} <CurrencyAmount text={row.difference} form="exact" code={row.currency} options={{showSign: true}} /></span>
                                        {/each}
                                        <span class="mt-0.5 flex flex-wrap gap-x-2 text-[11px] font-normal {ink(isActive, 'text-lf-muted')}">
                                            {#if positions > 0}<span>{$t(`${P}positions`, {values: {n: positions}})}</span>{/if}
                                            <span>{$t(`${P}corrections`, {values: {n: checkpoint.proposals.length}})}</span>
                                            {#if checkpoint.explanation.notes.length > 0}<span class={ink(isActive, 'text-lf-warning')}>⚠ {$t(`${P}notesCount`, {values: {n: checkpoint.explanation.notes.length}})}</span>{/if}
                                        </span>
                                    </Button>
                                {:else}
                                    {@const verification = point.verification}
                                    <Button
                                        label={$t(`${P}verificationTitle`, {values: {date: formatIsoDay(verification.asOf)}})}
                                        pressed={isActive}
                                        spread
                                        wrap
                                        class="min-w-44"
                                        onclick={() => toggleActive(group, point.key)}
                                        data-testid="gapfix-summary"
                                        data-key={point.key}
                                        data-kind="verification"
                                        data-as-of={verification.asOf}
                                        data-ok={String(verification.ok)}
                                    >
                                        <span class="block text-xs font-semibold {ink(isActive, 'text-lf-primary')}">{$t(`${P}verificationTitle`, {values: {date: formatIsoDay(verification.asOf)}})}</span>
                                        {#if verification.ok}
                                            <span class="inline-flex items-center gap-1 text-xs font-semibold {ink(isActive, 'text-lf-success')}"><CheckCircle size={12} /> {$t(`${P}verificationOk`)}</span>
                                        {:else}
                                            <span class="inline-flex items-center gap-1 text-xs font-semibold {ink(isActive, 'text-lf-danger')}"><XCircle size={12} /> {$t(`${P}verificationKo`)}</span>
                                            {#each differences(verification.cash) as row, index (index)}
                                                <span class="block font-mono text-xs font-normal {ink(isActive, 'text-lf-secondary')}"><CurrencyAmount text={row.difference} form="exact" code={row.currency} options={{showSign: true}} /></span>
                                            {/each}
                                        {/if}
                                    </Button>
                                {/if}
                            {/each}
                        </div>
                    {/if}

                    {#if active}
                        <div class="rounded-lg border border-lf-focus/40" data-testid="gapfix-point-details" data-key={active.key}>
                            {#if active.kind === 'checkpoint'}
                                {@render checkpointDetails(active.checkpoint)}
                            {:else}
                                {@render verificationDetails(active.verification)}
                            {/if}
                        </div>
                    {/if}

                    {#if groupKeys(group).length > 0}
                        <div class="overflow-hidden rounded-lg border border-lf-subtle" data-testid="gapfix-table">
                            <div class="flex flex-wrap items-center justify-between gap-2 border-b border-lf-subtle bg-lf-panel px-3 py-1.5">
                                <span class="text-xs text-lf-secondary">{$t(`${P}selectedCount`, {values: {n: groupSelectedCount(group)}})}</span>
                                <div class="flex items-center gap-2">
                                    <Button label={$t('common.selectAll')} icon={CheckSquare} display="auto" hideWordBelow="sm" variant="link" size="sm" dense onclick={() => onSetSelected(groupKeys(group), true)} data-testid="gapfix-select-all" />
                                    <span class="text-lf-muted">|</span>
                                    <Button label={$t('importWizard.selectVisible')} icon={ListChecks} display="auto" hideWordBelow="sm" variant="link" size="sm" dense help={$t('importWizard.selectVisibleTip')} onclick={() => selectVisible(group)} data-testid="gapfix-select-visible" />
                                    <span class="text-lf-muted">|</span>
                                    <Button label={$t('common.deselectAll')} icon={Square} display="auto" hideWordBelow="sm" variant="link-muted" size="sm" dense onclick={() => onSetSelected(groupKeys(group), false)} data-testid="gapfix-deselect-all" />
                                </div>
                            </div>
                            <DataTable
                                bind:this={tables[group.key]}
                                data={rows}
                                {columns}
                                getRowId={(row) => row.key}
                                storageKey="import-wizard-gapfix"
                                enableSelection={false}
                                enableActions={false}
                                enablePagination={true}
                                defaultPageSize={10}
                                pageSizeOptions={[10, 25, 50, 0]}
                                enableSorting={true}
                                enableColumnFilters={false}
                                enableColumnResize={true}
                                enableColumnVisibility={false}
                                tableLayout="auto"
                                getRowClass={(row) => (row.selected ? '' : 'opacity-50')}
                                emptyMessage={$t(`${P}noProposals`)}
                            />
                        </div>
                    {/if}
                </div>
            {/if}
        </section>
    {/each}

    <p class="flex items-start gap-1.5 text-xs text-lf-muted" data-testid="gapfix-info-hidden-titles"><Info size={14} class="mt-0.5 shrink-0" /> {$t(`${P}hiddenTitles`)}</p>
</div>
