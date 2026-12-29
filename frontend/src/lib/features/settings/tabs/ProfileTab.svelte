<script lang="ts">
    import {escapeHtml} from '$lib/utils/core/escapeHtml';
    import {formatLongDate} from '$lib/utils/core/formatDateTime';
    import {_} from '$lib/i18n';
    import {auth, currentUser} from '$lib/stores/app/auth';
    import {userSettings} from '$lib/stores/app/settings';
    import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
    import type {UserSettings} from '$lib/types';
    import {invalidateUserDirectory} from '$lib/stores/reference/userDirectory';
    import {zodiosApi} from '$lib/api';
    import {isApiError} from '$lib/api/apiErrorConsole';
    import {isAxiosError} from 'axios';
    import {goto} from '$app/navigation';
    import {debug} from '$lib/debug';
    import {logLocalError} from '$lib/api/apiErrorConsole';
    import {extractErrorMessage} from '$lib/utils/trySave';
    import {Calendar, Camera, Key, Mail, Pencil, PencilOff, RefreshCw, Save, Undo, Unlink, User} from 'lucide-svelte';
    import PasswordChangeModal from '$lib/features/settings/PasswordChangeModal.svelte';
    import AccountDeletionDialog from '$lib/features/settings/AccountDeletionDialog.svelte';
    import InfoBanner from '$lib/components/ui/feedback/InfoBanner.svelte';
    import {notify} from '$lib/stores/app/notify.svelte';
    import {ImagePickerWrapper} from '$lib/components/ui/media';
    import {onMount, tick} from 'svelte';
    import {uiLocaleStore} from '$lib/stores/app/uiLocale';
    import {sameEmail} from '$lib/features/auth/emailCase';
    import ProtectedEmailModal from '$lib/features/settings/ProtectedEmailModal.svelte';
    import PersonalDataExport from '$lib/features/settings/PersonalDataExport.svelte';
    import PendingEmailChangeBox from '$lib/features/settings/PendingEmailChangeBox.svelte';
    import LinkSsoModal from '$lib/features/settings/LinkSsoModal.svelte';
    import SsoAccountRow from '$lib/features/settings/SsoAccountRow.svelte';
    import {settingsTabHref} from '$lib/features/settings/settingsPaths';
    import {describeProfileError, describeProfileRefusal, doneWords, profileAccess, readSsoLink, type SsoLink} from '$lib/features/settings/ssoAccount';
    import {replaceAddress} from '$lib/features/auth/addressBar';
    import {takeAuthOutcome, type OidcNotice} from '$lib/features/auth/oidcErrors';
    import ProviderNotice from '$lib/features/auth/ProviderNotice.svelte';
    import ProviderRoundButton from '$lib/features/auth/ProviderRoundButton.svelte';
    import ReasonRemedy from '$lib/features/auth/ReasonRemedy.svelte';
    import {signInDoor} from '$lib/features/auth/signInDoor';
    import {instanceConfig} from '$lib/features/instance/instanceConfig.svelte';
    import DocsLink from '$lib/components/ui/DocsLink.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import ConfirmModal from '$lib/components/ui/modals/ConfirmModal.svelte';

    /** The change of address a user waits for, read from the account. The generated type of the field is `PendingEmailChangeRead | null | an array of them` (a quirk of the client generator, as for `whats_new`): only an object with both values counts. */
    function readPendingChange(value: unknown): {email: string; expires_at: string} | null {
        if (!value || typeof value !== 'object' || Array.isArray(value)) return null;
        const {email, expires_at} = value as {email?: unknown; expires_at?: unknown};
        return typeof email === 'string' && typeof expires_at === 'string' ? {email, expires_at} : null;
    }

    // Format date for display, in the interface locale (M-18). The template passes it: read there, the
    // store is tracked, and the date follows a language change.
    function formatDate(dateStr: string | undefined, locale: string): string {
        return dateStr ? formatLongDate(dateStr, locale) : '-';
    }

    // Edit lock state
    let isLocked = $state(true);

    // Confirm discard dialog
    let showDiscardConfirm = $state(false);

    // Password change modal state
    let showPasswordModal = $state(false);

    // Delete account modal state
    let showDeleteModal = $state(false);

    // Avatar state
    let originalAvatarUrl = $state<string | null>(null);
    let editedAvatarUrl = $state<string | null>(null);
    // An avatar that cannot load gives way to the silhouette.
    let failedAvatar = $state<string | null>(null);
    let showAvatarPicker = $state(false);

    // Load avatar URL from settings on mount
    onMount(async () => {
        try {
            // The session's settings hold the avatar once the server has answered; else ask, and the session keeps the answer.
            const held = userSettings.current();
            const generation = getClientSessionGeneration();
            const answer = held ?? (await zodiosApi.get_user_settings_endpoint_api_v1_settings_user_get());
            if (!isClientSessionCurrent(generation)) return;
            // An avatar saved while the question was out is newer than its answer: the session's one stays.
            const newer = held === null ? userSettings.current() : null;
            if (held === null && newer === null) userSettings.setDirect({...userSettings.get(), ...answer} as UserSettings);
            const settings = newer ?? answer;
            // avatar_url comes from API - extract string if present
            const avatarValue = settings.avatar_url;
            originalAvatarUrl = typeof avatarValue === 'string' ? avatarValue : null;
            editedAvatarUrl = originalAvatarUrl;
        } catch (e) {
            debug.error('ProfileTab', 'Failed to load avatar', e);
        }
    });

    // The ways into this account: its password, its link to the sign-in provider
    let ssoLink = $state<SsoLink | null>(null);
    let accessBusy = $state(true);
    /** What a round through the provider, or an unlinking, left to say. */
    let ssoNotice = $state<{notice: OidcNotice; address?: string; code: string} | null>(null);
    let ssoNoticeElement = $state<HTMLElement>();
    let showLinkModal = $state(false);
    let showUnlinkConfirm = $state(false);

    const door = $derived(signInDoor(instanceConfig.config));
    const access = $derived(profileAccess(ssoLink, {provider: door.provider, admin: $currentUser?.is_superuser === true}));

    async function loadSsoLink(): Promise<void> {
        const generation = getClientSessionGeneration();
        accessBusy = true;
        try {
            const answer = readSsoLink(await zodiosApi.read_link_api_v1_auth_oidc_link_get());
            if (isClientSessionCurrent(generation)) ssoLink = answer;
        } catch (e) {
            logLocalError('ProfileTab: the link to the sign-in provider could not be read', e);
        } finally {
            accessBusy = false;
        }
    }

    onMount(async () => {
        // Off the address before anything else: the next round comes back to this page too
        const round = takeAuthOutcome(new URL(window.location.href), replaceAddress);
        void loadSsoLink();
        if (round.error === null && round.done === null) return;
        // The words name the provider and follow the rule on passwords
        await instanceConfig.load();
        if (round.error !== null) ssoNotice = {notice: describeProfileError(round.error, door.mode), code: round.error};
        const words = doneWords(round.done);
        if (words) {
            // The toast is HTML
            const values = {provider: escapeHtml(door.label), email: escapeHtml($currentUser?.email ?? '')};
            notify({name: 'settings.profile.sso.done', detail: {done: round.done}, toast: {variant: 'success', message: `${$_(words.reason, {values})} ${$_(words.remedy, {values})}`}});
        }
    });

    function openLinkModal() {
        ssoNotice = null;
        showLinkModal = true;
    }

    /** The server refused: the notice is at the top of the page, the button may be far below. */
    async function showSsoRefusal(error: unknown): Promise<void> {
        ssoNotice = describeProfileRefusal(error, door.mode);
        await tick();
        ssoNoticeElement?.scrollIntoView?.({block: 'nearest'});
    }

    function startSync(): Promise<{authorization_url: string}> {
        ssoNotice = null;
        return zodiosApi.start_sync_api_v1_auth_oidc_sync_post({redirect: settingsTabHref('profile')});
    }

    async function unlink(): Promise<void> {
        showUnlinkConfirm = false;
        ssoNotice = null;
        accessBusy = true;
        try {
            await zodiosApi.remove_link_api_v1_auth_oidc_link_delete(undefined);
            notify({name: 'settings.profile.sso.unlinked', detail: {}});
        } catch (e) {
            logLocalError('ProfileTab: the account could not be unlinked', e);
            await showSsoRefusal(e);
        }
        // Refused or not, the row shows what the account has now
        await loadSsoLink();
    }

    // Profile editing state
    let saving = $state(false);
    let error = $state<string | null>(null);
    /** The code of a refusal the tab words itself (A6e), published on profile-error as data-error-code. */
    let errorCode = $state<string | null>(null);
    // The paying administrator of a managed instance may not change its address from here (A5-1b)
    let protectedEmailOpen = $state(false);
    /** The current password, asked only while the email is changed (A6e). */
    let emailPassword = $state('');
    /** The server asked for the password for an address the tab read as unchanged (A-36): the field shows anyway. */
    let serverAsksPassword = $state(false);

    /** The change of address that waits for its link (project 71): the address the account does not have yet, and its expiry. */
    const pendingChange = $derived(readPendingChange($currentUser?.pending_email_change));
    /** «Send again» or «Cancel the request» is running: the box waits. */
    let pendingBusy = $state(false);

    // Original values (from server)
    let originalUsername = $state($currentUser?.username ?? '');
    let originalEmail = $state($currentUser?.email ?? '');

    // Edited values (local state)
    let editedUsername = $state($currentUser?.username ?? '');
    let editedEmail = $state($currentUser?.email ?? '');

    // Sync original values when currentUser changes (separate from edited to avoid cycles)
    $effect.pre(() => {
        const user = $currentUser;
        if (user) {
            debug.log('ProfileTab', 'User data updated', user.username);
            originalUsername = user.username;
            originalEmail = user.email;
        }
    });

    // Track modifications
    const usernameModified = $derived(editedUsername !== originalUsername);
    const emailModified = $derived(editedEmail !== originalEmail);
    // P18: the same address in other A–Z capitals is no change of address — saved as typed, with no password and
    // nobody signed out. Only a real change asks for the current password (A6e).
    const emailChangesAddress = $derived(emailModified && !sameEmail(editedEmail, originalEmail));
    // Where the tab and the server disagree on «same address» the server decides: after its 400 the password is asked.
    $effect.pre(() => {
        if (!emailModified) serverAsksPassword = false;
    });
    const emailAsksPassword = $derived(emailChangesAddress || (emailModified && serverAsksPassword));
    // The password belongs to the change it was typed for: back to the stored address, in any capitals, it is gone.
    $effect.pre(() => {
        if (!emailAsksPassword) emailPassword = '';
    });
    const emailNeedsPassword = $derived(emailAsksPassword && emailPassword === '');
    const avatarModified = $derived(editedAvatarUrl !== originalAvatarUrl);
    const hasAnyChanges = $derived(usernameModified || emailModified || avatarModified);

    function toggleLock() {
        if (!isLocked && hasAnyChanges) {
            // Show confirmation dialog
            showDiscardConfirm = true;
            return;
        }
        isLocked = !isLocked;
        debug.log('ProfileTab', 'toggleLock', isLocked);
    }

    function confirmDiscard() {
        undoAll();
        isLocked = true;
        showDiscardConfirm = false;
        debug.log('ProfileTab', 'Changes discarded');
    }

    function cancelDiscard() {
        showDiscardConfirm = false;
    }

    /** Refusals the tab words itself — an email change (A6e), a new username with an @ (A-21a); any other code reads as a failed update. */
    const PASSWORD_REFUSALS: Record<string, string> = {
        CURRENT_PASSWORD_INVALID: 'settings.currentPasswordIncorrect',
        CURRENT_PASSWORD_REQUIRED: 'settings.currentPasswordRequired',
        // The server's limit on failed passwords (A8a)
        TOO_MANY_ATTEMPTS: 'settings.tooManyPasswordAttempts',
        // The sign-in reads a name with @ as an email address (A-21a)
        USERNAME_INVALID: 'auth.validation.usernameNoAt',
        // The paying administrator of a managed instance changes its address through the host (A5-1b): the modal says so
        ACCOUNT_PROTECTED: 'settings.protectedEmail.message',
        // A new address that waits for its link (project 71): the email cannot go now, or too many were asked
        EMAIL_RATE_LIMITED: 'settings.emailPending.rateLimited',
        EMAIL_DELIVERY_FAILED: 'settings.emailPending.deliveryFailed',
        EMAIL_UNAVAILABLE: 'settings.emailPending.unavailable',
        EMAIL_LINKS_UNAVAILABLE: 'settings.emailPending.unavailable',
        // «Send again» for an address another account took meanwhile (the request is gone)
        EMAIL_TAKEN: 'auth.validation.emailTaken',
    };

    /** The refusals after which the password typed stays for another try: it was right, and waiting or the host is all there is to do (A8b, project 71). */
    const KEEPS_PASSWORD = new Set(['TOO_MANY_ATTEMPTS', 'EMAIL_RATE_LIMITED', 'EMAIL_DELIVERY_FAILED', 'EMAIL_UNAVAILABLE', 'EMAIL_LINKS_UNAVAILABLE']);

    /** A refusal as the tab shows it: a known code in words (with the code), the server's sentence, or a generic text. */
    function describeRefusal(e: unknown): {code: string | null; text: string} {
        const detail: unknown = isAxiosError(e) ? e.response?.data?.detail : null;
        if (typeof detail === 'string' && detail) return {code: null, text: detail};
        if (detail && typeof detail === 'object') {
            const code = (detail as {error_code?: unknown}).error_code;
            if (typeof code === 'string' && Object.hasOwn(PASSWORD_REFUSALS, code)) return {code, text: $_(PASSWORD_REFUSALS[code])};
            return {code: null, text: $_('settings.updateFailed')};
        }
        // Only an Error carries a reason: anything else would be shown as it prints.
        return {code: null, text: e instanceof Error ? extractErrorMessage(e, $_('settings.updateFailed')) : $_('settings.updateFailed')};
    }

    function clearError() {
        error = null;
        errorCode = null;
    }

    /** The `error_code` of a refusal, or null. */
    function refusalCodeOf(e: unknown): string | null {
        const detail: unknown = isAxiosError(e) ? e.response?.data?.detail : null;
        const code = detail && typeof detail === 'object' ? (detail as {error_code?: unknown}).error_code : null;
        return typeof code === 'string' ? code : null;
    }

    function showRefusal(refusal: {code: string | null; text: string}) {
        error = refusal.text;
        errorCode = refusal.code;
        setTimeout(clearError, 5000);
    }

    /** The server kept the account's address and sent a link to the new one (project 71): the field shows the real address again. */
    function settleAsWaiting() {
        editedEmail = originalEmail;
        emailPassword = '';
        serverAsksPassword = false;
    }

    /** An info toast, not a «saved»: the address has not changed yet. The address is escaped, the toast is HTML. */
    function notifyWaiting(address: string) {
        notify({
            name: 'settings.profile.email.pending',
            detail: {field: 'email'},
            toast: {variant: 'info', message: $_('settings.emailPending.sent', {values: {email: escapeHtml(address)}})},
        });
    }

    /** «Send again»: a new link to the address that waits, a new expiry (read again with the account). */
    async function resendPendingChange() {
        const waiting = pendingChange;
        pendingBusy = true;
        clearError();
        try {
            const answer = await zodiosApi.resend_pending_email_change_api_v1_auth_profile_email_change_resend_post(undefined);
            await auth.checkAuth();
            notify({
                name: 'settings.profile.email.resent',
                detail: {},
                toast: {variant: 'info', message: $_('settings.emailPending.resent', {values: {email: escapeHtml(answer?.email ?? waiting?.email ?? '')}})},
            });
        } catch (e: unknown) {
            debug.error('ProfileTab', 'resendPendingChange failed', e);
            const code = refusalCodeOf(e);
            // Nothing waits any more, or the address was taken and the request revoked: the box goes with the account read again
            if (code === 'EMAIL_CHANGE_NOT_PENDING' || code === 'EMAIL_TAKEN') await auth.checkAuth();
            if (code !== 'EMAIL_CHANGE_NOT_PENDING') showRefusal(describeRefusal(e));
        } finally {
            pendingBusy = false;
        }
    }

    /** «Cancel the request»: the link stops working; the account keeps its address. */
    async function cancelPendingChange() {
        pendingBusy = true;
        clearError();
        try {
            await zodiosApi.cancel_pending_email_change_api_v1_auth_profile_email_change_delete(undefined);
            await auth.checkAuth();
            notify({name: 'settings.profile.email.cancelled', detail: {}, toast: {variant: 'info', message: $_('settings.emailPending.cancelled')}});
        } catch (e: unknown) {
            debug.error('ProfileTab', 'cancelPendingChange failed', e);
            showRefusal(describeRefusal(e));
        } finally {
            pendingBusy = false;
        }
    }

    /** The body of an email save: the current password only when the address itself changes (A6e, P18). */
    function emailPayload(): {email: string; current_password?: string} {
        return emailAsksPassword ? {email: editedEmail, current_password: emailPassword} : {email: editedEmail};
    }

    /** After a saved e-mail the input shows the address as the server stored it (A-28); `$currentUser` is already read again. */
    function adoptStoredEmail() {
        serverAsksPassword = false;
        // Only the form of the same address: a stored address that is another one is not what was just saved
        const stored = $currentUser?.email;
        if (stored && sameEmail(stored, editedEmail)) editedEmail = stored;
    }

    /** The server asked for the password where the tab saw no change (A-36): ask it, and read the stored address again (A-28). */
    async function askPasswordAfterRefusal() {
        serverAsksPassword = true;
        await auth.checkAuth();
    }

    // Save individual field
    async function saveField(field: 'username' | 'email') {
        debug.log('ProfileTab', 'saveField', field);
        saving = true;
        error = null;
        errorCode = null;

        try {
            const payload = field === 'username' ? {username: editedUsername} : emailPayload();

            const answer = await zodiosApi.update_profile_api_v1_auth_profile_put(payload);
            invalidateUserDirectory();
            await auth.checkAuth();
            // The address waits for its link: nothing was saved, and the row goes back to the address the account has (project 71)
            if (field === 'email' && answer?.email_change === 'pending') {
                const waitingFor = editedEmail;
                settleAsWaiting();
                notifyWaiting(waitingFor);
                return;
            }
            // The input takes the form the server kept (A-28), so the row settles
            if (field === 'email') adoptStoredEmail();

            const fieldName = field === 'username' ? $_('auth.username') : $_('auth.email');
            notify({
                name: 'settings.profile.saved',
                detail: {fields: 1, field: fieldName},
                toast: {variant: 'success', message: `${$_('settings.savedSuccessfully')}:<ul class="mt-1 list-inside list-disc">${[fieldName].map((l) => `<li>${escapeHtml(l)}</li>`).join('')}</ul>`},
            });
        } catch (e: unknown) {
            if (!isApiError(e)) debug.error('ProfileTab', 'saveField failed', e);
            const refusal = describeRefusal(e);
            if (field === 'email' && refusal.code === 'CURRENT_PASSWORD_REQUIRED') await askPasswordAfterRefusal();
            if (field === 'email' && refusal.code === 'ACCOUNT_PROTECTED') {
                // No bare error: the modal of the host says what to do (A5-1b)
                protectedEmailOpen = true;
                notify({name: 'settings.profile.save.refused', detail: {field: 'email', code: 'ACCOUNT_PROTECTED'}});
            } else {
                error = refusal.text;
                errorCode = refusal.code;
            }
            if (field === 'username') editedUsername = originalUsername;
            // A wrong or missing password keeps the address typed, to try again; the password goes. Too many failures
            // keep both (A8b, C11): the password may be right, and waiting is all there is to do.
            else if (refusal.code === 'ACCOUNT_PROTECTED') {
                // Retrying is no use: the stored address goes back, and with it the question for the password
                editedEmail = originalEmail;
                emailPassword = '';
            } else if (refusal.code && !KEEPS_PASSWORD.has(refusal.code)) emailPassword = '';
            else if (!refusal.code) editedEmail = originalEmail;
            setTimeout(clearError, 5000);
        } finally {
            saving = false;
        }
    }

    // Undo individual field
    function undoField(field: 'username' | 'email') {
        debug.log('ProfileTab', 'undoField', field);
        if (field === 'username') editedUsername = originalUsername;
        else editedEmail = originalEmail;
    }

    // Save all changes
    async function saveAll() {
        debug.log('ProfileTab', 'saveAll');
        saving = true;
        error = null;
        errorCode = null;

        const fields: ('username' | 'email')[] = [];
        if (usernameModified) fields.push('username');
        if (emailModified) fields.push('email');

        const saved: {field: 'username' | 'email'; label: string}[] = [];
        /** The address that waits for its link, when the server answered «pending» (project 71): neither saved nor failed. */
        let waitingFor: string | null = null;
        const failed: {field: 'username' | 'email'; label: string; reason: string; code: string | null}[] = [];

        for (const field of fields) {
            try {
                const payload = field === 'username' ? {username: editedUsername} : emailPayload();
                const answer = await zodiosApi.update_profile_api_v1_auth_profile_put(payload);
                invalidateUserDirectory();
                if (field === 'email' && answer?.email_change === 'pending') {
                    waitingFor = editedEmail;
                    settleAsWaiting();
                    continue;
                }
                saved.push({field, label: field === 'username' ? $_('auth.username') : $_('auth.email')});
                if (field === 'username') originalUsername = editedUsername;
                else originalEmail = editedEmail;
            } catch (e: unknown) {
                if (!isApiError(e)) debug.error('ProfileTab', 'saveAll field failed', e);
                const refusal = describeRefusal(e);
                if (field === 'email' && refusal.code === 'CURRENT_PASSWORD_REQUIRED') await askPasswordAfterRefusal();
                if (field === 'email' && refusal.code === 'ACCOUNT_PROTECTED') {
                    // Not a failure to list: the modal of the host says what to do (A5-1b)
                    protectedEmailOpen = true;
                    notify({name: 'settings.profile.save.refused', detail: {field: 'email', code: 'ACCOUNT_PROTECTED'}});
                    editedEmail = originalEmail;
                    emailPassword = '';
                    continue;
                }
                failed.push({
                    field,
                    label: field === 'username' ? $_('auth.username') : $_('auth.email'),
                    reason: refusal.text,
                    code: refusal.code,
                });
                if (field === 'username') editedUsername = originalUsername;
                else if (refusal.code === 'ACCOUNT_PROTECTED') {
                    // Retrying is no use: the stored address goes back, and with it the question for the password
                    editedEmail = originalEmail;
                    emailPassword = '';
                } else if (refusal.code && !KEEPS_PASSWORD.has(refusal.code)) emailPassword = '';
                else if (!refusal.code) editedEmail = originalEmail;
            }
        }

        if (saved.length > 0 || waitingFor !== null) {
            await auth.checkAuth();
            if (saved.some((item) => item.field === 'email')) adoptStoredEmail();
        }

        if (failed.length > 0) {
            error = failed.map((f) => `${f.label}: ${f.reason}`).join('\n');
            errorCode = failed.find((f) => f.code)?.code ?? null;
            setTimeout(clearError, 5000);
        }

        if (saved.length > 0 || failed.length > 0) {
            const savedList = saved.map((s) => `<li>${s.label}</li>`).join('');
            const failedList = failed.map((f) => `<li>${f.label}</li>`).join('');
            const message =
                failed.length === 0
                    ? `${$_('settings.savedSuccessfully')}:<ul class="mt-1 list-inside list-disc">${savedList}</ul>`
                    : `${$_(saved.length === 0 ? 'settings.profileSaveFailed' : 'settings.profileSavePartial')}:<div class="mt-1">${$_('settings.savedFields')}</div><ul class="list-inside list-disc">${savedList}</ul><div class="mt-1">${$_('settings.failedFields')}</div><ul class="list-inside list-disc">${failedList}</ul>`;
            notify({
                name: failed.length === 0 ? 'settings.profile.saved' : saved.length === 0 ? 'settings.profile.save.failed' : 'settings.profile.save.partial',
                detail: {
                    fields: saved.length,
                    saved: saved.map((s) => s.field),
                    failed: failed.map((f) => f.field),
                    reasons: Object.fromEntries(failed.map((f) => [f.field, f.reason])),
                },
                toast: {variant: failed.length === 0 ? 'success' : saved.length === 0 ? 'error' : 'warning', message},
            });
        }

        if (waitingFor !== null) notifyWaiting(waitingFor);

        saving = false;
    }

    // Undo all changes
    function undoAll() {
        debug.log('ProfileTab', 'undoAll');
        editedUsername = originalUsername;
        editedEmail = originalEmail;
        editedAvatarUrl = originalAvatarUrl;
    }

    // Avatar change handler (from ImagePickerWrapper)
    async function handleAvatarChange(url: string) {
        showAvatarPicker = false;
        editedAvatarUrl = url;
        await saveAvatarField();
    }

    async function saveAvatarField() {
        saving = true;
        error = null;

        try {
            const saved = await zodiosApi.update_user_settings_endpoint_api_v1_settings_user_put({avatar_url: editedAvatarUrl});
            invalidateUserDirectory();
            await auth.checkAuth();
            // PV-I4: the answer carries the address the instance serves; the one picked is not kept.
            const avatarUrl = typeof saved.avatar_url === 'string' ? saved.avatar_url : null;
            originalAvatarUrl = avatarUrl;
            editedAvatarUrl = avatarUrl;
            // Update userSettings store so Sidebar and other components get the new avatar
            const currentSettings = userSettings.get();
            if (currentSettings) {
                userSettings.setDirect({
                    ...currentSettings,
                    avatar_url: avatarUrl,
                });
            }
            notify({
                name: 'settings.profile.avatar.saved',
                detail: {},
                toast: {variant: 'success', message: `${$_('settings.savedSuccessfully')}:<ul class="mt-1 list-inside list-disc">${[$_('common.avatar')].map((l) => `<li>${l}</li>`).join('')}</ul>`},
            });
        } catch (e: unknown) {
            if (!isApiError(e)) debug.error('ProfileTab', 'saveAvatarField failed', e);
            error = extractErrorMessage(e, $_('settings.updateFailed'));
            editedAvatarUrl = originalAvatarUrl;
            setTimeout(() => (error = null), 5000);
        } finally {
            saving = false;
        }
    }

    // The dialog deleted the account: its session is gone, back to the start page
    async function handleAccountDeleted() {
        debug.log('ProfileTab', 'account deleted');
        await auth.logout({accountDeleted: true});
        goto('/');
    }

    function closeDeleteModal() {
        showDeleteModal = false;
    }
