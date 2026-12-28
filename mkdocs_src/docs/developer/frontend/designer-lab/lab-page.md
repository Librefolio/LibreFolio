# 🖥️ The Lab Page

`DesignerLab.svelte` reads the catalogue and the saved state, and writes every edit back to the state (`writeState()`,
then `applyNow()`). When the browser refuses the write (storage full or disabled), the Lab shows an error status and
keeps the last saved state, the one the other tabs see.

---

## 🧭 Header

| Control | What it does |
|:--|:--|
| **Point at an element** | Asks the app tabs to enter picking mode; while the Lab waits it reads **Cancel picking**. A reminder next to it: Alt+Shift+D does the same from an app tab ([The Element Picker](element-picker.md#element-picker)) |
| **Editing** | The theme the next change applies to (light, dark or both): the theme on screen by default, then the theme of each new pick, unless **both** is selected |
| **Suspend / Resume** | Every tab shows the original colours; the changes are kept |
| **Variant** | **Save variant** stores the current changes under a name. Choosing another variant first saves the changes on screen into the active one (`current` when none is active), then loads the chosen one: A/B in one click |
| **Colour vision** | The simulation mode, for every tab |
| **Export JSON + MD**, **JSON**, **MD**, **Copy summary**, **Import** | See [Export for Agents](export.md) |
| **Reset all** | Asks for confirmation; keeps notes, variants and the colour-vision mode |

---

## 📑 Tabs

A search box (name, value or file) filters the palette, variable, value and category tabs. Once an element is picked,
the checkbox **Only the picked element's colours** narrows the palette, variable and value lists to that element
([what it keeps](element-tab.md#element-tab)). The **Categories** tab hides it: the picker does not name a category.

| Tab | Content |
|:--|:--|
| Overview | Hand-written colours per layer and how many are live-editable, palette and app variables in use, catalogue schema, file count and scan time |
| Element | The picked element: where it is, each colour with its source, **Edit the source** and **Specialise here** ([The Element Tab](element-tab.md#element-tab)) |
| Tailwind palette | The `--color-*` variables the classes reach, by family and shade, with their uses; the role utilities form the family `lf` |
| App variables | Variables the app defines with a colour value: brand, `--theme-*`, the colour roles, component variables; never an inline alias (`appVars()`) |
| Stylesheets | `css-literal` colours grouped by value, alpha variants together, with occurrences, files, alphas and theme hints |
| Charts | `chart-color` colours, grouped the same way |
| Categories | The [chart categories](chart-categories.md#chart-categories) in four groups (asset types, sectors, countries by place in the order, cash and unclassified), each row with light and dark swatches and values. Types, cash and `Unknown` come from `CATEGORY_ROLES` as views of their roles, sectors and countries from the catalogue's `categories`; a row opens the editor on its category |
| No preview | `script`, `markup` and `static` colours: proposals only |
| Changes | The current changes, from → to, with layer, theme and note; a specialisation shows its property, and opens the editor with its anchor |
| Contrast | WCAG ratios before and after the changes, in both themes, plus a free pair |
| Notes | Author and general note, both exported |

**Roles in the palette.** The family `lf` holds one chip per role alias, whose shade is the rest of the alias's name
(`--color-lf-card` → `card`). A chip keeps its alias's test id, `lab-item-var-<alias>` (`lab-item-var---color-lf-card`), but edits the role
([Colour Roles](catalogue.md#colour-roles)): `data-target="--lf-surface-card"`, title
`--color-lf-card → --lf-surface-card`, swatch and changed state following the role. The search finds a chip by its role
too.

---

## 🎨 The Colour Editor

`ColorEditor.svelte` opens from any entry.

**Value.**

- A text field that accepts any CSS colour, OKLCH sliders (L, C, H), and a warning when the value leaves sRGB.
- `<input type="color">` as an sRGB shortcut, and **Snap to a variable**, which writes `var(--x)`: a proposal to unify
  two colours. Its list offers the roles, never their inline aliases.
- L, C, H, the sRGB input and the snap change the colour and keep the opacity (`withBase()`): a translucent value stays
  translucent, a mix stays a mix.

**Opacity, the slider A (0–100%).** Some roles carry one, written `color-mix(in oklab, <base> p%, transparent)` (the
backdrop `--lf-surface-overlay`, `--lf-selected`). Mixing with `transparent` keeps the base and gives it opacity p in
any interpolation space. The editor reads that form (`colorValue.ts`); A changes p and keeps the base, so a role in the
base (`var(--lf-focus)`) stays referenced, and at 100% the value becomes the bare base.

- On a `var(--x)`, A writes that form.
- On a literal, it sets the alpha: `oklch(… / a)` for an `oklch()` literal or one outside sRGB, `#rrggbbaa` otherwise.
- Both swatches sit on a checkerboard, so the opacity shows.
- L1 previews the value as typed; L2 and L3 multiply the alpha of each occurrence they change by the value's
  (`resolveTarget()` resolves the mix).

**Reach and context.**

- For values: **Translucent variants too** and, in stylesheets, **Reach in the code**: every occurrence, or one with
  its selector, preselected on the picked element's rule when opened from the **Element** tab and exactly one
  catalogue occurrence matches.
- For a chart colour that is also a category's colour: a warning naming the categories and pointing to the
  **Categories** tab, since changing the value would recolour them all.
- A note and gallery screen codes such as `dashboard/kpi-top`, the codes of the designer package.
- The impact of a variable (uses, files, most used classes, definitions) or the occurrences of a value (file, line,
  selector, property, theme, snippet). `varImpact()` (`catalogView.ts`) adds up the palette entries that read the
  variable, directly or through an inline alias, and its own `var()` uses: a role's impact counts its utilities.

**`element` mode**, opened by **Specialise here**: the selector, the property (and the colour key for a chart), the
reminder that only this component changes, the match count at pick time, and where an agent would bind the new
variable. The current value is the one the picker read.

**Category mode**, opened from the **Categories** tab: the value its table writes in the theme being edited, a note on
the reach (every chart, the subtype shades, only this category even where another has the same value), and for sectors
and `Unknown` **Written at**, the line of each theme in `chartCategories.ts`. There is no translucent-variant or reach
choice: the change is by key.

---

## 🌗 Contrast

`contrast.ts` and `ContrastPanel.svelte`. The declared pairs come from the catalogue:

- every root `--theme-text-*` on every root `--theme-bg-*` except the hover surfaces (AA at 4.5:1, AAA at 7:1);
- every `--theme-border-*` on the card surface (3:1, the UI-component threshold).

*Before* uses the value the sources define for each theme (`sourceVarValue()`): that theme's definition, else one both
themes share (`:root`, `@theme`), never the other theme's, and at equal footing the later one, as in the cascade.
*After* applies the `css-var` changes; a translucent foreground is composited over the background first. Changes to
literals, chart categories and specialisations do not enter this table.
