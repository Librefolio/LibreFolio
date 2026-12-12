---
name: changelog
description: Use this skill whenever you write, edit or reorganise the repo-root CHANGELOG.md and its translations (CHANGELOG.it.md, CHANGELOG.fr.md, CHANGELOG.es.md) — a lane adding the line of its lot, the coordinator writing the lines of a train, a release chapter being regrouped or checked before a tag. It holds the structure (at least two levels inside a release), the theme groups and their titles in four languages, where a new entry goes, and the checks to run.
---

# Writing the CHANGELOG

The repo-root `CHANGELOG.md` is bundled into the app and shown in the in-app changelog modal (sidebar version click →
foldable panels). Three translations sit beside it: `CHANGELOG.it.md`, `CHANGELOG.fr.md`, `CHANGELOG.es.md`. The basic
rules (Keep a Changelog, SemVer, emoji on every heading, user-facing entries only) are in `CLAUDE.md`, «Changelog
Rules». This skill adds how a chapter is **organised**.

## 1. At least two levels inside a release (developer decision, 02/12/2026)

> «Il changelog tende a essere piatto, solo 1 livello: io vorrei che invece fosse almeno a 2 livelli, se serve anche
> più.» — a flat list of 75 lines under `### 🔄 Changed` is not readable: the reader looks for *their* area.

So every release chapter has this shape:

```markdown
## [1.4.0] - 2026-12-20            ← release
Two or three sentences that present the release (optional).

### ✨ Added                        ← kind of change (level 1)

#### 📥 Broker imports              ← theme (level 2): mandatory
- **Revolut X** statements import …
- **Deblock** (alpha): …

#### 📉 Risk Analysis
- …
```

- **`###` is the kind**: `🧪 Beta`, `✨ Added`, `🔄 Changed`, `🐛 Fixed`, `⚠️ Breaking changes`, in this order.
- **`####` is the theme**, and it is **mandatory**: no bullet sits directly under a `###`. A theme with a single entry
  is fine; a «Various» bucket is not — find the theme the user would look under.
- **A third level, when a theme is large** (more than ~12 entries, or two clearly separate areas inside it): group with
  a bold lead-in bullet and nested bullets, not with `#####`.

  ```markdown
  #### 🧾 Transactions and linked charges
  - **Linked charges** ([#25](…)): a Fee or a Tax can be linked …
    - in the form, «Charges» lists …
    - in the Bulk editor, …
  ```

  Why not `#####`: the modal's parser (`frontend/src/lib/features/changelog/changelog.ts`, `SUBSECTION_HEADING`)
  reads `####` to `######` as **the same** foldable level, so a `#####` would show as a sibling of its `####`, not
  inside it. If one day a real fourth fold is wanted, extend the parser first (a frontend lot), then this rule.
- The four files keep **the same headings in the same order, with the same entries in the same order**: a script can
  then check or regroup all four with one map (as on 02/12/2026), and a reviewer reads them side by side.

## 2. The themes (titles in the four languages)

Use these, in this order inside every `###`, and skip the ones a kind has no entry for. Add a new theme only when no
existing one fits, in all four files at once, and add it here in the same change.

