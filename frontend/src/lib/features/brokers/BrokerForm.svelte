<script lang="ts">
    /**
     * BrokerForm - Form for creating or editing a broker
     */
    import {createEventDispatcher, onMount} from 'svelte';
    import {_} from '$lib/i18n';
    import {userSettings} from '$lib/stores/app/settings';
    import {CurrencySearchSelect, ImportPluginSelect} from '$lib/components/ui/select';
    import Tooltip from '$lib/components/ui/feedback/Tooltip.svelte';
    import BrokerIcon from '$lib/components/ui/display/BrokerIcon.svelte';
    import {ImagePickerWrapper} from '$lib/components/ui/media';
    import SingleDatePicker from '$lib/components/ui/date/SingleDatePicker.svelte';
    import {Info, Plus, Trash2, Upload} from 'lucide-svelte';

    import {numericArrows} from '$lib/actions/numericArrows';
    import {guideAnchor} from '$lib/features/onboarding/guideAnchors.svelte';
    import BrokerOperatingProfileBox from './profile/BrokerOperatingProfileBox.svelte';
    import {draftsEqual, fromDraft, profileProblems, type OperatingProfileDocument, type ProfileDraft} from './profile/brokerOperatingProfile';
    type _DispatchEvents = {
        submit: {
            name: string;
            description?: string;
            portal_url?: string;
            icon_url?: string;
            default_import_plugin?: string;
            allow_cash_overdraft: boolean;
            allow_asset_shorting: boolean;
            is_active: boolean;
            opened_at?: string;
            initial_balances?: Array<{code: string; amount: number}>;
            operating_profile?: OperatingProfileDocument | null;
        };
        cancel: void;
        profilechange: void;
    };
    const dispatch = createEventDispatcher();

    // Props
    export let mode: 'create' | 'edit' = 'create';
    export let initialData: {
        name?: string;
        description?: string | null;
        portal_url?: string | null;
        icon_url?: string | null;
        default_import_plugin?: string | null;
        allow_cash_overdraft?: boolean;
        allow_asset_shorting?: boolean;
        is_active?: boolean;
        opened_at?: string | null;
    } = {};
    export let loading = false;
    export let tourPreview = false;
    /**
     * The broker's operating profile as read by the modal (P2 of project 67, D8 b), in a prop of its own: `initialData` and its
     * reset stay as they are. Edit mode only; `operatingProfileState` says whether the reading is in, failed or on its way.
     */
    export let operatingProfile: ProfileDraft | null = null;
    export let operatingProfileState: 'idle' | 'loading' | 'ready' | 'failed' = 'idle';

    // The panel's latest draft; a new reading starts it again.
    let profileDraft: ProfileDraft | null = null;
    let profileRead: ProfileDraft | null = null;
    $: if (operatingProfile !== profileRead) {
        profileRead = operatingProfile;
        profileDraft = operatingProfile;
    }

    // A profile field the backend would refuse (D4): the save is off and the panel says why.
    $: profileBlocked = mode === 'edit' && operatingProfileState === 'ready' && profileDraft !== null && profileProblems(profileDraft).length > 0;

    function profileChanged(next: ProfileDraft) {
        profileDraft = next;
        dispatch('profilechange');
    }

    /** The key `operating_profile`, only when the panel is ready and changed (D5): an untouched panel never overwrites the stored profile. */
    function profileField(): {operating_profile?: OperatingProfileDocument | null} {
        if (mode !== 'edit' || operatingProfileState !== 'ready' || !operatingProfile || !profileDraft) return {};
        if (draftsEqual(profileDraft, operatingProfile)) return {};
        return {operating_profile: fromDraft(profileDraft)};
    }

    // Debug flag - set to false in production
    const DEBUG = false;

    function log(...args: any[]) {
        if (DEBUG) console.log('[BrokerForm]', ...args);
    }

    // Get today's date in YYYY-MM-DD format
    function getTodayDate(): string {
        return new Date().toISOString().split('T')[0];
    }

    // Parse date from backend (may be ISO datetime) to YYYY-MM-DD
    function parseDate(dateStr: string | null | undefined): string {
        if (!dateStr) return '';
        // Try to parse as date
        try {
            const d = new Date(dateStr);
            if (isNaN(d.getTime())) return '';
            return d.toISOString().split('T')[0];
        } catch {
            return '';
        }
    }

    // Form state - use reactive statements to sync with initialData
    let name = '';
    let description = '';
    let portalUrl = '';
    let iconUrl = '';
    let defaultImportPlugin = '';
    let allowOverdraft = false;
    let allowShorting = false;
    let isActive = true;
    let openedAt = '';

    // Track initialData key to detect when it changes
    $: initialDataKey = JSON.stringify(initialData);
    let prevInitialDataKey = '';

    // Reset form when initialData changes
    $: if (initialDataKey !== prevInitialDataKey) {
        log('initialDataKey changed:', prevInitialDataKey.slice(0, 50), '->', initialDataKey.slice(0, 50));
        prevInitialDataKey = initialDataKey;
        resetForm();
    }

    function resetForm() {
        log('resetForm called with initialData:', initialData);
        name = initialData.name ?? '';
        description = initialData.description ?? '';
        portalUrl = initialData.portal_url ?? '';
        iconUrl = initialData.icon_url ?? '';
        defaultImportPlugin = initialData.default_import_plugin ?? '';
        allowOverdraft = initialData.allow_cash_overdraft ?? false;
        allowShorting = initialData.allow_asset_shorting ?? false;
        isActive = initialData.is_active ?? true;
        openedAt = parseDate(initialData.opened_at) || (mode === 'create' ? getTodayDate() : '');
        log('Form fields set to:', {name, description, portalUrl, iconUrl, defaultImportPlugin, allowOverdraft, allowShorting, isActive, openedAt});
    }

    // Initial balances (only for create mode)
    let initialBalances: Array<{code: string; amount: number}> = [];
    let previousTourPreview = false;

    // Load user settings on mount
    onMount(async () => {
        // Bug 2 fix: Load user settings if not already available
        // This ensures base_currency is available for the initial balance selector
        if (!$userSettings) {
            await userSettings.load();
        }
    });

    // Validation
    $: isValid = name.trim().length >= 1 && name.trim().length <= 100;

    // Check for duplicate currencies in initial balances
    $: hasDuplicateCurrencies = new Set(initialBalances.map((b) => b.code)).size !== initialBalances.length;

    // Get user's default currency
    $: defaultCurrency = $userSettings?.base_currency ?? 'EUR';

    $: if (tourPreview !== previousTourPreview) {
        previousTourPreview = tourPreview;
        initialBalances = tourPreview && mode === 'create' ? [{code: defaultCurrency, amount: 0}] : [];
    }

    // Image picker state (uses ImagePickerWrapper)
    let showImagePicker = false;

    function handleImagePickerChange(url: string) {
        iconUrl = url;
        showImagePicker = false;
    }

    function addBalance() {
        // First balance uses user's default currency, subsequent ones find unused
        const usedCodes = new Set(initialBalances.map((b) => b.code));
        let newCode = defaultCurrency;

        if (usedCodes.has(defaultCurrency)) {
            // Find a common currency not already used
            const commonCurrencies = ['EUR', 'USD', 'GBP', 'CHF', 'JPY', 'CAD', 'AUD', 'CNY'];
            const available = commonCurrencies.find((c) => !usedCodes.has(c));
            newCode = available ?? 'EUR';
        }

        initialBalances = [
            ...initialBalances,
            {
                code: newCode,
                amount: 0,
            },
        ];
    }

    function removeBalance(index: number) {
        initialBalances = initialBalances.filter((_, i) => i !== index);
    }

    function handleSubmit() {
        if (!isValid || loading) return;

        // Filter out zero/negative amounts
        const validBalances = initialBalances.filter((b) => b.amount > 0);

        // For edit mode: send empty string "" to clear fields, undefined to skip update
        // For create mode: undefined means "don't include field"
        const trimmedDescription = description.trim();
        const trimmedPortalUrl = portalUrl.trim();
        const trimmedIconUrl = iconUrl.trim();
        const trimmedPlugin = defaultImportPlugin?.trim() || '';
        if (profileBlocked) return;

        dispatch('submit', {
            name: name.trim(),
            // In edit mode, empty string means "clear field"
            // In create mode, undefined means "don't include"
            description: mode === 'edit' ? trimmedDescription || '' : trimmedDescription || undefined,
            portal_url: mode === 'edit' ? trimmedPortalUrl || '' : trimmedPortalUrl || undefined,
            icon_url: mode === 'edit' ? trimmedIconUrl || '' : trimmedIconUrl || undefined,
            default_import_plugin: mode === 'edit' ? trimmedPlugin || '' : trimmedPlugin || undefined,
            allow_cash_overdraft: allowOverdraft,
            allow_asset_shorting: allowShorting,
            is_active: isActive,
            opened_at: openedAt || undefined,
            initial_balances: mode === 'create' && validBalances.length > 0 ? validBalances : undefined,
            ...profileField(),
        });
    }

    function handleCancel() {
        dispatch('cancel');
    }
