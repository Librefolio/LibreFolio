/**
 * Settings on an instance with a sign-in provider (release 1.5, plan 06_oidcAccess, lot OD-5): Profile, Users and Global
 * Settings, on a phone.
 *
 * The lane has no provider, and every user shares its rule on passwords, so each page is served its own instance
 * (fixtures/instance-config.ts) and its own answers about accounts: the real one with a field changed where there is a real
 * one, checked against the generated schema. What a page then asks the server is real, but for the one save, which the
 * stub keeps: nothing here is written.
 *
 * Covered, because only a browser shows it: the words fit a phone beside a long provider name, the dialogs open and close
 * over the real page, a list opens on the screen, the address loses the end of a round. Every state and word is Vitest's (ssoAccount, accountDoor,
 * passwordLoginMode and the components' tests); a whole link and a new email address are auth-oidc-round.spec.ts's.
 *
 * Registered in scripts/test_runner/_frontend_utility.py, action `sso-account`.
 */
import {schemas} from '../../src/lib/api/generated';
import {expect, test, type Locator, type Page} from '../fixtures/playwright';
import {waitForEvent} from '../fixtures/app-events';
import {login, navigateTo} from '../fixtures/auth-helpers';
import {serveInstanceConfig, type InstanceConfigStub} from '../fixtures/instance-config';
import {expectNothingOutside} from '../fixtures/nothing-outside';
import {TEST_ADMIN, TEST_USER} from '../fixtures/test-users';

const API = '/api/v1';
const LINK_PATH = `${API}/auth/oidc/link`;
const RULE_PATH = `${API}/settings/global/password-login`;
const LOAD_MS = 20_000;
const ACTION_MS = 15_000;

// A name no button's word can hold on one line of a phone
const LABEL = 'Identità della famiglia Rossi-Bianchi';
const PHONE = {width: 375, height: 812};

type Mode = 'on' | 'admins' | 'off';
type Schema = {safeParse: (value: unknown) => {success: boolean; error?: {message: string}}};

// The app's service worker would answer beside the replaced answers.
test.use({serviceWorkers: 'block', viewport: PHONE});

/** Signs `user` in, then puts the provider there: with the password closed, the sign-in page has no form in view. */
async function signInThenServeProvider(page: Page, user: typeof TEST_USER, baseURL: string | undefined, password_login: Mode): Promise<InstanceConfigStub> {
    await login(page, user);
    return serveInstanceConfig(page, {accounts: {provider: {label: LABEL, start_url: new URL(`${API}/auth/oidc/start`, baseURL).href}, password_login}});
}

/** Why an answer could not be served as asked: nobody awaits a route callback, so each test asserts it empty. */
let problems: string[];

test.beforeEach(() => {
    problems = [];
});
test.afterEach(() => {
    expect(problems, 'every replaced answer was served, as the generated client accepts it').toEqual([]);
});

/** Answers the reads of `path` with what `body` makes of the real answer, asked for only when it wants it. */
async function serve(page: Page, path: string, schema: Schema, body: (real: () => Promise<unknown>) => unknown): Promise<void> {
    await page.route(
        (url) => url.pathname === path,
        async (route) => {
            if (route.request().method() !== 'GET') return route.fallback();
            try {
                const json = await body(async () => (await route.fetch()).json());
                const checked = schema.safeParse(json);
                if (!checked.success) problems.push(`GET ${path}: ${checked.error?.message}`);
                await route.fulfill({status: 200, json});
            } catch (error) {
                // A read the test left behind when it ended is nobody's problem
                if (!page.isClosed()) problems.push(`GET ${path}: ${String(error)}`);
            }
        },
    );
}

const UNLINKED = {linked: false, linked_at: null, last_login_at: null, has_password: true, password_allowed: true, can_unlink: false, can_sync: false};

async function openProfile(page: Page, link: Partial<typeof UNLINKED> | Record<string, unknown>, address = '/settings/profile'): Promise<void> {
    await serve(page, LINK_PATH, schemas.OidcLinkRead, () => ({...UNLINKED, ...link}));
    await navigateTo(page, address);
    await expect(page.getByTestId('profile-tab')).toHaveAttribute('data-busy', 'false', {timeout: LOAD_MS});
}

const ruleSetting = (value: Mode) => ({key: 'password_login', value, value_type: 'string', updated_at: null});

