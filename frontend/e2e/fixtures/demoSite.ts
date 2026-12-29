/**
 * The demo as its host gives it, in a folder of the guide's site: the visit writes the app's addresses, as `/assets`, and
 * every link and every page it meets must be one the site has.
 */
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {test as base, type Page} from '@playwright/test';
import {DEMO_PREFIX} from '../../scripts/demo/build.mjs';
import {hosted} from '../../scripts/demo/site.mjs';

const SITE = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../demo-site');
const GUIDE = path.posix.dirname(DEMO_PREFIX);

/** `page.goto('/assets')` opens the demo's. */
export const test = base.extend({
    page: async ({page}, use) => {
        const goto = page.goto.bind(page);
        page.goto = (address, options) => goto(address.startsWith('/') ? DEMO_PREFIX + address : address, options);
        await use(page);
    },
});

/** What the site says of its recording. */
export const readRecordingNotes = async (page: Page) => (await (await page.request.get(`${DEMO_PREFIX}/demo/recording.json`)).json()) as {recordedOn: string; missing: string[]};

/** Whether the site has something at this address of its own; a link to the API is a file to download, and the demo stops it. */
export function isOnSite(pathname: string): boolean {
    if (pathname.startsWith(`${DEMO_PREFIX}/`)) return hosted(SITE, pathname.slice(DEMO_PREFIX.length)) !== undefined;
    return pathname.startsWith(`${GUIDE}/`) || pathname.startsWith('/api/');
}

/** The links a visitor sees that lead nowhere. */
export async function lostLinks(page: Page): Promise<string[]> {
    const links = await page.evaluate(() =>
        [...document.querySelectorAll<HTMLAnchorElement>('a[href]')].flatMap((one) => {
            const {origin, pathname} = new URL(one.href, location.href);
            return one.checkVisibility() && origin === location.origin ? [pathname] : [];
        }),
    );
    return [...new Set(links)].filter((pathname) => !isOnSite(pathname)).map((pathname) => `a link to ${pathname}, which the site does not have`);
}
