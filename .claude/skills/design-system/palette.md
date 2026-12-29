# LibreFolio palette: every colour role, in both themes

The companion of [`SKILL.md`](SKILL.md), the design system (the themes, the shared colour folder, the rules). This file
holds every role of [`tokens.css`](../../../frontend/src/lib/theme/tokens.css): its utility, its value in the light
and in the dark theme, and when to use it. Rule numbers refer to `SKILL.md`.

- **The values** are copied from `tokens.css` by a script and checked against it: every role has exactly one row, with
  its own utilities. If they ever differ, `tokens.css` wins, and whoever changes a role (T) updates this file in the
  same commit.
- Every utility takes an opacity: `bg-lf-card/90`, `border-lf-on-brand/20`.
- Paths are under `frontend/`.

## Surfaces

| Role | Utility | Light | Dark | When to use |
|---|---|---|---|---|
| `--lf-surface-app` | `bg-lf-app` | `#f3f5f3` | `#0d1110` | Behind the app shell: the background of every page inside the app. The same colour as `page` since round 2 |
| `--lf-surface-page` | `bg-lf-page` | `#f3f5f3` | `#0d1110` | A page outside the shell: login, sign-up, welcome, error, offline, splash, server unreachable |
| `--lf-surface-card` | `bg-lf-card` | `#fafbfa` | `#151b19` | Cards, modals, menus, dropdowns, popovers |
| `--lf-surface-panel` | `bg-lf-panel` | `#e8ece9` | `#1b2421` | The secondary surface: panels, table heads, boxes inside a card, a segment that stands alone (the presets; the segments joined in a `ButtonGroup` stay on the card), a secondary button, inline code |
| `--lf-surface-field` | `bg-lf-field` | `#ffffff` | `#0f1413` | The inside of an input, a select trigger, a textarea |
| `--lf-surface-hover` | `hover:bg-lf-hover` | `#e8ece9` | `#1b2421` | A row or an item under the pointer, on a card or a page. It equals `panel`: on a panel, hover with `hover:bg-lf-panel-hover` |
| `--lf-surface-panel-hover` | `hover:bg-lf-panel-hover` | `#cfd9d4` | `#283430` | The hover made for a panel (round 5, D7), a step past it in both themes. Its text is `text-lf-primary` (10.98 and 11.42:1) or `text-lf-secondary` (5.36 and 5.24:1), never muted (3.73 and 3.69:1) |
| `--lf-surface-neutral` | `bg-lf-neutral` | `#d8e0dc` | `#222c28` | Neutral fills: progress tracks, skeletons, neutral chips. Its text is `text-lf-primary` or `text-lf-secondary` (5.76 and 5.83:1), never muted (4.01 and 4.11:1). Not a hover |
| `--lf-surface-logo` | `bg-lf-logo` | `#ffffff` | `#ffffff` | The tile behind the logo: white in both themes, on the green too (N1) |

## Text

| Role | Utility | Light | Dark | When to use |
|---|---|---|---|---|
| `--lf-text-primary` | `text-lf-primary` | `#1c2420` | `#edf2f0` | Body text, titles, values. Set it on the root of every component (rule 1) |
| `--lf-text-secondary` | `text-lf-secondary` | `#4a5550` | `#9ba8a2` | Labels, subtitles, the caption of a value, the text of a secondary button |
| `--lf-text-muted` | `text-lf-muted`; `bg-lf-muted` for the dot | `#616d67` | `#7f8c87` | Hints, timestamps, inactive icons, disabled text, the «inactive» status dot (Q5) |
| `--lf-text-placeholder` | `placeholder:text-lf-placeholder` | `#616d67` | `#7f8c87` | The placeholder of a field: the muted text |

## Borders

| Role | Utility | Light | Dark | When to use |
|---|---|---|---|---|
| `--lf-border-subtle` | `border-lf-subtle`, `divide-lf-subtle` | `#d8e0dc` | `#222c28` | Borders and dividers of cards, tables and sections; the edge of inline code |
| `--lf-border-raised` | `border-lf-raised` | `#d8e0dc` | `#2e3b36` | The border of a surface that floats: modal, dropdown, menu, popover, the login card (N3) |
| `--lf-border-input` | `border-lf-input` | `#7e8984` | `#606f6a` | The border of a field or a control at rest, 3:1 on every surface (D-T18); the edge of a switch knob turned off. Not the outer border of a `ButtonGroup`, which is `border-lf-subtle`: its chosen segment is what tells it (85 C18) |
| `--lf-border-input-hover` | `hover:border-lf-input-hover` | `#616d67` | `#7f8c87` | The border of a field under the pointer: the muted text colour (D-T18). `focus:border-lf-focus` wins over it |

## Brand and action

