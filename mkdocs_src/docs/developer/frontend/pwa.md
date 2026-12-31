# 📱 PWA & Mobile Optimizations

LibreFolio is installable as a **Progressive Web App (PWA)**: a manifest, a minimal service worker for the offline
page, generated icons and an **Install App** button. This page documents the implementation.

---

## 🗂️ Key Files

| File | Purpose |
|------|---------|
| `frontend/src/app.html` | Viewport meta (no zoom, `viewport-fit`), manifest link, Apple meta tags, `apple-touch-icon` link, `theme-color`, early `beforeinstallprompt` capture, SW registration |
| `frontend/src/app.css` | Mobile CSS optimizations (overscroll, touch-action…) |
| `frontend/static/manifest.json` | PWA manifest (display, icons, colors) |
| `frontend/static/sw.js` | Service Worker (~70 lines, offline fallback only); line 2 is the `// build:` stamp |
| `frontend/static/offline.html` | Offline fallback page (static, inline styles and script, i18n, dark mode) |
| `frontend/static/icons/icon-{192,512}.png` | App icons, manifest purpose `any` (generated) |
| `frontend/static/icons/icon-maskable-{192,512}.png` | App icons, manifest purpose `maskable` (generated) |
| `frontend/static/icons/apple-touch-icon.png` | iOS home-screen icon, 180×180 (generated) |
| `frontend/src/lib/components/layout/HelpMenu.svelte` | Install button and platform detection |
| `dev.py` → `generate_pwa_icons()` | Icon generation from `logo_square.png` |
| `frontend/generated-icons.json` | Committed record of the source sha256 and recipe each generated icon set was drawn from: an icon set is redrawn only when it does not match |
| `dev.py` → `stamp_service_worker()` | Writes the `// build:` stamp of `sw.js` from `offline.html`, and only when the stamp changes; run by every docs build and by `./dev.py front build` |
| `backend/test_scripts/test_utilities/test_pwa_assets.py` | Gate: icons, manifest icon entries, `apple-touch-icon` link, `sw.js` stamp, and how `stamp_service_worker()` and `./dev.py front build` stamp it |

---

## 📐 Mobile CSS {: #mobile-css }

Applied globally via `app.css` (excerpt):

```css
html {
    overscroll-behavior-x: none;          /* Disable swipe-back on Android */
    scrollbar-gutter: stable;             /* A modal's scroll lock never shifts the layout */
}

body {
    overscroll-behavior: contain;          /* No pull-to-refresh */
    -webkit-tap-highlight-color: transparent; /* No blue flash on tap */
}

/* Prevent iOS auto-zoom on input focus; dense toolbar inputs opt out with .zoom-guard-exempt */
@media (max-width: 768px) {
    input:not(.zoom-guard-exempt),
    select:not(.zoom-guard-exempt),
    textarea:not(.zoom-guard-exempt) {
        font-size: 16px !important;
    }
}

/* Disable double-tap zoom on interactive elements */
a, button, input, select, textarea, [role='button'] {
    touch-action: manipulation;
}

/* iOS standalone mode: content below the status bar / notch */
.safe-top {
    padding-top: env(safe-area-inset-top, 0px);
}
```

