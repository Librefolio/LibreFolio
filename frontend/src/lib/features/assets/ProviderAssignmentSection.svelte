<!--
  ProviderAssignmentSection — Reusable provider config + test + URLs.

  Features:
  - Provider select, identifier, identifier type, dynamic params
  - Test Configuration button → POST /assets/provider/probe
  - User URL (editable) + Provider URL (readonly) with links
  - "No Provider" checkbox (in parent panel title, not in dropdown)
  - Results inline with execution_time_ms
  Svelte 5 runes.
-->
<script lang="ts">
    import {logLocalError} from '$lib/api/apiErrorConsole';
    import {translateOr} from '$lib/utils/core/translateOr';
    import {onDestroy, untrack} from 'svelte';
    import {_ as t} from '$lib/i18n';
    import {assetProviderCatalogue} from '$lib/stores/reference/pluginCatalogues';
    import {SimpleSelect} from '$lib/components/ui/select';
    import {CurrencySearchSelect} from '$lib/components/ui/select';
    import type {SelectOption} from '$lib/components/ui/select';
    import {currencyChoice} from '$lib/components/ui/select/currencyChoice';
    import Tooltip from '$lib/components/ui/feedback/Tooltip.svelte';
    import {Button} from '$lib/components/ui/button';
    import {AlertCircle, AlertTriangle, CheckCircle2, Circle, CircleHelp, ClipboardCopy, ExternalLink, Info, Loader2, Play, SlidersHorizontal} from 'lucide-svelte';
    import {formatDateTime} from '$lib/utils/core/formatDateTime';
    import {IDENTIFIER_TYPES} from '$lib/utils/assetTypes';
    import {providerInputTypeLabel, providerInputTypePlaceholder} from './providerInputTypes';
    import ScheduledInvestmentEditor from './ScheduledInvestmentEditor.svelte';
    import {toasts} from '$lib/stores/app/toastStore.svelte';
    import {writeTextToClipboard} from '$lib/utils/clipboard';
    import {currencyStoreVersion, ensureCurrenciesLoaded} from '$lib/stores/reference/currencyStore';
    import {currentLanguage} from '$lib/stores/app/language';
    import {isSoftProbeFailure, summarizeProbeError, formatCurrencyForTooltip, buildProbeTooltipHtml} from './providerProbe';
    import {formatFixed, formatPrice} from '$lib/utils/core/formatFixed';
    import {formatDay} from '$lib/utils/core/formatAxisDate';
    import {probeRateLimitMessage, resolveProviderError} from './resolveProviderError';
    import {createProviderProbeState, providerConfigurationKey, type ProviderConfiguration, type ProviderProbeState} from './providerProbeState.svelte';
    import {safeScalar, safeString} from '$lib/types/common';
    import {extractErrorMessage} from '$lib/utils/trySave';
    import PluginSettingsModal from '$lib/features/plugin-settings/PluginSettingsModal.svelte';
    import PluginNotConfiguredModal from '$lib/features/plugin-settings/PluginNotConfiguredModal.svelte';
    import {needsSetup, type ProviderReadiness} from '$lib/features/plugin-settings/notConfigured';
    import {fetchPluginEntry, type PluginSettingsEntry} from '$lib/features/plugin-settings/pluginSettingsApi';

    import {numericArrows} from '$lib/actions/numericArrows';
    import SourceIcon from '$lib/components/ui/display/SourceIcon.svelte';
    // =========================================================================
    // Types
    // =========================================================================

    interface ParamField {
        key: string;
        type: string;
        required: boolean;
        /** Short inline caption shown next to the field (falls back to description, then key) */
        label?: string;
        /** Long help text shown in the field's info tooltip */
        description: string;
        options?: string[];
        option_labels?: Record<string, string>;
        default?: any;
        placeholder?: string;
        help_url?: string;
    }

    interface ProviderInfo extends ProviderReadiness {
        code: string;
        name: string;
        supports_search: boolean;
        params_schema: ParamField[];
        icon_url?: string | null;
        accepted_identifier_types?: string[];
        provider_help_url?: string | null;
    }

    type TestStatus = 'not_tested' | 'testing' | 'passed' | 'failed';

    interface TestResult {
        success: boolean;
        /**
         * The part of the probe this row reports, published as `data-operation`: the backend's operation
         * (`current_price`, `history`), or `probe` when the call itself failed.
         */
        operation: 'current_price' | 'history' | 'probe';
        /** Display status: success, error, or warning (not supported) */
        status?: 'success' | 'error' | 'warning';
        label: string;
        detail?: string;
        /** Short human-readable summary for inline display (full detail in tooltip) */
        summary?: string;
        execution_time_ms: number;
        /** Sample price points for history results (tooltip display) */
        samplePrices?: Array<{date: string; close: number}>;
        /** Current price info (tooltip display) */
        priceValue?: number;
        priceCurrency?: string;
        priceDate?: string;
    }

    // =========================================================================
    // Props
    // =========================================================================

    interface Props {
        providerCode?: string;
        identifier?: string;
        identifierType?: string;
        providerParams?: Record<string, any> | null;
        providerUrl?: string | null;
        noProvider?: boolean;
        /**
         * The provider saved on the asset (project 76, N3b): never switched off in the choice, even when it is not
         * configured — re-saving the same provider is accepted (N2). Empty for a new asset.
         */
        savedProviderCode?: string;
        /** When the saved provider was last read (ISO instant), from the assignment (CF-2); shown while it stays selected. */
        lastFetchAt?: string | null;
        disabled?: boolean;
        readonly?: boolean;
        probeState?: ProviderProbeState;
        onchange?: (data: {providerCode: string; identifier: string; identifierType: string; providerParams: Record<string, any> | null; noProvider: boolean; testStatus: TestStatus}) => void;
    }

    let {
        providerCode = $bindable(''),
        identifier = $bindable(''),
        identifierType = $bindable('TICKER'),
        providerParams = $bindable(null),
        providerUrl = $bindable(null),
        noProvider = $bindable(false),
        savedProviderCode = '',
        lastFetchAt = null,
        disabled = false,
        readonly = false,
        probeState,
        onchange,
    }: Props = $props();

    // =========================================================================
    // State
    // =========================================================================

    let providers: ProviderInfo[] = $state([]);
    let providersLoaded = $state(false);
    const localProbe = createProviderProbeState(currentConfiguration);
    let probe = $derived(probeState ?? localProbe);
    let localProbeInitialized = false;
    let testStatus: TestStatus = $derived(probe.status);
    let testResults = $derived.by(buildTestResults);
    let totalExecutionMs = $derived(probe.source === 'manual' ? (probe.response?.total_execution_time_ms ?? 0) : 0);
    // C-90: a settled manual probe that read the history (a success or a warning) says the read covered only a few days.
    let showScopeNote = $derived(testStatus !== 'testing' && testResults.some((result) => result.operation === 'history' && result.status !== 'error'));
    let paramsValues = $derived(providerParams ?? {});

    function currentConfiguration(): ProviderConfiguration {
        return {providerCode, identifier, identifierType, providerParams, noProvider};
    }

    onDestroy(() => localProbe.dispose());

    /** The selected provider's settings for the signed-in user (CP11): null when it declares none, or until read. */
    let settingsEntry = $state<PluginSettingsEntry | null>(null);
    let configureOpen = $state(false);
    /** The switched-off provider whose «to configure» window is open (N3b); null when closed. */
    let settingUp = $state<ProviderInfo | null>(null);
    // The dialog's plugin as plain strings: a save replaces `settingsEntry` with the same plugin, and the dialog must not
    // read it again (a derived string changes only when its value does).
    const settingsCode = $derived(settingsEntry?.plugin_code ?? '');
    const settingsName = $derived(settingsEntry?.plugin_name ?? '');
    /** Only the latest read writes: the provider may change while one is on its way. */
    let settingsGeneration = 0;

    $effect(() => {
        const code = noProvider ? '' : providerCode;
        const generation = ++settingsGeneration;
        settingsEntry = null;
        configureOpen = false;
        if (!code) return;
        fetchPluginEntry('asset', code).then(
            (entry) => {
                if (generation === settingsGeneration) settingsEntry = entry;
            },
            () => {
                // Not known: no «Configure», as for a provider without settings. The probe still says NOT_CONFIGURED.
            },
        );
    });

    /**
     * Localized provider-param text. The backend ships labels/descriptions in English
     * inside params_schema; when a translation exists for the current provider+key we
     * prefer it, otherwise we fall back to the backend text. Missing keys fall through
     * cleanly (svelte-i18n returns the key itself, which we detect and ignore).
     */
    function paramText(field: ParamField, kind: 'label' | 'description'): string {
        const backend = (kind === 'label' ? field.label : field.description) ?? '';
        const code = selectedProvider?.code;
        if (!code) return backend;
        return translateOr($t, `assets.providerParams.${code}.${kind}.${field.key}`, backend);
    }

    // =========================================================================
    // Derived
    // =========================================================================

    let selectedProvider = $derived(providers.find((p) => p.code === providerCode));
    /** The selected provider needs settings: its own list entry (N1) or its settings (CP11) says so. */
    const selectedNeedsSetup = $derived(!noProvider && (needsSetup(selectedProvider) || (settingsEntry !== null && !settingsEntry.configured)));
    const setupHint = $derived(selectedProvider ? $t('pluginSettings.notConfigured.tooltip', {values: {provider: selectedProvider.name}}) : '');
    let paramsSchema = $derived(selectedProvider?.params_schema ?? []);

    /** Custom UI component name derived from params_schema meta-field */
    let uiComponent = $derived(paramsSchema.find((f) => f.key === '_ui_component' && f.type === 'ui_component')?.default as string | undefined);
    /** Generic fields for the params form loop (excluding meta-fields like ui_component) */
    let genericFields = $derived(paramsSchema.filter((f) => f.type !== 'ui_component'));

    /** The options of a plain `select` parameter: the provider's own labels, else the value. A `select` of currencies is
     *  not drawn from these: it is `CurrencySearchSelect` restricted to them (`currencyChoice`, 87 FIX-1). */
    let formattedFieldOptions = $derived.by<Record<string, SelectOption[]>>(() => {
        const map: Record<string, SelectOption[]> = {};
        for (const field of genericFields) {
            if (field.type !== 'select' || !field.options) continue;
            const optLabels = field.option_labels as Record<string, string> | undefined;
            map[field.key] = field.options.map((o: string) => ({value: o, label: optLabels?.[o] ?? o}));
        }
        return map;
    });

    /** Provider options for SimpleSelect (excluding mockprov, no empty option) */
    let providerOptions: SelectOption[] = $derived(
        providers
            .filter((p) => p.code !== 'mockprov')
            .map((p) => ({
                value: p.code,
                label: p.name,
                icon: p.icon_url ?? undefined,
                // N3b: not configured, and not the provider saved on the asset: reachable, never chosen
                needsSetup: needsSetup(p) && p.code !== savedProviderCode,
                needsSetupHint: $t('pluginSettings.notConfigured.tooltip', {values: {provider: p.name}}),
            })),
    );

    /** Identifier type options for SimpleSelect — filtered by provider's accepted types */
    let idTypeOptions = $derived.by<SelectOption[]>(() => {
        const accepted = selectedProvider?.accepted_identifier_types;
        const types = accepted && accepted.length > 0 ? IDENTIFIER_TYPES.filter((t) => accepted.includes(t)) : IDENTIFIER_TYPES;
        return types.map((t) => ({value: t, label: t}));
    });

    /** True when provider accepts exactly 1 identifier type (auto-set, hide dropdown) */
    let idTypeAutoSet = $derived((selectedProvider?.accepted_identifier_types?.length ?? 0) === 1);

    /** True when identifier type is AUTO_GENERATED */
    let isAutoGenerated = $derived(identifierType === 'AUTO_GENERATED');

    /** Dynamic identifier field label based on selected type */
    let identifierLabel = $derived.by(() => {
        if (isAutoGenerated) return null; // hide entire field
        if (!idTypeAutoSet) return $t('assets.provider.identifier');
        return providerInputTypeLabel(identifierType, $t); // TICKER, ISIN, URL as they are; COINGECKO_ID translated
    });

    /** Dynamic identifier placeholder based on selected type */
    let identifierPlaceholder = $derived(providerInputTypePlaceholder(identifierType, $t));

    // =========================================================================
    // Lifecycle
    // =========================================================================

    $effect(() => {
        if (!providersLoaded) loadProviders();
    });

    // Ensure currency metadata is available for rich formatting
    $effect(() => {
        ensureCurrenciesLoaded($currentLanguage);
    });

    $effect(() => {
        providerConfigurationKey(currentConfiguration());
        untrack(() => {
            if (!probeState && !localProbeInitialized) {
                localProbe.reset(providerUrl);
                localProbeInitialized = true;
            } else {
                probe.configure();
            }
        });
    });

    $effect(() => {
        providerUrl = probe.url;
    });

    // Auto-set identifier type when provider has exactly 1 accepted type
    $effect(() => {
        const accepted = selectedProvider?.accepted_identifier_types;
        if (accepted && accepted.length === 1 && identifierType !== accepted[0]) {
            identifierType = accepted[0];
            emitChange();
        }
    });

    async function loadProviders() {
        try {
            const response = (await assetProviderCatalogue.load()) as any;
            providers = Array.isArray(response) ? [...response] : [];
            providersLoaded = true;
        } catch (e: any) {
            logLocalError('Failed to load providers:', e);
        }
    }

    // =========================================================================
    // Handlers
    // =========================================================================

    function emitChange() {
        probe.configure();
        providerUrl = probe.url;
        onchange?.({
            providerCode,
            identifier,
            identifierType,
            providerParams,
            noProvider,
            testStatus,
        });
    }

    function handleProviderChange(code: string) {
        providerCode = code;
        providerParams = null;
        identifier = '';
        emitChange();
    }

    function handleParamChange(key: string, value: any) {
        providerParams = {...paramsValues, [key]: value};
        emitChange();
    }

    // =========================================================================
    // Test Configuration
    // =========================================================================

    async function testConfiguration() {
        if (!providerCode || (!identifier && !isAutoGenerated)) return;
        if (await probe.run('manual')) emitChange();
    }

    /**
     * The history's period as the interface writes dates. The backend always sends `start → end`
     * with two ISO days (`provider_management.py`, `ProbeHistoryResult.date_range`); anything else
     * is shown as it came.
     */
    function probeDateRange(range: string): string {
        const days = /^(\d{4}-\d{2}-\d{2}) → (\d{4}-\d{2}-\d{2})$/.exec(range);
        return days ? `${formatDay(days[1])} → ${formatDay(days[2])}` : range;
    }

    function buildTestResults(): TestResult[] {
        if (probe.source !== 'manual') return [];
        if (probe.error) {
            // The probe's own limit (X-R66): the translated sentence with the time the wait ends, as detail and summary
            const limited = probeRateLimitMessage(probe.error, $t);
            if (limited !== null) return [{success: false, operation: 'probe', status: 'error', label: $t('common.error'), detail: limited, summary: limited, execution_time_ms: 0}];
            const detail = extractErrorMessage(probe.error, $t('common.errorOccurred'));
            return [{success: false, operation: 'probe', status: 'error', label: $t('common.error'), detail, summary: summarizeProbeError(detail, $t), execution_time_ms: 0}];
        }
        const response = probe.response;
        if (!response) return [];
        const items: TestResult[] = [];
        const currentPrice = safeScalar(response.current_price);
        const history = safeScalar(response.history);
        const displayCurrency = safeString(currentPrice?.currency) ?? safeString(paramsValues['currency']) ?? '';

        // Current price
        if (currentPrice) {
            const cp = currentPrice;
            const cpCurrency = safeString(cp.currency) ?? undefined;
            const cpDate = safeString(cp.as_of_date) ?? undefined;
            const cpValue = safeScalar(cp.value);
            const ccyLabel = formatCurrencyForTooltip(cpCurrency);
            // I3: failures resolve code+details to a localized message; the
            // raw English `error` stays as fallback for unmapped codes.
            const cpError = cp.success ? null : resolveProviderError({error: safeString(cp.error), error_code: safeString(cp.error_code), error_details: safeScalar(cp.error_details)}, $t);
            const detail = cp.success ? `${formatPrice(Number(cpValue))} ${ccyLabel}${cpDate ? ` (${formatDay(cpDate)})` : ''}` : (cpError ?? undefined);
            items.push({
                success: cp.success,
                operation: 'current_price',
                status: cp.success ? 'success' : isSoftProbeFailure(safeString(cp.error) ?? undefined, safeString(cp.error_code)) ? 'warning' : 'error',
                label: $t('common.currentPrice'),
                detail,
                summary: cp.success ? detail : summarizeProbeError(cpError ?? undefined, $t),
                execution_time_ms: cp.execution_time_ms,
                priceValue: cp.success && cpValue !== null ? Number(cpValue) : undefined,
                priceCurrency: cp.success ? cpCurrency : undefined,
                priceDate: cp.success ? cpDate : undefined,
            });
        }

        // History
        if (history) {
            const h = history;
            const ccyLabel = formatCurrencyForTooltip(displayCurrency || undefined);
            const hError = h.success ? null : resolveProviderError({error: safeString(h.error), error_code: safeString(h.error_code), error_details: safeScalar(h.error_details)}, $t);
            const pointCount = Number(h.points_count);
            const detail = h.success ? `${$t('assets.probe.points', {values: {count: pointCount, n: formatFixed(pointCount, 0)}})}${ccyLabel ? ` (${ccyLabel})` : ''}${h.date_range ? ` — ${probeDateRange(String(h.date_range))}` : ''}` : (hError ?? undefined);
            items.push({
                success: h.success,
                operation: 'history',
                status: h.success ? 'success' : isSoftProbeFailure(safeString(h.error) ?? undefined, safeString(h.error_code)) ? 'warning' : 'error',
                label: $t('assets.probe.history'),
                detail,
                summary: h.success ? detail : summarizeProbeError(hError ?? undefined, $t),
                execution_time_ms: h.execution_time_ms,
                samplePrices: h.success && h.sample_prices ? h.sample_prices.filter((point): point is {date: string; close: string} => point !== null && !Array.isArray(point)).map((point) => ({date: point.date, close: Number(point.close)})) : undefined,
            });
        }

        // Propagate currency from current_price to history (for tooltip display)
        const cpCurrency = items.find((r) => r.priceCurrency)?.priceCurrency ?? '';
        for (const item of items) {
            if (item.samplePrices && !item.priceCurrency) item.priceCurrency = cpCurrency;
        }

        return items;
    }
