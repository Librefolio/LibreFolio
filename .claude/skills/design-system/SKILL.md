---
name: design-system
description: "Use this skill whenever you create or change any frontend UI (a component, a page, a dialog, a form, a badge, a chart), choose a colour, or touch the light or dark theme. It is the LibreFolio design system: the two themes «Stone and Sage» (light) and «Slate and Sage» (dark), every colour role and when to use it (both themes' values in palette.md), the shared colour folder frontend/src/lib/theme/, and the rules (roles only, no dark:, WCAG contrast, focus, tooltips, gain and loss, categories and asset type badges, the idea behind the palette and how a colour value is judged, toasts and banners and how serious a problem is, the button variants and their roles, tables that scroll inside their card on a phone, charts, how to get a new role). To convert legacy palette classes or touch the colour ratchet baseline, use theme-roles."
---

# LibreFolio design system: two themes, one palette, the rules

## The one idea

**You never pick a colour: you pick a role.** A role says what the colour is for: the card, the muted text, the
border of a field, an error. Each role has one value in the light theme and one in the dark theme, and it lives in
one place, [`tokens.css`](../../../frontend/src/lib/theme/tokens.css). A component that uses roles follows both
themes, and every later change of the designer, with no `dark:` at all.

- **This skill:** what to use when you build or change UI. The themes, the shared colour folder, the roles by family,
  the rules and the decisions that guide the work.
- **[`palette.md`](palette.md), beside it:** every role, with its value in both themes and when to use it.
- **The skill [`theme-roles`](../theme-roles/SKILL.md):** how to convert a component that still writes palette classes
  (the class → role table), and the colour ratchet's baseline (`--update`, `--split`, `--resolve`). Not repeated here.
- **Paths** are under `frontend/` (`src/…`, `static/…`, `e2e/…`); the files of the colour folder go by their name.

## Calculations: frontend or backend

A component shows figures; it computes almost none of them.

**Frontend or backend — the pole star** (DEC-4 of release 1.5; developer, 16/12/2026). A calculation stays in the frontend only if the user sees it change in real time while typing or choosing: form fields, a selection, column filters, a slider. If it waits for the backend's data anyway, it belongs to the backend. Every frontend exception is declared where it lives, and in the list of rule 6 of the financial-math rule. Example: the Lots table footer sums the rows the user selects or filters, so it stays in the frontend (D-MF6(b) of release 1.3); the reward group row has fixed variants, so it comes from the backend.

## The two themes

|  | Light | Dark |
|---|---|---|
| Name | **«Stone and Sage»** | **«Slate and Sage»** |
| The designer's name | «Pietra e Salvia» | «Ardesia e Salvia» |
| Surfaces | a pale stone page, near-white cards, a stone panel | a near-black slate page, slate cards one step lighter |
| Text | a green-black, with two quieter steps | a near-white grey-green, with two quieter steps |

- **Shared by both:** the brand green of the sidebar, the login card header and the installed app's title bar; the
  focus green, a step brighter in dark, for focus, links and selected controls; amber for warnings and the donation
  link; a violet for the AI functions; four state families with explicit tints.
- **Where they come from:** the designer's round 2, 15/10/2026
  ([`designer-feedback/2026-10-15-round2-palette/`](../../../../LibreFolio_developer_journal/librefolio/Release_2/phases/Phase_1.3/10_colorSystem/designer-feedback/2026-10-15-round2-palette/README.md)),
  approved whole by the developer (D-T17), with his later corrections (D-T18, D-T23–D-T26). The English names are the
  ones of the `CHANGELOG.md`; `tokens.css` keeps the Italian ones in its comments.
- **Round 3, 17/10/2026**
  ([`designer-feedback/2026-10-17-round3-grafici/decisioni.md`](../../../../LibreFolio_developer_journal/librefolio/Release_2/phases/Phase_1.3/10_colorSystem/designer-feedback/2026-10-17-round3-grafici/decisioni.md)),
  approved by the developer with the designer: the colours of the categories (the charts, and the asset types'
  badges on the roles `--lf-cat-*`), the toasts as tints, the chips inside a banner, how serious a problem is; and
  her confirmation of the state values of round 2.
- **Round 5, 26/12/2026** (the journal's
  [`33_designerRound5/`](../../../../LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/33_designerRound5/consegna/note_designer.txt),
  the answers in `consegna/`, the measures in `notes/studio.md`): new values for the categories, a gain with a green of
  its own, a lighter selection, the roles of the chart series, of the sides of a lot and of the coupons; and how the
  palette thinks and how a value is judged, the next section and «Judging a colour value».
- **The values in force** are the ones of `tokens.css` and [`palette.md`](palette.md), and of the tables of
  `lib/theme/`. A designer's package is never the source a component reads: its values enter there first.
- **How a theme is applied:** the `dark` class on `<html>`, written by the anti-FOUC script of `src/app.html` and by
  `applyTheme()` in `src/lib/stores/app/themeStore.ts`. A subtree can force a theme with `.light` or `.dark`, and the
  roles recompute inside it. Read and watch the theme only through `themeMode.ts`.

## The idea behind the palette

What the designer's words and choices say, round after round. When no rule below covers your screen, decide with these.

1. **Green calls for an action; it does not colour the interface.** Pages, cards and panels stay neutral, so the few
   greens left (the sidebar, the focus, the primary button, a gain) are seen. Refused: warm ivory and beige themes,
   green backgrounds, a forest-green dark theme.
2. **Depth is a small step of lightness.** The page, the card, the panel are neighbours; a field is told by its
   border, a floating surface by its raised border and a soft shadow. Never a saturated fill to separate two areas.
3. **Never colour alone.** What a colour says is also said by a word, a symbol, a shape or a position. Two close
   colours are acceptable only when their shapes differ (a dotted line with a pin beside a solid one).
4. **One thing, one colour, everywhere.** A quantity, a type of event, a category keeps its colour in the card, the
   chart, the legend, the badge and the tooltip. Two things that meet in one chart, table or form never share one.
5. **How sure a thing is shows in how it is drawn, not in another hue.** It happened: a full mark. It is expected: the
   same colour, lightly tinted, with a clear edge. It is not known yet: a dashed edge. Something is missing and the
   user can fix it: amber. A small symbol inside (✓, a dot, ?, !) says the same without colour.
6. **What is missing is not a category.** «Other» is a real amount, grouped: a quiet colour, as solid as its
   neighbours. A sector nobody gave, a country without data: a neutral that steps back, never a hue, under a fine
   diagonal hatch, so nobody reads it as one more slice. The hatch comes from `missingHatch.ts`, never drawn again.
7. **In dark, colours deepen; they do not fade.** A chalky pastel (an HSL lightness of 79 % and over) has a high
   contrast and still looks washed out, and all pastels look alike. No neon either.
8. **One figure leads.** A header has one large figure; the others are a step smaller, and what comes next (the next
   coupon, the next step) stands apart in its own panel. A period is a band, a date is a mark on it, the chosen one
   has the cursor and says so in words.

## The shared colour folder: `frontend/src/lib/theme/`

**Every colour of the app lives in this folder, and only there.**

- **Components take their colours from it:** the role utilities of `tokens.css`, the class tables of `toneClasses.ts`,
  the palettes and the categories of the charts.
