/**
 * Gallery, three moments of an account the lane cannot reach for real (user guide, 92-USR-A): the sign-in of an account
 * that waits for its verification link (`auth/login-verify-email`), a change of address waiting for its link on Profile
 * (`settings/profile-email-pending`), and the dialog that previews the deletion of one's own account
 * (`settings/delete-account-modal`).
 *
 * The lane has no SMTP server and must keep none, and its fixture accounts must never change: each scene is answered by
 * `page.route` on this page only, the way the email specs do (`auth-email-verification.spec.ts` EVE-E-03,
 * `settings/profile-email-change.spec.ts` PEC-E-01): the components drawn are the app's own, only the answer is fixed.
 * Every body is checked against the generated schema at registration, so a contract that moved fails the test there.
 * Every route records what reached it, and every write the scene could cause is answered here, never by the backend:
 *
 * - {@link serveGalleryWaitingSignIn}: `POST /auth/login` answers 403 `EMAIL_NOT_VERIFIED` — nobody signs in — and
 *   `POST /email/verification/resend`, never pressed by the shot, is answered here all the same.
 * - {@link serveGalleryPendingEmailChange}: `GET /auth/me` is the real answer with `pending_email_change` set to
 *   {@link GALLERY_PENDING_EMAIL}; «Send again» and «Cancel the request», never pressed, are answered here.
 * - {@link serveGalleryDeletionPreview}: `GET /auth/users/me/deletion-preview` answers {@link galleryDeletionPreview}
 *   (invented brokers: the fixture accounts' real preview lists either no broker deleted or every seeded one), and the
 *   deletion itself, `DELETE /auth/users/me`, is aborted here: the dialog is never confirmed, and could not reach the server
 *   if it were.
 *
 * Each returns its record and `unroute`; the test removes its routes when it ends. Data are fixed — no clock, no random
 * value — so the picture is the same on every run (the context's zone is Europe/Rome).
 */
import type {Route} from '@playwright/test';
import {schemas} from '../../src/lib/api/generated';
import type {Page} from './playwright';

const API = '/api/v1';
const LOGIN_PATH = `${API}/auth/login`;
const RESEND_VERIFICATION_PATH = `${API}/email/verification/resend`;
const ME_PATH = `${API}/auth/me`;
const EMAIL_CHANGE_PATH = `${API}/auth/profile/email-change`;
const EMAIL_CHANGE_RESEND_PATH = `${API}/auth/profile/email-change/resend`;
const DELETION_PREVIEW_PATH = `${API}/auth/users/me/deletion-preview`;
const OWN_ACCOUNT_PATH = `${API}/auth/users/me`;

/** A route of the scene: the path, and the handler answering it. */
type Installed = {matches: (url: URL) => boolean; handler: (route: Route) => Promise<void>};

/** What reached the simulated routes, and how to remove them. */
export interface GalleryAccountServer {
    /** Every request answered here, `METHOD path` and its JSON body (null without one). */
    requests: Array<{call: string; body: unknown}>;
    /** Why a request could not be answered as designed: the test asserts it empty. */
    problems: string[];
    unroute: () => Promise<void>;
}

async function install(page: Page, routes: Installed[], server: Omit<GalleryAccountServer, 'unroute'>): Promise<GalleryAccountServer> {
    for (const {matches, handler} of routes) await page.route(matches, handler);
    return {
        ...server,
        unroute: async () => {
            for (const {matches, handler} of routes) await page.unroute(matches, handler);
        },
    };
}

function record(server: Omit<GalleryAccountServer, 'unroute'>, route: Route): void {
    const request = route.request();
    let body: unknown = null;
    try {
        body = request.postDataJSON();
    } catch {
        body = request.postData();
    }
    server.requests.push({call: `${request.method()} ${new URL(request.url()).pathname}`, body});
}

/** What the shot types in the sign-in form: a neutral name, and a password the dots hide. */
export const GALLERY_WAITING_SIGN_IN = {username: 'anna', password: 'Demo-Pass-2026!'} as const;

/** The refusal of a sign-in whose account waits for its verification link (backend E5b). */
const NOT_VERIFIED = {detail: {error_code: 'EMAIL_NOT_VERIFIED', message: 'Open the link of the email we sent to verify the address'}};

/**
 * Answer every sign-in of the page with 403 `EMAIL_NOT_VERIFIED`, and the resend of the link with a success, here. Call it
 * inside the test, after the gallery's outer beforeEach (so it is tried first) and before the first load.
 */
