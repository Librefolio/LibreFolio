<!--
  ChartSignalsSection — Extracted signal overlay management section.

  Contains the 3 categorized dropdowns (Indicators, Comparison, Benchmarks),
  OrderableList of configured signals with parameters, and style popovers.

  Used by: ChartSettingsModal (in ModalBase) and FX detail page (inline foldable panel).
  Pure component: receives signal configs, emits changes via callbacks.

  Uses Svelte 5 runes.
-->
<script lang="ts">
    import {onMount} from 'svelte';
    import {ArrowLeftRight, Coins, ExternalLink, Info, Loader2, RotateCw, Trash2, AlertTriangle} from 'lucide-svelte';
    import {_ as t} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import Tooltip from '$lib/components/ui/feedback/Tooltip.svelte';
    import ExplainLabel from '$lib/components/ui/feedback/ExplainLabel.svelte';
    import DocsLink from '$lib/components/ui/DocsLink.svelte';
    import OrderableList from '$lib/components/ui/OrderableList.svelte';
    import SimpleSelect from '$lib/components/ui/select/SimpleSelect.svelte';
    import SearchSelect from '$lib/components/ui/select/SearchSelect.svelte';
    import AssetPickerPanel from '$lib/components/ui/select/AssetPickerPanel.svelte';
    import {assetStoreVersion, ensureAssetsLoaded, getAssetInfo} from '$lib/stores/reference/assetStore';
    import {ensureTypesLoaded, getEventTypeEmoji, typesVersion} from '$lib/features/transactions/transactionTypeStore';
    import type {PickerAsset, PickerVerdict} from '$lib/components/ui/select/assetPicker';
    import SignalStyleEditor from './SignalStyleEditor.svelte';
    import {drawnSignalColour, drawnSignalStyle} from '$lib/features/signals/signalColour';
    import SignalParamControl from './SignalParamControl.svelte';
    import SignalVisualLegend from './SignalVisualLegend.svelte';
    import SignalTreeSelect, {type SignalTreeGroup} from './SignalTreeSelect.svelte';
    import {getCurrencyInfo} from '$lib/stores/reference/currencyStore';
    import {createSignalConfig, getRegisteredSignalTypes, getSignalProblemSeverity, type SignalConfig, type SignalDefinition, type SignalIndicatorGroup, type SignalInputField, type SignalParamDescriptor, type SignalProblem, type SignalProblemSeverity, type SignalStyle} from '$lib/features/signals';
    import {problemTranslator} from '$lib/features/signals/pageSignalHelpers';
    import {clearComparisonAssetRuntimeParams} from '$lib/features/signals/loadComparisonData';
    import {fxIssueSentence, isFxIssue} from '$lib/features/signals/fxIssue';
    import {humanizeKey} from '$lib/utils/text';
    import {translateOr} from '$lib/utils/core/translateOr';
    import {INPUT_FIELD_ORDER, formatSignalProblem, getParamNumber, getParamString} from './chartSignalsHelpers';

    import {numericArrows} from '$lib/actions/numericArrows';
    // =========================================================================
    // Types
    // =========================================================================

    export interface SignalDataSummary {
        pointCount: number;
        eventCounts: Record<string, number>;
        firstDate: string | null;
        /** First day of the signal's input (backend signals, `getSignalInputFirstDate`): no gap warning when it is on or before the range's start. */
        inputFirstDate?: string | null;
        problem?: SignalProblem;
        comparisonStatusAuthoritative?: boolean;
    }

    // =========================================================================
    // Props
    // =========================================================================

    interface Props {
        /** Current signal configurations (bindable) */
        signals?: SignalConfig[];
        /** Definitions available in the current Asset/FX domain. */
        definitions?: SignalDefinition[];
        /** Optional subset shown/editable in this rendering context. */
        allowedSignalTypes?: string[];
        /** Explicit catalog/request error shown without hiding local signals. */
        backendError?: string | null;
        /** Retry callback for backend signal loading. */
        onretrybackend?: () => void;
        /** True while a backend signal request is in flight. Suppresses the
         *  transient per-card error state (a summary computed from data that
         *  simply hasn't arrived yet) and shows a spinner instead — the red
         *  flash between "requested" and "answered" was read as a failure. */
        signalsLoading?: boolean;
        /** Available FX pairs for FxPairSignal (slug format: 'EUR-GBP') */
        availablePairs?: string[];
        /** Available assets for AssetComparisonSignal */
        availableAssets?: Array<{id: number; display_name: string; icon_url?: string | null; asset_type?: string | null; currency?: string | null; is_benchmark?: boolean}>;
        /** Slug of the main chart pair (for crown emoji in dropdown) */
        mainPairSlug?: string;
        /** Called when signals change */
        onchange?: (signals: SignalConfig[]) => void;
        /** Called when user clicks Sync on an FxPair signal */
        onsyncpair?: (slug: string) => void;
        /** Called when user clicks Detail on an FxPair signal */
        ondetailpair?: (slug: string) => void;
        /** Called when user clicks Sync on an AssetComparison signal */
        onsyncasset?: (assetId: number) => void;
        /** Page-owned comparison Asset sync state, preserved across panel remounts. */
        syncingAssetIds?: ReadonlySet<number>;
        /** Called when user clicks Detail on an AssetComparison signal */
        ondetailasset?: (assetId: number) => void;
        /** Data summaries per signal id (point count, event counts, first date) */
        signalSummaries?: Map<string, SignalDataSummary>;
        /** Current chart date range start (for "data missing before" warning) */
        dateStart?: string;
        /** Current display currency (for FX pair status on comparison signals) */
        displayCurrency?: string;
        /** All configured FX pair slugs (for FX pair existence check) */
        configuredFxSlugs?: string[];
        /** Called when user clicks "Create FX pair" on a comparison signal */
        oncreatefxpair?: (slug: string) => void;
        /** Called when user clicks "Sync FX pair" on a comparison signal */
        onsyncfxpair?: (slug: string) => void;
    }

    let {
        signals = $bindable([]),
        definitions,
        allowedSignalTypes,
        backendError = null,
        onretrybackend,
        signalsLoading = false,
        availablePairs = [],
        availableAssets = [],
        mainPairSlug = '',
        onchange,
        onsyncpair,
        ondetailpair,
        onsyncasset,
        syncingAssetIds = new Set<number>(),
        ondetailasset,
        signalSummaries = new Map(),
        dateStart = '',
        displayCurrency = '',
        configuredFxSlugs = [],
        oncreatefxpair,
        onsyncfxpair,
    }: Props = $props();

    // =========================================================================
    // Signal types from registry
    // =========================================================================

    let allowedSignalTypeSet = $derived(allowedSignalTypes ? new Set(allowedSignalTypes) : null);
    let signalTypes = $derived((definitions ?? getRegisteredSignalTypes()).filter((definition) => allowedSignalTypeSet === null || allowedSignalTypeSet.has(definition.type)));
    let visibleSignals = $derived(signals.filter((signal) => allowedSignalTypeSet === null || allowedSignalTypeSet.has(signal.signalType)));

    function getSignalName(definition: SignalDefinition): string {
        if (!definition.displayNameKey) return definition.displayName;
        return translateOr($t, definition.displayNameKey, definition.displayName);
    }

    function translatedValue(key: string | undefined): string {
        if (!key) return '';
        const value = $t(key);
        return value !== key ? value : '';
    }

    /** A local signal's parameter name: `chartSettings.params.<key>` when it exists, else its `label`, itself a key
     *  or a plain word (as `SignalParamControl` does for the backend signals). */
    function localParamLabel(desc: SignalParamDescriptor): string {
        return translatedValue(`chartSettings.params.${desc.key}`) || (desc.label.includes('.') ? translatedValue(desc.label) : '') || desc.label;
    }

    function getSignalSubtitle(definition: SignalDefinition): string {
        if (definition.source === 'backend') return translatedValue(definition.descriptionKey);
        const fullKey = definition.displayNameKey ? `${definition.displayNameKey}Full` : undefined;
        return translatedValue(fullKey) || translatedValue(definition.descriptionKey);
    }

    function getSignalFullName(signalType: string): string {
        const definition = getSignalTypeInfo(signalType);
        return definition ? getSignalSubtitle(definition) : '';
    }

    function getSignalDesc(signalType: string): string {
        const definition = getSignalTypeInfo(signalType);
        return translatedValue(definition?.descriptionKey) || getSignalFullName(signalType);
    }

    function getSignalTypeInfo(signalType: string): SignalDefinition | undefined {
        return signalTypes.find((t) => t.type === signalType);
    }

    function signalFieldLabel(field: SignalInputField): string {
        return $t(`signals.dataFields.${field}`);
    }

    function signalParamAffectsLabel(definition: SignalDefinition, descriptor: SignalParamDescriptor): string {
        if (!descriptor.affectsOutputs?.length) return '';
        return descriptor.affectsOutputs
            .map((outputKey) => {
                const component = definition.visualComponents?.find((item) => item.key === outputKey);
                return component ? translatedValue(component.labelKey) || humanizeKey(component.key) : humanizeKey(outputKey);
            })
            .join(' · ');
    }

    // Adapts the i18n store to the injected translator the pure formatter expects.
    /** The card's sentence for a failed conversion: the missing rate the load found (`_conversionError`, an `fx_issues` entry), worded here. */
    function conversionErrorMessage(value: unknown): string {
        if (isFxIssue(value)) {
            const sentence = fxIssueSentence(value);
            return translateProblem(sentence.key, sentence.values);
        }
        return $t('chartSettings.conversionFailed');
    }

    function translateProblem(key: string, values?: Record<string, string | number>): string {
        return problemTranslator($t)(key, values);
    }

    interface SignalIssue {
        message: string;
        severity: SignalProblemSeverity;
        code?: SignalProblem['code'];
    }

    function getSignalIssue(signal: SignalConfig): SignalIssue | null {
        // While a request is in flight the summary is necessarily stale/empty —
        // showing "no data" or a problem then is a false red flash. The card
        // shows a spinner instead (see markup below).
        if (signalsLoading) return null;
        const summary = signalSummaries.get(signal.id);
        if (summary?.problem) {
            return {
                message: formatSignalProblem(summary.problem, translateProblem, signalFieldLabel),
                severity: getSignalProblemSeverity(summary.problem),
                code: summary.problem.code,
            };
        }
        if (signal.signalType === 'asset-comparison' && signal.params._conversionFailed && !summary?.comparisonStatusAuthoritative) {
            return {
                message: conversionErrorMessage(signal.params._conversionError),
                severity: 'error',
            };
        }
        if (summary && summary.pointCount === 0) {
            return {
                message: $t('chartSettings.noDataAvailable'),
                severity: 'error',
            };
        }
        const inputCoversStart = !!summary?.inputFirstDate && !!dateStart && summary.inputFirstDate <= dateStart;
        if (summary?.firstDate && dateStart && summary.firstDate > dateStart && !inputCoversStart) {
            return {
                message: $t('chartSettings.dataMissingBefore', {values: {date: summary.firstDate}}),
                severity: 'warning',
            };
        }
        return null;
    }

    function getSignalCardTone(signal: SignalConfig): 'default' | 'warning' | 'error' {
        const severity = getSignalIssue(signal)?.severity;
        if (severity === 'error') return 'error';
        if (severity === 'warning') return 'warning';
        return 'default';
    }

    // =========================================================================
    // Category dropdowns
    // =========================================================================

    const INDICATOR_GROUP_ORDER: SignalIndicatorGroup[] = ['trend', 'momentum', 'volatility', 'volume', 'risk'];

    function signalDataSubtitle(definition: SignalDefinition): string {
        const fields = new Set(definition.inputPriceFields ?? []);
        const labels = INPUT_FIELD_ORDER.filter((field) => fields.has(field)).map((field) => $t(`signals.dataFields.${field}`));
        return `${$t('signals.dataUsed')}: ${labels.join(', ')}`;
    }

    let indicatorGroups: SignalTreeGroup[] = $derived(
        INDICATOR_GROUP_ORDER.map((groupKey) => {
            const items = signalTypes.filter((definition) => definition.category === 'indicator' && definition.indicatorGroup === groupKey);
            return {
                key: groupKey,
                label: $t(`signals.groups.${groupKey}`),
                subtitle: $t('signals.dataShownPerIndicator'),
                items: items.map((definition) => {
                    const name = getSignalName(definition);
                    const subtitle = getSignalSubtitle(definition);
                    const dataSubtitle = signalDataSubtitle(definition);
                    return {
                        value: definition.type,
                        icon: definition.icon,
                        name,
                        subtitle,
                        dataSubtitle,
                        searchText: `${definition.type} ${definition.backendSignalCode ?? ''} ${name} ${subtitle} ${dataSubtitle}`.toLocaleLowerCase(),
                    };
                }),
            };
        }).filter((group) => group.items.length > 0),
    );

    function flatSignalGroups(category: 'comparison' | 'benchmark'): SignalTreeGroup[] {
        const items = signalTypes
            .filter((definition) => definition.category === category)
            .map((definition) => {
                const name = getSignalName(definition);
                const subtitle = getSignalSubtitle(definition);
                return {
                    value: definition.type,
                    icon: definition.icon,
                    name,
                    subtitle,
                    searchText: `${definition.type} ${name} ${subtitle}`.toLocaleLowerCase(),
                };
            });
        return items.length > 0
            ? [
                  {
                      key: category,
                      label: '',
                      subtitle: '',
                      items,
                  },
              ]
            : [];
    }

    let comparisonGroups = $derived(flatSignalGroups('comparison'));
    let benchmarkGroups = $derived(flatSignalGroups('benchmark'));

    let indicatorSelect = $state('');
    let comparisonSelect = $state('');
    let benchmarkSelect = $state('');

    // =========================================================================
    // Marker/Style constants
    // =========================================================================

    // =========================================================================
    // Signal management
    // =========================================================================

    function emitChange() {
        onchange?.(signals);
    }

    function addSignal(type: string) {
        const definition = getSignalTypeInfo(type);
        if (!definition) return;
        const usedColors = signals.map((s) => s.style.color);
        signals = [...signals, createSignalConfig(definition, signals.length, usedColors)];
        emitChange();
    }

    function removeSignal(id: string) {
        signals = signals.filter((s) => s.id !== id);
        emitChange();
    }

    function handleSignalReorder(newSignals: SignalConfig[]) {
        if (allowedSignalTypeSet === null) {
            signals = newSignals;
        } else {
            const reordered = [...newSignals];
            signals = signals.map((signal) => (allowedSignalTypeSet.has(signal.signalType) ? reordered.shift()! : signal));
            signals = [...signals, ...reordered];
        }
        emitChange();
    }

    function updateSignalParam(id: string, key: string, value: unknown) {
        signals = signals.map((signal) => {
            if (signal.id !== id) return signal;
            const params = {...signal.params};
            if (key === 'assetId' && String(params.assetId ?? '') !== String(value ?? '')) {
                clearComparisonAssetRuntimeParams(params);
            }
            params[key] = value;
            return {...signal, params};
        });
        emitChange();
    }

    function updateSignalStyle<K extends keyof SignalStyle>(id: string, key: K, value: SignalStyle[K]) {
        signals = signals.map((s) => (s.id === id ? {...s, style: {...s.style, [key]: value}} : s));
        emitChange();
    }

    function updateSignalComponentStyle(id: string, componentKey: string, style: SignalStyle) {
        signals = signals.map((signal) =>
            signal.id === id
                ? {
                      ...signal,
                      componentStyles: {
                          ...signal.componentStyles,
                          [componentKey]: style,
                      },
                  }
                : signal,
        );
        emitChange();
    }

    function updateSignalPartitionStyle(id: string, partitionKey: string, style: SignalStyle) {
        signals = signals.map((signal) =>
            signal.id === id
                ? {
                      ...signal,
                      partitionStyles: {
                          ...signal.partitionStyles,
                          [partitionKey]: style,
                      },
                  }
                : signal,
        );
        emitChange();
    }

    function resolveDynamicOptions(dynamicKey: string): Array<{value: string; label: string}> {
        if (dynamicKey === 'configuredFxPairs') {
            return availablePairs.map((slug) => ({
                value: slug,
                label: slug.replace('-', '/'),
            }));
        }
        if (dynamicKey === 'configuredAssets') {
            return (availableAssets ?? []).map((a) => ({
                value: String(a.id),
                label: a.display_name,
            }));
        }
        return [];
    }

    /** Set of pair slugs currently syncing (for rotating icon) */
    let syncingPairs = $state<Set<string>>(new Set());

    async function handleSyncPairWithSpin(slug: string) {
        syncingPairs = new Set([...syncingPairs, slug]);
        try {
            await onsyncpair?.(slug);
        } finally {
            syncingPairs = new Set([...syncingPairs].filter((s) => s !== slug));
        }
    }

    async function handleSyncAssetWithSpin(assetId: number) {
        if (syncingAssetIds.has(assetId)) return;
        await onsyncasset?.(assetId);
    }

    /** Set of pair slugs already used by other FxPair signals */
    let usedPairSlugs = $derived(new Set(signals.filter((s) => s.signalType === 'fx-pair' && s.params.pairSlug).map((s) => String(s.params.pairSlug))));

    /** Find asset info by id for icon rendering */
    function findAssetInfo(assetId: string) {
        return (availableAssets ?? []).find((a) => String(a.id) === assetId);
    }

    /** Set of asset IDs already used by asset-comparison signals */
    let usedAssetIds = $derived(new Set(signals.filter((s) => s.signalType === 'asset-comparison' && s.params.assetId).map((s) => Number(s.params.assetId))));

    /** Main asset ID parsed from mainPairSlug (format: "asset-123") */
    let mainAssetId = $derived(mainPairSlug.startsWith('asset-') ? Number(mainPairSlug.slice(6)) : 0);

    // The panel groups the comparison assets by who holds them now, which only the asset store knows; a detail page does not load it itself.
    onMount(() => {
        void ensureAssetsLoaded().catch(() => undefined);
        void ensureTypesLoaded().catch(() => undefined);
    });

    /** The comparison assets as the shared asset panel describes them (Y5-F4). */
    let comparisonPickerAssets = $derived.by<PickerAsset[]>(() => {
        void $assetStoreVersion;
        return (availableAssets ?? []).map((asset) => {
            // Who holds the asset now comes from the asset store (the pages' lists do not carry it): the panel groups by it, after the benchmarks (Y2 FB-10).
            const held = getAssetInfo(asset.id);
            return {id: asset.id, display_name: asset.display_name, currency: asset.currency ?? '', icon_url: asset.icon_url ?? null, asset_type: asset.asset_type ?? null, is_benchmark: asset.is_benchmark === true, held_by_me: held?.held_by_me, held_by_others: held?.held_by_others};
        });
    });

    /** The panel's verdicts for one comparison row: the chart's own asset cannot be chosen, one compared by another row can (with a warning). */
    function comparisonVerdicts(currentAssetId: string): Map<number, PickerVerdict> {
        const verdicts = new Map<number, PickerVerdict>();
        for (const asset of availableAssets ?? []) {
            if (mainAssetId > 0 && asset.id === mainAssetId) verdicts.set(asset.id, {level: 'ineligible', codes: ['main-asset'], texts: [$t('signals.comparisonAsset.isMainAsset')]});
            else if (usedAssetIds.has(asset.id) && String(asset.id) !== currentAssetId) verdicts.set(asset.id, {level: 'warning', codes: ['already-compared'], texts: [$t('signals.comparisonAsset.alreadyCompared')]});
        }
        return verdicts;
    }

    /** The emoji of an event type is the backend's, through the transaction type store (K7a L11): no table of the section's own. */
    function eventEmoji(type: string): string {
        void $typesVersion;
        return getEventTypeEmoji(type);
    }

    /** Map event type → i18n badge key suffix */
    const EVENT_BADGE_KEY: Record<string, string> = {
        DIVIDEND: 'badgeDividend',
        INTEREST: 'badgeInterest',
        PRICE_ADJUSTMENT: 'badgePriceAdjustment',
        MATURITY_SETTLEMENT: 'badgeMaturitySettlement',
        SPLIT: 'badgeSplit',
    };
