/**
 * The edges between the app and the browser, in the static demo: what goes out is an address of the site, what comes in is
 * one of the app (`demoAddress.ts`). So the app writes `/assets` as ever, an address inside a recorded answer included, and
 * the link a visitor copies, or opens in another tab, is the right one.
 *
 * `location` cannot be changed, so the build puts `__lfDemoLocation` in its place in the app's code (`scripts/demo/vite-plugin.mjs`).
 *
 * @module features/demo/demoEdges
 */

import {inApp, markupOnSite, onSite, toSite} from './demoAddress';

const ADDRESSES: ReadonlySet<string> = new Set(['href', 'src', 'poster']);

const moved = (value: unknown): unknown => (typeof value === 'string' || value instanceof URL ? toSite(value) : value);

/** A property the app writes: what it gives goes through `change` first. */
function onWrite(type: {prototype: object}, name: string, change: (value: unknown) => unknown): void {
    const own = Object.getOwnPropertyDescriptor(type.prototype, name)!;
    Object.defineProperty(type.prototype, name, {
        ...own,
        set(value: unknown) {
            own.set!.call(this, change(value));
        },
    });
}

/** `location` as the app knows it. */
function appLocation(real: Location): Location {
    const own = {
        get href() {
            return real.origin + inApp(real.pathname) + real.search + real.hash;
        },
        set href(address: string) {
            real.href = toSite(address);
        },
        get pathname() {
            return inApp(real.pathname);
        },
        set pathname(address: string) {
            real.pathname = onSite(address);
        },
        assign: (address: string | URL) => real.assign(toSite(address)),
        replace: (address: string | URL) => real.replace(toSite(address)),
        reload: () => real.reload(),
        toString: () => own.href,
    };
    for (const name of ['origin', 'protocol', 'host', 'hostname', 'port', 'search', 'hash'] as const)
        Object.defineProperty(own, name, {
            enumerable: true,
            get: () => real[name],
            set: (value: string) => Reflect.set(real, name, value),
        });
    return own as unknown as Location;
}

/** Puts the edges in place, once, before the app's first line. */
export function translateEdges(): void {
    const {setAttribute, getAttribute} = Element.prototype;
    Element.prototype.setAttribute = function (name, value) {
        setAttribute.call(this, name, ADDRESSES.has(name.toLowerCase()) ? (moved(value) as string) : value);
    };
    Element.prototype.getAttribute = function (name) {
        const value = getAttribute.call(this, name);
        return value !== null && ADDRESSES.has(name.toLowerCase()) ? inApp(value) : value;
    };
    // Svelte gives an object, not a text, where the browser asks for trusted HTML.
    onWrite(Element, 'innerHTML', (html) => (html === null ? html : markupOnSite(String(html))));
    for (const type of [HTMLAnchorElement]) onWrite(type, 'href', moved);
    for (const type of [HTMLImageElement, HTMLIFrameElement]) onWrite(type, 'src', moved);

    const open = globalThis.open.bind(globalThis);
    globalThis.open = (address, ...rest) => open(address === undefined ? address : toSite(address), ...rest);
    for (const name of ['pushState', 'replaceState'] as const) {
        const write = history[name].bind(history);
        history[name] = (state, title, address) => write(state, title, address == null ? address : toSite(address));
    }
    // Not there on a page without https.
    const {clipboard} = navigator as {clipboard?: Clipboard};
    if (clipboard) {
        const copy = clipboard.writeText.bind(clipboard);
        clipboard.writeText = (text) => copy(text.startsWith(`${location.origin}/`) ? toSite(text) : text);
    }
    (globalThis as unknown as {__lfDemoLocation: Location}).__lfDemoLocation = appLocation(location);
}

/** The browser's `fetch`, for the files of the site. */
export const siteFetch =
    (native: typeof fetch): typeof fetch =>
    (input, init) =>
        // Only what the page itself made comes as a request, with its whole address.
        native(input instanceof Request ? input : toSite(input), init);