- **At most, you add to it; never to a component.** A new colour is a new role in `tokens.css` with its contrast pair
  in the gate (a new role is the developer's decision, see «Asking for a new role»), or a new entry in the right table below.
- **The gate enforces it** (`src/themeRoles.gate.test.ts`):
  - colour literals (m2) are not counted under `lib/theme/**`, and are counted everywhere else: an existing file can
    only lose them (R2);
  - a new file starts with no legacy class and no colour literal, unless it lives under `lib/theme/**` (R3).
- **A table entry that needs a role which does not exist yet:** ask for it as «Asking for a new role» says.

The «Owner» column names the half of the colour system a file belongs to, after the two workstreams of the 1.3 colour
programme that built them: **T** (tokens and theme: the roles, `tokens.css`, the class tables, the gates) and **DV**
(the chart colours: categories, palettes, the ECharts colours). Both workstreams are closed; the column tells whose
decisions a change follows (T: the roles, a new one is the developer's; DV: the designer's chart lists), and «T and DV»
means a helper both halves read.

| File | What it holds | A component uses it when… | Owner | To add an entry |
|---|---|---|---|---|
| `tokens.css` | The 162 roles of the two themes (a light, a derived and a dark block) and the `@theme inline` table that turns 150 of them into utilities (`bg-lf-card`…) | it draws any colour: as a utility, or `var(--lf-…)` in a `<style>` | T | Only T: «Asking for a new role» below |
| `toneClasses.ts` | Whole class strings on the roles: signed figures (`SIGN_TEXT`, `SIGN_BAR`, `SIGN_BADGE`), diverging measures (`POLARITY_TONES`), states (`STATUS_TONES`: sync, PAC, toasts, the chips and buttons inside a banner (`bannerChip`), import report and file sets, risk chips, data quality, live updates; `DATA_QUALITY_TONE`, the state a data-quality severity is drawn in). The kinds told apart by hue alone (`KIND_TONES`, `STATUS_TONES.fileSet.combined`) take the nearest category's roles | it colours a sign, a polarity, a state or a kind: it takes the entry by name; a signed figure's text goes through `signTone` (zero neutral); elsewhere the threshold (`>= 0`, `> 0`) stays with the caller | T | A new named entry, a whole literal string of role utilities (never assembled), in the table of its meaning. An entry keeps its own name even when its classes equal another's |
| `chartCategories.ts` | The fixed colour of every sector and the fourteen colours of the countries, in both themes (GR1–GR3, GR-D9), and the roles of the asset types, the cash and «unclassified» (`CATEGORY_ROLES`, `--lf-cat-*`, DV-11); the key sequences (GR5); `categoryColor`, `sequenceColor`, `countryColors`, `lookupKey`, `isUnclassifiedCountry`, `isMissingCategory` | it draws a category: a chart, its legend, its tooltip | DV | A new sector takes the designer's pair, one literal per line (C2), in her table order; a new asset type takes a new `--lf-cat-*` role (T) and its line in `CATEGORY_ROLES` order. Until then it reads as unclassified |
| `chartShades.ts` | The colour arithmetic of the category charts: `mixOklab`, `familyShade` (subtypes, GR4; rounds past a sequence, GR5), `shadePoles`, `scaleColor` | it draws a subtype, a sequence past its end, a value on a continuous scale | DV | A new mixing rule here, with its test. Never mix colours in a component |
| `chartPalettes.ts` | `SIGNAL_DEFAULT_PALETTE` (the chart signals' twenty colours, a list per theme, used in order: a new signal takes the first free position; the user's own colour stays the user's), with `legacySignalPosition` (where the six colours proposed before round 5 now are), both read through `features/signals/signalColour.ts`; `GEO_CHOROPLETH_SCALE` (the world maps, GR5.1); and `growthBrokerColor` (the broker lines of the Growth chart), which reads `categoryColor` of the eight asset types of `LINE_SEQUENCE` at each draw (TD-1b), so it follows the Designer Lab | it is one of those charts | DV | Through DV. A palette that colours categories goes through `chartCategories.ts` instead |
| `expectedTint.ts` | The tint of what is expected and not received yet, 28 % of its colour on the card (GR-D31): `expectedFill` for a canvas, `expectedBackground` for HTML | it draws an expected coupon, on a bar, a capsule or a legend, with the full colour as its edge | DV | One share, here; a `-soft` role stays the background of a text |
| `chartColorScales.ts` | Colours computed from a value: `treemapPnlColor` (a treemap tile by its P&L; a legacy formula, for the designer), `timingEffectColor` (`color-mix` over `--lf-gain`/`--lf-loss`) | it is one of those | T and DV | A new value → colour formula here, on the roles: `color-mix(in oklab, var(--lf-…) …)` for CSS, `chartRoles` for a canvas |
| `chartTheme.ts` | The colours of the ECharts charts, by meaning. **The neutrals on roles** (B4): `chartNeutrals(dark, scope)` reads, at each draw and on the chart's own element, the roles of the axes, grids and rules, labels, tooltip boxes, pointers and the gaps and rings in the card's colour, under the names of the tables they left. **The rest as named pairs**, `{light, dark}` or one string for both themes, each the nearest role of `tokens.css` through `seriesRoles.ts` (D-T28, «da rivedere» with the designer): series (prices, signals, income events, growth, performance, risk overlays, lots), gain and loss, states, the points of the risk-return chart, the map's highlight, divergences kept under two names | a neutral: `chartNeutrals`; a series, a state or a sign: `themed(pair, dark)` | DV | Reuse a name. A new neutral is a role in `chartNeutrals`, never a hex; a new series name only through DV; never a category: categories go to `chartCategories.ts` |
| `seriesRoles.ts` | The roles the series of `chartTheme.ts` stand on, as tokens.css resolves them per theme (`SERIES_ROLE_VALUES`, kept equal by `seriesRoles.test.ts`) and the helpers: `rolePair`, `rolePairSplit` (a fill dark enough for white text in both themes), `rolePairAlpha`, and `roleNow`/`pairNow` for a string the same in both themes | `chartTheme.ts` builds a pair or a getter; a component never calls it | DV (C2) | A new series reuses a row; a role not yet in the table is added to it with its parity |
| `missingHatch.ts` | The diagonal hatch of what is missing, one tile in two forms, 8 px unless told: `hatchPattern` for a canvas, `hatchBackground` for CSS; `missingHatchOf` and `missingHatchOfRole` take the hatch of a colour (a coupon not known yet); `noDataFill` and `NO_DATA_BACKGROUND` are the one of what has no data in a chart, on `--lf-cat-unclassified` and `--lf-map-empty`; `emptyLandFill` the lighter one of a country with no weight on a map (10 px, `--lf-map-hatch`) | it draws a missing datum; a sign on it needs a disc in the card's colour, or it cannot be read | DV | A new missing thing takes a form that is there, with its colour; never a tile of its own: the map's is the one exception, decided by the developer |
| `roleColors.ts` | The bridge from roles to whatever draws outside CSS: `chartRoles(dark, scope)` reads `--lf-*` on the drawing's own element, once per draw. `color(role)` is always sRGB, `#rrggbb` or `rgba()` for a translucent role (`--lf-selected`), whatever the canvas reports (`oklab()`, `oklch()` and `color(srgb …)` are converted, anything else stands in); `readableText(background)` picks the primary or the inverse text. Stand-ins equal to `tokens.css` answer where no stylesheet is loaded. **48 roles (`ChartRole`):** the card, panel, neutral, field and hover surfaces; the primary, secondary, muted and inverse texts; the subtle, raised and input borders; focus, selected, checked; the primary button and its text; the text on a state fill; warning, danger, info; the mark; the four quadrant tints of the moving risk/return chart; the twelve categories and «unclassified»; the chart grid, the map's empty country, its hatch and the borders, the track and the period of the coupons. **Read by** the charts — the neutrals (`chartNeutrals`), the GR4 shades and the broker lines (the card), the correlation scale (danger, panel, info), the PAC's ideal weight (the secondary text), `readableText` — and by the colours drawn outside CSS (`drawnColors.ts`, 18 of them) | a canvas chart or a drawn colour needs a role: take `chartRoles(dark, element)` once per draw and read `roles.color('--lf-…')` | DV | A missing role is added to `ChartRole` with its stand-in (an `rgba()` if translucent), which the parity test `roleColors.test.ts` keeps equal to `tokens.css`, channels and alpha, and **with its first reader**: production code must read every role through a literal `.color('--lf-…')` or `readableText` — a read through a variable or a loop is invisible — or the test's dead-role check fails. A role declared ahead of its reader waits in the test's `PENDING_READERS`, named with the batch that will read it; the list only shrinks: once the role is read, the test goes red until that batch removes the line. Ask as «Asking for a new role» says |
| `drawnColors.ts` | Colours drawn outside CSS — handed to a canvas library or baked into an SVG data URL, where a `var(--lf-…)` cannot reach: the spreadsheet preview (cheetah-grid, `FilePreviewModal`: the rows the caller points at and the whole sheet, in both themes), the `LazyImage` placeholders, the initial of an uploader's avatar (`FilesTable`); no chart. **Each colour is a role**, read when the caller draws, through the `chartRoles` it takes once per drawing: 18 of the roles of `roleColors.ts`, and `readableText` for the initial (AF, 17/10). The CSV sheet reads the roles in the light theme too, and a placeholder's figure is in the secondary text (round 5, D8). Provisional choices, point 35 of the designer's collection: the pointed rows on the mark, the initial by `readableText` | it draws one of those: it takes `chartRoles(dark, element)` and passes it in | T | Only for a colour that cannot be a `var()`, and then as a role read through the caller's `chartRoles`, never a hex. A translucent role is composited over its surface (`over()`) where the library does not clear what it fills, as cheetah-grid does. A role `roleColors.ts` lacks comes through DV, as its row says |
| `colorAlpha.ts` | Alpha for a computed colour: `parseRgb`, `parseRgba`, `toRgba`, `withAlpha`, `withHexAlpha` | a chart or canvas colour needs transparency. Never build an `rgba(…)` string by hand | T and DV | With its test |
| `contrast.ts` | WCAG contrast at run time: `relativeLuminance`, `over`, `contrastRatio`, `readableOn` | a chart picks a readable text over a fill it computed | T and DV | With its test |
| `themeMode.ts` | The one read and watch of the theme: `isDarkTheme`, `onThemeClassChange`; the Designer Lab's signal `onChartColorsChange`, `notifyChartColorsChange` (C4) | it draws by theme (charts, canvas) and redraws on a change | T and DV | Never read `document.documentElement.classList` yourself (`src/themeModeReads.gate.test.ts`) |
| `themePair.ts` | `ThemePair` (`{light, dark}`) and `themed(pair, dark)`, the one place that picks between them | it reads a pair of the chart tables | T and DV | — |

## The roles, by family

What to reach for, family by family. **Every role, with its value in both themes and when to use it, is in
[`palette.md`](palette.md)**, beside this file and checked against `tokens.css`. Every utility takes an opacity:
`bg-lf-card/90`.

| Family | Utilities | What for |
|---|---|---|
| Surfaces | `bg-lf-app`, `bg-lf-page`, `bg-lf-card`, `bg-lf-panel`, `bg-lf-field`, `hover:bg-lf-hover`, `hover:bg-lf-panel-hover`, `bg-lf-neutral`, `bg-lf-logo` | behind the shell; standalone pages (login, error, offline); cards, modals, menus; panels, table heads, secondary buttons, inline code; inside a field; hover on a card or a page; the hover of a panel (D7); tracks, skeletons, neutral chips; the logo tile |
| Text | `text-lf-primary`, `text-lf-secondary`, `text-lf-muted`, `placeholder:text-lf-placeholder` | body, titles, values (on every component's root); labels, captions; hints, inactive and disabled; placeholders |
| Borders | `border-lf-subtle`, `border-lf-raised`, `border-lf-input`, `hover:border-lf-input-hover` | dividers; floating surfaces (N3); fields at rest, 3:1; fields under the pointer (D-T18) |
| Brand and action | `bg-lf-brand` with `text-lf-on-brand`; `bg-lf-action`, `hover:bg-lf-action-hover`, `text-lf-on-action` | the login card header; the primary button |
| Focus, links, selection | `focus-visible:outline-lf-focus`, `focus:ring-lf-focus`, `focus:border-lf-focus`; `text-lf-link`; `bg-lf-selected`; `bg-lf-checked` with `text-lf-on-checked`; `ring-lf-tour-glow` | keyboard focus (rule 8); links and accents; a selected row, item or range; a selected control (D-T16); the guided tour's glow (Q9) |
| States, X = `success`, `warning`, `danger`, `info` | `text-lf-X`; `bg-lf-X-soft`, `border-lf-X-line`, `text-lf-X-on-soft`; `bg-lf-X` with `text-lf-on-status`, hovered `hover:bg-lf-X-hover`; `bg-lf-danger-solid`, `hover:bg-lf-danger-hover`, `text-lf-on-danger-solid` | a state as text or icon, and the edge of a chip or button inside a banner (rule 12); an alert, banner, toast, badge or row; a solid fill (a solid badge) and a solid button hovered (warning Q3; success and info provisional); a solid destructive button (Q3) |
| Gain, loss, donation | `text-lf-gain`, `text-lf-loss`; `border-lf-gain-line`, `border-lf-loss-line` (`SIGN_BADGE`); `text-lf-donate`, `hover:text-lf-donate-hover` | signed figures, never states (rule 7); the edge of a badge with a sign, an outline on the card (D9); the donation link |
| Categories, X = `stock`, `etf`, `bond`, `crypto`, `fund`, `hold`, `crowdfund`, `commodity`, `real-estate`, `index`, `other`, `liquidity` | `bg-lf-cat-X-soft` with `text-lf-cat-X-on-soft`; `bg-lf-cat-X-on-soft`; `bg-lf-cat-X` | an asset type's badge, through `assetTypeBadgeClass()` (rule 11); a subtype's content dot, through `assetTypeBadgeDotClass()`; the type's colour as a fill or a mark |
| What has no category | `bg-lf-cat-unclassified` | «Not classified» in a chart (D11): a mark or a fill, never a badge |
| Series, X = `series-nav`, `series-book-value`, `series-cash-in` | `text-lf-X`, `bg-lf-X` | the net worth and a price line; the book value; the cash that comes in, while what goes out is `text-lf-secondary` (D14, D2) |
| Sides and kinds, X = `side-long`, `side-short`, `kind-garnet`, `kind-cocoa` | `text-lf-X`, `bg-lf-X`; `bg-lf-X-soft` with `text-lf-X` | the LONG and SHORT lots (D3); the kinds of a form no category's colour fits (D4). The text on the tint is the colour itself: there is no `-on-soft` |
| The neutrals of a drawing | `var(--lf-chart-grid)`, `var(--lf-map-empty)`, `var(--lf-map-hatch)`, `var(--lf-map-border)` (no utility); `bg-lf-track`, `border-lf-track-line`, `border-lf-track-outer`, `bg-lf-period`, `border-lf-period-line` | the axes and the grids (D15); a country with no data, always under its hatch (D12), and the borders of a map; the coupons: the stretch in which the security is yours, its life outside it, the chosen period (D18) |
| The tooltip | `bg-lf-inverse` with `text-lf-on-inverse`; `text-lf-warning-on-inverse`, `text-lf-danger-on-inverse`, `text-lf-info-on-inverse`, `text-lf-muted-on-inverse` | the inverted surface; coloured text inside it (Q10, rule 6) |
| Chart quadrants | `var(--lf-quadrant-efficient)`, `-volatile`, `-defensive`, `-stress` (no utility) | the four tints of the moving risk/return chart, through `chartNeutrals().trajectory`; no other use |
| Backdrops and shadows | `bg-lf-overlay` with `text-lf-on-overlay`; `shadow-lf-shadow`; `shadow-lf-shadow-card` | modal and tour backdrops (Q13), and text or icons on them (provisional); floating surfaces (Q8, rule 9); the cards of a page |
| The shell | `bg-lf-header`; `bg-lf-bar`, `text-lf-bar-text`, `text-lf-bar-muted`, `border-lf-bar-line`, `hover:bg-lf-bar-hover`, `bg-lf-bar-active`, `text-lf-on-bar-active`, `border-lf-bar-indicator`, `bg-lf-bar-logout`, `hover:bg-lf-bar-logout-hover`, `focus-visible:outline-lf-bar-focus`, `text-lf-bar-success`, `text-lf-bar-warning`, `text-lf-bar-danger` | the neutral header (D-T23); the green sidebar, one family in both themes (D-T17) |
| Controls and special surfaces | `bg-lf-switch-off`, `bg-lf-switch-knob-off`, `bg-lf-switch-knob-on`; `bg-lf-terminal`, `border-lf-terminal-line`, `text-lf-on-terminal`, `text-lf-terminal-prompt`, `text-lf-terminal-comment`; `bg-lf-mark`, `text-lf-on-mark`, `border-lf-mark-line`; `text-lf-ai`, `bg-lf-ai`, `bg-lf-ai-soft`, `border-lf-ai-line`, `text-lf-on-ai`; `var(--lf-art-hill-1)` and its siblings | the switch (Q2); the terminal (Q6); a highlighted result (Q7); the AI accent (Q11); the login illustration (N6), read in its `<style>` |

The installed app's title bar (`<meta name="theme-color">`) continues the sidebar, `#1b4334` in both themes (N2,
D-T24): static copies of it, and of a few roles, live outside `tokens.css` (see `palette.md`, «The shell»).

## The rules

### 1. Roles only

- A component writes only role utilities. Never a palette class (`bg-white`, `text-gray-500`, `bg-libre-green`), never a
  hand-written colour (hex, `rgb()`, `hsl()`, `oklch()`, a colour name) in markup, script or `<style>`.
- In a `<style>` block or a `style` attribute: `var(--lf-…)`, or `color-mix(in oklab, var(--lf-…) 70%, transparent)` for
  a translucent role. An arbitrary utility only reads roles: `shadow-[0_0_0_5px_var(--lf-tour-glow)]`.
- **The text role on the component's root** (`text-lf-primary`): in dark, `body` passes the legacy text colour
  down.
- **Every `border` names its role** (`border border-lf-subtle`): Tailwind 4 draws an unnamed border in `currentColor`.
- **A native field names its text and its placeholder:** an `<input>` of a text kind, a `<textarea>` and a `<select>`
  write `text-lf-primary` themselves, and `placeholder:text-lf-placeholder` when they have a placeholder, even where
  the parent already gives the colour. `app.css` colours the text and the placeholder of native fields in dark only
  while they carry no `-lf-` class: a field on roles falls back to the Tailwind preflight, the inherited colour and a
  placeholder at 50 % of it. Checkboxes, radios, ranges, file and colour pickers and the button kinds are exempt. The
  gate checks it (G6), but it cannot tell a ternary that gives a text role in each branch from one that gives it in
  one branch only: `{err ? 'text-lf-danger' : 'text-lf-primary'}`, never `{err ? 'text-lf-danger' : ''}`.
- **Class names stay whole literals.** Never `'bg-lf-' + x`: Tailwind would not generate it, and the gate could not
  see it.
- **The gate:** `src/themeRoles.gate.test.ts`. The ratchet (R1–R5: a new file starts with no legacy class and no colour
  literal, an existing one only loses them) and the grammar (G1 no `dark:` on a role, G2 no unknown role, G3 no mixed
  element, G4 no arbitrary colour that is not a role, G5 one property, one ternary (rule 4), G6 a native field names its
  text and placeholder roles). Run it alone with `node frontend/scripts/theme/theme-roles.mjs --check`, together with
  the Vitest file of the gate: the file checks more than the command line.

### 2. No `dark:` on a role

- A role already changes value with the theme: a `dark:` half is wrong (G1). If something must look different in dark,
  that is a role's value: ask for it («Asking for a new role»).
- Never read or watch the theme yourself: `isDarkTheme()` and `onThemeClassChange()` of `themeMode.ts`.

### 3. One element, one colour language (G3), and so is a chain of classes

- An element is all roles or all legacy: never a role utility and a palette class on the same element, or in the same
  class string. `app.css` exempts every element carrying a `-lf-` class from its legacy dark remap, so a mixed element
  keeps half of its old colours in dark.
- **A class prop** (`class`, `className`, `contentClass`, `triggerClass`, `fieldClass`, `tab.className`) puts the
  caller's classes on the component's element, beside its own. The caller passes layout (`mb-4`, `shrink-0`), not
  colours. A caller that needs another colour gets a variant prop (`variant="danger"`), not a colour through the chain.
- **A colour in a component's `<style>` beats every utility**, a caller's included: `<style>` sits outside Tailwind's
  layers. Keep in the markup the colours a caller may override.

### 4. One property, one ternary (the Tailwind 4 order)

- Two base utilities that set the same property on one element come out **sorted by name**, and the later one wins:
  their order in the `class` string does not count. `border-lf-input`, always on, beat `border-lf-focus`, set only while
  open, and an open select lost its focus border.
- So the idle and the state colour of one property are the two branches of **one** ternary, and the idle `hover:` sits
  in the idle branch: `{open ? 'border-lf-focus' : 'border-lf-input hover:border-lf-input-hover'}`.
- Variants (`hover:`, `focus:`, `aria-*:`) come after the base utilities and add specificity. A state that must beat a
  colour the caller passes is a variant: `aria-invalid:border-lf-danger`.
- **The gate checks it (G5):** two role utilities on one colour utility with the same variants, in one element, one of
  them always on — the static classes, a `{…}` that does not branch, or an UPPER_CASE string constant, the file's own or
  imported. A `class:` directive and a branching `{…}` or `${…}` are the conditions. Two conditions are never
  compared: they may exclude each other. What it cannot see: a class prop, a variable that is no UPPER_CASE constant,
  an object of a table such as `toneClasses.ts`.
- Details: devWiki
  [`problems/tailwind4-same-property-utilities-sorted-by-name`](../../../LibreFolio_devWiki/wiki/problems/tailwind4-same-property-utilities-sorted-by-name.md).

### 5. Contrast: the WCAG minimums, in both themes

- **Text 4.5:1** (WCAG 1.4.3), **3:1 when it is large**: 24 px, or 18.66 px in bold. The one large text that needs it is
  the initial on an owner's disc in the semi-donut, 19 px bold (GR-D32): the first eight discs still reach 4.5:1, the
  shades after them 3:1. **3:1 for what is not text** (WCAG 1.4.11): the boundary of a field, a focus ring, a
  selected fill, a mark.
- The roles keep these minimums by construction, **on the pairs the gate measures**: `CONTRAST_PAIRS` in
  `src/themeTokens.gate.test.ts`, in both themes. `KNOWN_EXCEPTIONS` holds one case, the empty land of the world maps
  (its hatch and its borders: a background, not a datum); an entry needs the designer's or the developer's reason and its
  date.

| Foreground | On | Minimum |
|---|---|---|
| `text-primary`, `text-secondary`, `text-muted`, `text-placeholder` | `app`, `page`, `header`, `card`, `panel`, `field` | 4.5 |
| `link` | `app`, `page`, `card`, `panel` | 4.5 |
| `success`, `warning`, `danger`, `info` | `app`, `page`, `header`, `card`, `panel`, `field` | 4.5 |
| `gain`, `loss` | `app`, `page`, `header`, `card`, `panel`, `field` | 4.5 |
| `X`, `X-on-soft`, `text-muted`, `text-primary` | the tint `X-soft` of each state X | 4.5 |
| `donate` | `app`, `page`, `header`, `hover` | 4.5 |
| `on-brand` | `brand`, the sidebar | 4.5 |
| `on-action` | `action`, `action-hover` | 4.5 |
| `on-status` | `success`, `warning`, `danger`, `info`, and the hovers `success-hover`, `warning-hover`, `info-hover` | 4.5 |
| `on-danger-solid` | `danger-solid`, `danger-hover` | 4.5 |
| `on-checked` | `checked` | 4.5 |
| `text-on-inverse` and the four `-on-inverse` | `inverse` | 4.5 |
| `on-overlay` | the backdrop `surface-overlay`, composited over each of `app`, `page`, `header`, `card`, `panel`, `field`; the backdrop is the same in both themes | 4.5 |
| `link` | the tint `selected`, composited over `app`, `page`, `header`, `card`, `field`: **never over a `panel`** | 4.5 |
| `text-primary`, `text-secondary` | the tint `selected`, composited over `app`, `page`, `header`, `card`, `panel`, `field` | 4.5 |
| `mark-text` | `mark-bg` | 4.5 |
| `terminal-text`, `terminal-prompt`, `terminal-comment` | `terminal-bg` | 4.5 |
| `ai` | `ai-soft`, `card`, `panel` | 4.5 |
| `on-ai` | `ai` | 4.5 |
| `border-input`, `border-input-hover` | `app`, `page`, `header`, `card`, `panel`, `field` | 3 |
| `focus` | `app`, `header`, `card`, `panel`, `field` | 3 |
| `checked` | `card`, `panel`, `field` | 3 |
| `switch-knob-on` | `checked` | 3 |
| `X-on-soft` | `card`: the text of a chip or a button inside a banner (rule 12) | 4.5 |
| `X-on-soft` | its own `X-line`: the dismiss ✕ of a toast or a banner, hovered | 3 |
| `link` | the tints `X-soft`: a link inside a banner | 4.5 |
| `focus` | the tints `X-soft`, and the lines `X-line` under a hovered dismiss | 3 |
| `warning`, `info` | `danger-soft`; and `info` on `warning-soft`: the icon and the chip edge of a row inside a banner of a worse state | 3 |
| `cat-X-on-soft` | its tint `cat-X-soft`: an asset type's badge | 4.5 |
| `cat-X` | `card`: every category, 3:1 at least (round 3) | 3 |
| `cat-stock`, `cat-fund` | `card`, `hover`, `info-soft`, `success-soft`, `danger-soft`, and `selected` over the card: the word of a grid's cell (rule 11) | 4.5 |
| `info-on-soft` | `hover`, `success-soft`, `warning-soft`, and `selected` over the card: the rate of an imported pair | 4.5 |
| `cat-stock-on-soft`, `cat-bond-on-soft`, `cat-commodity-on-soft`, `cat-real-estate-on-soft`, `cat-crypto-on-soft`, `cat-liquidity-on-soft` | `cat-etf-soft`; and `cat-real-estate-on-soft` on `cat-crowdfund-soft`: the content dot of a subtype | 3 |
| `series-nav`, `series-book-value`, `series-cash-in` | `card` | 4.5 |
| `side-long`, `side-short`, `kind-garnet`, `kind-cocoa` | `card`, and their own tint `-soft` | 4.5 |
| `cat-unclassified`, `track-line` | `card` | 3 |
| `map-hatch`, `map-border` | `map-empty`; and `map-border` on `card`: the empty land of a world map | 3, a declared exception (1.22–1.73:1) |
| `text-primary`, `text-secondary` | `panel-hover`, `neutral`, `kind-garnet-soft` | 4.5 |
| `X-on-soft` | `panel-hover`: the text of a state on a hovered panel (GR-D33) | 4.5 |
| `focus` | `kind-garnet-soft` | 3 |
| `bar-text` | the sidebar, its hover, the active item, the logout button and its hover | 4.5 |
| `bar-text-muted`, `bar-warning` | the sidebar and its hover | 4.5 |
| `bar-active-text` | the active item, the sidebar, its hover | 4.5 |
| `bar-indicator` | the sidebar, the active item | 3 |
| `bar-focus` | the sidebar, its hover, the active item, the logout button | 3 |
| `bar-success`, `bar-danger` | the sidebar and its hover | 3 |

- **A pair not in the list is not promised:** a state on another state's tint (but a row's icon in a banner of a worse
  state, above), a text on a translucent colour. If your design needs one, ask for the pair to be measured and added.
- **On `neutral` and on the hover of a panel** (`panel-hover`) the text is `text-lf-primary` or `text-lf-secondary`: the
  muted text falls to 4.01 and 3.69:1 there (D6, D7), and `link`, `info`, `gain` and `loss` fall short too. A muted caption
  inside a hovered panel turns secondary with it: `group/<name>` on the panel, `group-hover/<name>:text-lf-secondary` on
  the caption, `group-hover/<name>:text-lf-primary` on a link or a signed figure (GR-D29), and on the text of a state its
  own `-on-soft` (GR-D33). The gate refuses `text-lf-muted` on `bg-lf-neutral` in one class string, and the neutral grey as
  a hover anywhere, as `hover:bg-lf-neutral` or in a CSS rule on `:hover`.
- **On a selected row, option or chip** (`bg-lf-selected`), the text is `text-lf-primary`, `text-lf-secondary` or
  `text-lf-link`, and `link` never on a `selected` that lies on a `panel` (4.21:1 in dark): there a link is primary,
  underlined. A badge with that tint on a selected row is the same case, 4.04:1 over the dark card: its text is primary, and on a
  row not chosen it turns primary under the pointer, `group-hover/<name>:text-lf-primary` (4.21:1 on the hover's colour,
  GR-D41; `IdentifierPrimaryChooser`). **The muted text fails there** (4.37:1 over the dark card, 3.95:1 over a panel; a lighter tint would not
  cure it): a muted caption of a row becomes `text-lf-secondary` while the row is selected or highlighted (D5), with one
  ternary on the caption (`HINT_ON_TINT` in the planner). Over a panel a warning, a danger, an info and a sign fail
  too (3.95–4.02:1 in light): a status takes its `-on-soft`, a signed figure the primary text. The selects of `ui/select` do
  it for every option, a caller's snippet included, with one rule in their `<style>`:
  `[data-highlighted='true'] :global(.text-lf-muted) { color: var(--lf-text-secondary) }` (`TreeSelect`: its active and
  hovered options); so does `DataTable` for its selected, highlighted and analyzed rows, HtmlCell cells included. A new
  list that tints its rows does the same, and publishes the state it keys on. A selected chip
  under the pointer: `hover:bg-lf-checked/20 hover:text-lf-primary` — the link green on that deeper tint falls to
  3.98:1.
- **A translucent background** is measured composited over the opaque surfaces it lies on (the `over` field of a pair,
  as the backdrop is).
- **A translucent tint under a fixed cell** (a sticky column) lets what scrolls beneath show through, and is painted
  twice where the cell repaints its row's background: put the tint over an opaque surface. A `DataTable` row paints the
  card and, over it, its state's tint in one image layer, `--dt-row-tint` (registered in its `<style>`), and its fixed
  cells inherit both layers. A list that tints its rows through `getRowClass` sets `--dt-row-tint` on the row, never the
  row's `background` (`AssetTable`, the inactive asset). A tint that is opaque, such as an `X-soft`, may take the card's
  place instead, with `background-color` alone: the image layer stays above it, so the row still answers the pointer and
  the selection (`RiskReturnLevel`, the portfolio and the benchmark). A row class of `DataTableRow` itself changes the
  row's opaque base, `--dt-row-base` (`row-in-period`, the coupons of the chosen period): the pointer, the highlight and
  the choice still add up on it.
- **What no pair can hold:** the switch turned off is recognised by the edge of its knob, and a translucent colour that
  is no role (`bg-lf-bar-danger/20`) has no role to compose. Both are checked by hand.

### 6. Inside a tooltip, the other theme's colour (Q10)

- The tooltip inverts its surface (`bg-lf-inverse text-lf-on-inverse`), so a coloured text inside it takes the colour
  of the other theme: `text-lf-warning-on-inverse`, `text-lf-danger-on-inverse`, `text-lf-info-on-inverse`,
  `text-lf-muted-on-inverse`. **Never `text-lf-danger` inside a tooltip:** on the inverted surface it fails.
- The gate keeps each `--lf-X-on-inverse` equal to the other theme's `--lf-X`.
- `src/lib/components/ui/feedback/Tooltip.svelte` draws the surface, the text and the raised shadow. HTML built for a
  tooltip (`src/lib/features/fx/fxConversionHelper.ts`, `src/lib/features/assets/providerProbe.ts`) uses the same
  roles in its `style`, as `var(--lf-…-on-inverse)`.

### 7. Gain and loss are not success and error

- `text-lf-gain` and `text-lf-loss`: the sign of a financial figure, such as a P&L, a return, a price change or the
  timing effect. A signed figure takes its text colour from `signTone(value, surface)` of `toneClasses.ts`, never from
  a ternary of its own: zero is neutral, neither gain nor loss, and a missing figure is the caller's. The classes are in
  `SIGN_TEXT` (the bars in `SIGN_BAR`).
- **A badge with a sign is an outline on the card; only a state fills its badge** (D9): `SIGN_BADGE`, the figure's
  colour with `border-lf-gain-line` or `border-lf-loss-line` on `bg-lf-card`. So «Income» beside «Saved» never reads as a
  state.
- **An arrow or a sign, never both**: where an arrow or a trend icon says the direction, the figure has no `+` or `-`
  (`▲ 1.23%`, `▼ 1.23%`); where there is none, the sign stays (tables, the amount in brackets beside a price). Draw it with
  `TrendFigure` (`ui/display/`), which also gives a screen reader the direction in words.
- **Beside an arrow, the figure shown decides, not the value under it**: a change that reads `0.00%` has no arrow and the
  neutral colour, `-0.001%` too. Round it once (`roundPercent`, `roundPrice`) and give that number to the figure, the
  arrow and the colour. Each figure follows its own digits: `▼ 0.0012 EUR` may stand beside a neutral `0.00%`.
- `success` and `danger`: the outcome of an operation or a check, such as saved, failed or invalid.
- Two greens since round 5 (D9): the gain is a leaf green, the success a pine in light and a mint in dark, ΔE00 13 or
  more apart, so one in place of the other shows on the screen. The loss still takes the value of `danger`, as a role of
  its own. Never use one for the other.
- Neither colours a category of a chart (GR2).

### 8. Focus is always visible

- Every interactive element shows the keyboard focus:
  - buttons, links, items: `focus-visible:outline-lf-focus`;
  - fields: `focus:border-lf-focus` with `focus:ring-lf-focus`;
  - on the green sidebar: `focus-visible:outline-lf-bar-focus`.
- Never `outline-none` without one of them. The focus colour reaches 3:1 on every neutral surface (rule 5).
- Focus wins over hover: write it as a `focus:` variant, which comes after `hover:` (rule 4).

### 9. Floating surfaces: the raised border and the shadow (N3, Q8)

- A modal, a dropdown, a menu, a popover: `bg-lf-card border border-lf-raised`, a shadow size and `shadow-lf-shadow`.
  A card on a page: `shadow-lf-shadow-card`.
- **A modal uses `src/lib/components/ui/modals/ModalBase.svelte`**: the backdrop `bg-lf-overlay`, the card, the 1 px
  raised border, the raised shadow. It frames every modal the same way; do not draw a second frame inside it.
- **A modal about a destructive or irreversible change** takes `tone="danger"` on `ModalBase`: a 2 px
  `border-lf-danger-line` frame, in one ternary with the raised border, published as `data-tone`. Never a border colour
  in `contentClass`: a role sorting before `border-lf-raised` would lose (rule 4).

### 10. State for tests, not colours

- Publish the state as `data-state` or `aria-*` (`aria-invalid`, `aria-selected`, `aria-checked`, `data-active`) and
  let tests read it. Never select or assert by a colour class: the classes change whenever the colours do.
- A colour an E2E test must measure is compared with the role resolved in the page, never with a hex: see
  `expectComputedBorderColor` in `e2e/transactions/transactions-modals.spec.ts`.

### 11. Categories outside the charts

- **An asset type has roles** (round 3, §1.9): `--lf-cat-<key>` for each of the eleven types and the cash, the key in
  lower case with `_` → `-`, with its badge tint `-soft` and its badge text `-on-soft` ([`palette.md`](palette.md),
  «Categories»). A badge takes them from `assetTypeBadgeClass()` of `src/lib/utils/assetTypes.ts`, never written by
  hand: a subtype in its **family's** colour (every `ETF_*` the ETF's blue, `CROWDFUND_REAL_ESTATE` the
  crowdfunding's), and a **dot** in the colour of what it contains, like its icon's pastille:
  `assetTypeBadgeDotClass()`, `bg-lf-cat-<content>-on-soft`, 4.49:1 at least on the family's tint (`ETF_MONETARY`'s
  dot is the cash). The charts draw the same roles: since DV-11 a type colour lives once, in `tokens.css`, and
  `categoryColor` reads it («Charts»); the Designer Lab edits it as that role.
