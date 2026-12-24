/**
 * What the sign-in pages say about a round through the sign-in provider (release 1.5): why it ended, then what to do.
 *
 * The API sends the browser back to `/?auth_error=<code>` (`AUTH_ERROR_CODES` in `api/v1/auth_oidc.py`) or
 * `/?auth_done=linked`; a round that begins from the page of a link answers its refusal as JSON instead. The value of
 * the address is a key looked up here, never a text to show. A notice holds catalogue keys: the texts take
 * `{provider}`, the name the instance gives its provider, and one takes `{address}`.
 */

import {isAxiosError} from 'axios';
import {isInstanceBlockedError} from '$lib/features/instance/instanceBlock.svelte';

/** Who may sign in with a LibreFolio password (`accounts.password_login` of `GET /system/instance`). */
export type PasswordLogin = 'on' | 'admins' | 'off';

export interface OidcNotice {
    tone: 'info' | 'warning' | 'error';
    /** The catalogue key of why. */
    reason: string;
    /** The catalogue key of what to do; absent when `reason` says both. */
    remedy?: string;
    /** The catalogue key of one more line: the round began from a link, which this page's own button would not use. */
    again?: string;
}

type NoticeByMode = (mode: PasswordLogin) => OidcNotice;

const FAILED: OidcNotice = {tone: 'error', reason: 'auth.oidc.error.failed.reason', remedy: 'auth.oidc.error.failed.remedy'};
const BLOCKED: OidcNotice = {tone: 'warning', reason: 'auth.oidc.error.blocked.reason', remedy: 'auth.oidc.error.blocked.remedy'};

/** A `Map`: a value such as `constructor`, typed in the address, finds nothing. */
const NOTICES = new Map<string, OidcNotice | NoticeByMode>([
    ['ACCOUNT_DISABLED', {tone: 'error', reason: 'auth.accountDisabled'}],
    ['EMAIL_NOT_VERIFIED', {tone: 'info', reason: 'auth.oidc.error.emailNotVerified.reason', remedy: 'auth.oidc.error.emailNotVerified.remedy'}],
    ['EMAIL_RATE_LIMITED', {tone: 'warning', reason: 'auth.oidc.error.emailHeld.reason', remedy: 'auth.oidc.error.emailHeld.remedy'}],
    ['EMAIL_VERIFICATION_UNAVAILABLE', {tone: 'warning', reason: 'auth.oidc.error.emailOff.reason', remedy: 'auth.oidc.error.emailOff.remedy'}],
    ['INVITE_INVALID', {tone: 'warning', reason: 'auth.oidc.error.inviteGone.reason', remedy: 'auth.oidc.error.inviteGone.remedy'}],
    ['OIDC_DENIED', {tone: 'warning', reason: 'auth.oidc.error.denied.reason', remedy: 'auth.oidc.error.denied.remedy'}],
    ['OIDC_EMAIL_MISSING', {tone: 'warning', reason: 'auth.oidc.error.emailMissing.reason', remedy: 'auth.oidc.error.emailMissing.remedy'}],
    ['OIDC_EMAIL_TAKEN', (mode) => ({tone: 'warning', reason: 'auth.oidc.error.emailTaken.reason', remedy: mode === 'on' ? 'auth.oidc.error.emailTaken.remedyPassword' : 'auth.oidc.error.emailTaken.remedy'})],
    ['OIDC_FAILED', FAILED],
    ['OIDC_FLOW_EXPIRED', {tone: 'warning', reason: 'auth.oidc.error.expired.reason', remedy: 'auth.oidc.error.expired.remedy'}],
    ['OIDC_GROUP_REQUIRED', {tone: 'warning', reason: 'auth.oidc.error.group.reason', remedy: 'auth.oidc.error.group.remedy'}],
    ['OIDC_IDENTITY_IN_USE', {tone: 'warning', reason: 'auth.oidc.error.identityInUse.reason', remedy: 'auth.oidc.error.identityInUse.remedy'}],
    ['OIDC_NO_ACCOUNT', (mode) => ({tone: 'warning', reason: 'auth.oidc.error.noAccount.reason', remedy: mode === 'on' ? 'auth.oidc.error.noAccount.remedyPassword' : 'auth.oidc.error.noAccount.remedy'})],
    ['OIDC_REGISTRATION_CLOSED', (mode) => ({tone: 'warning', reason: 'auth.oidc.error.closed.reason', remedy: mode === 'on' ? 'auth.oidc.error.closed.remedyPassword' : 'auth.oidc.error.closed.remedy'})],
    ['OIDC_TOO_MANY_ATTEMPTS', {tone: 'error', reason: 'auth.tooManyAttempts'}],
    ['OIDC_UNAVAILABLE', unavailable],
    ['TOKEN_INVALID', {tone: 'warning', reason: 'auth.oidc.error.linkGone.reason', remedy: 'auth.oidc.error.linkGone.remedy'}],
    ['USER_LIMIT_REACHED', {tone: 'warning', reason: 'auth.userLimitReached'}],
    ['instance_blocked', BLOCKED],
]);

function unavailable(mode: PasswordLogin): OidcNotice {
    if (mode === 'off') return {tone: 'error', reason: 'auth.oidc.error.down.reasonOff', remedy: 'auth.oidc.error.down.remedyOff'};
    return {tone: 'error', reason: 'auth.oidc.error.down.reason', remedy: mode === 'admins' ? 'auth.oidc.error.down.remedyAdmins' : 'auth.oidc.error.down.remedyPassword'};
}