/** The rule on passwords as the server would answer it, `mode()` in force, beside the instance's real settings. */
async function serveRule(page: Page, mode: () => Mode, choices: {mode: Mode; refusal: string | null; left_out: {id: number; username: string}[]}[]): Promise<void> {
    await serve(page, RULE_PATH, schemas.PasswordLoginRead, () => ({chosen: mode(), mode: mode(), reason: 'setting', locked: false, choices}));
    await serve(page, `${API}/settings/global`, schemas.GlobalSettingsListResponse, async (real) => {
        const body = (await real()) as {items: unknown[]};
        return {...body, items: [...body.items, ruleSetting(mode())]};
    });
}

/** Opens Global Settings, unlocked, and gives the rule's row. */
async function openRule(page: Page): Promise<Locator> {
    await navigateTo(page, '/settings/admin/global');
    await expect(page.getByTestId('global-settings-tab')).toHaveAttribute('data-busy', 'false', {timeout: LOAD_MS});
    await page.getByTestId('settings-lock-toggle').click();
    return page.getByTestId('global-setting-password_login');
}

test.describe('Settings of an instance with a sign-in provider', () => {
    test('Profile: the link asks for the password first, and the server’s refusal stays in the dialog', async ({page, baseURL}) => {
        const stub = await signInThenServeProvider(page, TEST_USER, baseURL, 'on');
        await openProfile(page, {});
        const row = page.getByTestId('sso-account');
        await expect(row).toHaveAttribute('data-state', 'unlinked');
        await expectNothingOutside(page.getByTestId('profile-tab'));

        await page.getByTestId('sso-account-link').click();
        await expect(page.getByTestId('link-sso-continue')).toBeDisabled();
        await page.getByTestId('link-sso-password').fill(TEST_USER.password);
        const sent = page.waitForRequest((request) => new URL(request.url()).pathname === LINK_PATH && request.method() === 'POST', {timeout: ACTION_MS});
        await page.getByTestId('link-sso-password').press('Enter');
        expect((await sent).postDataJSON().redirect, 'the round comes back to Profile').toBe('/settings/profile');
        await expect(page.getByTestId('link-sso-error'), 'the real server has no provider').toBeVisible({timeout: ACTION_MS});
        await expectNothingOutside(page.getByTestId('link-sso-modal').locator('..'));
        await page.getByTestId('link-sso-cancel').click();
        await expect(page.getByTestId('link-sso-modal')).toHaveCount(0);
        expect(stub.problems).toEqual([]);
    });

    test('Profile: the end of a round is said once, and leaves the address', async ({page, baseURL}) => {
        await signInThenServeProvider(page, TEST_USER, baseURL, 'on');
        await openProfile(page, {}, '/settings/profile?auth_error=OIDC_OTHER_IDENTITY');
        const notice = page.getByTestId('profile-sso-notice');
        await expect(notice).toHaveAttribute('data-code', 'OIDC_OTHER_IDENTITY', {timeout: LOAD_MS});
        expect(new URL(page.url()).search).toBe('');
        await expectNothingOutside(page.getByTestId('profile-tab'));

        await page.goto('/settings/profile?auth_done=linked');
        expect((await waitForEvent(page, 'settings.profile.sso.done', {timeout: LOAD_MS})).detail).toEqual({done: 'linked'});
        await expect(notice).toHaveCount(0);
        expect(new URL(page.url()).search).toBe('');
    });

    test('Profile without a password: the email follows the provider, and the only way in cannot be taken away', async ({page, baseURL}) => {
        await signInThenServeProvider(page, TEST_USER, baseURL, 'off');
        await openProfile(page, {linked: true, linked_at: '2026-11-12T09:00:00Z', last_login_at: '2026-12-01T07:12:00Z', has_password: false, password_allowed: false, can_sync: true});
        await expect(page.getByTestId('sso-account')).toHaveAttribute('data-state', 'linked');
        await expect(page.getByTestId('sso-account-unlink')).toBeDisabled();
        await expect(page.getByTestId('sso-account-off'), 'with its reason beside it').toBeVisible();
        await expect(page.getByTestId('change-password-button')).toHaveCount(0);
        await expect(page.getByTestId('profile-email-followed')).toBeVisible();
        await expect(page.getByTestId('profile-email')).toBeDisabled();
        await expect(page.getByTestId('profile-email-sync')).toBeEnabled();
        await expectNothingOutside(page.getByTestId('profile-tab'));
    });

    test('Users: who has no way in is marked, and the link says what it does', async ({page, baseURL}) => {
        await signInThenServeProvider(page, TEST_ADMIN, baseURL, 'admins');
        await serve(page, `${API}/users`, schemas.AdminUserListResponse, async (real) => {
            const body = (await real()) as {items: {username: string}[]};
            // An address no phone holds on one line
            const out = {email: 'maria.antonietta.rossi-bianchi@famiglia.example', has_password: true, password_allowed: false, provider_linked: false, provider_last_login_at: null, has_way_in: false};
            return {...body, items: body.items.map((item) => (item.username === TEST_USER.username ? {...item, ...out} : item))};
        });
        await navigateTo(page, '/settings/admin/users');
        await expect(page.getByTestId('users-tab')).toHaveAttribute('data-busy', 'false', {timeout: LOAD_MS});
        const row = page.locator(`[data-testid="users-row"][data-username="${TEST_USER.username}"]`);
        await expect(row).toHaveAttribute('data-no-way-in', 'true');
        await expect(row.getByTestId('users-badge-no-way-in')).toBeVisible();
        await row.getByTestId('users-row-toggle').click();
        await expect(row.getByTestId('users-door')).toHaveAttribute('data-tone', 'warning');
        await expectNothingOutside(row, {within: row});

        await row.getByTestId('users-action-reset-link').click();
        const dialog = page.getByTestId('users-reset-dialog');
        await expect(dialog.getByTestId('users-reset-purpose')).toHaveAttribute('data-purpose', 'closed');
        await dialog.getByTestId('users-reset-cancel').click();
        await expect(dialog).toBeHidden();
    });

    test('Global Settings: a narrower rule on passwords names who stays out, and is saved once confirmed', async ({page, baseURL}) => {
        await signInThenServeProvider(page, TEST_ADMIN, baseURL, 'on');
        let mode: Mode = 'on';
        const saved: unknown[] = [];
        const left = [TEST_USER, TEST_ADMIN].map(({username}, index) => ({id: index + 1, username}));
        await serveRule(page, () => mode, [
            {mode: 'on', refusal: null, left_out: []},
            {mode: 'admins', refusal: 'PASSWORD_LOGIN_NO_ADMIN', left_out: left.slice(0, 1)},
            {mode: 'off', refusal: null, left_out: left},
        ]);
        await page.route(
            (url) => url.pathname === `${API}/settings/global/bulk`,
            async (route) => {
                // Never let through: the rule is one row every user shares
                const body = route.request().postDataJSON() as {items: {key: string; value: Mode}[]};
                saved.push(body);
                mode = body.items[0].value;
                await route.fulfill({status: 200, json: [ruleSetting(mode)]});
            },
        );

        const row = await openRule(page);
        await expect(row).toHaveAttribute('data-value', 'on');
        await expect(row.getByTestId('password-login-refused')).toHaveAttribute('data-code', 'PASSWORD_LOGIN_NO_ADMIN');
        await expectNothingOutside(row);

        await row.getByRole('combobox').click();
        await page.getByTestId('setting-select-option-off').click();
        await row.getByTestId('setting-save').click();
        const named = page.getByTestId('password-login-left-out');
        await expect(named).toHaveAttribute('data-count', '2', {timeout: ACTION_MS});
        for (const {username} of left) await expect(named).toContainText(username);
        await expect(page.getByTestId('password-login-risk')).toBeVisible();
        await expectNothingOutside(page.getByTestId('password-login-confirm').locator('..'));
        expect(saved, 'nothing before the confirmation').toEqual([]);

        await page.getByTestId('confirm-modal-confirm').click();
        await expect(row).toHaveAttribute('data-value', 'off', {timeout: ACTION_MS});
        expect(saved).toEqual([{items: [{key: 'password_login', value: 'off'}]}]);
    });

    test('Global Settings: the last list of the page opens on the screen, and the rule in force reads whole', async ({page, baseURL}) => {
        await signInThenServeProvider(page, TEST_ADMIN, baseURL, 'admins');
        // No refusal: no line under the field, which stands at the very end of the page
        await serveRule(
            page,
            () => 'admins',
            (['on', 'admins', 'off'] as const).map((mode) => ({mode, refusal: null, left_out: []})),
        );
        const row = await openRule(page);
        await expect(row).toHaveAttribute('data-value', 'admins');
        const field = row.getByRole('combobox');
        const cut = await field.evaluate((button) => [button, ...button.querySelectorAll('span')].filter((element) => element.scrollWidth > element.clientWidth + 1).length);
        expect(cut, 'the longest rule is not cut').toBe(0);

        await row.evaluate((element) => element.scrollIntoView({block: 'end'}));
        await field.click();
        for (const mode of ['on', 'admins', 'off']) await expect(page.getByTestId(`setting-select-option-${mode}`)).toBeInViewport({ratio: 1});
        await page.getByTestId('setting-select-option-off').click();
        await expect(row.getByTestId('setting-save'), 'the choice was taken, and waits to be saved').toBeVisible();
    });
});
