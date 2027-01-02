---
name: docs-style
description: Use this skill whenever you write, extend or restructure a page of the LibreFolio guide under mkdocs_src/docs/ (user, admin, developer or financial-theory pages, .en.md or developer .md) — a new feature's page, a lot adding a line to an existing page, a page split into sub-pages. It holds how a page reads (a photo of today, short blocks, what the user does first, one fact in one place, examples with invented numbers), when a page is split, what never goes in the guide, and the MkDocs mechanics (admonitions, tabs, diagrams, tables, gallery images, translations).
---

# Writing the LibreFolio guide

## The one idea

The guide is **a photo of the project today**, written so a reader understands it **fast and without detours**.
It is not a diary of how the feature got here, and not a list of every edge case the code handles.

The developer's words, after reviewing the user pages (08/10/2026): «è un muro di testo, troppi dettagli tecnici …
vale per tutto … semplificare e scorporare, mettere in dev manual le cose tecniche e qui le info utili». And on
09/12/2026, about the pages written since: «troppo lunghe, troppo prolisse, non spezzano a sufficienza in capitoli e
sotto file», with «fino al 7 luglio era così, ma poi …» inside them.

**How pages went bad**: they were not born long. Between October and December 2026 the Transactions page, the
transaction form and the admin Settings page each grew three to four times, one appended line per lot. So these rules
hold **for every edit**, not only for new pages: before adding a line, check the budget below.