| Role | Utility | Light | Dark | When to use |
|---|---|---|---|---|
| `--lf-brand` | `bg-lf-brand` | `#1b4334` | `#1b4334` | The brand green as a surface: the header of the login card. The sidebar has a family of its own (`bar`), on the same green |
| `--lf-on-brand` | `text-lf-on-brand` | `#fafbfa` | `#edf2f0` | Text and icons on the brand green; `/70` for its secondary text, `/20` for its borders, `/10` for a hover |
| `--lf-action` | `bg-lf-action` | `#1b4334` | `#215240` | The primary button: the action the view is for |
| `--lf-action-hover` | `hover:bg-lf-action-hover` | `color-mix(in oklab, #1b4334 70%, #236b4d)` | `#28634e` | The primary button under the pointer (provisional in light: toward the focus green) |
| `--lf-on-action` | `text-lf-on-action` | `#fafbfa` | `#edf2f0` | Text and icons on the primary button |

## Focus, links and selection

| Role | Utility | Light | Dark | When to use |
|---|---|---|---|---|
| `--lf-focus` | `focus-visible:outline-lf-focus`, `focus:ring-lf-focus`, `focus:border-lf-focus` | `#236b4d` | `#429e79` | Keyboard focus, and the border of a focused field, on every neutral surface (3:1). On the sidebar, `--lf-bar-focus` |
| `--lf-link` | `text-lf-link` | `#236b4d` | `#429e79` | Links, the active item inside a page, accent icons. The focus green: the designer's «Focus, link attivi» |
| `--lf-selected` | `bg-lf-selected` | `color-mix(in oklab, #236b4d 10%, transparent)` | `color-mix(in oklab, #429e79 10%, transparent)` | A selected or highlighted row, option, item or date range: a quiet tint of the focus green. Its text: `text-lf-primary`, `text-lf-secondary`, or `text-lf-link` except over a `panel`; never muted, a status or a sign (SKILL.md, rule 5) |
| `--lf-checked` | `bg-lf-checked` | `#236b4d` | `#429e79` | A selected control: checkbox, radio, switch turned on, selected day or preset, active segment (D-T16) |
| `--lf-on-checked` | `text-lf-on-checked` | `#fafbfa` | `#151b19` | The mark on a checked fill: the tick, the dot, the number of the selected day |
| `--lf-tour-glow` | `ring-lf-tour-glow`, or `var(--lf-tour-glow)` in a shadow | `color-mix(in oklab, #236b4d 40%, transparent)` | `color-mix(in oklab, #429e79 40%, transparent)` | The glow of the guided tour around the element it shows (Q9) |

## States

Four families: `success`, `warning`, `danger`, `info`. **Each one comes as a set**, never split:
- `text-lf-X` for a state as text or icon;
- `bg-lf-X-soft border-lf-X-line text-lf-X-on-soft` for an alert, a banner, a toast, a badge, a row in that state;
- `bg-lf-X text-lf-on-status` for a solid fill (a solid badge), and `hover:bg-lf-X-hover` for a solid button hovered;
- a chip or a button inside a banner: `STATUS_TONES.bannerChip` (SKILL.md, rule 12), the card with an edge in `X`.

| Role | Utility | Light | Dark | When to use |
|---|---|---|---|---|
| `--lf-success` | `text-lf-success`, `bg-lf-success` | `#135c4f` | `#3ed1b6` | A success as text or icon (✓, «Strong»), or its solid fill, a pine in light and a mint in dark since round 5 (D9), never the green of a gain; the edge of a chip inside a banner (rule 12) |
| `--lf-success-soft` | `bg-lf-success-soft` | `#e2edeb` | `#0f2623` | The tint of a success alert, toast, badge or row |
| `--lf-success-line` | `border-lf-success-line` | `#a9c8c2` | `#1d4a43` | Its border; the hover of a dismiss button on the tint |
| `--lf-success-on-soft` | `text-lf-success-on-soft` | `#135c4f` | `#6be2cc` | Text on the success tint |
| `--lf-success-hover` | `hover:bg-lf-success-hover` | `color-mix(in oklab, #135c4f 80%, #1c2420)` | `color-mix(in oklab, #3ed1b6 80%, #edf2f0)` | A solid success button under the pointer, with `text-lf-on-status`. **Provisional**: 20 % toward the primary text (≈ `#195045` in light, `#70d8c1` in dark), so it moves away from its text in both themes; 8.86:1 in light, 10.22:1 in dark |
| `--lf-warning` | `text-lf-warning`, `bg-lf-warning` | `#ae4e00` | `#f59e0b` | A warning as text or icon, or its solid fill; the «modified» state of a setting (Q4); the edge of a chip inside a banner (rule 12) |
| `--lf-warning-soft` | `bg-lf-warning-soft` | `#fef3c7` | `#291e0c` | The tint of a warning alert, toast, badge or row |
| `--lf-warning-line` | `border-lf-warning-line` | `#fde68a` | `#54380e` | Its border; the hover of a dismiss button on the tint |
| `--lf-warning-on-soft` | `text-lf-warning-on-soft` | `#92400e` | `#fcd34d` | Text on the warning tint |
| `--lf-warning-hover` | `hover:bg-lf-warning-hover` | `#92400e` | `#d97706` | A solid warning button under the pointer (Q3) |
| `--lf-danger` | `text-lf-danger`, `bg-lf-danger` | `#c82838` | `#ff7a86` | An error as text, icon or border (an invalid field), or its solid fill. A softer red in dark (D-T25); the edge of a chip inside a banner (rule 12) |
| `--lf-danger-soft` | `bg-lf-danger-soft` | `#ffe5e5` | `#2a1417` | The tint of an error alert, toast, badge or row |
| `--lf-danger-line` | `border-lf-danger-line` | `#fecaca` | `#581c24` | Its border; the hover of a dismiss button on the tint |
| `--lf-danger-on-soft` | `text-lf-danger-on-soft` | `#991b1b` | `#fca5a5` | Text on the error tint |
| `--lf-danger-solid` | `bg-lf-danger-solid` | `#c82838` | `#c82838` | A solid destructive button, «Delete account» (Q3): it carries white text, which `danger` cannot in dark. One red in both themes since round 5 |
| `--lf-danger-hover` | `hover:bg-lf-danger-hover` | `#a81f2d` | `#a81f2d` | That button under the pointer |
| `--lf-on-danger-solid` | `text-lf-on-danger-solid` | `#ffffff` | `#ffffff` | Its white text, at rest and hovered |
| `--lf-info` | `text-lf-info`, `bg-lf-info` | `#155eef` | `#3f86fa` | Information as text or icon, or its solid fill; the edge of a chip inside a banner (rule 12) |
| `--lf-info-soft` | `bg-lf-info-soft` | `#deedff` | `#131f33` | The tint of an info alert, toast, badge or row |
| `--lf-info-line` | `border-lf-info-line` | `#bfdbfe` | `#1e3a5f` | Its border; the hover of a dismiss button on the tint |
| `--lf-info-on-soft` | `text-lf-info-on-soft` | `#1e40af` | `#93c5fd` | Text on the info tint |
| `--lf-info-hover` | `hover:bg-lf-info-hover` | `color-mix(in oklab, #155eef 80%, #1c2420)` | `color-mix(in oklab, #3f86fa 80%, #edf2f0)` | A solid info button under the pointer, with `text-lf-on-status`. **Provisional**, as `success-hover` (≈ `#1854c2` in light, `#639efa` in dark): 6.54:1 in light, 6.47:1 in dark (a darker hover would fall under 4.5:1 in dark) |
| `--lf-on-status` | `text-lf-on-status` | `#fafbfa` | `#151b19` | Text on a solid state fill (solid badges) and on a solid warning or donation button hovered. Toasts are tints since round 3 |

