/**
 * ssoAccount — what Profile says about the ways into one's own account (release 1.5, OD-5).
 *
 * The contract:
 *   - without an answer of the server, Profile is the one without a provider;
 *   - every combination of link, password and rule has one password row, one owner of the email address and one row of
 *     the provider; an action that is off always says why;
 *   - whoever is about to stay out reads it in amber, once, provider or not;
 *   - a round that began here and failed never reads as a failed sign-in, and every code of `PROFILE_ERROR_CODES` (read
 *     from the backend's source) has its words;
 *   - every text is in the four catalogues and leaves no placeholder behind.
 *
 * Texts are compared by key; the catalogues are read only for their presence and their placeholders.
 */
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {IntlMessageFormat} from 'intl-messageformat';
import {describe, expect, it} from 'vitest';
import en from '$lib/i18n/en.json';
import itCatalogue from '$lib/i18n/it.json';
import fr from '$lib/i18n/fr.json';
import es from '$lib/i18n/es.json';
import {describeSignInError, type PasswordLogin} from '$lib/features/auth/oidcErrors';
import {describeProfileError, describeProfileRefusal, doneWords, linkedWords, profileAccess, readSsoLink, type SsoLink} from './ssoAccount';

const CATALOGUES = {en, it: itCatalogue, fr, es};
const MODES: PasswordLogin[] = ['on', 'admins', 'off'];

const BASE: SsoLink = {linked: false, linked_at: null, last_login_at: null, has_password: true, password_allowed: true, can_unlink: false, can_sync: false};
const LINKED: SsoLink = {...BASE, linked: true, linked_at: '2026-03-03T10:00:00Z', last_login_at: '2026-12-24T09:12:00Z', can_unlink: true};
/** Born from the provider: no password. */
const ONLY_SSO: SsoLink = {...LINKED, has_password: false, can_unlink: false, can_sync: true};
/** Born from a provider that is no longer there. */
const STRANDED: SsoLink = {...BASE, has_password: false};

const access = (link: SsoLink | null, {provider = true, admin = false} = {}) => profileAccess(link, {provider, admin});
const reasonOf = (row: unknown) => (row as {reason?: string}).reason;

function refused(status: number, detail: unknown): unknown {
    return {isAxiosError: true, response: {status, data: {detail}}};
}

/** The codes of `PROFILE_ERROR_CODES`, read from the backend's source. */
function backendCodes(): string[] {
    const source = readFileSync(resolve(process.cwd(), '../backend/app/api/v1/auth_oidc.py'), 'utf8');
    const block = /^PROFILE_ERROR_CODES = frozenset\(\s*\{([^}]*)\}/m.exec(source);
    return [...(block?.[1] ?? '').matchAll(/"([^"]+)"/g)].map((match) => match[1]);
}