The other global classes are listed in [Styling → Utility Classes](styling.md#utility-classes).

The viewport meta in `app.html`:
```html
<meta content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no, viewport-fit=cover" name="viewport" />
```

---

## 📄 PWA Manifest

Excerpt of `frontend/static/manifest.json` (`description`, `start_url`, `scope` and `orientation` left out):

```json
{
    "name": "LibreFolio",
    "short_name": "LibreFolio",
    "display": "standalone",
    "theme_color": "#1b4334",
    "background_color": "#f5f4ef",
    "icons": [
        { "src": "/icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any" },
        { "src": "/icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any" },
        { "src": "/icons/icon-maskable-192.png", "sizes": "192x192", "type": "image/png", "purpose": "maskable" },
        { "src": "/icons/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable" }
    ]
}
```

One entry per purpose and size, each naming its own file: no file serves both `any` and `maskable`.

---

## 🎨 Splash and Theme Colours {: #splash-and-theme-colours }

| Surface | Colour | Set by |
|---------|--------|--------|
| Android splash screen | Beige `#f5f4ef`, with the app icon | Manifest `background_color` |
| Title bar of the installed app | `#1b4334` (the sidebar's green), in both themes | Manifest `theme_color`, and the `<meta name="theme-color">` of `app.html` and `offline.html` (their theme scripts set the same value in light and dark; `src/themeColorMeta.gate.test.ts` reads the three copies) |
| iOS status bar | Translucent, over the page | `apple-mobile-web-app-status-bar-style: black-translucent`; `.safe-top` pads content below it |
| In-app loading splash (`#app-splash`) | `#f3f5f3` in light mode, `#0d1110` in dark mode (`--lf-surface-page`, copied from `tokens.css`) | Inline in `app.html`: the logo on a white tile and a spinner, faded out and removed by `routes/+layout.svelte` once the translations are loaded |

The iOS home-screen icon is `apple-touch-icon.png` (180×180), linked from `app.html`.

---

## 🖼️ Icon Generation {: #icon-generation }

`dev.py` → `generate_pwa_icons()` draws five icons with PIL from `frontend/static/logo_square.png` (944×944 RGBA) into `frontend/static/icons/`:

| File | Manifest purpose | Background | Logo |
|------|------------------|------------|------|
| `icon-192.png`, `icon-512.png` | `any` | White | Side = size / 1.24, a margin of ~12 % of the logo per side |
| `icon-maskable-192.png`, `icon-maskable-512.png` | `maskable` | Splash beige `#f5f4ef` (the manifest `background_color`) | Scaled so its farthest pixel sits at 0.37 × size from the centre |
| `apple-touch-icon.png` (180×180) | — (linked from `app.html`) | White | As the `any` icons |

Every icon is saved as opaque RGB, with no alpha channel. The logo is resized premultiplied (`RGBa`), so its transparent black pixels do not bleed a dark fringe into its edge, then laid on the background with `Image.alpha_composite`.

**When it runs**: inside `copy_docs_assets()`, right before `stamp_service_worker()`, on `./dev.py mkdocs build`,
`serve` and `deploy`, and when `./dev.py server` or `./dev.py docker build` rebuilds a stale docs site.
`./dev.py front build` does not run it, though it does stamp `sw.js`.

**After changing `logo_square.png`**: run `./dev.py mkdocs build` and commit the regenerated icons (also mirrored
into `mkdocs_src/docs/static/icons/`) together with `frontend/generated-icons.json`, which records the sha256 of the
logo they were drawn from.

**When it redraws**: only when an icon is missing or when that hash, or `PWA_ICONS_RECIPE` in `dev.py`, does not match
the record. Pillow does not write the same PNG bytes on every platform, so the decision never looks at the PNGs. A
change to the drawing code must therefore bump `PWA_ICONS_RECIPE`, or nothing is regenerated.

!!! note "Icons and the splash screen"

    - **Maskable safe zone**: a launcher crops a `maskable` icon to its own shape (circle, squircle…), and only a centred circle of radius 0.40 × size is sure to survive. The logo reaches 0.37 × size, about 0.38 with its antialiased edge, so the crop never bites into it. An `any` icon is shown whole instead, which is why each purpose has its own files.
    - **Beige**: the maskable icons are beige to the edges because `#f5f4ef` is the colour of the Android splash screen (`background_color`), so the cropped icon meets it without a seam. Change both or neither.
    - **Opacity**: Android's splash screen and iOS paint transparent pixels black, so every icon is opaque RGB — no alpha channel and no `tRNS` colour key. That keeps black corners off the Android splash and the iPhone home-screen icon.

### 🔖 The service-worker stamp {: #sw-stamp }

- `stamp_service_worker()` writes `// build: <md5(offline.html)[:8]>` as line 2 of `sw.js`. Any byte change in
  `sw.js` makes browsers update the worker, so every `offline.html` edit must be restamped (see
  [Updating the Offline Page](#updating-the-offline-page)).
- It writes `sw.js` only when the stamp changes. `check_frontend_needs_build()` watches `frontend/static/`, so a
  rewrite at every docs build would cost a frontend rebuild for nothing.
- It runs with every docs build (`copy_docs_assets()`) and with `./dev.py front build`, before the npm build, so a
  build always ships the stamp of the `offline.html` it copies.

### 🧪 The gate

`backend/test_scripts/test_utilities/test_pwa_assets.py` is a pure pytest module; run it with
`./dev.py test utils pwa-assets`. On the committed files it checks:

- the icons are opaque RGB at their exact sizes, and the maskable logo stays inside 0.40 × size on the beige;
- the manifest has the four icon entries, and `app.html` links the 180×180 `apple-touch-icon.png`;
- the stamp equals `md5(offline.html)[:8]`.

On copies of `sw.js` and `offline.html` under `tmp_path` it runs the stamping: stamping twice leaves `sw.js`
untouched, an edited page is restamped on line 2 with the rest of `sw.js` kept, a missing `sw.js` or `offline.html`
writes nothing, and `./dev.py front build` stamps before its build command, debug or production.

---

## 📲 Install Button Logic

The `HelpMenu.svelte` component handles three platform scenarios.

### 🤖 1. Chrome/Edge/Android (`beforeinstallprompt`)

```
app.html (early) → captures event on window.__pwaInstallPrompt
     ↓
HelpMenu onMount → reads window.__pwaInstallPrompt as fallback
     ↓
User clicks "Install App" → calls deferredPrompt.prompt()
     ↓
Chrome shows its native install dialog
```

!!! warning "Race Condition"

    `beforeinstallprompt` can fire BEFORE Svelte components mount. That's why we capture it early in `app.html` on `window.__pwaInstallPrompt`, then read it in `onMount`.

Both listeners (the early one in `app.html` and the one `HelpMenu.svelte` adds in `onMount`) call
`e.preventDefault()`, so the browser keeps the event instead of showing its automatic install
prompt (Chrome's mini-infobar on Android); the app calls `prompt()` only from **Install App**.
A captured prompt is used once (`deferredPrompt = null` afterwards), and an accepted one hides the
button (`isStandalone = true`).

### 🍏 2. iOS (Safari only)

- Detected via user agent: `/iPad|iPhone|iPod/` or `MacIntel + maxTouchPoints > 1`
- Shows localized instructions: "Tap Share → Add to Home Screen"
- No programmatic install possible on iOS

### 🖥️ 3. Desktop Fallback

- If `deferredPrompt` not captured (e.g. Firefox, or event missed)
- Shows hint: "Look for ⊕ in address bar"
- On Android (`/Android/` in the user agent) the same fallback shows `help.installAppAndroid`
  instead: *HTTPS required for install. Use Chrome menu ⋮ → "Add to Home Screen" as shortcut* —
  typically on a plain-HTTP LAN address

### 🔍 Standalone Detection

```typescript
isStandalone = window.matchMedia('(display-mode: standalone)').matches
    || (window.navigator as any).standalone === true; // iOS property
```

When `isStandalone === true`, the Install button is hidden entirely.

---

## 📴 Service Worker (Offline Fallback)

LibreFolio uses a **minimal Service Worker** for offline fallback only — it does **NOT** cache app assets.

### ⚙️ How It Works

```
User opens PWA → browser checks sw.js for updates (byte-diff)
     ↓
SW install event → pre-caches /offline.html (~24 KB)
     ↓
User navigates → SW intercepts (mode === 'navigate')
     ↓
the server answers → its response, as it is (no caching)
fetch(request) fails, a proxy answers for a server that is off,
or nobody answers within 15 s → serve cached /offline.html
```

**A proxy answers for the server** means a `502`, `503` or `504` with no `Content-Type`, the empty answer of a proxy whose
server is off. The app names the type of every page it answers, so its own `503` («Frontend not built») is shown.

**The 15 seconds** (`PAGE_WAIT_MS`) end at the first bytes of the answer, and nothing is aborted: a long page or a large
file goes on for as long as it needs. A page opened again while its first request still hangs asks with
`cache: 'no-store'`: in the browser's cache a second request for one address queues behind the first, and the page would
not come back with the server.

**An address under `/api/` opened as a page** (the return from a sign-in provider, a file's download) shows the offline
page only when `fetch` fails: that page opens its address again by itself, and these must not be opened twice.

### 🧭 Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| No app caching | Updates are instant — no stale cache issues |
| Only `navigate` intercept | API calls, CSS, JS pass through untouched |
| `skipWaiting()` + `clients.claim()` | New SW activates immediately |
| `// build:` stamp in `sw.js` (fixed cache name `offline-fallback`) | Editing `offline.html` changes `sw.js`, so clients install the new SW, which re-fetches the page |
| The request of the browser passed on untouched | A `signal` or any other option would turn its mode `navigate` into `same-origin` |
| Auto-retry (10s interval) | Page reloads automatically when server returns |

### 🌐 Offline Page Features

- Inline CSS and script; the only external resource it loads is `/lf-flags.css` (the flag font
  face, see [Fonts](styling.md#fonts)), which the service worker does not pre-cache
- Dark mode from the app's stored theme (`librefolio-theme`), falling back to
  `prefers-color-scheme`, with its own theme toggle
- i18n: detects `navigator.language` → EN/IT/FR/ES, with a language menu
- Auto-retry: pings server every 10s, reloads on success; a ping that still hangs is aborted before the next one
- Same animated background as the login page, and a toolbar with Buy Me a Coffee, theme,
  language and a link to the online documentation

### ✏️ Updating the Offline Page {: #updating-the-offline-page }

1. Edit `frontend/static/offline.html`. Keep its event handlers in its script (`addEventListener`), never an inline `onclick`: the managed profile's report-only policy allows the page's script by its hash, and no hash covers an inline handler (see [Frame Protection and the Report-Only Policy](../architecture/security/response-headers.md#managed-headers))
2. Restamp `sw.js` with `./dev.py mkdocs build` or `./dev.py front build`, which both run `stamp_service_worker()`
3. Commit `sw.js` together with the page: the gate `test_pwa_assets.py` fails while the stamp and the page disagree
4. Deploy — browser auto-updates SW on next PWA open

### 🍎 iOS Notes

- Service Workers supported since iOS 11.3 (2018)
- Cache eviction possible after 7 days of non-use — irrelevant here (1 file, re-cached on next visit)
- All iOS browsers use WebKit → same SW behavior everywhere

---

## 🔒 HTTP vs HTTPS Behavior

| Feature | HTTPS | HTTP localhost | HTTP LAN |
|---------|-------|---------------|----------|
| Manifest loaded | ✅ | ✅ | ✅ |
| Service Worker (offline page) | ✅ | ✅ | ❌ |
| `beforeinstallprompt` | ✅ | ✅ | ❌ |
| Browser's own automatic install banner | ❌ suppressed by `preventDefault()` | ❌ suppressed by `preventDefault()` | ❌ no event |
| Native install dialog from **Install App** (`prompt()`) | ✅ | ✅ | ❌ a hint instead |
| Manual "Add to Home" | ✅ | ✅ | ✅ (Android) |
| iOS Add to Home | ✅ | ✅ | ✅ |

Service workers and the install prompt need a **secure context**: HTTPS, or `localhost`. On a
plain-HTTP LAN address the browser exposes no `navigator.serviceWorker`, so `app.html` skips the
registration and there is no offline page.

---

## 🔄 Updating the PWA

Updates flow automatically:

1. Admin updates Docker container (new `sw.js` and/or app code)
2. User reopens the installed PWA
3. Browser detects `sw.js` changed (byte-diff) → installs new SW
4. New SW activates → pre-caches updated `offline.html`
5. App loads fresh assets from server (no caching layer)

No manual "update app" action is needed.

---

## 🔮 Not Implemented: Share Target (File Receiving)

The [Web Share Target API](https://developer.mozilla.org/en-US/docs/Web/Manifest/share_target) would let LibreFolio
appear in the OS "Share" menu when sharing files (e.g., broker CSV exports). It needs a Service Worker (to handle the
POST request) and HTTPS, and works on Android Chrome but not on iOS (Apple does not support `share_target`).

**iOS Alternative**: iOS Shortcuts automation — a Shortcut that accepts files from the Share Sheet and posts them to the broker-report upload endpoint, `POST /api/v1/brokers/import/upload` (multipart: `file`, `broker_id`), with an authenticated session.