/** The session the provider opened is over: said on the login page to whoever had one. */
export const SESSION_ENDED_NOTICE: OidcNotice = {tone: 'info', reason: 'auth.oidc.ended.reason', remedy: 'auth.oidc.ended.remedy'};
/** A refused password where only administrators may use one: the same words for everyone. */
export const WRONG_PASSWORD_NOTICE: OidcNotice = {tone: 'error', reason: 'auth.oidc.wrongPassword.reason', remedy: 'auth.oidc.wrongPassword.remedy'};
/** The page was open while the rule on passwords changed (`PASSWORD_LOGIN_CLOSED`). */
export const PASSWORD_CLOSED_NOTICE: OidcNotice = {tone: 'warning', reason: 'auth.oidc.passwordClosed.reason', remedy: 'auth.oidc.passwordClosed.remedy'};
/** Something changed elsewhere while the page was open. */
export const PAGE_OUT_OF_DATE: OidcNotice = {tone: 'warning', reason: 'auth.oidc.stale.reason', remedy: 'auth.oidc.stale.remedy'};
const WRONG_ADDRESS: OidcNotice = {tone: 'warning', reason: 'auth.oidc.error.wrongAddress.reason', remedy: 'auth.oidc.error.wrongAddress.remedy'};

/** The ends after which the link a round began from is still good; the others say themselves which link to use. */
const LINK_STILL_GOOD = new Set(['OIDC_DENIED', 'OIDC_EMAIL_MISSING', 'OIDC_FAILED', 'OIDC_GROUP_REQUIRED', 'OIDC_IDENTITY_IN_USE', 'OIDC_TOO_MANY_ATTEMPTS', 'OIDC_UNAVAILABLE', 'instance_blocked']);

/** The notice of `code` on the login page; an unknown code reads as the generic failure. `fromLink`: the round began from
 * an invitation or an administrator's link. */
export function describeSignInError(code: string, mode: PasswordLogin, fromLink = false): OidcNotice {
    const known = NOTICES.get(code);
    const notice = typeof known === 'function' ? known(mode) : (known ?? FAILED);
    return fromLink && (!known || LINK_STILL_GOOD.has(code)) ? {...notice, again: 'auth.oidc.fromLink'} : notice;
}

/** Why the login page is open after the sign-in provider: a round that failed or linked the account, a session it had opened. */
export type SignInOutcome = {kind: 'error'; code: string; fromLink: boolean} | {kind: 'linked'} | {kind: 'ended'};

/** Why a round could not start from the page of a link. */
export interface RoundRefusal {
    notice: OidcNotice;
    /** The address to open instead, for `{address}`. */
    address?: string;
    /** The link itself is worth nothing any more: the page says so in place of its form. */
    spent: boolean;
}

/** The error code of an answer `{detail: {error_code}}`, or `null`. */
export function errorCodeOf(error: unknown): string | null {
    const code: unknown = isAxiosError(error) ? error.response?.data?.detail?.error_code : undefined;
    return typeof code === 'string' ? code : null;
}

export function describeRoundRefusal(error: unknown, mode: PasswordLogin): RoundRefusal {
    const status = isAxiosError(error) ? error.response?.status : undefined;
    // On a blocked instance an anonymous caller gets the 401 of every closed route, a signed-in one a 423
    if (status === 401 || (isAxiosError(error) && isInstanceBlockedError(status, error.response?.data))) return {notice: BLOCKED, spent: false};
    const code = errorCodeOf(error);
    if (code === 'OIDC_WRONG_ADDRESS') {
        const address: unknown = isAxiosError(error) ? error.response?.data?.detail?.address : undefined;
        return typeof address === 'string' && address ? {notice: WRONG_ADDRESS, address, spent: false} : {notice: FAILED, spent: false};
    }
    if (code === 'OIDC_LINK_NOT_OFFERED') return {notice: PAGE_OUT_OF_DATE, spent: false};
    return {notice: describeSignInError(code ?? '', mode), spent: code === 'INVITE_INVALID' || code === 'TOKEN_INVALID'};
}

/** How the round that brought the browser back ended: at most one of the two. */
export interface AuthOutcome {
    error: string | null;
    /** An administrator's link was used to link the account: it signs in with the provider from now on. */
    linked: boolean;
    /** What `auth_done` says of a round that went well, as it is in the address: a key to look up, never a text to show. */
    done: string | null;
    /** The round began from an invitation or an administrator's link, not from this page. */
    fromLink: boolean;
}

/**
 * The outcome in the query of `url`, taken out of the address so that a reload or a bookmark does not repeat it:
 * `replace` gets the address without it, every other parameter kept, and is not called when there is none.
 */
export function takeAuthOutcome(url: URL, replace: (path: string) => void): AuthOutcome {
    const query = new URLSearchParams(url.search);
    const error = query.get('auth_error');
    const done = query.get('auth_done');
    if (error === null && done === null) return {error: null, linked: false, done: null, fromLink: false};
    const fromLink = ['invite', 'reset_link'].includes(query.get('auth_from') ?? '');
    for (const name of ['auth_error', 'auth_done', 'auth_from']) query.delete(name);
    const rest = query.toString();
    replace(rest ? `${url.pathname}?${rest}` : url.pathname);
    return {error, linked: error === null && done === 'linked', done: error === null ? done : null, fromLink};
}
