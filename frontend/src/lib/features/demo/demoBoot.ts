/**
 * The first script of the static demo, before the app's own: it puts the late clock and the stand-in backend in place.
 *
 * `frontend/scripts/demo/site.mjs` bundles it into a classic script and writes the manifest before it, as
 * `globalThis.__LF_DEMO_MANIFEST__`: the clock must be right before any other line runs, so nothing here waits.
 *
 * @module features/demo/demoBoot
 */

import {localIso} from '$lib/utils/dateOnly';
import {createDemoBackend, type DemoLogLine, type DemoManifest} from './demoBackend';
import {lagMs, lateDate} from './demoClock';
import type {DemoShift} from './demoCalendar';

interface DemoGlobals {
    __LF_DEMO_MANIFEST__: DemoManifest;
    /** What the demo answered, for the check that nothing was asked in vain. */
    __lfDemo: {shift: DemoShift; log: DemoLogLine[]};
    Date: DateConstructor;
    fetch: typeof fetch;
    XMLHttpRequest: unknown;
}

const page = globalThis as unknown as DemoGlobals;
const RealDate = page.Date;
const backend = createDemoBackend({
    manifest: page.__LF_DEMO_MANIFEST__,
    visitorToday: localIso(new RealDate()),
    origin: location.origin,
    nativeFetch: page.fetch.bind(globalThis),
    filesPath: '/demo/answers/',
});

page.Date = lateDate(RealDate, lagMs(RealDate, backend.shift.clockLagDays));
page.fetch = backend.fetch;
// Axios asks through XMLHttpRequest when there is one, and through `fetch` when there is not.
page.XMLHttpRequest = undefined;
// The app's service worker would stay on the demo's site after the visit.
if ('serviceWorker' in navigator) navigator.serviceWorker.register = () => new Promise(() => {});
page.__lfDemo = {shift: backend.shift, log: backend.log};