</script>

<form class="space-y-5 text-lf-primary" class:pointer-events-none={tourPreview} inert={tourPreview} on:submit|preventDefault={handleSubmit}>
    <!-- Name -->
    <div>
        <label class="block text-sm font-medium text-lf-secondary mb-1" for="broker-name">
            {$_('common.name')} *
        </label>
        <input
            bind:value={name}
            class="w-full px-3 py-2 border {name.length > 0 && name.trim().length === 0
                ? 'border-lf-danger'
                : 'border-lf-input hover:border-lf-input-hover'} bg-lf-field text-lf-primary placeholder:text-lf-placeholder rounded-lg focus:ring-2 focus:ring-lf-focus focus:border-lf-focus transition-colors"
            data-testid="broker-name-input"
            id="broker-name"
            maxlength="100"
            minlength="1"
            placeholder={$_('brokers.namePlaceholder')}
            required
            type="text"
        />
    </div>

    <!-- Description -->
    <div>
        <label class="block text-sm font-medium text-lf-secondary mb-1" for="broker-description">
            {$_('common.description')}
        </label>
        <textarea
            bind:value={description}
            class="w-full px-3 py-2 border border-lf-input hover:border-lf-input-hover bg-lf-field text-lf-primary placeholder:text-lf-placeholder rounded-lg focus:ring-2 focus:ring-lf-focus focus:border-lf-focus transition-colors resize-none"
            id="broker-description"
            maxlength="500"
            placeholder={$_('brokers.descriptionPlaceholder')}
            rows="3"
        ></textarea>
    </div>

    <!-- Default Import Plugin (moved up) -->
    <div data-testid="broker-default-plugin" use:guideAnchor={'broker.plugin'}>
        <label class="block text-sm font-medium text-lf-secondary mb-1" for="broker-plugin">
            {$_('brokers.defaultImportPlugin')}
        </label>
        <ImportPluginSelect bind:value={defaultImportPlugin} placeholder={$_('brokers.selectPlugin')} />
        <p class="text-xs text-lf-muted mt-1">{$_('brokers.defaultImportPluginHint')}</p>
    </div>

    <!-- Portal URL -->
    <div>
        <label class="block text-sm font-medium text-lf-secondary mb-1" for="broker-portal">
            {$_('brokers.portalUrl')}
        </label>
        <input
            bind:value={portalUrl}
            class="w-full px-3 py-2 border border-lf-input hover:border-lf-input-hover bg-lf-field text-lf-primary placeholder:text-lf-placeholder rounded-lg focus:ring-2 focus:ring-lf-focus focus:border-lf-focus transition-colors"
            id="broker-portal"
            placeholder={$_('brokers.portalUrlPlaceholder')}
            type="url"
        />
    </div>

    <!-- Icon -->
    <div>
        <span class="block text-sm font-medium text-lf-secondary mb-1">
            {$_('brokers.iconUrl')}
        </span>
        <div class="flex items-center gap-3">
            <!-- Clickable Icon Preview - opens AssetPickerModal -->
            <!-- svelte-ignore a11y_click_events_have_key_events -->
            <!-- svelte-ignore a11y_no_static_element_interactions -->
            <div class="icon-picker-trigger group relative cursor-pointer" data-testid="broker-icon-trigger" use:guideAnchor={'broker.icon'} on:click={() => (showImagePicker = true)} title={$_('uploads.selectIcon') || 'Select Icon'}>
                <BrokerIcon altText="Icon" {iconUrl} pluginCode={defaultImportPlugin} {portalUrl} size="lg" />
                <div class="absolute inset-0 rounded-full bg-lf-overlay opacity-0 group-hover:opacity-100 flex items-center justify-center transition-opacity">
                    <Upload class="text-lf-on-overlay" size={16} />
                </div>
            </div>
            <div class="flex-1 min-w-0">
                <p class="text-xs text-lf-muted">{$_('brokers.iconUrlHint')}</p>
                {#if iconUrl}
                    <p class="text-xs text-lf-muted mt-0.5 truncate" title={iconUrl}>{iconUrl}</p>
                {/if}
            </div>
        </div>
    </div>

    <!-- Account Status: Opened At + Is Active Toggle (same row) -->
    <div class="flex flex-col sm:flex-row sm:items-end gap-4">
        <!-- Opened At -->
        <div class="flex-1">
            <SingleDatePicker
                value={openedAt}
                onchange={(d) => {
                    openedAt = d;
                }}
                label={$_('brokers.openedAt')}
                allowFuture={false}
            />
        </div>

        <!-- Is Active Toggle -->
        <div class="flex items-center gap-3 pb-2">
            <span class="text-sm text-lf-secondary">{$_('brokers.isActive')}</span>
            <button
                aria-checked={isActive}
                aria-label={$_('brokers.isActive')}
                class="relative inline-flex h-6 w-11 flex-shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 ease-in-out focus:outline-none focus:ring-2 focus:ring-lf-focus focus:ring-offset-2"
                class:bg-lf-switch-off={!isActive}
                class:bg-lf-checked={isActive}
                on:click={() => (isActive = !isActive)}
                role="switch"
                type="button"
            >
                <span class="pointer-events-none inline-block h-5 w-5 transform rounded-full {isActive ? 'bg-lf-switch-knob-on' : 'bg-lf-switch-knob-off border border-lf-input'} shadow ring-0 transition duration-200 ease-in-out" class:translate-x-0={!isActive} class:translate-x-5={isActive}></span>
            </button>
        </div>
    </div>

    <!-- Trading Flags (vertical layout with instant tooltips) -->
    <div class="space-y-3 border border-lf-subtle rounded-lg p-4 bg-lf-panel">
        <h4 class="text-sm font-medium text-lf-secondary mb-2">{$_('brokers.tradingOptions')}</h4>

        <!-- Allow Leveraged Buying -->
        <div class="flex items-start gap-3">
            <label class="flex items-center gap-2 cursor-pointer flex-1">
                <input bind:checked={allowOverdraft} class="w-4 h-4 text-lf-link rounded focus:ring-lf-focus" type="checkbox" />
                <span class="text-sm text-lf-secondary">{$_('brokers.allowOverdraft')}</span>
            </label>
            {#if !allowOverdraft}
                <Tooltip text={$_('brokers.allowOverdraftHint')} label={$_('common.aboutLabel', {values: {label: $_('brokers.allowOverdraft')}})} position="left" maxWidth="320px">
                    <span class="p-1 text-lf-muted hover:text-lf-secondary cursor-help">
                        <Info size={16} />
                    </span>
                </Tooltip>
            {/if}
        </div>
        {#if allowOverdraft}
            <p class="text-xs text-lf-muted ml-6 -mt-1">{$_('brokers.allowOverdraftHint')}</p>
        {/if}

        <!-- Allow Short Selling -->
        <div class="flex items-start gap-3">
            <label class="flex items-center gap-2 cursor-pointer flex-1">
                <input bind:checked={allowShorting} class="w-4 h-4 text-lf-link rounded focus:ring-lf-focus" type="checkbox" />
                <span class="text-sm text-lf-secondary">{$_('brokers.allowShorting')}</span>
            </label>
            {#if !allowShorting}
                <Tooltip text={$_('brokers.allowShortingHint')} label={$_('common.aboutLabel', {values: {label: $_('brokers.allowShorting')}})} position="left" maxWidth="320px">
                    <span class="p-1 text-lf-muted hover:text-lf-secondary cursor-help">
                        <Info size={16} />
                    </span>
                </Tooltip>
            {/if}
        </div>
        {#if allowShorting}
            <p class="text-xs text-lf-muted ml-6 -mt-1">{$_('brokers.allowShortingHint')}</p>
        {/if}
    </div>

    <!-- Operating profile (edit only, P2 of project 67): the shared panel, every group shown -->
    {#if mode === 'edit'}
        <div class="space-y-3 border border-lf-subtle rounded-lg p-4 bg-lf-panel" data-testid="broker-operating-profile" data-state={operatingProfileState}>
            <div class="flex flex-wrap items-baseline justify-between gap-2">
                <h4 class="text-sm font-medium text-lf-secondary">{$_('brokers.operatingProfile.title')}</h4>
                <span class="text-xs text-lf-muted">{$_('brokers.operatingProfile.usedBy')}</span>
            </div>
            <p class="text-xs text-lf-muted">{$_('brokers.operatingProfile.help')}</p>
            {#if operatingProfileState === 'failed'}
                <p class="text-sm text-lf-warning" data-testid="broker-operating-profile-unavailable">{$_('brokers.operatingProfile.unavailable')}</p>
            {:else if operatingProfileState === 'ready' && operatingProfile}
                {#if profileBlocked}
                    <p class="text-sm text-lf-danger" role="alert" data-testid="broker-operating-profile-problems">{$_('brokers.operatingProfile.problems.fixBeforeSaving')}</p>
                {/if}
                <BrokerOperatingProfileBox draft={operatingProfile} disabled={loading} onchange={profileChanged} />
            {:else}
                <p class="text-sm text-lf-muted" data-testid="broker-operating-profile-loading">{$_('brokers.operatingProfile.loading')}</p>
            {/if}
        </div>
    {/if}

    <!-- Initial Balances (only for create mode) -->
    {#if mode === 'create'}
        <div class="border-t border-lf-subtle pt-5">
            <div class="flex items-center justify-between mb-3">
                <div>
                    <h4 class="text-sm font-medium text-lf-secondary">{$_('brokers.initialBalances')}</h4>
                    <p class="text-xs text-lf-muted mt-0.5">{$_('brokers.initialBalancesHint')}</p>
                </div>
                <button type="button" on:click={addBalance} class="flex items-center space-x-1 px-3 py-1.5 text-sm bg-lf-selected text-lf-link rounded-lg hover:bg-lf-checked/20 transition-colors disabled:opacity-50">
                    <Plus size={16} />
                    <span>{$_('brokers.addCurrency')}</span>
                </button>
            </div>

            {#if initialBalances.length > 0}
                <div class="space-y-3">
                    {#each initialBalances as balance, i (i)}
                        <div class="flex items-center gap-2" use:guideAnchor={'brokers.currency'} data-testid="broker-tour-currency">
                            <!-- Amount first (60% width) -->
                            <div class="flex-[6]">
                                <input
                                    type="number"
                                    use:numericArrows
                                    step="0.01"
                                    min="0"
                                    bind:value={balance.amount}
                                    placeholder={$_('brokers.amount')}
                                    class="w-full px-3 py-2 border border-lf-input hover:border-lf-input-hover bg-lf-field text-lf-primary placeholder:text-lf-placeholder rounded-lg focus:ring-2 focus:ring-lf-focus focus:border-lf-focus h-[42px]"
                                />
                            </div>

                            <!-- Currency Select (40% width, dropdown opens upward) -->
                            <div class="flex-[4] min-w-[120px]">
                                <CurrencySearchSelect bind:value={balance.code} placeholder={$_('settings.selectCurrency')} dropdownPosition="top" />
                            </div>

                            <!-- Remove -->
                            <button type="button" on:click={() => removeBalance(i)} class="p-2 text-lf-muted hover:text-lf-danger hover:bg-lf-danger-soft rounded-lg transition-colors shrink-0">
                                <Trash2 size={18} />
                            </button>
                        </div>
                    {/each}
                </div>

                {#if hasDuplicateCurrencies}
                    <p class="text-sm text-lf-warning mt-2">⚠️ {$_('brokers.duplicateCurrencies')}</p>
                {/if}
            {/if}
        </div>
    {/if}
</form>

<!-- Image Picker (AssetPicker + ImageEditModal combined) -->
<ImagePickerWrapper circularPreview={true} filterImages={true} initialUrl={iconUrl} oncancel={() => (showImagePicker = false)} onchange={handleImagePickerChange} open={showImagePicker} preset="broker-icon" title={$_('uploads.selectIcon') || 'Select Icon'} />

<!-- Actions (sempre visibili - fuori dal form scrollabile) -->
<div class="flex items-center justify-end space-x-3 pt-4 mt-4 border-t border-lf-subtle bg-lf-card sticky bottom-0 pb-4 px-4 -mx-4 -mb-4 rounded-b-2xl">
    <button class="px-4 py-2 text-lf-secondary hover:bg-lf-hover rounded-lg transition-colors" disabled={loading} on:click={handleCancel} type="button">
        {$_('common.cancel')}
    </button>
    {#if !tourPreview}
        <button
            class="px-4 py-2 bg-lf-action text-lf-on-action rounded-lg hover:bg-lf-action-hover transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            data-testid="broker-form-submit"
            disabled={!isValid || loading || hasDuplicateCurrencies || profileBlocked}
            on:click={handleSubmit}
            type="button"
        >
            {#if loading}
                <span class="inline-flex items-center space-x-2">
                    <span class="animate-spin">⏳</span>
                    <span>{$_('common.loading')}</span>
                </span>
            {:else}
                {mode === 'create' ? $_('common.create') : $_('common.save')}
            {/if}
        </button>
    {/if}
</div>
