/**
 * The first script of the static demo, before the app's own: it puts the late clock, the stand-in backend and the edges with
 * the browser (`demoEdges.ts`) in place, and stops two clicks: a link to a file the site does not have, and the button to sign out.
 *
 * `frontend/scripts/demo/build.mjs` bundles it into a classic script. The one before it, `/demo/manifest.js`, comes with
 * the recording and sets `globalThis.__LF_DEMO_MANIFEST__`: the clock must be right before any other line runs, so nothing
 * here waits. Without a recording every question is «not available», and still nothing is asked of the network.
 *
 * @module features/demo/demoBoot
 */

import {localIso} from '$lib/utils/dateOnly';
import {readStorage} from '$lib/utils/storedValue';
import {createDemoBackend, type DemoLogLine, type DemoManifest} from './demoBackend';
import {lagMs, lateDate} from './demoClock';
import {siteFetch, translateEdges} from './demoEdges';
import {DEMO_NOTICE_EVENT, type DemoNotices} from './demoNotice';
import {speaks} from './demoWords';

interface DemoGlobals {
    __LF_DEMO_MANIFEST__?: DemoManifest;
    /** What the bar says (`demoNotice.ts`), and what the demo answered, for the check that nothing was asked in vain. */
    __lfDemo: DemoNotices & {recordedOn: string; clockLagDays: number; log: DemoLogLine[]};
    Date: DateConstructor;
    fetch: typeof fetch;
    XMLHttpRequest: unknown;
}

const page = globalThis as unknown as DemoGlobals;
/** The site this tab was read again for. */
const READ_AGAIN = 'lf-demo-read-again';
const RealDate = page.Date;
const visitorToday = localIso(new RealDate());
const manifest = page.__LF_DEMO_MANIFEST__ ?? {recordedOn: visitorToday, periods: [], answers: {}};

/**
 * The language the app shows itself in, chosen as `getInitialLocale` of `$lib/i18n` does: the one kept, the browser's,
 * English. Nobody signs in to the demo, so on a first visit none is kept.
 */
function language(): string {
    const kept = readStorage('librefolio-locale');
    if (kept !== null && speaks(kept)) return kept;
    const [own = ''] = (navigator.language ?? '').split('-');
    return speaks(own) ? own : 'en';
}

/**
 * A tab left open, or a page the browser kept, while the site was published again: read again, it names the files there
 * are. Once for each site, known by the address of its manifest: one that lacks a file of its own would never stop.
 */
function readAgain(): void {
    const site = document.querySelector('script[src*="/demo/manifest.js"]')?.getAttribute('src') ?? '';
    try {
        if (sessionStorage.getItem(READ_AGAIN) === site) return;
        sessionStorage.setItem(READ_AGAIN, site);
    } catch {
        // Without a memory of the first time there would be no last one.
        return;
    }
    location.reload();
}

const backend = createDemoBackend({
    manifest,
    visitorToday,
    origin: location.origin,
    nativeFetch: siteFetch(page.fetch.bind(globalThis)),
    filesPath: '/demo/answers/',
    language,
    onNotice: (detail) => dispatchEvent(new CustomEvent(DEMO_NOTICE_EVENT, {detail})),
    onFileGone: readAgain,
});

translateEdges();
page.Date = lateDate(RealDate, lagMs(RealDate, backend.clockLagDays), manifest.recordedOn);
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
const clicked = (click: Event, what: string) => click.composedPath().find((node) => node instanceof Element && node.matches(what));
function stop(click: Event, kind: 'download' | 'signed_in'): void {
    click.preventDefault();
    click.stopImmediatePropagation();
    backend.board.tell({kind});
}
// The browser follows a link by itself, without `fetch`: one to the API is a file to download, and there is none. The app
// clicks the ones it makes too. Before the app's own listeners, or its router would take the click.
function stopDownload(click: Event): void {
    const link = clicked(click, 'a[href], area[href]');
    if (!link) return;
    const {origin, pathname} = new URL((link as HTMLAnchorElement).href, location.href);
    if (origin === location.origin && pathname.startsWith('/api/')) stop(click, 'download');
}
for (const name of ['click', 'auxclick']) addEventListener(name, stopDownload, {capture: true});
// The menu's button to sign out: there is no sign-in to leave. Refused by the stand-in, the app would say «try again» in red
// beside the bar, which already says it.
addEventListener(
    'click',
    (click) => {
        if (clicked(click, '[data-testid="logout-button"]')) stop(click, 'signed_in');
    },
    {capture: true},
);

page.__lfDemo = {
    get notice() {
        return backend.board.notice;
    },
    clearNotices: () => backend.board.clearNotices(),
    recordedOn: manifest.recordedOn,
    clockLagDays: backend.clockLagDays,
    log: backend.log,
};