</script>

<div class="text-lf-primary">
    <h3 class="text-sm font-semibold text-lf-secondary mb-2">{$t('chartSettings.overlaySignals')}</h3>

    {#if backendError}
        <div class="mb-3 flex items-center justify-between gap-2 rounded-lg border border-lf-warning-line bg-lf-warning-soft px-3 py-2 text-xs text-lf-warning-on-soft" data-testid="signal-backend-error">
            <span class="flex items-center gap-1.5">
                <AlertTriangle size={13} />
                {backendError}
            </span>
            {#if onretrybackend}
                <Button label={$t('common.retry')} variant="chip" tone="warning" size="xs" onclick={onretrybackend} />
            {/if}
        </div>
    {/if}

    <!-- Add signal dropdowns by category -->
    <div class="mb-3">
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-2">
            {#if indicatorGroups.length > 0}
                <div>
                    <span class="block text-[10px] font-semibold text-lf-muted uppercase mb-1">📊 {$t('chartSettings.categories.indicator')}</span>
                    <SignalTreeSelect
                        bind:value={indicatorSelect}
                        groups={indicatorGroups}
                        placeholder={$t('common.select')}
                        testId="signals-indicator-select"
                        onchange={(v) => {
                            addSignal(v);
                            indicatorSelect = '';
                        }}
                    />
                </div>
            {/if}
            {#if comparisonGroups.length > 0}
                <div>
                    <span class="block text-[10px] font-semibold text-lf-muted uppercase mb-1">💱 {$t('chartSettings.categories.comparison')}</span>
                    <SignalTreeSelect
                        bind:value={comparisonSelect}
                        groups={comparisonGroups}
                        placeholder={$t('common.select')}
                        testId="signals-comparison-select"
                        flat
                        onchange={(v) => {
                            addSignal(v);
                            comparisonSelect = '';
                        }}
                    />
                </div>
            {/if}
            {#if benchmarkGroups.length > 0}
                <div>
                    <span class="block text-[10px] font-semibold text-lf-muted uppercase mb-1">📐 {$t('chartSettings.categories.benchmark')}</span>
                    <SignalTreeSelect
                        bind:value={benchmarkSelect}
                        groups={benchmarkGroups}
                        placeholder={$t('common.select')}
                        testId="signals-benchmark-select"
                        flat
                        onchange={(v) => {
                            addSignal(v);
                            benchmarkSelect = '';
                        }}
                    />
                </div>
            {/if}
        </div>
    </div>

    {#if visibleSignals.length === 0}
        <p class="text-xs text-lf-muted italic mb-3">
            {$t('chartSettings.noSignals')}
        </p>
    {:else}
        <OrderableList items={visibleSignals} keyFn={(s) => s.id} onReorder={handleSignalReorder} responsiveGrid minItemWidth="32rem" itemTone={getSignalCardTone}>
            {#snippet children({item: signal})}
                {#if true}
                    {@const typeInfo = getSignalTypeInfo(signal.signalType)}
                    {@const signalName = typeInfo ? getSignalName(typeInfo) : signal.signalType}
                    {@const signalFullName = getSignalFullName(signal.signalType)}
                    {@const signalDescText = getSignalDesc(signal.signalType)}
                    {@const summary = signalSummaries.get(signal.id)}
                    {@const issue = getSignalIssue(signal)}
                    {@const conversionFailed = signal.signalType === 'asset-comparison' && Boolean(signal.params._conversionFailed)}
                    <div class="space-y-2" data-testid={`signal-card-${signal.id}`} data-signal-type={signal.signalType}>
                        <!-- Signal header -->
                        <div class="flex items-center justify-between gap-1">
                            <div class="flex items-center gap-1.5 min-w-0">
                                <span class="text-sm flex-shrink-0">{typeInfo?.icon ?? '❓'}</span>
                                <span class="text-xs font-medium text-lf-secondary flex-shrink-0">{signalName}</span>
                                {#if signalFullName}
                                    <span class="text-[10px] text-lf-muted truncate">{signalFullName}</span>
                                {/if}
                                {#if typeInfo?.docsPath}
                                    <DocsLink path={typeInfo.docsPath} label={signalDescText || signalName} math />
                                {/if}
                                {#if signalsLoading}
                                    <span class="-my-2 flex h-9 w-9 shrink-0 items-center justify-center text-lf-muted sm:my-0 sm:h-4 sm:w-4" data-testid="signal-loading">
                                        <Loader2 size={14} class="animate-spin" />
                                    </span>
                                {:else if issue}
                                    <Tooltip text={issue.message} label={$t({notice: 'common.note', warning: 'common.warning', error: 'common.error'}[issue.severity])} position="top" maxWidth="min(34rem, calc(100vw - 16px))">
                                        {#if issue.severity === 'notice'}
                                            <span class="-my-2 flex h-9 w-9 shrink-0 items-center justify-center text-lf-muted sm:my-0 sm:h-4 sm:w-4" data-testid="signal-issue" data-severity="notice" data-problem-code={issue.code}>
                                                <Info size={14} class="cursor-help" />
                                            </span>
                                        {:else}
                                            <span class="-my-2 flex h-9 w-9 shrink-0 items-center justify-center sm:my-0 sm:h-4 sm:w-4 {issue.severity === 'error' ? 'text-lf-danger' : 'text-lf-warning'}" data-testid="signal-issue" data-severity={issue.severity} data-problem-code={issue.code}>
                                                <AlertTriangle size={14} class="cursor-help" />
                                            </span>
                                        {/if}
                                    </Tooltip>
                                {/if}
                            </div>
                            <div class="flex items-center gap-1 flex-shrink-0">
                                <!-- Summary badges (inline in title) -->
                                {#if summary && summary.pointCount > 0}
                                    <Tooltip text={$t('chartSettings.badgePoints', {values: {n: summary.pointCount}})} position="top">
                                        <span class="text-[10px] text-lf-muted px-1 py-0.5 bg-lf-panel rounded cursor-help">
                                            📈{summary.pointCount}
                                        </span>
                                    </Tooltip>
                                {/if}
                                {#if summary}
                                    {#each Object.entries(summary.eventCounts) as [evType, count]}
                                        <Tooltip text={$t(`chartSettings.${EVENT_BADGE_KEY[evType] ?? 'badgePoints'}`, {values: {n: count}})} position="top">
                                            <span class="text-[10px] text-lf-muted px-1 py-0.5 bg-lf-panel rounded cursor-help">
                                                {eventEmoji(evType)}{count}
                                            </span>
                                        </Tooltip>
                                    {/each}
                                {/if}
                                <Button label={$t('chartSettings.removeSignal')} icon={Trash2} display="icon" variant="danger" size="sm" onclick={() => removeSignal(signal.id)} data-testid={`signal-remove-${signal.id}`} />
                            </div>
                        </div>

                        <!-- Parameters -->
                        {#if typeInfo && typeInfo.paramDescriptors.length > 0}
                            <div class="flex flex-wrap gap-2">
                                {#each typeInfo.paramDescriptors as desc}
                                    {#if typeInfo.source === 'backend'}
                                        <SignalParamControl
                                            descriptor={desc}
                                            value={signal.params[desc.key]}
                                            affectsLabel={signalParamAffectsLabel(typeInfo, desc)}
                                            mainAssetId={mainAssetId > 0 ? mainAssetId : null}
                                            instanceId={signal.id}
                                            onchange={(value) => updateSignalParam(signal.id, desc.key, value)}
                                        />
                                    {:else}
                                        <div class="flex items-center gap-1.5" data-testid={`signal-param-${signal.id}-${desc.key}`}>
                                            {#if desc.tooltip}
                                                <ExplainLabel class="text-[10px] text-lf-muted uppercase" text={localParamLabel(desc)} help={$t(desc.tooltip)} math />
                                            {:else}
                                                <span class="text-[10px] text-lf-muted uppercase">{localParamLabel(desc)}</span>
                                            {/if}
                                            {#if desc.type === 'number'}
                                                <div class="flex items-center gap-1">
                                                    <input
                                                        type="number"
                                                        use:numericArrows
                                                        value={getParamNumber(signal, desc.key, desc.default)}
                                                        min={desc.min}
                                                        max={desc.max}
                                                        step={desc.step}
                                                        class="w-16 px-1.5 py-0.5 text-xs border border-lf-input rounded bg-lf-field text-lf-primary hover:border-lf-input-hover focus:ring-1 focus:ring-lf-focus"
                                                        oninput={(e) => updateSignalParam(signal.id, desc.key, Number(e.currentTarget.value))}
                                                    />
                                                    {#if desc.suffix}
                                                        <span class="text-[10px] text-lf-muted">{translateOr($t, `signals.units.${desc.suffix}`, desc.suffix)}</span>
                                                    {/if}
                                                </div>
                                            {:else if desc.type === 'select'}
                                                {#if desc.dynamicOptionsKey === 'configuredFxPairs'}
                                                    {@const currentPairSlug = getParamString(signal, desc.key)}
                                                    <div class="flex items-center gap-1">
                                                        <div class="w-44">
                                                            <SearchSelect
                                                                testId={`signal-param-${signal.id}-${desc.key}-select`}
                                                                value={currentPairSlug}
                                                                options={resolveDynamicOptions('configuredFxPairs').map((o) => {
                                                                    const parts = o.value.split('-');
                                                                    const isCurrent = o.value === currentPairSlug;
                                                                    const showInverted = isCurrent && Boolean(signal.params._inverted);
                                                                    const base = showInverted ? parts[1] : parts[0];
                                                                    const quote = showInverted ? parts[0] : parts[1];
                                                                    const baseFlag = getCurrencyInfo(base).flag_emoji;
                                                                    const quoteFlag = getCurrencyInfo(quote).flag_emoji;
                                                                    const isUsedElsewhere = !isCurrent && usedPairSlugs.has(o.value);
                                                                    const isMain = !!mainPairSlug && o.value === mainPairSlug;
                                                                    const suffix = isMain ? ' 👑' : isCurrent ? ' ✓' : isUsedElsewhere ? ' 📌' : '';
                                                                    return {value: o.value, label: `${baseFlag} ${base} ↔ ${quoteFlag} ${quote}${suffix}`, searchText: `${base} ${quote}`};
                                                                })}
                                                                placeholder="— {$t('chartSettings.params.currencyPair')}"
                                                                dropdownPosition="auto"
                                                                maxVisibleItems={8}
                                                                inlineSearch={true}
                                                                onchange={(v) => {
                                                                    updateSignalParam(signal.id, desc.key, v);
                                                                    updateSignalParam(signal.id, '_inverted', false);
                                                                }}
                                                            >
                                                                {#snippet item(option)}
                                                                    <span class="flex items-center gap-1 text-xs whitespace-nowrap">{option.label}</span>
                                                                {/snippet}
                                                                {#snippet selectedItem(option)}
                                                                    <span class="flex items-center gap-1 text-xs whitespace-nowrap">{option.label}</span>
                                                                {/snippet}
                                                            </SearchSelect>
                                                        </div>
                                                        <Button label={$t('common.swapDirection')} icon={ArrowLeftRight} display="icon" variant="ghost" size="xs" dense pressed={!!signal.params._inverted} onclick={() => updateSignalParam(signal.id, '_inverted', !signal.params._inverted)} />
                                                        {#if onsyncpair}
                                                            {@const pairSlug = String(signal.params.pairSlug)}
                                                            <Button label={$t('common.sync')} icon={RotateCw} display="icon" variant="ghost" size="xs" dense busy={syncingPairs.has(pairSlug)} onclick={() => handleSyncPairWithSpin(pairSlug)} />
                                                        {/if}
                                                        {#if ondetailpair}
                                                            <Button label={$t('common.detail')} icon={ExternalLink} display="icon" variant="ghost" size="xs" dense onclick={() => ondetailpair?.(String(signal.params.pairSlug))} />
                                                        {/if}
                                                    </div>
                                                {:else if desc.dynamicOptionsKey === 'configuredAssets'}
                                                    {@const assetIdStr = getParamString(signal, desc.key)}
                                                    <div class="flex items-center gap-1">
                                                        <div class="w-48">
                                                            <!-- The risk comparison's picker: search, type and currency filters, the benchmarks first (Y5-F4).
                                                                 The chart's own asset is listed read-only; one already compared below carries a warning. -->
                                                            <AssetPickerPanel
                                                                mode="single"
                                                                testId={`signal-param-${signal.id}-${desc.key}-select`}
                                                                assets={comparisonPickerAssets}
                                                                verdicts={comparisonVerdicts(assetIdStr)}
                                                                blockedLabel={$t('signals.comparisonAsset.blocked')}
                                                                value={assetIdStr ? Number(assetIdStr) : null}
                                                                sections={[{key: 'benchmark', label: $t('assets.benchmarkSection'), match: (asset) => asset.is_benchmark === true}]}
                                                                restLabel={$t('assets.otherAssetsSection')}
                                                                placeholder={$t('signals.comparisonAsset.placeholder')}
                                                                dropdownPosition="auto"
                                                                dropdownMinWidth={280}
                                                                onchange={(id) => updateSignalParam(signal.id, desc.key, String(id))}
                                                            />
                                                        </div>
                                                        {#if onsyncasset && assetIdStr}
                                                            {@const aid = Number(assetIdStr)}
                                                            <Button label={$t('common.sync')} icon={RotateCw} display="icon" variant="ghost" size="xs" dense busy={syncingAssetIds.has(aid)} onclick={() => handleSyncAssetWithSpin(aid)} data-testid={`signal-sync-asset-${signal.id}`} />
                                                        {/if}
                                                        {#if ondetailasset && assetIdStr}
                                                            <Button label={$t('common.detail')} icon={ExternalLink} display="icon" variant="ghost" size="xs" dense onclick={() => ondetailasset?.(Number(assetIdStr))} />
                                                        {/if}
                                                        {#if assetIdStr}
                                                            {@const currencyInfo = findAssetInfo(assetIdStr)}
                                                            {#if currencyInfo?.currency}
                                                                <span class="text-[10px] px-1.5 py-0.5 bg-lf-panel text-lf-muted rounded font-mono">
                                                                    {getCurrencyInfo(currencyInfo.currency).flag_emoji}
                                                                    {currencyInfo.currency}
                                                                </span>
                                                                <!-- FX pair controls for comparison signal -->
                                                                {#if displayCurrency && currencyInfo.currency !== displayCurrency && !summary?.comparisonStatusAuthoritative}
                                                                    {@const fxBase = currencyInfo.currency < displayCurrency ? currencyInfo.currency : displayCurrency}
                                                                    {@const fxQuote = currencyInfo.currency < displayCurrency ? displayCurrency : currencyInfo.currency}
                                                                    {@const fxSlug = `${fxBase}-${fxQuote}`}
                                                                    {@const fxExists = configuredFxSlugs.includes(fxSlug)}
                                                                    {#if !fxExists && oncreatefxpair}
                                                                        <!-- 85 BTN-8: the name says what it does, the help why (R2); no Tooltip around it. -->
                                                                        <Button
                                                                            label={`${$t('common.create')}: ${fxBase}/${fxQuote}`}
                                                                            help={$t('assetDetail.fxPairMissing', {values: {base: fxBase, quote: fxQuote}})}
                                                                            icon={AlertTriangle}
                                                                            display="icon"
                                                                            variant="ghost"
                                                                            tone="warning"
                                                                            size="xs"
                                                                            dense
                                                                            onclick={() => oncreatefxpair?.(fxSlug)}
                                                                            data-testid={`signal-fx-create-${signal.id}`}
                                                                        />
                                                                    {:else if fxExists && conversionFailed && onsyncfxpair}
                                                                        <Button
                                                                            label={`${$t('common.sync')}: ${fxSlug.replace('-', '/')}`}
                                                                            help={$t('chartSettings.conversionFailed')}
                                                                            icon={RotateCw}
                                                                            display="icon"
                                                                            variant="ghost"
                                                                            tone="warning"
                                                                            size="xs"
                                                                            dense
                                                                            onclick={() => onsyncfxpair?.(fxSlug)}
                                                                            data-testid={`signal-fx-sync-${signal.id}`}
                                                                        />
                                                                    {:else if fxExists}
                                                                        <a href="/fx/{fxSlug}" data-testid={`signal-fx-detail-${signal.id}`} class="p-0.5 rounded text-lf-muted hover:text-lf-link transition-colors" title="FX {fxSlug.replace('-', '/')}">
                                                                            <Coins size={11} />
                                                                        </a>
                                                                    {/if}
                                                                {/if}
                                                            {/if}
                                                        {/if}
                                                    </div>
                                                {:else}
                                                    {@const opts = desc.options ?? []}
                                                    <div class="w-36">
                                                        <SimpleSelect value={getParamString(signal, desc.key)} options={opts} dropdownPosition="auto" onchange={(v) => updateSignalParam(signal.id, desc.key, v)} />
                                                    </div>
                                                {/if}
                                            {:else}
                                                <input
                                                    type="text"
                                                    value={getParamString(signal, desc.key)}
                                                    class="w-24 px-1.5 py-0.5 text-xs border border-lf-input rounded bg-lf-field text-lf-primary hover:border-lf-input-hover focus:ring-1 focus:ring-lf-focus"
                                                    oninput={(e) => updateSignalParam(signal.id, desc.key, e.currentTarget.value)}
                                                />
                                            {/if}
                                        </div>
                                    {/if}
                                {/each}
                            </div>
                        {/if}

                        {#if typeInfo?.source === 'backend'}
                            <SignalVisualLegend
                                definition={typeInfo}
                                {signalName}
                                config={signal}
                                oncomponentstylechange={(componentKey, style) => updateSignalComponentStyle(signal.id, componentKey, style)}
                                onpartitionstylechange={(partitionKey, style) => updateSignalPartitionStyle(signal.id, partitionKey, style)}
                            />
                        {/if}

                        <!-- Local signal style strip. Backend components own their individual editors above. -->
                        {#if typeInfo?.source !== 'backend' && signal.signalType !== 'macd'}
                            <div class="pt-1.5 border-t border-lf-subtle" data-testid={`signal-style-${signal.id}`}>
                                <SignalStyleEditor style={drawnSignalStyle(signal.style)} onstylechange={(key, value) => updateSignalStyle(signal.id, key, value)} hideLineType={typeInfo?.source === 'local' && signal.signalType === 'rsi'} />
                            </div>
                        {/if}

                        <!-- MACD: simplified single color+line style (full MACD popover stays in modal for now) -->
                        {#if typeInfo?.source === 'local' && signal.signalType === 'macd'}
                            <div class="flex items-center gap-1.5 pt-1.5 border-t border-lf-subtle" data-testid={`signal-style-${signal.id}`}>
                                <input type="color" value={drawnSignalColour(signal.style.color)} class="w-6 h-6 p-0 border border-lf-subtle rounded cursor-pointer shrink-0" title={$t('chartSettings.macdLineColor')} oninput={(e) => updateSignalStyle(signal.id, 'color', e.currentTarget.value)} />
                                <span class="text-[10px] text-lf-muted">MACD</span>
                                <SignalStyleEditor style={drawnSignalStyle(signal.style)} onstylechange={(key, value) => updateSignalStyle(signal.id, key, value)} />
                            </div>
                        {/if}
                    </div>
                {/if}
            {/snippet}
        </OrderableList>
    {/if}
</div>