</script>

<div class="space-y-3">
    {#if !noProvider}
        <!-- ═══ Row 1: Provider select + Fetch Interval ═══ -->
        <div class="grid grid-cols-1 sm:grid-cols-[1fr_auto] gap-3">
            <!-- Provider select -->
            <div>
                <span class="block text-xs font-medium text-lf-muted mb-1">
                    {$t('common.provider')}
                </span>
                <div class="flex items-center gap-2">
                    <div class="flex-1 min-w-0">
                        <SimpleSelect
                            value={providerCode}
                            options={providerOptions}
                            disabled={disabled || readonly}
                            dropdownPosition="auto"
                            testId="provider-code-select"
                            optionTestId={(o) => `provider-option-${o.value}`}
                            onchange={(v) => handleProviderChange(v)}
                            onneedssetup={(opt) => (settingUp = providers.find((p) => p.code === opt.value) ?? null)}
                        >
                            {#snippet item(opt)}
                                <div class="flex items-center gap-2">
                                    {#if opt.icon}
                                        <SourceIcon src={opt.icon} class="w-4 h-4 rounded-sm object-contain {opt.needsSetup ? 'grayscale' : ''}" />
                                    {/if}
                                    <span>{opt.label}</span>
                                </div>
                            {/snippet}
                            {#snippet selectedItem(opt)}
                                <div class="flex items-center gap-2">
                                    {#if opt.icon}
                                        <SourceIcon src={opt.icon} class="w-4 h-4 rounded-sm object-contain" />
                                    {/if}
                                    <span>{opt.label}</span>
                                </div>
                            {/snippet}
                        </SimpleSelect>
                    </div>
                    {#if selectedProvider?.provider_help_url}
                        <a href={selectedProvider.provider_help_url} target="_blank" rel="noopener noreferrer" class="shrink-0 text-lf-muted hover:text-lf-info transition-colors" title={$t('common.documentation')}>
                            <CircleHelp size={18} />
                        </a>
                    {/if}
                    {#if settingsEntry && selectedNeedsSetup && readonly}
                        <!-- N3b: the yellow triangle on its own (no «Configure» on a read-only panel); the tooltip says why -->
                        <span class="shrink-0 inline-flex text-lf-warning" data-configured="false" data-testid="provider-settings-status" title={setupHint}>
                            <AlertTriangle aria-hidden="true" size={16} />
                            <span class="sr-only">{setupHint}</span>
                        </span>
                    {/if}
                    {#if settingsEntry && !readonly}
                        <!-- N3b: a provider to configure shows the yellow triangle on «Configure», in place of a text badge -->
                        <Button
                            label={$t('pluginSettings.configure')}
                            display="auto"
                            hideWordBelow="sm"
                            size="sm"
                            compact
                            help={selectedNeedsSetup ? setupHint : undefined}
                            {disabled}
                            data-configured={selectedNeedsSetup ? 'false' : 'true'}
                            data-testid="provider-configure"
                            onclick={() => (configureOpen = true)}
                        >
                            {#snippet leading()}
                                <!-- N3b: the yellow triangle in place of the sliders while the provider needs settings -->
                                {#if selectedNeedsSetup}
                                    <AlertTriangle aria-hidden="true" class="text-lf-warning" data-testid="provider-configure-warning" size={14} />
                                {:else}
                                    <SlidersHorizontal aria-hidden="true" size={14} />
                                {/if}
                            {/snippet}
                        </Button>
                    {/if}
                </div>
            </div>
        </div>

        <!-- ═══ Row 2: ID Type + Identifier (hidden entirely for AUTO_GENERATED) ═══ -->
        {#if !isAutoGenerated}
            <div class="grid grid-cols-[auto_1fr] gap-3 items-end">
                <!-- Identifier Type -->
                <div class="w-36">
                    <span class="block text-xs font-medium text-lf-muted mb-1">
                        {$t('assets.provider.identifierType')}
                    </span>
                    {#if idTypeAutoSet}
                        <div
                            data-testid="provider-id-type-locked"
                            class="px-3 py-2 text-sm border border-lf-subtle rounded-lg
                                    bg-lf-panel text-lf-muted"
                        >
                            {providerInputTypeLabel(identifierType, $t)}
                        </div>
                    {:else}
                        <SimpleSelect bind:value={identifierType} options={idTypeOptions} disabled={disabled || readonly} dropdownPosition="auto" testId="provider-id-type-select" optionTestId={(o) => `provider-id-type-option-${o.value}`} onchange={() => emitChange()} />
                    {/if}
                </div>

                <!-- Identifier -->
                <div>
                    <label for="provider-identifier" class="block text-xs font-medium text-lf-muted mb-1">
                        {identifierLabel ?? $t('assets.provider.identifier')}
                    </label>
                    <input
                        id="provider-identifier"
                        data-testid="provider-identifier"
                        type="text"
                        bind:value={identifier}
                        oninput={(event) => {
                            identifier = event.currentTarget.value;
                            emitChange();
                        }}
                        disabled={disabled || readonly}
                        placeholder={identifierPlaceholder}
                        class="w-full px-3 py-2 text-sm border border-lf-input hover:border-lf-input-hover rounded-lg
                                   bg-lf-field text-lf-primary
                                   placeholder:text-lf-placeholder
                                   focus:outline-none focus:ring-2 focus:ring-lf-focus/50 focus:border-lf-focus
                                   disabled:opacity-50"
                    />
                </div>
            </div>
        {/if}

        <!-- ═══ Dynamic params: custom UI component or generic form loop ═══ -->
        {#if uiComponent === 'scheduled_investment'}
            <ScheduledInvestmentEditor
                value={providerParams ?? {}}
                onchange={(newParams) => {
                    providerParams = newParams;
                    emitChange();
                }}
                {disabled}
                {readonly}
            />
        {:else if genericFields.length > 0}
            <div class="space-y-2 pl-3 border-l-2 border-lf-subtle">
                {#each genericFields as field}
                    <div>
                        <!-- The help beside the label, not inside it: a named help inside would join the field's name. -->
                        <div class="flex items-center gap-1 mb-1">
                            <label for="param-{field.key}" class="flex items-center gap-1 text-xs font-medium text-lf-muted">
                                <span>{paramText(field, 'label') || field.key}</span>
                                {#if field.required}<span class="text-lf-danger">*</span>{/if}
                            </label>
                            {#if paramText(field, 'description') && paramText(field, 'description') !== paramText(field, 'label')}
                                <Tooltip text={paramText(field, 'description')} label={$t('common.aboutLabel', {values: {label: paramText(field, 'label') || field.key}})} maxWidth="320px">
                                    <CircleHelp size={13} class="text-lf-muted hover:text-lf-info cursor-help shrink-0" />
                                </Tooltip>
                            {/if}
                        </div>
                        {#if field.type === 'select' && currencyChoice(field.key, field.options)}
                            <!-- A select of currencies (CoinGecko's `vs_currency`): searchable, with the flags (87 FIX-1). -->
                            <CurrencySearchSelect
                                value={paramsValues[field.key] ?? field.default ?? ''}
                                allowedCurrencies={currencyChoice(field.key, field.options) ?? undefined}
                                disabled={disabled || readonly}
                                dropdownPosition="auto"
                                testId="param-{field.key}"
                                onchange={(v) => handleParamChange(field.key, v)}
                            />
                        {:else if field.type === 'select' && field.options}
                            <SimpleSelect
                                value={paramsValues[field.key] ?? field.default ?? ''}
                                options={formattedFieldOptions[field.key] ?? field.options.map((o: string) => ({value: o, label: o}))}
                                disabled={disabled || readonly}
                                dropdownPosition="auto"
                                onchange={(v) => handleParamChange(field.key, v)}
                            />
                        {:else if field.type === 'currency'}
                            <CurrencySearchSelect value={paramsValues[field.key] ?? field.default ?? ''} disabled={disabled || readonly} dropdownPosition="auto" placeholder={field.placeholder ?? ''} onchange={(v) => handleParamChange(field.key, v)} />
                        {:else if field.type === 'number'}
                            <input
                                id="param-{field.key}"
                                data-testid="param-{field.key}"
                                type="number"
                                use:numericArrows
                                value={paramsValues[field.key] ?? field.default ?? ''}
                                placeholder={field.placeholder ?? ''}
                                oninput={(e) => {
                                    const el = e.currentTarget;
                                    handleParamChange(field.key, Number(el.value));
                                }}
                                disabled={disabled || readonly}
                                class="w-full px-3 py-2 text-sm border border-lf-input hover:border-lf-input-hover rounded-lg
                                           bg-lf-field text-lf-primary placeholder:text-lf-placeholder
                                           focus:outline-none focus:ring-2 focus:ring-lf-focus/50
                                           disabled:opacity-50"
                            />
                        {:else}
                            <input
                                id="param-{field.key}"
                                data-testid="param-{field.key}"
                                type="text"
                                value={paramsValues[field.key] ?? field.default ?? ''}
                                placeholder={field.placeholder ?? ''}
                                oninput={(e) => {
                                    const el = e.currentTarget;
                                    handleParamChange(field.key, el.value);
                                }}
                                disabled={disabled || readonly}
                                class="w-full px-3 py-2 text-sm border border-lf-input hover:border-lf-input-hover rounded-lg
                                           bg-lf-field text-lf-primary placeholder:text-lf-placeholder
                                           focus:outline-none focus:ring-2 focus:ring-lf-focus/50
                                           disabled:opacity-50"
                            />
                        {/if}
                    </div>
                {/each}
            </div>
        {/if}

        <!-- ═══ Test Configuration ═══ -->
        {#if !isAutoGenerated || providerCode === 'scheduled_investment'}
            {#if !readonly}
                <div class="flex items-center gap-3">
                    <Button
                        label={$t('assets.provider.testConfig')}
                        icon={Play}
                        busy={testStatus === 'testing'}
                        busyLabel={$t('assets.provider.testing')}
                        disabled={!providerCode || (!identifier && !isAutoGenerated) || disabled}
                        data-testid="provider-test-config"
                        data-status={testStatus}
                        onclick={testConfiguration}
                    />
                </div>
            {/if}

            <!-- Test results -->
            {#if testResults.length > 0 || testStatus === 'testing'}
                <div class="flex flex-col gap-1.5 pl-3 border-l-2 {testStatus === 'passed' ? (testResults.some((r) => r.status === 'warning') ? 'border-lf-warning' : 'border-lf-success') : testStatus === 'failed' ? 'border-lf-danger' : 'border-lf-subtle'}">
                    {#each testResults as result}
                        <Tooltip
                            html={(() => {
                                void $currencyStoreVersion;
                                return buildProbeTooltipHtml(result, {date: $t('common.date'), currentPrice: $t('common.currentPrice'), close: $t('dataEditor.col.close')});
                            })()}
                            position="top"
                        >
                            <div class="flex flex-wrap items-baseline gap-x-2 gap-y-0.5 text-sm" data-testid="provider-test-result" data-operation={result.operation} data-status={result.status}>
                                {#if result.status === 'warning'}
                                    <AlertTriangle size={14} class="text-lf-warning shrink-0 self-center" />
                                {:else if result.success}
                                    <CheckCircle2 size={14} class="text-lf-success shrink-0 self-center" />
                                {:else}
                                    <AlertCircle size={14} class="text-lf-danger shrink-0 self-center" />
                                {/if}
                                <span class="text-lf-secondary">{result.label}:</span>
                                <span class={result.status === 'warning' ? 'text-lf-warning' : result.success ? 'text-lf-success' : 'text-lf-danger'}>
                                    {result.summary ?? result.detail ?? '—'}
                                </span>
                                <span class="text-xs text-lf-muted shrink-0">
                                    ({formatFixed(result.execution_time_ms / 1000, 2)}s)
                                </span>
                                {#if result.status === 'error' && result.detail}
                                    <Button
                                        label={$t('assets.probe.copyErrorDetail')}
                                        icon={ClipboardCopy}
                                        display="icon"
                                        variant="ghost"
                                        size="xs"
                                        class="ml-auto"
                                        data-testid="provider-test-result-copy"
                                        onclick={async (e) => {
                                            e.stopPropagation();
                                            try {
                                                await writeTextToClipboard(result.detail ?? '');
                                                toasts.info($t('common.copiedToClipboard'));
                                            } catch {
                                                /* clipboard not available */
                                            }
                                        }}
                                    />
                                {/if}
                            </div>
                        </Tooltip>
                    {/each}
                    {#if testStatus === 'testing'}
                        <div class="flex items-center gap-2 text-sm text-lf-muted">
                            <Loader2 size={14} class="animate-spin" />
                            <span>{$t('assets.provider.testing')}</span>
                        </div>
                    {/if}
                    {#if testResults.length > 0 && testStatus !== 'testing'}
                        <div class="text-xs text-lf-muted pt-1">
                            {$t('assets.probe.totalTime')}: {formatFixed(totalExecutionMs / 1000, 2)}s
                        </div>
                    {/if}
                </div>
                {#if showScopeNote}
                    <!-- C-90: the probe reads only the last few days, creating the asset downloads its whole history. -->
                    <p class="flex items-start gap-1.5 pl-3 text-xs text-lf-muted" data-testid="provider-test-scope-note">
                        <Info size={12} class="mt-0.5 shrink-0" />
                        <span>{$t('assets.probe.scopeNote')}</span>
                    </p>
                {/if}
            {:else if testStatus === 'not_tested' && providerCode && identifier}
                <div class="flex items-center gap-2 text-xs text-lf-muted">
                    <Circle size={12} />
                    <span>{$t('assets.probe.notTested')}</span>
                </div>
            {/if}
        {/if}

        <!-- ═══ URLs ═══ -->
        <div class="space-y-3">
            <!-- Provider URL (hidden for AUTO_GENERATED) -->
            {#if !isAutoGenerated}
                <div>
                    <label for="provider-url-readonly" class="block text-xs font-medium text-lf-muted mb-1">
                        {$t('assets.provider.providerUrl')}
                    </label>
                    <div class="flex gap-1.5">
                        <input
                            id="provider-url-readonly"
                            type="text"
                            value={providerUrl ?? ''}
                            disabled
                            class="flex-1 px-3 py-2 text-sm border border-lf-subtle rounded-lg
                                       bg-lf-panel text-lf-muted
                                       cursor-not-allowed"
                        />
                        {#if providerUrl}
                            <a href={providerUrl} target="_blank" rel="noopener noreferrer" class="shrink-0 flex items-center px-2 py-2 text-lf-muted hover:text-lf-link transition-colors">
                                <ExternalLink size={14} />
                            </a>
                        {/if}
                    </div>
                </div>
            {/if}
        </div>

        {#if lastFetchAt && savedProviderCode && providerCode === savedProviderCode}
            <p class="text-xs text-lf-muted" data-testid="provider-last-fetch" data-value={lastFetchAt}>{$t('assets.provider.lastUpdate', {values: {date: formatDateTime(lastFetchAt)}})}</p>
        {/if}
    {/if}
</div>

{#if settingsEntry}
    <!-- «Configure» (CP11): the provider's settings over the asset dialog; a save refreshes the badge. -->
    <PluginSettingsModal
        family="asset"
        onClose={() => (configureOpen = false)}
        onSaved={(fresh) => {
            settingsEntry = fresh;
            // N3b: the list says who is configured; read it again, so the triangle and the options follow the save
            void loadProviders();
        }}
        open={configureOpen}
        pluginCode={settingsCode}
        pluginName={settingsName}
    />
{/if}

{#if settingUp !== null}
    <!-- A switched-off provider in the choice (N3b): why it cannot be chosen; a save in «Configure» reads the list again. -->
    <PluginNotConfiguredModal family="asset" onClose={() => (settingUp = null)} onSaved={() => void loadProviders()} open={true} pluginCode={settingUp.code} pluginName={settingUp.name} readiness={settingUp} />
{/if}
