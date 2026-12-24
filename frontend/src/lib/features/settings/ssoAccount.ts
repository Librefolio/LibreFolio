/**
 * What Profile says about the ways into one's own account (release 1.5): its password, its link to the sign-in provider,
 * the email address that follows the provider, and how a round that began here ended.
 *
 * The server decides what may be done (`GET /auth/oidc/link`: `can_unlink`, `can_sync`); this module only picks the
 * words, as catalogue keys that take `{provider}`. Until the server answers, Profile stays the one without a provider.
 */

import {isAxiosError} from 'axios';
import {isInstanceBlockedError} from '$lib/features/instance/instanceBlock.svelte';
import {safeScalar} from '$lib/types/common';
import {describeRoundRefusal, describeSignInError, errorCodeOf, PAGE_OUT_OF_DATE, PASSWORD_CLOSED_NOTICE, type OidcNotice, type PasswordLogin} from '$lib/features/auth/oidcErrors';

/** `GET /auth/oidc/link`. */
export interface SsoLink {
    linked: boolean;
    linked_at: string | null;
    last_login_at: string | null;
    has_password: boolean;
    /** Whether this account may use a password here (the password_login setting). */
    password_allowed: boolean;
    can_unlink: boolean;
    can_sync: boolean;
}

/** The answer of `GET /auth/oidc/link`, or `null` when there is none to read. The client types an optional text as text or list. */
export function readSsoLink(answer: unknown): SsoLink | null {
    if (!answer || typeof answer !== 'object' || typeof (answer as SsoLink).has_password !== 'boolean') return null;
    const link = answer as SsoLink;
    return {...link, linked_at: safeScalar(link.linked_at), last_login_at: safeScalar(link.last_login_at)};
}

/** Why, then what to do: catalogue keys. */
export interface Words {
    reason: string;
    remedy?: string;
}

export interface ProfileAccess {
    /** «Change password», the words in its place, or no row: a password that opens nothing here is not changed. */
    password: 'change' | 'none' | (Words & {tone: 'plain' | 'warning'});
    /** Who sets the email address: the person, the provider («Synchronise»), the instance's host, or nobody, as a change asks for a password. */
    email: 'own' | 'provider' | 'host' | 'locked';
    /** The row «SSO account»; `null` when the instance has no provider. */
    sso: SsoRow | null;
}

export interface SsoRow {
    state: 'linked' | 'unlinked' | 'last-call' | 'stranded';
    action: 'link' | 'unlink';
    /** Beside the action: amber when the person is about to stay out. Absent for a linked account: `linkedWords` says since when. */
    words?: Words & {tone: 'plain' | 'warning'};
    /** Why the action is off, when `words` does not say it already. */
    off?: Words;
    enabled: boolean;
}

const words = (name: string, remedy = true): Words => ({reason: `settings.sso.${name}.reason`, ...(remedy ? {remedy: `settings.sso.${name}.remedy`} : {})});

/** No password and no link: in through the session it has, and not again. */
const STRANDED: Words & {tone: 'warning'} = {tone: 'warning', ...words('stranded')};

export function profileAccess(link: SsoLink | null, {provider, admin}: {provider: boolean; admin: boolean}): ProfileAccess {
    if (link === null) return {password: 'change', email: 'own', sso: null};
    const stranded = !link.linked && !link.has_password;
    return {password: passwordRow(link, stranded, provider, admin), email: emailRow(link, stranded), sso: provider ? ssoRow(link, stranded) : null};
}

function emailRow(link: SsoLink, stranded: boolean): ProfileAccess['email'] {
    if (link.can_sync) return 'provider';
    if (stranded) return 'locked';
    // Linked, no password, and yet it does not follow the provider: the owner of a managed instance (`follows_provider`)
    return link.has_password ? 'own' : 'host';
}

function passwordRow(link: SsoLink, stranded: boolean, provider: boolean, admin: boolean): ProfileAccess['password'] {
    if (link.has_password) return link.password_allowed ? 'change' : 'none';
    // The row of the provider says it, beside the button it turns off
    if (stranded) return provider ? 'none' : STRANDED;
    if (!link.password_allowed) return {tone: 'plain', ...words('noPasswordNeeded', false)};
    return {tone: 'plain', ...words(admin ? 'noPasswordAdmin' : 'noPassword')};
}