| Key | EN | IT | FR | ES |
|---|---|---|---|---|
| import | 📥 Broker imports | 📥 Importazioni dai broker | 📥 Imports des courtiers | 📥 Importaciones de bróker |
| tx | 🧾 Transactions and linked charges | 🧾 Transazioni e spese collegate | 🧾 Transactions et frais liés | 🧾 Transacciones y gastos vinculados |
| rewards | 🪙 Rewards in kind (staking, airdrops) | 🪙 Premi in natura (staking, airdrop) | 🪙 Récompenses en nature (staking, airdrops) | 🪙 Recompensas en especie (staking, airdrops) |
| dash | 📊 Dashboard and Allocation | 📊 Dashboard e Allocazione | 📊 Tableau de bord et Allocation | 📊 Panel y Asignación |
| assets | 📦 Assets: list, search and editing | 📦 Asset: elenco, ricerca e modifica | 📦 Actifs : liste, recherche et modification | 📦 Activos: lista, búsqueda y edición |
| profile | 🧬 Asset profile and enrichers | 🧬 Profilo dell'asset e arricchitori | 🧬 Profil de l'actif et enrichisseurs | 🧬 Perfil del activo y enriquecedores |
| prices | 🔌 Price sources | 🔌 Fonti dei prezzi | 🔌 Sources de prix | 🔌 Fuentes de precios |
| fx | 💱 Exchange rates | 💱 Tassi di cambio | 💱 Taux de change | 💱 Tipos de cambio |
| lots | 🧮 Lots analysis | 🧮 Analisi dei lotti | 🧮 Analyse des lots | 🧮 Análisis de lotes |
| risk | 📉 Risk Analysis | 📉 Analisi del rischio | 📉 Analyse des risques | 📉 Análisis de riesgos |
| pac | 🎯 Portfolio rebalancer and PAC allocator | 🎯 Ribilanciatore e Allocatore PAC | 🎯 Rééquilibreur de portefeuille et Allocateur PAC | 🎯 Reequilibrador de cartera y Asignador PAC |
| aix | 🤖 AI Export | 🤖 AI Export | 🤖 Export IA | 🤖 Exportación IA |
| ui | 🖥️ Interface and accessibility | 🖥️ Interfaccia e accessibilità | 🖥️ Interface et accessibilité | 🖥️ Interfaz y accesibilidad |
| files | 🗂️ Files and storage | 🗂️ File e spazio di archiviazione | 🗂️ Fichiers et stockage | 🗂️ Archivos y almacenamiento |
| settings | ⚙️ Settings, plugins and accounts | ⚙️ Impostazioni, plugin e account | ⚙️ Paramètres, plugins et comptes | ⚙️ Ajustes, plugins y cuentas |
| platform | 🐳 Docker, backups and documentation | 🐳 Docker, backup e documentazione | 🐳 Docker, sauvegardes et documentation | 🐳 Docker, copias de seguridad y documentación |
| api | 🛠️ Server, API and command line | 🛠️ Server, API e riga di comando | 🛠️ Serveur, API et ligne de commande | 🛠️ Servidor, API y línea de comandos |

The titles reuse those of the earlier chapters (1.2, 1.3) wherever the theme is the same, so a reader finds the same
heading from one release to the next. Security, hosting, charts or asset events, used in earlier chapters, come back
when a release has entries for them, with their old titles.

Which theme, when an entry touches two: the one the **user** would open to find it (an AI Export change about risk
figures goes under 🤖 AI Export; a Risk tab change goes under 📉 Risk Analysis). An API change that only follows a feature
goes with the feature; 🛠️ Server, API and command line is for changes whose subject *is* the API or the CLI.

## 3. Adding an entry

1. Find the `###` of the kind, then the `####` of the theme; add the bullet **at the end of that theme**.
2. Write the same bullet, in the same place, in all four files. Use the **real labels** of each language's UI
   (read them from the i18n files: `«Analizza»`, `«Analyser»`, `«Analizar»`), never a translation of the English one.
3. A lane that writes its own line follows the same rule; the coordinator moves it if it landed elsewhere.
4. One entry = one user-visible change. Internal refactors stay out, unless they change what the user sees
   (a lighter image, a faster page).

## 4. Checks

```bash
./dev.py mkdocs translate-validate --file CHANGELOG.md --hide-localized
V=$(grep -m1 -oE '^## \[[0-9][^]]*' CHANGELOG.md | sed 's/^## \[//')   # once a chapter is numbered: as if tagged
GITHUB_REF=refs/tags/v$V ./dev.py mkdocs translate-validate --file CHANGELOG.md --hide-localized
GITHUB_REF=refs/tags/v$V ./dev.py mkdocs translate-diff --issues-only   # bold/math/heading counts per piece
frontend/node_modules/.bin/vitest run --maxWorkers=4 src/lib/features/changelog src/lib/components/layout
```

- Before committing a regrouping, prove nothing was lost: the multiset of bullet lines must be the same before and
  after, in each file (a short script, as on 02/12/2026).
- On release: set the chapter's date, tag `vX.Y.Z` (the developer's).

## Lessons learned (append, one dated line each)

- 02/12/2026 — The 1.4 chapter had 247 entries in four flat lists; regrouped into the themes above with one index map
  applied to the four files (their entries were already in the same order: check that first, by comparing per entry
  the number of `**`, backticks and issue links).
