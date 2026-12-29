/**
 * The administration in the demo: «Demo» is shown as an administrator, and in the test database is not one.
 *
 * Each question an administrator's page asks has one of these to answer it, and the recorder, the page it visits and
 * `recording.mjs` all ask `basketOf` which:
 * - `written`: the answers of this file. They would speak of the computer or of other people, so the backend is not asked:
 *   a field to clean would let through the one written tomorrow. People, copies and figures are invented.
 * - `admin`: the test administrator. Long and harmless.
 * - `quiet`: what the page repeats by itself (`demoQuiet.ts`).
 * - `never`: no page of the demo asks it.
 * - `demo`: «Demo», for every other question. An administrator would be given the brokers and the files of the others too.
 */

/** @typedef {'written' | 'admin' | 'quiet' | 'never' | 'demo'} Basket */
/** @typedef {{app_version: string, python_version: string, backend_dependencies: {name: string, version: string}[], frontend_dependencies: {name: string, version: string}[]}} Versions */

const API = '/api/v1';

/** The addresses whose answer is in this file. `{id}` is any number. */
export const WRITTEN = [
    'system/info',
    'system/plugin-diagnostics',
    'system/connection',
    'system/instance',
    'system/block',
    'security/checks',
    'users',
    'users/search',
    'users/account-links',
    'users/over-limit',
    'users/{id}/deletion-preview',
    'backup/instance/storage',
    'backup/instance/jobs',
    'backup/instance/options',
    'email/status',
    'settings/global',
    'settings/scheduler/log',
    'settings/scheduler/state',
].map((path) => `${API}/${path}`);

export const ASKED_AS_ADMIN = ['settings/global/password-login', 'settings/cache/status', 'settings/plugins'].map((path) => `${API}/${path}`);

export const QUIET = ['backup/restore/status', 'backup/restore/stages'].map((path) => `${API}/${path}`);

/** The administrator's reads that no page of the demo comes to, and why. @type {Readonly<Record<string, string>>} */
export const NEVER_ASKED = {
    [`${API}/backup/instance/jobs/{id}`]: 'follows a backup being made, and none is ever begun',
    [`${API}/backup/instance/jobs/{id}/file`]: 'a file to download: the click stops at the bar',
    [`${API}/backup/restore/stage/{id}`]: 'follows the check of an uploaded backup, and none is ever uploaded',
    [`${API}/backup/restore/stage/{id}/avatar/{id}`]: 'the pictures of the people in an uploaded backup',
};

const matcher = (/** @type {readonly string[]} */ paths) => new RegExp(`^(?:${paths.map((path) => path.replaceAll(/\{\w+\}/g, '[^/]+')).join('|')})$`);
/** @type {readonly [Basket, RegExp][]} */
const BASKETS = [
    ['written', matcher(WRITTEN)],
    ['admin', matcher(ASKED_AS_ADMIN)],
    ['quiet', matcher(QUIET)],
    ['never', matcher(Object.keys(NEVER_ASKED))],
];

/** Who answers a question. Only a read of the administration has a basket of its own.
 * @param {string} method
 * @param {string} path Without the query.
 * @returns {Basket}
 */
export const basketOf = (method, path) => (method.toUpperCase() === 'GET' && BASKETS.find(([, pattern]) => pattern.test(path))?.[0]) || 'demo';

/**
 * What of the live app's answer the demo shows otherwise, before the page or the recording reads it: the visitor administers.
 * @param {string} path
 * @param {any} answer
 */
export const asAdministrator = (path, answer) => (path === `${API}/auth/me` && answer?.user ? {...answer, user: {...answer.user, is_superuser: true}} : answer);

/** The other people. Their numbers are the first ones «Demo» does not have. */
const OTHERS = [
    {username: 'Charlie', isAdmin: true, since: 410},
    {username: 'Alice', isAdmin: false, since: 365},
    {username: 'Bob', isAdmin: false, since: 240},
    {username: 'Carol', isAdmin: false, since: 89},
];
export const NAMES = ['Demo', ...OTHERS.map(({username}) => username)];

