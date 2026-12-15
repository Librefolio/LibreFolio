<!--
  TxBulkBanners — the banners of the bulk workspace: commit failure, validation issues, todos, merge suggestions.

  Cut from TransactionBulkModal.svelte (FE8a): the modal owns the state and the handlers; this
  section reads them as props, writes the bound ones back, and calls the handlers.
-->
<script lang="ts">
    import {_ as t} from '$lib/i18n';
    import {Link2, RefreshCw} from 'lucide-svelte';
    import InfoBanner from '$lib/components/ui/feedback/InfoBanner.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import BrimEvidenceTable from '$lib/features/transactions/import/BrimEvidenceTable.svelte';
    import {resolveBrimTodoEvidence, resolveBrimTodoMessage} from '$lib/features/transactions/resolveBrimNotice';
    import Tooltip from '$lib/components/ui/feedback/Tooltip.svelte';
    import TransactionResultBanner from './TransactionResultBanner.svelte';
    import PossibleSplitRow from './PossibleSplitRow.svelte';
    import type {PossibleSplitEntry, RewardFillCounts} from './bulkTodos';
    import type {PreFloorEntry} from '$lib/features/transactions/preFloorDate';
    import {getTransactionTypeIconUrl, getTypeRule} from '$lib/features/transactions/transactionTypeStore';
    import {resolveIssueMessage, type ResolverContext} from '$lib/features/transactions/resolveValidationMessage';
    import {sanitizeHtml} from '$lib/utils/core/sanitizeHtml';
    import {formatCurrencyPairHtml} from '$lib/utils/currency/currencyFormat';
    import {computeFxConversionInfo, buildFxTooltipData, buildFxTooltipHtml} from '$lib/features/fx/fxConversionHelper';
    import {promotePairOrder} from './promoteHelpers';
    import {formatFixed} from '$lib/utils/core/formatFixed';
    import type {FxDataPoint} from '$lib/features/fx/fxStoreRegistry';
    import type {ValidationIssue} from '../types';
    import type {PendingOp, SuggestEntry} from './txBulkTypes';
    import type DataTable from '$lib/components/table/DataTable.svelte';
    import type {ImportTodo} from '$lib/features/transactions/txPayloadHelpers';
    import type {BulkIssueRow} from '$lib/features/transactions/bulk/bulkDisplay';

    interface Props {
        commitFailed: boolean;
        formError: string | null;
        fxMarketCache: Map<string, FxDataPoint | null>;
        issues: ValidationIssue[];
        issuesDismissed: boolean;
        lastDraftKey: string;
        lastIssueDraftKey: string;
        ops: PendingOp[];
        promoteAllOpen: boolean;
        promoteBannerSeen: boolean;
        syncFxLoading: boolean;
        tableRef: DataTable<PendingOp> | undefined;
        todoBlockersExpanded: boolean;
        todoWarningsExpanded: boolean;
        allSuggestions: SuggestEntry[];
        balanceIssues: ValidationIssue[];
        bannerSuggestions: SuggestEntry[];
        fieldIssues: ValidationIssue[];
        hasPairedDelete: boolean;
        hasWacFxIssues: boolean;
        mergeAllPairs: SuggestEntry[];
        resolverCtx: ResolverContext;
        showIssuesBanner: boolean;
        todoBlockerEntries: Array<{rowId: string; rowNumber: string; date: string; todo: ImportTodo}>;
        todoWarningEntries: Array<{rowId: string; rowNumber: string; todo: ImportTodo}>;
        todoWarningRowCount: number;
        visibleOps: PendingOp[];
        AUTO_VALIDATE_THRESHOLD: number;
        bulkDisplayText: (key: string, fallback: string, values?: Record<string, string | number>) => string;
        getIssueRows: (issue: ValidationIssue) => BulkIssueRow[];
        getVisualRowLabel: (issue: ValidationIssue) => string;
        handleSyncFx: () => Promise<void>;
        issueRowsLabel: (issue: ValidationIssue) => string;
        jumpToIssue: (issue: ValidationIssue) => void;
        jumpToTodoRow: (rowId: string) => void;
        triggerPromoteFromSuggestion: (sug: SuggestEntry) => void;
        possibleSplitEntries: PossibleSplitEntry[];
        /** Rows dated before 1900 (D-P4): one line each; the save asks once for all of them. */
        preFloorEntries?: PreFloorEntry[];
        onSplitCreate: (entry: PossibleSplitEntry) => void;
        onSplitLink: (tempId: string, eventId: number) => void;
        /** «Fill from price history» (project 79, STK-4b): rows with an open `reward_value` todo, whether a fill runs, its last outcome. */
        rewardFillPending?: number;
        rewardFillRunning?: boolean;
        rewardFillResult?: (RewardFillCounts & {failed: boolean}) | null;
        onRewardFill?: () => void;
    }

    let {
        commitFailed = $bindable(),
        formError = $bindable(),
        fxMarketCache,
        issues,
        issuesDismissed = $bindable(),
        lastDraftKey,
        lastIssueDraftKey,
        ops,
        promoteAllOpen = $bindable(),
        promoteBannerSeen = $bindable(),
        syncFxLoading,
        tableRef,
        todoBlockersExpanded = $bindable(),
        todoWarningsExpanded = $bindable(),
        allSuggestions,
        balanceIssues,
        bannerSuggestions,
        fieldIssues,
        hasPairedDelete,
        hasWacFxIssues,
        mergeAllPairs,
        resolverCtx,
        showIssuesBanner,
        todoBlockerEntries,
        todoWarningEntries,
        todoWarningRowCount,
        visibleOps,
        AUTO_VALIDATE_THRESHOLD,
        bulkDisplayText,
        getIssueRows,
        getVisualRowLabel,
        handleSyncFx,
        issueRowsLabel,
        jumpToIssue,
        jumpToTodoRow,
        triggerPromoteFromSuggestion,
        possibleSplitEntries,
        preFloorEntries = [],
        onSplitCreate,
        onSplitLink,
        rewardFillPending = 0,
        rewardFillRunning = false,
        rewardFillResult = null,
        onRewardFill,
    }: Props = $props();

    /** The plain text of an issue's HTML message: a button's name is text, its rich word stays the HTML. */
    function plainText(html: string): string {
        if (typeof DOMParser === 'undefined') return html.replace(/<[^>]*>/g, '').trim();
        return (new DOMParser().parseFromString(html, 'text/html').body.textContent ?? '').trim();
    }

    /** The row's prefix of an issue line («Row 3:», or the label alone for a group). */
    function issuePrefix(issue: ValidationIssue): string {
        const label = getVisualRowLabel(issue);
        return issue.index < 0 ? label : $t('common.rowN', {values: {n: label}});
    }