function ssoRow(link: SsoLink, stranded: boolean): SsoRow {
    if (link.linked) return {state: 'linked', action: 'unlink', enabled: link.can_unlink, off: link.can_unlink ? undefined : words(link.password_allowed ? 'onlyWay' : 'closedWay')};
    if (stranded) return {state: 'stranded', action: 'link', enabled: false, words: STRANDED};
    if (!link.password_allowed) return {state: 'last-call', action: 'link', enabled: true, words: {tone: 'warning', ...words('lastCall')}};
    return {state: 'unlinked', action: 'link', enabled: true, words: {tone: 'plain', ...words('unlinked')}};
}

/** Since when a linked account is linked, and its last sign-in through the provider when there was one. */
export function linkedWords(link: SsoLink, locale: string, now = new Date()): {reason: string; values: {date: string; last: string}; remedy?: string} {
    const reason = link.last_login_at ? 'settings.sso.linked.reason' : 'settings.sso.linked.reasonNever';
    const date = link.linked_at ? new Date(link.linked_at).toLocaleDateString(locale, {year: 'numeric', month: 'short', day: 'numeric'}) : '—';
    return {reason, values: {date, last: link.last_login_at ? momentText(link.last_login_at, locale, now) : ''}, remedy: link.can_unlink ? 'settings.sso.linked.remedy' : undefined};
}

/** A moment inside a sentence: «today, 09:12», or its date. */
function momentText(value: string, locale: string, now: Date): string {
    const moment = new Date(value);
    const time = moment.toLocaleTimeString(locale, {hour: '2-digit', minute: '2-digit'});
    const day = moment.toDateString() === now.toDateString() ? new Intl.RelativeTimeFormat(locale, {numeric: 'auto'}).format(0, 'day') : moment.toLocaleDateString(locale, {year: 'numeric', month: 'short', day: 'numeric'});
    return `${day}, ${time}`;
}

/** `auth_done` of a round that began here: what the toast says, `{email}` being the account's address now. */
const DONE = new Set(['linked', 'email_updated', 'email_unchanged']);

export function doneWords(done: string | null): Required<Words> | null {
    return done !== null && DONE.has(done) ? {reason: `settings.sso.done.${done}.reason`, remedy: `settings.sso.done.${done}.remedy`} : null;
}

const warning = (name: string): OidcNotice => ({tone: 'warning', reason: `settings.sso.error.${name}.reason`, remedy: `settings.sso.error.${name}.remedy`});

/** The ends whose words on the login page would be false here: nobody was signing in. A `Map`, as the value comes from the address. */
const PROFILE_NOTICES = new Map<string, OidcNotice>([
    ['OIDC_EMAIL_MISSING', warning('emailMissing')],
    ['OIDC_EMAIL_TAKEN', warning('emailTaken')],
    ['OIDC_EMAIL_UNVERIFIED', warning('emailUnverified')],
    ['OIDC_FLOW_EXPIRED', warning('expired')],
    ['OIDC_OTHER_IDENTITY', warning('otherIdentity')],
    ['OIDC_SESSION_CHANGED', warning('sessionChanged')],
    ['OIDC_UNAVAILABLE', {...warning('unavailable'), tone: 'error'}],
    ['PASSWORD_LOGIN_CLOSED', PASSWORD_CLOSED_NOTICE],
]);

/** The notice of a round that came back to Profile with `code`; the other codes read as on the login page. */
export function describeProfileError(code: string, mode: PasswordLogin): OidcNotice {
    return PROFILE_NOTICES.get(code) ?? describeSignInError(code, mode);
}

/** What changed elsewhere while Profile was open: the button would not be there after a reload. */
const OUT_OF_DATE = new Set(['OIDC_ALREADY_LINKED', 'OIDC_LAST_WAY_IN', 'OIDC_SYNC_UNAVAILABLE']);

/** Why Profile could not start a round, or unlink. `address`: the one to open instead, for `{address}`. */
export function describeProfileRefusal(error: unknown, mode: PasswordLogin): {notice: OidcNotice; address?: string; code: string} {
    const status = isAxiosError(error) ? error.response?.status : undefined;
    const code = errorCodeOf(error) ?? '';
    // 404: the provider was taken away meanwhile
    if (OUT_OF_DATE.has(code) || status === 404) return {notice: PAGE_OUT_OF_DATE, code};
    if (code === 'OIDC_WRONG_ADDRESS' || (isAxiosError(error) && isInstanceBlockedError(status, error.response?.data))) {
        const {notice, address} = describeRoundRefusal(error, mode);
        return {notice, address, code};
    }
    return {notice: describeProfileError(code, mode), code};
}
