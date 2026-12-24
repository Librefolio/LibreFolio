/**
 * oidcErrors — what the sign-in pages say when a round through the provider ends without a sign-in (release 1.5, OD-4).
 *
 * The API sends the browser back to `/?auth_error=<code>[&auth_from=…]`, or to `/?auth_done=linked`. The contract:
 *   - every code the backend may send (`AUTH_ERROR_CODES` of `api/v1/auth_oidc.py`, read from the file itself) has its
 *     own notice; any other value reads as `OIDC_FAILED`, and the raw value is never shown;
 *   - a notice says the reason, then the remedy; three keep the one sentence the app already had;
 *   - four codes change with who may use a password here;
 *   - every text is in the four catalogues and leaves no placeholder behind;
 *   - the outcome is read once and taken out of the address, which keeps every other parameter (`redirect`).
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
import {describeRoundRefusal, describeSignInError, SESSION_ENDED_NOTICE, takeAuthOutcome, WRONG_PASSWORD_NOTICE, type OidcNotice, type PasswordLogin} from './oidcErrors';

const CATALOGUES = {en, it: itCatalogue, fr, es};
const MODES: PasswordLogin[] = ['on', 'admins', 'off'];
/** The notices whose approved text is the single sentence the app already had. */
const ONE_SENTENCE = ['ACCOUNT_DISABLED', 'OIDC_TOO_MANY_ATTEMPTS', 'USER_LIMIT_REACHED'];

/** The codes of `AUTH_ERROR_CODES`, read from the backend's source. */
function backendCodes(): string[] {
    const source = readFileSync(resolve(process.cwd(), '../backend/app/api/v1/auth_oidc.py'), 'utf8');
    const block = /^AUTH_ERROR_CODES = frozenset\(\s*\{([^}]*)\}/m.exec(source);
    return [...(block?.[1] ?? '').matchAll(/"([^"]+)"/g)].map((match) => match[1]);
}

function lookup(catalogue: unknown, key: string): unknown {
    return key.split('.').reduce<unknown>((node, part) => (node as Record<string, unknown> | undefined)?.[part], catalogue);
}

function textsOf(notice: OidcNotice): string[] {
    return notice.remedy ? [notice.reason, notice.remedy] : [notice.reason];
}

/** An error as the generated client rejects with it. */
function refused(status: number, detail: unknown): unknown {
    return {isAxiosError: true, response: {status, data: {detail}}};
}

describe('describeSignInError', () => {
    it('reads the backend’s list (premise)', () => {
        expect(backendCodes().length).toBeGreaterThanOrEqual(19);
    });

    it.each(backendCodes())('%s has a notice of its own, with its remedy', (code) => {
        for (const mode of MODES) {
            const notice = describeSignInError(code, mode);
            if (code !== 'OIDC_FAILED') expect(notice, mode).not.toEqual(describeSignInError('OIDC_FAILED', mode));
            expect(Boolean(notice.remedy), `${code}, ${mode}: reason and remedy`).toBe(!ONE_SENTENCE.includes(code));
        }
    });

    it.each(['NOT_A_CODE', '', 'constructor', '__proto__', 'OIDC_WRONG_ADDRESS', '<b>x</b>'])('%j reads as the generic failure', (code) => {
        expect(describeSignInError(code, 'on')).toEqual(describeSignInError('OIDC_FAILED', 'on'));
    });

    it.each(['OIDC_NO_ACCOUNT', 'OIDC_REGISTRATION_CLOSED', 'OIDC_EMAIL_TAKEN'])('%s names the password only where everyone may use one', (code) => {
        expect(describeSignInError(code, 'on').remedy).not.toBe(describeSignInError(code, 'admins').remedy);
        expect(describeSignInError(code, 'off')).toEqual(describeSignInError(code, 'admins'));
    });

    it('OIDC_UNAVAILABLE has a remedy for each mode', () => {
        expect(new Set(MODES.map((mode) => describeSignInError('OIDC_UNAVAILABLE', mode).remedy)).size).toBe(3);
    });

    it('red is for what failed, amber for what can be put right, blue for a note', () => {
        const tone = (code: string) => describeSignInError(code, 'on').tone;
        expect(['OIDC_FAILED', 'OIDC_UNAVAILABLE', 'ACCOUNT_DISABLED', 'OIDC_TOO_MANY_ATTEMPTS'].map(tone)).toEqual(['error', 'error', 'error', 'error']);
        expect(['OIDC_NO_ACCOUNT', 'USER_LIMIT_REACHED', 'OIDC_DENIED', 'instance_blocked'].map(tone)).toEqual(['warning', 'warning', 'warning', 'warning']);
        expect(tone('EMAIL_NOT_VERIFIED')).toBe('info');
    });
});