## Gain, loss and donation

A sign, never a state (rule 7): as text `text-lf-gain`, `text-lf-loss`; a badge with a sign, an outline on the
card, `SIGN_BADGE` of `toneClasses.ts`. It has no tint: only a state fills its badge.

| Role | Utility | Light | Dark | When to use |
|---|---|---|---|---|
| `--lf-gain` | `text-lf-gain` | `#18794e` | `#5fb876` | A positive signed figure: P&L, return, a price that went up (rule 7). A green of its own since round 5 (D9), no longer the success's role |
| `--lf-loss` | `text-lf-loss` | `#c82838` | `#ff7a86` | A negative signed figure. Today the value of `danger` |
| `--lf-gain-line` | `border-lf-gain-line` | `color-mix(in srgb, #18794e 36%, #fafbfa)` | `color-mix(in srgb, #5fb876 40%, #151b19)` | The edge of a badge with a sign, on the card (D9): the gain at 36 % in light and 40 % in dark, mixed in sRGB. A quiet edge (1.67 and 2.21:1): the figure and its sign say the gain |
| `--lf-loss-line` | `border-lf-loss-line` | `color-mix(in srgb, #c82838 36%, #fafbfa)` | `color-mix(in srgb, #ff7a86 40%, #151b19)` | The same edge for a loss (1.80 and 2.13:1) |
| `--lf-donate` | `text-lf-donate` | `#ae4e00` | `#f59e0b` | The donation link «Offrimi un caffè»: the warm amber of `warning` |
| `--lf-donate-hover` | `hover:text-lf-donate-hover` | `#92400e` | `#d97706` | The donation link under the pointer (Q3) |

## The tooltip, an inverted surface

| Role | Utility | Light | Dark | When to use |
|---|---|---|---|---|
| `--lf-surface-inverse` | `bg-lf-inverse` | `#1c2420` | `#edf2f0` | The tooltip: dark in the light theme, light in the dark theme (the primary text colour) |
| `--lf-text-on-inverse` | `text-lf-on-inverse` | `#fafbfa` | `#151b19` | The text of a tooltip (the card colour) |
| `--lf-warning-on-inverse` | `text-lf-warning-on-inverse` | `#f59e0b` | `#ae4e00` | A warning inside a tooltip: the other theme's warning (Q10, rule 6) |
| `--lf-danger-on-inverse` | `text-lf-danger-on-inverse` | `#ff7a86` | `#c82838` | An error inside a tooltip: the other theme's danger |
| `--lf-info-on-inverse` | `text-lf-info-on-inverse` | `#3f86fa` | `#155eef` | Information, links and formulas inside a tooltip: the other theme's info |
| `--lf-text-muted-on-inverse` | `text-lf-muted-on-inverse` | `#7f8c87` | `#616d67` | Muted text inside a tooltip: the other theme's muted text |

## Backdrops and shadows

