/**
 * Whole sign-ins through a provider, in a real browser (release 1.5, plan 06_oidcAccess, lot OD-4).
 *
 * The provider is the lane's own fake one, `/test-lane/oidc` (backend/app/api/fake_oidc_provider.py), which signs in
 * whoever its page is told to. It needs a lane started with three settings: the action `auth-oidc-round` of
 * scripts/test_runner/_frontend_utility.py refuses any other lane and writes them out. Never in an `all`.
 *
 * Covered, because only a browser crosses the two sites with its own cookies: the tab goes to the provider and comes back
 * signed in; an invitation is spent by the account it opened; a session that ends says why, and the same person comes
 * back to the same account; an administrator's link joins an existing account to the provider; a refusal there is
 * explained; Profile links an account and unlinks it, and takes a new email address. The rules of a round are pytest's (test_services/test_oidc_identity.py, test_oidc_login.py, test_oidc_link.py).
 *
 * Each test invents its people. The `people` fixture removes them afterwards, red or green, through the administrator:
 * an account opened by the provider has no password to delete itself with.
 */
import {expect, test as base, type APIRequestContext, type Page} from './fixtures/playwright';
import {waitForEvent} from './fixtures/app-events';
import {skipDueFlowsExcept} from './fixtures/onboarding-accounts';
import {TEST_ADMIN} from './fixtures/test-users';
import {uniqueSuffix} from './fixtures/unique';

const API = '/api/v1';
// The first load of the app, and a whole round with the bootstrap behind it, on a busy lane: deadlines, never delays.
const FIRST_PAINT_MS = 20_000;
const ROUND_MS = 30_000;
const OLD_PASSWORD = 'Before-Link123!';

type Person = {sub: string; email: string; username: string};
type Account = {id: number; username: string; email: string};
type People = {
    admin: APIRequestContext;
    /** Someone nobody knows yet, whose account the clean-up removes if one comes to exist. */
    invent(tag: string): Person;
};

const test = base.extend<{people: People}>({
    people: async ({playwright, baseURL}, use) => {
        const admin = await playwright.request.newContext({baseURL});
        const invented: Person[] = [];
        const left: string[] = [];
        try {
            const signedIn = await admin.post(`${API}/auth/login`, {data: {username: TEST_ADMIN.username, password: TEST_ADMIN.password}});
            expect(signedIn.status(), `Sign-in of ${TEST_ADMIN.username}`).toBe(200);
            await use({
                admin,
                invent(tag) {
                    const username = `oidc_${tag}_${uniqueSuffix()}`;
                    const person = {sub: `sub-${username}`, email: `${username}@example.com`, username};
                    invented.push(person);
                    return person;
                },
            });
        } finally {
            const emails = new Set(invented.map((person) => person.email));
            const listed = await admin.get(`${API}/users`);
            const accounts = listed.ok() ? ((await listed.json()) as {items: Account[]}).items : [];
            if (!listed.ok()) left.push(`GET /users answered ${listed.status()}`);
            for (const account of accounts.filter(({email}) => emails.has(email))) {
                const removed = await admin.delete(`${API}/users/${account.id}`);
                if (removed.status() !== 204) left.push(`account ${account.username}: DELETE answered ${removed.status()}`);
            }
            await admin.dispose();
        }
        expect(left, 'The clean-up removes every account the test opened').toEqual([]);
    },
});

test.setTimeout(180_000);

/** On the provider's page: say who is there and go back to the app. */
async function enterAs(page: Page, person: Person): Promise<void> {
    await expect(page.getByTestId('fake-provider-enter')).toBeVisible({timeout: ROUND_MS});
    await page.getByTestId('fake-provider-sub').fill(person.sub);
    await page.getByTestId('fake-provider-email').fill(person.email);
    await page.getByTestId('fake-provider-preferred_username').fill(person.username);
    await page.getByTestId('fake-provider-enter').click();
}

/** The account this browser is signed in to, once the app shows its first page: a new account's is the welcome. */
async function arrivedAs(page: Page): Promise<Account> {
    await expect(page.getByTestId('welcome-shell')).toBeVisible({timeout: ROUND_MS});
    const me = await page.request.get(`${API}/auth/me`);
    expect(me.status()).toBe(200);
    const body = (await me.json()) as {user: Account; session_origin: string};
    expect(body.session_origin).toBe('provider');
    return body.user;
}

async function invitation(people: People): Promise<string> {
    const issued = await people.admin.post(`${API}/users/invites`, {data: {grants_admin: false}});
    expect(issued.status()).toBe(201);
    return ((await issued.json()) as {path: string}).path;
}

async function openProfile(page: Page): Promise<void> {
    await skipDueFlowsExcept(page, []);
    await page.goto('/settings/profile');
    await profileSettled(page);
}

async function profileSettled(page: Page): Promise<void> {
    await expect(page.getByTestId('profile-tab')).toHaveAttribute('data-busy', 'false', {timeout: ROUND_MS});
}