/** What deleting each of them would take away. @type {Readonly<Record<string, {brokers_deleted: object[], brokers_left: object[], transfers_unpaired: number}>>} */
const DELETIONS = {
    Charlie: {brokers_deleted: [{id: 901, name: 'Harbour Savings', transactions: 40}], brokers_left: [{id: 902, name: 'Family Account', role: 'EDITOR'}], transfers_unpaired: 0},
    Alice: {brokers_deleted: [{id: 902, name: 'Family Account', transactions: 120}], brokers_left: [], transfers_unpaired: 2},
    Bob: {brokers_deleted: [{id: 903, name: 'North Broker', transactions: 60}], brokers_left: [{id: 902, name: 'Family Account', role: 'VIEWER'}], transfers_unpaired: 0},
    Carol: {brokers_deleted: [], brokers_left: [{id: 902, name: 'Family Account', role: 'VIEWER'}], transfers_unpaired: 0},
};

/** The checks of an instance with nothing to look at: the identifier of each one, and its sentence. */
const CHECKS = [
    ['platform.jwt_secret', 'instance.checks.jwtSecret.ok'],
    ['platform.secrets_set_twice', 'instance.checks.secretsSetTwice.ok'],
    ['platform.instance_key', 'instance.checks.instanceKey.ok'],
    ['platform.session_cookie', 'instance.checks.sessionCookie.ok'],
    ['platform.client_address', 'instance.checks.clientAddress.ok'],
    ['platform.frame_protection', 'instance.checks.frameProtection.on'],
    ['platform.csp_report_only', 'instance.checks.cspReportOnly.offSelfHosted'],
    ['platform.log_level', 'instance.checks.logLevel.ok'],
    ['platform.hosting_panel', 'instance.checks.hostingPanel.off'],
    ['platform.test_mode', 'instance.checks.testMode.off'],
    ['backup.panel_token', 'backup.checks.panelToken.off'],
    ['backup.upload_limit', 'backup.checks.uploadLimit.unlimited'],
    ['backup.restore_limit', 'backup.checks.restoreLimit.unlimited'],
    ['backup.recipients', 'backup.checks.recipients.off'],
    ['accounts.login_limit', 'auth.checks.loginLimit.ok'],
    ['accounts.owner_email_change', 'auth.checks.ownerEmailChange.ok'],
    ['email.smtp', 'email.checks.smtp.off'],
    ['email.smtp_encryption', 'email.checks.smtpEncryption.ok'],
    ['email.links', 'email.checks.links.ok'],
    ['platform.plugin_secrets', 'instance.checks.pluginSecrets.ok'],
    ['platform.instance_key_check', 'instance.checks.instanceKey.ok'],
].map(([check_id, i18n_key]) => ({check_id, severity: 'ok', i18n_key, detail: {}}));

/** The settings of a new install. The password rule is not among them: it exists only beside a sign-in provider. @type {Readonly<Record<string, [string, string]>>} */
const SETTINGS = {
    session_ttl_hours: ['24', 'int'],
    registration_mode: ['invite', 'str'],
    require_email_verification: ['false', 'bool'],
    max_file_upload_mb: ['10', 'int'],
    backup_cleanup_max_mb: ['0', 'int'],
    backup_cleanup_max_days: ['0', 'int'],
    storage_limit_mb: ['0', 'int'],
    update_check_enabled: ['true', 'bool'],
    scheduler_enabled: ['true', 'bool'],
    scheduler_current_price_frequency_minutes: ['10', 'int'],
    scheduler_history_sync_times: ['06:00,23:00', 'str'],
    scheduler_history_sync_days: ['mon,tue,wed,thu,fri,sat', 'str'],
    scheduler_history_sync_horizon_days: ['14', 'int'],
    scheduler_profile_read_days: ['sat', 'str'],
    scheduler_profile_read_times: ['03:00', 'str'],
    scheduler_timezone: ['UTC', 'str'],
    default_currency: ['EUR', 'str'],
    default_language: ['en', 'str'],
    default_theme: ['auto', 'str'],
    default_chart_line_shape: ['segments', 'str'],
};

const passwordRules = (/** @type {number} */ length) => [{code: 'min_length', value: length}, ...['uppercase', 'lowercase', 'digit', 'special'].map((code) => ({code, value: null}))];

const MB = 1024 * 1024;

/**
 * Every written answer, by its address. The same on every part of a recording: it follows only the day, whose hours are
 * already past in any time zone, who «Demo» is, and the versions, which the backend says.
 * @param {{recordedOn: string, visitorId: number, versions: Versions}} of
 * @returns {Record<string, any>}
 */
