/**
 * The first script of the static demo, before the app's own: it puts the late clock and the stand-in backend in place, and
 * stops the links to files the site does not have.
 *
 * `frontend/scripts/demo/build.mjs` bundles it into a classic script. The one before it, `/demo/manifest.js`, comes with
 * the recording and sets `globalThis.__LF_DEMO_MANIFEST__`: the clock must be right before any other line runs, so nothing
 * here waits. Without a recording every question is «not available», and still nothing is asked of the network.
 *
 * @module features/demo/demoBoot
 */

import {localIso} from '$lib/utils/dateOnly';
import {createDemoBackend, type DemoLogLine, type DemoManifest} from './demoBackend';
import {lagMs, lateDate} from './demoClock';
import {DEMO_NOTICE_EVENT, type DemoNotices} from './demoNotice';

interface DemoGlobals {
    __LF_DEMO_MANIFEST__?: DemoManifest;
    /** What the bar says (`demoNotice.ts`), and what the demo answered, for the check that nothing was asked in vain. */
    __lfDemo: DemoNotices & {recordedOn: string; clockLagDays: number; log: DemoLogLine[]};
    Date: DateConstructor;
    fetch: typeof fetch;
    XMLHttpRequest: unknown;
}

const page = globalThis as unknown as DemoGlobals;
const RealDate = page.Date;
const visitorToday = localIso(new RealDate());
const manifest = page.__LF_DEMO_MANIFEST__ ?? {recordedOn: visitorToday, periods: [], answers: {}};

/** As the app reads it (`$lib/api/zodios-client`). */
function language(): string {
    try {
        return localStorage.getItem('librefolio-locale') || 'en';
    } catch {
        return 'en';
    }
}

const backend = createDemoBackend({
    manifest,
    visitorToday,
    origin: location.origin,
    nativeFetch: page.fetch.bind(globalThis),
    filesPath: '/demo/answers/',
    language,
    onNotice: (detail) => dispatchEvent(new CustomEvent(DEMO_NOTICE_EVENT, {detail})),
});

page.Date = lateDate(RealDate, lagMs(RealDate, backend.clockLagDays));
page.fetch = backend.fetch;
// Axios asks through XMLHttpRequest when there is one, and through `fetch` when there is not.
page.XMLHttpRequest = undefined;
// The app's service worker would stay on the demo's site after the visit.
if ('serviceWorker' in navigator) navigator.serviceWorker.register = () => new Promise(() => {});
// A demo is not installed: the browser's offer stops here, before the app keeps it for its own button.
addEventListener('beforeinstallprompt', (offer) => {
    offer.preventDefault();
    offer.stopImmediatePropagation();
});
// The browser follows a link by itself, without `fetch`: one to the API is a file to download, and there is none. The app
// clicks the ones it makes too. Before the app's own listeners, or its router would take the click.
function stopDownload(click: Event): void {
    const link = click.composedPath().find((node) => node instanceof Element && node.matches('a[href], area[href]'));
    if (!link) return;
    const {origin, pathname} = new URL((link as HTMLAnchorElement).href, location.href);
    if (origin !== location.origin || !pathname.startsWith('/api/')) return;
    click.preventDefault();
    click.stopImmediatePropagation();
    backend.board.tell({kind: 'download'});
}
for (const name of ['click', 'auxclick']) addEventListener(name, stopDownload, {capture: true});

page.__lfDemo = {
    get notice() {
        return backend.board.notice;
    },
    clearNotices: () => backend.board.clearNotices(),
    recordedOn: manifest.recordedOn,
    clockLagDays: backend.clockLagDays,
    log: backend.log,
};