**Pages that read well** (the developer's choice; use them as models):

| Page | What to copy |
|---|---|
| `user/installation.en.md` | Prerequisites in one tab per OS, then numbered step headings («1. Create a project folder»), each command block with a comment per line |
| `admin/service_exposure.en.md`, `admin/service_exposure_funnel/` | Levels from the simplest to the most complete («Level 1 … Level 4»; Level 4 in `multi_funnel`), each with its own numbered steps; blocks of 20–26 words |
| `admin/connection_proxy/` | The common part first (`index`), then one tab per proxy (`per_proxy`); each step says in bold **where** you write it |
| `user/connection-security.en.md`, `user/transactions/import/scalable.en.md` | Reviewed by the developer (12/10/2026): short lists, a folded panel for the rare cases |
| `user/fx/detail/chart.en.md` | One subject per sub-page, a worked example with numbers |

---

## The rules

### 1. A photo of today — no history in the text

The guide says what the app does now. How it was before, when it changed and why go in `CHANGELOG.md` (skill
`changelog`), never in a page.

- Never: «no longer», «now shows», «used to», «earlier versions», «from 1.3», «since …», dates of a change.
- ❌ *«A backup made from the app or the command line is no longer deleted after an hour: it stays on the server
  until you delete it.»*
- ✅ *«A backup stays on the server until you delete it.»*

**One exception: data an older version left behind**, when the reader must act on it (a username with `@`, an export
of the old format). It goes in **one** collapsed admonition at the end of its section, in the present tense, naming
what the reader sees and what to do:

```markdown
??? info "Data from an earlier version"

    An account may have a username with an `@`, such as `anna@example.com`. Sign in with your email address instead.
```

History **of the world** is not a diary and stays: a currency that ended in 1993, a bank that changed its quote.

### 2. No internal names

Lot, lane, train, wave and workstream codes (`A-46`, `TL-17`, `lot MF-D4`, «workstream E», «lane 66») mean nothing to
a reader and age at once. They belong in the journal and in commit messages. This holds in the developer manual too.

- ❌ *«**The length of a new username** (lot A-46). `_new_username_refusal()` checks …»*
- ✅ *«**The length of a new username.** `_new_username_refusal()` checks …»*

### 3. Short pages — split, do not append

A page does **one** thing: one screen, one tool, one broker, one flow. Indicative budgets (prose, code blocks
excluded):

| | User / admin page | Developer page |
|---|---|---|
| Page | about **1500 words** | about **3000 words** |
| One `##` section | about **400 words** | about **800 words** |
| One paragraph or list item | **≤ 60 words, ≤ 3 sentences** | ≤ 80 words |

The numbers are a signal, not the goal: the goal is a page that is clear and quick. Measured on 09/12/2026, pages that
read well have blocks of 24–30 words on average and at most 2–6 blocks over 60 words; the pages that read badly have
38–53 words per block and 10–26 blocks over 60.

**Split by subjects, not by length** (developer review of the admin guide, 10/12/2026). What makes a page hard to
search is the number of subjects it holds, not its size:

- A long page about **one** subject is fine. `admin/backup_moving` is long because it holds full tables of errors and
  what each means: one subject, well located.
- A page with **many subjects** (many `##` that a reader looks for on their own) is split, even when each chapter
  reads well: one sub-page per subject gives each its own address in the search and a link that lands on it.
  Example: `admin/backup_restore` → one sub-page per subject: backup from the app, from the command line, restore
  from each, the instance key, the copies kept on the server, the space they take.
- **A command line and a screen are two subjects**: a page that mixes what the admin clicks and what they type
  (`admin/users`) becomes GUI pages with screenshots and a CLI part with commands (`admin/users/command_line/`).
- **A reference of commands** (`admin/cli_backup`, `admin/cli_tools`, `admin/users/command_line/`): one sub-page per
  command or per family of commands, never one page that condenses them all.
- **A page of flows** (`admin/email_flows`): one sub-page per macro flow, each with its diagram.
- **Every subject has a heading.** Options listed as bold lines or table rows without a `##`/`###` are invisible to
  the search index: a reader cannot land on them. If a list of settings needs one heading each, it is a sub-page.

**When an edit would go past the budget, split the page** instead of appending:

1. Make a folder named after the subject: `user/transactions/linked-charges/`.
2. `index.en.md` says in a few lines what the subject is, shows the main screen, and links each sub-page with one line.
3. One sub-page per subject a reader looks for on its own (model: `user/fx/detail/` — `index`, `chart`, `measures`,
   `signals`, `data-editor`, `provider`).
4. Update the nav in `mkdocs_src/mkdocs.yml` in all four languages (see «Adding or removing a page» in the
   `docs-writer` agent), and every inbound link: `grep -rn "old-page" mkdocs_src/docs/`.
5. Keep every anchor other pages or the app link to. Leave a two-line section with the same anchor that points to
   the new page (as `user/transactions/form.en.md#linked-charges` does). On an admin page, an anchor that moved to
   another page goes in `MOVED_ANCHORS` of `javascripts/moved-anchors.js`, which sends old addresses to the new page
   (checked by `test_docs_admin_references.py`).

Wide pages with alternatives (one proxy, one OS, one broker account) use content tabs: the reader reads one tab, so
the page's length is the common part plus the longest tab.

### 4. One idea per block

A paragraph or list item holds one action or one fact, in at most three sentences. A list item that needs a fourth
sentence is two items, or an item plus a collapsed detail.

- ❌ A 232-word bullet «**Merging into a transfer or an exchange** — a transaction that still has linked charges cannot
  become half of a pair, … A reset that touches a row of a merge not saved yet … undoes that merge too …»
- ✅ *«A transaction with linked charges cannot become half of a transfer or an exchange. Unlink its charges first.»*

### 5. What the user does first, details after

A section opens with what the reader wants to do, as numbered steps (or one sentence on what they get), then what
they see. Rare cases, limits and «what if» come after, in a collapsed admonition or a short «Limits» list.

```markdown
## 🔄 Sync all pairs

1. On the FX page, choose the period.
2. Click **Sync All**.
3. Click **Start Sync**.

??? info "📅 History shorter than the period"

    …
```

A procedure of several steps can make each step a heading («### 📁 1. Create a project folder»), so it shows in the
table of contents. When there are alternatives of growing complexity, order them as levels, simplest first, each a
`##` with its own steps (model: `admin/service_exposure`).

Headings name what the reader does or looks for («Link a charge», «Read the result»), not how the code is organised.

### 6. Leave out what the reader never notices

Ask of every sentence: **would an ordinary user ever notice this?** If not, it goes to the developer manual, or
nowhere. Typical candidates: how a reset undoes an unsaved merge, the order of internal checks, which request carries
what, what happens to a row that is never sent, the reason the code refuses a corner case.

The user guide keeps: what to click, what you see, what it means for your figures, what you can lose, the limits you
will meet. The developer manual keeps: why, how, which module, which rule code.

### 7. One fact in one place

Write a fact once, in the page where a reader looks for it first; elsewhere link it with one line.

- ❌ «Link — tick one transaction and the charges that belong to it …» written in full in the list section and again
  in the bulk workspace section; the six types that can have charges listed twice on one page; «a secret entered under
  the new key would become unreadable …» in three pages.
- ✅ The full text once; elsewhere *«Link the charges as in the list ([Link a charge](…)).»*

### 8. An example with invented numbers

Every idea that is not obvious gets an example with **invented, round numbers**, in an `example` admonition, never
real figures from a real portfolio or person.

```markdown
!!! example "A purchase with its commission"

    You buy shares for 1,000.00 EUR and pay a 2.00 EUR commission. Add **+ Fee** with *2.00*: the line reads
    **Total charged 1,002.00 EUR**.
```

Prefer one worked example to three sentences of explanation.

### 9. Admonitions for limits and warnings

- `!!! warning` — the reader can lose data or money, or a step cannot be undone.
- `??? info` (collapsed) — a rare case, a limit, data from an earlier version (rule 1).
- `!!! example` — rule 8.
- `!!! tip` — a shortcut worth knowing.

The title says the condition, not a category: *«A sync overwrites rates you edited by hand»*, not *«Note»*. Never put
the main content of a section in an admonition.

---

### 11. A sequence of steps reads as one path

Steps the reader follows in order (the first start, how to import, a broker's export, a setup) are one path:

- **One section of the menu per path**, named for what the path achieves (*First start*, *How to Import*), with the
  steps inside it, numbered in the title and in the menu (*1. Register Your Account*). What is not a step (the
  installation pages beside the first start, an overview) goes in its own section or before the steps.
- **Each step page ends with a previous/next bar** to the step before and the step after. The first step's
  *previous* is the path's overview (or nothing); the last step's *next* is what the reader does after the path.

```markdown
<nav class="lf-step-nav" markdown>
[← 1. Register Your Account](register.md){ .lf-step-nav__prev }
[3. Welcome Setup & Quick Tour →](welcome.md){ .lf-step-nav__next }
</nav>
```

The bar is styled by `static/extra.css`; the link texts are the target pages' titles, translated with the page.

### 12. A setting or a variable: name, what it does, default, where it is explained

A page that lists environment variables or settings gives each one its own heading (the name, in code), one or two
sentences on what it does and when to change it, `**Default**: …`, then the link to the page that explains it in
depth. The detail (valid values, side effects) follows, short. Model: `admin/configuration/protections`. The reader
scans the headings, reads the default, and only follows the link when the option matters to them.

### 13. A theory page shows the idea from every angle it has

An indicator or a signal is explained from three angles, each in its own section: **💡 Financial Meaning** (what it
says about the price and how a trader reads it), **🔢 Mathematical Formula** (the formula and its parameters), and
**🎛️ Signal Processing Equivalent** (the same computation as a filter: what it passes, what it cuts, its lag).
Seeing one computation from three sides is what makes it click. Model: `financial-theory/technical-analysis/
indicators/ema`. A new indicator or signal page has all three; when one angle really has nothing to add, leave it
out rather than invent one.

### 14. The option we recommend stands out

A table that compares options, one of which we recommend, highlights that row: put
`<span class="lf-recommended"></span>` at the start of one of its cells and the row takes the accent tint
(`static/extra.css`). Model: the level table of `admin/service_exposure`. One recommended row per table, and the
text says why.

## Shape of a user page

```markdown
# 📎 Title — what the page is about

One or two sentences: what this is and why the reader cares.

<div class="screenshot-container">…the main screen…</div>

---

## ➕ The first thing the reader does

1. …
2. …

## 👁️ What you see

- …

??? info "A limit or a rare case"

    …

---

## 🔗 Related

- 📝 **[Other page](other.md)** — one line
```

---

## MkDocs mechanics

### Structure

```text
mkdocs_src/
├── mkdocs.yml                  # Main config, nav with nav_translations
├── docs/
│   ├── user/                   # User manual (.en/.it/.fr/.es.md)
│   ├── admin/                  # Admin manual (.en/.it/.fr/.es.md)
│   ├── developer/              # Developer manual (English only, plain .md)
│   ├── financial-theory/       # Financial theory (4 languages, LaTeX)
│   ├── gallery/                # UI screenshots (desktop + mobile)
│   ├── static/                 # CSS, logo, favicon, icons
│   └── javascripts/            # Custom JS (gallery loader, lang selector, diagrams)
├── aphra-pipeline/             # LLM translation pipeline
└── site/                       # Build output (gitignored)
```

### Language and translations

- New text is written in **English** (`.en.md`); the developer manual is English only, by design.
- **Large changes** to a page (a rewrite, new text): IT, FR and ES come from the Aphra pipeline
  (`./dev.py mkdocs translate`, skill `devpy-mkdocs`), run once, at the end of the release, when the developer asks.
  Never stamp them: the debt is real.
- **Small, punctual changes** (a sentence removed or reworded, a link, a page split by moving existing text): translate
  them at once, in the same lot, with a light agent (Sonnet or Haiku) that edits the three translations directly (same
  headings and anchors, tabs indented 4 spaces, an empty line after each admonition), then
  `./dev.py mkdocs translate-stamp --file <page>.en.md` if the page was in sync before, and
  `./dev.py mkdocs translate-validate` on the pages touched (developer, 10/12/2026).
- After a pipeline run, or any edit to a translation: the closing checks of the release pipeline, all of them
  (`translate-diff`, `translate-validate`, the CHANGELOG as if tagged, `check-links`, `build`), listed in the skill
  `devpy-mkdocs` «Closing checks». Fix what they report in the translation, never in the English page.

### Who is who: administrator, instance owner, broker owner

Three people, three words (developer, 02/01/2027). The app and the guide use the same one:

| Who | EN | IT | FR | ES |
|---|---|---|---|---|
| Runs a self-hosted LibreFolio | administrator | amministratore | administrateur | administrador |
| Holds a **managed** instance, run by a hosting provider | instance owner | titolare | titulaire | titular |
| Owns a broker, or an account | owner | proprietario | propriétaire | propietario |

- «Titolare» appears only where the page is about a managed instance, and the page says so the first time
  («su un'istanza gestita, il titolare…»). A page about installing, updating or backing up your own server never needs it.
- An instance has one owner: always the singular.

### Tone — three registers

| Area | Audience | Register |
|------|----------|----------|
| `user/`, `admin/` | End users | 🟢 Friendly and guided |
| `developer/` | Developers | 🟡 Technical but accessible |
| `financial-theory/` | Technical readers | 🔴 Specialised and rigorous (LaTeX) |

### Headings

- H1–H3 carry **one** emoji at the start. A page whose title shows a transaction or asset type icon
  (`static/icons/transactions/*.png`, `static/icons/asset-types/*.png`) has the icon **instead** of the emoji, never
  both. `extra.css` draws those icons in a rounded box on the panel colour, as the app's transaction form does, so
  they read on both themes.
- Go no deeper than H3 in a user page; a fourth level means the page should be split.

### Admonitions — the empty line is mandatory

Always an empty line between the `!!!`/`???` line and the 4-space-indented body (Prettier removes the indentation
otherwise).

```markdown
!!! note "Title"

    Content indented 4 spaces.
```

### Content tabs — 4-space indentation

Content under `=== "Tab"` is indented by exactly **4 spaces**, inner code blocks and lists included, in every language
(the pipeline has emitted 1 space, which shows the tabs one under the other).

```markdown
=== "Linux"

    Content indented 4 spaces.

=== "macOS"

    Content indented 4 spaces.
```

### Diagrams

- Mermaid inline, never a PNG. Diagrams for flows, state machines and who-calls-what.
- Keep each small: few nodes, short labels, `flowchart LR` or `TD`, or several small diagrams instead of one big one.
- The site serves Mermaid and its **ELK layout** from pinned copies (`./dev.py cache js`). Write `layout: elk` in the
  frontmatter only when it reads better than the default (many nodes, nested subgraphs).
- Colours: see «Colour in a diagram» below.
- A script that must see a diagram's SVG goes in the head of `overrides/main.html`, before Material's bundle, never in
  `extra_javascript` (Material draws into a closed shadow root).

#### Colour in a diagram

**It depends on what the diagram shows. Ask: would the reader understand less if this box were grey?** If not, leave it
neutral; a diagram with no colour at all is fine. The page says what a box means, `class A,B lf-ok`, and never writes a
colour: the values come from the app's palette, in both themes (`javascripts/mermaid-early.js`). The gate
`utils docs-mermaid-colours` refuses a hand-written one.

| Meaning | Class | For |
|---|---|---|
| Neutral | none | a step, a datum, an actor: most boxes |
| Positive | `lf-ok` | where the reader wants to arrive: sent, active, found |
| Negative | `lf-no` | where the road ends badly: refused, failed, not reachable |
| Warning | `lf-warn` | it goes on, but somebody must look: a conflict, a missing part |
| Main | `lf-main` | what the page is about: a thick edge, no colour |

| The diagram shows | Colour | ✅ Good | ❌ Bad |
|---|---|---|---|
| A flow with outcomes | its ends | «Email sent» `lf-ok`, «Refused: …» `lf-no` (`admin/email_flows/public_url`) | the steps in between in green because they go well |
| A yes/no choice | the two exits, only if one is good and the other bad for the reader | «sees 203.0.113.7» `lf-ok`, «sees the proxy» `lf-no` (`admin/connection_proxy/visitor_address`) | «Skip» in red when a file belongs to another plugin: nothing failed |
| States | the states that settle it | «Active» `lf-ok` (`admin/email_flows/verification_waiting`) | «Waiting» in amber: waiting is not a problem |
| Who calls what, who does what | `lf-main` on the one to three boxes the page explains | the methods a plugin writes, the core's steps neutral (`asset_plugin_guide`) | a colour per component or per owner: with three owners or more, use subgraphs or a sequence |
| Phases | none | «Phase 1 — Search» in the subgraph's title | phase 1 blue, phase 2 green |
| A network | `lf-main` on LibreFolio, `lf-no` on what cannot be reached | «Other Local Services» `lf-no`, with «Cannot expose» on its arrow (`admin/service_exposure_funnel`) | a colour per machine |
| A sequence, a database schema | none | the `else` line says «refused» | a coloured `rect` band behind the messages |
| A chart with lines or bars | automatic, in order; two lines at most | «The upper line is the tax paid at the end» (`fundamentals/taxation`) | «the blue line»: the value changes with the theme |
| A callout (admonition) | the type is the colour, chosen by meaning (rule 9) | `warning`: «A sync overwrites rates you edited by hand» | `danger` or `tip` to make a plain note stand out |

- **The words say it too.** Take the colour away: the box still reads «Refused», «Sent», ✅.
- **Colour the ends of the road, not the road.** An arrow or a subgraph never has a colour: its label or title speaks.
- **«No» is not always bad.** Red is for what stops the reader; an ordinary other way stays neutral.
- Shape is free: a dashed outline (`classDef soft stroke-dasharray: 5 5`) or a thicker one, explained in the text.

**A box that invites.** On the home page, one box that invites the reader to act, «Stay updated?», wears the app's
accent green (`--lf-selected`, `--lf-focus`, `--lf-link`). It is an invitation, not a success: one per page, and never
the `success` roles.

### Tables

No width markup: `static/extra.css` gives a table of three or more columns the page width, a floor and a ceiling per
cell and a higher floor for the last column; `javascripts/table-code-wrap.js` lets a long log message in a cell wrap.
Prefer a table to a list when each item has the same two or three properties.

### Code blocks

Always with a language tag (`bash`, `yaml`, `ini`, `json`, `python`…). A command block says, in the sentence before
it, **where** it runs (host terminal, inside the container, `.env`).

### Show it: screenshots and charts carry the idea (rule 10)

A page about something the user sees **shows it**. The gallery holds about 235 shots per language and theme
(`mkdocs_src/docs/gallery/<viewport>/<lang>/<theme>/<category>/`): before writing a page about a screen, a dialog or a chart, look for its shots
(`ls mkdocs_src/docs/gallery/desktop/en/light/<category>/`) and put the main one under the first heading. A user or
admin page about a screen with no image at all is a page to fix. Models: `user/fx/detail/` and
`user/dashboard/charts/` (one shot per sub-page), `admin/email_flows` (one diagram per flow).

**An image replaces text, it does not illustrate it.** The text tells the **idea** and leans on the image to show it;
it never describes, cell by cell, what the image already shows.

- ❌ *«The table has the columns Date, Type, Amount and Broker. The Type column shows an icon and the name of the
  type. The last column has a menu.»* (the screenshot already says all of it)
- ✅ *«Each row is one movement of money or of shares; the ⋮ menu at its end holds what you can do with it.»* + the
  screenshot.
- ❌ under a flow diagram: *«First the user clicks Send, then the server checks the token, then it writes the
  email…»* (the diagram, read aloud)
- ✅ under the same diagram: *«The token is checked before anything is written: a stale link changes nothing.»* (why
  the flow is shaped that way)

The same holds for Mermaid diagrams and for charts drawn from data: the text says what to notice and why, the picture
shows the shape. If the text and the picture say the same thing, cut the text.

#### Where the image goes

- **Under the first heading, after one sentence on what the screen is for.** The reader sees the screen before any
  detail. `user/fx/detail/chart.en.md`: *«The heart of the pair detail page: the pair's rate history over the selected
  period.»*, then the chart, then the sections.
- **A block of a screen: question, image, reading.** Each sub-page of `user/dashboard/risk/` is one block of the tab
  and does it: `hurt` opens with the question (*«How much could you lose, and how bad has it already been?»*), the
  shot `risk-hurt`, then **Tools shown** (each figure with its theory link) and **How to read it**.
- **In a theory page, after the idea it shows.** `lot-returns`
  (`financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/`) gives the formula of a lot's total return, then
  the chart, then one sentence that ties the two: *«The Value / Return comparison chart, switched to Return mode, plots
  exactly this percentage.»* The image is where the reader meets the formula on screen.

- **Show it where the reader chooses.** A page that introduces its sub-pages (an index, an overview) gives each
  sub-page's section its shot, or a carousel of its states, and then the link. The sub-page may show it again: here
  the image tells the reader at once what the sub-page is about, and whether it is what they are looking for. ❌
  `user/dashboard/charts/` named its three charts and only linked them. ✅ Each chart's section: one sentence, the
  carousel of its modes, the link.
- **A shot that exists is used.** Before leaving a section about something on screen without an image, look in the
  gallery: if the shot is there, put it in. If it is not, decide whether one would show the idea; if it would, add it
  to the gallery spec or leave the placeholder (see «Gallery images») and say so in your report. Never leave a
  section bare because nobody looked.
- **A single image stands centred.** An image that is neither beside another nor in a carousel is centred on the
  page: a screenshot alone in its paragraph is centred by `static/extra.css`, and a `screenshot-container` carries
  `margin: 1rem auto`. Never float a lone image to the left.

#### How many

One image per subject the reader sees: a screen, a dialog, a block of a screen, a mode of a chart. Not one per
paragraph. Measured on the pages the developer praised (10/12/2026): `user/fx/detail/` has one shot per sub-page
(380–800 words each); `user/dashboard/risk/` one per block, each block a sub-page of 300–570 words (`what-if` adds
one for its Simulation box); `user/dashboard/kpi-cards` one per card.

- **Never the same shot twice on a page.** ❌ `user/transactions/import/how-to`, before its split, opened with a
  carousel of seven wizard steps, then showed five of them again in their own sections: the carousel added
  nothing. ✅ Each step's shot once, under its step.
- **A split takes the shots along.** Each sub-page gets the shot of its subject, as `user/fx/detail/` does. ❌ After
  the `user/dashboard/positions/` split all its shots sat in the index carousel, and `holdings`, `period` and
  `lot-blocks` had none, though the gallery holds `positions-holdings-table`, `positions-performance-table` and
  `fifo-lots-wac-chart`.

#### Carousel or single image

- **Carousel** (`lf-screenshot-carousel`): several states of **one** thing, which the reader compares by flipping —
  the **Abs** and **%** modes of one chart (`user/dashboard/charts/growth`), the Type, Sector and Area tabs of one panel
  in **Now** and **History**, the transaction form for each type (`user/transactions/form`). `data-title` names the
  state, so the text does not list them.
- **Single image**: one screen or one dialog, which the text below talks about. When a section talks about one state
  only, it gets that state as a single image: `user/dashboard/charts/pnl` gives **Line**, **Candles** and **Income** one
  shot each, under their own headings.

#### Mermaid or screenshot

- **Screenshot** for what the reader sees: a screen, a dialog, a chart drawn from data. Never draw a screen in
  Mermaid.
- **Mermaid** for what has no screen: a decision, a flow across steps or actors, the life of a request.
  `admin/email_flows` has one flowchart per decision (*«`LIBREFOLIO_PUBLIC_URL` set and valid?»*) and a sequence
  diagram for who sends what; each indicator of `financial-theory/technical-analysis/indicators/` has one small diagram
  of its filter.

#### What to write under a chart or a diagram

The picture shows the shape; the text says what the shape **means**, which the picture cannot say. The models, all
from `user/dashboard/charts/` and `fifo-engine/fifo-lot-analysis/`:

| The text says | Example |
|---|---|
| What a distance or a shape means | *«The gap between the two lines is your Total P&L»* (Abs view) |
| What the chart cannot show | `!!! warning "Highs and lows are hypothetical"`: a candle adds up highs that were never reached together |
| How it ties to a number elsewhere | *«Dividend, Interest and Reward add up exactly to the Income row of the Period P&L card»* |
| A trap in reading it | `!!! warning "The purchase bars are not the Purchase Cost KPI"`: a flow per period, not a level |
| What a colour or a size encodes, when the chart has no legend for it | *«its colour marks the broker where the lot was opened, its size the lot's opening value»* |

Under a diagram the same: what the branch means for the reader. `admin/email_flows` names a branch and says what
follows from it, which the diagram does not draw: *«The «no» branch of the diagram … the test email still works;
Require Email Verification cannot be turned on»*, and a `!!! info "🛡️ Why"` for the reason of the shape.

The text never says: the colour of a series the legend already names, which button sits in which corner, the columns
of a table on screen, the list of what a screen holds. Each ❌ below is what a page said before its rewrite, the ✅
the shape of the fix:

- ❌ `user/dashboard/charts/pnl`, **Line**: *«The line is green above zero and red below. A dashed grey line marks the
  P&L of the first day in view: the gap to it is what you gained or lost since the left edge.»*
- ✅ *«The gap to the dashed line is what you gained or lost since the left edge of the chart.»*
- ❌ `user/dashboard/charts/allocation-panel`, under a carousel of its six charts: *«the pie for Now, the area chart for
  History»*, and further down *«a donut for Type, Sector and Asset, a world map for Area»*.
- ✅ *«**Now** is the split on the last day of the range; **History** shows how it shifted, handy to see
  rebalancing.»*
- ❌ `user/settings/about/`, under the shot of the tab: *«The About tab shows: Current LibreFolio version; License
  (AGPL-3.0); Links to the GitHub repository and documentation; A Support LibreFolio card…»*
- ✅ *«Which version runs here, under which license, and where to get help.»* + the shot; then only what the shot does
  not show: the **System Information** grid with its **Copy for Issue** button, and the installed plugins.
- ❌ `user/transactions/import/how-to/review`: *«Every row to import in one grid — status, date, type, security,
  broker, quantity, cash and tags»*, right above the grid.
- ✅ *«The last check before anything is saved: match each security, then read the status badges.»*

#### The `alt` describes, the prose explains

The `alt` attribute says what the image shows, in full, for a screen reader and for a reader whose image does not
load. `user/dashboard/charts/pnl`: *«The Portfolio Growth chart in P&L mode, Line view: the Total P&L line in green, the
dashed grey line at the P&L of the first day in view, and a dashed line per broker»*. The description lives there,
once; the prose does not repeat it.

### Gallery images

Never invent a screenshot: the gallery is generated (`./dev.py mkdocs gallery`). Reference an existing shot through
`data-category`/`data-name`; when a needed shot does not exist, leave
`<!-- [Screenshot Placeholder: <name> — <what it shows>] -->` and say so in your report.

```html
<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="list" alt="FX List"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>
```

Several related shots: the `lf-screenshot-carousel` component.

```html
<div class="lf-screenshot-carousel" data-carousel="my-carousel-id" data-carousel-interval="3000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="settings" data-name="user-preferences" data-title="User Preferences">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="settings" data-name="global-settings" data-title="Global Settings (Admin)">
</div>
```

The path resolves to `{basePath}/gallery/{viewport}/{lang}/{theme}/{category}/{name}.webp`, then the public site's.
The loader picks the reader's language and theme.

- **A wrong name passes every check.** The strict build and `check-links` do not read `data-name`, and the loader
  only falls back to other addresses: a misspelt shot is an empty frame. Every name must be in the gallery page
  (`gallery/desktop.en.md` and `gallery/mobile.en.md` list every shot of the spec) or in the spec that takes them;
  from `mkdocs_src/docs/`:

    ```bash
    for n in $(grep -ho 'data-name="[^"]*"' <your pages> | cut -d'"' -f2 | sort -u); do
      grep -q "data-name=\"$n\"" gallery/desktop.en.md ||
        grep -rqF "$n" ../../frontend/e2e/gallery.spec.ts ../../frontend/e2e/fixtures || echo "unknown: $n"
    done
    ```

- **A part of a screen.** `kpi-card-crop-container`, `chart-crop-container` and `alloc-crop-container`
  (`static/extra.css`) show a part of a full-screen shot, with pixel offsets for the 1280 px desktop viewport
  (`user/dashboard/kpi-cards`, `user/dashboard/charts/`). A change of layout moves them; for a new part of a screen,
  prefer a gallery shot of the element itself.
- **A shot that does not exist yet** is added to the gallery spec (`frontend/e2e/gallery.spec.ts`, fixtures
  `frontend/e2e/fixtures/gallery*.ts`) and generated with `./dev.py mkdocs gallery -f "<name>"`; until then, the
  placeholder comment above.
- **The gallery pages list every shot (standard, developer decision 11/12/2026).** A shot added to the spec goes,
  in the same change, into the section of its screen in `gallery/desktop.en.md` **and** `gallery/mobile.en.md`. The
  reader browses the whole app there, and the pages are the list every `data-name` of the guide is checked against.
  Check that no shot is missing, from `mkdocs_src/docs/`:

    ```bash
    for f in gallery/desktop/en/light/*/*.webp; do c=$(basename $(dirname $f)); n=$(basename $f .webp)
      for g in desktop mobile; do grep -q "data-category=\"$c\" data-name=\"$n\"" gallery/$g.en.md || echo "$g: $c/$n"; done
    done
    ```

---

## Before you hand a page in

- [ ] Every claim checked against today's code (agent `docs-writer`, «The one idea»).
- [ ] No history words, no dates of change, no internal codes (rules 1–2):
      `grep -nE "no longer|now (shows|has|is)|used to|earlier version|(since|from|before) 1\.[0-9]|\blot [A-Z0-9]" <page>`.
- [ ] Within budget; otherwise split (rule 3). No block over 60 words (rule 4).
- [ ] One subject per page; a page with many subjects, or GUI and CLI mixed, is split (rule 3).
- [ ] A page about a screen shows it, one shot per subject and none twice; text under an image or diagram tells
      what it means, never what it shows; every `data-name` is known to the gallery (rule 10).
- [ ] Each section opens with what the reader does (rule 5).
- [ ] An overview shows each sub-page's shot before its link; a lone image is centred (rule 10).
- [ ] A new gallery shot is listed in both `gallery/desktop.en.md` and `gallery/mobile.en.md`.
- [ ] Steps of one path are grouped and numbered, each with its previous/next bar (rule 11).
- [ ] Settings and variables: heading, what it does, default, link (rule 12); a recommended option highlighted (rule 14).
- [ ] An indicator or signal page: financial meaning, formula, signal processing equivalent (rule 13).
- [ ] Nothing the reader never notices (rule 6); each fact once (rule 7).
- [ ] An example with invented numbers for each non-obvious idea (rule 8).
- [ ] `./dev.py mkdocs build` (strict) and `./dev.py mkdocs check-links` green; nav in four languages if a page was
      added or moved.