describe('describeRoundRefusal — a round that could not start from the page of a link', () => {
    it('OIDC_WRONG_ADDRESS carries the address to open', () => {
        const refusal = describeRoundRefusal(refused(409, {error_code: 'OIDC_WRONG_ADDRESS', message: 'x', address: 'https://folio.example'}), 'on');
        expect(refusal.notice.tone).toBe('warning');
        expect(refusal.address).toBe('https://folio.example');
        expect(refusal.spent).toBe(false);
    });

    it.each(['INVITE_INVALID', 'TOKEN_INVALID'])('%s means the link is spent: the page says so', (code) => {
        expect(describeRoundRefusal(refused(400, {error_code: code, message: 'x'}), 'on').spent).toBe(true);
    });

    it('a link that no longer offers the provider: the page is out of date, not the link', () => {
        const refusal = describeRoundRefusal(refused(403, {error_code: 'OIDC_LINK_NOT_OFFERED', message: 'x'}), 'on');
        expect(refusal).toEqual({notice: {tone: 'warning', reason: 'auth.oidc.stale.reason', remedy: 'auth.oidc.stale.remedy'}, spent: false});
    });

    it('a provider that does not answer reads as on the login page', () => {
        expect(describeRoundRefusal(refused(503, {error_code: 'OIDC_UNAVAILABLE', message: 'x'}), 'admins').notice).toEqual(describeSignInError('OIDC_UNAVAILABLE', 'admins'));
    });

    it.each([
        ['a 401 (a blocked instance answers an anonymous caller so)', refused(401, 'Not authenticated')],
        ['a 423 instance_blocked', refused(423, {code: 'instance_blocked'})],
    ])('%s says the instance is blocked', (_name, error) => {
        expect(describeRoundRefusal(error, 'on').notice).toEqual(describeSignInError('instance_blocked', 'on'));
    });

    it.each([
        ['an unknown code', refused(403, {error_code: 'NEVER_HEARD_OF', message: 'x'})],
        ['a wrong address without the address', refused(409, {error_code: 'OIDC_WRONG_ADDRESS', message: 'x'})],
        ['no provider any more', refused(404, 'Not Found')],
        ['no answer', new Error('network')],
    ])('%s reads as the generic failure', (_name, error) => {
        expect(describeRoundRefusal(error, 'on')).toEqual({notice: describeSignInError('OIDC_FAILED', 'on'), spent: false});
    });
});

describe('the texts', () => {
    const notices: OidcNotice[] = [
        ...backendCodes().flatMap((code) => MODES.map((mode) => describeSignInError(code, mode, true))),
        describeRoundRefusal(refused(409, {error_code: 'OIDC_WRONG_ADDRESS', message: 'x', address: 'https://folio.example'}), 'on').notice,
        describeRoundRefusal(refused(403, {error_code: 'OIDC_LINK_NOT_OFFERED', message: 'x'}), 'on').notice,
        SESSION_ENDED_NOTICE,
        WRONG_PASSWORD_NOTICE,
    ];
    const keys = [...new Set(notices.flatMap(textsOf))];

    it.each(Object.entries(CATALOGUES))('are sentences in %s, with no placeholder left', (language, catalogue) => {
        for (const key of keys) {
            const message = lookup(catalogue, key);
            expect(typeof message === 'string' && message.trim().length > 0, `${language}: ${key}`).toBe(true);
            const shown = String(new IntlMessageFormat(message as string, language).format({provider: 'Authentik', address: 'https://folio.example'}));
            expect(shown, `${language}: ${key}`).not.toMatch(/[{}]/);
        }
    });
});

