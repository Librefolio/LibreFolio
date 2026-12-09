# 🧭 The Element Tab

The **Element** tab shows what the [picker](element-picker.md) proved about a picked element, matched with the
catalogue, and offers the two actions: **Edit the source** and **Specialise here**. A specialisation needs a selector
that names this element in every instance of its component.

---

## 🧷 The Specialisation Selector {: #specialisation-selector }

`build()` in `picker/describe.ts` computes one selector **per property**, with the helpers of `picker/anchor.ts`:

1. **Which element.** The element that declares the colour, when it sits inside the picked element's component, whose
   root is the picked element's nearest test id: a header text whose colour the `th` declares, a card whose background
   shows through. Above the component (the page, `body`), the picked element itself.
2. **Where it is.** The nearest test id above it (`[data-testid="x"]`, or `[data-testid^="prefix"]` for an instance of
   a templated id), then the path down to the element, tag by tag, with child combinators and **without positions**:
   the same node of the same template, in every instance. Beyond six segments the selector keeps the last six, after a
   descendant combinator. An element with its own test id is that test id alone.
3. **Which classes.** On the element, **only the classes the winning rule names** (`selectorNames()`):
   `p.text-gray-500` keeps its colour class, while a layout or state class (`flex`, `sorted`) neither widens nor
   narrows the selector. Svelte scope classes never enter: they change with every build. A selector longer than 400
   characters falls back to the test id followed by the element, as a descendant.
4. **No test id around.** The element's own CSS path from `body`, positions included: `breadth: element`, this element
   only.

Next to **Specialise here**, the Lab shows the selector and how many elements it matched on the open page when the
element was picked (`countMatches()`).

That count is the check: a selector that writes the test id, the tag and all the
element's classes can catch far more than meant (52 elements, body cells included, for a layout `div` inside a header
cell of the transactions table). Specialising the `th` that declares the colour takes the 12 header cells, nothing
else:

```text
[data-testid="tx-table"] > div > div > table > thead > tr > th
```

---

## 🧭 What the Tab Shows {: #element-tab }

`pickView.ts` resolves the facts against the catalogue, and `PickedElement.svelte` shows them:

- **where the element is**: route, theme, tag and classes; the test ids, nearest first
  (`tx-table ‹ transactions-page ‹ app-shell`); its component node with breadth and match count; its CSS path;
- **each colour**: a swatch, the property and its computed value, the kind of source, the source itself (the class, the
  variable chain, the winning rule) and up to three `file:line` from the catalogue; then the two actions and, folded,
  **Where to bind it in the code** and **Declarations** (every candidate, winner first, state rules muted, with layer,
  conditions and stylesheet).

**Source kinds** (`classify()`):

| Kind | When | **Edit the source** opens |
|:--|:--|:--|
| `var` | A rule outside Tailwind's utilities reads a variable | The variable (`css-var`) |
| `tailwind-class` | The winning rule is in the cascade layer `utilities`; the class is its first class, unescaped (`.dark\:text-gray-400` → `dark:text-gray-400`) | The variable the class reads, or its colour value |
| `rule-literal` | A rule writes the colour | The value (`css-literal`), preset on the matched occurrence when there is exactly one |
| `inline` | The `style` attribute | The variable it reads, or a proposal |
| `attribute` | An SVG presentation attribute | A proposal |
| `current-color` | The value is `currentColor` | — edit `color` |
| `chart` | A colour of the chart under the pointer | The chart colour (`chart-color`) |
| `unknown` | No candidate was proved | — |

A role utility is a `tailwind-class` source like any other: the winner `.bg-lf-card`, in the layer `utilities`, holds
`var(--lf-surface-card)`, so the chain starts at the role and **Edit the source** opens `--lf-surface-card`
([Colour Roles](catalogue.md#colour-roles)).

**The variable chain**: the variable the winner reads, then the variable its root definition reads in the picked theme
(that theme's definition, else a shared one), and so on, up to six steps (`varChain()`). Each name opens the editor on
that variable, with the property's anchor as context.

**Badges:**

- «dark-theme !important override»: the winner is an `!important` rule whose selector names `html.dark` (the dark
  remap of `app.css`, whose file shows among the candidates);
- «over the class …»: the Tailwind class the winner overrides;
- «already specialised»;
- «inherited from …» and «background of …»: the declaring ancestor's tag and test id (`<th>` in `tx-table`);
- «follows the text colour».

---

## 📍 Where to Bind It in the Code

The candidates are the places an agent would bind a specialisation, each with the text expected there and why. Exact
places come first, then the test-id places; duplicates go, and at most 12 stay.

| `why` | The place | How the Lab finds it |
|:--|:--|:--|
| `matched-rule` | The stylesheet rule that sets the colour | Catalogue literals with the winner's colour key and a declaration of the property (shorthands included), whose selector equals the winner's after `normalizeSelector()`: those in the component's files, else the first six anywhere. A nested or wrapped rule does not compare: the colour's literals in the component's files stand in |
| `class-use` | The colour class on that line | The uses of that exact class (`palette[].occ` with its class index): in the component's files, else all when at most six. A role utility's uses are found through the alias entry that lists the class (`--color-lf-card` for `bg-lf-card`) |
| `var-use` | The rule that reads the variable | For `var`, or a class whose uses were not found: `css_vars[].use_sites` by the winner's selector, else in the component's files, else all when at most six |
| `literal` | An inline style or an SVG attribute; for a chart, a chart colour | The markup literals of the colour, by the same rule; for a chart colour, its `chart-color` literals in the component's files |
| `testid` | Where a test id of the chain is written | The nearest id of the chain the catalogue knows: a static id's places; for `prefix*`, or an id seen only as a template, the places of the longest catalogue prefix it extends; at most four |

«The component's files» are the files that write the nearest known test id of the chain (the places of the `testid`
candidates). A class, variable or markup value used in more than six places, none of them in those files, gives no
candidate: by itself it is no anchor.

---

## 🔘 The Two Actions

- **Edit the source** opens the usual editor on the shared source (source kinds above), with the anchor as context.
- **Specialise here** opens the editor in `element` mode on the property's selector, shown next to the button with its
  match count. It is offered for the properties a specialisation can set ([Specialisations](engines.md#specialisations)),
  and not for a background seen through from outside the component, where only the picked box would change.

A chart's colours follow the properties, the colour under the pointer first, each with the same two actions: a
`chart-color` change of the source, or a specialisation with `property: 'chart'` for this chart's component.

**The filter.** **Only the picked element's colours** narrows the palette, variable and value lists to the variables of
every chain, the colour keys of the computed values and matched literals, the chart's colours, and the variables and
colours of every declaration found, winners or not, so that a class an `app.css` override hides, or a hover colour,
still shows. A role in those chains brings its alias names too (`--color-lf-card` for `--lf-surface-card`), so the
role's chips show.
