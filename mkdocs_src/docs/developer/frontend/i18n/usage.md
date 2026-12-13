# 💻 Using Translations in Components

A component reads a key through the `t` store, with ICU MessageFormat values. One rule protects plurals, numbers
and dates across a language switch.

## 🏷️ Read a Key

Import the `t` store from `$lib/i18n`:

```svelte
<script>
  import { t } from '$lib/i18n';
</script>

<h1>{$t('dashboard.welcome')}</h1>
<p>{$t('common.save')}</p>
```

`$lib/i18n` also re-exports `_`, svelte-i18n's other name for the same store: `$_('common.save')` and
`$t('common.save')` are interchangeable, and both appear in the codebase.

## 🔀 Dynamic Values

Messages use the ICU MessageFormat syntax (svelte-i18n formats them with `intl-messageformat`):

```json
{
  "greeting": "Hello, {name}!",
  "positions": "{n, plural, one {# position} other {# positions}}"
}
```

Pass the variables under the `values` option:

```svelte
<p>{$t('greeting', {values: {name: 'Alice'}})}</p>
<p>{$t('positions', {values: {n: 3}})}</p>
```

Without `values` the message comes back as written, placeholders included: `$t('greeting', {name: 'Alice'})` renders
`Hello, {name}!`.

## ⚠️ Locale-Sensitive ICU Messages {: #locale-sensitive-icu }

svelte-i18n 4.0.1 (the locked version) caches compiled message formatters **by message text only**:
`getMessageFormatter` is wrapped in `monadicMemoize`, which keys the cache on its first argument and never sees the
locale (`frontend/node_modules/svelte-i18n/dist/runtime.js`). The app switches language in place, so a message that
is byte-identical in two catalogues keeps the rules of whichever locale compiled it first.

Only locale-sensitive elements are affected: `plural`, `selectordinal`, `number`, `date` and `time`. Plain text,
`{name}` substitutions and `select` render the same in every locale.

!!! example "A plural shared by English and French"

    `0` selects `one` in French but `other` in English. If the French catalogue reused the English `positions` text
    above verbatim, a page rendered in English first would keep showing `0 positions` after a switch to French,
    instead of `0 position`.

**Rule**: a locale-sensitive message is never byte-identical across catalogues. When a translation would coincide
with another locale's text, make it differ. For a French plural, add the CLDR `many` branch:

```json
{
  "positions": "{n, plural, one {# position} many {# positions} other {# positions}}"
}
```

The unit test `frontend/src/lib/i18n/catalogIcuLocale.test.ts` enforces the rule on the four catalogues. It also pins
the library behaviour: if a svelte-i18n upgrade adds the locale to the cache key, its characterization test turns
red, which is the signal to revisit the rule.