</script>

<div class="px-5 pt-3 space-y-2 shrink-0">
    {#if formError}
        <TransactionResultBanner variant="error" title={`⛔ ${$t('common.saveCancelled')}`} subtitle={formError} dismissible ondismiss={() => (formError = null)} testId="tx-bulk-error" />
    {:else if commitFailed && issues.length > 0}
        <TransactionResultBanner variant="error" title={`⛔ ${$t('common.saveCancelled')}`} dismissible ondismiss={() => (commitFailed = false)} testId="tx-bulk-error">
            {#snippet titleAction()}
                {#if hasWacFxIssues}
                    <Button label={$t('common.syncFxRates')} icon={RefreshCw} variant="chip" tone="danger" size="xs" wrap busy={syncFxLoading} onclick={handleSyncFx} data-testid="tx-bulk-sync-fx-error" />
                {/if}
            {/snippet}
            {#if fieldIssues.length > 0}
                <p class="font-semibold text-sm mt-1 mb-1">{$t('transactions.validate.issuesHeader')}</p>
                <ul class="list-disc pl-4 space-y-0.5 text-sm text-left" data-testid="tx-bulk-issues">
                    {#each fieldIssues as issue}
                        {@const message = resolveIssueMessage(issue, $t, resolverCtx)}
                        <li>
                            <Button label={`${issuePrefix(issue)}: ${plainText(sanitizeHtml(message))}`} variant="link" tint="danger" size="md" dense spread wrap onclick={() => jumpToIssue(issue)} data-testid="tx-bulk-issue" data-code={issue.code} data-row-label={getVisualRowLabel(issue)}>
                                <span class="underline">{issuePrefix(issue)}: {@html sanitizeHtml(message)}</span>
                            </Button>
                        </li>
                    {/each}
                </ul>
            {/if}
            {#if balanceIssues.length > 0}
                <p class="font-semibold text-sm mt-2 mb-1">{$t('transactions.validate.balanceIssuesHeader')}</p>
                <ul class="list-disc pl-4 space-y-0.5 text-sm text-left" data-testid="tx-bulk-balance-issues">
                    {#each balanceIssues as issue}
                        <li data-testid="tx-bulk-balance-issue">
                            {@html sanitizeHtml(resolveIssueMessage(issue, $t, resolverCtx))}
                            {#if getIssueRows(issue).length > 0}
                                <Button label={issueRowsLabel(issue)} variant="link" tint="danger" size="md" dense spread wrap class="w-full" disabled={lastIssueDraftKey !== lastDraftKey} onclick={() => jumpToIssue(issue)} data-testid="tx-bulk-balance-rows">
                                    <span class="underline">{issueRowsLabel(issue)}</span>
                                </Button>
                            {:else}
                                <span class="block text-xs">{bulkDisplayText('transactions.bulk.balanceGroupOutsideWorkspace', "No contributing rows from this workspace match this group. Check the broker's history.")}</span>
                            {/if}
                        </li>
                    {/each}
                </ul>
            {/if}
        </TransactionResultBanner>
    {/if}
    {#if showIssuesBanner && !formError && !commitFailed}
        <TransactionResultBanner variant="warning" title={`⚠️ ${$t('transactions.validate.issuesHeader')}`} dismissible ondismiss={() => (issuesDismissed = true)} testId="tx-bulk-issues-header">
            {#snippet titleAction()}
                {#if hasWacFxIssues}
                    <Button label={$t('common.syncFxRates')} icon={RefreshCw} variant="chip" tone="warning" size="xs" wrap busy={syncFxLoading} onclick={handleSyncFx} data-testid="tx-bulk-sync-fx" />
                {/if}
            {/snippet}
            {#if fieldIssues.length > 0}
                <ul class="list-disc pl-4 space-y-0.5 text-sm text-left" data-testid="tx-bulk-issues">
                    {#each fieldIssues as issue}
                        {@const message = resolveIssueMessage(issue, $t, resolverCtx)}
                        <li>
                            <Button label={`${issuePrefix(issue)}: ${plainText(sanitizeHtml(message))}`} variant="link" tint="warning" size="md" dense spread wrap onclick={() => jumpToIssue(issue)} data-testid="tx-bulk-issue" data-code={issue.code} data-row-label={getVisualRowLabel(issue)}>
                                <span class="underline">{issuePrefix(issue)}: {@html sanitizeHtml(message)}</span>
                            </Button>
                        </li>
                    {/each}
                </ul>
            {/if}
            {#if balanceIssues.length > 0}
                <p class="font-semibold text-sm {fieldIssues.length > 0 ? 'mt-2' : ''} mb-1">{$t('transactions.validate.balanceIssuesHeader')}</p>
                <ul class="list-disc pl-4 space-y-0.5 text-sm text-left" data-testid="tx-bulk-balance-issues">
                    {#each balanceIssues as issue}
                        <li data-testid="tx-bulk-balance-issue">
                            {@html sanitizeHtml(resolveIssueMessage(issue, $t, resolverCtx))}
                            {#if getIssueRows(issue).length > 0}
                                <Button label={issueRowsLabel(issue)} variant="link" tint="warning" size="md" dense spread wrap class="w-full" disabled={lastIssueDraftKey !== lastDraftKey} onclick={() => jumpToIssue(issue)} data-testid="tx-bulk-balance-rows">
                                    <span class="underline">{issueRowsLabel(issue)}</span>
                                </Button>
                            {:else}
                                <span class="block text-xs">{bulkDisplayText('transactions.bulk.balanceGroupOutsideWorkspace', "No contributing rows from this workspace match this group. Check the broker's history.")}</span>
                            {/if}
                        </li>
                    {/each}
                </ul>
            {/if}
        </TransactionResultBanner>
    {/if}
    {#if visibleOps.length > AUTO_VALIDATE_THRESHOLD}
        <InfoBanner variant="info">
            <p data-testid="tx-bulk-auto-off">ⓘ {$t('transactions.validate.autoOff', {values: {n: visibleOps.length, threshold: AUTO_VALIDATE_THRESHOLD}})}</p>
        </InfoBanner>
    {/if}
    {#if hasPairedDelete}
        <InfoBanner variant="info">
            <p data-testid="tx-bulk-split-hint">ℹ️ {$t('transactions.bulk.splitHint')}</p>
        </InfoBanner>
    {/if}
    {#if todoBlockerEntries.length > 0}
        <div class="bg-lf-danger-soft border border-lf-danger-line rounded-lg text-xs text-lf-danger-on-soft" data-testid="tx-bulk-todo-blockers">
            <Button
                label={$t('importWizard.todoBlockerVerifyHint', {values: {n: todoBlockerEntries.length}})}
                variant="ghost"
                tint="danger"
                size="sm"
                spread
                wrap
                class="w-full"
                expanded={todoBlockersExpanded}
                onclick={() => (todoBlockersExpanded = !todoBlockersExpanded)}
                data-testid="tx-bulk-todo-blockers-toggle"
            >
                <span aria-hidden="true">🔴</span>
                {$t('importWizard.todoBlockerVerifyHint', {values: {n: todoBlockerEntries.length}})}
            </Button>
            {#if todoBlockersExpanded}
                <ul class="max-h-72 space-y-2 overflow-y-auto px-3 pb-3">
                    {#each todoBlockerEntries as entry}
                        <li class="space-y-1.5">
                            <Button
                                label={`#${entry.rowNumber} ${resolveBrimTodoMessage(entry.todo, $t)}`}
                                help={$t('importWizard.todoGoto')}
                                variant="link"
                                tint="danger"
                                size="sm"
                                dense
                                spread
                                wrap
                                class="w-full"
                                onclick={() => jumpToTodoRow(entry.rowId)}
                                data-testid="tx-bulk-todo-goto"
                                data-row-id={entry.rowId}
                            >
                                <span class="font-mono opacity-70">#{entry.rowNumber}</span>
                                {resolveBrimTodoMessage(entry.todo, $t)}
                            </Button>
                            {#each resolveBrimTodoEvidence(entry.todo, $t) as evidence}
                                <BrimEvidenceTable {evidence} tone="blocker" collapsible />
                            {/each}
                        </li>
                    {/each}
                </ul>
            {/if}
        </div>
    {/if}
    {#if rewardFillPending > 0 || rewardFillResult}
        <InfoBanner variant="info">
            <div class="flex flex-wrap items-center gap-2" data-testid="tx-bulk-reward-fill" data-pending={rewardFillPending} data-state={rewardFillRunning ? 'running' : 'idle'}>
                {#if rewardFillPending > 0}
                    <span class="min-w-0 flex-1">{$t('transactions.bulk.rewardFill.pending', {values: {n: rewardFillPending}})}</span>
                    <Button label={$t('transactions.bulk.rewardFill.button')} variant="secondary" size="sm" compact wrap busy={rewardFillRunning} busyLabel={$t('transactions.bulk.rewardFill.running')} onclick={() => onRewardFill?.()} data-testid="tx-bulk-reward-fill-button" />
                {/if}
                {#if rewardFillResult}
                    <p class="w-full" data-testid="tx-bulk-reward-fill-result" data-filled={rewardFillResult.filled} data-no-price={rewardFillResult.noPrice} data-no-history={rewardFillResult.noHistory} data-failed={rewardFillResult.failed}>
                        {rewardFillResult.failed ? $t('transactions.bulk.rewardFill.failed') : $t('transactions.bulk.rewardFill.result', {values: {filled: rewardFillResult.filled, noPrice: rewardFillResult.noPrice, noHistory: rewardFillResult.noHistory}})}
                    </p>
                {/if}
            </div>
        </InfoBanner>
    {/if}
    {#if possibleSplitEntries.length > 0}
        <InfoBanner variant="warning">
            <div data-testid="tx-bulk-possible-split">
                <p class="font-medium">{$t('transactions.bulk.possibleSplit.title', {values: {n: possibleSplitEntries.length}})}</p>
                <p>{$t('transactions.bulk.possibleSplit.explain')}</p>
                {#each possibleSplitEntries as entry (entry.tempId)}
                    <PossibleSplitRow {entry} onCreate={onSplitCreate} onLink={(eventId) => onSplitLink(entry.tempId, eventId)} onGoto={jumpToTodoRow} />
                {/each}
            </div>
        </InfoBanner>
    {/if}
    {#if preFloorEntries.length > 0}
        <InfoBanner variant="warning">
            <div data-testid="tx-bulk-pre-floor" data-count={preFloorEntries.length}>
                <p class="font-medium">{$t('transactions.bulk.preFloorDate.message', {values: {n: preFloorEntries.length}})}</p>
                <ul class="mt-1 max-h-32 space-y-0.5 overflow-y-auto">
                    {#each preFloorEntries as entry (entry.tempId)}
                        <li>
                            <Button
                                label={$t('transactions.bulk.preFloorDate.row', {values: {row: entry.rowNumber, date: entry.date}})}
                                help={$t('importWizard.todoGoto')}
                                variant="link"
                                tint="warning"
                                size="sm"
                                dense
                                spread
                                wrap
                                class="w-full"
                                onclick={() => jumpToTodoRow(entry.rowId)}
                                data-testid="tx-bulk-pre-floor-row"
                                data-row-id={entry.rowId}
                                data-date={entry.date}
                            />
                        </li>
                    {/each}
                </ul>
            </div>
        </InfoBanner>
    {/if}
    {#if todoWarningRowCount > 0}
        <InfoBanner variant="warning">
            <div data-testid="tx-bulk-todo-warnings">
                <Button
                    label={$t('importWizard.todoWarningVerifyHint', {values: {n: todoWarningRowCount}})}
                    variant="ghost"
                    tint="warning"
                    size="sm"
                    spread
                    wrap
                    class="w-full"
                    expanded={todoWarningsExpanded}
                    onclick={() => (todoWarningsExpanded = !todoWarningsExpanded)}
                    data-testid="tx-bulk-todo-warnings-toggle"
                >
                    <span aria-hidden="true">🔧</span>
                    {$t('importWizard.todoWarningVerifyHint', {values: {n: todoWarningRowCount}})}
                </Button>
                {#if todoWarningsExpanded}
                    <ul class="mt-1.5 max-h-48 space-y-1 overflow-y-auto">
                        {#each todoWarningEntries as entry}
                            <li>
                                <Button
                                    label={`#${entry.rowNumber} ${resolveBrimTodoMessage(entry.todo, $t) || entry.todo.field}`}
                                    help={$t('importWizard.todoGoto')}
                                    variant="link"
                                    tint="warning"
                                    size="sm"
                                    dense
                                    spread
                                    wrap
                                    class="w-full"
                                    onclick={() => jumpToTodoRow(entry.rowId)}
                                    data-testid="tx-bulk-todo-goto"
                                    data-row-id={entry.rowId}
                                >
                                    <span class="font-mono opacity-70">#{entry.rowNumber}</span>
                                    {resolveBrimTodoMessage(entry.todo, $t) || entry.todo.field}
                                </Button>
                            </li>
                        {/each}
                    </ul>
                {/if}
            </div>
        </InfoBanner>
    {/if}
    {#if bannerSuggestions.length > 0}
        <div class="bg-lf-success-soft border border-lf-success-line rounded-lg p-3 text-xs" data-testid="promote-suggest-banner" onclickcapture={() => (promoteBannerSeen = true)}>
            <div class="flex items-center gap-2 mb-1.5">
                <span class="font-medium text-lf-success-on-soft">{$t('transactions.promoteSuggest.detected')}</span>
                {#if mergeAllPairs.length > 1}
                    <Button label={$t('transactions.promoteSuggest.mergeAll', {values: {n: mergeAllPairs.length}})} icon={Link2} variant="primary" size="xs" wrap class="ml-auto" onclick={() => (promoteAllOpen = true)} data-testid="promote-suggest-merge-all" />
                {/if}
            </div>
            <ul class="space-y-1.5">
                {#each bannerSuggestions.slice(0, 5) as sug, idx}
                    {@const rawA = ops.find((o) => o.tempId === sug.tempIdA)}
                    {@const rawB = ops.find((o) => o.tempId === sug.tempIdB)}
                    <!-- Semantic order: the paying row ("from") first, the other ("to") second (promotePairOrder) -->
                    {@const needSwap = rawA && rawB ? promotePairOrder(rawA, rawB, getTypeRule).swapped : false}
                    {@const opA = needSwap ? rawB : rawA}
                    {@const opB = needSwap ? rawA : rawB}
                    {@const rowIdxA = opA ? ops.indexOf(opA) : -1}
                    {@const rowIdxB = sug.isDB ? ops.findIndex((o) => o.op === 'edit' && (o as any).txId === sug.dbCandidateId) : opB ? ops.indexOf(opB) : -1}
                    {@const typeA = opA?.fields.type ?? ''}
                    {@const typeB = opB?.fields.type ?? ''}
                    {@const deltaDays = opA && opB ? Math.round((new Date(opB.fields.date).getTime() - new Date(opA.fields.date).getTime()) / 86400000) : 0}
                    {@const targetLabel = $t('transactions.types.' + sug.targetType) || sug.targetType}
                    {@const refA = rowIdxA >= 0 ? $t('transactions.promoteSuggest.rowRef', {values: {n: rowIdxA + 1}}) : typeA}
                    <li class="relative pl-3 flex items-center gap-1.5 flex-wrap" data-testid="promote-suggest-item-{idx}">
                        <span class="absolute left-0 top-1 text-lf-success-on-soft">•</span>
                        <Button label={$t('transactions.promoteSuggest.merge')} icon={Link2} variant="chip" tone="info" size="xs" onclick={() => triggerPromoteFromSuggestion(sug)} data-testid="promote-suggest-link-{idx}" />
                        <!-- Row A reference (clickable — "from" / negative side) -->
                        <Button
                            label={refA}
                            variant="link-muted"
                            size="sm"
                            dense
                            onclick={() => {
                                if (opA) tableRef?.navigateToRowId(opA.tempId);
                            }}
                        >
                            <span class="underline">{refA}</span>
                        </Button>
                        <img src={getTransactionTypeIconUrl(typeA)} alt="" class="w-4 h-4 inline object-contain" />
                        <span class="text-lf-muted">{$t('common.and')}</span>
                        <!-- Row B reference -->
                        {#if sug.isDB}
                            {@const refDb = rowIdxB >= 0 ? $t('transactions.promoteSuggest.rowRef', {values: {n: rowIdxB + 1}}) : `#${sug.dbCandidateId}`}
                            <Button
                                label={refDb}
                                variant="link-muted"
                                size="sm"
                                dense
                                onclick={() => {
                                    const op = ops.find((o) => o.op === 'edit' && (o as any).txId === sug.dbCandidateId);
                                    if (op) tableRef?.navigateToRowId(op.tempId);
                                }}
                            >
                                <span class="underline">{refDb}</span>
                            </Button>
                        {:else}
                            {@const refB = rowIdxB >= 0 ? $t('transactions.promoteSuggest.rowRef', {values: {n: rowIdxB + 1}}) : typeB}
                            <Button
                                label={refB}
                                variant="link-muted"
                                size="sm"
                                dense
                                onclick={() => {
                                    if (opB) tableRef?.navigateToRowId(opB.tempId);
                                }}
                            >
                                <span class="underline">{refB}</span>
                            </Button>
                        {/if}
                        <img src={getTransactionTypeIconUrl(typeB)} alt="" class="w-4 h-4 inline object-contain" />
                        <span class="text-lf-muted">→</span>
                        <span class="font-medium text-lf-success-on-soft">{targetLabel}</span>
                        <img src={getTransactionTypeIconUrl(sug.targetType)} alt="" class="w-4 h-4 inline object-contain" />
                        {#if deltaDays !== 0}
                            <span class="text-lf-muted">(Δ{deltaDays > 0 ? '+' : ''}{deltaDays}d)</span>
                        {/if}
                        {#if sug.targetType === 'FX_CONVERSION' && opA?.fields.cash && opB?.fields.cash}
                            {@const fxSides = promotePairOrder(opA, opB, getTypeRule)}
                            {@const fromOpFx = fxSides.from}
                            {@const toOpFx = fxSides.to}
                            {#if fromOpFx.fields.cash && toOpFx.fields.cash && fromOpFx.fields.cash.code !== toOpFx.fields.cash.code}
                                {@const fxInfo = computeFxConversionInfo(Number(fromOpFx.fields.cash.amount), fromOpFx.fields.cash.code, Number(toOpFx.fields.cash.amount), toOpFx.fields.cash.code)}
                                {#if fxInfo}
                                    {@const cacheKey = `${fxInfo.base}-${fxInfo.quote}-${fromOpFx.fields.date}`}
                                    {@const fxPoint = fxMarketCache.get(cacheKey)}
                                    {@const tooltipData = buildFxTooltipData(fxInfo, fxPoint)}
                                    <span class="text-lf-muted mx-0.5">·</span>
                                    <Tooltip html={buildFxTooltipHtml(tooltipData, $t)} position="bottom">
                                        <span class="inline-flex items-center gap-0.5 text-xs text-violet-600 dark:text-violet-400 cursor-help" data-testid="promote-suggest-fx-info-{idx}">
                                            {@html formatCurrencyPairHtml(fxInfo.base, fxInfo.quote, 'conversion')}
                                            <span class="font-mono">@ {formatFixed(fxInfo.impliedRate, 4)}</span>
                                            {#if tooltipData.staleDays != null && tooltipData.staleDays > 0}
                                                <span class="text-lf-warning">⚠️</span>
                                            {/if}
                                        </span>
                                    </Tooltip>
                                {/if}
                            {/if}
                        {/if}
                    </li>
                {/each}
            </ul>
            {#if allSuggestions.length > 5}
                <span class="text-lf-muted text-[11px] mt-1">{$t('transactions.promoteSuggest.bannerMore', {values: {n: allSuggestions.length - 5}})}</span>
            {/if}
        </div>
    {/if}
</div>
