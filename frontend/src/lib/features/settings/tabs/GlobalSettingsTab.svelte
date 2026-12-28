<script lang="ts">
    import {translateOr} from '$lib/utils/core/translateOr';
    import {_, LANGUAGE_OPTIONS} from '$lib/i18n';
    import {currentLanguage} from '$lib/stores/app/language';
    import {zodiosApi} from '$lib/api';
    import {isAxiosError} from 'axios';
    import {onMount, tick, untrack} from 'svelte';
    import {page} from '$app/stores';
    import {debug} from '$lib/debug';
    import {BarChart3, CircleEllipsis, Clock, Database, Info, Lock, RefreshCw, Settings, Shield, ShieldOff, Unlock, Users} from 'lucide-svelte';
    import {type SelectOption} from '$lib/components/ui/select';
    import {LINE_SHAPES} from '$lib/components/charts/lineShape';
    import type {GlobalSetting} from '$lib/types';
    import {globalSettings} from '$lib/stores/app/globalSettings';
    import {userSettings} from '$lib/stores/app/settings';
    import {instanceConfig} from '$lib/features/instance/instanceConfig.svelte';
    import {managedConfirmed} from '$lib/features/instance/profile';
    import {REGISTRATION_KEY, REGISTRATION_VARIABLE, lockedByEnv, refreshRegistrationConfig, registrationModeOptions} from '$lib/features/settings/registrationMode';
    import PasswordLoginConfirm from '$lib/features/settings/PasswordLoginConfirm.svelte';
    import {PASSWORD_LOGIN_KEY, PASSWORD_LOGIN_VARIABLE, isChoosable, leftOutBy, narrowing, passwordLoginOptions, passwordLoginRefusal, readPasswordLogin, refreshPasswordLoginConfig, refusedChoices, type Narrowing, type PasswordLoginState} from '$lib/features/settings/passwordLoginMode';
    import {signInDoor} from '$lib/features/auth/signInDoor';
    import ReasonRemedy from '$lib/features/auth/ReasonRemedy.svelte';
    import {logLocalError} from '$lib/api/apiErrorConsole';
    import {extractErrorMessage} from '$lib/utils/trySave';
    import LoadingSpinner from '$lib/components/ui/feedback/LoadingSpinner.svelte';
    import InfoBanner from '$lib/components/ui/feedback/InfoBanner.svelte';
    import {notify} from '$lib/stores/app/notify.svelte';
    import SettingToggle from '$lib/features/settings/SettingToggle.svelte';
    import SettingNumber from '$lib/features/settings/SettingNumber.svelte';
    import SettingSelect from '$lib/features/settings/SettingSelect.svelte';
    import SettingCurrency from '$lib/features/settings/SettingCurrency.svelte';
    import SettingTheme from '$lib/features/settings/SettingTheme.svelte';
    import SettingActions from '$lib/features/settings/SettingActions.svelte';
    import SettingBulkActions from '$lib/features/settings/SettingBulkActions.svelte';
    import SettingsCategoryNav from '$lib/features/settings/SettingsCategoryNav.svelte';
    import {securityChecks} from '$lib/features/settings/security/securityChecks.svelte';
    import SchedulerConfigModal from '$lib/features/settings/SchedulerConfigModal.svelte';
    import SchedulerLogModal from '$lib/features/settings/SchedulerLogModal.svelte';
    import CachePanel from '$lib/features/settings/CachePanel.svelte';
    import {ConfirmModal} from '$lib/components/table';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {pendingSchedulerRetry} from '$lib/features/settings/schedulerRetry';
    import {getInstanceStorage} from '$lib/features/backup/backupApi';
    import {SETTINGS_FIELD_PARAM} from '$lib/features/settings/settingsPaths';
    import DocsLink from '$lib/components/ui/DocsLink.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';

    // Props
    interface Props {
        canEdit?: boolean;
    }

    let {canEdit = false}: Props = $props();

    // Default values for global settings
    const SETTING_DEFAULTS: Record<string, string> = {
        session_ttl_hours: '24',
        registration_mode: 'invite',
        password_login: 'on',
        require_email_verification: 'false',
        max_file_upload_mb: '10',
        scheduler_enabled: 'true',
        scheduler_current_price_frequency_minutes: '10',
        scheduler_history_sync_times: '06:00,23:00',
        scheduler_history_sync_days: 'mon,tue,wed,thu,fri,sat',
        scheduler_history_sync_horizon_days: '14',
        default_currency: 'EUR',
        default_language: 'en',
        default_theme: 'auto',
        default_chart_line_shape: 'segments',
        storage_limit_mb: '0',
        update_check_enabled: 'true',
    };

    // Category definitions with icons
    interface Category {
        id: string;
        icon: any;
        keys: string[];
    }

    // The space limit (FB-29, lot B10): a row of its own here, and still in Files › Advanced, where the space bar shows it.
    const STORAGE_LIMIT_KEY = 'storage_limit_mb';
    // The check for a newer release (PV-U1): off and locked on a managed instance, which its hosting provider updates.
    const UPDATE_CHECK_KEY = 'update_check_enabled';

    const baseCategories: Category[] = [
        {id: 'session', icon: Clock, keys: ['session_ttl_hours']},
        {id: 'security', icon: Shield, keys: ['registration_mode', PASSWORD_LOGIN_KEY, 'require_email_verification']},
        {id: 'sync', icon: RefreshCw, keys: ['scheduler_enabled', UPDATE_CHECK_KEY]},
        {id: 'memory', icon: Database, keys: ['max_file_upload_mb', STORAGE_LIMIT_KEY]},
        {id: 'defaults', icon: Users, keys: ['default_currency', 'default_language', 'default_theme', 'default_chart_line_shape']},
    ];
    const otherCategory: Category = {id: 'other', icon: CircleEllipsis, keys: []};

    /** The settings that can switch a thing to look at on or off (CF-7d): saving one reads them again. */
    const ATTENTION_KEYS = new Set([STORAGE_LIMIT_KEY, 'scheduler_enabled']);
    function refreshAttention(keys: string[]): void {
        if (keys.some((key) => ATTENTION_KEYS.has(key))) void securityChecks.reload();
    }

    // Keys managed exclusively via SchedulerConfigModal — never shown as raw fields
    // Same for the clean-up of the kept backups (FB-24), which the Backup section edits.
    const SCHEDULER_HIDDEN_KEYS = new Set([
        'scheduler_current_price_frequency_minutes',
        'scheduler_history_sync_times',
        'scheduler_history_sync_days',
        'scheduler_history_sync_horizon_days',
        'scheduler_profile_read_days',
        'scheduler_profile_read_times',
        'scheduler_timezone',
        'backup_cleanup_max_mb',
        'backup_cleanup_max_days',
    ]);

    // Placeholder settings: rendered read-only with a "Coming soon" badge until the feature lands
    const PLACEHOLDER_KEYS = new Set<string>();

    // Email verification turns on only while an email with a link can go out (workstream E, `GET /system/instance` →
    // `email.links`); turning it off always works. The server refuses the rest with 409 EMAIL_VERIFICATION_UNAVAILABLE.
    const EMAIL_VERIFICATION_KEY = 'require_email_verification';
    let emailLinksReady = $derived(instanceConfig.config.email?.links === true);
    function verificationBlocked(key: string): boolean {
        if (key !== EMAIL_VERIFICATION_KEY || emailLinksReady) return false;
        // Off where it is saved: it cannot go on. Once saved on, it can go off and on again until the next save.
        return settings.find((setting) => setting.key === key)?.value !== 'true';
    }

    // LIBREFOLIO_REGISTRATION pins the registration mode on the server (`GET /system/instance`): the field then shows
    // the mode in force, read-only, and the bulk reset leaves it alone — a save would only meet 409 SETTING_LOCKED_BY_ENV.
    let registrationLocked = $derived(instanceConfig.config.accounts.registration_locked);
    let modeOptions: SelectOption[] = $derived.by(() => {
        $currentLanguage;
        return registrationModeOptions((key) => $_(key));
    });

    // Who may use a password, where there is a sign-in provider: the row shows the rule in force, and follows what the
    // server says of each choice. Without its answer the row is read-only: a choice could leave people out unsaid.
    let passwordLogin = $state<PasswordLoginState | null>(null);
    const passwordLoginReadOnly = $derived(passwordLogin === null || passwordLogin.locked);
    const providerLabel = $derived(signInDoor(instanceConfig.config).label);
    let passwordOptions: SelectOption[] = $derived.by(() => {
        $currentLanguage;
        return passwordLoginOptions(passwordLogin, (key) => $_(key));
    });
    /** A narrower rule waiting for its confirmation, and the save that follows it. */
    let passwordConfirm = $state<{next: Narrowing; save: () => Promise<void>} | null>(null);

    function passwordLoginHint(): string {
        if (passwordLogin?.locked) return $_('settings.lockedByEnv', {values: {variable: PASSWORD_LOGIN_VARIABLE}});
        return `${getSettingHint(PASSWORD_LOGIN_KEY)} ${$_('settings.passwordLogin.everyLinked', {values: {provider: providerLabel}})}`;
    }

    /** Reads the rule again. The row's saved value becomes the rule in force; a choice not saved yet stays, unless it is now refused. */
    async function loadPasswordLogin(): Promise<void> {
        const setting = settings.find((s) => s.key === PASSWORD_LOGIN_KEY);
        if (!setting) return;
        const untouched = editedValues[PASSWORD_LOGIN_KEY] === setting.value;
        try {
            passwordLogin = await readPasswordLogin();
            setting.value = passwordLogin.mode;
        } catch (e) {
            logLocalError('GlobalSettingsTab: the rule on passwords could not be read', e);
            passwordLogin = null;
        }
        if (untouched || passwordLoginReadOnly || !isChoosable(passwordLogin!, editedValues[PASSWORD_LOGIN_KEY])) editedValues[PASSWORD_LOGIN_KEY] = setting.value;
    }

    /** Saves at once, or after a confirmation when the keys narrow the rule on passwords; the accounts it names are read now. */
    async function confirmThenSave(keys: string[], save: () => Promise<void>): Promise<void> {
        if (!keys.includes(PASSWORD_LOGIN_KEY)) return save();
        isSaving = true;
        error = null;
        await loadPasswordLogin();
        isSaving = false;
        if (passwordLogin === null) {
            error = $_('settings.saveFailed');
            return;
        }
        // Refused, or already so, since the page was opened: the row says it, and only the other settings are left to save
        if (!changedKeys.includes(PASSWORD_LOGIN_KEY)) return changedKeys.length > 0 && keys.length > 1 ? save() : undefined;
        const next = narrowing(passwordLogin, editedValues[PASSWORD_LOGIN_KEY]);
        if (next) passwordConfirm = {next, save};
        else await save();
    }

    function confirmPasswordLogin(): void {
        const save = passwordConfirm?.save;
        passwordConfirm = null;
        void save?.();
    }

    // The hosting provider may fix the space limit (`LIBREFOLIO_STORAGE_LIMIT_MB`): the same answer the space bar reads
    // (`GET /backup/instance/storage`, administrators only, as this tab) says so; the field is then read-only, and a save
    // would only meet 409 SETTING_LOCKED_BY_ENV. Unknown until it answers: the server refuses a save anyway.
    let storageLimitLocked = $state(false);

    function isLockedByEnv(key: string): boolean {
        return (key === REGISTRATION_KEY && registrationLocked) || (key === STORAGE_LIMIT_KEY && storageLimitLocked) || (key === UPDATE_CHECK_KEY && managedConfirmed()) || (key === PASSWORD_LOGIN_KEY && passwordLoginReadOnly);
    }

    /** The settings a locked row explains by who decides them, instead of saying what they do. */
    const LOCKED_HINT_KEYS: Record<string, string> = {
        [STORAGE_LIMIT_KEY]: 'storage.limit.locked',
        [UPDATE_CHECK_KEY]: 'updateCheck.settingLocked',
    };

    async function loadStorageLimitLock(): Promise<void> {
        try {
            storageLimitLocked = (await getInstanceStorage())?.limit_locked === true;
        } catch (e) {
            debug.log('GlobalSettingsTab', 'Failed to load the storage limit lock', e);
        }
    }

    let settings: GlobalSetting[] = $state([]);
    let editedValues: Record<string, string> = $state({});
    let isLocked = $state(true);
    let isLoading = $state(true);
    let isSaving = $state(false);
    let error: string | null = $state(null);
    let selectedCategory: string = $state('all');
    let showDiscardConfirm = $state(false);

    // Scheduler UI state
    let showConfigModal = $state(false);
    let showLogModal = $state(false);
    let schedulerState: any = $state(null);
    const schedulerRetry = $derived(pendingSchedulerRetry(schedulerState?.current_price, Date.now()));
    // The runs in a row that raised, of the job failing the most (CF-7d): the line on the status row is for any of the three.
    const failingRuns = $derived(Math.max(0, ...['current_price', 'history_sync', 'profile_read'].map((job) => Number(schedulerState?.[job]?.consecutive_failures ?? 0))));
    let serverTz = $state('');

    // Language options for dropdown
    // The line shape every user who has not chosen one sees (lot UIP): the labels of the shape picker.
    const lineShapeOptions: SelectOption[] = $derived(LINE_SHAPES.map((shape) => ({value: shape, label: $_(shape === 'segments' ? 'chartSettings.lineShapeSegments' : shape === 'steps' ? 'chartSettings.lineShapeSteps' : 'chartSettings.lineShapeSpline')})));

    const languageOptions: SelectOption[] = LANGUAGE_OPTIONS.map((l) => ({
        value: l.code,
        label: l.name,
        icon: l.flag,
    }));

    onMount(async () => {
        debug.log('GlobalSettingsTab', 'onMount');
        void loadStorageLimitLock();
        await loadSettings();
        await loadSchedulerState();
    });

    // `?setting=<key>` (an «Open the settings» link, lot B10): once the list is in, the row of that key is shown in its
    // category, brought into view and highlighted. The lock stays as it is: the administrator opens it by hand, as always
    // (the developer's choice, B10). Applied once per value.
    let highlightedKey = $state('');
    let appliedField = '';
    $effect(() => {
        const key = $page.url.searchParams.get(SETTINGS_FIELD_PARAM) ?? '';
        if (!key || key === appliedField || isLoading) return;
        const target = settings.find((setting) => setting.key === key && !SCHEDULER_HIDDEN_KEYS.has(setting.key));
        if (!target) return;
        appliedField = key;
        selectedCategory = getClaimedCategoryForSetting(key)?.id ?? 'all';
        highlightedKey = key;
        void tick().then(() => document.querySelector(`[data-testid="global-setting-${key}"]`)?.scrollIntoView?.({block: 'center'}));
    });

    // Choosing Sync or Memory is seeing their notices (CF-7e): the dots and numbers that led there go off, the rows
    // keep saying how things are. «All», the view the tab opens on, turns none off: its dots have to say where to look.
    $effect(() => {
        const section = selectedCategory;
        if ((section === 'sync' || section === 'memory') && securityChecks.noticeCount('admin', section) > 0) untrack(() => void securityChecks.see('admin', section));
    });

    async function loadSchedulerState() {
        try {
            const resp = await zodiosApi.axios.get('/api/v1/settings/scheduler/state');
            schedulerState = resp.data;
            serverTz = schedulerState?.server_tz || Intl.DateTimeFormat().resolvedOptions().timeZone;
        } catch (e) {
            debug.log('GlobalSettingsTab', 'Failed to load scheduler state', e);
            serverTz = Intl.DateTimeFormat().resolvedOptions().timeZone;
        }
    }

    async function loadSettings() {
        debug.log('GlobalSettingsTab', 'loadSettings');
        isLoading = true;
        error = null;
        try {
            const response = await zodiosApi.list_global_settings_api_v1_settings_global_get();
            debug.log('GlobalSettingsTab', 'loadSettings response', (response.items || []).length);
            settings = (response.items || []) as GlobalSetting[];
            // Initialize edited values
            editedValues = {};
            for (const setting of settings) {
                editedValues[setting.key] = setting.value;
            }
            await loadPasswordLogin();
        } catch (e) {
            if (isAxiosError(e)) {
                error = extractErrorMessage(e, 'Failed to load settings');
            } else {
                error = 'Failed to load settings';
            }
        } finally {
            isLoading = false;
        }
    }

    // Single setting actions
    const saveSetting = (key: string): Promise<void> => confirmThenSave([key], () => saveKey(key));

    async function saveKey(key: string) {
        isSaving = true;
        error = null;
        try {
            await zodiosApi.axios.patch('/api/v1/settings/global/bulk', {
                items: [{key, value: editedValues[key]}],
            });
            // Update local state
            const setting = settings.find((s) => s.key === key);
            if (setting) {
                setting.value = editedValues[key];
            }
            // Trigger reactivity
            settings = [...settings];

            // Sync globalSettings store
            syncGlobalSettingsStore();
            // The administrator's defaults travel inside the user settings the pages read.
            void userSettings.refresh();
            refreshInstanceConfig([key]);
            refreshAttention([key]);

            const label = getSettingLabel(key);
            notify({
                name: 'settings.global.saved',
                detail: {keys: [key], count: 1},
                toast: {variant: 'success', message: `"${label}" ${$_('settings.savedSuccessfully')}`},
            });
        } catch (e) {
            error = saveErrorMessage(e);
            if (key === PASSWORD_LOGIN_KEY) await loadPasswordLogin();
        } finally {
            isSaving = false;
        }
    }

    function undoSetting(key: string) {
        const setting = settings.find((s) => s.key === key);
        if (setting) {
            editedValues[key] = setting.value;
            editedValues = {...editedValues}; // Trigger reactivity
        }
    }

    function resetSettingToDefault(key: string) {
        if (SETTING_DEFAULTS[key] !== undefined) {
            editedValues[key] = SETTING_DEFAULTS[key];
            editedValues = {...editedValues}; // Trigger reactivity
        }
    }

    // Bulk actions
    const saveAll = (): Promise<void> => confirmThenSave(changedKeys, saveChanged);

    async function saveChanged() {
        const keysToSave = settings.filter((s) => changedKeys.includes(s.key)).map((s) => s.key);
        const savedLabels: string[] = keysToSave.map((key) => getSettingLabel(key));

        isSaving = true;
        error = null;
        try {
            await zodiosApi.axios.patch('/api/v1/settings/global/bulk', {
                items: keysToSave.map((key) => ({key, value: editedValues[key]})),
            });

            for (const key of keysToSave) {
                const setting = settings.find((s) => s.key === key);
                if (setting) {
                    setting.value = editedValues[key];
                }
            }
        } catch (e) {
            error = saveErrorMessage(e);
            if (keysToSave.includes(PASSWORD_LOGIN_KEY)) await loadPasswordLogin();
        }

        // Trigger reactivity
        settings = [...settings];
        isSaving = false;

        if (savedLabels.length > 0 && !error) {
            // Sync globalSettings store
            syncGlobalSettingsStore();
            void userSettings.refresh();
            refreshInstanceConfig(keysToSave);
            refreshAttention(keysToSave);

            // A saved global setting is invisible: the control already showed the new value
            // before Save, so the page looks identical whether the write landed or not.
            // That silence is what made the base-currency change untestable and, worse,
            // unnoticeable. The list of what was actually persisted is the payload.
            notify({
                name: 'settings.global.saved',
                detail: {keys: keysToSave, count: savedLabels.length},
                toast: {variant: 'success', message: `${$_('settings.savedSuccessfully')}:<ul class="mt-1 list-inside list-disc">${savedLabels.map((l) => `<li>${l}</li>`).join('')}</ul>`},
            });
        } else if (error) {
            notify({name: 'settings.global.save.failed', detail: {reason: error}});
        }
    }

    function undoAll() {
        for (const setting of settings) {
            editedValues[setting.key] = setting.value;
        }
        editedValues = {...editedValues}; // Trigger reactivity
    }

    function resetAllToDefaults() {
        for (const key of Object.keys(editedValues)) {
            if (SETTING_DEFAULTS[key] !== undefined && !PLACEHOLDER_KEYS.has(key) && !isLockedByEnv(key)) {
                editedValues[key] = SETTING_DEFAULTS[key];
            }
        }
        editedValues = {...editedValues}; // Trigger reactivity
    }

    /** Why a save failed, as the tab says it. */
    function saveErrorMessage(e: unknown): string {
        if (!isAxiosError(e)) return $_('settings.saveFailed');
        if (e.response?.status === 403) return $_('settings.adminRequired');
        const detail = e.response?.data?.detail;
        const variable = lockedByEnv(e);
        if (variable !== null) {
            return $_('settings.lockedByEnv', {values: {variable}});
        }
        if (e.response?.status === 409 && detail?.error_code === 'EMAIL_VERIFICATION_UNAVAILABLE') {
            return $_('email.verification.settingUnavailable');
        }
        const refusal = passwordLoginRefusal(e);
        if (refusal) return `${$_(refusal.reason, {values: {provider: providerLabel}})} ${$_(refusal.remedy, {values: {provider: providerLabel}})}`;
        // A choice this page never offers
        if (detail?.error_code === 'PASSWORD_LOGIN_OFF_MANAGED') return $_('settings.saveFailed');
        return extractErrorMessage(e, $_('settings.saveFailed'));
    }

    /** The public configuration carries the registration mode, the rule on passwords and the update check's switch: ask for it again once one has changed. */
    function refreshInstanceConfig(savedKeys: string[]): void {
        // What each choice of the rule on passwords would do depends on the one in force
        if (savedKeys.includes(PASSWORD_LOGIN_KEY)) {
            void loadPasswordLogin();
            void refreshPasswordLoginConfig();
        } else if (savedKeys.includes(REGISTRATION_KEY)) void refreshRegistrationConfig();
        else if (savedKeys.includes(UPDATE_CHECK_KEY)) void instanceConfig.load({force: true});
    }

    /**
     * Sync current editedValues to the globalSettings store
     * This ensures other components see the updated values immediately
     */
    function syncGlobalSettingsStore() {
        globalSettings.setDirect({
            default_language: editedValues['default_language'] || 'en',
            default_currency: editedValues['default_currency'] || 'EUR',
            default_theme: editedValues['default_theme'] || 'auto',
            default_chart_line_shape: editedValues['default_chart_line_shape'] || 'segments',
            session_ttl_hours: parseInt(editedValues['session_ttl_hours'] || '24', 10),
            max_file_upload_mb: parseInt(editedValues['max_file_upload_mb'] || '10', 10),
            scheduler_enabled: editedValues['scheduler_enabled'] === 'true',
            scheduler_current_price_frequency_minutes: parseInt(editedValues['scheduler_current_price_frequency_minutes'] || '10', 10),
            scheduler_history_sync_times: editedValues['scheduler_history_sync_times'] || '06:00,23:00',
            scheduler_history_sync_days: editedValues['scheduler_history_sync_days'] || 'mon,tue,wed,thu,fri,sat',
            scheduler_history_sync_horizon_days: parseInt(editedValues['scheduler_history_sync_horizon_days'] || '14', 10),
        });
    }

    // Override map: backend setting keys whose label already exists under settings.*
    const SETTING_LABEL_OVERRIDES: Record<string, string> = {
        default_currency: 'settings.defaultCurrency',
        // The space limit reads as it does in Files › Advanced.
        storage_limit_mb: 'storage.limit.label',
    };

    // Override map: hints that already exist elsewhere
    const SETTING_HINT_OVERRIDES: Record<string, string> = {
        storage_limit_mb: 'storage.limit.hint',
    };

    // Override map: category ids whose label already exists under settings.*
    const CATEGORY_LABEL_OVERRIDES: Record<string, string> = {
        security: 'settings.security',
        all: 'settings.all',
        other: 'common.other',
    };

    function getSettingLabel(key: string): string {
        // Check override first (collapsed duplicates)
        if (SETTING_LABEL_OVERRIDES[key]) {
            return $_(SETTING_LABEL_OVERRIDES[key]);
        }
        // Try to get localized name, fallback to key
        const localizedKey = `settings.globalSettingNames.${key}`;
        return translateOr(
            $_,
            localizedKey,
            key.replace(/_/g, ' ').replace(/\b\w/g, (l) => l.toUpperCase()),
        );
    }

    function getCategoryLabel(id: string): string {
        if (CATEGORY_LABEL_OVERRIDES[id]) {
            return $_(CATEGORY_LABEL_OVERRIDES[id]);
        }
        const key = `settings.globalSettingCategories.${id}`;
        return translateOr(
            $_,
            key,
            id.replace(/\b\w/g, (l) => l.toUpperCase()),
        );
    }

    // Keep the explicit locale dependency alongside the translator-store reads.
    let categoryLabels: Record<string, string> = $derived.by(() => {
        $currentLanguage;
        return Object.fromEntries(['all', ...visibleCategories.map((c) => c.id)].map((id) => [id, getCategoryLabel(id)]));
    });

    function getSettingUnit(key: string): string {
        const localizedKey = `settings.globalSettingUnits.${key}`;
        const localized = $_(localizedKey);
        return localized !== localizedKey ? localized : '';
    }

    function getSettingHint(key: string): string {
        if (LOCKED_HINT_KEYS[key] && isLockedByEnv(key)) return $_(LOCKED_HINT_KEYS[key]);
        if (SETTING_HINT_OVERRIDES[key]) return $_(SETTING_HINT_OVERRIDES[key]);
        const localizedKey = `settings.globalSettingDescriptions.${key}`;
        const localized = $_(localizedKey);
        return localized !== localizedKey ? localized : '';
    }

    function getClaimedCategoryForSetting(key: string): Category | undefined {
        return baseCategories.find((c) => c.keys.includes(key));
    }

    function isUnclaimedSetting(key: string): boolean {
        return !SCHEDULER_HIDDEN_KEYS.has(key) && !getClaimedCategoryForSetting(key);
    }

    function getCategoryForSetting(key: string): Category | undefined {
        return getClaimedCategoryForSetting(key) ?? (isUnclaimedSetting(key) ? otherCategory : undefined);
    }

    // Reactive: compute changed keys based on editedValues
    let changedKeys = $derived(settings.filter((s) => s.value !== editedValues[s.key]).map((s) => s.key));

    // Reactive: check if any setting has changes
    let hasAnyChanges = $derived(changedKeys.length > 0);

    // Reactive: compute non-default keys
    let nonDefaultKeys = $derived(Object.keys(editedValues).filter((key) => SETTING_DEFAULTS[key] !== undefined && editedValues[key] !== SETTING_DEFAULTS[key]));

    // Reactive: check if any setting differs from default
    let hasAnyNonDefault = $derived(nonDefaultKeys.length > 0);

    // Toggle lock with confirmation if there are pending changes
    function toggleLock() {
        if (!isLocked) {
            // Trying to lock - check for pending changes
            if (hasAnyChanges) {
                showDiscardConfirm = true;
                return;
            }
            undoAll();
        }
        isLocked = !isLocked;
    }

    function discardAndLock() {
        undoAll();
        isLocked = true;
        showDiscardConfirm = false;
    }

    // Reactive: show Other only when server sent unclaimed, visible settings.
    let hasUnclaimedSettings = $derived(settings.some((s) => isUnclaimedSetting(s.key)));
    let visibleCategories = $derived(hasUnclaimedSettings ? [...baseCategories, otherCategory] : baseCategories);

    // Reactive: filter settings based on selected category
    let filteredSettings = $derived(
        selectedCategory === 'all'
            ? settings.filter((s) => !SCHEDULER_HIDDEN_KEYS.has(s.key))
            : selectedCategory === otherCategory.id
              ? settings.filter((s) => isUnclaimedSetting(s.key))
              : settings.filter((s) => {
                    if (SCHEDULER_HIDDEN_KEYS.has(s.key)) return false;
                    const category = baseCategories.find((c) => c.id === selectedCategory);
                    return category ? category.keys.includes(s.key) : false;
                }),
    );

    // Get selected category label for mobile display
    let selectedCategoryLabel = $derived(categoryLabels[selectedCategory] ?? selectedCategory);

    // Get selected category icon
    let SelectedCategoryIcon = $derived(selectedCategory === 'all' ? null : visibleCategories.find((c) => c.id === selectedCategory)?.icon || null);

    // «All» and every visible category, as the shared menu draws them (project 76, S1a); the labels follow the language
    let navEntries = $derived([{id: 'all', label: categoryLabels['all'] ?? ''}, ...visibleCategories.map((cat) => ({id: cat.id, icon: cat.icon, label: categoryLabels[cat.id] ?? cat.id, dot: securityChecks.noticeCount('admin', cat.id) > 0}))]);
