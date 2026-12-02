<script lang="ts">
    import {untrack} from 'svelte';
    import {Activity, ArrowLeftRight, CalendarClock, CircleHelp, Compass, FileText, Landmark, LayoutDashboard, ListOrdered, LoaderCircle, Newspaper, Scale, Shield, TrendingUp, Wallet} from 'lucide-svelte';

    import Tooltip from '$lib/components/ui/feedback/Tooltip.svelte';
    import SimpleSelect from '$lib/components/ui/select/SimpleSelect.svelte';
    import type {SelectOption} from '$lib/components/ui/select/types';

    import type {AiExportStep, PreparedAiExport} from './aiExportClipboard';
    import {findCompatibleAiExportSelection, selectionsForDomain, type AiExportCatalogCompatibilityResult} from './catalog/compatibility';
    import type {AiExportDetailLevel, AiExportDomain, AiExportSelectionId, AiExportSelectionKind} from './catalog/shared';
    import {AI_EXPORT_DETAIL_LEVELS, resolveDefaultDetailLevel} from './catalog/shared';
    import {numericArrows} from '$lib/actions/numericArrows';
    import {
        AI_EXPORT_PERIOD_PRESETS,
        AI_EXPORT_PERIOD_UNITS,
        aiExportOptionsFingerprint,
        estimateAiExportTokenSeverity,
        normalizeAiExportPeriod,
        normalizeAiExportUserNotes,
        reconcileAiExportOptions,
        formatAiExportByteSize,
        formatAiExportTokenCount,
        type AiExportOptionsPanelLabels,
        type AiExportOptionsSelection,
        type AiExportPeriodPreset,
        type AiExportPeriodUnit,
    } from './aiExportOptions';

    interface Props {
        domain: AiExportDomain;
        compatibility: AiExportCatalogCompatibilityResult;
        initialOptions: AiExportOptionsSelection;
        initialUserNotes?: string;
        responseLanguage: AiExportOptionsSelection['responseLanguage'];
        pending?: PreparedAiExport;
        /** The copy was refused and the text of `pending` waits for the user's press. */
        copyRefused?: boolean;
        /** What the client is doing while it prepares; none: the button alone says so. */
        step?: AiExportStep;
        disabled?: boolean;
        loading?: boolean;
        locale: string;
        labels: AiExportOptionsPanelLabels;
        onprepare: (options: AiExportOptionsSelection) => void;
        oncopyanyway: () => void;
        onusecompact: (options: AiExportOptionsSelection) => void;
        ondraftchange?: (options: AiExportOptionsSelection, userNotesDraft: string) => void;
    }

    let {domain, compatibility, initialOptions, initialUserNotes, responseLanguage, pending, copyRefused = false, step, disabled = false, loading = false, locale, labels, onprepare, oncopyanyway, onusecompact, ondraftchange}: Props = $props();

    const componentId = $props.id();
    const selectionKinds = ['dataset', 'analysis'] as const;
    const notesId = `${componentId}-notes`;
    const iconComponents = {
        activity: Activity,
        'arrow-left-right': ArrowLeftRight,
        'calendar-clock': CalendarClock,
        landmark: Landmark,
        'layout-dashboard': LayoutDashboard,
        'list-ordered': ListOrdered,
        newspaper: Newspaper,
        scale: Scale,
        shield: Shield,
        compass: Compass,
        'trending-up': TrendingUp,
        wallet: Wallet,
    } as const;
    const initial = untrack(() => reconcileAiExportOptions(compatibility, domain, initialOptions));
    let selectionKind = $state<AiExportSelectionKind>(initial.selectionKind);
    let selectionId = $state<AiExportSelectionId>(initial.selectionId);
    let detailLevel = $state<AiExportDetailLevel>(initial.detailLevel);
    let periodPreset = $state<AiExportPeriodPreset>(initial.period.preset);
    let customAmount = $state(initial.period.customAmount);
    let customUnit = $state<AiExportPeriodUnit>(initial.period.customUnit);
    let userNotes = $state(untrack(() => initialUserNotes ?? initialOptions.userNotes ?? ''));

    let selections = $derived(selectionsForDomain(compatibility, domain, selectionKind));
    let selectionOptions = $derived<SelectOption[]>(
        selections.map((selection) => ({
            value: selection.id,
            label: labels.selectionLabels[selection.id] ?? selection.id,
            searchText: labels.selectionDescriptions[selection.id] ?? '',
            icon: selection.entry.icon,
        })),
    );
    let selected = $derived(findCompatibleAiExportSelection(compatibility, selectionKind, selectionId));
    let currentOptions = $derived<AiExportOptionsSelection>(
        reconcileAiExportOptions(compatibility, domain, {
            selectionKind,
            selectionId,
            detailLevel,
            period: normalizeAiExportPeriod({preset: periodPreset, customAmount, customUnit}),
            responseLanguage,
            userNotes: selected?.entry.kind === 'analysis' && selected.entry.supports_user_notes ? normalizeAiExportUserNotes(selectionKind, userNotes) : undefined,
        }),
    );
    let controlsDisabled = $derived(disabled || loading);
    let severity = $derived(pending ? estimateAiExportTokenSeverity(pending.stats.finalPrompt.estimatedTokens) : null);
    let warningVisible = $derived(pending !== undefined && severity !== null && severity !== 'normal');

    $effect(() => {
        const domainSelections = selections;
        if (!domainSelections.some((selection) => selection.id === selectionId)) {
            const fallback = domainSelections[0];
            if (fallback) {
                selectionId = fallback.id;
                detailLevel = resolveDefaultDetailLevel(fallback.supportedDetailLevels);
            }
        }
    });

    $effect(() => {
        const option = selected;
        if (option && !option.supportedDetailLevels.includes(detailLevel)) detailLevel = option.supportedDetailLevels[0];
    });

    $effect(() => {
        const draft = currentOptions;
        const notesDraft = userNotes;
        untrack(() => ondraftchange?.(draft, notesDraft));
    });

    function setCategory(kind: AiExportSelectionKind) {
        selectionKind = kind;
        const first = selectionsForDomain(compatibility, domain, kind)[0];
        if (first) {
            selectionId = first.id;
            detailLevel = resolveDefaultDetailLevel(first.supportedDetailLevels);
        }
    }

    function handleSelection(value: string) {
        const match = selections.find((selection) => selection.id === value);
        if (match) selectionId = match.id;
    }

    function isAiExportIconName(value: string): value is keyof typeof iconComponents {
        return value in iconComponents;
    }

    function getSelectionIcon(icon: string | undefined) {
        return icon && isAiExportIconName(icon) ? iconComponents[icon] : FileText;
    }

    function isPeriodPreset(value: string): value is AiExportPeriodPreset {
        return AI_EXPORT_PERIOD_PRESETS.includes(value as AiExportPeriodPreset);
    }

    function isPeriodUnit(value: string): value is AiExportPeriodUnit {
        return AI_EXPORT_PERIOD_UNITS.includes(value as AiExportPeriodUnit);
    }

    function severityClasses(value: 'normal' | 'warning' | 'large'): string {
        if (value === 'large') return 'text-lf-danger-on-soft bg-lf-danger-soft';
        if (value === 'warning') return 'text-lf-warning-on-soft bg-lf-warning-soft';
        return 'text-lf-success-on-soft bg-lf-success-soft';
    }

    function submit(event: SubmitEvent) {
        event.preventDefault();
        if (!controlsDisabled && selected) onprepare(currentOptions);
    }