- **Sectors and countries** have no roles: a chart takes `categoryColor`. **The kinds a badge tells apart by hue alone**
  (`KIND_TONES`, `STATUS_TONES.fileSet.combined`) take the roles of the nearest category: reuse the entries, never copy
  their classes.
- **A kind that a form, a grid or a bar tells apart by hue** (round 5, D4) borrows a category's colour, so no screen has a
  hue of its own. Beside each colour there is always a word or an icon. Two kinds that meet on one screen never share one:

  | Colour | The kinds it marks |
  |---|---|
  | `cat-stock` (violet) | a pair being split (Bulk), a measurement, the preview line of the data editors, an installed signal |
  | `cat-fund` (indigo) | a pair whose two rows are both new; the Frankfurter exchange rates |
  | `cat-etf` (blue) | an image file; the ECB's exchange rates |
  | `kind-garnet` | the second transaction of a merge, beside the first in `info` |
  | `kind-cocoa` | a fixed exchange rate |

  An asset's event is no kind of this table: its tile wears the colour of the price tooltip, a dividend `cat-crypto`, an
  interest `cat-stock`, a split, an adjustment and a maturity neutral (D17, GR-D40).

  A colour with a meaning keeps its role: a rate written by hand is `warning`, the portfolio and the benchmark of a table
  `info` and `warning`. The bar «Where the time went» has eight steps, each with its role in `BackendTimingBar.svelte`.
