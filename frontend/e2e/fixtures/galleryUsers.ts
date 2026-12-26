/**
 * Gallery, four moments of the administrators' Users tab (admin guide, 92-ADM): the Registration selector open on its three
 * modes (`settings/users-registration`), the Delete dialog of an account with what would go with it and «Deactivate instead»
 * (`settings/users-delete-dialog`), the password-reset link ready to copy (`settings/users-reset-link`), and the accounts that
 * wait — one for its email verification, the initial administrator for its setup link — each with its badge
 * (`settings/users-waiting`).
 *
 * The lane's accounts and links change with every test that registers its own, and none of these states can be reached on
 * them without writing: each scene is answered by `page.route` on this page only, the way the gallery's `users` shot answers
 * its lists. Every body is checked against the generated schema when it is built, so a contract that moved fails here with
 * Zod's own message. Every write the scenes could cause is answered here, never by the backend: a deletion, a change of
 * status, a change of the registration mode are aborted and recorded in `problems`; the reset link's creation is answered
 * with a fixed body (an invented token). Data are fixed — no clock, no random value — so the picture is the same on every
 * run; the one date the backend would compute, the reset link's expiry, is fixed too.
 *
 * {@link serveGalleryUsers} returns the record of what reached it and `unroute`; the test removes its routes when it ends.
 */
import type {Route} from '@playwright/test';
import {schemas} from '../../src/lib/api/generated';
import {galleryDeletionPreview} from './galleryAccount';
import type {Page} from './playwright';

const API = '/api/v1';
const USERS_PATH = `${API}/users`;
const LINKS_PATH = `${API}/users/account-links`;
const ACCOUNT_PATH = /^\/api\/v1\/users\/(\d+)$/;
const DELETION_PREVIEW_PATH = /^\/api\/v1\/users\/(\d+)\/deletion-preview$/;
const RESET_LINK_PATH = /^\/api\/v1\/users\/(\d+)\/password-reset-link$/;
const GLOBAL_SETTINGS_BULK_PATH = `${API}/settings/global/bulk`;

/** The account whose Delete dialog and reset link the shots open: active, not an administrator (an administrator must be demoted first). */
export const GALLERY_USERS_TARGET = {id: 9102, username: 'marco'} as const;
/** The account waiting for its email verification (`settings/users-waiting`). */
export const GALLERY_USERS_UNVERIFIED = 'sara.verdi';
/** The initial administrator waiting for its setup link (`settings/users-waiting`). */
export const GALLERY_USERS_SETUP = 'owner';
/** The fixed reset link: its token is invented, its path the one the backend builds for a password reset. */
export const GALLERY_RESET_LINK_PATH = '/reset-password#token=gallery-reset-token';

/** Which accounts the tab lists: the usual four, or those with the two waiting ones added. */
export type GalleryUsersScene = 'accounts' | 'waiting';

/** What reached the simulated routes, and how to remove them. */
export interface GalleryUsersServer {
    /** Every request answered here, `METHOD path`. */
    requests: string[];
    /** Why a request could not be answered as designed: the test asserts it empty. */
    problems: string[];
    unroute: () => Promise<void>;
}

type Admin = {id: number; username: string; email: string};

