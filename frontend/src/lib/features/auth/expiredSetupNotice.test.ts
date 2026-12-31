/**
 * The line under a dead setup link: which message and which support link `/setup` shows.
 *
 * A managed instance never names a command of the server: nobody there has a terminal. Its line says what to do next:
 *   - `consumed`: the account is active, so the way in is the sign-in, and «Forgotten password» for who lost it
 *     (`auth.setup.usedManagedHint`); no support link, there is nothing to ask;
 *   - `expired`: the hosting provider sends the next link by itself, and support is for whoever got none
 *     (`auth.setup.expiredManagedHint`, the developer's wording: generic on purpose);
 *   - `revoked`, `unknown`, `missing`: whoever has no link that works asks support for a new one
 *     (`auth.setup.newLinkManagedHint`). A withdrawn link may have been replaced by a newer one, so it is not «used».
 * A self-hosted instance keeps the line with the command (`auth.setup.newLinkHint`), for every dead link. Until the
 * server has said which instance this is there is no line; if it could not say, the same generic line, true for both.
 *
 * The support link is the instance's `support_url`, checked again as the asset search does (`supportChannel`): a mailto
 * with one address, or an http(s) page; anything else — and a missing value — draws no link, and never a GitHub page
 * (this is not a report of a bug in LibreFolio).
 */
import {readFileSync} from 'node:fs';
import {describe, expect, it} from 'vitest';
import {setupLinkNotice} from './expiredSetupNotice';

const GENERIC = 'auth.setup.newLinkHint';
const MANAGED = {
    consumed: 'auth.setup.usedManagedHint',
    expired: 'auth.setup.expiredManagedHint',
    revoked: 'auth.setup.newLinkManagedHint',
    unknown: 'auth.setup.newLinkManagedHint',
    missing: 'auth.setup.newLinkManagedHint',
};
const DEAD = Object.keys(MANAGED) as (keyof typeof MANAGED)[];
const ASK_SUPPORT = DEAD.filter((status) => status !== 'consumed');
const SUPPORT = 'mailto:help@example.com';

describe('setupLinkNotice — a self-hosted instance', () => {
    it.each(DEAD)('keeps the line with the command for %s, with no support link even when the instance has one', (status) => {
        expect(setupLinkNotice(status, false, SUPPORT)).toEqual({hintKey: GENERIC, supportHref: null});
    });
});

describe('setupLinkNotice — an instance not known yet', () => {
    it.each(DEAD)('draws no line for %s: neither the command nor support', (status) => {
        expect(setupLinkNotice(status, null, SUPPORT)).toEqual({hintKey: null, supportHref: null});
    });
});

describe('setupLinkNotice — a managed instance', () => {
    it('sends a used link to the sign-in, with nothing to ask support', () => {
        expect(setupLinkNotice('consumed', true, SUPPORT)).toEqual({hintKey: MANAGED.consumed, supportHref: null});
    });

    it.each(ASK_SUPPORT)('sends %s to support', (status) => {
        expect(setupLinkNotice(status, true, SUPPORT)).toEqual({hintKey: MANAGED[status], supportHref: SUPPORT});
    });

    it.each([
        ['a page', 'https://support.example.com/help', 'https://support.example.com/help'],
        ['a page, normalized', 'https://support.example.com', 'https://support.example.com/'],
    ])('links to the support address when it is %s', (_label, value, href) => {
        expect(setupLinkNotice('expired', true, value)).toEqual({hintKey: MANAGED.expired, supportHref: href});
    });

    it.each([
        ['unset', null],
        ['undefined', undefined],
        ['empty', ''],
        ['a mailto with a header', 'mailto:help@example.com?subject=x'],
        ['a mailto with two addresses', 'mailto:a@example.com,b@example.com'],
        ['a script', 'javascript:alert(1)'],
        ['a page with user info', 'https://user:secret@support.example.com/'],
        ['something that is not an address', 'help'],
    ])('draws the line without a link when the support address is %s, and never a GitHub page', (_label, value) => {
        expect(setupLinkNotice('expired', true, value)).toEqual({hintKey: MANAGED.expired, supportHref: null});
    });
});

describe.each(['en', 'it', 'fr', 'es'])('the lines of a managed instance, %s', (lang) => {
    const {auth} = JSON.parse(readFileSync(new URL(`./i18n/${lang}.json`, import.meta.url), 'utf-8'));
    const line = (key: string): string => auth.setup[key.split('.').pop()!];

    it('name no command, where the line of a self-hosted instance does', () => {
        expect(line(GENERIC)).toContain('dev.py');
        for (const key of new Set(Object.values(MANAGED))) expect(line(key), key).not.toContain('dev.py');
    });

    it('call «Forgotten password» as the sign-in does', () => {
        expect(line(MANAGED.consumed)).toContain(auth.forgotPassword);
    });
});