</script>

<div class="space-y-6 text-lf-primary" data-testid="profile-tab" data-busy={saving || pendingBusy || accessBusy ? 'true' : 'false'} aria-busy={saving || pendingBusy || accessBusy}>
    <!-- Header with Lock/Unlock + Save/Undo All -->
    <div class="flex items-center justify-between pb-4 border-b border-lf-subtle">
        <div>
            <h3 class="text-lg font-semibold text-lf-primary flex items-center">
                <User class="mr-2" size={20} />
                {$_('settings.profileInfo')}
            </h3>
            <p class="text-sm text-lf-muted">{$_('settings.profileDescription')}</p>
        </div>
        <div class="flex items-center space-x-1">
            {#if !isLocked && hasAnyChanges}
                <Button label={$_('common.saveAll')} icon={Save} display="icon" variant="primary" disabled={emailNeedsPassword} reason={emailNeedsPassword ? $_('settings.emailPasswordHint') : undefined} reasonCode="email-password" busy={saving} onclick={saveAll} data-testid="profile-save-all" />
                <Button label={$_('common.undoAll')} icon={Undo} display="icon" onclick={undoAll} data-testid="profile-undo-all" />
            {/if}
            <!-- Edit toggle button -->
            <Button label={isLocked ? $_('settings.enableEditing') : $_('settings.disableEditing')} icon={isLocked ? Pencil : PencilOff} display="icon" variant="ghost" tone={isLocked ? undefined : 'warning'} onclick={toggleLock} data-testid="profile-edit-toggle" />
            <DocsLink path="user/settings/profile/" label={$_('settings.docsHelp.profile')} icon="book" size={16} testId="profile-docs" />
        </div>
    </div>

    <!-- Status Messages -->
    {#if error}
        <div data-error-code={errorCode ?? ''} data-testid="profile-error">
            <InfoBanner variant="error">
                <span class="text-sm">{error}</span>
            </InfoBanner>
        </div>
    {/if}

    {#if ssoNotice}
        <div bind:this={ssoNoticeElement}>
            <ProviderNotice address={ssoNotice.address} code={ssoNotice.code} notice={ssoNotice.notice} provider={door.label} testId="profile-sso-notice" />
        </div>
    {/if}

    <!-- Avatar Section -->
    <div class="flex items-center gap-4 pb-4 border-b border-lf-subtle" data-testid="profile-avatar">
        <!-- Avatar Preview -->
        <div class="relative group">
            {#if editedAvatarUrl && failedAvatar !== editedAvatarUrl}
                <img src={editedAvatarUrl} alt="Avatar" class="w-20 h-20 rounded-full object-cover border-2 border-lf-subtle" referrerpolicy="no-referrer" onerror={() => (failedAvatar = editedAvatarUrl)} />
            {:else}
                <div class="w-20 h-20 rounded-full bg-lf-neutral flex items-center justify-center">
                    <User size={32} class="text-lf-muted" />
                </div>
            {/if}
            <!-- Upload overlay (only when not locked) - opens AssetPickerModal -->
            {#if !isLocked}
                <!-- svelte-ignore a11y_click_events_have_key_events -->
                <!-- svelte-ignore a11y_no_static_element_interactions -->
                <div class="absolute inset-0 rounded-full bg-lf-overlay opacity-0 group-hover:opacity-100 flex items-center justify-center cursor-pointer transition-opacity" onclick={() => (showAvatarPicker = true)} data-testid="profile-avatar-trigger">
                    <Camera size={20} class="text-lf-on-overlay" />
                </div>
            {/if}
        </div>
        <!-- Avatar Info -->
        <div class="flex-1">
            <h4 class="font-medium text-lf-primary">{$_('common.avatar')}</h4>
            <p class="text-sm text-lf-muted">{$_('settings.avatarHint')}</p>
        </div>
    </div>

    <!-- Account Fields -->
    <div class="space-y-0">
        <!-- Username -->
        <div class="setting-row flex flex-col sm:flex-row sm:items-start sm:justify-between py-4 border-b border-lf-subtle gap-3 {usernameModified ? 'bg-lf-warning-soft/50 -mx-4 px-4' : ''}">
            <!-- Left: Label, hint and action buttons on mobile -->
            <div class="flex-1 min-w-0">
                <div class="flex items-center justify-between min-h-[28px]">
                    <div class="flex items-center text-sm font-medium text-lf-secondary">
                        <User class="mr-2 text-lf-muted" size={16} />
                        {$_('auth.username')}
                    </div>
                    <!-- Action buttons - next to label on mobile, hidden on desktop -->
                    {#if !isLocked && usernameModified}
                        <div class="flex items-center space-x-1 sm:hidden">
                            <Button label={$_('common.save')} icon={Save} display="icon" variant="primary" size="sm" busy={saving} onclick={() => saveField('username')} />
                            <Button label={$_('common.undo')} icon={Undo} display="icon" size="sm" onclick={() => undoField('username')} />
                        </div>
                    {/if}
                </div>
                <p class="text-xs text-lf-muted mt-1">{$_('settings.usernameHint')}</p>
            </div>

            <!-- Right: Actions (desktop only) + Input -->
            <div class="flex items-center space-x-3 w-full sm:w-auto">
                <!-- Action buttons - desktop only -->
                {#if !isLocked}
                    <div class="hidden sm:flex items-center space-x-1">
                        {#if usernameModified}
                            <Button label={$_('common.save')} icon={Save} display="icon" variant="primary" size="sm" busy={saving} onclick={() => saveField('username')} />
                            <Button label={$_('common.undo')} icon={Undo} display="icon" size="sm" onclick={() => undoField('username')} />
                        {/if}
                    </div>
                {/if}

                <!-- Input -->
                <input
                    bind:value={editedUsername}
                    class="px-3 py-2 border border-lf-input rounded-lg bg-lf-field
                           text-lf-primary hover:border-lf-input-hover text-sm w-full sm:w-72 sm:shrink-0 sm:text-right
                           focus:ring-2 focus:ring-lf-focus focus:border-lf-focus transition-all
                           disabled:opacity-50 disabled:cursor-not-allowed"
                    data-testid="profile-username"
                    disabled={saving || isLocked}
                    type="text"
                />
            </div>
        </div>

        <!-- Email -->
        <div class="setting-row flex flex-col sm:flex-row sm:items-start sm:justify-between py-4 border-b border-lf-subtle gap-3 {emailModified ? 'bg-lf-warning-soft/50 -mx-4 px-4' : ''}">
            <!-- Left: Label, hint and action buttons on mobile -->
            <div class="flex-1 min-w-0">
                <div class="flex items-center justify-between min-h-[28px]">
                    <div class="flex items-center text-sm font-medium text-lf-secondary">
                        <Mail class="mr-2 text-lf-muted" size={16} />
                        {$_('auth.email')}
                    </div>
                    <!-- Action buttons - next to label on mobile, hidden on desktop -->
                    {#if !isLocked && emailModified}
                        <div class="flex items-center space-x-1 sm:hidden">
                            <Button
                                label={$_('common.save')}
                                icon={Save}
                                display="icon"
                                variant="primary"
                                size="sm"
                                disabled={emailNeedsPassword}
                                reason={emailNeedsPassword ? $_('settings.emailPasswordHint') : undefined}
                                reasonCode="email-password"
                                busy={saving}
                                onclick={() => saveField('email')}
                                data-testid="profile-email-save"
                            />
                            <Button label={$_('common.undo')} icon={Undo} display="icon" size="sm" onclick={() => undoField('email')} data-testid="profile-email-undo" />
                        </div>
                    {/if}
                </div>
                {#if access.email === 'provider'}
                    <!-- No password to confirm a change with: the address follows the provider -->
                    <div class="mt-1" data-testid="profile-email-followed">
                        <ReasonRemedy plain reason={$_('settings.sso.followed.reason', {values: {provider: door.label}})} remedy={$_('settings.sso.followed.remedy')} />
                    </div>
                {:else if access.email === 'locked'}
                    <div class="mt-1" data-testid="profile-email-locked">
                        <ReasonRemedy plain reason={$_('settings.sso.emailLocked.reason')} remedy={$_('settings.sso.emailLocked.remedy')} />
                    </div>
                {:else if access.email === 'host'}
                    <p class="text-xs text-lf-muted mt-1" data-testid="profile-email-host">{$_('settings.protectedEmail.message')}</p>
                {:else}
                    <p class="text-xs text-lf-muted mt-1">{$_('settings.emailHint')}</p>
                {/if}
            </div>

            <!-- Right: Actions (desktop only) + Input, and under the input the password a change of address asks for (UA2). The field is
                 as wide as that password field (lot E5): the buttons sit beside it, they never take its width -->
            <div class="flex flex-col w-full sm:w-auto sm:items-end gap-3">
                <div class="flex items-center space-x-3 w-full sm:w-auto">
                    <!-- Action buttons - desktop only -->
                    {#if !isLocked}
                        <div class="hidden sm:flex items-center space-x-1">
                            {#if emailModified}
                                <Button
                                    label={$_('common.save')}
                                    icon={Save}
                                    display="icon"
                                    variant="primary"
                                    size="sm"
                                    disabled={emailNeedsPassword}
                                    reason={emailNeedsPassword ? $_('settings.emailPasswordHint') : undefined}
                                    reasonCode="email-password"
                                    busy={saving}
                                    onclick={() => saveField('email')}
                                    data-testid="profile-email-save"
                                />
                                <Button label={$_('common.undo')} icon={Undo} display="icon" size="sm" onclick={() => undoField('email')} data-testid="profile-email-undo" />
                            {/if}
                        </div>
                    {/if}

                    <!-- Input -->
                    <input
                        bind:value={editedEmail}
                        class="px-3 py-2 border border-lf-input rounded-lg bg-lf-field
                               text-lf-primary hover:border-lf-input-hover text-sm w-full sm:w-72 sm:shrink-0 sm:text-right
                               focus:ring-2 focus:ring-lf-focus focus:border-lf-focus transition-all
                               disabled:opacity-50 disabled:cursor-not-allowed"
                        data-testid="profile-email"
                        disabled={saving || isLocked || access.email !== 'own'}
                        type="email"
                    />
                </div>
                {#if access.email === 'provider' && door.provider}
                    <ProviderRoundButton class="w-full sm:w-auto" icon={RefreshCw} label={$_('settings.sso.sync')} onrefused={showSsoRefusal} primary={false} size="md" start={startSync} testId="profile-email-sync" />
                {/if}
                {#if !isLocked && emailAsksPassword}
                    <!-- A6e: the current password, for a change of address only (P18: not for other capitals); the change signs the other devices out. -->
                    <div class="space-y-1 w-full sm:w-72">
                        <label class="sr-only" for="profile-current-password">{$_('settings.currentPassword')}</label>
                        <input
                            bind:value={emailPassword}
                            aria-describedby="profile-email-password-hint"
                            autocomplete="current-password"
                            class="px-3 py-2 border border-lf-input rounded-lg bg-lf-field text-lf-primary placeholder:text-lf-placeholder text-sm w-full focus:ring-2 focus:ring-lf-focus focus:border-lf-focus transition-all disabled:opacity-50 disabled:cursor-not-allowed"
                            data-testid="profile-email-password"
                            disabled={saving}
                            id="profile-current-password"
                            name="current-password"
                            placeholder={$_('settings.currentPassword')}
                            type="password"
                        />
                        <p class="text-xs text-lf-muted" data-testid="profile-email-password-hint" id="profile-email-password-hint">{$_('settings.emailPasswordHint')}</p>
                    </div>
                {/if}
            </div>
        </div>

        <!-- The change of address that waits for its link, under the Email row (project 71) -->
        {#if pendingChange}
            <div class="pb-4 border-b border-lf-subtle">
                <PendingEmailChangeBox email={pendingChange.email} expiresAt={pendingChange.expires_at} busy={saving || pendingBusy} onResend={resendPendingChange} onCancel={cancelPendingChange} />
            </div>
        {/if}

        <!-- Account Created (readonly) -->
        <div class="setting-row flex flex-col sm:flex-row sm:items-start sm:justify-between py-4 gap-2">
            <!-- Left: Label -->
            <div class="flex-1 min-w-0">
                <div class="flex items-center text-sm font-medium text-lf-secondary">
                    <Calendar class="mr-2 text-lf-muted" size={16} />
                    {$_('settings.accountCreated')}
                </div>
            </div>

            <!-- Right: Value -->
            <div class="text-sm text-lf-secondary sm:text-right">
                {formatDate($currentUser?.created_at, $uiLocaleStore)}
            </div>
        </div>
    </div>

    <!-- Security Section -->
    <div class="pt-6 border-t border-lf-subtle">
        <h3 class="text-lg font-semibold text-lf-secondary mb-4 flex items-center">
            <Key class="mr-2" size={20} />
            {$_('settings.security')}
        </h3>

        <div class="space-y-0">
            {#if access.password === 'change'}
                <!-- Change Password -->
                <div class="setting-row flex flex-col sm:flex-row sm:items-start sm:justify-between py-4 border-b border-lf-subtle gap-3">
                    <div class="flex-1 min-w-0">
                        <div class="text-sm font-medium text-lf-secondary">{$_('settings.changePassword')}</div>
                        <p class="text-xs text-lf-muted mt-1">{$_('settings.changePasswordDescription')}</p>
                    </div>
                    <Button label={$_('settings.changePassword')} variant="primary" class="w-full sm:w-auto" onclick={() => (showPasswordModal = true)} data-testid="change-password-button" />
                </div>
            {:else if access.password !== 'none'}
                <!-- No password: why, and how to have one -->
                <div class="setting-row py-4 border-b border-lf-subtle space-y-1" data-testid="profile-no-password" data-tone={access.password.tone}>
                    <div class="text-sm font-medium text-lf-secondary">{$_('auth.password')}</div>
                    {#if access.password.tone === 'warning'}
                        <div class="pt-1">
                            <InfoBanner variant="warning"><ReasonRemedy reason={$_(access.password.reason, {values: {provider: door.label}})} remedy={access.password.remedy ? $_(access.password.remedy) : undefined} /></InfoBanner>
                        </div>
                    {:else}
                        <ReasonRemedy plain reason={$_(access.password.reason, {values: {provider: door.label}})} remedy={access.password.remedy ? $_(access.password.remedy) : undefined} />
                    {/if}
                </div>
            {/if}

            {#if ssoLink && access.sso}
                <SsoAccountRow link={ssoLink} onLink={openLinkModal} onUnlink={() => (showUnlinkConfirm = true)} provider={door.label} row={access.sso} />
            {/if}

            <PersonalDataExport />

            <!-- Delete Account -->
            <div class="setting-row flex flex-col sm:flex-row sm:items-start sm:justify-between py-4 gap-3">
                <div class="flex-1 min-w-0">
                    <div class="text-sm font-medium text-lf-danger">{$_('settings.deleteAccount')}</div>
                    <p class="text-xs text-lf-muted mt-1">{$_('settings.deleteAccountDescription')}</p>
                </div>
                <Button label={$_('settings.deleteAccount')} variant="danger-solid" class="w-full sm:w-auto" onclick={() => (showDeleteModal = true)} data-testid="delete-account-button" />
            </div>
        </div>
    </div>
</div>

<!-- Password Change Modal -->
<PasswordChangeModal isOpen={showPasswordModal} onclose={() => (showPasswordModal = false)} />

<LinkSsoModal mode={door.mode} onClose={() => (showLinkModal = false)} open={showLinkModal} provider={door.label} />

<ConfirmModal
    confirmIcon={Unlink}
    confirmText={$_('settings.sso.unlink')}
    message={$_('settings.sso.unlinkBody')}
    onCancel={() => (showUnlinkConfirm = false)}
    onConfirm={unlink}
    open={showUnlinkConfirm}
    testId="sso-unlink-dialog"
    title={$_('settings.sso.unlinkTitle', {values: {provider: door.label}})}
    warning
/>

<!-- Discard Changes Confirmation -->
<ConfirmModal
    cancelText={$_('common.continueEditing')}
    confirmText={$_('settings.discardAndLock')}
    message={$_('settings.discardChangesWarning')}
    onCancel={cancelDiscard}
    onConfirm={confirmDiscard}
    open={showDiscardConfirm}
    testId="profile-discard-dialog"
    title={$_('common.discardChanges')}
    warning
/>

<!-- Delete Account: what the deletion would take, then the username typed (AccountDeletionDialog, shared with the Users tab) -->
{#if showDeleteModal && $currentUser}
    <AccountDeletionDialog account={{id: $currentUser.id, username: $currentUser.username, is_active: true}} mode="self" onClose={closeDeleteModal} onDeleted={handleAccountDeleted} open testIdPrefix="profile-delete" />
{/if}

<!-- The paying administrator of a managed instance changes its address through the host (A5-1b) -->
<ProtectedEmailModal onClose={() => (protectedEmailOpen = false)} open={protectedEmailOpen} />

<!-- Avatar Image Picker (AssetPicker + ImageEditModal combined) -->
<ImagePickerWrapper circularPreview={true} filterImages={true} initialUrl={editedAvatarUrl || ''} oncancel={() => (showAvatarPicker = false)} onchange={handleAvatarChange} open={showAvatarPicker} preset="avatar" title={$_('settings.selectAvatar') || 'Select Avatar'} />