- **The full green stays the brand's, a gain's and a success's** (round 3, §1.1, rewritten in round 5). Three hues of the
  categories come near it, and each is at least ΔE00 10 from the gain and from the success: the cash, a teal (9.5 from the
  success in dark, GR-D18); the bond, an olive; and the held asset in light, a slate that the test counts in the green
  band but is no green. SHORT is an
  olive too, and is no category. Violet, indigo, pink and fuchsia are categories, never states; the AI violet is not a
  category: it has the `ai` roles (Q11).

### 12. Notices: toasts, banners, their chips, and how serious a problem is (round 3)

- **Four states, one meaning each** (the developer, 17/10): **red** (`danger`) for a real error, one that stops a
  calculation or makes it wrong; **amber** (`warning`) for missing or incomplete data, which once supplied lets the work
  go on; **blue** (`info`) for information and notes; **green** (`success`) for a success. How serious a problem is gets
  decided condition by condition where it is raised, never by the component that draws it: the data-quality banners
  draw the severity the backend sends, through `DATA_QUALITY_TONE` (`error` → `danger`), a grouped banner in the tone of
  its worst issue and each row in its own.
- **A toast is a tint, like a banner:** `STATUS_TONES.toast` — the `X-soft` fill, the `X-line` edge, the text in
  `X-on-soft` and the icon in `X`; its dismiss button and its countdown in `X-on-soft`, the dismiss hovered on `X-line`.