</script>

<SettingsCategoryNav entries={navEntries} mode="phone" onselect={(id) => (selectedCategory = id)} selected={selectedCategory} testIdPrefix="global-settings" dotLabel={$_('settings.attention.dot')} triggerIcon={SelectedCategoryIcon} triggerLabel={selectedCategoryLabel} />

<div class="flex flex-col sm:flex-row gap-4 sm:gap-6 min-h-[300px] sm:min-h-[400px] text-lf-primary" data-testid="global-settings-tab" data-busy={isLoading || isSaving ? 'true' : 'false'} aria-busy={isLoading || isSaving}>
    <SettingsCategoryNav entries={navEntries} mode="sidebar" onselect={(id) => (selectedCategory = id)} selected={selectedCategory} testIdPrefix="global-settings" dotLabel={$_('settings.attention.dot')} />

    <!-- Right side: Settings content -->
    <div class="flex-1 space-y-4">
        <!-- Header with lock/unlock - Title and icons on same row, description below -->
        <div class="pb-4 border-b border-lf-subtle">
            <div class="flex items-center justify-between gap-2 mb-1 min-h-[36px]">
                <h3 class="text-lg font-semibold text-lf-primary">{$_('settings.globalSettings')}</h3>
                <div class="flex items-center gap-1 flex-shrink-0">
                    {#if canEdit}
                        {#if !isLocked}
                            <SettingBulkActions hasChanges={hasAnyChanges} hasNonDefaults={hasAnyNonDefault} {isLocked} {isSaving} onsaveAll={saveAll} onundoAll={undoAll} onresetAll={resetAllToDefaults} />
                        {/if}
                        <Button
                            label={isLocked ? $_('settings.unlock') : $_('settings.lock')}
                            icon={isLocked ? Lock : Unlock}
                            display="icon"
                            variant="ghost"
                            tone={isLocked ? undefined : 'warning'}
                            help={isLocked ? $_('settings.clickToEdit') : $_('settings.clickToLock')}
                            onclick={toggleLock}
                            data-testid="settings-lock-toggle"
                        />
                    {:else}
                        <div class="flex items-center space-x-2 px-3 py-2 bg-lf-panel text-lf-muted rounded-lg" data-testid="settings-readonly-indicator" title={$_('settings.readOnlyMode')}>
                            <ShieldOff size={18} />
                        </div>
                    {/if}
                    <DocsLink path="admin/settings/" label={$_('settings.docsHelp.global')} icon="book" size={16} testId="global-settings-docs" />
                </div>
            </div>
            <p class="text-sm text-lf-muted">{$_('settings.globalSettingsDescription')}</p>
        </div>

        {#if error}
            <InfoBanner variant="error">
                <span>{error}</span>
            </InfoBanner>
        {/if}

        {#if !isLocked}
            <InfoBanner variant="warning">
                <p class="text-sm">
                    <strong>{$_('settings.warning')}:</strong>
                    {$_('settings.globalSettingsWarning')}
                </p>
            </InfoBanner>
        {/if}

        {#if isLoading}
            <LoadingSpinner />
        {:else if settings.length === 0}
            <div class="text-center py-8 text-lf-muted">
                {$_('settings.noGlobalSettings')}
            </div>
        {:else}
            <div class="space-y-4">
                {#each filteredSettings as setting (setting.key)}
                    {@const category = getCategoryForSetting(setting.key)}
                    {#if setting.value_type === 'bool'}
                        <!-- Boolean toggle (self-contained component) -->
                        <div class="bg-lf-panel rounded-lg px-4" data-testid="global-setting-{setting.key}" data-locked={setting.key === UPDATE_CHECK_KEY ? String(isLockedByEnv(setting.key)) : undefined}>
                            <SettingToggle
                                value={editedValues[setting.key] === 'true'}
                                label={getSettingLabel(setting.key)}
                                hint={verificationBlocked(setting.key) ? $_('email.verification.settingNeedsEmail') : getSettingHint(setting.key)}
                                icon={category?.icon ?? null}
                                isModified={changedKeys.includes(setting.key)}
                                isNonDefault={nonDefaultKeys.includes(setting.key)}
                                {isLocked}
                                {isSaving}
                                disabled={PLACEHOLDER_KEYS.has(setting.key) || verificationBlocked(setting.key) || isLockedByEnv(setting.key)}
                                badge={PLACEHOLDER_KEYS.has(setting.key) ? $_('settings.comingSoon') : ''}
                                onsave={() => saveSetting(setting.key)}
                                onundo={() => undoSetting(setting.key)}
                                onreset={() => resetSettingToDefault(setting.key)}
                                onchange={(val) => {
                                    editedValues[setting.key] = val ? 'true' : 'false';
                                    editedValues = {...editedValues};
                                }}
                            />
                        </div>
                    {:else if setting.value_type === 'int' || setting.value_type === 'float'}
                        <!-- Numeric input (self-contained component) -->
                        <div
                            class="bg-lf-panel rounded-lg px-4 {highlightedKey === setting.key ? 'ring-2 ring-lf-focus' : ''}"
                            data-testid="global-setting-{setting.key}"
                            data-locked={setting.key === STORAGE_LIMIT_KEY ? String(storageLimitLocked) : undefined}
                            data-highlighted={highlightedKey === setting.key ? 'true' : undefined}
                        >
                            <SettingNumber
                                value={editedValues[setting.key]}
                                label={getSettingLabel(setting.key)}
                                hint={getSettingHint(setting.key)}
                                icon={category?.icon ?? null}
                                attention={setting.key === STORAGE_LIMIT_KEY && securityChecks.hasNotice('storage.near_limit') ? $_('settings.attention.dot') : ''}
                                type={setting.value_type === 'float' ? 'float' : 'int'}
                                unit={getSettingUnit(setting.key)}
                                isModified={changedKeys.includes(setting.key)}
                                isNonDefault={nonDefaultKeys.includes(setting.key)}
                                isLocked={isLocked || isLockedByEnv(setting.key)}
                                {isSaving}
                                onsave={() => saveSetting(setting.key)}
                                onundo={() => undoSetting(setting.key)}
                                onreset={() => resetSettingToDefault(setting.key)}
                                onchange={(val) => {
                                    editedValues[setting.key] = val;
                                    editedValues = {...editedValues};
                                }}
                            />
                        </div>
                    {:else}
                        <!-- Language / Currency / Theme use the shared wrappers (same controls as PreferencesTab); any other string setting keeps the generic text row -->
                        <div
                            class="bg-lf-panel rounded-lg p-4"
                            data-locked={setting.key === REGISTRATION_KEY || setting.key === PASSWORD_LOGIN_KEY ? String(isLockedByEnv(setting.key)) : undefined}
                            data-value={setting.key === REGISTRATION_KEY || setting.key === PASSWORD_LOGIN_KEY ? editedValues[setting.key] : undefined}
                            data-testid="global-setting-{setting.key}"
                        >
                            {#if setting.key === 'default_language'}
                                <SettingSelect
                                    value={editedValues[setting.key]}
                                    options={languageOptions}
                                    label={getSettingLabel(setting.key)}
                                    hint={getSettingHint(setting.key)}
                                    icon={category?.icon ?? null}
                                    isModified={changedKeys.includes(setting.key)}
                                    isNonDefault={nonDefaultKeys.includes(setting.key)}
                                    {isLocked}
                                    {isSaving}
                                    embedded
                                    onsave={() => saveSetting(setting.key)}
                                    onundo={() => undoSetting(setting.key)}
                                    onreset={() => resetSettingToDefault(setting.key)}
                                    onchange={(val) => {
                                        editedValues[setting.key] = val;
                                        editedValues = {...editedValues};
                                    }}
                                />
                            {:else if setting.key === 'default_chart_line_shape'}
                                <SettingSelect
                                    value={editedValues[setting.key]}
                                    options={lineShapeOptions}
                                    label={getSettingLabel(setting.key)}
                                    hint={getSettingHint(setting.key)}
                                    icon={category?.icon ?? null}
                                    isModified={changedKeys.includes(setting.key)}
                                    isNonDefault={nonDefaultKeys.includes(setting.key)}
                                    {isLocked}
                                    {isSaving}
                                    embedded
                                    onsave={() => saveSetting(setting.key)}
                                    onundo={() => undoSetting(setting.key)}
                                    onreset={() => resetSettingToDefault(setting.key)}
                                    onchange={(val) => {
                                        editedValues[setting.key] = val;
                                        editedValues = {...editedValues};
                                    }}
                                />
                            {:else if setting.key === 'registration_mode'}
                                <SettingSelect
                                    value={registrationLocked ? instanceConfig.config.accounts.registration_mode : editedValues[setting.key]}
                                    options={modeOptions}
                                    label={getSettingLabel(setting.key)}
                                    hint={registrationLocked ? $_('settings.lockedByEnv', {values: {variable: REGISTRATION_VARIABLE}}) : getSettingHint(setting.key)}
                                    icon={category?.icon ?? null}
                                    isModified={changedKeys.includes(setting.key)}
                                    isNonDefault={nonDefaultKeys.includes(setting.key)}
                                    isLocked={isLocked || registrationLocked}
                                    {isSaving}
                                    embedded
                                    onsave={() => saveSetting(setting.key)}
                                    onundo={() => undoSetting(setting.key)}
                                    onreset={() => resetSettingToDefault(setting.key)}
                                    onchange={(val) => {
                                        editedValues[setting.key] = val;
                                        editedValues = {...editedValues};
                                    }}
                                />
                            {:else if setting.key === PASSWORD_LOGIN_KEY}
                                <SettingSelect
                                    value={editedValues[setting.key]}
                                    options={passwordOptions}
                                    wide
                                    label={getSettingLabel(setting.key)}
                                    hint={passwordLoginHint()}
                                    icon={category?.icon ?? null}
                                    isModified={changedKeys.includes(setting.key)}
                                    isNonDefault={nonDefaultKeys.includes(setting.key)}
                                    isLocked={isLocked || passwordLoginReadOnly}
                                    {isSaving}
                                    embedded
                                    onsave={() => saveSetting(setting.key)}
                                    onundo={() => undoSetting(setting.key)}
                                    onreset={() => resetSettingToDefault(setting.key)}
                                    onchange={(val) => {
                                        editedValues[setting.key] = val;
                                        editedValues = {...editedValues};
                                    }}
                                />
                                {@const refused = refusedChoices(passwordLogin)}
                                {#if refused.length > 0}
                                    <div class="mt-3 space-y-2 border-t border-lf-subtle pt-3">
                                        {#each refused as { code, reason, remedy } (code)}
                                            <div class="flex items-start gap-2" data-code={code} data-testid="password-login-refused">
                                                <Info aria-hidden="true" class="mt-0.5 shrink-0 text-lf-muted" size={14} />
                                                <ReasonRemedy plain reason={$_(reason, {values: {provider: providerLabel}})} remedy={$_(remedy, {values: {provider: providerLabel}})} />
                                            </div>
                                        {/each}
                                    </div>
                                {/if}
                            {:else if setting.key === 'default_currency'}
                                <SettingCurrency
                                    value={editedValues[setting.key]}
                                    label={getSettingLabel(setting.key)}
                                    hint={getSettingHint(setting.key)}
                                    icon={category?.icon ?? null}
                                    isModified={changedKeys.includes(setting.key)}
                                    isNonDefault={nonDefaultKeys.includes(setting.key)}
                                    {isLocked}
                                    {isSaving}
                                    embedded
                                    onsave={() => saveSetting(setting.key)}
                                    onundo={() => undoSetting(setting.key)}
                                    onreset={() => resetSettingToDefault(setting.key)}
                                    onchange={(val) => {
                                        editedValues[setting.key] = val;
                                        editedValues = {...editedValues};
                                    }}
                                />
                            {:else if setting.key === 'default_theme'}
                                <SettingTheme
                                    value={editedValues[setting.key] as 'light' | 'dark' | 'auto'}
                                    label={getSettingLabel(setting.key)}
                                    hint={getSettingHint(setting.key)}
                                    icon={category?.icon ?? null}
                                    isModified={changedKeys.includes(setting.key)}
                                    isNonDefault={nonDefaultKeys.includes(setting.key)}
                                    {isLocked}
                                    {isSaving}
                                    embedded
                                    onsave={() => saveSetting(setting.key)}
                                    onundo={() => undoSetting(setting.key)}
                                    onreset={() => resetSettingToDefault(setting.key)}
                                    onchange={(val) => {
                                        editedValues[setting.key] = val;
                                        editedValues = {...editedValues};
                                    }}
                                />
                            {:else}
                                <!-- Generic string setting: raw text input -->
                                <div class="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
                                    <div class="flex-1 min-w-0">
                                        <label for={setting.key} class="flex items-center text-sm font-medium text-lf-secondary">
                                            {#if category}
                                                <category.icon size={16} class="mr-2 text-lf-muted" />
                                            {/if}
                                            {getSettingLabel(setting.key)}
                                        </label>
                                        <p class="text-xs text-lf-muted mt-1">
                                            {getSettingHint(setting.key)}
                                        </p>
                                    </div>
                                    <div class="flex items-center gap-2 sm:space-x-3 self-end sm:self-auto min-h-[32px]">
                                        <SettingActions
                                            isModified={changedKeys.includes(setting.key)}
                                            isNonDefault={nonDefaultKeys.includes(setting.key)}
                                            {isLocked}
                                            {isSaving}
                                            onsave={() => saveSetting(setting.key)}
                                            onundo={() => undoSetting(setting.key)}
                                            onreset={() => resetSettingToDefault(setting.key)}
                                        />
                                        <input
                                            id={setting.key}
                                            type="text"
                                            value={editedValues[setting.key]}
                                            oninput={(e) => {
                                                editedValues[setting.key] = e.currentTarget.value;
                                                editedValues = {...editedValues};
                                            }}
                                            disabled={isLocked}
                                            class="w-32 px-3 py-2 border rounded-lg text-sm
                                                {isLocked ? 'bg-lf-panel text-lf-muted cursor-not-allowed border-lf-subtle' : 'bg-lf-field text-lf-primary border-lf-input hover:border-lf-input-hover focus:ring-2 focus:ring-lf-focus focus:border-lf-focus'}"
                                        />
                                    </div>
                                </div>
                            {/if}
                            {#if setting.updated_at && typeof setting.updated_at === 'string'}
                                <p class="text-xs text-lf-muted mt-2">
                                    {$_('common.updated')}: {new Date(setting.updated_at).toLocaleString(uiLocale())}
                                </p>
                            {/if}
                        </div>
                    {/if}
                {/each}

                <!-- Scheduler rows: visible when sync or all category is selected -->
                {#if selectedCategory === 'sync' || selectedCategory === 'all'}
                    <!-- Scheduler Status Row (clickable → opens log modal) -->
                    <div
                        class="group/status bg-lf-panel rounded-lg px-4 py-3 cursor-pointer hover:bg-lf-panel-hover transition-colors"
                        data-testid="scheduler-status-row"
                        onclick={() => (showLogModal = true)}
                        role="button"
                        tabindex={0}
                        onkeydown={(e) => {
                            if (e.key === 'Enter') showLogModal = true;
                        }}
                    >
                        <div class="flex items-center justify-between">
                            <div class="flex items-center gap-2 min-w-0">
                                <BarChart3 size={16} class="text-lf-muted shrink-0" />
                                <div class="min-w-0">
                                    <span class="text-sm font-medium text-lf-secondary">
                                        {$_('settings.global.scheduler.status.title')}
                                    </span>
                                    {#if securityChecks.noticeCount('admin', 'sync') > 0}
                                        <span class="ml-1.5 text-[10px] px-1.5 py-0.5 bg-lf-warning-soft text-lf-warning-on-soft rounded-full" data-testid="scheduler-status-notices" data-count={securityChecks.noticeCount('admin', 'sync')}>
                                            <span aria-hidden="true">{securityChecks.noticeCount('admin', 'sync')}</span>
                                            <span class="sr-only">{$_('settings.attention.count', {values: {count: securityChecks.noticeCount('admin', 'sync')}})}</span>
                                        </span>
                                    {/if}
                                    <p class="text-xs text-lf-muted group-hover/status:text-lf-secondary mt-0.5">
                                        {#if schedulerState?.current_price?.last_run_at}
                                            {$_('settings.global.scheduler.status.lastRun')}: {new Date(schedulerState.current_price.last_run_at).toLocaleString(uiLocale())}
                                            <span class="inline-block w-2 h-2 rounded-full ml-1 {schedulerState.current_price.last_status === 'ok' ? 'bg-lf-success' : schedulerState.current_price.last_status === 'partial' ? 'bg-lf-warning' : 'bg-lf-danger'}"></span>
                                        {:else}
                                            {$_('settings.global.scheduler.status.neverRun')}
                                        {/if}
                                    </p>
                                    {#if failingRuns > 0}
                                        <!-- CF-7b: how many runs in a row raised, as the backend counts them (`consecutive_failures`). -->
                                        <p class="text-xs text-lf-danger group-hover/status:text-lf-danger-on-soft mt-0.5" data-testid="scheduler-status-failures" data-count={failingRuns}>
                                            {$_('settings.global.scheduler.status.consecutiveFailures', {values: {count: failingRuns}})}
                                        </p>
                                    {/if}
                                    {#if schedulerRetry}
                                        <p class="text-xs text-lf-warning group-hover/status:text-lf-warning-on-soft mt-0.5" data-testid="scheduler-status-retry" data-kind={schedulerRetry.kind}>
                                            {$_(schedulerRetry.kind === 'failure' ? 'settings.global.scheduler.status.nextAttemptAt' : 'settings.global.scheduler.status.retryAt', {values: {time: schedulerRetry.at.toLocaleString(uiLocale())}})}
                                        </p>
                                    {/if}
                                </div>
                            </div>
                            <!-- Only a word: the whole row is the control that opens the log -->
                            <span class="text-xs text-lf-link group-hover/status:text-lf-primary group-hover/status:underline font-medium shrink-0">{$_('settings.global.scheduler.status.details')}</span>
                        </div>
                    </div>

                    <!-- Scheduler Config Row (opens config modal) -->
                    <div class="bg-lf-panel rounded-lg px-4 py-3" data-testid="scheduler-config-row">
                        <div class="flex items-center justify-between">
                            <div class="flex items-center gap-2 min-w-0">
                                <Settings size={16} class="text-lf-muted shrink-0" />
                                <div class="min-w-0">
                                    <span class="text-sm font-medium text-lf-secondary">
                                        {$_('settings.global.scheduler.configTitle')}
                                    </span>
                                    <p class="text-xs text-lf-muted mt-0.5">
                                        {$_('settings.global.scheduler.status.configSummary', {
                                            values: {
                                                freq: editedValues['scheduler_current_price_frequency_minutes'] || '10',
                                                times: editedValues['scheduler_history_sync_times'] || '06:00,23:00',
                                                days: editedValues['scheduler_history_sync_days'] || 'mon-sat',
                                            },
                                        })}
                                    </p>
                                </div>
                            </div>
                            <Button
                                label={$_('settings.global.scheduler.status.configure')}
                                variant="link"
                                size="sm"
                                reason={isLocked ? $_('settings.global.lockedReason') : undefined}
                                reasonCode={isLocked ? 'locked' : undefined}
                                onclick={() => (showConfigModal = true)}
                                data-testid="scheduler-config-btn"
                            />
                        </div>
                    </div>
                {/if}

                <!-- Cache Panel (the tab is administrators-only since N69-2; clear actions behind canEdit) -->
                {#if selectedCategory === 'memory' || selectedCategory === 'all'}
                    <CachePanel canEdit={canEdit && !isLocked} />
                {/if}
            </div>
        {/if}
    </div>
</div>

<!-- Scheduler Modals -->
<SchedulerConfigModal
    bind:open={showConfigModal}
    {serverTz}
    serverNowUtc={schedulerState?.server_now_utc || ''}
    schedulerTimezone={schedulerState?.scheduler_timezone || ''}
    currentValues={{
        frequency: parseInt(editedValues['scheduler_current_price_frequency_minutes'] || '10', 10),
        times: editedValues['scheduler_history_sync_times'] || '06:00,23:00',
        days: editedValues['scheduler_history_sync_days'] || 'mon,tue,wed,thu,fri,sat',
        horizon: parseInt(editedValues['scheduler_history_sync_horizon_days'] || '14', 10),
        profileTimes: editedValues['scheduler_profile_read_times'] || '03:00',
        profileDays: editedValues['scheduler_profile_read_days'] || 'sat',
    }}
    onsave={async () => {
        await loadSettings();
        syncGlobalSettingsStore();
    }}
/>

<SchedulerLogModal bind:open={showLogModal} />

<PasswordLoginConfirm leftOut={passwordConfirm ? leftOutBy(passwordLogin, passwordConfirm.next) : []} next={passwordConfirm?.next ?? null} onCancel={() => (passwordConfirm = null)} onConfirm={confirmPasswordLogin} provider={providerLabel} />

<ConfirmModal
    open={showDiscardConfirm}
    title={$_('common.discardChanges')}
    message={$_('settings.discardChangesConfirm')}
    confirmText={$_('common.discard')}
    cancelText={$_('common.cancel')}
    warning
    onConfirm={discardAndLock}
    onCancel={() => (showDiscardConfirm = false)}
    testId="global-settings-discard-confirm"
/>