describe('a round that began from a link', () => {
    // Their own remedy already says which link to use, or the link is spent
    const RETRIES = ['OIDC_DENIED', 'OIDC_EMAIL_MISSING', 'OIDC_FAILED', 'OIDC_GROUP_REQUIRED', 'OIDC_IDENTITY_IN_USE', 'OIDC_TOO_MANY_ATTEMPTS', 'OIDC_UNAVAILABLE', 'instance_blocked'];
    const OTHERS = ['ACCOUNT_DISABLED', 'EMAIL_NOT_VERIFIED', 'EMAIL_RATE_LIMITED', 'EMAIL_VERIFICATION_UNAVAILABLE', 'INVITE_INVALID', 'OIDC_EMAIL_TAKEN', 'OIDC_FLOW_EXPIRED', 'OIDC_NO_ACCOUNT', 'OIDC_REGISTRATION_CLOSED', 'TOKEN_INVALID', 'USER_LIMIT_REACHED'];

    it.each(RETRIES)('%s: says to open it again', (code) => {
        expect(describeSignInError(code, 'on', true)).toEqual({...describeSignInError(code, 'on'), again: 'auth.oidc.fromLink'});
        expect(describeSignInError(code, 'on').again).toBeUndefined();
    });

    it.each(OTHERS)('%s: does not', (code) => {
        expect(describeSignInError(code, 'on', true)).toEqual(describeSignInError(code, 'on'));
    });

    it('a code nobody knows reads as the generic failure, link included', () => {
        expect(describeSignInError('constructor', 'on', true)).toEqual(describeSignInError('OIDC_FAILED', 'on', true));
    });
});

describe('takeAuthOutcome', () => {
    function take(path: string) {
        const replaced: string[] = [];
        const outcome = takeAuthOutcome(new URL(path, 'https://librefolio.example'), (next) => replaced.push(next));
        return {outcome, replaced};
    }

    it('reads the code once, and keeps the page to land on', () => {
        expect(take('/?auth_error=OIDC_DENIED&auth_from=invite&redirect=%2Fassets%3Ftab%3D1')).toEqual({outcome: {error: 'OIDC_DENIED', linked: false, done: null, fromLink: true}, replaced: ['/?redirect=%2Fassets%3Ftab%3D1']});
    });

    it('leaves the bare path when nothing else was there', () => {
        expect(take('/?auth_error=OIDC_DENIED').replaced).toEqual(['/']);
    });

    it('knows a link from any other good end, whose value it hands on', () => {
        expect(take('/?auth_done=linked')).toEqual({outcome: {error: null, linked: true, done: 'linked', fromLink: false}, replaced: ['/']});
        expect(take('/?auth_done=email_updated')).toEqual({outcome: {error: null, linked: false, done: 'email_updated', fromLink: false}, replaced: ['/']});
    });

    it('an error wins over a good end', () => {
        expect(take('/?auth_error=OIDC_DENIED&auth_done=linked').outcome).toEqual({error: 'OIDC_DENIED', linked: false, done: null, fromLink: false});
    });

    it('knows the two links a round can begin from, and nothing else', () => {
        expect(take('/?auth_error=OIDC_DENIED&auth_from=reset_link').outcome.fromLink).toBe(true);
        for (const from of ['', '&auth_from=', '&auth_from=login']) expect(take(`/?auth_error=OIDC_DENIED${from}`).outcome.fromLink, from).toBe(false);
    });

    it('touches nothing on an address without an outcome', () => {
        expect(take('/?redirect=%2Fassets')).toEqual({outcome: {error: null, linked: false, done: null, fromLink: false}, replaced: []});
    });
});
