/**
 * Gallery, three moments of an instance with a sign-in provider (release 1.5, OIDC): the provider's button on the sign-in
 * card (`auth/login-sso`), the rule on passwords in Global Settings (`settings/password-login`) and a linked account on
 * Profile (`settings/profile-sso`).
 *
 * The lane has no provider, and `password_login` is one row every user shares, so each scene is answered by `page.route` on
 * its own page: the components drawn are the app's own, only the answers are fixed. The instance's configuration is the
 * real one with the provider added (instance-config.ts). Every body is checked against the generated schema. A write the
 * scene could cause is aborted here and recorded in `problems`, which the test asserts empty.
 *
 * Data are fixed, dates included, so the picture is the same on every run (the context's zone is Europe/Rome).
 */
import type {Route} from '@playwright/test';
import {schemas} from '../../src/lib/api/generated';
import {serveInstanceConfig} from './instance-config';
import type {Page} from './playwright';

const API = '/api/v1';
const ME_PATH = `${API}/auth/me`;
const START_PATH = `${API}/auth/oidc/start`;
const LINK_PATH = `${API}/auth/oidc/link`;
const GLOBAL_SETTINGS_PATH = `${API}/settings/global`;
const PASSWORD_LOGIN_PATH = `${GLOBAL_SETTINGS_PATH}/password-login`;

/** The provider's name on its button: an invented one, no product's. */
export const GALLERY_PROVIDER_LABEL = 'Family ID';

/** Every rule on passwords, in the order the list offers them. */
export const GALLERY_PASSWORD_MODES = ['on', 'admins', 'off'] as const;

/** A scene's simulated answers: what went wrong with them, and how to remove them. */
export interface GalleryProviderServer {
    /** Why a read was not answered as designed, and every write attempted: the test asserts it empty. */
    readonly problems: readonly string[];
    unroute: () => Promise<void>;
}

/** One answer of a scene: the paths it owns, and what a `GET` of them reads; without `read`, only its writes are stopped. */
type Answer = {paths: readonly string[]; read?: (route: Route) => Promise<unknown>};

async function serve(page: Page, baseURL: string | undefined, answers: Answer[]): Promise<GalleryProviderServer> {
    const instance = await serveInstanceConfig(page, {accounts: {provider: {label: GALLERY_PROVIDER_LABEL, start_url: new URL(START_PATH, baseURL).href}, password_login: 'on'}});
    const problems: string[] = [];
    const routes = answers.map(({paths, read}) => ({
        matches: (url: URL) => paths.includes(url.pathname),
        handler: async (route: Route) => {
            const call = `${route.request().method()} ${new URL(route.request().url()).pathname}`;
            if (route.request().method() !== 'GET') {
                problems.push(`${call}: the gallery only opens this screen; aborted`);
                await route.abort();
                return;
            }
            if (!read) return route.fallback();
            try {
                await route.fulfill({status: 200, json: await read(route)});
            } catch (error) {
                // Nobody awaits a route callback; a read left behind by a page already closed is nobody's problem
                if (!page.isClosed()) problems.push(`${call}: ${String(error)}`);
            }
        },
    }));
    for (const {matches, handler} of routes) await page.route(matches, handler);
    return {
        get problems() {
            return [...instance.problems, ...problems];
        },
        unroute: async () => {
            for (const {matches, handler} of routes) await page.unroute(matches, handler);
            await instance.dispose();
        },
    };
}

/** An instance with a provider, passwords open to everyone. Call it before the page loads: the app reads it once per load. */
export async function serveGalleryProvider(page: Page, baseURL: string | undefined): Promise<GalleryProviderServer> {
    return serve(page, baseURL, []);
}

/**
 * The same instance, and the signed-in account linked to the provider, its password still working: it may unlink. The account
 * is the real one but for the day it was created: the lane makes it when it runs, and nobody links an account not made yet.
 */
export async function serveGalleryLinkedAccount(page: Page, baseURL: string | undefined): Promise<GalleryProviderServer> {
    const link = schemas.OidcLinkRead.parse({
        linked: true,
        linked_at: '2026-11-12T09:00:00Z',
        last_login_at: '2026-12-01T07:12:00Z',
        has_password: true,
        password_allowed: true,
        can_unlink: true,
        can_sync: false,
    });
    return serve(page, baseURL, [
        {paths: [LINK_PATH], read: async () => link},
        {
            paths: [ME_PATH],
            read: async (route) => {
                const real = (await (await route.fetch()).json()) as {user: Record<string, unknown>};
                return schemas.AuthMeResponse.parse({...real, user: {...real.user, created_at: '2026-01-12T09:30:00Z'}});
            },
        },
    ]);
}

/** The same instance, and its rule on passwords: everyone in force, every choice open. The other settings are the real ones. */
export async function serveGalleryPasswordRule(page: Page, baseURL: string | undefined): Promise<GalleryProviderServer> {
    const rule = schemas.PasswordLoginRead.parse({chosen: 'on', mode: 'on', reason: 'setting', locked: false, choices: GALLERY_PASSWORD_MODES.map((mode) => ({mode, refusal: null, left_out: []}))});
    const setting = {key: 'password_login', value: 'on', value_type: 'string', updated_at: null};
    return serve(page, baseURL, [
        {paths: [PASSWORD_LOGIN_PATH], read: async () => rule},
        {
            paths: [GLOBAL_SETTINGS_PATH],
            read: async (route) => {
                const real = (await (await route.fetch()).json()) as {items: {key: string}[]};
                return schemas.GlobalSettingsListResponse.parse({...real, items: [...real.items.filter(({key}) => key !== setting.key), setting]});
            },
        },
        // A choice would be saved through these: the list is only opened
        {paths: [`${GLOBAL_SETTINGS_PATH}/bulk`, `${GLOBAL_SETTINGS_PATH}/${setting.key}`]},
    ]);
}