function accountRows(admin: Admin, scene: GalleryUsersScene) {
    const rows: Array<Record<string, unknown>> = [
        {id: admin.id, username: admin.username, email: admin.email, is_active: true, is_superuser: true, created_at: '2026-01-12T09:30:00Z', protected: false, has_password: true, password_allowed: true, provider_linked: false, has_way_in: true},
        {id: 9101, username: 'anna.rossi', email: 'anna.rossi@example.com', is_active: true, is_superuser: true, created_at: '2026-02-03T18:05:00Z', protected: false, has_password: true, password_allowed: true, provider_linked: false, has_way_in: true},
        {id: GALLERY_USERS_TARGET.id, username: GALLERY_USERS_TARGET.username, email: 'marco@example.com', is_active: true, is_superuser: false, created_at: '2026-03-21T07:45:00Z', protected: false, has_password: true, password_allowed: true, provider_linked: false, has_way_in: true},
        {id: 9103, username: 'giulia.b', email: 'giulia.b@example.com', is_active: false, is_superuser: false, created_at: '2026-04-09T12:00:00Z', protected: false, has_password: true, password_allowed: true, provider_linked: false, has_way_in: true},
    ];
    if (scene === 'waiting') {
        // Registered, its verification link still live: inactive, holding its place (UserRow: «Waiting for email»).
        rows.push({
            id: 9104,
            username: GALLERY_USERS_UNVERIFIED,
            email: 'sara.verdi@example.com',
            is_active: false,
            is_superuser: false,
            created_at: '2026-10-13T08:20:00Z',
            protected: false,
            has_password: true,
            password_allowed: true,
            provider_linked: false,
            has_way_in: true,
            holds_place: true,
            pending_verification: true,
        });
        // LIBREFOLIO_ADMIN_EMAIL's administrator, its setup link never used (F02): inactive until it is (UserRow: «Waiting for setup»).
        rows.push({id: 9105, username: GALLERY_USERS_SETUP, email: 'owner@example.com', is_active: false, is_superuser: true, created_at: '2026-10-12T07:00:00Z', protected: false, has_password: true, password_allowed: true, provider_linked: false, has_way_in: true, pending_setup: true});
    }
    return rows;
}

function linkRows(admin: Admin, scene: GalleryUsersScene) {
    // `AccountLinkRead`: never a token. Newest first, as the backend lists them.
    const link = (fields: Record<string, unknown>) => ({
        username: null,
        email: null,
        grants_admin: false,
        created_by_username: admin.username,
        used_at: null,
        used_by_username: null,
        revoked_at: null,
        ...fields,
    });
    const rows = [
        link({id: 7202, purpose: 'invite', state: 'open', revocable: true, grants_admin: true, created_at: '2026-10-12T16:40:00Z', expires_at: '2026-10-19T16:40:00Z'}),
        link({id: 7201, purpose: 'invite', state: 'open', revocable: true, email: 'luca@example.com', created_at: '2026-10-10T08:15:00Z', expires_at: '2026-10-17T08:15:00Z'}),
        link({
            id: 7104,
            purpose: 'invite',
            state: 'used',
            revocable: false,
            email: 'marco@example.com',
            created_at: '2026-03-20T09:00:00Z',
            expires_at: '2026-03-27T09:00:00Z',
            used_at: '2026-03-21T07:45:00Z',
            used_by_username: GALLERY_USERS_TARGET.username,
        }),
    ];
    if (scene === 'waiting') {
        // The two links the waiting accounts wait for, open: the setup link is created at startup, by nobody.
        rows.unshift(
            link({
                id: 7205,
                purpose: 'email_verification',
                state: 'open',
                revocable: true,
                username: GALLERY_USERS_UNVERIFIED,
                email: 'sara.verdi@example.com',
                created_by_username: null,
                created_at: '2026-10-13T08:20:00Z',
                expires_at: '2026-10-14T08:20:00Z',
            }),
            link({
                id: 7204,
                purpose: 'admin_setup',
                state: 'open',
                revocable: true,
                username: GALLERY_USERS_SETUP,
                email: 'owner@example.com',
                grants_admin: true,
                created_by_username: null,
                created_at: '2026-10-12T07:00:00Z',
                expires_at: '2026-10-19T07:00:00Z',
            }),
        );
    }
    return rows;
}