| Role | Utility | Light | Dark | When to use |
|---|---|---|---|---|
| `--lf-surface-overlay` | `bg-lf-overlay` | `color-mix(in oklab, #0d1110 60%, transparent)` | `color-mix(in oklab, #0d1110 60%, transparent)` | The backdrop of a modal and of the guided tour: the dark page at 60 %, in both themes (Q13) |
| `--lf-on-overlay` | `text-lf-on-overlay` | `#ffffff` | `#ffffff` | Text and icons on the backdrop: a camera on an avatar, an icon on a scrim. **Provisional**: white in both themes, 4.98:1 at worst, the backdrop over a white field |
| `--lf-shadow-raised` | `shadow-lf-shadow` | `color-mix(in oklab, #0d1110 25%, transparent)` | `color-mix(in oklab, #0d1110 50%, transparent)` | The shadow colour of a floating surface, beside a size: `shadow-xl shadow-lf-shadow` (Q8) |
| `--lf-shadow-card` | `shadow-lf-shadow-card` | `color-mix(in oklab, #0d1110 7%, transparent)` | `color-mix(in oklab, #0d1110 40%, transparent)` | The shadow colour of a card on a page: `shadow-sm shadow-lf-shadow-card` (provisional in dark) |

## The shell: sidebar and header

| Role | Utility | Light | Dark | When to use |
|---|---|---|---|---|
| `--lf-surface-header` | `bg-lf-header` | `#edf0ee` | `#111615` | The app header, desktop and mobile: a step darker than the page in light, lighter in dark (D-T23). Bottom border `border-lf-subtle`; its controls keep their page look |
| `--lf-surface-bar` | `bg-lf-bar` | `#1b4334` | `#1b4334` | The sidebar, green in both themes, desktop and mobile (D-T17), with no right edge (D-T23) |
| `--lf-bar-border` | `border-lf-bar-line` | `#265946` | `#265946` | Dividers inside the sidebar |
| `--lf-bar-text` | `text-lf-bar-text` | `#cfe0d8` | `#cfe0d8` | Inactive items, their icons, secondary information |
| `--lf-bar-text-muted` | `text-lf-bar-muted` | `#a0bcaf` | `#a0bcaf` | The version, the e-mail under the name |
| `--lf-bar-hover` | `hover:bg-lf-bar-hover` | `#21503e` | `#21503e` | An inactive item under the pointer |
| `--lf-bar-active-bg` | `bg-lf-bar-active` | `#285e49` | `#285e49` | The active item |
| `--lf-bar-active-text` | `text-lf-on-bar-active` | `#ffffff` | `#ffffff` | The text and icon of the active item; the username |
| `--lf-bar-indicator` | `border-lf-bar-indicator` | `#52c493` | `#52c493` | The mark on the left of the active item (`border-l-4`) |
| `--lf-bar-logout-bg` | `bg-lf-bar-logout` | `#153529` | `#153529` | The logout button |
| `--lf-bar-logout-hover` | `hover:bg-lf-bar-logout-hover` | `#21503e` | `#21503e` | The logout button under the pointer |
| `--lf-bar-focus` | `focus-visible:outline-lf-bar-focus` | `#52c493` | `#52c493` | Keyboard focus on the green, where the page's `--lf-focus` would reach 1.73:1 |
| `--lf-bar-success` | `text-lf-bar-success` | `#66b889` | `#66b889` | A success on the green (the connection security), one value in both themes; quieter since round 5 |
| `--lf-bar-warning` | `text-lf-bar-warning` | `#fbbf24` | `#fbbf24` | A warning on the green |
| `--lf-bar-danger` | `text-lf-bar-danger` | `#ec9096` | `#ec9096` | A danger on the green, one value in both themes; quieter since round 5 |

The installed app's title bar (`<meta name="theme-color">`) continues the sidebar: `#1b4334` in both themes (N2,
D-T24). Three static copies write it (`src/app.html`, `src/lib/stores/app/themeStore.ts`, `static/offline.html`), and
the splash and the offline page copy a few roles too: `src/themeColorMeta.gate.test.ts` keeps them equal to
`tokens.css`. Change a role they copy, and change the copy in the same commit.

## Controls and special surfaces

