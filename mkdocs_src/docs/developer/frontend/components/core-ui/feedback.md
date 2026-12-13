# 💬 Feedback & Notifications

Components for user notifications, contextual information, loading states, and tooltips.

---

## 🔔 ToastContainer {: #toastcontainer }

Global container for **toast notifications** (success, error, info, warning). Components never
mount it: they call the store `toasts` (`lib/stores/app/toastStore.svelte.ts`).

```ts
import {toasts} from '$lib/stores/app/toastStore.svelte';

toasts.success('Saved');
toasts.error('Sync failed', 20000); // custom duration in ms
```

- **Position**: stacked at the **top centre** of the viewport (`fixed top-4 left-1/2
  -translate-x-1/2`, `z-[9999]`), newest last, each sliding in from above.
- **Auto-dismiss** after a per-variant default — success and info 8 s, warning 10 s, error 15 s —
  or the `duration` passed to the call; a thin bar counts the time down. A duration of `0` keeps
  the toast until it is dismissed.
- **Dismiss**: the ✕ button (`toast-dismiss`), which stays the keyboard- and screen-reader path,
  or a swipe of at least 60 px left, right or up (pointer events: finger, pen and mouse).
- **Color-coded** by variant, with a matching icon; test ids `toast-{variant}`.
- The store also offers `show(variant, message, duration?)`, `dismiss(id)` and `clear()`; toasts
  are cleared when the signed-in account changes (client-session reset, e.g. logout).

### 🧼 HTML messages {: #toast-html }

A message may contain markup — flags, coloured badges, icons, links — and is rendered with
`{@html sanitizeHtml(message)}` (`lib/utils/core/sanitizeHtml.ts`, DOMPurify): the markup is kept,
event-handler attributes, `<script>` and `javascript:` URLs are dropped. Sanitising is the safety
net, not a licence: escape any user or provider text you put into a message with `escapeHtml`.

**Links** inside a toast work like normal links. A press that starts on a link (or a button) never
starts a swipe, so tapping it navigates instead of dragging the toast away. Build links to detail
pages with `entityDetailLinkHtml({kind: 'asset', id} | {kind: 'fx', slug}, label)`
(`lib/utils/core/entityLink.ts`): it accepts only those two routes and escapes the label.
`ToastContainer.test.ts` covers both contracts.

**Used by**: mounted once in the authenticated layout, `routes/(app)/+layout.svelte`.

---

## ℹ️ InfoBanner {: #infobanner }

An inline **banner** for contextual information or warnings (`ui/feedback/InfoBanner.svelte`).

- `variant`: `info` (default), `warning`, `error`, `success` — colours and default icon
  (`showIcon`, default `true`)
- Content from `message` or from the children; with `message`, the banner hides itself when the
  value is empty or `null`
- `dismissible` adds an ✕ that calls `ondismiss`
- `role="alert"` for `error`, `role="status"` otherwise; test id `info-banner-{variant}`
- Inline within page content (not a toast)

**Used by**: [BrokerModal](../features/brokers/modals.md) (validation errors), settings tabs, the
sync and import modals, `RegisterCard`.

---

## 🛡️ DataQualityBanner {: #dataqualitybanner }

The **unified data quality banner** for data warnings on the dashboard, the asset detail and the FX detail pages,
built on one standard model, `DataQualityIssue`.

See [DataQualityBanner Developer Manual](../../data-quality-banner/index.md) for full documentation.

**Modes**:

- `grouped` — dashboard: single container with all issues sorted by severity
- `flat` — detail pages: one banner per issue

**CTA**: actions are emitted via `onaction(action, target, issue)` — the component does not navigate or open modals directly.

**Used by**: Dashboard (`/dashboard`, through `PortfolioView` and `PortfolioBanners`), Asset detail (`/assets/:id`), FX
detail (`/fx/:pair`), the risk panels (`AssetSetRiskPanel`, `RiskPanelHeader`) and the lots analysis
(`LotDataQualityBanner`, `LotAnalysisFailedNotice`).

---

## ⏳ LoadingSpinner {: #loadingspinner }

A simple **animated spinner** for async loading states (`ui/feedback/LoadingSpinner.svelte`).

- `size`: `sm`, `md` (default), `lg` — the vertical padding around it
- `text` below the spinner, defaulting to the translated `common.loading`
- `role="status"`, `aria-live="polite"`

**Used by**: API calls, lazy-loaded content, search results.

---

## 💡 Tooltip {: #tooltip }

**Hover/tap tooltip** with automatic positioning (`ui/feedback/Tooltip.svelte`).

- Content: `text`, or `html` (rendered through `sanitizeHtml`); `math` renders inline `$…$` LaTeX
  with KaTeX