/** The fixed bodies of a scene, checked against the generated schemas the client validates with. */
export function galleryUsersBodies(admin: Admin, scene: GalleryUsersScene) {
    // Places taken: the active accounts, the waiting ones that hold a place, the open invitations.
    const accounts = accountRows(admin, scene);
    const used = accounts.filter((row) => row.is_active === true || row.holds_place === true).length + 2;
    return {
        accounts: schemas.AdminUserListResponse.parse({items: accounts, usage: {used, max_users: 10, billing_url: '/billing'}}),
        links: schemas.AccountLinkListResponse.parse({items: linkRows(admin, scene)}),
        // What the deletion of marco would take, as the self-deletion shot shows it: two brokers he alone owns, two shared ones.
        preview: galleryDeletionPreview(GALLERY_USERS_TARGET),
        resetLink: schemas.LinkTokenResponse.parse({token: 'gallery-reset-token', path: GALLERY_RESET_LINK_PATH, url: null, expires_at: '2026-10-14T10:05:00Z'}),
    };
}

/**
 * Answer the Users tab of `page` with the fixed `scene` (see the file header). Call it after the sign-in, before the tab
 * loads. Reads are answered for GET only; the writes listed in the header are aborted, every other request falls back.
 */
export async function serveGalleryUsers(page: Page, admin: Admin, scene: GalleryUsersScene): Promise<GalleryUsersServer> {
    const bodies = galleryUsersBodies(admin, scene);
    const server: Omit<GalleryUsersServer, 'unroute'> = {requests: [], problems: []};
    const call = (route: Route) => `${route.request().method()} ${new URL(route.request().url()).pathname}`;
    const refuse = async (route: Route, why: string) => {
        server.requests.push(call(route));
        server.problems.push(`${call(route)}: ${why}; aborted`);
        await route.abort();
    };
    const routes: Array<{matches: (url: URL) => boolean; handler: (route: Route) => Promise<void>}> = [
        {
            matches: (url) => url.pathname === USERS_PATH,
            handler: async (route) => {
                if (route.request().method() !== 'GET') return route.fallback();
                server.requests.push(call(route));
                await route.fulfill({json: bodies.accounts});
            },
        },
        {
            matches: (url) => url.pathname === LINKS_PATH,
            handler: async (route) => {
                if (route.request().method() !== 'GET') return route.fallback();
                server.requests.push(call(route));
                await route.fulfill({json: bodies.links});
            },
        },
        {
            matches: (url) => DELETION_PREVIEW_PATH.test(url.pathname),
            handler: async (route) => {
                if (route.request().method() !== 'GET') return route.fallback();
                const id = Number(DELETION_PREVIEW_PATH.exec(new URL(route.request().url()).pathname)?.[1]);
                if (id !== GALLERY_USERS_TARGET.id) return refuse(route, `a deletion preview of account ${id}, not of ${GALLERY_USERS_TARGET.username}`);
                server.requests.push(call(route));
                await route.fulfill({json: bodies.preview});
            },
        },
        {
            matches: (url) => RESET_LINK_PATH.test(url.pathname),
            handler: async (route) => {
                if (route.request().method() !== 'POST') return route.fallback();
                const id = Number(RESET_LINK_PATH.exec(new URL(route.request().url()).pathname)?.[1]);
                if (id !== GALLERY_USERS_TARGET.id) return refuse(route, `a reset link for account ${id}, not for ${GALLERY_USERS_TARGET.username}`);
                server.requests.push(call(route));
                await route.fulfill({status: 201, json: bodies.resetLink});
            },
        },
        {
            // A deletion, a deactivation, a promotion: the gallery never changes an account.
            matches: (url) => ACCOUNT_PATH.test(url.pathname),
            handler: async (route) => {
                if (route.request().method() === 'GET') return route.fallback();
                await refuse(route, 'the gallery never changes an account');
            },
        },
        {
            // A registration mode chosen: the shot only opens the selector.
            matches: (url) => url.pathname === GLOBAL_SETTINGS_BULK_PATH,
            handler: async (route) => {
                if (route.request().method() === 'GET') return route.fallback();
                await refuse(route, 'the gallery never changes the global settings');
            },
        },
    ];
    for (const {matches, handler} of routes) await page.route(matches, handler);
    return {
        ...server,
        unroute: async () => {
            for (const {matches, handler} of routes) await page.unroute(matches, handler);
        },
    };
}
