<script lang="ts">
    import {Coins, PieChart, Plus, Scale, Trash2} from 'lucide-svelte';
    import type {Snippet} from 'svelte';
    import {MediaQuery} from 'svelte/reactivity';
    import {t} from '$lib/i18n';
    import DataTable from '$lib/components/table/DataTable.svelte';
    import type {BulkAction, ColumnDef, FooterCellContent, RowAction} from '$lib/components/table/types';
    import {escapeHtml} from '$lib/utils/core/escapeHtml';
    import {canonicalInput, compareDecimal, decimalSign, rebalanceControlPercentages, remainingControlPercentage, sumControlPercentages} from '$lib/utils/core/exactDecimal';
    import type {PlannerDraft, TargetRow} from '../draft.svelte';
    import {EXTERNAL_CASH_KEY, OTHER_CASH_UNREACHABLE_KEY, entityLabel, isExternalCashRefusal, isOtherCashRefusal, previewReasonKey} from '../issues';
    import {STEP_FALLBACKS, stepKey} from '../labels';
    import type {PlannerStep} from '../types';
    import {formatExactMoneyPlain, formatExactPercent, formatPlannerPercentUnits} from '../format';
    import type {PlannerPreview} from '../preview.svelte';
    import {chartPercent, exactSign} from '../result/model';
    import {formatLimitSum, limitSum, type LimitSum} from '../limitSums';
    import {FxRateReader} from '../fxRead.svelte';
    import {HINT, NOTICE} from '../ui';
    import AssetNameCell from '../shared/AssetNameCell.svelte';
    import CashEntryIcon from '../shared/CashEntryIcon.svelte';
    import CashEntryNameCell from '../shared/CashEntryNameCell.svelte';
    import OtherCashNameCell from '../shared/OtherCashNameCell.svelte';
    import {hasOwnCashTarget, isInsideOtherCash} from '../otherCash';
    import PlannerDialog from '../shared/PlannerDialog.svelte';
    import HelpTip from '../shared/HelpTip.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import ExplainLabel from '$lib/components/ui/feedback/ExplainLabel.svelte';
    import TargetInputCell from '../shared/TargetInputCell.svelte';
    import LimitInputCell from '../shared/LimitInputCell.svelte';
    import LimitProblems from '../shared/LimitProblems.svelte';
    import TableColumns from '../shared/TableColumns.svelte';
    import DistributionDialog from './DistributionDialog.svelte';
    import {TARGETS_MIN, barsLackRoom} from './targetsTable';
    import {STATUS_TONES} from '$lib/theme/toneClasses';
    import {getPlannerProfile, storageKey, testId} from '../profile';
    import {stepTitleSlot} from '../shell/stepTitle.svelte';
    import {isCurrencyCode} from '$lib/utils/currency/currencyCode';

    /** Read once, while the component is created: the Tool's profile (F1 of project 67), the PAC's when none is set. */
    const profile = getPlannerProfile();
    /** The shell's title row (TL-3 of project 67): the columns button goes there, on the right; null when mounted alone. */
    const titleSlot = stepTitleSlot();

    interface Props {
        draft: PlannerDraft;
        accountGeneration: number;
        /** The scenario preview (F3a of project 67, step 9a): the total, «Now» and the limits note's figure; none before 9a's shell. */
        preview?: PlannerPreview | null;
        /** Opens another step: where the money a refused weight asks for is chosen. */
        ongoto?: ((step: PlannerStep) => void) | null;
    }

    let {draft, accountGeneration, preview = null, ongoto = null}: Props = $props();

    // -- The preview's figures (N1: the backend's, never counted here) --------------------------------------------------
    const numbers = $derived(preview?.numbers ?? null);
    /** The total of the plan, the user's money: masked in privacy mode. */
    const totalText = $derived(numbers ? formatExactMoneyPlain(numbers.total) : null);
    const stale = $derived(preview?.stale ?? false);
    /** The cash a refused preview is about, by its name: the sentence says «this cash», as the issue lists do with theirs. */
    const refusedCash = $derived(preview?.reasonEntity?.kind === 'cash' ? entityLabel(draft, preview.reasonEntity) : null);
    /** A weight on «All the cash» that no money can take: its own sentence, which names it. */
    const otherCashRefusal = $derived(Boolean(preview?.reason) && isOtherCashRefusal(preview!.reason!, preview!.reasonEntity));
    const externalRefusal = $derived(Boolean(preview?.reason) && isExternalCashRefusal(draft, preview!.reason!, preview!.reasonEntity));
    // The preview cannot count without the rates, and the FX step comes later: the step reads the stored ones (PN §9.73).
    const rates = new FxRateReader();
    rates.follow(
        () => draft,
        () => accountGeneration,
    );
    const missingRate = $derived(preview?.reason === 'allocation.fx_rate_missing');
    /** «A rate is missing» is said only once the read ended without it: until then the line waits. */
    const rateAwaited = $derived(missingRate && rates.awaited(draft));
    /** The step that answers the refusal, when one does: the money is chosen on Liquidity, a rate typed on FX. */
    const fixStep = $derived<PlannerStep | null>(externalRefusal ? 'liquidity' : missingRate && draft.fxNeeded ? 'fx' : null);
    /** «Now» (U5): a Tool that works on positions shows each row's weight today. */
    const showNow = $derived(profile.positions);

    const KEY = 'tools.pacAllocator.planner.targets';
    type TotalState = 'balanced' | 'excess' | 'missing' | 'unknown';
    /** Colours of the Asset distribution editor: green at 100%, red above, amber below. */
    const BAR_CLASS: Record<TotalState, string> = STATUS_TONES.pacTargetBar;
    const TOTAL_CLASS: Record<TotalState, string> = STATUS_TONES.pacTargetTotal;

    /**
     * A row of the table: an Asset, a cash entry (F3a of project 67) or «All the cash» (release 1.5). Without that entry the
     * cash with no entry of its own (the backend's `other_cash` item) is counted by the plan and has no row (TL-2 of project
     * 67, the developer's testlist of 21/11).
     */
    type TableRow = TargetRow;
    const R = 'tools.portfolioRebalancer.planner.targets';

    let copying = $state(false);
    let addingCash = $state(false);
    let tableRef: DataTable<TableRow> | undefined = $state(undefined);
    /** The rows ticked in the table, as it reports them (77 SEL-D3). */
    let tickedKeys = $state<string[]>([]);

    const rows = $derived<TableRow[]>(draft.targetRows);
    /** The rows whose targets the balancing reads and writes, in table order: all of them, Assets and cash. */
    const editable = $derived(draft.targetRows);

    /**
     * Why «Copy current distribution» is off, or null when it is on (BTN-1 (b) of project 67): it reads today's weights from
     * LibreFolio, so it needs the valuation currency (the words of the other copies) and at least one Asset copied from it.
     */
    const copyBlock = $derived.by((): {code: 'no-currency' | 'no-copied-asset'; reason: string} | null => {
        if (!isCurrencyCode(draft.data.valuationCurrency)) return {code: 'no-currency', reason: $t('tools.pacAllocator.planner.copy.needsCurrency')};
        if (!draft.data.assets.some((asset) => asset.sourceAssetId !== null)) return {code: 'no-copied-asset', reason: $t(`${KEY}.copyNeedsCopiedAsset`)};
        return null;
    });
    const total = $derived(draft.targetTotal);
    const remaining = $derived(draft.targetRemaining);
    const totalState = $derived.by((): TotalState => {
        const sign = remaining === null ? null : decimalSign(remaining);
        if (sign === 0) return 'balanced';
        if (sign === -1) return 'excess';
        if (sign === 1) return 'missing';
        return 'unknown';
    });
    const excess = $derived(remaining === null ? null : remainingControlPercentage(remaining, '0'));

    // -- The summary row under the table (TL-4 of project 67, the developer's testlist of 21/11) -------------------------
    // «Metterei in fondo alla tabella una riga di summary»: the targets together, the minimums together, the maximums
    // together. The minimums turn red on the backend's verdict only (`limit_problems`), so the row and the box never
    // disagree: a PAC cash entry's trapped cash honours its minimum, and the sum may pass the total while the plan accepts it.
    const minimumSum = $derived(limitSum(draft, 'minimum', numbers?.total ?? null));
    const maximumSum = $derived(limitSum(draft, 'maximum', numbers?.total ?? null));
    const minimumsOver = $derived((numbers?.limit_problems ?? []).some((problem) => problem.code === 'allocation.bounds_min_sum_exceeds_reference'));
    /** A preview is on its way while limits are typed: the check of the minimums is coming (the sign the developer missed). */
    const checkingLimits = $derived(preview?.state === 'waiting' && (minimumSum.kind !== 'none' || maximumSum.kind !== 'none'));

    function sumLine(side: 'minimum' | 'maximum', sum: LimitSum, over: boolean): string {
        if (sum.kind === 'none') return '';
        const label = side === 'minimum' ? $t(`${KEY}.limitMinimum`, {default: 'min'}) : $t(`${KEY}.limitMaximum`, {default: 'max'});
        const figure = sum.kind === 'sum' ? formatLimitSum(sum.value, draft.data.valuationCurrency) : '—';
        const tone = over ? 'font-semibold text-lf-danger' : 'text-lf-secondary';
        return `<span class="tabular-nums ${tone}" data-testid="${testId(`targets-limits-sum-${side}`, profile)}" data-over="${over ? 'true' : 'false'}"><span class="font-normal text-lf-muted">${escapeHtml(label)}</span> ${escapeHtml(figure)}</span>`;
    }

    /**
     * The cash without an entry of its own, today (P-24, the developer's answer of 24/11): it has no row (TL-2), so «Now»
     * adds up to less than 100%, and the summary row says the rest beside «Total» (R2 of release 1.5: under «Now» the
     * line broke five times). It stays on that line while the column has room, and moves below «Total» when it has not.
     * The backend's weight, shown as «Now» shows its own.
     */
    const otherCashText = $derived.by((): string | null => {
        // With «All the cash» that money is a row, which says its own «Now».
        if (!showNow || draft.data.otherCash) return null;
        const item = numbers?.items?.find((candidate) => candidate.kind === 'other_cash');
        return item && exactSign(item.weight) === 1 ? formatExactPercent(item.weight, 1) : null;
    });

    const totalClass = $derived(TOTAL_CLASS[totalState]);
    const footerCells = $derived.by((): Record<string, FooterCellContent> => {
        const otherCash =
            otherCashText === null
                ? ''
                : `<span class="min-w-0 text-xs font-normal ${stale ? 'text-lf-muted' : 'text-lf-secondary'}" data-testid="${testId('targets-now-other-cash', profile)}">${escapeHtml($t('tools.portfolioRebalancer.planner.targets.nowOtherCash', {values: {weight: otherCashText}}))}</span>`;
        const cells: Record<string, FooterCellContent> = {
            asset: {type: 'html', html: `<span class="flex flex-wrap items-baseline gap-x-2 whitespace-normal"><span class="font-medium text-lf-muted">${escapeHtml($t(`${KEY}.total`, {default: 'Total'}))}</span>${otherCash}</span>`},
            target: {type: 'html', html: `<span class="font-mono font-medium ${totalClass}" data-testid="${testId('targets-total', profile)}">${escapeHtml(total === null ? '—' : formatPlannerPercentUnits(total))}</span>`},
        };
        const lines = [sumLine('minimum', minimumSum, minimumsOver), sumLine('maximum', maximumSum, false)].filter((line) => line !== '');
        if (checkingLimits) lines.push(`<span class="font-normal text-lf-muted" role="status" data-testid="${testId('targets-limits-checking', profile)}">${escapeHtml($t(`${KEY}.limitsChecking`, {default: 'Checking the limits…'}))}</span>`);
        // The table's cells keep one line and cut the rest: these wrap, at a space first, inside a long figure on a phone.
        if (lines.length > 0) cells.limits = {type: 'html', html: `<div class="flex flex-col items-end gap-0.5 whitespace-normal text-right text-xs [overflow-wrap:anywhere]" data-testid="${testId('targets-limits-sum', profile)}">${lines.join('')}</div>`};
        return cells;
    });
    /**
     * The scale of the bars, in percent: the widest target, and in a Tool with «Now» the widest weight today too, so both bars
     * of a row are drawn on one scale (TL-2). Drawing only.
     */
    const maxWeight = $derived(Math.max(1, ...editable.map((row) => percentNumber(draft.data.targets[row.key])), ...(showNow ? rows.map((row) => chartPercent(nowItem(row)?.weight) ?? 0) : [])));

    /** «All the cash», or what is left of it when another cash has a target of its own. */
    const otherCashLabel = $derived(hasOwnCashTarget(draft) ? $t(`${R}.otherCashRest`) : $t(`${R}.otherCash`));

    function rowLabel(row: TableRow): string {
        if (row.kind === 'asset') return [row.asset.ticker, row.asset.name].filter((part) => part.trim() !== '').join(' ');
        if (row.kind === 'other_cash') return otherCashLabel;
        return $t(`${R}.cashEntry`, {values: {broker: draft.broker(row.entry.brokerKey)?.name || '—', currency: row.entry.currency}});
    }

    /** Bar length only: a picture of the target, never a value that is sent. */
    function percentNumber(value: string | undefined): number {
        const canonical = canonicalInput(value ?? '');
        const number = canonical === null ? 0 : Number(canonical);
        return Number.isFinite(number) ? Math.max(0, number) : 0;
    }

    /** A bar's width, in percent of the column: its value on the bars' scale. */
    function barWidth(percent: number): string {
        return `${Math.min(100, Math.max(0, (percent / maxWeight) * 100)).toFixed(2)}%`;
    }

    /**
     * «Distribution»: the target as a bar, coloured by the total's state. In a Tool with «Now» (the Rebalancer, TL-2) two bars on
     * one scale, the grey weight today above the target, as the result's tables pair theirs; muted while the preview is stale.
     */
    function barHtml(row: TableRow): string {
        const key = escapeHtml(row.key);
        const width = barWidth(percentNumber(draft.data.targets[row.key]));
        if (!showNow) {
            return `<div data-testid="${testId('target-bar', profile)}" data-asset-key="${key}" data-width="${width}" aria-hidden="true" class="h-3 overflow-hidden rounded-full bg-lf-neutral"><div class="h-full rounded-full transition-all ${escapeHtml(BAR_CLASS[totalState])}" style="width: ${width}"></div></div>`;
        }
        const today = chartPercent(nowItem(row)?.weight);
        const nowWidth = barWidth(today ?? 0);
        return (
            `<div class="flex w-full flex-col gap-1" aria-hidden="true">` +
            `<div data-testid="${testId('target-bar-now', profile)}" data-asset-key="${key}" data-width="${nowWidth}" data-known="${today === null ? 'false' : 'true'}" class="h-2 overflow-hidden rounded-full bg-lf-neutral"><div class="h-full rounded-full bg-lf-secondary transition-all${stale ? ' opacity-50' : ''}" style="width: ${nowWidth}"></div></div>` +
            `<div data-testid="${testId('target-bar', profile)}" data-asset-key="${key}" data-width="${width}" class="h-2 overflow-hidden rounded-full bg-lf-neutral"><div class="h-full rounded-full transition-all ${escapeHtml(BAR_CLASS[totalState])}" style="width: ${width}"></div></div>` +
            `</div>`
        );
    }

    /** Gives this row what is missing, or takes away the excess, within 0–100. */
    function balance(row: TableRow): void {
        if (remaining === null) return;
        const next = sumControlPercentages([canonicalInput(draft.data.targets[row.key] ?? '') ?? '0', remaining]);
        if (next === null) return;
        if ((compareDecimal(next, '0') ?? 0) < 0) draft.data.targets[row.key] = '0';
        else if ((compareDecimal(next, '100') ?? 0) > 0) draft.data.targets[row.key] = '100';
        else draft.data.targets[row.key] = next;
    }

    /** Targets in row order; an empty field counts as 0, text that is not a number stops the balancing. */
    const controlValues = $derived(editable.map((row) => ((draft.data.targets[row.key] ?? '').trim() === '' ? '0' : canonicalInput(draft.data.targets[row.key]))));
    /** The positions, among the rows the balancing reads, of the given rows (a row without a target has none). */
    function indicesOf(rows: readonly TableRow[]): number[] {
        const keys = new Set(rows.map((row) => row.key));
        return editable.flatMap((row, index) => (keys.has(row.key) ? [index] : []));
    }

    /** Rescales the chosen rows, keeping their ratios, so the total is exactly 100% (equal parts if they are all 0). */
    function rebalanced(indices: readonly number[]): string[] | null {
        if (totalState === 'balanced' || controlValues.some((value) => value === null)) return null;
        return rebalanceControlPercentages(controlValues as string[], indices);
    }

    /** Whether the rows left out of `indices` stay below 100 %, so the chosen ones have something to share. */
    function hasRoom(indices: readonly number[]): boolean {
        const chosen = new Set(indices);
        const others = sumControlPercentages(controlValues.flatMap((value, index) => (chosen.has(index) || value === null ? [] : [value])));
        return others !== null && (compareDecimal(others, '100') ?? 1) < 0;
    }

    const canBalanceAll = $derived(editable.length > 0 && rebalanced(editable.map((_, index) => index)) !== null);

    function applyBalance(indices: readonly number[]): void {
        const next = rebalanced(indices);
        if (next === null) return;
        for (const index of indices) draft.data.targets[editable[index].key] = next[index];
    }

    /**
     * The selection bar's action (77 SEL-D3): the ticked rows that have a target, with their number. At a total of 100 %
     * there is nothing to balance, so it is not offered (Q-SEL-17); it is off, saying why, when a target is not a number
     * or when the rows left out already exceed 100 % on their own, so the ticked ones have no room.
     */
    const bulkActions = $derived.by((): BulkAction<TableRow>[] => [
        {
            id: 'balance-selected',
            icon: Scale,
            label: () => $t(`${KEY}.balanceSelected`, {default: 'Balance the selected rows to 100%'}),
            pointless: () => totalState === 'balanced',
            blocked: (picked) => {
                if (controlValues.some((value) => value === null || decimalSign(value) === -1)) return {hint: () => $t(`${KEY}.balanceNotNumber`), reason: 'not-a-number'};
                // The rows left out at 100 % or more leave the ticked ones no room: at exactly 100 the balancing would only empty them.
                if (!hasRoom(indicesOf(picked)) || rebalanced(indicesOf(picked)) === null) return {hint: () => $t(`${KEY}.balanceNoRoom`), reason: 'no-room'};
                return null;
            },
            onClick: (picked) => {
                applyBalance(indicesOf(picked));
                tableRef?.clearSelection();
            },
        },
    ]);

    // On a phone (the table's own 768 px breakpoint) the columns are fluid down to a floor each, and the decorative bar is hidden by
    // default: asset, target, and the pinned columns have to fit a card some 300 px wide (Y-9). The bar stays one click away in «Columns».
    // With the «Limits» column (F2 of project 67) the phone also drops the selection and Action columns, as the mockup does: «Balance to
    // 100%» opens from the row's menu on a long press (`enableContextMenu`, as on the Review step, P3), «Balance all» stays in the toolbar.
    const phone = new MediaQuery('max-width: 768px');
    /**
     * The table's card has no room for the bars: they start hidden, as on a phone, and the names keep their start (question 12
     * of release 1.5). A choice made in «Columns» wins. What is measured is the card, as wide with the bars as without.
     */
    let cardWidth = $state(0);
    const barsHidden = $derived(barsLackRoom(cardWidth, showNow));

    // -- The head's buttons (TL-3 of project 67; standard buttons since 85 BTN-1) -----------------------------------------
    // Each is a `Button`: a tap acts, a resting mouse, a long press and Tab show its explanation (`help`), with the name
    // first when the word is out of view. The word hides below a head of 42rem, where the three words do not fit one
    // line (measured on 24/11, TL-3, both Tools: EN 520 px, ES 556, IT 583, FR 600; 41 px more with the rows ticked).
    const copyName = $derived($t(`${KEY}.copyDistribution`, {default: 'Copy current distribution'}));
    const copyHelp = $derived(
        $t(`${KEY}.copyHelp`, {
            default:
                'Reads how much each of these Assets weighs today in the Brokers you tick, counting only these Assets and not the cash, and brings the ratios to 100%. Assets entered by hand get 0. You see the weights before using them, and a target you changed is replaced only after you confirm.',
        }),
    );
    const addCashName = $derived($t(`${R}.addCash`));
    const addCashHelp = $derived(profile.text === 'rebalancer' ? $t(`${R}.addCashHelp`) : $t(`${KEY}.addCashHelp`));
    const balanceAllName = $derived($t(`${KEY}.balanceAll`, {default: 'Balance all'}));
    const totalName = $derived($t(`${KEY}.total`, {default: 'Total'}));
    const totalHelp = $derived(
        profile.text === 'rebalancer'
            ? $t('tools.portfolioRebalancer.planner.targets.totalHelp')
            : $t(`${KEY}.totalHelp`, {
                  default:
                      'The targets split the money the plan can invest, contributions included, among the Assets and the cash entries: to calculate, they must add up to exactly 100%. «Balance all» rescales every target keeping their ratios (equal parts if they are all 0). Tick some rows to rescale only those, with «Balance the selected rows to 100%». «Balance to 100%» on a row gives that row what is missing, or takes away the excess.',
              }),
    );
    const TOTAL_HELP_ID = testId('targets-total-help', profile);
    /** The percent line of the limits note: one name per Tool for the figure (TL-3), with it once the preview has it. */
    const limitsPercent = $derived.by(() => {
        // Each Tool's two keys written whole, so the i18n audit sees them used (F-1).
        if (profile.text === 'rebalancer') {
            return totalText !== null ? $t('tools.portfolioRebalancer.planner.targets.limitsGuide.percentTotal', {values: {total: totalText}}) : $t('tools.portfolioRebalancer.planner.targets.limitsGuide.percent');
        }
        return totalText !== null ? $t('tools.pacAllocator.planner.targets.limitsGuide.percentTotal', {values: {total: totalText}}) : $t('tools.pacAllocator.planner.targets.limitsGuide.percent');
    });

    // The columns button on the shell's title row, while this step is on screen and has a table (TL-3).
    $effect(() => {
        if (!titleSlot || draft.data.assets.length === 0) return;
        return titleSlot.hold(columnsButton);
    });

    /** The name cell: an Asset's icon and name, or a cash row's icon (M3) and name. */
    /**
     * «Now» under the name (G5-1 of project 67, mockup screen 5 on a phone): only while the «Now» column is hidden, as it is
     * by default on a phone; «Columns» brings the column back and the line goes.
     */
    const nowColumnHidden = $derived(showNow && (tableRef as DataTable<TableRow> | undefined)?.getColumnsForVisibility().find((column) => column.id === 'now')?.visible === false);

    function nowLine(row: TableRow): {text: string; key: string; stale: boolean} | null {
        if (!nowColumnHidden) return null;
        const weight = nowText(row);
        return weight === '' ? null : {text: $t('tools.portfolioRebalancer.planner.targets.nowLine', {values: {weight}}), key: row.key, stale};
    }

    function nameCell(row: TableRow) {
        const now = nowLine(row);
        if (row.kind === 'asset') return {type: 'custom' as const, component: AssetNameCell, props: {label: rowLabel(row), iconUrl: row.asset.iconUrl, assetType: row.asset.assetClass ? row.asset.assetClass.toUpperCase() : null, now}};
        if (row.kind === 'other_cash') return {type: 'custom' as const, component: OtherCashNameCell, props: {label: otherCashLabel, help: profile.text === 'pac' ? $t(`${KEY}.otherCashHelp`) : null, now}};
        const note = isInsideOtherCash(draft, row) ? $t(`${R}.otherCashIncluded`) : null;
        return {type: 'custom' as const, component: CashEntryNameCell, props: {broker: draft.broker(row.entry.brokerKey), currency: row.entry.currency, now, note}};
    }

    /** A row's item in the preview: its value and weight today; none without a preview. */
    function nowItem(row: TableRow) {
        if (row.kind === 'asset') return numbers?.items?.find((candidate) => candidate.kind === 'asset' && candidate.asset_id === row.key);
        // Without the entry that item is the cash of no row; with it, the row's (a cash entry at 0 % is inside, so has none).
        if (row.kind === 'other_cash') return numbers?.items?.find((candidate) => candidate.kind === 'other_cash');
        return numbers?.items?.find((candidate) => candidate.kind === 'cash' && candidate.broker_id === row.entry.brokerKey && candidate.currency === row.entry.currency);
    }

    /** Today's weight of a row, as the preview gives it; empty without a preview. */
    function nowText(row: TableRow): string {
        const item = nowItem(row);
        return item ? formatExactPercent(item.weight, 1) : '';
    }

    function nowHtml(row: TableRow): string {
        const text = nowText(row);
        return `<span class="font-mono ${stale ? 'text-lf-muted' : 'text-lf-secondary'}" data-testid="${testId('target-now', profile)}" data-asset-key="${escapeHtml(row.key)}">${escapeHtml(text)}</span>`;
    }

    const columns = $derived.by((): ColumnDef<TableRow>[] => [
        {
            id: 'asset',
            // «Voce» in both Tools (G6): the PAC's targets list cash rows too since step 14.
            header: () => $t('tools.portfolioRebalancer.planner.targets.entry'),
            type: 'text',
            sortable: false,
            filterable: false,
            minWidth: phone.current ? 80 : TARGETS_MIN.asset,
            getValue: (row) => rowLabel(row),
            cell: (row) => nameCell(row),
        },
        // «Now» right before the target: today's weight next to the target's (TL-2).
        ...(showNow
            ? [
                  {
                      id: 'now',
                      header: () => $t('tools.portfolioRebalancer.planner.targets.now'),
                      headerTooltip: () => $t('tools.portfolioRebalancer.planner.targets.nowHelp'),
                      type: 'custom' as const,
                      sortable: false,
                      filterable: false,
                      align: 'right' as const,
                      width: phone.current ? 80 : TARGETS_MIN.now,
                      minWidth: phone.current ? 64 : TARGETS_MIN.now,
                      hiddenByDefault: phone.current,
                      cell: (row: TableRow) => ({type: 'html' as const, html: nowHtml(row)}),
                  },
              ]
            : []),
        {
            id: 'target',
            header: () => $t(`${KEY}.target`, {default: 'Target %'}),
            headerTooltip: () => (profile.text === 'rebalancer' ? $t('tools.portfolioRebalancer.planner.targets.wire') : $t(`${KEY}.wire`, {default: 'The share of the money the plan can invest that goes to this Asset, or stays in this cash, in percent. Decimals are allowed.'})),
            type: 'custom',
            sortable: false,
            filterable: false,
            align: 'right',
            width: phone.current ? 96 : 140,
            minWidth: phone.current ? 84 : TARGETS_MIN.target,
            cell: (row) => ({type: 'custom', component: TargetInputCell, props: {draft, assetKey: row.key, label: rowLabel(row)}}),
        },
        // The bars after the figures they draw, «Now» and the target, and before the limits, which they do not show (question 12).
        {
            id: 'bar',
            header: () => $t(`${KEY}.shape`, {default: 'Distribution'}),
            type: 'custom',
            sortable: false,
            filterable: false,
            width: 200,
            minWidth: TARGETS_MIN.bar,
            hiddenByDefault: phone.current || barsHidden,
            cell: (row) => ({type: 'html', html: barHtml(row)}),
        },
        {
            // F2 of project 67 (M1, M17): minimum and maximum of the final value; the total a percentage refers to is named, not computed.
            id: 'limits',
            header: () => $t(`${KEY}.limits`, {default: 'Limits'}),
            headerTooltip: () =>
                profile.text === 'rebalancer'
                    ? $t('tools.portfolioRebalancer.planner.targets.limitsHelp')
                    : $t(`${KEY}.limitsHelp`, {
                          default: "Minimum and maximum of this Asset's value, or of this cash, at the end of the plan. Write an amount in the valuation currency (500) or a percentage of the plan's total (35%): the total is the money the plan can invest. Empty field = no limit.",
                      }),
            type: 'custom',
            sortable: false,
            filterable: false,
            align: 'right',
            width: phone.current ? 96 : 184,
            minWidth: phone.current ? 92 : TARGETS_MIN.limits,
            // TL-4: an Asset's minimum alone above the base of the last preview is red at once; a cash entry's trapped cash counts too.
            cell: (row) => ({type: 'custom', component: LimitInputCell, props: {draft, assetKey: row.key, label: rowLabel(row), total: row.kind === 'asset' ? () => numbers?.total ?? null : undefined}}),
        },
    ]);

    const rowActions = $derived.by((): RowAction<TableRow>[] => [
        {
            id: 'balance',
            icon: Scale,
            label: () => $t(`${KEY}.balance`, {default: 'Balance to 100%'}),
            onClick: (row) => balance(row),
            // At 100 % there is nothing to balance: not offered (77 SEL-M, Q-SEL-17). A field that is not a number counts 0 in
            // the total and here alike, so nothing blocks it.
            visible: () => totalState !== 'balanced',
            testid: testId('target-balance', profile),
        },
        {
            id: 'remove-cash',
            icon: Trash2,
            label: () => $t(`${R}.removeCash`),
            onClick: (row) => draft.removeCashEntry(row.key),
            visible: (row) => row.kind !== 'asset',
            testid: testId('cash-entry-remove', profile),
        },
    ]);

    function addCash(brokerKey: string, currency: string): void {
        draft.addCashEntry(brokerKey, currency);
        addingCash = false;
    }

    function addOtherCash(): void {
        draft.addOtherCash();
        addingCash = false;
    }
