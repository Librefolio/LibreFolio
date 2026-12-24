/**
 * Who may sign in with a password (release 1.5, OD-5): the global setting `password_login`, which exists only where a
 * sign-in provider is configured. The server says what counts now, which choices it would refuse and whom each would leave
 * without a way in (`GET /settings/global/password-login`); this turns the answer into the row and its confirmation.
 */
import {zodiosApi} from '$lib/api';
import type {SelectOption} from '$lib/components/ui/select';
import {errorCodeOf, type PasswordLogin} from '$lib/features/auth/oidcErrors';
import {instanceConfig} from '$lib/features/instance/instanceConfig.svelte';
import {safeScalar} from '$lib/types/common';

/** The key of the global setting. */
export const PASSWORD_LOGIN_KEY = 'password_login';

/** The environment variable that pins the rule on the server. */
export const PASSWORD_LOGIN_VARIABLE = 'LIBREFOLIO_PASSWORD_LOGIN';

/** Every rule, the most open first. */
const MODES: readonly PasswordLogin[] = ['on', 'admins', 'off'];

/** Never offered, rather than offered and off: a managed instance keeps a password for its administrators. */
const NOT_OFFERED = 'PASSWORD_LOGIN_OFF_MANAGED';

/** Why a choice is off, and what turns it on. */
const REFUSALS: ReadonlyMap<string, {reason: string; remedy: string}> = new Map([
    ['PASSWORD_LOGIN_NO_ADMIN', {reason: 'settings.passwordLogin.noAdmin.reason', remedy: 'settings.passwordLogin.noAdmin.remedy'}],
    ['PASSWORD_LOGIN_NOT_PROVEN', {reason: 'settings.passwordLogin.notProven.reason', remedy: 'settings.passwordLogin.notProven.remedy'}],
]);

export interface PasswordLoginChoice {
    mode: PasswordLogin;
    refusal?: string | null;
    left_out: {id: number; username: string}[];
}

export interface PasswordLoginState {
    /** The rule that counts now, whatever was chosen. */
    mode: PasswordLogin;
    /** Pinned by the environment variable. */
    locked: boolean;
    choices: PasswordLoginChoice[];
}

/** A rule narrower than today's: some people stop signing in with their password. */
export type Narrowing = Exclude<PasswordLogin, 'on'>;

export async function readPasswordLogin(): Promise<PasswordLoginState> {
    const {mode, locked, choices} = await zodiosApi.get_password_login_api_v1_settings_global_password_login_get();
    return {mode, locked, choices: choices.map((choice) => ({...choice, refusal: safeScalar(choice.refusal)}))};
}

/** The refusal of a choice; none for the rule in force, which there is nothing to choose about. */
function refusalOf(state: PasswordLoginState, {mode, refusal}: PasswordLoginChoice): string | null {
    return mode === state.mode ? null : (refusal ?? null);
}

/** The options of the select, labelled with `settings.passwordLogin.modes.<mode>`; `translate` is the current `$_`. */
export function passwordLoginOptions(state: PasswordLoginState | null, translate: (key: string) => string): SelectOption[] {
    const option = (mode: PasswordLogin): SelectOption => ({value: mode, label: translate(`settings.passwordLogin.modes.${mode}`)});
    if (state === null) return MODES.map(option);
    return state.choices.filter((choice) => refusalOf(state, choice) !== NOT_OFFERED).map((choice) => ({...option(choice.mode), disabled: refusalOf(state, choice) !== null}));
}

/** Why the choices that are off are off, in their order; nothing while the variable decides. */
export function refusedChoices(state: PasswordLoginState | null): {code: string; reason: string; remedy: string}[] {
    if (state === null || state.locked) return [];
    return state.choices.flatMap((choice) => {
        const code = refusalOf(state, choice);
        const words = code === null ? undefined : REFUSALS.get(code);
        return code !== null && words ? [{code, ...words}] : [];
    });
}

export function isChoosable(state: PasswordLoginState, mode: string): boolean {
    return state.choices.some((choice) => choice.mode === mode && refusalOf(state, choice) === null);
}

/** `next` when it takes the password away from someone, and so asks for a confirmation; else `null`. */
export function narrowing(state: PasswordLoginState, next: string): Narrowing | null {
    if (next !== 'admins' && next !== 'off') return null;
    return MODES.indexOf(next) > MODES.indexOf(state.mode) ? next : null;
}

/** The active accounts a choice would leave without a way in. */
export function leftOutBy(state: PasswordLoginState | null, mode: PasswordLogin): string[] {
    return state?.choices.find((choice) => choice.mode === mode)?.left_out.map(({username}) => username) ?? [];
}

/** The words of a save the server refused because of this setting; `null` for any other error. */
export function passwordLoginRefusal(error: unknown): {reason: string; remedy: string} | null {
    return REFUSALS.get(errorCodeOf(error) ?? '') ?? null;
}

/** The public configuration carries the rule (login, Profile, Users follow it): ask for it again. */
export function refreshPasswordLoginConfig(): Promise<void> {
    return instanceConfig.load({force: true});
}
