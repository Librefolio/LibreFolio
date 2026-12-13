# 🎯 The Element Picker {: #element-picker }

The designer points at an element in an app tab, and the Lab shows what sets each of its colours in the code. Two ways
to change one follow:

- **Edit the source**: the shared variable, class value or rule. Every element that uses it changes, so the designer
  can tour the app and see the effect on the rest.
- **Specialise here**: this component only. The shared source stays as it is, and the export tells an agent where to
  bind a new variable.

The app tab reports facts (computed colours, the declarations proved to set them, test ids, CSS) without the
catalogue; the Lab tab matches them with the catalogue ([The Element Tab](element-tab.md)).

---

## 🔀 The Two-Tab Flow {: #two-tab-flow }

The Lab runs in one tab or window, the app in another. They talk through `localStorage`, the channel the colour state
uses, with two keys of their own (`pick.ts`):

| Key | Content |
|:--|:--|
| `lf-designer-lab/pick` | The last message: `start` (the Lab asks the app tabs to pick), `cancel`, or `result` (an app tab reports the element it picked, with its facts). Each has an `id` and a time `at` |
| `lf-designer-lab/seen` | Written by the Lab page when it mounts: this browser has opened the Lab |

```mermaid
sequenceDiagram
    participant Lab as Lab tab
    participant App as App tab
    Lab->>App: start (id)
    Note over App: veil, frame, label
    App->>Lab: result (id, facts)
    Note over Lab: opens the Element tab
    App-->>Lab: cancel (Esc)
```

1. **Point at an element** writes a `start` with a new id. Every app tab of the origin gets the `storage` event, loads
   the picker chunk and enters picking mode. A `start` younger than five minutes (`PICK_FRESH_MS`) is pending: a tab
   that loads or reloads meanwhile joins it; an older one is a forgotten request.
2. **Alt+Shift+D** in an app tab enters picking mode in that tab only, without a `start`. The client reads
   `event.code === 'KeyD'`, not `event.key`: on macOS, Alt+Shift+D types «Î». The listener exists only where
   `lf-designer-lab/seen` is set (tabs already open install it as soon as the Lab is opened in the same browser). It
   does nothing on the Lab page, with Ctrl or Cmd, or on a repeated key.
3. A click on an element writes a `result`. The Lab takes any result, from its own request or a shortcut, and opens the
   **Element** tab on it; every tab still picking leaves picking mode.
4. **Esc** in the picking tab writes a `cancel` for its request: the other tabs waiting for it leave picking mode, and
   the Lab, if it was waiting, shows «Picking cancelled».
5. **Cancel picking** in the Lab does the same from the other side, and so does leaving the Lab while it waits: it
   writes the `cancel` when it unmounts and on `pagehide` (tab closed, reloaded or left).

A `result` ends picking everywhere, a `cancel` ends the request it names, and removing the key ends any. A pick started
with the shortcut has its own id, so the Lab's `cancel` leaves it alone. When the Lab opens, it shows the last `result`
left in the key.

When a `result` arrives, the Lab replaces the previous pick, opens the **Element** tab, closes an editor left open on a
specialisation of the previous pick, and switches **Editing** to the theme the element was picked in (a dark-remap
override shows only there), unless it is **both**.

---

## 🕸️ Picking Mode

`picker/overlay.ts`, in the app tab:

- **A veil** (`data-testid="lf-lab-pick-veil"`): a transparent `<div>` fixed over the whole window, at the top of the
  z-index range, with a crosshair cursor. It takes every pointer event, so the element below is never hovered and the
  picker reads its resting colours. The app opens no `<dialog>` with `showModal()` and no popover, so nothing of the
  app's covers the veil from the top layer.
- **A frame and a label** follow the element under the pointer, once per animation frame: the frame outlines its box,
  the label names its tag and nearest test id (`div · tx-table`). The element is the first one
  `document.elementsFromPoint()` returns outside the Lab's own nodes; a shape inside a lucide icon stands for the
  icon's `<svg>`.
- **Events** (pointer, mouse, touch, clicks, `contextmenu`, keys) are stopped at `window` in the capture phase
  (`preventDefault()` and `stopImmediatePropagation()`): no app handler runs. Combinations with Ctrl or Cmd pass
  through, so browser shortcuts keep working. The wheel is replayed by hand on the scrollable container under the
  pointer, or the page: over the veil, the browser would scroll the page alone.
- **Inline styles only.** The veil, frame and label carry inline styles and `data-lf-lab-own`: L2 never rewrites them,
  and the picker skips them.