- Positions: `top` (default), `bottom`, `left`, `right` — flips when it would leave the viewport;
  the tooltip is moved to `document.body` and drawn with fixed positioning, so a modal's overflow
  or a parent's opacity never affects it
- The body is placed in the animation frame after it opens; until then it carries `data-placed="false"` and stays
  `visibility: hidden` (measurable, never hit by the pointer). Unplaced, it would sit in the top-left corner: a pointer
  passing there would enter it and cancel the pending hide. A test that needs the placed body waits for `toBeVisible`,
  or for `data-placed="true"`
- Plain hover opens after `showDelayMs` (default 500 ms), so crossing the page does not flash
  tooltips; a click, a tap or Enter/Space on the focused trigger opens it at once and pins it
- A pinned tooltip stays while the pointer is on the trigger or on the tooltip itself; it closes on
  a second click on the trigger, on a click outside, or 30 s after contact ends
- Escape closes an open tooltip. One Escape closes one layer: a tooltip pinned by its own trigger (a click, a tap,
  Enter) stops the key, so the dialog around it stays open; one opened by a rest or a focus, or pinned by the click of
  an `interactiveChild`'s action, lets the key go on
- `interactiveChild`: when the child is itself a button or a link, the wrapper does not add its own
  `role="button"` and tab stop
- **Screen reader, the name** (plain mode, where the wrapper is the button): `label` is the trigger's name, for a
  trigger whose content has none, an icon. Say what it is about, with `common.aboutLabel` («About {label}») beside a
  field label or a short word for a status sign (`common.note`, `common.warning`, `common.error`), never the help itself
- **Screen reader, the description**: the help is the description, closed or open: plain text, HTML reduced to its
  text, a formula read as its MathML. A trigger with words keeps them as its name
- A hand-built help button (`interactiveChild`) names itself and describes itself with `use:describedBy={help}`
  (`ui/feedback/describedBy.ts`): the same mechanism as the plain wrapper and `pressable`, a hidden text in `body`
  listed in `aria-describedby` beside the caller's own ids. Never the whole help as `aria-label`
- `openOnFocus` (off by default): the tooltip opens at once when the keyboard brings the focus inside the trigger, and
  closes when it leaves; a focus given by a click does not open it. For an icon whose name is its tooltip (the compact
  selection bar of a section head)
- `showIf(trigger)` (absent by default): asked at the moment of opening, by every path; `false` opens nothing. The
  selection bar uses it to name an action only while its word is hidden
- `anchor` (absent by default): an element to place the tooltip against, instead of the trigger. The tooltip goes beside
  it (the asked side, then the other), level with the trigger; with no room on either side, above it, else below it, so
  it never covers the anchor
- The row menu passes itself as `anchor`: the reason of a disabled item never hides the other items, even on a phone

**Used by**: Toolbar buttons, icon-only buttons, info badges, `DocsLink`.

---

## 🔎 ExplainLabel {: #explainlabel }

A **text that explains** (`ui/feedback/ExplainLabel.svelte`): the label itself is the trigger, in place of an ⓘ beside
it. It is a button that only explains (`pressable` with `explainOnly`), with a dotted line under the text. It is never in
a table head, where `DataTableColumnHeader` does the same job.

- `text` is the visible label and its name; `help` the explanation, shown in the bubble and read as the description
  (`math` for inline `$…$` LaTeX, which a screen reader hears as its MathML, never as TeX)
- A resting mouse opens it, a click pins it, a second click closes it; a tap opens and closes it at the release, a finger
  that moves more than 10 px opens nothing; Enter and Space toggle it, Escape closes it (one layer, as the Tooltip)
- `guideHref`: «Guide ↗» ends the bubble, and a long press or Shift+Enter opens the guide (`aria-keyshortcuts`)
- `name`: the word for a symbol or a figure («12↓» → «Downloaded: 12»): the screen reader's name, and the bubble's first
  line. Without it the bubble names the label only when the label is not all in view
- `truncate`: one line cut with an ellipsis, for a narrow cell or a legend; the cut is measured when the bubble opens.
  Without it the text wraps and the dotted line follows every line
- The button ratchet counts its `<button>` as an exception: a control with no action of its own

**Used by**:

- the About tab, the cost basis of a transaction, the import's fields to complete
- the scheduled investment (interest type and day count, with their guide), the sync result («12↓», «3Δ»)
- a broker's operating profile and lot custody, the signal legend and parameters, the risk lab's benchmark
- the asset window («Active», «Benchmark», other identifiers): a switch keeps the label as its name through `labelledby`
- the button lab (`/button-lab`, «Texts that explain»)
