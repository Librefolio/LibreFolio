/**
 * The seam of the «Security» tab over the generated client: `GET /api/v1/security/checks` (administrators only, lot
 * A8a). Every configuration check of the instance, evaluated when asked, in the platform's order, each with its
 * severity and the key and the parameters of its message; and the other things to look at (`notices`, lot CF-7d).
 */
import {zodiosApi} from '$lib/api';

export type SecurityCheckSeverity = 'ok' | 'info' | 'warning' | 'error';

export interface SecurityCheck {
    check_id: string;
    severity: SecurityCheckSeverity;
    i18n_key: string;
    detail: Record<string, string | number>;
}

/** One thing to look at beside the checks, shown as a dot or a number only: which one, where, how serious. */
export interface AdminNotice {
    notice_id: string;
    tab: 'admin' | 'backup';
    section?: 'sync' | 'memory' | null;
    severity: 'warning' | 'error';
}

export interface SecurityAnswer {
    checks: SecurityCheck[];
    notices: AdminNotice[];
}

/** The checks and the notices as the server evaluated them now; a refusal or a network error propagates. */
export async function fetchSecurityChecks(): Promise<SecurityAnswer> {
    const response = await zodiosApi.list_security_checks_api_v1_security_checks_get();
    return {checks: response.items as SecurityCheck[], notices: (response.notices ?? []) as AdminNotice[]};
}