- A main-button click describes the element (`describeElement()`), writes the `result` and leaves picking mode. If the
  description fails, the tab logs the error and writes a `cancel` instead.

---

## 🔬 Finding What Sets a Colour {: #describe }

`picker/describe.ts` runs in the app tab. For each colour the designer sees on the element, it reports the computed
value and the declaration that sets it: **proved**, not guessed from selectors.

**The colours read** (`analyseAll()`):

| Property | When |
|:--|:--|
| `color` | Always. It is inherited: the search walks up the ancestors (below) |
| `background-color`, `background-image` | The background the designer sees: the element's, or that of the first ancestor whose background is not transparent. `background-image` only when it holds colours, a gradient |
| `border-*-color` | Each visible side: width above 0, style not `none` or `hidden`. Four equal sides (same value, same winning declaration) merge into one `border-color` |
| `outline-color` | A visible outline |
| `text-decoration-color` | Any text decoration |
| `fill`, `stroke` | SVG elements, unless `none` |
| `box-shadow` | A shadow with colours |

**The candidates.** `collectRules()` walks every readable stylesheet but the Lab's own, and keeps the style rules that
declare a colour property, each with its cascade layer (`utilities`; nested layers dotted), the conditions around it and
its stylesheet. It enters an `@media` or `@supports` block only when its condition holds now, and gives a nested rule
an absolute selector (`&` stands for the parent). For a property, the candidates are:

- the declaration of every rule the element matches: the longhand, or a shorthand that sets it (`SHORTHANDS` in
  `cssProps.ts`: `background`, `border`, `border-top`, `border-color`, the logical `border-block-*` and
  `border-inline-*` forms…). With `var()` the CSSOM leaves the longhand empty, and only the shorthand holds the text;
- the rules that would match in a state the element is not in (`:hover`, `:focus`, `:focus-visible`, `:focus-within`,
  `:active`, found by stripping those pseudo-classes): listed so the designer sees them, never tried, never winners;
- the inline `style`;
- the presentation attribute of an SVG element (`fill="…"`, `stroke="…"`, `color="…"`).

Rules on pseudo-elements (`::before`, `::placeholder`…) are left out. Each candidate records its text as written,
before any Lab change (`originalValue()` of L2).

**The proof.** The candidates are sorted by an estimated cascade order: `!important` first; then inline styles, rules,
attributes; unlayered before layered for normal declarations, the reverse for `!important` ones; later in the document
first. The estimate ignores specificity: the proof settles it. `prove()` takes the candidates in that order:

1. it sets the property to a probe colour in the candidate's block, with the same priority: `rgb(1, 2, 3)` (or
   `0 0 0 1px rgb(1, 2, 3)` for a shadow, a gradient of it for an image);
2. it reads the computed value;
3. it puts the declaration back exactly, restoring the whole `cssText` of its block (or the attribute);
4. the first candidate whose probe changed the computed value is the one that sets it.

At most 12 candidates are tried per property. All the probing runs in one synchronous task inside
`withoutTransitions()`: a `<style data-lf-lab-own>` turns transitions off, and styles are flushed before and after, so
nothing is painted and no transition starts. The Lab's own specialisation sheet is disabled meanwhile, since it would
win every probe; the property is flagged «already specialised» when one of its rules applies.

**Up the tree.** `color`, `fill` and `stroke` are inherited. When the element declares none, or its winner is `inherit`
or `unset` (Tailwind's preflight writes `color: inherit` on buttons and inputs), or `currentColor` for `color`, the
search moves to the parent and further up. The property then records the depth, tag and nearest test id of the
declaring ancestor. A background seen through from an ancestor is recorded the same way.

A colour whose winner writes `currentColor`, or which equals `color` with no winner, is flagged: it follows the text
colour.

**Charts.** Inside an ECharts instance (`[_echarts_instance_]`), the facts add the chart: the selector of its component
(its nearest test id, else its CSS path), the colours of its option as the app wrote them (L3's changes undone, at most
40), and the colour of the shape under the pointer. That colour comes from zrender's hit test, not a documented
ECharts API: when it fails, the colour is unknown.

**What the app tab reports** (`PickedElement` in `types.ts`): the route (see [The Anchor](export.md#anchor)), the theme,
the test-id chain (nearest first, at most 8), the CSS path (positions included), the tag, the classes without Svelte's
scope class (reported apart), the component selector and, per property, the computed value, its colours, the depth, the
declarations with the winner first, and the specialisation selector. Never the element's text.
