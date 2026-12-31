// LibreFolio Service Worker — offline fallback only (no app caching)
// build: f90b4113
const CACHE_NAME = 'offline-fallback';
const OFFLINE_URL = '/offline.html';
// How long the opening of a page waits for the server. A server that a proxy wakes up answers well before.
const PAGE_WAIT_MS = 15000;
// What a proxy answers in place of a server that is off
const PROXY_ERRORS = [502, 503, 504];
// The requests that still hang after the wait
const hanging = new Set();

self.addEventListener('install', (event) => {
    event.waitUntil(
        caches.open(CACHE_NAME).then((cache) =>
            // Always fetch fresh copy (bypass HTTP cache) on SW install
            cache.add(new Request(OFFLINE_URL, { cache: 'reload' }))
        )
    );
    self.skipWaiting();
});

self.addEventListener('activate', (event) => {
    event.waitUntil(
        caches.keys().then((keys) =>
            Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
        )
    );
    self.clients.claim();
});

self.addEventListener('fetch', (event) => {
    if (event.request.mode !== 'navigate') return;
    event.respondWith(openPage(event.request));
});

// The page, or «Server Unreachable» when the network fails, a proxy answers for the server, or nobody answers in time.
// The clock ends at the answer's first bytes and aborts nothing: a long page or a large file goes on as long as it needs.
async function openPage(request) {
    // In the browser's cache a request queues behind one for the same address that still hangs, and the page would not
    // come back with the server: that one leaves the cache out, and asks by address (some browsers refuse a new request
    // made from the one of a page). Every other is the browser's own, untouched, a form's included.
    const queues = request.method === 'GET' && [...hanging].some((other) => other.url === request.url);
    const answer = queues ? fetch(request.url, { headers: request.headers, redirect: 'manual', cache: 'no-store' }) : fetch(request);
    // An address of the API opened as a page (the return from a sign-in provider, a download) only falls back when the
    // network fails: the offline page opens its address again by itself, and these must not be opened twice.
    const ofTheApi = new URL(request.url).pathname.startsWith('/api/');
    let clock;
    const tooLate = new Promise((resolve) => {
        if (!ofTheApi) clock = setTimeout(resolve, PAGE_WAIT_MS, null);
    });
    try {
        const response = await Promise.race([answer, tooLate]);
        if (response === null) {
            hanging.add(request);
            const ended = () => hanging.delete(request);
            answer.then(ended, ended);
        } else if (ofTheApi || !isOfAProxy(response)) {
            return response;
        }
    } catch {
        // The network failed
    } finally {
        clearTimeout(clock);
    }
    // The browser may have dropped the cache: then whatever the network says, as without a service worker
    return (await caches.match(OFFLINE_URL)) ?? answer;
}

// The app names the type of what it answers, a server with no frontend build included; a proxy with an empty body does not.
function isOfAProxy(response) {
    return PROXY_ERRORS.includes(response.status) && response.headers.get('Content-Type') === null;
}
