/**
 * Anchors that moved when the long pages of the admin guide were split (lot DOC-1).
 *
 * `admin/configuration/#csp` is now `admin/configuration_security/#csp`: a bookmark, a README or an old message that
 * still carries the old address would open the right page at its top. This script, loaded on every page, reads the
 * address: on an admin page that lost the anchor in the hash, it goes to the page that has it now. The links of the app
 * and of the documentation were updated; this is for the addresses outside them.
 *
 * `MOVED_ANCHORS` is generated from the split (page → anchor → the page that holds it now) and checked by
 * `test_docs_admin_references.py`: every anchor an old page had is still on it or listed here. No dependency.
 */
(function (root) {
    'use strict';

    var MOVED_ANCHORS = {
    "backup_restore": {
        "a-restore-waiting": "backup_restore/restore_app",
        "after-restore": "backup_moving",
        "backup-cleanup": "backup_restore/kept",
        "bring-home": "backup_moving",
        "by-hand": "backup_moving",
        "check": "backup_restore/check",
        "check-refused": "backup_moving",
        "command-line": "backup_restore/create_cli",
        "how-it-went": "backup_restore/restore_app",
        "keep-copies": "backup_restore/off_server",
        "kept-backups": "backup_restore/kept",
        "never-backwards": "backup_moving",
        "next-start": "backup_restore/next_start",
        "restart-problems": "backup_moving",
        "restic": "backup_restore/off_server",
        "restore-command": "backup_restore/restore_cli",
        "restore-settings": "backup_restore/restore_app",
        "restore-settings-problems": "backup_moving",
        "restore-upload-limit": "backup_restore/restore_limits",
        "sealed": "backup_sealed",
        "sealed-by-hand": "backup_sealed",
        "sealed-contents": "backup_sealed",
        "sealed-cron": "backup_sealed",
        "sealed-key": "backup_sealed",
        "sealed-open": "backup_sealed",
        "sealed-problems": "backup_moving",
        "sealed-recipients": "backup_sealed",
        "sealed-rotation": "backup_sealed",
        "secure": "backup_restore/secure",
        "secure-problems": "backup_moving",
        "settings-backup": "backup_restore/create_app",
        "space-used": "backup_restore/space",
        "supervisors": "backup_restore/next_start",
        "troubleshooting": "backup_moving",
        "what-the-report-says": "backup_restore/restore_app"
    },
    "cli_backup": {
        "backup-decrypt": "cli_backup/secure",
        "backup-docker": "cli_backup/docker",
        "backup-kept": "cli_backup/create",
        "backup-pending": "cli_backup/pending",
        "backup-pending-json": "cli_backup/pending_scripts",
        "backup-pending-unreadable": "cli_backup/pending",
        "backup-restore": "cli_backup/restore",
        "backup-restore-dry-run": "cli_backup/dry_run",
        "backup-restore-instance-key": "cli_backup/instance_key",
        "backup-sealed": "cli_backup/sealed",
        "backup-secure": "cli_backup/secure",
        "check-an-archive": "cli_backup/inspect",
        "create-an-archive": "cli_backup/create",
        "use-an-archive-on-another-installation": "cli_backup/other_installation",
        "what-the-archive-holds": "cli_backup/inspect"
    },
    "cli_tools": {
        "add-missing-global-settings": "cli_tools/database",
        "apply-migrations": "cli_tools/database",
        "backup": "cli_backup",
        "backup-decrypt": "cli_backup/secure",
        "backup-docker": "cli_backup/docker",
        "backup-pending": "cli_backup/pending",
        "backup-pending-json": "cli_backup/pending_scripts",
        "backup-pending-unreadable": "cli_backup/pending",
        "backup-restore": "cli_backup/restore",
        "backup-restore-dry-run": "cli_backup/dry_run",
        "backup-restore-instance-key": "cli_backup/instance_key",
        "backup-sealed": "cli_backup/sealed",
        "backup-secure": "cli_backup/secure",
        "check-an-archive": "cli_backup/inspect",
        "create-an-archive": "cli_backup/create",
        "create-and-list-users": "users/command_line/create",
        "currency-codes": "cli_tools/currency_codes",
        "email-case-conflict": "cli_tools/email_case_conflict",
        "grant-or-remove-administrator-rights": "users/command_line/admin_rights",
        "invite": "users/command_line/invite",
        "maintain-the-database": "cli_tools/database",
        "manage-users": "users/command_line",
        "post-migration-fixes": "cli_tools/post_migration_fixes",
        "reassign-owner": "users/command_line/reassign_owner",
        "reset-a-password-or-lock-an-account": "users/command_line/reset_lock",
        "reset-link": "users/command_line/reset_link",
        "reset-onboarding": "users/command_line/reset_onboarding",
        "reset-the-database": "cli_tools/database",
        "set-email": "users/command_line/set_email",
        "setup-link": "users/command_line/setup_link",
        "start-the-server": "cli_tools/server",
        "use-an-archive-on-another-installation": "cli_backup/other_installation",
        "what-the-archive-holds": "cli_backup/inspect"
    },
    "configuration": {
        "accounts": "configuration_accounts/sign_ups",
        "browser-protections": "configuration_security",
        "csp": "configuration_security/csp",
        "csp-address-check": "configuration_security/csp",
        "csp-blocked-script": "configuration_security/csp",
        "csp-public-url": "configuration_security/csp",
        "csp-report-only": "configuration_security/report_only",
        "frame-protection": "configuration_security/frame_protection",
        "initial-admin": "configuration_accounts/initial_admin",
        "instance-key": "configuration_secrets/instance_key",
        "login-limit": "configuration_accounts/login_limit",
        "optional-web-search-for-new-assets": "configuration_accounts/web_search",
        "parameters-set-by-the-tools": "configuration/tool_parameters",
        "plugin-secrets": "configuration_secrets/plugin_settings",
        "plugin-settings": "configuration_secrets/plugin_settings",
        "plugin-variable-lock": "configuration_secrets/plugin_settings",
        "plugin-variables": "configuration_secrets/plugin_settings",
        "provider-order": "configuration_accounts/providers",
        "secret-files": "configuration_secrets/secrets",
        "secrets": "configuration_secrets/secrets",
        "session-cookie-secure": "configuration/sessions",
        "shutdown": "configuration_security/shutdown",
        "startup-checks": "configuration_security/startup_checks",
        "user-limit": "configuration_accounts/user_limit"
    },
    "configuration_accounts": {
        "accounts": "configuration_accounts/sign_ups",
        "enabled-providers": "configuration_accounts/providers",
        "initial-admin": "configuration_accounts/initial_admin",
        "login-limit": "configuration_accounts/login_limit",
        "login-limit-off": "configuration_accounts/login_limit",
        "optional-web-search-for-new-assets": "configuration_accounts/web_search",
        "provider-order": "configuration_accounts/providers",
        "untrusted-proxy-warning": "configuration_accounts/login_limit",
        "user-limit": "configuration_accounts/user_limit",
        "user-limit-over": "configuration_accounts/user_limit"
    },
    "configuration_secrets": {
        "instance-key": "configuration_secrets/instance_key",
        "instance-key-check": "configuration_secrets/instance_key",
        "plugin-secrets": "configuration_secrets/plugin_settings",
        "plugin-settings": "configuration_secrets/plugin_settings",
        "plugin-variable-lock": "configuration_secrets/plugin_settings",
        "plugin-variables": "configuration_secrets/plugin_settings",
        "secret-files": "configuration_secrets/secrets",
        "secrets": "configuration_secrets/secrets"
    },
    "configuration_security": {
        "csp": "configuration_security/csp",
        "csp-address-check": "configuration_security/csp",
        "csp-blocked-script": "configuration_security/csp",
        "csp-public-url": "configuration_security/csp",
        "csp-report-only": "configuration_security/report_only",
        "frame-protection": "configuration_security/frame_protection",
        "shutdown": "configuration_security/shutdown",
        "startup-checks": "configuration_security/startup_checks"
    },
    "connection_checks": {
        "client-address": "connection_proxy/visitor_address",
        "reverse-proxy": "connection_proxy",
        "tailscale": "connection_proxy/tailscale_docker",
        "untrusted-proxy": "connection_proxy/untrusted_proxy"
    },
    "connection_proxy": {
        "address-path": "connection_proxy/visitor_address",
        "client-address": "connection_proxy/visitor_address",
        "path-docker-host": "connection_proxy/paths",
        "path-docker-network": "connection_proxy/paths",
        "path-host": "connection_proxy/paths",
        "path-own-header": "connection_proxy/paths",
        "paths": "connection_proxy/paths",
        "per-proxy": "connection_proxy/per_proxy",
        "tailscale": "connection_proxy/tailscale_docker",
        "untrusted-proxy": "connection_proxy/untrusted_proxy"
    },
    "docker_advanced": {
        "1-customizing-docker-composeyml": "docker_advanced/compose",
        "3-database-backup": "docker_advanced/database_backup",
        "4-environment-variables": "docker_advanced/compose",
        "cli-commands": "docker_advanced/commands",
        "data-directory-librefolio-data": "docker_advanced/compose",
        "docker-composeyml": "docker_advanced/compose",
        "docker-exec": "docker_advanced/commands",
        "post-migration-fixes": "docker_advanced/post_migration",
        "resolution-priority": "docker_advanced/compose",
        "running-the-fixes-with-the-server-stopped": "docker_advanced/post_migration",
        "service-librefolio": "docker_advanced/compose",
        "test-mode": "docker_advanced/commands",
        "user-and-permissions": "docker_advanced/permissions",
        "verify-image": "docker_advanced/verify_image"
    },
    "email": {
        "activation-limits": "email_flows/activation_limits",
        "admin-links": "email_flows/admin_links",
        "configuration-problems": "email_troubleshooting/configuration",
        "email-change-notice": "email_flows/email_change",
        "email-tab": "email/email_tab",
        "encryption-modes": "configuration/email",
        "examples": "email/examples",
        "forgot-password": "email_flows/forgot_password",
        "librefolio-signup-emails-per-address": "configuration/email",
        "librefolio-smtp-from": "configuration/email",
        "librefolio-smtp-host": "configuration/email",
        "librefolio-smtp-max-per-hour": "configuration/email",
        "librefolio-smtp-password": "configuration/email",
        "librefolio-smtp-port": "configuration/email",
        "librefolio-smtp-reply-to": "configuration/email",
        "librefolio-smtp-tls": "configuration/email",
        "librefolio-smtp-user": "configuration/email",
        "links-check": "email/email_tab",
        "logs": "email_troubleshooting/logs",
        "public-url": "email_flows/public_url",
        "security": "email_troubleshooting/security",
        "sending-errors": "email_troubleshooting/sending",
        "state": "email/email_tab",
        "test-email": "email/email_tab",
        "troubleshooting": "email_troubleshooting",
        "variables": "configuration/email",
        "verification": "email_flows/verification",
        "verification-limits": "email_flows/verification_limits",
        "verification-switch": "email_flows/verification",
        "verification-waiting": "email_flows/verification_waiting"
    },
    "email_flows": {
        "activation-limits": "email_flows/activation_limits",
        "admin-links": "email_flows/admin_links",
        "email-change-notice": "email_flows/email_change",
        "email-change-verified": "email_flows/email_change",
        "forgot-password": "email_flows/forgot_password",
        "public-url": "email_flows/public_url",
        "verification": "email_flows/verification",
        "verification-limits": "email_flows/verification_limits",
        "verification-switch": "email_flows/verification",
        "verification-waiting": "email_flows/verification_waiting"
    },
    "email_troubleshooting": {
        "configuration-problems": "email_troubleshooting/configuration",
        "logs": "email_troubleshooting/logs",
        "security": "email_troubleshooting/security",
        "sending-errors": "email_troubleshooting/sending"
    },
    "service_exposure": {
        "3-startup-and-approval": "service_exposure_funnel/multi_funnel/start",
        "enabling-funnel-and-acls-on-the-console": "service_exposure_funnel",
        "level-3-public-https-address-with-tailscale-funnel": "service_exposure_funnel",
        "level-4-multi-funnel-with-docker-sidecars": "service_exposure_funnel/multi_funnel",
        "step-1-prepare-the-folder-and-the-script": "service_exposure_funnel/multi_funnel/prepare",
        "step-1-start-the-funnel-on-the-server": "service_exposure_funnel",
        "step-2-approve-and-wait-for-propagation": "service_exposure_funnel",
        "step-2-configure-docker-compose": "service_exposure_funnel/multi_funnel/compose"
    },
    "service_exposure_funnel": {
        "3-startup-and-approval": "service_exposure_funnel/multi_funnel/start",
        "level-4-multi-funnel-with-docker-sidecars": "service_exposure_funnel/multi_funnel",
        "step-1-prepare-the-folder-and-the-script": "service_exposure_funnel/multi_funnel/prepare",
        "step-2-configure-docker-compose": "service_exposure_funnel/multi_funnel/compose"
    },
    "service_exposure_funnel/multi_funnel": {
        "3-startup-and-approval": "service_exposure_funnel/multi_funnel/start",
        "step-1-prepare-the-folder-and-the-script": "service_exposure_funnel/multi_funnel/prepare",
        "step-2-configure-docker-compose": "service_exposure_funnel/multi_funnel/compose"
    },
    "settings": {
        "1-unlock-the-tab": "settings/change",
        "2-edit-and-save": "settings/change",
        "change-a-setting": "settings/change",
        "configure-the-schedule": "settings/scheduler",
        "market-data-scheduler": "settings/scheduler",
        "open-registration-warning": "settings/registration",
        "provider-pauses": "settings/provider_pauses",
        "provider-pauses-effects": "settings/provider_pauses",
        "provider-pauses-length": "settings/provider_pauses",
        "provider-pauses-log": "settings/provider_pauses",
        "provider-pauses-memory": "settings/provider_pauses",
        "read-the-scheduler-log": "settings/scheduler",
        "registration": "settings/registration",
        "security-badge": "settings/security_tab",
        "security-findings": "settings/security_tab",
        "security-passed": "settings/security_tab",
        "security-refresh": "settings/security_tab",
        "security-tab": "settings/security_tab",
        "server-caches": "settings/server_caches",
        "what-each-setting-does": "settings/what_each_setting"
    },
    "users": {
        "account-links": "users/account_links",
        "accounts": "users/accounts",
        "action-off": "users/accounts",
        "actions": "users/accounts",
        "cancel-setup": "users/waiting",
        "delete": "users/delete",
        "invitations": "users/invitations",
        "pending-setup": "users/waiting",
        "places": "users/places",
        "registration": "users/places",
        "reset-links": "users/reset_links",
        "send-by-email": "users/share_link",
        "server-address": "users/share_link",
        "usernames-with-at": "users/accounts",
        "waiting": "users/waiting"
    },
    "users/command_line": {
        "create-and-list-users": "users/command_line/create",
        "grant-or-remove-administrator-rights": "users/command_line/admin_rights",
        "invite": "users/command_line/invite",
        "reassign-owner": "users/command_line/reassign_owner",
        "reset-a-password-or-lock-an-account": "users/command_line/reset_lock",
        "reset-link": "users/command_line/reset_link",
        "reset-onboarding": "users/command_line/reset_onboarding",
        "set-email": "users/command_line/set_email",
        "setup-link": "users/command_line/setup_link"
    }
};

    /**
     * `admin/<page>/` at the end of a path, with or without `index.html`: the page, or null. A page may sit in a folder
     * (`admin/users/command_line/` → `users/command_line`): the map says which ones lost anchors.
     */
    function adminPage(pathname) {
        var match = /\/admin\/([a-z0-9_]+(?:\/[a-z0-9_]+)*)\/(?:index\.html)?$/.exec(String(pathname));
        return match ? match[1] : null;
    }

    /**
     * Where an address with an anchor of a page that lost it goes: `../<new page>/#<anchor>`, relative to the old page's folder, so
     * the language prefix and the site's base stay as they were; one `../` per folder of the old page
     * (`users/command_line` → `../../users/command_line/invite/#invite`). Null when nothing moved, or the page still has the anchor.
     */
    function movedTarget(pathname, hash, map, hasAnchor) {
        var page = adminPage(pathname);
        if (page === null || typeof hash !== 'string' || hash.charAt(0) !== '#') return null;
        var anchor;
        try {
            anchor = decodeURIComponent(hash.slice(1));
        } catch (e) {
            return null;
        }
        var moved = Object.prototype.hasOwnProperty.call(map, page) ? map[page] : null;
        if (moved === null || !Object.prototype.hasOwnProperty.call(moved, anchor)) return null;
        if (typeof hasAnchor === 'function' && hasAnchor(anchor)) return null;
        return page.replace(/[^/]+/g, '..') + '/' + moved[anchor] + '/' + hash;
    }

    var api = {MOVED_ANCHORS: MOVED_ANCHORS, adminPage: adminPage, movedTarget: movedTarget};
    if (typeof module !== 'undefined' && module.exports) {
        module.exports = api;
        return;
    }
    if (!root.location || !root.document) return;
    var target = movedTarget(root.location.pathname, root.location.hash, MOVED_ANCHORS, function (anchor) {
        return root.document.getElementById(anchor) !== null;
    });
    if (target !== null) root.location.replace(target);
})(typeof window !== 'undefined' ? window : globalThis);