</script>

<!-- The step's head (77 SEL-D3): the intro, the table's selection bar, the step's own buttons, and the preview's reason
     below them. The table draws it and hands it the bar, as the sections of SEL-D2 do; with no Asset it is drawn here with
     an empty bar. -->
{#snippet head(bar: Snippet)}
    <!-- The step keeps 12 px between its head and the table. Drawn by the table with the panel (a desktop), the head sits in
         the panel's top slot, 8 px above the rows: 4 px more. On a phone the table has no ticks and no panel: all 12. The head
         is its own container (TL-3): the buttons' words go when it is narrow, on a phone too, where there is no panel. -->
    <div class="@container {bar === noBar ? '' : phone.current ? 'pb-3' : 'pb-1'}">
        <div class="flex flex-wrap items-center gap-2">
            <p class="text-sm text-lf-secondary" data-testid={testId('targets-intro', profile)}>
                {#if profile.text === 'rebalancer'}
                    {totalText !== null ? $t('tools.portfolioRebalancer.planner.targets.introTotal', {values: {total: totalText}}) : $t('tools.portfolioRebalancer.planner.targets.intro')}
                {:else}
                    {$t(`${KEY}.intro`, {default: 'How to split the money the plan can invest among the Assets and the cash entries, in percent.'})}
                {/if}
            </p>
            <div class="ml-auto flex flex-wrap items-center justify-end gap-1.5" data-testid={testId('targets-buttons', profile)}>
                {@render bar()}
                {#if draft.data.assets.length > 0}
                    <Button label={balanceAllName} icon={Scale} display="auto" hideWordBelow="@2xl" disabled={!canBalanceAll} data-testid={testId('targets-balance-all', profile)} onclick={() => applyBalance(editable.map((_, index) => index))} />
                {/if}
                <Button label={copyName} help={copyHelp} icon={PieChart} display="auto" hideWordBelow="@2xl" disabled={copyBlock !== null} reason={copyBlock?.reason} reasonCode={copyBlock?.code} data-testid={testId('distribution-open', profile)} onclick={() => (copying = true)} />
                <Button label={addCashName} help={addCashHelp} icon={Plus} display="auto" hideWordBelow="@2xl" data-testid={testId('cash-entry-add', profile)} onclick={() => (addingCash = true)} />
                {#if !titleSlot && draft.data.assets.length > 0}
                    {@render columnsButton()}
                {/if}
            </div>
        </div>

        {#if preview?.state === 'error' && preview.reason && !rateAwaited}
            <p class="{HINT} mt-3" role="status" data-testid={testId('targets-preview-reason', profile)} data-reason={preview.reason}>
                {#if externalRefusal}
                    {$t(EXTERNAL_CASH_KEY)}
                {:else if otherCashRefusal}
                    {$t(OTHER_CASH_UNREACHABLE_KEY)}
                {:else}
                    {preview.reason === 'incomplete' ? $t(`${KEY}.previewIncomplete`) : preview.reason === 'unavailable' ? $t(`${KEY}.previewUnavailable`) : $t(previewReasonKey(preview.reason), {default: $t(`${KEY}.previewUnavailable`)})}
                {/if}
                {#if refusedCash}<span class="text-lf-secondary">· {refusedCash}</span>{/if}
            </p>
            {#if fixStep && ongoto}
                <Button
                    label={$t('tools.pacAllocator.planner.actions.goTo', {default: 'Go to {step}', values: {step: $t(stepKey(fixStep), {default: STEP_FALLBACKS[fixStep]})}})}
                    variant="link"
                    data-testid={testId('targets-preview-goto', profile)}
                    data-goto={fixStep}
                    onclick={() => ongoto?.(fixStep)}
                />
            {/if}
        {/if}

        {#if draft.data.assets.length > 0}
            <!-- The limits note above the table (TL-3): on a phone it is read before the rows, not after them. -->
            <div class="{NOTICE.info} mt-3" data-testid={testId('targets-limits-note', profile)}>
                <p class="font-medium">{$t(`${KEY}.limitsGuide.title`)}</p>
                <ul class="mt-1 list-disc space-y-0.5 pl-5">
                    <li>{$t(`${KEY}.limitsGuide.end`)}</li>
                    <li>{$t(`${KEY}.limitsGuide.amount`)}</li>
                    <li data-testid={testId('targets-limits-percent', profile)}>{limitsPercent}</li>
                    <li>{$t(`${KEY}.limitsGuide.empty`)}</li>
                </ul>
            </div>
        {/if}
    </div>
{/snippet}

<!-- The columns button: on the shell's title row (TL-3), or in the head when the step is mounted alone. -->
{#snippet columnsButton()}
    <TableColumns table={tableRef} testid={testId('targets-columns', profile)} />
{/snippet}

{#snippet noBar()}{/snippet}

<div class="space-y-3" data-testid={testId('targets', profile)} data-preview={preview?.state ?? 'none'} data-stale={stale ? 'true' : 'false'} data-busy={rates.busy ? 'true' : 'false'} aria-busy={rates.busy}>
    {#if draft.data.assets.length === 0}
        {@render head(noBar)}
        <p class={NOTICE.info} data-testid={testId('targets-empty', profile)}>{$t('tools.pacAllocator.planner.problems.noAssets', {default: 'Add at least one Asset.'})}</p>
    {:else}
        <div bind:clientWidth={cardWidth} data-testid={testId('targets-table', profile)}>
            <DataTable
                bind:this={tableRef}
                data={rows}
                {columns}
                getRowId={(row) => row.key}
                onSelectionChange={(keys) => (tickedKeys = keys)}
                storageKey={storageKey('targets', profile)}
                enableSorting={false}
                enablePagination={false}
                enableSelection={!phone.current}
                selectionMode={phone.current ? 'none' : 'multi'}
                {bulkActions}
                selectionPanel={true}
                selectionHead={head}
                enableColumnVisibility
                enableColumnFilters={false}
                enableColumnResize
                enableActions={!phone.current}
                {rowActions}
                actionsColumnWidth={phone.current ? '44px' : '64px'}
                tableLayout="auto"
                {footerCells}
            />
        </div>

        <div class="flex flex-wrap items-center justify-end gap-1.5 pt-1 text-xs font-medium" data-testid={testId('targets-control', profile)} data-balanced={totalState === 'balanced' ? 'true' : 'false'} data-state={totalState}>
            <!-- TL-4: the label and the figure moved to the table's summary row; the state and its help stay here. -->
            <!-- 85 BTN-1, rule R4 (elenco-info 15): the label «Total» lives in the table's summary row (TL-4), so the state
                 beside the help is what it explains: the state itself opens it. With no state yet, the sign stays. -->
            {#if totalState === 'balanced'}
                <ExplainLabel text="✅" name={totalName} help={totalHelp} class="text-lf-success" testId={TOTAL_HELP_ID} />
            {:else if totalState === 'excess' && excess !== null}
                <ExplainLabel text="⚠ {$t(`${KEY}.excess`, {default: '+{value} in excess', values: {value: formatPlannerPercentUnits(excess)}})}" help={totalHelp} class="text-lf-danger" testId={TOTAL_HELP_ID} />
            {:else if totalState === 'missing' && remaining !== null}
                <ExplainLabel text="⚠ {$t(`${KEY}.remaining`, {default: '{value} missing', values: {value: formatPlannerPercentUnits(remaining)}})}" help={totalHelp} class="text-lf-warning" testId={TOTAL_HELP_ID} />
            {:else}
                <HelpTip label={totalName} help={totalHelp} testid={TOTAL_HELP_ID} />
            {/if}
        </div>

        <LimitProblems {draft} previewProblems={numbers?.limit_problems ?? []} total={numbers?.total ?? null} />
    {/if}
</div>

{#if copying}
    <DistributionDialog {draft} {accountGeneration} onclose={() => (copying = false)} />
{/if}
{#if addingCash}
    <PlannerDialog open title={$t(`${R}.addCash`)} testid={testId('cash-entry-dialog', profile)} onclose={() => (addingCash = false)}>
        {#if !draft.data.otherCash}
            <!-- «All the cash» first, apart from the Broker × currency pairs (release 1.5). -->
            <Button label={$t(`${R}.otherCash`)} spread wrap class="w-full" data-testid={testId('cash-entry-other', profile)} onclick={addOtherCash}>
                {#snippet leading()}<Coins size={18} aria-hidden="true" />{/snippet}
                <span class="flex flex-col items-start">
                    <span class="font-medium">{$t(`${R}.otherCash`)}</span>
                    <span class={HINT}>{$t(`${R}.otherCashChoice`)}</span>
                </span>
            </Button>
            {#if draft.cashEntryChoices.length > 0}<hr class="my-3 border-lf-subtle" />{/if}
        {/if}
        {#if draft.cashEntryChoices.length === 0}
            {#if draft.data.otherCash}<p class={NOTICE.info} data-testid={testId('cash-entry-none', profile)}>{$t(`${R}.addCashNone`)}</p>{/if}
        {:else}
            <ul class="grid gap-2 sm:grid-cols-2">
                {#each draft.cashEntryChoices as choice (choice.brokerKey + choice.currency)}
                    {@const broker = draft.broker(choice.brokerKey)}
                    <li>
                        <Button
                            label={$t(`${R}.cashEntry`, {values: {broker: broker?.name || '—', currency: choice.currency}})}
                            spread
                            truncate
                            class="w-full"
                            data-testid={testId('cash-entry-choice', profile)}
                            data-broker-key={choice.brokerKey}
                            data-currency={choice.currency}
                            onclick={() => addCash(choice.brokerKey, choice.currency)}
                        >
                            {#snippet leading()}<CashEntryIcon {broker} currency={choice.currency} size={24} />{/snippet}
                        </Button>
                    </li>
                {/each}
            </ul>
        {/if}
    </PlannerDialog>
{/if}
