# 🎛️ Live Preview Engines

Every app tab of a debug build loads a small client. When the Lab writes a state with an effect, the client loads the
engines, which repaint the page: L1 for variables, L2 for stylesheet colours, L3 for charts, plus the specialisation
rules, the chart categories ([own page](chart-categories.md)) and the colour-vision filter.

| Engine | File | What it acts on |
|:--|:--|:--|
| L1 | `engine/vars.ts` | Custom properties inherited by the page |
| L2 | `engine/stylesheets.ts` | Colours written in loaded stylesheet rules |
| L3 | `engine/charts.ts` | ECharts options |
| Specialisations | `engine/anchors.ts` | One property of one component |
| Categories | `engine/categories.ts` | The fixed colours of chart categories |
| Colour vision | `engine/cvd.ts` | A filter on `<html>` |

Paths are under `frontend/src/lib/dev/designer-lab/`. Which change goes to which engine: [Change Layers](layers-and-limits.md#change-layers).

---

## 🔄 The Client

`client.ts`, with `store.ts` and `pick.ts`, is all of the Lab an app page loads. `start()` is idempotent: it publishes
`window.__lfDesignerLab`, adds one `storage` listener, then reads the three keys once, as if each had just changed.
The listener follows them (`null`, which `localStorage.clear()` sends, counts for the first two):

| Key | What the client does |
|:--|:--|
| `lf-designer-lab/v1`, the state | While no engine is loaded, stop unless the state has an effect (not suspended, with a change or a colour-vision mode); otherwise import `engine/` once and call `applyState(state)` |
| `lf-designer-lab/pick`, the picker's messages | While no picker is loaded, stop unless a `start` is pending; otherwise import `picker/overlay.ts` once and let it follow the message. The Lab's own page never picks |
| `lf-designer-lab/seen` | Install the Alt+Shift+D shortcut ([The Two-Tab Flow](element-picker.md#two-tab-flow)) |

A tab gets no `storage` event for its own writes, so the Lab page calls `applyNow()` after writing the state. Nothing
else runs while idle: no `BroadcastChannel`, no observer, no keyboard listener where the Lab was never opened.

The engine adds its observers (theme switches on `<html>`, late stylesheets in `<head>`) only while a state is
active. `applyState(null)`, or a suspended state, undoes everything and leaves the module loaded but idle.

---

## 💾 The Shared State

`store.ts` keeps one JSON document in `localStorage['lf-designer-lab/v1']`, schema `lf-designer-lab-state/1`. A state
with another schema is ignored.

| Field | Content |
|:--|:--|
| `changes` | The changes, in the order they were first made |
| `suspended` | Show the original colours without losing the changes |
| `cvd` | Colour-vision simulation: `none`, `protanopia`, `deuteranopia`, `tritanopia`, `achromatopsia` |
| `notes`, `author` | The general note and its author, both exported |
| `variants`, `activeVariant` | Named snapshots of `changes`, for A/B comparison |
| `updatedAt` | Time of the last write |

A change carries:

| Field | Content |
|:--|:--|
| `id` | `<layer>:<target>@<scope>`, plus `#<literal id>` when restricted to one stylesheet occurrence; `element:<property>[:<colour key>]@<scope>~<selector>` for a specialisation |
| `layer`, `target` | The [change layer](layers-and-limits.md#change-layers); a variable name, a colour key, a chart category (`sector:Technology`) or a specialisation's selector |
| `scope` | `light`, `dark` or `both` |
| `from`, `to` | Any CSS colour, `var(--x)` included |
| `alphaVariants` | Whether translucent writings change too (default `true`) |
| `occurrence`, `match` | A single stylesheet occurrence |
| `property`, `colorKey` | A specialisation |
| `anchor` | The picked element the change was decided on: on every `element` change, context on the others |
| `note`, `shots` | The designer's note and gallery screen codes |

`isSafeCssValue()` refuses a `to` longer than 200 characters or holding a semicolon, a brace, an angle bracket, a
quote, a backtick, a backslash or a comment opener, so a typo cannot break out of a style rule. `isSafeSelector()`
guards a specialisation's selector the same way: at most 600 characters on one line, no brace, semicolon, `<` or
comment opener.

---

## 🎛️ L1 — CSS Variables {: #l1-css-variables }

`engine/vars.ts` writes one `<style id="lf-designer-lab-vars">` in `<head>`, one rule per `css-var` change. The
selector (`VAR_SELECTOR`) carries the scope and names, besides `<html>`, the `.light` or `.dark` subtrees, where the
token blocks of `tokens.css` define the [colour roles](catalogue.md#colour-roles):

```css
/* example values — scope both, light, dark */
html, .light, .dark { --color-emerald-600: oklch(62% 0.13 160) !important; }
html:not(.dark), .light { --theme-text-muted: #5b6370 !important; }
html.dark, .dark { --theme-text-muted: #a3adbd !important; }
```

An `!important` declaration beats every normal one, inside `@layer theme` or not, so everything that reads the
variable follows at once:

- Tailwind classes, which read the palette at runtime (`.text-red-500{color:var(--color-red-500)}`), and their opacity
  modifiers (`color-mix(in oklab, var(--color-red-500) 20%, transparent)`);
- the role utilities, which read the role itself (`.bg-lf-card{background-color:var(--lf-surface-card)}`), and the
  derived roles built on it;
- the brand (`--color-libre-*`) and the `--theme-*` variables of `app.css`.

The derived roles, which `tokens.css` defines on `:root, .light, .dark`, recompute from the overridden values, on
`<html>` and in a `.light`/`.dark` subtree alike.

`applyVars()` writes every `both` rule before the `light` and `dark` ones, otherwise in the changes' order. On
`<html>` the theme's rule wins anyway (`html.dark` beats `.dark`); on a theme island, where the two tie, it wins by
coming later.

The reach is the variable: changing `--color-emerald-600` changes **every** class that uses it. The editor shows the
impact (uses, files, most used classes, definitions); a role's impact counts the utilities that read it through
their alias.

L1 serves the variables the whole page inherits, `scope: root` in the catalogue (`:root`, `html`, `@theme`,
`html.dark`, `.light`, `.dark`…), roles included. Variables a component defines on its own elements (`--highlight-*`,
`--cropper-*`, `--lf-price-flash-*`…) are `scope: scoped`: L2 rewrites their defining rule instead.

---

## 🖌️ L2 — Stylesheet Colours {: #l2-stylesheet-colours }

`engine/stylesheets.ts` rewrites colours in the CSSOM: every rule of every readable stylesheet, nested rules
(`@media`, `@supports`, `@layer`) included, minus the Lab's own styles (`data-lf-lab-own`).

- **By parsed colour, never by text.** Chrome serialises `#64748b` as `rgb(100, 116, 139)` and expands shorthands
  into longhands: each colour token of a declaration is parsed and compared by its colour key.
- **Reversible.** A rewritten declaration keeps its priority and its original text is saved: each new plan, or none,
  starts from the page as it was.
- **Alpha variants.** Translucent writings of the colour share its key and change too, keeping their alpha, unless
  the change opts out (**Translucent variants too**).
- **Late stylesheets.** SvelteKit loads CSS per route. While a plan is active, a `MutationObserver` on `<head>`
  rewrites each `<link rel="stylesheet">` when it loads and each `<style>` as it arrives.
- **Variables' definitions.** A `css-var` change to a variable defined on a non-root rule rewrites that definition.
  A colour written inside any custom property's definition is rewritten like any other, so a role that `tokens.css`
  writes as a literal changes with a **Stylesheets** edit of that value, and the charts hear of it through the
  [redraw signal](chart-categories.md#redraw).
- **One occurrence.** Such a change carries the selector and property the catalogue recorded. The engine compares them
  with each rule after `normalizeSelector()` (Svelte scope classes dropped, `:global()` unwrapped, spaces and case
  normalised) and accepts a longhand of the recorded property (`border` → `border-top-color`). Occurrence changes are
  tried before value changes of the same colour.
- **No fallback.** While no loaded rule matches an occurrence change (its component is not on screen), it shows
  nothing; it is exported all the same.
- **Theme.** A `light` or `dark` change applies only while that theme is on, whatever the rule's selector; the engine
  re-plans at every theme switch. The editor warns when a one-theme change reaches rules written for both themes.

A full pass is cheap: on `/transactions`, 24 stylesheets and about 3,700 rules scan in about 15 ms, and the rewrite
itself takes under a millisecond.

---

## 📈 L3 — Chart Colours {: #l3-chart-colours }

ECharts options are built in JavaScript: there is no stylesheet to rewrite. `engine/charts.ts` combines two
mechanisms:

1. **A wrapper on the shared prototype.** At the first non-empty chart plan the engine imports `echarts` (the module
   the app imports, so every instance shares one prototype), takes an instance on screen or a 1×1 probe on a detached
   `<div>`, and wraps `setOption`. From then on every option an instance receives (first render, new data, theme
   switch) has its colours mapped. With an empty plan the wrapper is a pass-through.
2. **A live re-apply of the instances on screen.** The engine finds them through `[_echarts_instance_]` and
   `getInstanceByDom()`, reads each `getOption()`, builds a sparse patch with only the colour paths that change, and
   merges it with the original `setOption`. Root component lists get `{}` placeholders, because ECharts merges them by
   index; other arrays (`data`, `colorStops`, a palette) are sent whole. Zoom and data stay as they are.

The re-apply is needed because a chart colour edit sends no redraw signal: the charts redraw on a theme class change
and on the [redraw signal](chart-categories.md#redraw), which covers variables and categories, while L3 patches the
charts already drawn itself.

The mapping:

- is **copy-on-write**: the app's objects are never mutated;
- walks strings (`rgba()` keeps its alpha; tooltip HTML included), gradients (`colorStops`) and functions:
  `formatter`, `color` and `renderItem` are wrapped once, and their return value is mapped with the plan in force at
  call time;
- is **reversible**: every string the engine writes is remembered with the original it replaced;
- writes canvas colours as sRGB `rgba(r, g, b, a)` with a four-decimal alpha, clamped to the sRGB gamut: a form no
  colour of the app uses, so the engine recognises its own output when it reads an option back;
- keeps one plan per theme and reads the theme in force when it maps; an instance's plan also takes the chart
  specialisations whose selector contains it (below).

---

## 📌 Specialisations — `element` Rules {: #specialisations }

A specialisation changes one colour property of a picked element in every instance of its component, without
touching the shared source (the variable, class or rule the rest of the app keeps using). `engine/anchors.ts` writes
one rule per specialisation into `<style id="lf-designer-lab-elements">`, every theme at once (the prefix keeps them
apart, as in L1):

```css
/* example value — the header cells of the transactions table, light theme */
@layer lf-designer-lab {
html:not(.dark) :is([data-testid="tx-table"] > div > div > table > thead > tr > th) { color: #475569 !important; }
}
```

The cascade layer is the point. A `<style>@layer lf-designer-lab;</style>` prepended to `<head>`
(`id="lf-designer-lab-layer-order"`) declares it before any other layer. Among `!important` declarations the cascade
reverses: the first layer wins over later layers (Tailwind's `!` utilities such as `!bg-white`) and over unlayered
declarations (the dark remap of `app.css`, P1). Only an inline `!important` style stays on top. Both styles leave
`<head>` when no specialisation is left.

A rule is written only when the browser parses the selector, `isSafeSelector()` and `isSafeCssValue()` accept selector
and value, and the property is in `ELEMENT_PROPERTIES` (`cssProps.ts`): `color`, `background-color`, `border-color`
(the four sides) or one side's `border-*-color`, `outline-color`, `text-decoration-color`, `fill`, `stroke`. The picker
reports `box-shadow` and gradients too, but they cannot be specialised.

A **chart specialisation** (`property: 'chart'`, with the `colorKey` it replaces) writes no CSS. L3 keeps it in a list
per theme, and `planFor(instance)` adds it to an instance's plan only when the instance's DOM sits inside an element
the selector matches (`dom.closest(selector)`). Values that functions return (`formatter`, `color`, `renderItem`) are
computed later, without their instance, and keep the global plan.

L2 and the picker skip these styles, like every style the Lab injects (`data-lf-lab-own`); `stats().elementRules`
counts the rules written.

---

## 👓 Colour-Vision Simulation

`engine/cvd.ts` applies an SVG `feColorMatrix` filter to `<html>`: protanopia, deuteranopia and tritanopia with the
matrices of Machado, Oliveira & Fernandes (2009) at severity 1, in linear RGB, and achromatopsia with the Rec. 709
luminance weights. The root is the one element where `filter` does not become the containing block of fixed
descendants, so modals and sticky headers keep their place. The mode is part of the state: every tab follows, the
Lab's own included.

---

## 🔍 The Debug Hook {: #debug-hook }

`start()` publishes `window.__lfDesignerLab` (typed in `src/app.d.ts`) in every tab of a debug build, for E2E tests,
the browser console and the charts' [category colours](chart-categories.md#chart-categories):

| Member | Returns |
|:--|:--|
| `active()` | Whether an engine is active in this tab |
| `picking()` | Whether this tab is in picking mode, waiting for a click |
| `stats()` | `{cssRules, chartInstances, varOverrides, elementRules, categoryOverrides}`: declarations rewritten, chart instances patched, variable overrides, specialisation rules written, `category` changes held |
| `chartColors(selector)` | A promise of the distinct colours of the ECharts instance in the first element matching `selector` |
| `categoryColor(kind, key, dark)` | The colour a `category` change gives that category in that theme, or `undefined`: what `categoryColor` of `chartCategories.ts` asks first (C3) |

An idle tab answers `active() === false`, `picking() === false`, zero stats and no category colour.
