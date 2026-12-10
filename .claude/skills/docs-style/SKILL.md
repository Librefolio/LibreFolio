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
| `admin/service_exposure.en.md`, `admin/service_exposure_funnel.en.md` | Levels from the simplest to the most complete («Level 1 … Level 4»), each with its own numbered steps; blocks of 20–26 words |
| `admin/connection_proxy.en.md` | The common part first, then one tab per proxy; each step says in bold **where** you write it |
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
  Example: `admin/backup_restore` (from the app, from the command line, the instance key) → three sub-pages.
- **A command line and a screen are two subjects**: a page that mixes what the admin clicks and what they type
  (`admin/users`) becomes a GUI page with screenshots and a CLI page with commands.
- **A reference of commands** (`admin/cli_backup`, `admin/cli_tools`): one sub-page per command or per family of
  commands, never one page that condenses them all.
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
- After a pipeline run: `./dev.py mkdocs translate-diff --issues-only` and fix what it reports.

### Tone — three registers

| Area | Audience | Register |
|------|----------|----------|
| `user/`, `admin/` | End users | 🟢 Friendly and guided |
| `developer/` | Developers | 🟡 Technical but accessible |
| `financial-theory/` | Technical readers | 🔴 Specialised and rigorous (LaTeX) |

### Headings

- H1–H3 carry **one** emoji at the start. A page whose title shows a transaction type icon
  (`static/icons/transactions/*.png`) has the icon **instead** of the emoji, never both. `extra.css` draws that icon
  in a rounded box on the panel colour, as the app's transaction form does.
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
- A node that sets its own `fill` (`style X fill:#…` or a `classDef`) also sets `color:` — `#1b1b1b` on a light fill,
  `#ffffff` on a dark one. The gate `utils docs-mermaid-colours` fails otherwise.
- A script that must see a diagram's SVG goes in the head of `overrides/main.html`, before Material's bundle, never in
  `extra_javascript` (Material draws into a closed shadow root).

### Tables

No width markup: `static/extra.css` gives a table of three or more columns the page width, a floor and a ceiling per
cell and a higher floor for the last column; `javascripts/table-code-wrap.js` lets a long log message in a cell wrap.
Prefer a table to a list when each item has the same two or three properties.

### Code blocks

Always with a language tag (`bash`, `yaml`, `ini`, `json`, `python`…). A command block says, in the sentence before
it, **where** it runs (host terminal, inside the container, `.env`).

### Show it: screenshots and charts carry the idea (rule 10)

A page about something the user sees **shows it**. The gallery holds about 190 shots per language and theme
(`mkdocs_src/docs/gallery/<viewport>/<lang>/<theme>/<category>/`): before writing a page about a screen, a dialog or a chart, look for its shots
(`ls mkdocs_src/docs/gallery/desktop/en/light/<category>/`) and put the main one under the first heading. A user or
admin page about a screen with no image at all is a page to fix. Models: `user/fx/detail/` (one shot per sub-page),
`user/dashboard/charts`, `admin/email_flows` (one diagram per flow).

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

The path resolves to `{basePath}/gallery/{viewport}/{lang}/{theme}/{category}/{name}.webp`, then the same `.png`,
then the public site's.

---

## Before you hand a page in

- [ ] Every claim checked against today's code (agent `docs-writer`, «The one idea»).
- [ ] No history words, no dates of change, no internal codes (rules 1–2):
      `grep -nE "no longer|now (shows|has|is)|used to|earlier version|(since|from|before) 1\.[0-9]|\blot [A-Z0-9]" <page>`.
- [ ] Within budget; otherwise split (rule 3). No block over 60 words (rule 4).
- [ ] One subject per page; a page with many subjects, or GUI and CLI mixed, is split (rule 3).
- [ ] A page about a screen shows it; text under an image or diagram tells the idea, never repeats it (rule 10).
- [ ] Each section opens with what the reader does (rule 5).
- [ ] Nothing the reader never notices (rule 6); each fact once (rule 7).
- [ ] An example with invented numbers for each non-obvious idea (rule 8).
- [ ] `./dev.py mkdocs build` (strict) and `./dev.py mkdocs check-links` green; nav in four languages if a page was
      added or moved.
