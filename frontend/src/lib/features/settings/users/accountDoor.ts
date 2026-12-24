/**
 * How an account of the Users tab gets in, and which link brings it back (release 1.5, OD-5). The server decides whether
 * there is a way in (`has_way_in`); this only picks the words. They are catalogue keys, given `{provider}` and `{username}`.
 */
import type {PasswordLogin} from '$lib/features/auth/oidcErrors';
import type {AdminAccount} from './types';

/** What the administrator's link is for: today's password reset, or a way back for an account that has no use for one. */
export type LinkPurpose = 'reset' | 'choose' | 'closed' | 'stranded';

export interface AccountDoor {
    /** «No way in»: neither a password it may use nor a link to the provider. */
    noWayIn: boolean;
    /** The note of the open row; none where the password is the one way in, as without a provider. */
    note?: {tone: 'plain' | 'warning'; reason: string; remedy?: string};
    link: LinkPurpose;
}

const DOOR = 'settings.usersTab.door';

function linkPurpose({has_password, password_allowed, provider_linked}: AdminAccount): LinkPurpose {
    if (!password_allowed) return 'closed';
    if (has_password) return 'reset';
    return provider_linked ? 'choose' : 'stranded';
}

function note(account: AdminAccount, mode: PasswordLogin): AccountDoor['note'] {
    if (!account.has_way_in) {
        if (account.password_allowed) return {tone: 'warning', reason: `${DOOR}.stranded.reason`, remedy: `${DOOR}.stranded.remedy`};
        return {tone: 'warning', reason: `${DOOR}.${mode === 'admins' ? 'closedAdmins' : 'closedOff'}.reason`, remedy: `${DOOR}.closedRemedy`};
    }
    if (!account.provider_linked) return undefined;
    const door = account.has_password && account.password_allowed ? 'both' : 'ssoOnly';
    return {tone: 'plain', reason: `${DOOR}.${door}.reason`, remedy: `${DOOR}.${door}.remedy`};
}

/** `mode`: who may use a password on this instance. */
export function accountDoor(account: AdminAccount, mode: PasswordLogin): AccountDoor {
    const link = linkPurpose(account);
    // Out for another reason, which the row already says: the setup never done, the email never verified, a deactivation
    if (!account.is_active) return {noWayIn: false, link};
    const words = note(account, mode);
    // Nobody here creates a link for a protected account, or deactivates it: the remedy would name two buttons that are off
    if (words && account.protected) words.remedy = account.has_way_in ? undefined : `${DOOR}.protectedRemedy`;
    return {noWayIn: !account.has_way_in, note: words, link};
}
