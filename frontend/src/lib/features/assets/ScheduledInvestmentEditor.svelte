<!--
  ScheduledInvestmentEditor — DataTable-based editor for interest schedules.

  Features:
  - Editable DataTable with Period, Rate %, Maturation Frequency, Generate Coupon
  - Late Interest as permanent special row with toggle on/off
  - Automatic contiguity propagation (no overlaps/gaps by design)
  - CRUD: Add, Delete (with boundary modal), Split, Merge
  - Bulk delete with multi-gap support
  - JSON ↔ form bidirectional serialization
  - Asset Events table (ScheduleEventsTable.svelte); the period algebra is in scheduleOps.ts

  Props:
  - value: Record<string, any> (provider_params JSON, bindable)
  - onchange: (newParams: Record<string, any>) => void
  - disabled / readonly

  Svelte 5 runes.
-->
<script lang="ts">
    import type {Snippet} from 'svelte';
    import type {BulkAction} from '$lib/components/table/types';
    import {_ as t} from '$lib/i18n';
    import {daysBetween, todayIso as todayISO} from '$lib/utils/dateOnly';
    import {Plus, Scissors, X, Link2, Trash2, CalendarDays} from 'lucide-svelte';
    import DataTable from '$lib/components/table/DataTable.svelte';
    import {Button} from '$lib/components/ui/button';
    import type {ColumnDef, RowAction, CellContent} from '$lib/components/table/types';
    import CellDateRange from './CellDateRange.svelte';
    import BoundaryDateModal from './BoundaryDateModal.svelte';
    import {SimpleSelect} from '$lib/components/ui/select';
    import {CurrencySearchSelect} from '$lib/components/ui/select';
    import Tooltip from '$lib/components/ui/feedback/Tooltip.svelte';
    import ExplainLabel from '$lib/components/ui/feedback/ExplainLabel.svelte';
    import Switch from '$lib/components/ui/input/Switch.svelte';
    import {numericArrows} from '$lib/actions/numericArrows';
    import {deserializeSchedule, deserializeEvents as deserializeEventRows, type ScheduleRow, type AssetEventRow} from './scheduleSerialization';
    import {addPeriod, areConsecutive, changePeriodRange, deletePeriod, deletePeriods, deletionBoundary, isMaturationFrequencyValid, mergePeriods, planBulkDelete, schedulePayload, splitBoundary, splitPeriod, withValidFrequency, type BoundaryAsk, type BulkDeletePlan} from './scheduleOps';
    import ScheduleEventsTable from './ScheduleEventsTable.svelte';

    // =========================================================================
    // Props
    // =========================================================================

    interface Props {
        value?: Record<string, any>;
        onchange?: (newParams: Record<string, any>) => void;
        disabled?: boolean;
        readonly?: boolean;
    }

    let {value = {}, onchange, disabled = false, readonly = false}: Props = $props();

    // =========================================================================
    // Constants
    // =========================================================================

    // Source of truth: backend/app/schemas/assets/scheduled_investment.py → InterestType enum
    let INTEREST_TYPE_OPTIONS = $derived([
        {value: 'SIMPLE', label: `📊 ${$t('assets.schedule.interestTypeSimple')}`},
        {value: 'COMPOUND', label: `📈 ${$t('assets.schedule.interestTypeCompound')}`},
    ]);

    // Source of truth: backend/app/schemas/assets/scheduled_investment.py → DayCountConvention enum
    const DAY_COUNT_OPTIONS = [
        {value: 'ACT/365', label: 'ACT/365'},
        {value: 'ACT/360', label: 'ACT/360'},
        {value: 'ACT/ACT', label: 'ACT/ACT'},
        {value: '30/360', label: '30/360'},
    ];

    // Source of truth: backend/app/schemas/assets/scheduled_investment.py → MaturationFrequency enum
    let MATURATION_FREQ_OPTIONS = $derived([
        {value: 'DAILY', label: `🕐 ${$t('assets.schedule.matFreqDaily')}`},
        {value: 'WEEKLY', label: `📅 ${$t('assets.schedule.matFreqWeekly')}`},
        {value: 'MONTHLY', label: `📆 ${$t('assets.schedule.matFreqMonthly')}`},
        {value: 'QUARTERLY', label: `📊 ${$t('assets.schedule.matFreqQuarterly')}`},
        {value: 'SEMIANNUAL', label: `📈 ${$t('assets.schedule.matFreqSemiannual')}`},
        {value: 'ANNUAL', label: `🗓️ ${$t('assets.schedule.matFreqAnnual')}`},
    ]);

    // =========================================================================
    // Maturation frequency options
    // =========================================================================

    /** Filter maturation frequency options based on period duration (in days). */
    function filteredMaturationOptions(row: ScheduleRow) {
        if (row.isLate) return MATURATION_FREQ_OPTIONS; // late interest: all options
        const days = daysBetween(row.start_date, row.end_date);
        return MATURATION_FREQ_OPTIONS.filter((o) => isMaturationFrequencyValid(o.value, days));
    }

    // =========================================================================
    // State
    // =========================================================================

    let rows: ScheduleRow[] = $state([]);
    let selectedIds: string[] = $state([]);
    /**
     * The payload this component last handed to the parent, serialised.
     *
     * It replaces a boolean that meant "skip the next update, whatever it is". The
     * parent echoes back what it receives, and reloading from that echo would undo
     * the edit that produced it — so an echo does have to be skipped. But a count
     * cannot tell an echo from a genuinely different value, and when the two got out
     * of step the guard ate the wrong one: the update was dropped in silence and the
     * component kept showing the stale schedule, ready to save it back over the new
     * data.
     *
     * There are real ways for them to get out of step. `ProviderAssignmentSection`
     * reassigns `providerParams` from three places, and one of them —
     * `handleProviderChange` — sets it to `null` when the user picks another provider.
     * And this component emits on its own from the `queueMicrotask` below when it
     * mounts on an empty value, arming the guard with no user edit behind it, in time
     * to swallow the real data arriving from a fetch.
     *
     * So the question is answered rather than assumed: skip only what matches what was
     * sent. Same shape as the WAC anti-bounce fix — an identity inferred instead of
     * verified.
     */
    let lastEmitted: string | null = null;

    // Initial Value + Currency + Asset Events state
    let initialValue: number = $state(10000);
    let currencyValue: string = $state('EUR');
    let assetEvents: AssetEventRow[] = $state([]);

    // Global schedule properties (apply to ALL periods)
    let interestType: string = $state('SIMPLE');
    let dayCount: string = $state('ACT/365');

    // Sync from prop (only on external changes)
    $effect(() => {
        // Read value to track reactivity
        const v = value;
        if (lastEmitted !== null && JSON.stringify(v) === lastEmitted) {
            lastEmitted = null;
            return;
        }
        lastEmitted = null;
        rows = deserializeRows(v);
        // initial_value is now a Currency object: {code: string, amount: string|number}
        if (v?.initial_value && typeof v.initial_value === 'object') {
            initialValue = Number(v.initial_value.amount ?? 10000);
            currencyValue = v.initial_value.code ?? 'EUR';
        } else {
            initialValue = v?.initial_value != null ? Number(v.initial_value) : 10000;
            currencyValue = v?.currency ?? 'EUR';
        }
        // Global properties
        interestType = v?.interest_type ?? 'SIMPLE';
        dayCount = v?.day_count ?? 'ACT/365';
        assetEvents = deserializeEvents(v?.asset_events ?? []);

        // Emit initial state if the value prop was empty (ensures providerParams is never null)
        if (!v || Object.keys(v).length === 0) {
            // Use queueMicrotask to avoid emitting during $effect execution
            queueMicrotask(() => emitChange());
        }
    });

    // Modal state
    let showBoundaryModal = $state(false);
    let boundaryModalMode: 'delete' | 'split' = $state('delete');
    let boundaryModalMin = $state('');
    let boundaryModalMax = $state('');
    let boundaryModalDefault = $state('');
    let pendingActionIndex = $state(-1);
    /** Multi-gap modal state */
    interface PendingGap {
        minDate: string;
        maxDate: string;
        defaultDate: string;
        label?: string;
    }
    let pendingBulkGaps: PendingGap[] = $state([]);
    /** The bulk delete waiting for its seam dates. */
    let pendingBulkDeleteData = $state<BulkDeletePlan | null>(null);

    // =========================================================================
    // Derived
    // =========================================================================

    let normalRows = $derived(rows.filter((r) => !r.isLate));
    let lateRow = $derived(rows.find((r) => r.isLate));

    /** All rows for DataTable: normal periods + late interest (only when enabled) */
    let tableData = $derived.by(() => {
        const result: ScheduleRow[] = [...normalRows];
        if (lateRow?.enabled) result.push(lateRow);
        return result;
    });

    let selectedNormalRows = $derived(normalRows.filter((r) => selectedIds.includes(r.id)));

    let selectedNormalIndices = $derived(
        selectedNormalRows
            .map((r) => normalRows.findIndex((p) => p.id === r.id))
            .filter((i) => i >= 0)
            .sort((a, b) => a - b),
    );

    let areSelectedContiguous = $derived(selectedNormalIndices.length >= 2 && areConsecutive(selectedNormalIndices));

    let isFormValid = $derived.by(() => {
        if (normalRows.length === 0) return false;
        for (const p of normalRows) {
            if (p.annual_rate < 0) return false;
            // Require maturation frequency to be set on all periods
            if (!p.maturation_frequency) return false;
        }
        if (lateRow?.enabled) {
            if (lateRow.annual_rate < 0) return false;
            if (lateRow.grace_period_days < 0) return false;
            if (!lateRow.maturation_frequency) return false;
        }
        return true;
    });

    /** Status banner info */
    let statusBanner = $derived.by(() => {
        if (normalRows.length === 0) return {icon: '📅', text: $t('assets.schedule.emptyTitle'), ok: false};
        const first = normalRows[0];
        const last = normalRows[normalRows.length - 1];
        const days = daysBetween(first.start_date, last.end_date);
        let text = `${normalRows.length} ${$t('assets.schedule.periods')}, ${$t('assets.schedule.contiguous')} — ${first.start_date} → ${last.end_date} (${days} ${$t('assets.schedule.days')})`;
        if (lateRow?.enabled) text += ' + late interest';
        return {icon: '✅', text, ok: isFormValid};
    });

    // =========================================================================
    // Serialization
    // =========================================================================

    function deserializeRows(val: Record<string, any>): ScheduleRow[] {
        return deserializeSchedule(val);
    }

    function deserializeEvents(events: any[]): AssetEventRow[] {
        return deserializeEventRows(events, todayISO());
    }

    function emitChange() {
        const payload = schedulePayload(rows, {initialValue, currency: currencyValue, interestType, dayCount}, assetEvents);
        // Remember *what* was sent, so the echo can be recognised rather than counted.
        lastEmitted = JSON.stringify(payload);
        onchange?.(payload);
    }

    // =========================================================================
    // Period operations (the algebra is in ./scheduleOps)
    // =========================================================================

    /** The new periods, the late-interest row after them, sent to the parent. */
    function rebuildAndEmit(periods: ScheduleRow[]): void {
        const late = rows.find((r) => r.isLate);
        rows = [...periods, ...(late ? [late] : [])];
        emitChange();
    }

    function handleRangeChange(rowIndex: number, newStart: string, newEnd: string): void {
        const periods = changePeriodRange(normalRows, rowIndex, newStart, newEnd);
        if (periods) rebuildAndEmit(periods);
    }

    function handleAddPeriod(): void {
        rebuildAndEmit(addPeriod(normalRows, todayISO()));
    }

    /** Open the boundary dialog for one period. */
    function askBoundary(mode: 'delete' | 'split', rowIndex: number, ask: BoundaryAsk): void {
        pendingActionIndex = rowIndex;
        pendingBulkGaps = [];
        pendingBulkDeleteData = null;
        boundaryModalMode = mode;
        boundaryModalMin = ask.minDate;
        boundaryModalMax = ask.maxDate;
        boundaryModalDefault = ask.defaultDate;
        showBoundaryModal = true;
    }

    function handleDelete(rowIndex: number): void {
        if (!normalRows[rowIndex]) return;
        const ask = deletionBoundary(normalRows, rowIndex);
        if (ask) askBoundary('delete', rowIndex, ask);
        else rebuildAndEmit([]);
    }

    function handleSplitRequest(rowIndex: number): void {
        const period = normalRows[rowIndex];
        const ask = period ? splitBoundary(period) : null;
        if (ask) askBoundary('split', rowIndex, ask);
    }

    function handleBoundaryConfirm(boundaryDate: string): void {
        const operation = boundaryModalMode === 'delete' ? deletePeriod : splitPeriod;
        const periods = operation(normalRows, pendingActionIndex, boundaryDate);
        if (periods) rebuildAndEmit(periods);
    }

    function handleMerge(): void {
        if (!areSelectedContiguous) return;
        const periods = mergePeriods(normalRows, selectedNormalIndices);
        selectedIds = [];
        rebuildAndEmit(periods);
    }

    function handleBulkDelete(): void {
        const indices = selectedNormalIndices;
        if (indices.length === 0) return;

        // If all rows selected → empty state, no modal needed
        if (indices.length === normalRows.length) {
            selectedIds = [];
            rebuildAndEmit([]);
            return;
        }

        const plan = planBulkDelete(normalRows, indices);
        // Only the first and last blocks → no seam to choose, no modal
        if (plan.gaps.length === 0) {
            const periods = deletePeriods(normalRows, plan, []);
            selectedIds = [];
            rebuildAndEmit(periods);
            return;
        }

        pendingBulkDeleteData = plan;
        pendingActionIndex = -1;
        boundaryModalMode = 'delete';

        // A single gap uses the single-gap mode of the modal
        if (plan.gaps.length === 1) {
            boundaryModalMin = plan.gaps[0].minDate;
            boundaryModalMax = plan.gaps[0].maxDate;
            boundaryModalDefault = plan.gaps[0].defaultDate;
            pendingBulkGaps = [];
        } else {
            pendingBulkGaps = plan.gaps.map(({minDate, maxDate, defaultDate}, i) => ({minDate, maxDate, defaultDate, label: `Gap ${i + 1}: ${minDate} → ${maxDate}`}));
        }

        showBoundaryModal = true;
    }

    /** The bulk delete, with one seam date per gap. */
    function confirmBulkDelete(boundaryDates: string[]): void {
        if (!pendingBulkDeleteData) return;
        const periods = deletePeriods(normalRows, pendingBulkDeleteData, boundaryDates);
        selectedIds = [];
        pendingBulkDeleteData = null;
        pendingBulkGaps = [];
        rebuildAndEmit(periods);
    }

    // =========================================================================
    // Row Field Handlers
    // =========================================================================

    function updateRow(id: string, field: keyof ScheduleRow, val: any): void {
        rows = rows.map((r) => {
            if (r.id !== id) return r;
            const updated = {...r, [field]: val};
            // Auto-fallback: if date change invalidates current maturation_frequency, clear it
            return (field === 'start_date' || field === 'end_date') && !updated.isLate ? withValidFrequency(updated) : updated;
        });
        emitChange();
    }

    function toggleLateInterest(): void {
        rows = rows.map((r) => {
            if (!r.isLate) return r;
            return {...r, enabled: !r.enabled};
        });
        emitChange();
    }

    // =========================================================================
    // DataTable Configuration
    // =========================================================================

    let columns: ColumnDef<ScheduleRow>[] = $derived([
        {
            id: 'period',
            header: () => $t('assets.schedule.period'),
            headerTooltip: () => $t('assets.schedule.periodHint'),
            type: 'custom',
            sortable: false,
            filterable: false,
            width: 180,
            minWidth: 160,
            cell: (row: ScheduleRow): CellContent => ({
                type: 'custom',
                component: CellDateRange,
                props: {
                    start: row.start_date,
                    end: row.end_date,
                    disabled: disabled || readonly,
                    isLateInterest: row.isLate,
                    graceDays: row.grace_period_days,
                    onchange: (s: string, e: string) => {
                        if (row.isLate) return;
                        const idx = normalRows.findIndex((r) => r.id === row.id);
                        if (idx >= 0) handleRangeChange(idx, s, e);
                    },
                    onGraceDaysChange: (days: number) => {
                        if (row.isLate) updateRow(row.id, 'grace_period_days', days);
                    },
                },
            }),
        },
        {
            id: 'rate',
            header: () => $t('assets.schedule.rate'),
            headerTooltip: () => $t('assets.schedule.rateHint'),
            headerTooltipUrl: '/mkdocs/financial-theory/technical-analysis/synthetic-benchmarks/compound/',
            type: 'custom',
            sortable: false,
            filterable: false,
            width: 90,
            minWidth: 80,
            cell: (row: ScheduleRow): CellContent => ({
                type: 'editable-number',
                value: row.annual_rate,
                step: 0.01,
                min: 0,
                placeholder: '0.00',
                onchange: (v: number | null) => updateRow(row.id, 'annual_rate', v ?? 0),
            }),
        },
        {
            id: 'maturation_frequency',
            header: () => $t('assets.schedule.maturationFrequency'),
            headerTooltip: () => $t('assets.schedule.maturationFrequencyHint'),
            type: 'custom',
            sortable: false,
            filterable: false,
            width: 140,
            minWidth: 120,
            cell: (row: ScheduleRow): CellContent => ({
                type: 'editable-select',
                value: row.maturation_frequency,
                options: filteredMaturationOptions(row),
                onchange: (v: string) => updateRow(row.id, 'maturation_frequency', v),
            }),
        },
        {
            id: 'generate_interest',
            header: () => $t('assets.schedule.generateInterest'),
            headerTooltip: () => $t('assets.schedule.generateInterestHint'),
            type: 'custom',
            sortable: false,
            filterable: false,
            width: 80,
            minWidth: 70,
            cell: (row: ScheduleRow): CellContent => ({
                type: 'editable-checkbox',
                value: row.generate_interest,
                ariaLabel: $t('assets.schedule.generateInterest'),
                onchange: (v: boolean) => updateRow(row.id, 'generate_interest', v),
            }),
        },
    ]);

    // Read-only, a period offers no action, so the table has no actions column (77 SEL-M, Q-SEL-12; as Distribution)
    let rowActions: RowAction<ScheduleRow>[] = $derived(
        disabled || readonly
            ? []
            : [
                  {
                      id: 'split',
                      testid: 'schedule-action-split',
                      icon: Scissors,
                      label: () => $t('assets.schedule.split'),
                      // A period under 2 days says why it cannot be split (77 SEL-M)
                      visible: (row) => !row.isLate,
                      blocked: (row) => (daysBetween(row.start_date, row.end_date) < 2 ? {hint: () => $t('assets.schedule.splitTooShort'), reason: 'too-short'} : null),
                      onClick: (row) => {
                          const idx = normalRows.findIndex((r) => r.id === row.id);
                          if (idx >= 0) handleSplitRequest(idx);
                      },
                  },
                  {
                      id: 'delete',
                      testid: 'schedule-action-delete',
                      icon: X,
                      label: () => $t('common.delete'),
                      variant: 'danger',
                      visible: (row) => !row.isLate,
                      onClick: (row) => {
                          const idx = normalRows.findIndex((r) => r.id === row.id);
                          if (idx >= 0) handleDelete(idx);
                      },
                  },
              ],
    );

    /** Whether the ticked periods follow one another in the schedule, with no period left out between them. */
    function areConsecutiveRows(ticked: ScheduleRow[]): boolean {
        const indices = ticked
            .map((row) => normalRows.findIndex((p) => p.id === row.id))
            .filter((i) => i >= 0)
            .sort((a, b) => a - b);
        return areConsecutive(indices);
    }

    /**
     * The selection bar's actions (77 SEL-D2), each with the number of ticked periods. «Merge» takes two periods at
     * least, and only periods one after the other: otherwise it is off and says why (mock B7). The late-interest row is
     * never ticked (`isRowSelectable`), so both act on the ticked periods, which `selectedIds` mirrors.
     */
    const bulkActions: BulkAction<ScheduleRow>[] = [
        {
            id: 'merge',
            icon: Link2,
            label: () => $t('assets.schedule.merge'),
            minSelection: 2,
            blocked: (rows) => (areConsecutiveRows(rows) ? null : {hint: () => $t('assets.schedule.mergeNotConsecutive'), reason: 'not-consecutive'}),
            onClick: () => handleMerge(),
        },
        {
            id: 'delete',
            icon: Trash2,
            label: () => $t('common.delete'),
            variant: 'danger',
            onClick: () => handleBulkDelete(),
        },
    ];

    function getRowId(row: ScheduleRow): string {
        return row.id;
    }

    function getRowClass(row: ScheduleRow): string {
        if (row.isLate) return 'late-row';
        return '';
    }

    /** The title's text is visually hidden (77 SEL-D2 (a), the bar in its place): only then the icon's tooltip names the section. */
    function titleTextHidden(trigger: HTMLElement): boolean {
        const text = trigger.closest('[data-testid="schedule-title"]')?.querySelector('[data-testid="schedule-title-text"]');
        return !text || text.getBoundingClientRect().width <= 1;
    }

    function handleSelectionChange(ids: string[]) {
        // Exclude late interest from selection
        selectedIds = ids.filter((id) => id !== 'late-interest');
    }

    /** The events table hands the whole list back after every change. */
    function handleEventsChange(events: AssetEventRow[]): void {
        assetEvents = events;
        emitChange();
    }
