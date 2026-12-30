/**
 * Where the static demo lives: in a folder of the guide's site, while the app goes on believing it is at the root of its own.
 *
 * | the app writes | on the site it is |
 * |---|---|
 * | `/api/…` | the same: the stand-in backend answers (`demoBackend.ts`) |
 * | `/mkdocs/…` | the real guide, the site the demo is in |
 * | any other `/…` | the same page, inside the demo's folder |
 *
 * An address of the site already, one of another site, and `?…` or `#…` alone stay as they are. The way back is for what the
 * app reads. Who calls these: `demoEdges.ts` for the browser, `standin/` for SvelteKit, `scripts/demo/` for the files.
 *
 * @module features/demo/demoAddress
 */

/** The demo's folder, put here at build time: `DEMO_PREFIX` of `scripts/demo/build.mjs`, the one place that names it. */
declare const __LF_DEMO_PREFIX__: string;
const DEMO = __LF_DEMO_PREFIX__;
const GUIDE = DEMO.slice(0, DEMO.lastIndexOf('/'));
/** The guide inside an installed app. */
const APP_GUIDE = '/mkdocs';

const isUnder = (address: string, folder: string) => address.startsWith(folder) && /^(?:$|[/?#])/.test(address.slice(folder.length));
/** `//site` and `/\site` are other sites for a browser. */
const isRooted = (address: string) => /^\/(?![/\\])/.test(address);

/** Where an address the app writes is on the site. */
export function onSite(address: string): string {
    if (!isRooted(address) || isUnder(address, GUIDE) || isUnder(address, '/api')) return address;
    return isUnder(address, APP_GUIDE) ? GUIDE + address.slice(APP_GUIDE.length) : DEMO + address;
}

/** The address the app would have written for one of the site. */
export function inApp(address: string): string {
    if (isUnder(address, DEMO)) return address.slice(DEMO.length).replace(/^(?!\/)/, '/');
    return isUnder(address, GUIDE) ? APP_GUIDE + address.slice(GUIDE.length) : address;
}

/** `onSite` for whatever the app gives a browser, or SvelteKit: a whole address of this site too. */
export function toSite<Address extends string | URL>(address: Address): Address;
export function toSite(address: string | URL): string | URL {
    const {origin} = location;
    if (typeof address === 'string') return address.startsWith(`${origin}/`) ? origin + onSite(address.slice(origin.length)) : onSite(address);
    if (address.origin !== origin) return address;
    const moved = new URL(address);
    moved.pathname = onSite(address.pathname);
    return moved;
}

const seen = new WeakMap<URL, URL>();
/** A page's address as the app knows it: the same object as long as the page's is, or whoever follows it would start again. */
export function appUrl(url: URL): URL {
    let known = seen.get(url);
    if (!known) {
        known = new URL(url);
        known.pathname = inApp(url.pathname);
        seen.set(url, known);
    }
    return known;
}

/** The addresses written in a piece of HTML. */
export const markupOnSite = (html: string): string => html.replaceAll(/(\s(?:href|src|poster)\s*=\s*["'])(\/[^"']*)/g, (_all, before: string, address: string) => before + onSite(address));