| Role | Utility | Light | Dark | When to use |
|---|---|---|---|---|
| `--lf-switch-off` | `bg-lf-switch-off` | `#cbd4d0` | `#2c3834` | The track of a switch turned off: never green (Q2). Turned on, the track is `bg-lf-checked` |
| `--lf-switch-knob-off` | `bg-lf-switch-knob-off` | `#ffffff` | `#9ba8a2` | The knob of a switch turned off, with `border border-lf-input`: in light the edge is what makes the switch readable |
| `--lf-switch-knob-on` | `bg-lf-switch-knob-on` | `#ffffff` | `#ffffff` | The knob of a switch turned on, over `bg-lf-checked` |
| `--lf-terminal-bg` | `bg-lf-terminal` | `#0d1110` | `#0d1110` | A terminal block, dark in both themes (Q6). Inline code is not a terminal: `bg-lf-panel border-lf-subtle text-lf-primary` |
| `--lf-terminal-border` | `border-lf-terminal-line` | `#222c28` | `#222c28` | The terminal's border |
| `--lf-terminal-text` | `text-lf-on-terminal` | `#edf2f0` | `#edf2f0` | The terminal's text |
| `--lf-terminal-prompt` | `text-lf-terminal-prompt` | `#36d399` | `#36d399` | The prompt and the commands |
| `--lf-terminal-comment` | `text-lf-terminal-comment` | `color-mix(in oklab, #edf2f0 60%, #0d1110)` | `color-mix(in oklab, #edf2f0 60%, #0d1110)` | Comments (`# Docker`); provisional |
| `--lf-mark-bg` | `bg-lf-mark` | `#fde68a` | `#78350f` | A highlighted search result, `<mark>` (Q7) |
| `--lf-mark-text` | `text-lf-on-mark` | `#1c2420` | `#fef3c7` | The text of a highlighted result |
| `--lf-mark-line` | `border-lf-mark-line`, `inset-ring-lf-mark-line` | `transparent` | `#b45309` | Its edge: none in light, amber in dark. An inset ring does not move the text around it |
| `--lf-ai` | `text-lf-ai`, `bg-lf-ai` | `#6d28d9` | `#a78bfa` | The AI accent (Q11): the AI Export's icons and choices; `bg-lf-ai` is a solid AI button, with `text-lf-on-ai` |
| `--lf-ai-soft` | `bg-lf-ai-soft` | `#f3e8ff` | `#1e1b2e` | The AI tint |
| `--lf-ai-line` | `border-lf-ai-line` | `#ddd6fe` | `#3b3054` | The border of the AI tint |
| `--lf-on-ai` | `text-lf-on-ai` | `#ffffff` | `#151b19` | Text on a solid AI fill; provisional |
| `--lf-art-hill-1` | — | `color-mix(in oklab, #9caf9c 25%, transparent)` | `#16221d` | The login illustration (`src/lib/components/ui/AnimatedBackground.svelte`), first hill. No utility: its `<style>` reads it with `var()`, and the alpha is the strength of the layer (N6) |
| `--lf-art-hill-2` | — | `color-mix(in oklab, #9caf9c 18%, transparent)` | `#121c18` | The login illustration, second hill |
| `--lf-art-hill-3` | — | `color-mix(in oklab, #9caf9c 12%, transparent)` | `#0f1714` | The login illustration, third hill |
| `--lf-art-line` | — | `color-mix(in oklab, #1b4334 30%, transparent)` | `#3b5249` | The lines of the login illustration (no dots on them, N6) |

## The quadrants of the moving risk/return chart

Four translucent tints behind the dots of the trajectory chart (`scatterTrajectoryOption.ts`), read through
`chartNeutrals().trajectory`. No utility: only the chart draws them. They say where a dot stands against the centre, not
a state: never use them elsewhere. Provisional (mockup of release 1.5, A10); in dark they are stronger than the state
tints.

| Role | Utility | Light | Dark | When to use |
|---|---|---|---|---|
| `--lf-quadrant-efficient` | — | `color-mix(in oklab, #e6f4ed 55%, transparent)` | `color-mix(in oklab, #1f5a41 55%, transparent)` | The quadrant of less volatility and more return than the centre (top left) |
| `--lf-quadrant-volatile` | — | `color-mix(in oklab, #fef3c7 55%, transparent)` | `color-mix(in oklab, #5c4410 55%, transparent)` | The quadrant of more volatility and more return (top right) |
| `--lf-quadrant-defensive` | — | `color-mix(in oklab, #deedff 55%, transparent)` | `color-mix(in oklab, #1d3f78 55%, transparent)` | The quadrant of less volatility and less return (bottom left) |
| `--lf-quadrant-stress` | — | `color-mix(in oklab, #ffe5e5 55%, transparent)` | `color-mix(in oklab, #642631 55%, transparent)` | The quadrant of more volatility and less return (bottom right) |

## Categories: the asset types