describe('profileAccess', () => {
    it('without an answer it is the Profile without a provider', () => {
        expect(access(null)).toEqual({password: 'change', email: 'own', sso: null});
    });

    it('without a provider a password account sees nothing new', () => {
        expect(access(BASE, {provider: false})).toEqual({password: 'change', email: 'own', sso: null});
    });

    it('a password and no link: the link is offered', () => {
        expect(access(BASE)).toMatchObject({password: 'change', email: 'own', sso: {state: 'unlinked', action: 'link', enabled: true, words: {tone: 'plain'}}});
    });

    it('a password and a link: both open, and the link may go', () => {
        const {password, email, sso} = access(LINKED);
        expect({password, email}).toEqual({password: 'change', email: 'own'});
        expect(sso).toEqual({state: 'linked', action: 'unlink', enabled: true, off: undefined});
    });

    it('a password that opens nothing here, no link: amber, and the link is one tap away', () => {
        expect(access({...BASE, password_allowed: false})).toMatchObject({password: 'none', sso: {state: 'last-call', enabled: true, words: {tone: 'warning'}}});
    });

    it('a password that opens nothing here, linked: the link stays, and says why', () => {
        const {password, sso} = access({...LINKED, password_allowed: false, can_unlink: false});
        expect(password).toBe('none');
        expect(sso).toMatchObject({action: 'unlink', enabled: false, off: {reason: 'settings.sso.closedWay.reason'}});
    });

    it('no password: the row says how to have one, the address follows the provider, the link is the only way in', () => {
        const {password, email, sso} = access(ONLY_SSO);
        expect(password).toMatchObject({tone: 'plain', remedy: expect.any(String)});
        expect(email).toBe('provider');
        expect(sso).toMatchObject({enabled: false, off: {reason: 'settings.sso.onlyWay.reason'}});
    });

    it('no password: an administrator reads that nobody else may let them in', () => {
        expect(reasonOf(access(ONLY_SSO, {admin: true}).password)).not.toBe(reasonOf(access(ONLY_SSO).password));
    });

    it('no password where one opens nothing: nothing to ask for', () => {
        const {password, sso} = access({...ONLY_SSO, password_allowed: false});
        expect(password).toEqual({tone: 'plain', reason: 'settings.sso.noPasswordNeeded.reason'});
        expect(sso?.off?.reason).toBe('settings.sso.closedWay.reason');
    });

    it('the address follows the provider only when the server says so', () => {
        // The owner of a managed instance, whose address the host keeps: a change would ask for a password they do not have
        expect(access({...ONLY_SSO, can_sync: false}).email).toBe('host');
        expect(access({...LINKED, can_sync: false}).email).toBe('own');
    });

    it.each([true, false])('neither a password nor a link: amber once, nothing to press (password allowed: %s)', (password_allowed) => {
        const link = {...STRANDED, password_allowed};
        const withProvider = access(link);
        expect(withProvider).toMatchObject({password: 'none', email: 'locked', sso: {state: 'stranded', action: 'link', enabled: false, words: {tone: 'warning'}}});
        const without = access(link, {provider: false});
        expect(without).toMatchObject({password: {tone: 'warning'}, sso: null});
        expect(reasonOf(without.password)).toBe(withProvider.sso?.words?.reason);
    });

    it('an action that is off always says why', () => {
        for (const linked of [true, false])
            for (const has_password of [true, false])
                for (const password_allowed of [true, false]) {
                    const {sso} = access({...BASE, linked, has_password, password_allowed, can_unlink: linked && has_password && password_allowed});
                    if (!sso?.enabled) expect(sso?.off ?? sso?.words, JSON.stringify({linked, has_password, password_allowed})).toBeTruthy();
                }
    });
});

describe('readSsoLink', () => {
    it.each([undefined, null, 'x', {}, {linked: true}])('%j is no answer', (answer) => {
        expect(readSsoLink(answer)).toBeNull();
    });

    it('an absent date reads as none', () => {
        const {linked_at: _at, last_login_at: _last, ...bare} = BASE;
        expect(readSsoLink(bare)).toEqual(BASE);
    });
});

describe('doneWords', () => {
    it.each(['linked', 'email_updated', 'email_unchanged'])('%s has its words', (done) => {
        expect(doneWords(done)?.reason).toContain(done);
    });

    it.each([null, '', 'other', '<b>x</b>'])('%j says nothing', (done) => {
        expect(doneWords(done)).toBeNull();
    });
});

describe('linkedWords', () => {
    const now = new Date('2026-12-24T12:00:00Z');

    it('says today for today, the date for another day', () => {
        expect(linkedWords(LINKED, 'en-GB', now).values.last).toMatch(/^today, \d\d:\d\d$/);
        expect(linkedWords({...LINKED, last_login_at: '2026-12-20T09:12:00Z'}, 'en-GB', now).values.last).toMatch(/^20 Dec 2026, \d\d:\d\d$/);
        expect(linkedWords(LINKED, 'en-GB', now).values.date).toBe('3 Mar 2026');
    });

    it('has other words while nobody came in through the link', () => {
        expect(linkedWords({...LINKED, last_login_at: null}, 'en', now).reason).toBe('settings.sso.linked.reasonNever');
    });

    it('says that both ways open only when they do', () => {
        expect(linkedWords(LINKED, 'en', now).remedy).toBeDefined();
        expect(linkedWords(ONLY_SSO, 'en', now).remedy).toBeUndefined();
    });
});

