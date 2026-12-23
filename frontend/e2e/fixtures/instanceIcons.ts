/**
 * The instance's icon addresses in tests and in the gallery.
 *
 * The API serves an icon kept on another site as an address of the instance, `/api/v1/icons/<base64url(address)>.<signature>`,
 * and only the instance can sign one. A mocked answer carries {@link instanceIcon}, whose signature is `.e2e`: the route of
 * the gallery answers it, and the backend would not. In test mode the backend fetches nothing and draws a plain square for
 * every address, so a shot that shows icons installs {@link serveOriginalIcons}.
 */
import type {Page} from './playwright';

const ICONS_PATH = '/api/v1/icons/';

/** The address a mocked answer carries for an icon kept at `address`. */
export function instanceIcon(address: string): string {
    return `${ICONS_PATH}${Buffer.from(address, 'utf8').toString('base64url')}.e2e`;
}

/** The address an instance icon stands for, when it is a site the gallery can read the picture from. */
function originalOf(url: URL): string | null {
    const token = url.pathname.slice(ICONS_PATH.length).split('.')[0] ?? '';
    const address = Buffer.from(token, 'base64url').toString('utf8');
    if (!/^https?:\/\//i.test(address)) return null;
    const host = URL.canParse(address) ? new URL(address).hostname : '';
    return host === '' || host.endsWith('.invalid') ? null : address;
}

/**
 * Answer the page's instance icons with the pictures at their original addresses, so that the gallery shows the real
 * logos. The runner reads them (`page.request`, which no page route reaches): the page itself asks no other site. An
 * icon whose picture cannot be read is left to the backend.
 */
export async function serveOriginalIcons(page: Page): Promise<void> {
    await page.route(
        (url) => url.pathname.startsWith(ICONS_PATH),
        async (route) => {
            const address = originalOf(new URL(route.request().url()));
            if (address === null) return route.fallback();
            const response = await page.request.get(address, {timeout: 10_000}).catch(() => null);
            if (!response?.ok()) return route.fallback();
            await route.fulfill({response});
        },
    );
}