- **A chip or a button inside a banner** stands on the card (proposal a): `STATUS_TONES.bannerChip.X` — `bg-lf-card`,
  an edge in `X` (T3-b: her `X-line` measured 1.1–1.6:1, under the 3:1 of a control's border), the text in
  `X-on-soft`, and its `hover`, `bg-lf-X-soft`, for a control only (a pill that is no control takes none). The PAC's
  neutral secondary buttons stay neutral: `bg-lf-card border-lf-raised text-lf-primary`.
- **No opacity on a notice's text or icons:** a quieter line is smaller, never translucent; a dismiss button is in
  `X-on-soft` at rest, never at `opacity-60`, with the focus ring of rule 8. A link inside a banner is `text-lf-link`,
  underlined.
- **A notice with no box** (the BRIM notices, on the card) is measured on the card, never on a tint it does not draw.

### 13. Buttons: one recipe, the variants and their roles

- **Every button takes its look from `buttonClasses()`** (`src/lib/components/ui/button/buttonClasses.ts`), through
  `Button` or directly where a component cannot reach. Its colours are literals of roles; a state's colours come from
  `BUTTON_TONES` and `STATUS_TONES.bannerChip` of `lib/theme/toneClasses.ts`, imported, never copied. `class` on a
  `Button` carries size and position only: a colour there is refused by the button gate, because the colour gate cannot
  see a class passed as a property. The behaviour and the gate: `.claude/rules/frontend.md`, «Buttons».
- **The variants**, by what the button does:

  | `variant` | Roles | When |
  |---|---|---|
  | `primary` | `bg-lf-action` `text-lf-on-action`, hover `bg-lf-action-hover` | the one main action of a dialog or a page |
  | `secondary` (default) | `border-lf-input` `bg-lf-card` `text-lf-secondary`, hover `bg-lf-hover` `text-lf-primary` | every other action with a word |
  | `ghost` | `text-lf-muted`, hover `bg-lf-hover` `text-lf-secondary` | a light action, an icon in a row; a muted one |
  | `ghost-strong` | `text-lf-secondary`, hover `bg-lf-hover` `text-lf-primary` | a light action that reads as text (the header's controls) |
  | `danger` | `text-lf-danger`, hover `bg-lf-danger-soft` `text-lf-danger-on-soft` | a destructive action in a light place: a delete icon, a «Reset all» |
  | `danger-solid` | `bg-lf-danger-solid` `text-lf-on-danger-solid`, hover `bg-lf-danger-hover` | the confirmation of a destructive change (`ConfirmModal` with `danger`) |
  | `warning` | `bg-lf-warning` `text-lf-on-status`, hover `bg-lf-warning-hover` | the confirmation of a warning (`ConfirmModal` with `warning`, «Discard and close») |
  | `ai` | `bg-lf-ai` `text-lf-on-ai`, hover `bg-lf-ai/90` (the palette has no hover step of the accent) | an action of the AI accent (Q11): AI Export's «Prepare», «Copy anyway», «Copy the ready text». A choice inside the AI panel is a segment with `tone="ai"` (below) |
  | `link`, `link-muted` | `text-lf-link` (underlined on hover); `text-lf-muted`, the link's colour on hover | a link written as a button; the guide's icon (`DocsLink`) |
  | `chip` | `STATUS_TONES.bannerChip[tone]`: `bg-lf-card`, an edge in the state, the text in `X-on-soft` | a control inside a banner; `tone` is mandatory |
  | `bar-ghost`, `bar-solid`, `bar-link` | the sidebar's own roles (`text-lf-bar-text`, `bg-lf-bar-logout`, `text-lf-bar-muted`) | only on the green sidebar, with the bar's focus colour |

- **`tone`** gives a state's colour: `ghost` in it (`BUTTON_TONES.ghost`), the chip of a banner, the fill of a pressed
  toggle. **`tint`** is what the button stands on: a state's fill (the ✕ of a toast or a banner: the fill's text, the
  hover a step down) or `current`, a fill of another colour whose text it inherits.
- **`outline`** (with `pressed`): a toggle drawn by its edge, on `bg-lf-card` `border-lf-input` `text-lf-primary`, off
  `bg-lf-panel` `border-lf-subtle` `text-lf-muted`. Use it for the legend of a chart, where each button is one of its
  lines and the line's colour is its swatch; a filter with a swatch elsewhere stays a `pressed` toggle. Never with
  `segment` or `tone`.
- **`tone="ai"`** (a segment only): pressed `bg-lf-card` `text-lf-ai` with the card's shadow, on the panel's track. Use
  it for a choice inside the AI panel (category, detail level, period); anywhere else it throws.
- **A toggle** (`pressed`) replaces the variant: pressed `border-lf-checked bg-lf-checked text-lf-on-checked`, idle the
  secondary edge in muted text. **A segment** has no border, so the width never moves: alone `bg-lf-panel`, pressed
  `bg-lf-checked`; joined in a `ButtonGroup` `bg-lf-card` and muted, with the group's border and dividers in
  `border-lf-subtle`.
- **Shapes, not colours**: `pill`, `compact` (one step less padding), `dense` (a 24 px finger target), `inline` (in a
  line of text), `truncate` or `wrap`, and `spread` (a button as wide as its row, with `class="w-full"`: the content
  from the left edge, the ▾ of `expanded` or `menu` at the right). `dashed` is the row that adds something or shows
  more, on `secondary` and `chip` only: dashed means «add», never «off».
- **A colour that belongs to the data is content, not the button's fill**: a lot state or a series in a filter is a
  swatch in `leading` beside the word, and the button keeps its variant (a toggle `pressed`, `outline` in a chart's legend). The official colours of an
  external brand (`supportLinks.ts`) are the one case no variant draws: those buttons stay hand-written, in the gate's
  `EXCEPTIONS`.
- **Off and busy** are drawn by the base for every variant: `opacity-50` and the not-allowed cursor, the hover colours
  only on a live button (`not-disabled:not-aria-disabled:hover:`). Never a grey of its own for an off button.
- **The focus** is the page's `outline-lf-focus`, outside the button, inside it on a segment; on the sidebar the bar's
  `outline-lf-bar-focus`, inside (rule 8).

### 14. Tables on a narrow screen: they scroll inside their card

Developer decision, 04/12/2026: on a phone a table keeps its columns and **scrolls sideways inside its card**, now and
for good. The tables are built for it.

- **A column's minimum width is the width it keeps on a phone.** `ColumnDef.minWidth` of `DataTable` (or the minimum
  width of a plain table's column) is the narrowest width at which the column still reads. On a narrow screen the table
  keeps it, grows as wide as its columns need, and the card's table wrapper scrolls (`overflow-x: auto`). Choosing a
  `minWidth` is choosing how wide the table gets on a phone.
- **The card scrolls, never the page.** The page never scrolls sideways; every table lies inside the page; a table that
  fits its card keeps fitting it; a wider one scrolls inside its own card. Examples: in the Rebalancer at 375 px the card
  is 292 px wide, the orders 811 px and the ledger 630 px, and both scroll inside the card, as «Maximum acceptable cost»
  and the allocation do.
- **No phone layout of its own for a table.** Do not hide columns, wrap cells to fit or draw a second layout to avoid the
  scroll. A table that a phone really cannot use is a design question for the developer, not a fix to make alone.
- **What a test checks:** the page's sideways overflow is 0, every table lies inside the page, a wide table's wrapper
  scrolls (`scrollWidth > clientWidth`): as `e2e/tools/rebalancer-phone-layout.spec.ts` does.

## Charts

A chart draws on a canvas from options built in TypeScript, so its colours are values, taken from `lib/theme/` at each
draw. Owner: DV.

- **Categories, one colour per key (GR1):** `categoryColor(kind, key, dark)` of `chartCategories.ts`, never by rank.
  - An asset type or a sector keeps its colour in the pie and the history, in the legend and the tooltip, in every
    portfolio, broker and period.
  - A subtype resolves to its family with `assetTypeFamily()` (`src/lib/utils/assetTypes.ts`), then takes a shade of the
    family's colour: `familyShade()` of `chartShades.ts`, with the poles of `shadePoles(dark, card)` (GR4). Light theme:
    toward white at 15, 30 and 45 %; dark theme: toward the card at 18, 32 and 45 %. From the fourth subtype (the ETF
    family has six) they stay toward white in light, halfway between the first three (7.5, 22.5 and 37.5 %, GR-D4: the
    colours of round 5 are already deep), and in dark the same steps go toward white (DV decision 2). Past the sixth the
    cycle starts again.
- **The full green is no category's (round 3, §1.1, rewritten in round 5).** It belongs to the gain and the success, as
  red belongs to the loss, and the brand green to the primary actions. The exceptions are named in the test
  (`chartCategories.test.ts`): the teal of the cash and of the sixth country, the olive of the bond, of the utilities and
  of the eleventh country, the slate of the held asset in light, each ΔE00 10 or more from the gain and from the success.
  One is nearer: the cash in dark, 9.5 from the success (GR-D18), a state and a category that never share a chart or a
  legend. «Unclassified» is a neutral that steps back. **A list made for the lines of one chart, such as the signals', takes no HSL hue from 75° to
  175°** (round 5, §4): a line there would read as a gain.
- **Close colours have a name.** Since round 5 no two colours of a table are under ΔE00 10 where they meet. A pair the
  designer would keep between 5 and 8 is a named exception of the distinguishability test, told apart by the legend and
  the tooltip.
- **Categories without a key (GR5):**
  - the owners of the semi-donut: by their key (the user id), never by the order of the data. Sorted by key, they take
    `sequenceColor()` over `CATEGORY_SEQUENCE`, the first eight asset types, with the poles of `shadePoles()` (§1.5);
  - the lines beside the net worth's: `growthBrokerColor()` over `LINE_SEQUENCE`, eight asset types without the «hold»
    one, whose slate is too near `--lf-series-nav` (round 5, GR-D3): the brokers of the Growth chart by index, the assets
    of a portfolio by weight, in their lines, in the allocation pie and in its history alike;
  - the countries of the geography history: `countryColors()` (`sequenceColor()` over `COUNTRY_SEQUENCE`), fourteen
    colours of their own since round 5 (GR-D9, `COUNTRY_COLORS`), no longer the types' and the sectors'. A
    country has no fixed colour: its place in an order decides, so two charts that must agree are handed the
    same order (a profile's bars and «Area»: `mapColorOrder`, by `rankByAverageWeight` as the history ranks);
  - a sequence names categories (`CategoryRef`), never colours: the tables are the only colours of the file (C2);
  - past the end of a sequence, the same colours one shade further, never a silent repeat.
- **What has no data is hatched (D11, D12, GR-D10):** the engine's `Unknown` (`isMissingCategory`) and the planner's
  uncategorised remainder, by their key and never by their colour, which a short, an asset with no rank and a country
  filed under `Other` wear too. `noDataFill(dark, element)` fills a slice, an area or a bar;
  `NO_DATA_BACKGROUND` a tooltip's dot or a legend in HTML. Always opaque: the line reaches 3:1 on the card only whole.
  **On a world map it is lighter** (`emptyLandFill`, the developer, 28/12/2026): there it is the background, often most of
  the map, and the eye must go to the countries with a weight.
- **Scales, values of their own (round 3, §1.6):**
  - the world maps: `GEO_CHOROPLETH_SCALE` (`chartPalettes.ts`), six blues, the same on the Dashboard, the asset page
    and the PAC; the countries with no data: `emptyLandFill()` (`missingHatch.ts`), as the series' own
    fill, so ECharts draws it under every country without a value and neither the scale nor a tooltip counts one;
  - the correlation matrix: `CORRELATION_SCALE`, red ↔ neutral grey (round 5) ↔ cobalt, no longer on roles; the value in a cell is
    pure black or pure white, whichever reads best (`CORRELATION_CELL_TEXT` through `readableOn()`).
- **The PAC's bars, «ideal vs actual»:** the ideal in its own neutral grey, `PAC_EXPOSURE_COLORS.ideal` of
  `chartTheme.ts`; the actual weight in its row's category colour, a subtype in a shade of its family (§1.7).
- **The type colours outside the canvas** (§1.9, decision A): the HTML that draws a type reads T's roles
  `--lf-cat-<type>` (`bg-lf-cat-etf`; `-soft` and `-on-soft` for a badge), as the cash bar of the Dashboard's
  net-worth card does. The charts read the same roles (DV-11): `categoryColor` takes a type's and the cash's
  colour from `--lf-cat-*` through `pageRoles` of `roleColors.ts`, so one edit of the role reaches badges and charts.
- **Roles in a chart:** `chartRoles(dark, scope)` of `roleColors.ts` reads `--lf-*` on the chart's own element at each
  draw: `color(role)`, and `readableText(background)` for a label over a fill.
- **Neutrals on roles (B4):** axes, grids and rules, labels, tooltip boxes, pointers, and the gaps and rings in the
  card's colour come from `chartNeutrals(dark, scope)` of `chartTheme.ts`, taken once per draw on the chart's own
  element:
  - text by its shade, as the interface's classes were migrated: `primary`, `secondary`, `muted`;
  - a tooltip box is a popover: the card, the raised border, the primary and the muted text;
  - the axes and the grids `--lf-chart-grid` (round 5, D15); separators and frames `subtle`; reference lines, pointers and
    leader lines `input`;
  - always name a tooltip box and an axis pointer: ECharts' own are white and grey in both themes.
- **A text drawn by hand, a legend, a name on a coloured tile** (developer decision, 30/12/2026) have one helper each, so
  that the colour follows the theme and the font is the charts':
  - `drawnText()` of `lib/components/charts/drawnText.ts` for any text a custom series draws. A `color` written by hand is
    ignored there without a word, and the text comes out black;
  - `legendColours()` of `lib/components/charts/legendColours.ts` for a legend, its switched-off entries, arrows and pages;
  - `treemapTileLabel()` of `lib/theme/chartColorScales.ts` for a name written on a tile of any colour.
  The gate `drawnChartText` refuses a chart that skips the first two.
- **One series, one role, in the card and in the chart (round 5):** the net worth and a price `--lf-series-nav`, the book
  value the bronze `--lf-series-book-value`, the cash `--lf-cat-liquidity`, money paid in `--lf-series-cash-in` (the card,
  the deposits, the area of the contributed cash: GR-D27). Areas are judged as they show, at 27 % on the card. An income
  event has one entry, `INCOME_EVENT_COLORS`, in the Growth chart, in the lots and in the event tooltip's badge; an event
  that is no income is neutral. A lot's state wears its status role: open success, partial warning, closed «other».
- **Who wrote a value, one look on every timeline of the profile (round 5, GR-8):** a source a circle in `--lf-series-nav`, a
  hand a diamond in `--lf-info`, the value from before the profile a hollow, dashed neutral; never by colour alone. A band
  is `versionTint` of that colour, with its words on the roles that read there (`PROFILE_TIMELINE_COLORS`: `sourceText`,
  `handText`, `beforeText`). A figure in a band is whole or left out, only free text is shortened (GR-D45).
- **Series, states and signs:** the named pairs of `chartTheme.ts`, read with `themed(pair, dark)`, on the nearest role
  since D-T28 (`seriesRoles.ts`, parity-gated against `tokens.css`; a string the same in both themes is a getter of the
  active theme); the PAC's ideal weight is the designer's own value. Computed scales are in
  `chartColorScales.ts`, alpha in `colorAlpha.ts`, contrast in `contrast.ts`.
- **Redraw** when the theme changes (`onThemeClassChange`) and when the Designer Lab edits a colour
  (`onChartColorsChange`, contract C4). A chart that otherwise updates its data only must rebuild its options at that
  signal, or its colours do not change (TD-1b: `GrowthChart` calls `renderChart(true)`).
- **Never a hex in a chart component, and never a category colour changed locally:** a change of the designer's
  list goes back to her, and lands in `chartCategories.ts`.
- **A colour the user picked stays the user's** (signals, DV decisions 6 and 7; round 5, GR-D8): a signal saved with a
  proposed colour, one of the lists or of the six earlier ones, is drawn with that position's value in the theme in
  use; any other colour is drawn as saved, and nothing saved is rewritten. Draw a saved signal colour only through
  `signalColour.ts`, before any role colour is resolved.

## Mockups

A mockup shows the developer what a change will look like, so it is made of what the app is made of, never of HTML
and colours written from scratch: then what is approved looks like what ships.

- **Start from today's screen** and make the smallest change that does the job, at three widths (phone, tablet,
  desktop).
- **Built by a small script from the repository**, so the mockup reads the app's own files instead of copying values:
  a template plus a `build.py` beside it. The model is the journal's
  `Release_2/Phase_1.5/04_profileTimeline/mock/tools/build.py`:
  - **colours:** it inlines `frontend/src/lib/theme/tokens.css` (without its `@theme inline` block), so every colour
    is a `var(--lf-…)` and both themes work (the `dark` class on `<html>`). Never a hex;
  - **icons:** it reads the lucide icons of the locked package (`frontend/node_modules/lucide-svelte`) into a sprite;
  - **charts:** it inlines `frontend/node_modules/echarts/dist/echarts.min.js`, and the chart is built like the real
    one: everything in scale, the detail through ECharts' zoom, never a point drawn off scale.
- **The pieces look like ours:** the app's Tailwind classes do not exist in a page on its own, so each component is
  drawn with a little CSS on the roles, copying the structure and the measures of the real component (its markup,
  paddings, radius, states), not imitated by eye.
- **A choice of colour is shown, never listed.** The options stand on the real piece of the screen, in both themes side
  by side, never as a row of swatches or hex codes. Contrasts and distances are computed by the page from the values
  drawn, never typed. An option not chosen is never dimmed (it would change the colour being judged): an edge and a
  word mark the chosen one. A choice that shows in several places is shown in all of them together.
- **What is compared stays in sight** (developer, 22/12/2026): the controls that switch between the options sit in a header
  that stays visible while the page scrolls, compact on a phone, so comparing never means going up and down. One question
  at a time: choosing it shows its options and scrolls to its example.
- **Every question has its example:** each question put to the developer has a control and a place on the page where the
  difference shows, with one line saying what to do and what to look at. The proposal is marked. What needs no answer
  comes after, under a title that says so.
- **Offline:** no CDN; what the mockup needs is inlined or read from the repository.
- **A gap is said:** where the mockup cannot reuse a piece, a note beside it says so, so the gap is not mistaken for
  the design.

## Judging a colour value

For whoever proposes a value or checks the designer's; a component never needs it, it takes a role.

- **Measure where colours meet, not all against all.** One matrix of the whole palette is full of false alarms: two
  colours of two different charts never touch. The places that count: the asset types (pie, bars, badges); the
  Dashboard's figures and its growth chart; the lots table with its states, LONG and SHORT; the price chart with its
  signals; the sectors; the countries; the steps of a form that uses hues as steps. A new screen is a new place: list
  what can be on it at once.
- **The distance is ΔE00:** under 5 two colours are confused; from 5 to 9.9 they are near, acceptable only when the
  shape differs too; from 10 they are distinct. The functions are in
  `src/__tests__/colorDistance.ts`; the limits a test holds and its named exceptions in `chartCategories.test.ts`; the
  places where colours meet, each with its list and its limit, in `src/__tests__/colourContexts.ts`: a new place is a new
  row there. `colourContexts.test.ts` judges them, and the designer's workbench draws them, with the values to judge
  beside the ones in use (`scripts/visual_review/README.md`, «The designer's workbench»).
- **A list used in order** (countries, new signals) is judged by its neighbours: each colour against the three before
  and the three after, and against whatever is always on that chart, such as the price line.
- **The contrast is measured on the real surface:** the card, the panel, the tint, the selected row, the inverted
  tooltip (rule 5), in both themes.
- **Rounding never helps a value pass:** a contrast is cut to two decimals (4.497 is 4.49), a ΔE00 is rounded to one.
- **In dark, a colour of data** stays at an HSL lightness of about 55–75 % and a contrast of 5–11 on the card.
- **A value of the designer that misses a minimum** gets the smallest change of OKLCH lightness that passes (D-T6),
  computed, written beside the original and sent back for a confirmation. Never another hue.

## Asking for a new role

**A new role is the developer's decision**, added by one lane at a time (D-T28: the roles have one owner). Most needs
already have one: check the palette and `toneClasses.ts` first.

1. **If none fits, do not write a colour.** Ask the coordinator (outside coordinated work, the developer), with:
   - the element and what it means;
   - where it is (file, screen), in both themes;
   - why no role fits;
   - a value built from the designer's values, or the question for her.
2. **The lane given the role adds it, in one commit:**
   - the variable in the light and the dark blocks of `tokens.css`, or in the derived block as a `var()` or a
     `color-mix()` of other roles, with a comment naming its source (the designer's value, a decision, or
     «provisional»);
   - its utility in `@theme inline`, if components use it as a class;
   - its contrast pairs in `CONTRAST_PAIRS`, at 4.5:1 for text and 3:1 for the rest;
   - its stand-in in `roleColors.ts`, if a chart or a drawn colour reads it, and the static copies, if the splash, the
     offline page or the title bar paint it;
   - its row in [`palette.md`](palette.md), and its family's line in this skill.
3. **Until it exists,** the element stays as it is, legacy and whole. A migration batch may take the nearest role,
   noted «da rivedere» in its plan (D-T27). Never a hand-written colour.
4. **The value of an existing role** changes only through T, on a decision of the developer or the designer, with the
   gates green. A pair left under its minimum needs the designer's reason and its date in `KNOWN_EXCEPTIONS`.

## Decisions

The sources:
- **T:** the decisions table of the plan
  [`T-tokensTheme/plan-phase01TokensTheme.prompt.md`](../../../../LibreFolio_developer_journal/librefolio/Release_2/phases/Phase_1.3/10_colorSystem/T-tokensTheme/plan-phase01TokensTheme.prompt.md);
- **the designer's round 2:**
  [`designer-feedback/2026-10-15-round2-palette/README.md`](../../../../LibreFolio_developer_journal/librefolio/Release_2/phases/Phase_1.3/10_colorSystem/designer-feedback/2026-10-15-round2-palette/README.md),
  with its analysis `analisi.md`;
- **the designer's round 3:**
  [`designer-feedback/2026-10-17-round3-grafici/decisioni.md`](../../../../LibreFolio_developer_journal/librefolio/Release_2/phases/Phase_1.3/10_colorSystem/designer-feedback/2026-10-17-round3-grafici/decisioni.md);
- **the programme:**
  [`plan-phase00ColorSystemThemeLab.prompt.md`](../../../../LibreFolio_developer_journal/librefolio/Release_2/phases/Phase_1.3/10_colorSystem/plan-phase00ColorSystemThemeLab.prompt.md);
- **the designer's round 5:**
  [`33_designerRound5/consegna/colorimetria_e_regole.md`](../../../../LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/33_designerRound5/consegna/colorimetria_e_regole.md)
  (its numbered paragraphs) and `note_designer.txt` beside it (the answers D1–D20);
- **DV:** [`DV-chartColors/plan-phase00ChartColors.prompt.md`](../../../../LibreFolio_developer_journal/librefolio/Release_2/phases/Phase_1.3/10_colorSystem/DV-chartColors/plan-phase00ChartColors.prompt.md).

| Code | Decision | Source |
|---|---|---|
| D-T3 | One final solution: roles and semantic utilities, migrated in waves. Tailwind's scales and white are not repainted: what is not migrated stays visibly old (ratchet, gallery) | T |
| D-T4 | Names `--lf-<group>-<name>`, utilities `*-lf-<name>` through `@theme inline` | T |
| D-T5 | The designer's values in sRGB hex; derived roles with `color-mix(in oklab, …)`; a bridge to the charts (`roleColors.ts`) | T |
| D-T6 | Minimal contrast corrections (OKLCH lightness only), her value in a comment, for her to confirm | T |
| D-T7 | The splash, the offline page and the manifest's background take `page` | T |
| D-T8 | The gates: ratchet R1–R5, grammar G1–G4, contract C1–C4 | T |
| D-T16 | A selected control: fill `--lf-checked` (the focus green), mark `--lf-on-checked` (the card colour) | T |
| D-T17 | The designer's round 2 approved whole: green sidebar in both themes, explicit state tints, N1–N6, Q2–Q13, GR1–GR5 | T, round 2 |
| D-T18 | The field border stays at 3:1; under the pointer, the muted text colour | T |
| D-T23 | A neutral header (`--lf-surface-header`); the sidebar stays green, with no right edge | T |
| D-T24 | The title bar of the installed app stays `#1b4334` in both themes | T |
| D-T25, D-T26 | Dark theme: a softer red (`#ff7a86`) and green (`#5ed69a`); the solid red button unchanged; the sidebar's states aligned (round 5: the success, the gain, the solid red and the sidebar's states have new values) | T |
| D-T27 | Migration nights: a case no role covers takes the nearest role, noted «da rivedere» | T |
| D-T28 | Migrate first, refine later, one workstream per area; T is the only one who creates roles | programme |
| D-T29 | This skill, cited by the frontend instructions | programme |
| N2 | The title bar of the installed app: `#1b4334` in both themes | round 2 |
| N3 | A card that floats (login, modal, dropdown) has its own border: `--lf-border-raised` | round 2 |
| N5 | The corrected muted text, dark danger and dark info approved; the field border stays at 3:1 (D-T18) | round 2 |
| N6 | The login illustration: unchanged in light, a darker forest in dark, no dots on the lines | round 2 |
| Q2 | The switch turned off is never green: a track and a knob for each theme | round 2 |
| Q3 | Hover of the solid buttons: destructive, warning, donation | round 2 |
| Q4 | The «modified» state of the settings takes the warning roles | round 2 |
| Q5 | The «inactive» dot takes the muted text | round 2 |
| Q6 | Inline code on the panel; the terminal dark in both themes | round 2 |
| Q7 | `<mark>`: an amber tint, with an edge in dark | round 2 |
| Q8 | Shadows: modals and dropdowns at 25 % in light and 50 % in dark; the cards of a page at 6–8 % | round 2 |
| Q9 | The guided tour: a glow of the focus green at 40 %; its backdrop is the overlay | round 2 |
| Q10 | Inside a tooltip, the other theme's warning; extended to danger, info and the muted text (D-T27) | round 2 |
| Q11 | The AI violet: an accent of its own for the AI functions | round 2 |
| Q12 | The icons of the «About» tab: no rainbow, a `bg-lf-panel` badge, the icon in the focus green | round 2 |
| Q13 | The backdrop: `#0d1110` at 60 % in both themes | round 2 |
| GR1–GR5 | Charts: one colour per key; no semantic red or green; the cash in sage; the shades of a subtype; the other palettes follow | round 2, DV |
| R3 §1.1 | No green, teal, olive, lime or greenish cyan in a category; the cash slate blue (replaces the sage of GR3). Rewritten in round 5: the row R5 §1.1 | round 3 |
| R3 §1.9 | The asset types' badges on the roles `--lf-cat-*`: the family's colour (A1-a), a dot in the content's colour (column F), the dot in the content's `-on-soft` (≥ 3:1; the coordinator, 17/10) | round 3 |
| R3 §2 | Toasts are tints; the chips and buttons inside a banner stand on the card (proposal a); the state values of round 2 confirmed | round 3 |
| T3-b | The edge of a banner chip in the state colour `X`, over 3:1 (her `X-line` measured 1.1–1.6:1) | round 3, developer |
| R5 §2, §5 | Colours are judged where they meet, on ΔE00 (5 and 10); a list used in order on its three neighbours each side («Judging a colour value») | round 5 |
| R5 §6, D17, D18 | The missing datum is not «Other»; one colour for an event everywhere; how sure a coupon is shows in the drawing: full, tinted, dashed, amber («The idea behind the palette») | round 5 |
| R5 §1.1 | The full green stays the brand's, the gain's and the success's; near it, only named exceptions, each ΔE00 10 or more from both (rule 11) | round 5, GR |
| GR-D18, GR-D25 | Two named exceptions under ΔE00 10, both the designer's values: the cash and the success in dark (9.5), never in one chart or legend; the PAC's grey «ideal» and the third ETF shade in light (7.9), where the ideal is always the upper bar, named by the legend | round 5, GR |
| D2, D3, D4, D14 | One role for one thing: the net worth and the price, the book value, the cash in, LONG and SHORT, two kinds of the forms (`--lf-series-*`, `--lf-side-*`, `--lf-kind-*`) | round 5 |
| D5, D7, D9 | The selection at 10 %; a hover made for a panel, `--lf-surface-panel-hover`; a gain with a green of its own, and the edge of a badge with a sign, `--lf-gain-line` and `--lf-loss-line` | round 5 |
| D6, D8, D9, GR-D5 | No muted text on a neutral fill; the CSV sheet reads the roles in both themes; a sign is an outline, only a state fills its badge. The states of a lot: open success, partial warning, closed «Other» (`cat-other`), in transit info, distributed «Stock» (`cat-stock`); in its history a transfer is info, a split «Stock» | round 5, GR |
| D4 | The hues written by hand in forms, grids and bars (violet, indigo, sky, pink) take the categories' colours, the garnet and the cocoa (rule 11). No component has colour tokens of its own any more (`src/themeComponentTokens.gate.test.ts`) | round 5 |
| D11, D12, D15 | «Unclassified» a neutral that steps back; a country with no data, always hatched (GR-D10); the grid of the charts, `--lf-chart-grid` | round 5 |
| D12, maps | The lighter hatch of sheet 12 on the world maps only, with borders of their own (`--lf-map-hatch`, `--lf-map-border`), under 3:1 by decision; the pie, the history and the bars keep theirs at 3:1 (28/12/2026) | round 5, developer |
| GR-D4 | In light every shade of a subtype goes toward white, so the six ETFs stay apart (ΔE00 4.3, 2.3 with the old rule) | round 5, GR |
| GR-D9 | The countries have fourteen colours of their own | round 5, GR |
| R3 §1.3 | How serious a problem is: red for real errors, amber for missing data, blue for notes, green for successes, decided condition by condition (17/10: the portfolio's missing price and the four codes that fail the lots' replay are errors, the risk lab's missing price a warning) | round 3, developer |

## Values the designer has not confirmed

Some roles carry a value nobody has confirmed with the designer yet: the comment next to it in `tokens.css` says
«provisional», or gives her value beside a minimal contrast correction (D-T6). The rules:

1. **Use a provisional role as it is.** Its value changes only through T, like any role («Asking for a new role», point
   4); a component never works around it with a value of its own.
2. **On a panel, hover with `panel-hover`** (D7, confirmed). `--lf-surface-hover` equals `--lf-surface-panel` in both
   themes, so `hover:bg-lf-hover` shows nothing on a panel: `bg-lf-panel hover:bg-lf-panel-hover`, its text primary or
   secondary (rule 5).
3. **A switch turned on is `bg-lf-checked`** (D-T16), with the Q2 rows of [`palette.md`](palette.md).
4. **On a selected row** follow rule 5: the captions turn secondary while the row is selected, `link` never over a
   `panel`, and a selected chip under the pointer takes `hover:bg-lf-checked/20 hover:text-lf-primary`.
5. **An empty page takes the app's accent**: the icon in `bg-lf-selected` with `text-lf-link`.
6. **A case no role covers** follows «Asking for a new role»: the nearest role, noted «da rivedere» in the plan
   (D-T27), never a hand-written colour.

The questions still open for her are not kept here: they live in the review package of the current round and in the
colour backlog. When she answers, the answer becomes a row of «Decisions» and, where it changes how to work, a rule.

## See also

- [`palette.md`](palette.md): every role, with its value in both themes and when to use it.
- [`tokens.css`](../../../frontend/src/lib/theme/tokens.css): the roles, with the source of each value in a comment.
- The skill [`theme-roles`](../theme-roles/SKILL.md): migrating a component, the class → role table, the baseline.
- The skill [`designer-lab-apply`](../designer-lab-apply/SKILL.md): the Designer Lab (debug builds) tunes the roles
  live; an export of it is applied with that skill.
- The skill `modern-web-guidance`: a browser feature in place of hand-written code, inside our shared component.
- `.claude/rules/frontend.md`, «Design System»; the gates `src/themeRoles.gate.test.ts`,
  `src/themeTokens.gate.test.ts`, `src/themeColorMeta.gate.test.ts`, `src/themeComponentTokens.gate.test.ts`,
  `src/themeModeReads.gate.test.ts`.
- devWiki: [`decisions/colour-factorisation-at-pixel-parity`](../../../LibreFolio_devWiki/wiki/decisions/colour-factorisation-at-pixel-parity.md),
  the factorisation of every colour into `lib/theme/` (workstream R).
