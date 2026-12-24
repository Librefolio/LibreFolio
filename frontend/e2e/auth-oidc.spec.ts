/**
 * The login page of an instance with a sign-in provider (release 1.5, plan 06_oidcAccess, lot OD-4).
 *
 * The lane has no provider, and every user shares its rule on passwords, so each page is served its own instance
 * (fixtures/instance-config.ts: the real answer with `accounts.provider` and `accounts.password_login` replaced). The rest
 * is real, the start of a round included: without a provider the server sends the browser back with its own error code.
 *
 * Covered, because only a browser shows it: the button leaves the app instead of being taken by the client router, and the
 * page that comes back explains the server's code, once; a page that learns late that no password opens anything drops its
 * form; nothing overflows a phone. Every combination of doors and notices is Vitest's (src/routes/page.provider.test.ts),
 * a whole round with real tickets pytest's (test_services/test_oidc_login.py, test_oidc_link.py).
 *
 * Nothing is written: no account, no setting. Registered in scripts/test_runner/_frontend_utility.py, action `auth-oidc`.
 */
import {expect, test, type Page} from './fixtures/playwright';
import {serveInstanceConfig, type InstanceConfigStub} from './fixtures/instance-config';

const START_PATH = '/api/v1/auth/oidc/start';
// The first load of the app and a whole round trip to the server, on a busy lane: deadlines, never delays.
const FIRST_PAINT_MS = 20_000;
const ROUND_MS = 20_000;

// A name the button's word cannot hold on one line of a phone
const LONG_LABEL = 'Identità della famiglia Rossi-Bianchi';

type Mode = 'on' | 'admins' | 'off';

async function serveProvider(page: Page, baseURL: string | undefined, password_login: Mode): Promise<InstanceConfigStub> {
    return serveInstanceConfig(page, {accounts: {provider: {label: LONG_LABEL, start_url: new URL(START_PATH, baseURL).href}, password_login}});
}

/** Every control and text stands inside the page, and no button cuts its word. The page hides what overflows it and keeps the space of its scrollbar, so its own scroll width tells nothing. */
async function expectNothingOutside(page: Page): Promise<void> {
    const outside = await page.evaluate(() => {
        const width = document.documentElement.getBoundingClientRect().width;
        return [...document.querySelectorAll<HTMLElement>('button, a, input, p, h1, h2, span')]
            .filter((element) => element.checkVisibility())
            .map((element) => ({name: element.dataset.testid ?? element.tagName, box: element.getBoundingClientRect(), cut: element.matches('button, a') && element.scrollWidth > element.clientWidth + 1}))
            .filter(({box, cut}) => box.width > 0 && (cut || box.left < -0.5 || box.right > width + 0.5))
            .map(({name, box}) => `${name}: ${Math.round(box.left)}-${Math.round(box.right)} of ${Math.round(width)}`);
    });
    expect(outside, 'controls and texts outside the page, or cut').toEqual([]);
}

// The app's service worker answers every navigation, and beside a replaced answer it hides the start of the round from Playwright.
test.use({serviceWorkers: 'block'});

const PHONE = {width: 375, height: 812};

test.describe('Signing in through a provider', () => {
    for (const mode of ['on', 'admins', 'off'] as const) {
        test(`${mode}: the button leaves for the server, and the page that comes back says what the server answered, once`, async ({page, baseURL}) => {
            await page.setViewportSize(PHONE);
            const stub = await serveProvider(page, baseURL, mode);
            try {
                await page.goto('/?redirect=%2Fassets');
                await expect(page.getByTestId('login-provider')).toBeVisible({timeout: FIRST_PAINT_MS});
                await expect(page.getByTestId('login-form')).toHaveCount(mode === 'on' ? 1 : 0);
                await expectNothingOutside(page);

                const started = page.waitForRequest((request) => new URL(request.url()).pathname === START_PATH, {timeout: ROUND_MS});
                await page.getByTestId('login-provider').click();
                const request = await started;
                expect(request.isNavigationRequest(), 'the browser itself opens the address').toBe(true);
                expect(new URL(request.url()).searchParams.get('redirect')).toBe('/assets');

                const notice = page.getByTestId('login-provider-notice');
                await expect(notice).toHaveAttribute('data-code', /^OIDC_[A-Z_]+$/, {timeout: ROUND_MS});
                expect(new URL(page.url()).searchParams.has('auth_error'), 'the code leaves the address').toBe(false);
                await expectNothingOutside(page);

                await page.reload();
                await expect(page.getByTestId('login-provider')).toBeVisible({timeout: FIRST_PAINT_MS});
                await expect(notice, 'a reload does not say it again').toHaveCount(0);
                expect(stub.problems).toEqual([]);
            } finally {
                await stub.dispose();
            }
        });
    }

    test('admins: the administrators’ form opens on request, by keyboard too', async ({page, baseURL}) => {
        await page.setViewportSize(PHONE);
        // French has the longest words of the four languages for this door
        await page.addInitScript(() => localStorage.setItem('librefolio-locale', 'fr'));
        const stub = await serveProvider(page, baseURL, 'admins');
        try {
            await page.goto('/');
            await expect(page.getByTestId('login-admin-door')).toBeVisible({timeout: FIRST_PAINT_MS});
            await expect(page.locator('html')).toHaveAttribute('lang', 'fr');
            await expectNothingOutside(page);
            await page.getByTestId('login-admin-door').focus();
            await page.keyboard.press('Enter');
            await expect(page.getByTestId('login-form')).toBeVisible();
            await expect(page.getByTestId('login-submit')).toBeVisible();
            await expectNothingOutside(page);
            expect(stub.problems).toEqual([]);
        } finally {
            await stub.dispose();
        }
    });
});