test('an invitation opens an account through the provider and is spent; the same person then comes back to it', async ({page, people}) => {
    const person = people.invent('inv');
    const path = await invitation(people);

    await page.goto(path);
    await expect(page.getByTestId('invite-provider')).toBeVisible({timeout: FIRST_PAINT_MS});
    await page.getByTestId('invite-provider').click();
    await enterAs(page, person);
    const opened = await arrivedAs(page);
    expect(opened.email).toBe(person.email);

    // The session is gone, as after its 24 hours
    await page.context().clearCookies();
    await page.goto('about:blank');
    await page.goto(path);
    await expect(page.getByTestId('link-status')).toHaveAttribute('data-status', 'consumed', {timeout: FIRST_PAINT_MS});

    await page.goto('/');
    await expect(page.getByTestId('login-provider-notice')).toHaveAttribute('data-code', 'session-ended', {timeout: FIRST_PAINT_MS});
    await page.getByTestId('login-provider').click();
    await enterAs(page, person);
    expect((await arrivedAs(page)).id, 'the same person, the same account').toBe(opened.id);
});

test("an administrator's link joins an existing account to the provider, which then signs it in", async ({page, people, playwright, baseURL}) => {
    const person = people.invent('lnk');
    const anonymous = await playwright.request.newContext({baseURL});
    const registered = await anonymous.post(`${API}/auth/register`, {data: {username: person.username, email: person.email, password: OLD_PASSWORD}});
    expect(registered.status(), await registered.text()).toBe(201);
    const {user} = (await registered.json()) as {user: Account};
    await anonymous.dispose();
    const issued = await people.admin.post(`${API}/users/${user.id}/password-reset-link`);
    expect(issued.status()).toBe(201);
    const {path} = (await issued.json()) as {path: string};

    await page.goto(path);
    await expect(page.getByTestId('reset-password-provider')).toBeVisible({timeout: FIRST_PAINT_MS});
    await page.getByTestId('reset-password-provider').click();
    await enterAs(page, person);

    // It opens no session: the login page says it is done, and the button signs in
    await expect(page.getByTestId('login-success')).toBeVisible({timeout: ROUND_MS});
    expect(new URL(page.url()).search, 'the outcome leaves the address').toBe('');
    await page.getByTestId('login-provider').click();
    await enterAs(page, person);
    expect((await arrivedAs(page)).id).toBe(user.id);
});

test('Profile links the account to the provider after its password, and unlinks it', async ({page, people}) => {
    const person = people.invent('prf');
    const registered = await page.request.post(`${API}/auth/register`, {data: {username: person.username, email: person.email, password: OLD_PASSWORD}});
    expect(registered.status(), await registered.text()).toBe(201);
    const signedIn = await page.request.post(`${API}/auth/login`, {data: {username: person.username, password: OLD_PASSWORD}});
    expect(signedIn.status()).toBe(200);
    await openProfile(page);
    const row = page.getByTestId('sso-account');
    await expect(row).toHaveAttribute('data-state', 'unlinked');

    await page.getByTestId('sso-account-link').click();
    await page.getByTestId('link-sso-password').fill('Not-The-Password1!');
    await page.getByTestId('link-sso-continue').click();
    await expect(page.getByTestId('link-sso-error')).toHaveAttribute('data-code', 'CURRENT_PASSWORD_INVALID', {timeout: ROUND_MS});
    await page.getByTestId('link-sso-password').fill(OLD_PASSWORD);
    await page.getByTestId('link-sso-continue').click();
    await enterAs(page, person);

    expect((await waitForEvent(page, 'settings.profile.sso.done', {timeout: ROUND_MS})).detail).toEqual({done: 'linked'});
    expect(new URL(page.url()).search, 'the outcome leaves the address').toBe('');
    await profileSettled(page);
    await expect(row).toHaveAttribute('data-state', 'linked');

    await page.getByTestId('sso-account-unlink').click();
    await page.getByTestId('sso-unlink-dialog').waitFor();
    await page.getByTestId('confirm-modal-confirm').click();
    await expect(row).toHaveAttribute('data-state', 'unlinked', {timeout: ROUND_MS});
});

test('an account without a password takes its new email address from the provider, and only from its own person there', async ({page, people}) => {
    const person = people.invent('syn');
    const moved = {...people.invent('new'), sub: person.sub};
    await page.goto(await invitation(people));
    await page.getByTestId('invite-provider').click({timeout: FIRST_PAINT_MS});
    await enterAs(page, person);
    await arrivedAs(page);
    await openProfile(page);
    await expect(page.getByTestId('profile-email')).toHaveValue(person.email);

    await page.getByTestId('profile-email-sync').click();
    await enterAs(page, people.invent('oth'));
    await expect(page.getByTestId('profile-sso-notice')).toHaveAttribute('data-code', 'OIDC_OTHER_IDENTITY', {timeout: ROUND_MS});
    await profileSettled(page);
    await expect(page.getByTestId('profile-email')).toHaveValue(person.email);

    await page.getByTestId('profile-email-sync').click();
    await enterAs(page, moved);
    expect((await waitForEvent(page, 'settings.profile.sso.done', {timeout: ROUND_MS})).detail).toEqual({done: 'email_updated'});
    await profileSettled(page);
    await expect(page.getByTestId('profile-email')).toHaveValue(moved.email);
});

test('a refusal at the provider comes back explained, and the way in is still there', async ({page}) => {
    await page.goto('/');
    await expect(page.getByTestId('login-provider')).toBeVisible({timeout: FIRST_PAINT_MS});
    await page.getByTestId('login-provider').click();
    await page.getByTestId('fake-provider-deny').click({timeout: ROUND_MS});

    await expect(page.getByTestId('login-provider-notice')).toHaveAttribute('data-code', 'OIDC_DENIED', {timeout: ROUND_MS});
    await expect(page.getByTestId('login-provider')).toBeEnabled();
});
