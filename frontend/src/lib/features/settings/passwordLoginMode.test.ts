// @vitest-environment node
/** passwordLoginMode: the row «Password sign-in» of the Global Settings and its confirmation, from the server's answer. */
import {describe, expect, it, vi} from 'vitest';

vi.mock('$lib/api', () => ({zodiosApi: {}}));
vi.mock('$lib/features/instance/instanceConfig.svelte', () => ({instanceConfig: {load: vi.fn()}}));

import en from '$lib/i18n/en.json';
import {isChoosable, leftOutBy, narrowing, passwordLoginOptions, passwordLoginRefusal, refusedChoices, type PasswordLoginState} from './passwordLoginMode';

const NO_ADMIN = 'PASSWORD_LOGIN_NO_ADMIN';
const NOT_PROVEN = 'PASSWORD_LOGIN_NOT_PROVEN';
const MANAGED = 'PASSWORD_LOGIN_OFF_MANAGED';

function state(mode: PasswordLoginState['mode'], refusals: {admins?: string; off?: string} = {}, more: Partial<PasswordLoginState> = {}): PasswordLoginState {
    return {
        mode,
        locked: false,
        choices: [
            {mode: 'on', refusal: null, left_out: []},
            {mode: 'admins', refusal: refusals.admins ?? null, left_out: [{id: 3, username: 'carla'}]},
            {
                mode: 'off',
                refusal: refusals.off ?? null,
                left_out: [
                    {id: 1, username: 'root'},
                    {id: 3, username: 'carla'},
                ],
            },
        ],
        ...more,
    };
}

const options = (of: PasswordLoginState | null) => passwordLoginOptions(of, (key) => key).map(({value, disabled}) => [value, disabled === true]);
const text = (key: string): unknown => key.split('.').reduce<unknown>((node, part) => (node as Record<string, unknown>)[part], en);

describe('the choices', () => {
    it('all three, before the server answered and when it refuses none', () => {
        const all = [
            ['on', false],
            ['admins', false],
            ['off', false],
        ];
        expect(options(null)).toEqual(all);
        expect(options(state('on'))).toEqual(all);
    });

    it('a refused one is off, with its reason and its remedy', () => {
        const refused = state('on', {admins: NO_ADMIN, off: NOT_PROVEN});
        expect(options(refused)).toEqual([
            ['on', false],
            ['admins', true],
            ['off', true],
        ]);
        expect(refusedChoices(refused).map(({code}) => code)).toEqual([NO_ADMIN, NOT_PROVEN]);
        for (const {reason, remedy} of refusedChoices(refused)) expect([text(reason), text(remedy)]).toEqual([expect.any(String), expect.any(String)]);
    });

    it('on a managed instance «Nobody» is not there, and nothing explains it', () => {
        const managed = state('on', {off: MANAGED});
        expect(options(managed).map(([value]) => value)).toEqual(['on', 'admins']);
        expect(refusedChoices(managed)).toEqual([]);
    });

    it('the rule in force is never off, even one that could not be chosen today', () => {
        const inForce = state('admins', {admins: NO_ADMIN});
        expect(options(inForce)[1]).toEqual(['admins', false]);
        expect(refusedChoices(inForce)).toEqual([]);
        expect(isChoosable(inForce, 'admins')).toBe(true);
    });

    it('pinned by the variable: no reason, the row says who decides', () => {
        expect(refusedChoices(state('on', {off: NOT_PROVEN}, {locked: true}))).toEqual([]);
    });

    it('a refused choice and one the server does not name cannot be taken', () => {
        expect([isChoosable(state('on', {off: NOT_PROVEN}), 'off'), isChoosable(state('on'), 'other'), isChoosable(state('on'), 'off')]).toEqual([false, false, true]);
    });
});

describe('the confirmation', () => {
    it.each([
        ['on', 'admins', 'admins'],
        ['on', 'off', 'off'],
        ['admins', 'off', 'off'],
        ['off', 'admins', null],
        ['off', 'on', null],
        ['admins', 'on', null],
        ['admins', 'admins', null],
    ] as const)('from %s to %s asks: %s', (from, to, asked) => {
        expect(narrowing(state(from), to)).toBe(asked);
    });

    it('names whom each choice leaves out', () => {
        expect([leftOutBy(state('on'), 'admins'), leftOutBy(state('on'), 'off'), leftOutBy(null, 'off')]).toEqual([['carla'], ['root', 'carla'], []]);
    });
});

describe('a refused save', () => {
    const refusal = (error_code: string) => Object.assign(new Error('409'), {isAxiosError: true, response: {status: 409, data: {detail: {error_code}}}});

    it.each([NO_ADMIN, NOT_PROVEN])('%s has its words', (code) => {
        expect(passwordLoginRefusal(refusal(code))).not.toBeNull();
    });

    it.each([refusal('SETTING_LOCKED_BY_ENV'), refusal(MANAGED), new Error('network'), undefined])('anything else is the tab’s to word', (error) => {
        expect(passwordLoginRefusal(error)).toBeNull();
    });
});
