# 🛠️ Managing Translations with `dev.py i18n`

`./dev.py i18n` edits the [sources](catalogue.md#sources): it finds a key's owner, writes the four languages there
and rebuilds the catalogue after every write. `./dev.py i18n --help` gives the exact text of every command.

## 🧭 Where a Key Goes {: #where-a-key-goes }

`./dev.py i18n where KEY` names the file that holds a key, or the one `add` would write it to (for a prefix, the
sources that hold its keys):

```text
$ ./dev.py i18n where common.save
frontend/src/lib/i18n/base/en.json (exists)
$ ./dev.py i18n where brokers.newFeatureTitle
frontend/src/lib/features/brokers/i18n/en.json (new key)
$ ./dev.py i18n where signals.rsi.newLevel
backend/app/services/signal_plugins/rsi/i18n/en.json (new key)
$ ./dev.py i18n where myFeature.title
frontend/src/lib/i18n/base/en.json (new key; 'myFeature' is a new namespace in base, the generic vocabulary: if it belongs to a subsystem or a plugin, use --into, or move it (dev.py i18n move myFeature --into <subsystem|family/plugin>))
```

A new key goes to the owner its path names ([Who Owns a Key](catalogue.md#key-ownership)):

| The key sits under… | It goes to |
|---|---|
| a branch one plugin's keys share (`signals.rsi` above) | that plugin |
| a branch only plugins share (`brimPlugins.<new>`, `risk.analytics.<new>`, `assets.providerParams.<new>`, `pluginSettings.asset.<new>`) | nowhere: `add` refuses and asks for `--into <family>/<plugin>` |
| anything else | the subsystem with the longest declared prefix, else `base` |

`add` also refuses without `--into` every new key of a plugin whose keys share no branch (Borsa Italiana). A key that
opens a new top-level namespace in `base` comes with the notice above, from `where` and `add` alike; an explicit
`--into` is the author's choice and prints none.

## ➕ Add, Update, Remove Keys

```bash
# Add a key in the four languages, to the source that owns it
./dev.py i18n add "dashboard.new_feature" --en "New Feature" --it "Nuova Funzionalità" --fr "Nouvelle Fonctionnalité" --es "Nueva Característica"

# Name the source: base, a subsystem, or a plugin as <family>/<plugin> (its folder must hold plugin.py)
./dev.py i18n add "signals.typicalPrice.name" --en "Typical Price" --it "…" --fr "…" --es "…" --into signal_plugins/typical_price

# Update an existing key in specific languages, in the source that holds it
./dev.py i18n update "dashboard.title" --en "My Dashboard" --it "La mia Dashboard"

# Remove a key (or the branch under it) from every source and language
./dev.py i18n remove "obsolete.key"

# Show what would be removed, without changing anything
./dev.py i18n remove "obsolete.key" --dry-run

# Remove without confirmation prompt
./dev.py i18n remove "obsolete.key" -f
```

`add` prints the file it wrote (`📁 Source: …/<lang>.json`); pass `--into` for a plugin's keys
([Known Limits](#limits)). Removing the last key of a plugin's fragment deletes the fragment.

## 🔎 Search and Explore

```bash
# Search for keys or values containing a query (keys + values in every language)
./dev.py i18n search "broker"

# Search only in keys
./dev.py i18n search "broker" -k

# Search only in values
./dev.py i18n search "broker" -v

# Restrict the value search to one or more languages (comma-separated)
./dev.py i18n search "courtier" -l fr

# Show key tree structure
./dev.py i18n tree

# Show tree for a prefix with key counts, two levels deep
./dev.py i18n tree "fx" --counts -d 2
```

`search` shows every key it finds in the four languages, followed by the source that owns it (the *Source* column).

## ⚙️ Build and Check {: #build-and-check }

```bash
# Regenerate src/lib/i18n/<lang>.json from the sources
./dev.py i18n build

# A missing translation is an error instead of an English fallback
./dev.py i18n build --strict

# Overwrite a generated file edited by hand
./dev.py i18n build --force

# Validate the sources, strictly: every rule of the sources, every language complete
./dev.py i18n check

# Accept a missing translation, as the build does
./dev.py i18n check --lenient

# Also prove the catalogue equal to the one at a git revision
./dev.py i18n check --against <rev>
```

`--against` compares key by key and language by language, without the English fallback. It is the proof that a
reorganisation lost nothing.

??? info "A revision with the four catalogue files tracked"

    `--against` and `absorb` also read a revision where the four `src/lib/i18n/<lang>.json` files were tracked
    single files: those files are its catalogue. Otherwise they merge the sources tracked at that revision.

## 🚚 Move, Split, Absorb {: #move-split-absorb }

```bash
# Move every key under a prefix, in every language, to another source
./dev.py i18n move "signals.typicalPrice" --into signal_plugins/typical_price

# Put every key of base and of the subsystems in the folder its declared prefix names
./dev.py i18n split

# Replay what a branch changed in the catalogue since its merge-base
./dev.py i18n absorb --base <merge-base> --theirs <branch>
```

- **`move PREFIX --into SOURCE`** moves a key, or every key under a prefix, in every language. `SOURCE` is `base`, a
  subsystem, or `<family>/<plugin>`. A move that puts a key outside the folder its prefix names is refused and writes
  nothing: to hand a branch to another subsystem, declare its prefix there and run `split`.
- **`split`** puts every key of `base` and of the subsystems where its declared prefix says, and leaves the plugins'
  keys alone. It is re-runnable: with nothing to move it answers «Every key is already in place».
- **`absorb --base REV --theirs REV [--prefer ours|theirs]`** is a three-way merge, per key and language, of base,
  ours (the sources here) and theirs. What only theirs changed is applied, a new key going where `add` would put it.
- **An `absorb` conflict** is a value both sides changed differently, or a key one side removed while the other
  changed one of its translations (one conflict on the whole key). Without `--prefer` every conflict is listed and
  nothing is written; `--prefer` settles them all one way.
- **`absorb` is all or nothing**: any problem writes nothing. A new key under a branch only plugins share has no owner
  to guess: add it first with `add --into`, then absorb again.

## 🚧 Known Limits {: #limits }

- **A plugin mounted at runtime has no translations.** The fragments are merged when the frontend is built, so a
  plugin added with a docker-compose volume has its code but not its keys, and the UI shows its untranslated
  fallback.
- **The development server does not watch the sources.** `npm run dev` generates the catalogue when it starts; a
  source you edit by hand reaches it only after `./dev.py i18n build`. The `dev.py i18n` commands rebuild by
  themselves.
- **`add` does not know the plugins' spaces.** Without `--into`, the first key of a new signal or Tool lands in a
  subsystem (`charts`, `tools`), and so does the first settings key of an FX provider (`pluginSettings`). Only
  `utils gate-plugin-i18n-ownership` catches it: always pass `--into <family>/<plugin>` for a plugin's keys.