</script>

<!-- The section head (77 SEL-D2): the title, the table's selection bar, «Add period». The table draws it and hands it the
     bar; with no period it is drawn here with an empty bar. -->
{#snippet head(bar: Snippet)}
    <!-- 77 SEL-D2, designer's option (a): in a narrow head, while rows are ticked, the bar stands in for the title. Its
         text is only visually hidden, so a screen reader finds the same heading; the icon's tooltip shows it (CSS below). -->
    <div class="flex min-h-8 items-center gap-2 flex-wrap" class:selecting={selectedIds.length > 0} data-selecting={selectedIds.length > 0 ? 'true' : 'false'} data-testid="schedule-head">
        <div class="flex items-center gap-2" data-testid="schedule-title">
            <span class="title-tip" data-testid="schedule-title-icon">
                <Tooltip text={$t('assets.schedule.title')} interactiveChild showIf={titleTextHidden}>
                    <CalendarDays size={16} class="text-lf-muted" aria-hidden="true" />
                </Tooltip>
            </span>
            <span class="title-text text-sm font-medium text-lf-secondary" data-testid="schedule-title-text">
                {$t('assets.schedule.title')}
            </span>
        </div>

        <!-- Spacer pushes everything after this to the right -->
        <div class="flex-1"></div>

        {@render bar()}

        <!-- Add Period (right-most) -->
        {#if !readonly && !disabled}
            <Button label={$t('assets.schedule.addPeriod')} icon={Plus} display="auto" hideWordBelow="sm" size="sm" compact data-testid="schedule-add-period" onclick={handleAddPeriod} />
        {/if}
    </div>
{/snippet}

{#snippet noBar()}{/snippet}

<div class="space-y-3" data-testid="schedule-editor">
    <!-- Initial Value + Currency + Global settings (responsive 2×2 grid) -->
    <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <!-- Row 1: Initial Value + Currency -->
        <div class="flex items-end gap-2">
            <div class="flex-1 min-w-0">
                <label for="initial-value" class="block text-xs font-medium text-lf-muted mb-1">
                    💰 {$t('assets.schedule.initialValue')}
                </label>
                <input
                    id="initial-value"
                    type="number"
                    data-testid="schedule-initial-value"
                    use:numericArrows
                    min="0"
                    step="100"
                    value={initialValue}
                    oninput={(e) => {
                        const raw = e.currentTarget.value;
                        initialValue = raw === '' ? 0 : Number(raw);
                        emitChange();
                    }}
                    disabled={disabled || readonly}
                    class="w-full px-3 py-2 text-sm border border-lf-input hover:border-lf-input-hover rounded-lg
                           bg-lf-field text-lf-primary
                           focus:outline-none focus:ring-2 focus:ring-lf-focus/50
                           disabled:opacity-50"
                />
            </div>
            <div class="w-44 shrink-0">
                <span class="block text-xs font-medium text-lf-muted mb-1">
                    💱 {$t('assets.schedule.currency')}
                </span>
                <CurrencySearchSelect
                    bind:value={currencyValue}
                    disabled={disabled || readonly}
                    compact={true}
                    onchange={(v) => {
                        currencyValue = v;
                        emitChange();
                    }}
                />
            </div>
        </div>
        <!-- Row 2: Interest Type + Day Count -->
        <div class="flex items-end gap-2">
            <div class="flex-1 min-w-0">
                <div class="flex items-center gap-1 mb-1">
                    <span class="text-xs font-medium text-lf-muted">
                        📐 <ExplainLabel text={$t('assets.schedule.interestType')} help={$t('assets.schedule.interestTypeTooltip')} guideHref="/mkdocs/user/assets/providers/scheduled-investment/#how-value-is-calculated" />
                    </span>
                </div>
                <SimpleSelect
                    bind:value={interestType}
                    options={INTEREST_TYPE_OPTIONS}
                    disabled={disabled || readonly}
                    onchange={(v) => {
                        interestType = v;
                        emitChange();
                    }}
                />
            </div>
            <div class="flex-1 min-w-0">
                <div class="flex items-center gap-1 mb-1">
                    <span class="text-xs font-medium text-lf-muted">
                        📆 <ExplainLabel text={$t('assets.schedule.dayCount')} help={$t('assets.schedule.dayCountTooltip')} guideHref="/mkdocs/user/assets/providers/scheduled-investment/#interest-schedule-editor" />
                    </span>
                </div>
                <SimpleSelect
                    bind:value={dayCount}
                    options={DAY_COUNT_OPTIONS}
                    disabled={disabled || readonly}
                    onchange={(v) => {
                        dayCount = v;
                        emitChange();
                    }}
                />
            </div>
        </div>
    </div>

    <!-- DataTable or Empty State -->
    {#if normalRows.length === 0 && (!lateRow || !lateRow.enabled)}
        {@render head(noBar)}
        <!-- Empty state -->
        <div class="p-8 border border-dashed border-lf-subtle rounded-xl text-center space-y-3" data-testid="schedule-empty">
            <div class="text-3xl">📅</div>
            <div class="text-sm text-lf-muted">
                {$t('assets.schedule.emptyTitle')}
            </div>
            <p class="text-xs text-lf-muted">
                {$t('assets.schedule.emptyHint')}
            </p>
            {#if !readonly && !disabled}
                <Button label={$t('assets.schedule.addFirstPeriod')} icon={Plus} variant="primary" data-testid="schedule-add-first-period" onclick={handleAddPeriod} />
            {/if}
        </div>
    {:else}
        <DataTable
            data={tableData}
            {columns}
            {getRowId}
            storageKey="schedule-editor"
            enableSelection={!readonly && !disabled}
            selectionMode="multi"
            onSelectionChange={handleSelectionChange}
            {bulkActions}
            selectionPanel={true}
            selectionHead={head}
            enableActions={!readonly && !disabled}
            {rowActions}
            enableSorting={false}
            enableColumnFilters={false}
            enableColumnResize={true}
            enableColumnVisibility={false}
            enablePagination={false}
            {getRowClass}
            tableLayout="auto"
            isRowSelectable={(row) => !row.isLate}
        />
    {/if}

    <!-- Late interest toggle + interest type (always visible if lateRow exists and there are normal periods) -->
    {#if lateRow && normalRows.length > 0}
        <div class="flex items-center justify-end gap-2 text-xs text-lf-muted">
            {#if lateRow.enabled}
                <div class="w-36">
                    <SimpleSelect value={lateRow.lateInterestType} options={INTEREST_TYPE_OPTIONS} disabled={disabled || readonly} compact={true} onchange={(v) => updateRow('late-interest', 'lateInterestType', v)} />
                </div>
            {/if}
            <span>⚡ {$t('assets.schedule.lateInterest')}</span>
            <Switch size="sm" semantics="pressed" testId="schedule-late-toggle" data-state={lateRow.enabled ? 'on' : 'off'} checked={lateRow.enabled} onchange={toggleLateInterest} disabled={disabled || readonly} label={$t('assets.schedule.lateInterest')} />
        </div>
    {/if}

    <ScheduleEventsTable events={assetEvents} currency={currencyValue} {initialValue} {disabled} {readonly} onchange={handleEventsChange} />

    <!-- Status banner -->
    <div class="flex items-center gap-2 text-xs {statusBanner.ok ? 'text-lf-success' : 'text-lf-muted'}" data-testid="schedule-status" data-valid={statusBanner.ok ? 'true' : 'false'}>
        <span>{statusBanner.icon}</span>
        <span>{statusBanner.text}</span>
    </div>
</div>

<!-- Boundary Date Modal -->
<BoundaryDateModal
    bind:open={showBoundaryModal}
    mode={boundaryModalMode}
    minDate={boundaryModalMin}
    maxDate={boundaryModalMax}
    defaultDate={boundaryModalDefault}
    gaps={pendingBulkGaps}
    onconfirm={(bd) => {
        if (pendingBulkDeleteData) {
            confirmBulkDelete([bd]);
        } else {
            handleBoundaryConfirm(bd);
        }
    }}
    onconfirmMulti={confirmBulkDelete}
    oncancel={() => {
        showBoundaryModal = false;
        pendingBulkDeleteData = null;
        pendingBulkGaps = [];
    }}
/>

<style>
    /* 77 SEL-D2 (a): while rows are ticked, the title's text gives its place to the bar. Below 30rem of head (the
       `dt-head` container of the selection panel) the title, the compact bar and «+» do not fit one line: measured
       322 px against a head of 259 px at 390, in Italian; the text's room comes back from 509 px (the head at 640). */
    @container dt-head (max-width: 29.98rem) {
        .selecting .title-text {
            position: absolute;
            width: 1px;
            height: 1px;
            margin: -1px;
            padding: 0;
            overflow: hidden;
            clip: rect(0 0 0 0);
            border: 0;
            white-space: nowrap;
        }
    }

    :global(.late-row) {
        border-top: 2px dashed var(--lf-border-subtle);
    }
</style>
