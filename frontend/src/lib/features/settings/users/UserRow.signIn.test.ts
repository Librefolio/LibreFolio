// @vitest-environment jsdom
/**
 * UserRow and the sign-in provider (release 1.5, OD-5): the badge «No way in», the last sign-in from the provider, the note
 * in the panel, the name of the link. Which words belong to which account: `accountDoor.test.ts`.
 */
import {afterEach, describe, expect, it, vi} from 'vitest';
import {readable} from 'svelte/store';
import {cleanup, fireEvent, render, screen} from '$test/component';

vi.mock('$lib/i18n', () => ({_: readable((key: string, options?: {values?: Record<string, string>}) => (options?.values ? `${key} [${Object.values(options.values).join(' ')}]` : key))}));
vi.mock('$lib/utils/core/formatDateTime', () => ({formatDateTime: (value: string) => `on ${value}`}));

import UserRow from './UserRow.svelte';
import type {AdminAccount} from './types';

const ACCOUNT: AdminAccount = {
    id: 7,
    username: 'carla',
    email: 'carla@casa.example',
    is_active: true,
    is_superuser: false,
    created_at: '2026-11-08T00:00:00Z',
    protected: false,
    has_password: true,
    password_allowed: true,
    provider_linked: false,
    has_way_in: true,
};

async function open(flags: Partial<AdminAccount>, props: {isSelf?: boolean; mode?: 'on' | 'admins' | 'off'} = {}): Promise<void> {
    render(UserRow, {props: {account: {...ACCOUNT, ...flags}, isSelf: false, isOnlyActiveAdmin: false, full: false, provider: 'Casa', onAction: vi.fn(), ...props}});
    await fireEvent.click(screen.getByTestId('users-row-toggle'));
}

const shown = (testId: string): boolean => screen.queryByTestId(testId) !== null;

afterEach(cleanup);

describe('UserRow — how the account gets in', () => {
    it('a password and nothing else: the row of before', async () => {
        await open({});
        expect({badge: shown('users-badge-no-way-in'), last: shown('users-last-sso'), note: shown('users-door')}).toEqual({badge: false, last: false, note: false});
        expect(screen.getByTestId('users-action-reset-link')).toHaveTextContent('actions.resetLink');
    });

    it('only the provider: its last sign-in, a small note naming it, a link to get back in', async () => {
        await open({has_password: false, provider_linked: true, provider_last_login_at: '2026-12-01T08:00:00Z'});
        expect(screen.getByTestId('users-last-sso')).toHaveTextContent('on 2026-12-01T08:00:00Z');
        expect(screen.getByTestId('users-door')).toHaveAttribute('data-tone', 'plain');
        expect(screen.getByTestId('users-door')).toHaveTextContent('Casa');
        expect(screen.getByTestId('users-action-reset-link')).toHaveTextContent('actions.backLink');
    });

    it('no way in: the badge, and an amber note naming the account', async () => {
        await open({password_allowed: false, has_way_in: false}, {mode: 'admins'});
        expect(shown('users-badge-no-way-in')).toBe(true);
        expect(screen.getByTestId('users-row')).toHaveAttribute('data-no-way-in', 'true');
        expect(screen.getByTestId('users-door')).toHaveAttribute('data-tone', 'warning');
        expect(screen.getByTestId('users-door')).toHaveTextContent('door.closedAdmins.reason [Casa carla]');
    });

    it("one's own row has no note: the Profile says it", async () => {
        await open({provider_linked: true}, {isSelf: true});
        expect(shown('users-door')).toBe(false);
    });
});