</script>

<form class="flex flex-col gap-4 p-4 text-lf-primary" onsubmit={submit} data-testid="ai-export-options-panel">
    <fieldset class="flex flex-col gap-2">
        <legend class="text-xs font-semibold text-lf-secondary">{labels.categoryLabel}</legend>
        <div class="grid grid-cols-2 gap-1 rounded-lg bg-lf-panel p-1">
            {#each selectionKinds as kind}
                <button
                    type="button"
                    disabled={controlsDisabled}
                    aria-pressed={selectionKind === kind}
                    class="rounded-md px-2 py-1.5 text-xs font-medium transition-colors {selectionKind === kind ? 'bg-lf-card text-lf-ai shadow-sm' : 'text-lf-secondary'}"
                    onclick={() => setCategory(kind)}
                    data-testid={`ai-export-category-${kind}`}
                >
                    {labels.categoryLabels[kind]}
                </button>
            {/each}
        </div>
        <p class="text-[11px] leading-4 text-lf-muted" data-testid="ai-export-category-help">{labels.categoryHelp[selectionKind]}</p>
    </fieldset>

    <div class="flex flex-col gap-1.5">
        <span class="text-xs font-semibold text-lf-secondary">{labels.selectionLabel}</span>
        <SimpleSelect
            value={selectionId}
            options={selectionOptions}
            disabled={controlsDisabled}
            dropdownPosition="auto"
            testId="ai-export-selection"
            ariaLabel={labels.selectionLabel}
            optionTestId={(option) => `ai-export-selection-option-${option.value}`}
            onchange={handleSelection}
            matchTriggerWidth
        >
            {#snippet selectedItem(option)}
                {@const SelectionIcon = getSelectionIcon(option.icon)}
                <span class="flex min-w-0 flex-1 items-center gap-2.5">
                    <SelectionIcon class="shrink-0 text-lf-ai" size={18} aria-hidden="true" data-testid="ai-export-selection-selected-icon" />
                    <span class="min-w-0 flex-1">
                        <span class="block truncate font-medium">{option.label}</span>
                        <span class="block truncate text-[11px] text-lf-muted">{option.searchText}</span>
                    </span>
                </span>
            {/snippet}
            {#snippet item(option)}
                {@const SelectionIcon = getSelectionIcon(option.icon)}
                <span class="flex min-w-0 items-start gap-2.5 whitespace-normal">
                    <SelectionIcon class="mt-0.5 shrink-0 text-lf-ai" size={18} aria-hidden="true" data-testid={`ai-export-selection-option-${option.value}-icon`} />
                    <span class="min-w-0 flex-1">
                        <span class="block font-medium">{option.label}</span>
                        <span class="block whitespace-normal break-words text-xs leading-4 text-lf-muted" data-testid={`ai-export-selection-option-${option.value}-description`}>{option.searchText}</span>
                    </span>
                </span>
            {/snippet}
        </SimpleSelect>
    </div>

    <fieldset class="flex flex-col gap-2">
        <legend class="text-xs font-semibold text-lf-secondary">{labels.detailLevelLabel}</legend>
        <div class="grid grid-cols-3 gap-1 rounded-lg bg-lf-panel p-1">
            {#each AI_EXPORT_DETAIL_LEVELS as detail}
                <div class="relative">
                    <button
                        type="button"
                        disabled={controlsDisabled || !selected?.supportedDetailLevels.includes(detail)}
                        aria-pressed={detailLevel === detail}
                        class="w-full rounded-md py-1.5 pr-6 pl-2 text-xs font-medium {detailLevel === detail ? 'bg-lf-card text-lf-ai shadow-sm' : 'text-lf-secondary'}"
                        onclick={() => (detailLevel = detail)}
                        data-testid={`ai-export-detail-${detail}`}
                    >
                        {labels.detailLevelLabels[detail]}
                    </button>
                    <span class="absolute top-1/2 right-1 -translate-y-1/2">
                        <Tooltip text={labels.detailLevelHelp[detail]} position="right" maxWidth="320px" interactiveChild>
                            <button type="button" aria-label={`${labels.detailLevelLabels[detail]}: ${labels.detailLevelHelp[detail]}`} class="rounded-sm p-0.5 text-lf-muted" data-testid={`ai-export-detail-help-${detail}`}>
                                <CircleHelp size={13} aria-hidden="true" />
                            </button>
                        </Tooltip>
                    </span>
                </div>
            {/each}
        </div>
    </fieldset>

    <fieldset class="flex flex-col gap-2">
        <div class="flex items-center gap-1.5">
            <legend class="text-xs font-semibold text-lf-secondary">{labels.periodLabel}</legend>
            <Tooltip text={labels.periodHelp} position="right" maxWidth="320px" interactiveChild>
                <button type="button" aria-label={`${labels.periodLabel}: ${labels.periodHelp}`} class="rounded-sm p-0.5 text-lf-muted" data-testid="ai-export-period-help"><CircleHelp size={13} /></button>
            </Tooltip>
        </div>
        <div class="flex min-w-0 items-center gap-1 rounded-lg bg-lf-panel p-1">
            {#each AI_EXPORT_PERIOD_PRESETS.filter((preset) => preset !== 'custom') as preset}
                <button
                    type="button"
                    disabled={controlsDisabled}
                    aria-pressed={periodPreset === preset}
                    class="min-w-0 flex-1 rounded-md px-1 py-1.5 text-xs font-medium {periodPreset === preset ? 'bg-lf-card text-lf-ai shadow-sm' : 'text-lf-secondary'}"
                    onclick={() => isPeriodPreset(preset) && (periodPreset = preset)}
                    data-testid={`ai-export-period-${preset}`}>{labels.periodPresetLabels[preset]}</button
                >
            {/each}
            {#if periodPreset === 'custom'}
                <div class="inline-flex shrink-0 items-center gap-0.5 rounded-md border border-lf-ai-line bg-lf-ai-soft px-1.5 py-0.5" data-testid="ai-export-period-custom">
                    <input type="number" use:numericArrows min="1" max="999" step="1" bind:value={customAmount} disabled={controlsDisabled} class="w-8 appearance-none bg-transparent text-center text-xs outline-none" data-testid="ai-export-period-custom-amount" />
                    <SimpleSelect
                        value={customUnit}
                        options={AI_EXPORT_PERIOD_UNITS.map((unit) => ({value: unit, label: labels.periodUnitShortLabels[unit], searchText: labels.periodUnitLabels[unit]}))}
                        disabled={controlsDisabled}
                        onchange={(value) => isPeriodUnit(value) && (customUnit = value)}
                        compact
                        showChevron={false}
                        testId="ai-export-period-custom-unit"
                        ariaLabel={labels.periodPresetLabels.custom}
                    />
                </div>
            {:else}
                <button type="button" disabled={controlsDisabled} class="min-w-0 flex-1 rounded-md px-1 py-1.5 text-xs font-medium text-lf-secondary" onclick={() => (periodPreset = 'custom')} data-testid="ai-export-period-custom">{labels.periodPresetLabels.custom}</button>
            {/if}
        </div>
    </fieldset>

    {#if selectionKind === 'analysis' && selected?.entry.kind === 'analysis' && selected.entry.supports_user_notes}
        <div class="flex flex-col gap-1.5">
            <label for={notesId} class="text-xs font-semibold text-lf-secondary">{labels.userNotesLabel}</label>
            <textarea
                id={notesId}
                bind:value={userNotes}
                disabled={controlsDisabled}
                placeholder={labels.userNotesPlaceholder}
                rows="3"
                class="w-full resize-y rounded-lg border border-lf-input bg-lf-field px-3 py-2 text-sm text-lf-primary placeholder:text-lf-placeholder hover:border-lf-input-hover"
                data-testid="ai-export-user-notes"
            ></textarea>
        </div>
    {/if}

    {#if pending && severity}
        <section class="rounded-lg border border-lf-subtle p-3" aria-live="polite" data-testid="ai-export-payload-stats">
            <h3 class="text-xs font-semibold">{labels.payloadStatsLabel}</h3>
            <p class="mt-1 text-[11px] leading-4 text-lf-muted">{labels.payloadStatsHelp}</p>
            <p class="mt-2 text-sm font-semibold" data-testid="ai-export-final-size">
                {formatAiExportTokenCount(pending.stats.finalPrompt.estimatedTokens, locale, labels.tokenUnitLabel)}
                <span class="whitespace-nowrap">(<span aria-hidden="true">💾</span> {formatAiExportByteSize(pending.stats.finalPrompt.byteCountUtf8, locale)})</span>
            </p>
            <p class="mt-2 rounded-md px-2 py-1 text-xs font-medium {severityClasses(severity)}" data-testid="ai-export-token-severity">{labels.tokenSeverityLabels[severity]}</p>
            {#if copyRefused}
                <button type="button" class="mt-2 w-full rounded-md bg-lf-ai px-2 py-1.5 text-xs font-semibold text-lf-on-ai disabled:opacity-50" disabled={controlsDisabled} onclick={oncopyanyway} data-testid="ai-export-copy-ready">{labels.copyReadyLabel}</button>
            {:else if warningVisible}
                <div class="mt-2 flex gap-2">
                    {#if currentOptions.detailLevel !== 'compact'}
                        <button type="button" class="flex-1 rounded-md border px-2 py-1.5 text-xs font-semibold" onclick={() => onusecompact({...currentOptions, detailLevel: 'compact'})} data-testid="ai-export-use-compact">{labels.useCompactLabel}</button>
                    {/if}
                    <button type="button" class="flex-1 rounded-md bg-lf-ai px-2 py-1.5 text-xs font-semibold text-lf-on-ai" onclick={oncopyanyway} data-testid="ai-export-copy-anyway">{labels.copyAnywayLabel}</button>
                </div>
            {/if}
        </section>
    {/if}

    {#if loading && step}
        <!-- The client's real steps as text (TL 25/11); the server reports none finer, so the bar only moves: no percentage. -->
        <div class="flex flex-col gap-1" data-testid="ai-export-progress" data-step={step}>
            <p class="text-xs text-lf-muted" role="status">{labels.stepLabels[step]}</p>
            <div class="h-1.5 w-full overflow-hidden rounded-full bg-lf-neutral" role="progressbar" aria-label={labels.progressLabel}>
                <div class="ai-export-bar h-full rounded-full bg-lf-ai"></div>
            </div>
        </div>
    {/if}

    <!-- While the export is prepared the button says so and turns: the menu icon already did (D2, 07/11/2026); `aria-busy` is the signal a
         test and a screen reader read, the spinner is for the eye. -->
    <button type="submit" disabled={controlsDisabled || !selected} aria-busy={loading} class="flex items-center justify-center gap-2 rounded-lg bg-lf-ai px-4 py-2 text-sm font-semibold text-lf-on-ai disabled:opacity-50" data-testid="ai-export-copy-button">
        {#if loading}<LoaderCircle size={14} class="animate-spin" data-testid="ai-export-copy-spinner" aria-hidden="true" />{/if}
        {loading ? labels.preparingLabel : labels.prepareLabel}
    </button>
</form>

<style>
    /* The client reports steps, never a share of the work: a segment slides along the track; still when motion is reduced. */
    @keyframes ai-export-bar-slide {
        from {
            transform: translateX(-100%);
        }
        to {
            transform: translateX(250%);
        }
    }
    .ai-export-bar {
        width: 40%;
    }
    @media (prefers-reduced-motion: no-preference) {
        .ai-export-bar {
            animation: ai-export-bar-slide 1.4s ease-in-out infinite;
        }
    }
</style>