export async function serveGalleryWaitingSignIn(page: Page): Promise<GalleryAccountServer> {
    const server: Omit<GalleryAccountServer, 'unroute'> = {requests: [], problems: []};
    const resent = schemas.EmailVerificationResendResponse.parse({language: 'en'});
    return install(
        page,
        [
            {
                matches: (url) => url.pathname === LOGIN_PATH,
                handler: async (route) => {
                    if (route.request().method() !== 'POST') return route.fallback();
                    record(server, route);
                    await route.fulfill({status: 403, json: NOT_VERIFIED});
                },
            },
            {
                matches: (url) => url.pathname === RESEND_VERIFICATION_PATH,
                handler: async (route) => {
                    if (route.request().method() !== 'POST') return route.fallback();
                    record(server, route);
                    await route.fulfill({status: 200, json: resent});
                },
            },
        ],
        server,
    );
}

/** The change of address the Profile shot shows waiting: an invented address, and a fixed expiry (18:30 in Rome). */
export const GALLERY_PENDING_EMAIL = {email: 'anna.new@example.com', expires_at: '2026-12-11T17:30:00Z'} as const;

/**
 * Answer `GET /auth/me` with the real account and {@link GALLERY_PENDING_EMAIL} waiting, and «Send again» and «Cancel the
 * request» here. Call it before the sign-in: every load of the page reads the account.
 */
export async function serveGalleryPendingEmailChange(page: Page): Promise<GalleryAccountServer> {
    const server: Omit<GalleryAccountServer, 'unroute'> = {requests: [], problems: []};
    const pending = schemas.PendingEmailChangeRead.parse(GALLERY_PENDING_EMAIL);
    return install(
        page,
        [
            {
                matches: (url) => url.pathname === ME_PATH,
                handler: async (route) => {
                    if (route.request().method() !== 'GET') return route.fallback();
                    const response = await route.fetch();
                    if (!response.ok()) return route.fulfill({response});
                    const body = (await response.json()) as {user: Record<string, unknown>};
                    const answer = {...body, user: {...body.user, pending_email_change: pending}};
                    const checked = schemas.AuthMeResponse.safeParse(answer);
                    if (!checked.success) server.problems.push(`GET ${ME_PATH}: the answer fails the generated schema: ${checked.error.message}`);
                    await route.fulfill({response, json: answer});
                },
            },
            {
                matches: (url) => url.pathname === EMAIL_CHANGE_RESEND_PATH,
                handler: async (route) => {
                    if (route.request().method() !== 'POST') return route.fallback();
                    record(server, route);
                    await route.fulfill({status: 200, json: pending});
                },
            },
            {
                matches: (url) => url.pathname === EMAIL_CHANGE_PATH,
                handler: async (route) => {
                    if (route.request().method() !== 'DELETE') return route.fallback();
                    record(server, route);
                    await route.fulfill({status: 204, body: ''});
                },
            },
        ],
        server,
    );
}

/** What the deletion of `account` would take, as the dialog shows it: two brokers it alone owns, two shared ones that stay. */
export function galleryDeletionPreview(account: {id: number; username: string}) {
    return schemas.AccountDeletionPreviewRead.parse({
        user_id: account.id,
        username: account.username,
        brokers_deleted: [
            {id: 990_101, name: 'Degiro', transactions: 124},
            {id: 990_102, name: 'Revolut', transactions: 37},
        ],
        brokers_left: [
            {id: 990_201, name: 'Family portfolio', role: 'OWNER'},
            {id: 990_202, name: 'Interactive Brokers', role: 'VIEWER'},
        ],
        transfers_unpaired: 0,
    });
}

/**
 * Answer the dialog's preview with {@link galleryDeletionPreview}`(account)`, and abort the deletion itself here. Call it
 * after the sign-in, before the dialog opens.
 */
export async function serveGalleryDeletionPreview(page: Page, account: {id: number; username: string}): Promise<GalleryAccountServer> {
    const server: Omit<GalleryAccountServer, 'unroute'> = {requests: [], problems: []};
    const preview = galleryDeletionPreview(account);
    return install(
        page,
        [
            {
                matches: (url) => url.pathname === DELETION_PREVIEW_PATH,
                handler: async (route) => {
                    if (route.request().method() !== 'GET') return route.fallback();
                    record(server, route);
                    await route.fulfill({status: 200, json: preview});
                },
            },
            {
                matches: (url) => url.pathname === OWN_ACCOUNT_PATH,
                handler: async (route) => {
                    if (route.request().method() !== 'DELETE') return route.fallback();
                    record(server, route);
                    server.problems.push(`DELETE ${OWN_ACCOUNT_PATH}: the gallery never deletes an account; aborted`);
                    await route.abort();
                },
            },
        ],
        server,
    );
}