The colour of each asset type, the one the charts draw it in (since DV-11 `chartCategories.ts` reads these roles, one
copy), with its badge tint and text (§1.9 of the designer's round 3; the values are of her round 5): the eleven types,
the cash, and what has no category. **A badge is the pair** `bg-lf-cat-X-soft text-lf-cat-X-on-soft`, taken from
`assetTypeBadgeClass()` of `src/lib/utils/assetTypes.ts`, never written by hand; a subtype takes its family's colour and
says what it contains with a dot, `assetTypeBadgeDotClass()`, in the content's `-on-soft` (SKILL.md, rule 11).

- **`-soft`** is derived: `color-mix(in srgb, var(--lf-cat-X) 14%, var(--lf-surface-card))`, the type's colour at
  14 % on the card, mixed in sRGB as her values were.
- **`-on-soft`** is her badge text: the colour itself, but for the cash in light, a darker teal, whose own colour gives
  3.92:1 on its tint.
- **The full green is not among them** (SKILL.md, rule 11): the cash is a teal and the bond an olive, each ΔE00 10 or
  more from the gain and from the success, but for the cash in dark, 9.5 from the success (GR-D18).

| Role | Utility | Light | Dark | When to use |
|---|---|---|---|---|
| `--lf-cat-stock` | `bg-lf-cat-stock`, `text-lf-cat-stock` | `#79269c` | `#c579e7` | `STOCK`: the colour of a stock in the charts, as a fill or a mark; the word of a pair being split or of an adjustment in a grid, 7.87 and 6.03:1 on the card |
| `--lf-cat-stock-soft` | `bg-lf-cat-stock-soft` | `color-mix(in srgb, #79269c 14%, #fafbfa)` | `color-mix(in srgb, #c579e7 14%, #151b19)` | The tint of a stock's badge (≈ `#e8dded` in light, `#2e2836` in dark) |
| `--lf-cat-stock-on-soft` | `text-lf-cat-stock-on-soft`, `bg-lf-cat-stock-on-soft` | `#79269c` | `#c579e7` | The text of a stock's badge, 6.22 and 4.93:1 on its tint; the dot of `ETF_STOCK` |
| `--lf-cat-etf` | `bg-lf-cat-etf` | `#164577` | `#62aef2` | `ETF`: the colour of an ETF in the charts, as a fill or a mark |
| `--lf-cat-etf-soft` | `bg-lf-cat-etf-soft` | `color-mix(in srgb, #164577 14%, #fafbfa)` | `color-mix(in srgb, #62aef2 14%, #151b19)` | The tint of an ETF's badge (≈ `#dae2e8` in light, `#203037` in dark); every `ETF_*` subtype's badge |
| `--lf-cat-etf-on-soft` | `text-lf-cat-etf-on-soft` | `#164577` | `#62aef2` | The text of an ETF's badge, 7.42 and 5.77:1 on its tint |
| `--lf-cat-bond` | `bg-lf-cat-bond` | `#53683b` | `#9db880` | `BOND`: the colour of a bond in the charts, as a fill or a mark |
| `--lf-cat-bond-soft` | `bg-lf-cat-bond-soft` | `color-mix(in srgb, #53683b 14%, #fafbfa)` | `color-mix(in srgb, #9db880 14%, #151b19)` | The tint of a bond's badge (≈ `#e3e6df` in light, `#283127` in dark) |
| `--lf-cat-bond-on-soft` | `text-lf-cat-bond-on-soft`, `bg-lf-cat-bond-on-soft` | `#53683b` | `#9db880` | The text of a bond's badge, 4.89 and 6.15:1 on its tint; the dot of `ETF_BOND` |
| `--lf-cat-crypto` | `bg-lf-cat-crypto` | `#756313` | `#e4cc62` | `CRYPTO`: the colour of a crypto-asset in the charts, as a fill or a mark |
| `--lf-cat-crypto-soft` | `bg-lf-cat-crypto-soft` | `color-mix(in srgb, #756313 14%, #fafbfa)` | `color-mix(in srgb, #e4cc62 14%, #151b19)` | The tint of a crypto-asset's badge (≈ `#e7e6da` in light, `#323423` in dark) |
| `--lf-cat-crypto-on-soft` | `text-lf-cat-crypto-on-soft`, `bg-lf-cat-crypto-on-soft` | `#756313` | `#e4cc62` | The text of a crypto-asset's badge, 4.70 and 7.95:1 on its tint; the dot of `ETF_CRYPTO` |
| `--lf-cat-fund` | `bg-lf-cat-fund`, `text-lf-cat-fund` | `#312b85` | `#9280ff` | `FUND`: the colour of a fund in the charts, as a fill or a mark; the word of a new pair in a grid, 11.15 and 5.61:1 on the card |
| `--lf-cat-fund-soft` | `bg-lf-cat-fund-soft` | `color-mix(in srgb, #312b85 14%, #fafbfa)` | `color-mix(in srgb, #9280ff 14%, #151b19)` | The tint of a fund's badge (≈ `#dedeea` in light, `#272939` in dark) |
| `--lf-cat-fund-on-soft` | `text-lf-cat-fund-on-soft` | `#312b85` | `#9280ff` | The text of a fund's badge, 8.66 and 4.61:1 on its tint |
| `--lf-cat-hold` | `bg-lf-cat-hold` | `#466772` | `#9cb2ba` | `HOLD`: the colour of a held asset in the charts, as a fill or a mark |
| `--lf-cat-hold-soft` | `bg-lf-cat-hold-soft` | `color-mix(in srgb, #466772 14%, #fafbfa)` | `color-mix(in srgb, #9cb2ba 14%, #151b19)` | The tint of a held asset's badge (≈ `#e1e6e7` in light, `#283030` in dark) |
| `--lf-cat-hold-on-soft` | `text-lf-cat-hold-on-soft` | `#466772` | `#9cb2ba` | The text of a held asset's badge, 4.84 and 6.09:1 on its tint |
| `--lf-cat-crowdfund` | `bg-lf-cat-crowdfund` | `#533553` | `#ba98c4` | `CROWDFUND`: the colour of a crowdfunding in the charts, as a fill or a mark |
| `--lf-cat-crowdfund-soft` | `bg-lf-cat-crowdfund-soft` | `color-mix(in srgb, #533553 14%, #fafbfa)` | `color-mix(in srgb, #ba98c4 14%, #151b19)` | The tint of a crowdfunding's badge (≈ `#e3dfe3` in light, `#2c2d31` in dark); `CROWDFUND_REAL_ESTATE`'s badge |
| `--lf-cat-crowdfund-on-soft` | `text-lf-cat-crowdfund-on-soft` | `#533553` | `#ba98c4` | The text of a crowdfunding's badge, 7.96 and 5.51:1 on its tint |
| `--lf-cat-commodity` | `bg-lf-cat-commodity` | `#97271d` | `#f07f73` | `COMMODITY`: the colour of a commodity in the charts, as a fill or a mark |
| `--lf-cat-commodity-soft` | `bg-lf-cat-commodity-soft` | `color-mix(in srgb, #97271d 14%, #fafbfa)` | `color-mix(in srgb, #f07f73 14%, #151b19)` | The tint of a commodity's badge (≈ `#ecdddb` in light, `#342926` in dark) |
| `--lf-cat-commodity-on-soft` | `text-lf-cat-commodity-on-soft`, `bg-lf-cat-commodity-on-soft` | `#97271d` | `#f07f73` | The text of a commodity's badge, 6.08 and 5.36:1 on its tint; the dot of `ETF_COMMODITY` |
| `--lf-cat-real-estate` | `bg-lf-cat-real-estate` | `#573a2e` | `#c99068` | `REAL_ESTATE`: the colour of real estate in the charts, as a fill or a mark |
| `--lf-cat-real-estate-soft` | `bg-lf-cat-real-estate-soft` | `color-mix(in srgb, #573a2e 14%, #fafbfa)` | `color-mix(in srgb, #c99068 14%, #151b19)` | The tint of real estate's badge (≈ `#e3e0dd` in light, `#2e2b24` in dark) |
| `--lf-cat-real-estate-on-soft` | `text-lf-cat-real-estate-on-soft`, `bg-lf-cat-real-estate-on-soft` | `#573a2e` | `#c99068` | The text of real estate's badge, 7.79 and 5.13:1 on its tint; the dot of `ETF_REAL_ESTATE`, `CROWDFUND_REAL_ESTATE` |
| `--lf-cat-index` | `bg-lf-cat-index` | `#b3226f` | `#e870a6` | `INDEX`: the colour of an index in the charts, as a fill or a mark |
| `--lf-cat-index-soft` | `bg-lf-cat-index-soft` | `color-mix(in srgb, #b3226f 14%, #fafbfa)` | `color-mix(in srgb, #e870a6 14%, #151b19)` | The tint of an index's badge (≈ `#f0dde7` in light, `#33272d` in dark) |
| `--lf-cat-index-on-soft` | `text-lf-cat-index-on-soft` | `#b3226f` | `#e870a6` | The text of an index's badge, 4.78 and 4.98:1 on its tint |
| `--lf-cat-other` | `bg-lf-cat-other` | `#6a6559` | `#ada594` | `OTHER`: the colour of another asset in the charts, as a fill or a mark |
| `--lf-cat-other-soft` | `bg-lf-cat-other-soft` | `color-mix(in srgb, #6a6559 14%, #fafbfa)` | `color-mix(in srgb, #ada594 14%, #151b19)` | The tint of another asset's badge (≈ `#e6e6e3` in light, `#2a2e2a` in dark) |
| `--lf-cat-other-on-soft` | `text-lf-cat-other-on-soft` | `#6a6559` | `#ada594` | The text of another asset's badge, 4.64 and 5.61:1 on its tint |
| `--lf-cat-liquidity` | `bg-lf-cat-liquidity` | `#047f71` | `#56c3c2` | `Liquidity`: the colour of the cash in the charts, as a fill or a mark; the cash bar of the net-worth card |
| `--lf-cat-liquidity-soft` | `bg-lf-cat-liquidity-soft` | `color-mix(in srgb, #047f71 14%, #fafbfa)` | `color-mix(in srgb, #56c3c2 14%, #151b19)` | The tint of the cash's badge (≈ `#d8eae7` in light, `#1e3331` in dark) |
| `--lf-cat-liquidity-on-soft` | `text-lf-cat-liquidity-on-soft`, `bg-lf-cat-liquidity-on-soft` | `#036b5f` | `#56c3c2` | The text of the cash's badge, 5.13 and 6.37:1 on its tint; the dot of `ETF_MONETARY` |
| `--lf-cat-unclassified` | `bg-lf-cat-unclassified` | `#8a948f` | `#5e6b66` | «Not classified» in the charts (D11): a neutral that steps back, 3.01 and 3.13:1 on the card. A mark or a fill only, no badge and no text. Not `OTHER`, which is a real type |

## The series, the sides of a lot and the kinds of the forms (round 5)

One thing, one colour, in the card, the chart, the legend and the badge. A side or a kind as a badge is
`bg-lf-side-long-soft text-lf-side-long`: the tint is the colour at 14 % on the card, as the categories', and the text
on it is the colour itself, so there is no `-on-soft`.

| Role | Utility | Light | Dark | When to use |
|---|---|---|---|---|
| `--lf-series-nav` | `text-lf-series-nav`, `bg-lf-series-nav` | `#284b59` | `#8daab8` | The net worth, and the line of a price (D14); 9.03 and 7.12:1 on the card |
| `--lf-series-book-value` | `text-lf-series-book-value`, `bg-lf-series-book-value` | `#695326` | `#ddbb7a` | The book value, in the card and in the chart; 7.06 and 9.53:1 |
| `--lf-series-cash-in` | `text-lf-series-cash-in`, `bg-lf-series-cash-in` | `#2566cc` | `#73a2e6` | The cash that comes in (D2); 5.25 and 6.68:1. What goes out is `text-lf-secondary`: neither is a gain or a loss |
| `--lf-side-long` | `text-lf-side-long`, `bg-lf-side-long` | `#195e6c` | `#5ec4d4` | The LONG lots (D3); 7.08 and 8.58:1 on the card, 5.71 and 6.55:1 on its tint |
| `--lf-side-long-soft` | `bg-lf-side-long-soft` | `color-mix(in srgb, #195e6c 14%, #fafbfa)` | `color-mix(in srgb, #5ec4d4 14%, #151b19)` | Its tint (≈ `#dbe5e6` in light, `#1f3333` in dark) |
| `--lf-side-short` | `text-lf-side-short`, `bg-lf-side-short` | `#60671e` | `#d2ce5e` | The SHORT lots (D3); 5.85 and 10.58:1 on the card, 4.82 and 7.76:1 on its tint |
| `--lf-side-short-soft` | `bg-lf-side-short-soft` | `color-mix(in srgb, #60671e 14%, #fafbfa)` | `color-mix(in srgb, #d2ce5e 14%, #151b19)` | Its tint (≈ `#e4e6db` in light, `#2f3423` in dark) |
| `--lf-kind-garnet` | `text-lf-kind-garnet`, `bg-lf-kind-garnet` | `#ae295d` | `#df7ea5` | A kind a form tells apart by hue (D4), where no category's colour fits: the garnet, the second transaction of a merge; 6.18 and 6.37:1 on the card, 4.94 and 5.16:1 on its tint |
| `--lf-kind-garnet-soft` | `bg-lf-kind-garnet-soft` | `color-mix(in srgb, #ae295d 14%, #fafbfa)` | `color-mix(in srgb, #df7ea5 14%, #151b19)` | Its tint (≈ `#efdee4` in light, `#31292d` in dark) |
| `--lf-kind-cocoa` | `text-lf-kind-cocoa`, `bg-lf-kind-cocoa` | `#5e4337` | `#b88b6a` | The same: the cocoa, a fixed exchange rate; 8.67 and 5.76:1 on the card, 6.92 and 4.71:1 on its tint |
| `--lf-kind-cocoa-soft` | `bg-lf-kind-cocoa-soft` | `color-mix(in srgb, #5e4337 14%, #fafbfa)` | `color-mix(in srgb, #b88b6a 14%, #151b19)` | Its tint (≈ `#e4e1df` in light, `#2c2b24` in dark) |

## The neutrals of the drawings (round 5)

What stands behind the data of a chart. They are quiet on purpose, and none of them carries a text.

| Role | Utility | Light | Dark | When to use |
|---|---|---|---|---|
| `--lf-chart-grid` | — | `#bac7c0` | `#35443e` | The axes and the grids of a chart (D15), 1.68 and 1.70:1 on the card. No utility: only a canvas draws them |
| `--lf-map-empty` | — | `#e4e9e6` | `#161e1b` | A country with no data on a map (D12), 1.18 and 1.02:1 on the card: always under its diagonal hatch, or in dark it disappears (GR-D10). The ground of every hatch of a missing datum (`missingHatch.ts`). No utility |
| `--lf-map-hatch` | — | `#cdd5d0` | `#24312c` | The lines of a country with no weight on a world map, and only there (`emptyLandFill`): a background, 1.22 and 1.25:1 on the empty land, a declared exception to the 3:1. No utility |
| `--lf-map-border` | — | `#b8c4be` | `#2e3b36` | The border of every country on a world map, 1.73 and 1.49:1 on the card, the same exception: in dark it is what tells the land from the sea. No utility |
| `--lf-track` | `bg-lf-track` | `#e5efea` | `#1d2c27` | The coupons (D18): the stretch of a security's life in which it is yours |
| `--lf-track-line` | `border-lf-track-line` | `#6d877b` | `#5b786c` | The edge of that stretch, 3.74 and 3.61:1 on the card |
| `--lf-track-outer` | `border-lf-track-outer`, `bg-lf-track-outer` | `#aebbb4` | `#3a4943` | The life of the security outside it: a line at 1.91 and 1.84:1, under 3:1 by decision (GR-D15), because the coupons and the flag of the maturity say the same |
| `--lf-period` | `bg-lf-period` | `#f1f4f2` | `#1b2320` | The background of the period chosen on the page (D18), in a chart and under its rows in a table (`row-in-period`, GR-D36) |
| `--lf-period-line` | `border-lf-period-line` | `#d2dcd7` | `#2c3a34` | The edge of that background |
