# 🎚️ Change Layers and Limits

Every change the Lab records belongs to one of six layers, which decides how it is previewed and how it is exported.
The limits below are what the preview, the categories and the picker cannot do.

---

## 🧱 The Six Change Layers {: #change-layers }

| Change layer | What it changes | Engine | Reach |
|:--|:--|:--|:--|
| `css-var` | A custom property: Tailwind's `--color-*`, the brand `--color-libre-*`, `--theme-*`, a colour role, a component variable | [L1](engines.md#l1-css-variables) on `<html>` and the `.light`/`.dark` subtrees; L2 for a component variable | Every use of the variable |
| `css-literal` | A colour written in a stylesheet: a component `<style>`, `app.css`, a Tailwind arbitrary class | [L2](engines.md#l2-stylesheet-colours) | The value with its translucent variants, or one occurrence |
| `chart-color` | A colour written in a chart script, as it reaches an ECharts option | [L3](engines.md#l3-chart-colours) | The value with its translucent variants |
| `proposal` | Colours with no live path: inline styles, other markup and scripts, generated colours, `app.html`, `offline.html`, `manifest.json` | — | Exported only, with `preview: false` |
| `element` | A specialisation: one colour property of a picked element, or one colour of the charts inside its component | [Specialisation rules](engines.md#specialisations); L3 for a chart colour | The elements the selector matches, in every instance of the component |
| `category` | The fixed colour of a [chart category](chart-categories.md#chart-categories): `sector:<Key>`, `bucket:Unknown` (asset types and `Liquidity` are `css-var` changes of their `--lf-cat-*` role) | `engine/categories.ts`, through the hook `categoryColor` asks (C3), then the redraw signal (C4) | That category in every chart that reads it, subtype shades included; never another category with the same value |

---

## ⚠️ Known Limits {: #known-limits }

### 🎨 The Preview

- **By value, not by meaning.** A change reaches every place that writes the value: the same `#64748b` was found in 33
  rules of `/transactions` (a modal, the pagination, the data table). A stylesheet colour can go down to one
  occurrence; a chart colour cannot, because an ECharts option carries no provenance. A specialisation narrows either
  to one component. Chart categories change by key ([Chart Categories](chart-categories.md#chart-categories)).
- **ECharts' default palette** (`#5070dd`, …) is not written in the app's sources: not in the catalogue, not offered.
- **Derived and generated colours.** A colour computed before `setOption` (a shade from a literal, `familyShade`; an
  HSL from an index, `getIndexColor`, `lotColor`) reaches the option as a value no change targets. The preview changes
  a base colour only where the option carries it unchanged; the export still points at the literal. Category shades
  are the exception: they are mixed from what `categoryColor` returns.
- **No preview** for the `proposal` layer.
- **Wide gamut.** Stylesheets keep the value as typed, so an `oklch()` outside sRGB stays wide; charts receive it
  clamped to sRGB. `<input type="color">` and the gallery screenshots are sRGB only, so a wide-gamut display shows such
  colours more saturated than the PNGs. The editor warns when a value leaves sRGB.
- **Late stylesheets and the redraw signal.** A route's CSS arriving after the state is applied is rewritten on load,
  without a redraw signal: a variable it defines that a chart reads at its draw waits for the chart's next draw. The
  roles `chartRoles` reads are all in `tokens.css`, imported by the global `app.css`, so they are not affected.

**Variables redefined in a subtree.** L1 writes its overrides on `<html>` and the `.light`/`.dark` subtrees
(`VAR_SELECTOR`), where `tokens.css` defines the roles. A definition under any other selector is rewritten by L2; only
one in a `style` attribute, which no engine rewrites, keeps its value for its subtree.

L1 runs without the catalogue (`designerLabImports.gate.test.ts` lets only the Lab page import it), so its selectors
are the same for every variable. A variable defined on `<html>` only (a `--theme-*` of `app.css`, a palette shade)
would also get a one-theme override inside a theme island of the other theme, where the code does not redefine it. No
such island exists: only `<html>` carries `light` or `dark` (`themeStore.ts` and the inline script of `app.html`).

**Colour values the editor cannot read.**

- An `@theme inline` alias whose value is not exactly `var(--x)` (a `color-mix()`, say) gets no `role`
  ([Colour Roles](catalogue.md#colour-roles)): its chip edits the alias itself, which does not exist at runtime, so
  nothing changes. Edit the roles it mixes. `tokens.css` has none.
- A `color-mix()` of two colours, or one whose percentages do not add up to 100, shows **Unrecognised colour**, no
  sliders, and **Apply** disabled until a new value (typed, from the sRGB input or snapped to a variable) replaces it.
  A mix with `transparent`, the **A** slider's form, is read.

**Comments are not read.** The scanner and the Python inventory blank the comments of a source before they count
(`maskComments` and `mask_comments`, the same rules: `/* */` in a stylesheet; `//` and `/* */` in a script, skipping
strings and template literals; `<!-- -->` in Svelte markup; each region of a `.svelte` by its kind). Lines and
columns do not move. A colour or class named only in a comment has no use in the catalogue.

### 🍩 Chart Categories {: #category-limits }

- **The picker does not name a slice's category.** It reports a pie slice's colour as a chart colour, and one value
  can belong to two categories: open the category from the **Categories** tab. While a `category` change applies, the
  slice reports the edited colour.
- **Translucent category colours.** The engine answers `rgba()` and the charts draw the category with it, but its
  subtype shades come out opaque: `familyShade` reads the channels and drops the alpha.
- **`bucket:Unknown` and keys outside the tables.** An edit of `bucket:Unknown` reaches the categories the tables call
  `Unknown`, of both kinds, and the charts that ask for `Unknown` by name (the unclassified countries of the allocation
  history). `categoryColor` also draws a key outside its tables in the `Unknown` colour, but the edit does not reach
  such a key. The enum gates keep such keys out of real data.

### 🎯 The Element Picker {: #picker-limits }

- **Pointer-transparent elements.** `document.elementsFromPoint()` skips `pointer-events: none`: such an element
  cannot be picked, and the one under it is picked instead.
- **Resting colours only.** Rules for `:hover`, `:focus` or `:active` are listed but never proved, and cannot be
  specialised; pseudo-elements (`::before`, `::placeholder`) are not read.
- **Conditions not evaluated.** `@container`, `@scope` and other grouping rules are walked without evaluating their
  condition, which is only recorded: the probe decides whether the declaration applies.
- **Rules that do not compare.** A nested or wrapped rule's selector does not match the catalogue's after
  normalisation: the candidates fall back to the colour's literals in the component's files.
- **A structural selector.** The path below the test id is exact for today's DOM: a wrapper added later breaks the
  preview selector. The export keeps the candidates and the test ids, which `verify-export` checks.
- **Not specialisable:** a background seen through from outside the component (edit the source), shadows and
  gradients.
- **Inline `!important`** beats a specialisation, as it beats every rule.
- **Svelte scope classes** never enter a selector: they change with every build. The anchor reports them apart.
- **Lower-case values in unknown ids.** An id the [test-id index](catalogue.md#testid-index) does not know is cut
  before its first number or capitalised token. A data value inside such an id that is a lower-case word cannot be
  told from the code's own words: the chain, the selector and the export write it as it is.