describe('a round that began from Profile', () => {
    it('reads the backend’s list (premise)', () => {
        expect(backendCodes().length).toBeGreaterThanOrEqual(14);
    });

    it.each(backendCodes().filter((code) => code !== 'OIDC_FAILED'))('%s has words of its own', (code) => {
        for (const mode of MODES) expect(describeProfileError(code, mode)).not.toEqual(describeProfileError('OIDC_FAILED', mode));
    });

    it.each(['OIDC_EMAIL_MISSING', 'OIDC_EMAIL_TAKEN', 'OIDC_FLOW_EXPIRED', 'OIDC_UNAVAILABLE'])('%s does not read as a failed sign-in', (code) => {
        for (const mode of MODES) expect(describeProfileError(code, mode).reason).not.toBe(describeSignInError(code, mode).reason);
    });

    it.each(['NOT_A_CODE', 'constructor', '<b>x</b>'])('%j reads as the generic failure', (code) => {
        expect(describeProfileError(code, 'on')).toEqual(describeSignInError('OIDC_FAILED', 'on'));
    });

    it('only what failed is red', () => {
        const red = backendCodes().filter((code) => describeProfileError(code, 'on').tone === 'error');
        expect(red.sort()).toEqual(['OIDC_FAILED', 'OIDC_TOO_MANY_ATTEMPTS', 'OIDC_UNAVAILABLE']);
    });
});

describe('a round, or an unlinking, the server refused', () => {
    it.each(['OIDC_ALREADY_LINKED', 'OIDC_LAST_WAY_IN', 'OIDC_SYNC_UNAVAILABLE'])('%s: the page is out of date', (code) => {
        expect(describeProfileRefusal(refused(409, {error_code: code, message: 'x'}), 'on')).toEqual({notice: {tone: 'warning', reason: 'auth.oidc.stale.reason', remedy: 'auth.oidc.stale.remedy'}, code});
    });

    it('so it is when the provider was taken away', () => {
        expect(describeProfileRefusal(refused(404, 'Not Found'), 'on').notice.reason).toBe('auth.oidc.stale.reason');
    });

    it('a wrong address names the one to open', () => {
        expect(describeProfileRefusal(refused(409, {error_code: 'OIDC_WRONG_ADDRESS', message: 'x', address: 'https://folio.example'}), 'on')).toMatchObject({address: 'https://folio.example', notice: {reason: 'auth.oidc.error.wrongAddress.reason'}});
    });

    it('a blocked instance says so, an ended session does not', () => {
        const blocked = describeSignInError('instance_blocked', 'on');
        expect(describeProfileRefusal(refused(423, {code: 'instance_blocked'}), 'on').notice).toEqual(blocked);
        expect(describeProfileRefusal(refused(401, 'Not authenticated'), 'on').notice).not.toEqual(blocked);
    });

    it('a provider that does not answer changed nothing here', () => {
        expect(describeProfileRefusal(refused(503, {error_code: 'OIDC_UNAVAILABLE', message: 'x'}), 'off').notice.reason).toBe('settings.sso.error.unavailable.reason');
    });
});

describe('the texts', () => {
    const links: SsoLink[] = [];
    for (const linked of [true, false]) for (const has_password of [true, false]) for (const password_allowed of [true, false]) links.push({...LINKED, linked, has_password, password_allowed, can_unlink: linked && has_password && password_allowed});
    const pairs = links.flatMap((link) => [true, false].flatMap((provider) => [true, false].map((admin) => profileAccess(link, {provider, admin})))).flatMap(({password, sso}) => [typeof password === 'string' ? undefined : password, sso?.words, sso?.off]);
    const said = [...pairs, linkedWords(LINKED, 'en'), linkedWords({...LINKED, last_login_at: null}, 'en'), ...backendCodes().map((code) => describeProfileError(code, 'on'))];
    const outcomes = ['ask', 'followed', 'emailLocked', 'done.linked', 'done.email_updated', 'done.email_unchanged'].map((name) => ({reason: `settings.sso.${name}.reason`, remedy: `settings.sso.${name}.remedy`}));
    const labels = ['title', 'unlink', 'sync', 'unlinkTitle', 'unlinkBody'].map((name) => ({reason: `settings.sso.${name}`, remedy: undefined}));
    const keys = [...new Set([...said, ...outcomes, ...labels].flatMap((pair) => [pair?.reason, pair?.remedy]).filter((key) => key !== undefined))];

    it.each(Object.entries(CATALOGUES))('are sentences in %s, with no placeholder left', (language, catalogue) => {
        for (const key of keys) {
            const message = key.split('.').reduce<unknown>((node, part) => (node as Record<string, unknown> | undefined)?.[part], catalogue);
            expect(typeof message === 'string' && message.trim().length > 0, `${language}: ${key}`).toBe(true);
            expect(String(new IntlMessageFormat(message as string, language).format({provider: 'Authentik', date: '3 Mar 2026', last: 'today, 09:12', email: 'a@b.example'})), `${language}: ${key}`).not.toMatch(/[{}]/);
        }
    });
});