export function writtenAnswers({recordedOn, visitorId, versions}) {
    const at = (/** @type {number} */ daysBefore, hour = 9) => new Date(Date.parse(`${recordedOn}T00:00:00Z`) - daysBefore * 86_400_000 + hour * 3_600_000).toISOString().replace('.000Z', 'Z');
    const free = Array.from({length: OTHERS.length + 1}, (_one, index) => index + 1).filter((id) => id !== visitorId);
    const people = [{id: visitorId, username: 'Demo', isAdmin: true, since: 400}, ...OTHERS.map((one, index) => ({...one, id: free[index]}))].sort((a, b) => a.id - b.id);
    const address = (/** @type {string} */ name) => `${name.toLowerCase()}@example.com`;

    const backup = (/** @type {string} */ job_id, /** @type {number} */ daysBefore, /** @type {string} */ origin, /** @type {number} */ size) => {
        const parts = {database_bytes: size, uploads_bytes: 4 * MB, broker_reports_bytes: 6 * MB, other_bytes: 0};
        return {
            job_id,
            status: 'done',
            phase: null,
            done_bytes: size + 10 * MB,
            total_bytes: size + 10 * MB,
            created_at: at(daysBefore),
            finished_at: at(daysBefore),
            file_name: `librefolio-backup-${at(daysBefore).slice(0, 10).replaceAll('-', '')}-090000.zip`,
            file_size: size,
            file_sha256: null,
            warnings: [],
            error_code: null,
            encrypted: false,
            instance_key_included: false,
            sealed: false,
            sealed_recipients: [],
            origin,
            content_bytes: size + 10 * MB,
            content_parts: parts,
        };
    };
    const backups = [backup('demo-backup-2', 2, 'ui', 20 * MB), backup('demo-backup-1', 16, 'cli', 15 * MB)];
    const sizes = {database_bytes: 20 * MB, uploads_bytes: 4 * MB, broker_reports_bytes: 6 * MB, backups_bytes: 35 * MB, other_bytes: 5 * MB};

    const priced = (/** @type {string} */ name) => ({name, ok: true, icon_url: null, error: null, deferred: false, retry_after: null});
    const synced = (/** @type {string} */ name, /** @type {string | null} */ error = null) => ({name, status: error ? 'error' : 'ok', icon_url: null, errors: error ? [error] : null, provider: 'Simulated', prices_changed: error ? 0 : 1, events_changed: 0, deferred: false, retry_after: null});
    const rate = {pair: 'EUR/USD', status: 'ok', base: 'EUR', quote: 'USD', errors: null, provider: 'Simulated', points_changed: 1, deferred: false, retry_after: null};
    const [apple, microsoft, world] = ['Apple Inc.', 'Microsoft Corporation', 'Amundi Core MSCI World UCITS ETF Acc'];

    /** The newest first, as the backend gives them. */
    const runs = [
        {ts: at(1, 9), job: 'current_price', duration_s: 2, status: 'ok', summary: {ok: 3, err: 0, deferred: 0}, retry_at: null, items: [apple, microsoft, world].map(priced)},
        {
            ts: at(1, 6),
            job: 'history_sync',
            duration_s: 5,
            status: 'partial',
            summary: {assets_ok: 2, assets_err: 1, fx_ok: 1, fx_err: 0, assets_deferred: 0, fx_deferred: 0},
            retry_at: null,
            assets: [synced(apple), synced(microsoft), synced(world, 'The source did not answer in time')],
            fx: [rate],
        },
        {ts: at(2, 23), job: 'history_sync', duration_s: 4, status: 'ok', summary: {assets_ok: 3, assets_err: 0, fx_ok: 1, fx_err: 0, assets_deferred: 0, fx_deferred: 0}, retry_at: null, assets: [apple, microsoft, world].map((name) => synced(name)), fx: [rate]},
    ];
    /** When a job last ran, as its newest run says: the page shows both. */
    const lastOf = (/** @type {string} */ job) => {
        const last = runs.find((run) => run.job === job);
        return {last_run_at: last?.ts ?? null, last_status: last?.status ?? null, retry_at: null, consecutive_failures: 0, next_attempt_at: null};
    };

    const link = {purpose: 'invite', username: null, grants_admin: false, used_at: null, used_by_username: null, revoked_at: null};
    /** @type {Record<string, any>} */
    const answers = {
        'system/info': {
            app_version: versions.app_version,
            python_version: versions.python_version,
            os_name: 'Linux',
            os_version: '',
            platform: 'Linux',
            deployment_mode: 'docker',
            backend_dependencies: versions.backend_dependencies.map(({name, version}) => ({name, version})),
            frontend_dependencies: versions.frontend_dependencies.map(({name, version}) => ({name, version})),
        },
        'system/plugin-diagnostics': [],
        'system/connection': {client_class: 'public', cookie_secure: true},
        'system/instance': {
            profile: 'selfhosted',
            mode: 'normal',
            restore_interrupted: false,
            restore_interrupted_reason: null,
            accounts: {registration_mode: 'invite', registration_locked: false, first_account_open: false, password_rules: passwordRules(8), provider: null, password_login: 'on'},
            email: {links: false},
            support_url: null,
            legal: {terms_url: null, privacy_url: null},
            update_check_enabled: true,
            // The visit of the site reads the console: at «error» an answer refused by mistake would leave no line there.
            client_log_level: 'debug',
        },
        'system/block': {blocked: false, deletion_date: null, billing_url: null, backup_available: true},
        'security/checks': {items: CHECKS, notices: []},
        users: {
            items: people.map(({id, username, isAdmin, since}) => ({
                id,
                username,
                email: address(username),
                is_active: true,
                is_superuser: isAdmin,
                created_at: at(since),
                protected: false,
                holds_place: false,
                pending_setup: false,
                pending_verification: false,
                pending_email_change: false,
                avatar_url: null,
                has_password: true,
                password_allowed: true,
                provider_linked: false,
                provider_last_login_at: null,
                has_way_in: true,
            })),
            usage: {used: people.length, max_users: null, billing_url: null},
        },
        // Whole: `cutPeople` gives what a search asks.
        'users/search': {items: people.map(({id, username, isAdmin}) => ({id, username, avatar_url: null, is_admin: isAdmin, email: address(username)})).sort((a, b) => (a.username < b.username ? -1 : 1))},
        'users/account-links': {
            items: [
                {...link, id: 2, state: 'open', revocable: true, email: 'dave@example.com', created_by_username: 'Demo', created_at: at(1), expires_at: at(-6)},
                {...link, id: 1, state: 'used', revocable: false, email: address('Carol'), created_by_username: 'Charlie', created_at: at(90), expires_at: at(83), used_at: at(89), used_by_username: 'Carol'},
            ],
        },
        'users/over-limit': {over_limit: false, active: people.length, max_users: null, live_invites: 0, max_keep: 0, users: []},
        'backup/instance/storage': {...sizes, data_bytes: Object.values(sizes).reduce((sum, one) => sum + one, 0), volume_total_bytes: null, volume_used_bytes: null, volume_free_bytes: null, limit_mb: null, limit_locked: false, restore_bytes: 0},
        'backup/instance/jobs': {items: backups, backup_reminder: {last_backup_at: backups[0].created_at, days_ago: 2, overdue: false, removed_by_restore: null}},
        'backup/instance/options': {password_rules: passwordRules(12)},
        'email/status': {state: 'off', problem: null, variable: null, checks: CHECKS.filter(({check_id}) => check_id.startsWith('email.')), budget: null, links: {ready: false, base: null, problem: null}},
        'settings/global': {items: Object.entries(SETTINGS).map(([key, [value, value_type]]) => ({key, value, value_type, description: null, updated_at: null}))},
        'settings/scheduler/log': {entries: runs},
        'settings/scheduler/state': {
            current_price: lastOf('current_price'),
            history_sync: lastOf('history_sync'),
            profile_read: lastOf('profile_read'),
            server_tz: 'UTC',
            server_now_utc: '09:05',
            scheduler_timezone: SETTINGS.scheduler_timezone[0],
        },
        ...Object.fromEntries(people.filter(({username}) => username in DELETIONS).map(({id, username}) => [`users/${id}/deletion-preview`, {username, ...DELETIONS[username]}])),
    };
    return Object.fromEntries(Object.entries(answers).map(([path, answer]) => [`${API}/${path}`, answer]));
}
