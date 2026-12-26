/** accountDoor: what the Users tab says of how each account gets in, and which link it offers (release 1.5, OD-5). */
import {describe, expect, it} from 'vitest';
import en from '$lib/i18n/en.json';
import {accountDoor} from './accountDoor';
import type {AdminAccount} from './types';

const BASE: AdminAccount = {
    id: 3,
    username: 'carla',
    email: 'carla@casa.example',
    is_active: true,
    is_superuser: false,
    created_at: '2026-10-19T00:00:00Z',
    protected: false,
    has_password: true,
    password_allowed: true,
    provider_linked: false,
    provider_last_login_at: null,
    has_way_in: true,
};
const SSO_ONLY = {has_password: false, provider_linked: true};
const STRANDED = {has_password: false, has_way_in: false};
const CLOSED = {password_allowed: false, has_way_in: false};

const text = (key: string | undefined): unknown => key?.split('.').reduce<unknown>((node, part) => (node as Record<string, unknown>)[part], en);

describe('accountDoor', () => {
    it.each([
        ['a password alone: as before', {}, 'on', {noWayIn: false, note: undefined, link: 'reset'}],
        ['only the provider', SSO_ONLY, 'on', {tone: 'plain', name: 'ssoOnly', link: 'choose'}],
        ['both', {provider_linked: true}, 'on', {tone: 'plain', name: 'both', link: 'reset'}],
        ['both, but the password is closed', {provider_linked: true, password_allowed: false}, 'admins', {tone: 'plain', name: 'ssoOnly', link: 'closed'}],
        ['closed but for administrators, not linked', CLOSED, 'admins', {tone: 'warning', name: 'closedAdmins', link: 'closed'}],
        ['closed for everyone, not linked', CLOSED, 'off', {tone: 'warning', name: 'closedOff', link: 'closed'}],
        ['neither a password nor a link', STRANDED, 'on', {tone: 'warning', name: 'stranded', link: 'stranded'}],
    ] as const)('%s', (_name, flags, mode, expected) => {
        const door = accountDoor({...BASE, ...flags}, mode);
        expect(door.link).toBe(expected.link);
        if (!('name' in expected)) {
            expect(door).toEqual(expected);
            return;
        }
        expect(door.noWayIn).toBe(expected.tone === 'warning');
        expect(door.note).toMatchObject({tone: expected.tone, reason: `settings.usersTab.door.${expected.name}.reason`});
        expect([text(door.note?.reason), text(door.note?.remedy)]).toEqual([expect.any(String), expect.any(String)]);
    });

    it.each([{pending_setup: true, is_superuser: true}, {pending_verification: true}, {}])('an inactive account says why it is out, not this: %j', (waiting) => {
        expect(accountDoor({...BASE, ...STRANDED, is_active: false, ...waiting}, 'on')).toEqual({noWayIn: false, link: 'stranded'});
    });

    it('a protected account is not told to use a button that is off', () => {
        const door = accountDoor({...BASE, ...SSO_ONLY, protected: true}, 'on');
        expect(door.note?.reason).toBeDefined();
        expect(door.note?.remedy).toBeUndefined();
    });

    it.each([
        ['stranded', STRANDED, 'on'],
        ['closedOff', CLOSED, 'off'],
    ] as const)('a protected account without a way in names who can let it back in (%s)', (name, flags, mode) => {
        const door = accountDoor({...BASE, ...flags, protected: true}, mode);
        expect(door.note).toEqual({tone: 'warning', reason: `settings.usersTab.door.${name}.reason`, remedy: 'settings.usersTab.door.protectedRemedy'});
        expect(text(door.note?.remedy)).toEqual(expect.any(String));
    });
});
