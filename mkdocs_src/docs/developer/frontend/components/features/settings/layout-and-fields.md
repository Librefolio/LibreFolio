# 📐 Layout, Category Menu and Field Components

The pieces a settings tab is built from: the `SettingsLayout` shell, the shared category menu, and one field component
per setting type. All live in `lib/features/settings/`.

---

## 📐 SettingsLayout {: #settingslayout }

`SettingsLayout.svelte` is the shell of the Preferences tab, the one tab that uses it.

**What it draws:**

- **Two-column layout**: the category menu on the left, the content on the right; stacked on a phone, with the menu as
  a dropdown above the content.
- **Global actions**: **Save All**, **Undo All**, **Reset All** in the header (`SettingBulkActions`).
- **Lock toggle**: an optional lock button, which prevents accidental edits.

**Props:**

| Prop | Role |
|---|---|
| `categories` | Array of `{ id, icon, labelKey }` for the menu |
| `selectedCategory` | ID of the currently active category filter; `''` is *All* |
| `hasChanges` | Shows Save/Undo |
| `hasNonDefaults` | Shows Reset |
| `isLocked` | State of the edit lock |
| `showLock` | Draws the lock toggle |
| `title`, `description` | The header's heading and the line under it |
| `isSaving` | A save runs: the bulk actions wait |
| `isBusy` | A load or a save is in flight: published as `data-busy` (and `aria-busy`) on the root, `settings-layout` |
| `onsaveAll`, `onundoAll`, `onresetAll`, `ontoggleLock` | Callbacks of the header's buttons |

---

## 🧭 SettingsCategoryNav {: #settingscategorynav }

The category menu of a settings page, written once: `SettingsLayout` (Preferences), `GlobalSettingsTab` and
Settings › Plugins use it.

- **Rendered twice by its page.** `mode="phone"` above the content: the «Category» label, a trigger and a dropdown
  (`sm:hidden`), closed by a choice, a second press or a click outside. `mode="sidebar"` as the first column of the
  page's row (`hidden sm:block`, `w-[12.5rem]`, sticky under the header).
- **The page keeps the state.** It passes `entries` («All» first, then `{id, icon, label}`), `selected`, `onselect`,
  and for the phone `triggerLabel` and `triggerIcon`: each page decides what an unknown selection shows (Preferences
  «All», Global settings the id).
- **What it publishes.** `{testIdPrefix}-category-{key}` in the sidebar, `{testIdPrefix}-mobile-category-{key}` in the
  dropdown, `{testIdPrefix}-mobile-category-trigger` and `-menu`.
- Every entry carries its selected state as `aria-selected`: the sidebar is a vertical `tablist` of tabs, the dropdown
  a `listbox` of options.
- `key` is the entry's `testKey`, else its `id`: Preferences' «All» has the id `''` and the key `all`. The prefixes are
  `settings` (Preferences), `global-settings` and `plugin-settings` (Settings › Plugins).
- **Counts and dots (the Plugins menu).** An entry may carry `count`, shown after its label and published as
  `data-count` (muted unless selected; a whole entry at 0 muted).
- It may also carry `dot`, an amber dot with the look of `TabBar`'s, named by the `dotLabel` prop. Global settings and
  Preferences pass neither.
- **Tests.** `SettingsCategoryNav.test.ts` (the component); the pages' own `SettingsLayout.test.ts` and
  `GlobalSettingsTab.test.ts` cover it as those pages use it; the Plugins menu is in `PluginSettingsTab.test.ts`
  (PST-28…33).

---

## 🔧 Field Components {: #field-components }

Each setting type has a component that handles its own UI and events:

| Component | Input |
|---|---|
| **`SettingSelect`** | Generic dropdown (uses `SimpleSelect`) |
| **`SettingCurrency`** | Searchable currency selector (uses `CurrencySearchSelect`, which loads its own options) |
| **`SettingTheme`** | Radio buttons for Light/Dark/Auto theme with visual preview |
| **`SettingNumber`** | Number input, `int` or `float`, with `min`, `max`, `step` and `unit`; `attention` draws a dot beside the label, named by that text |
| **`SettingToggle`** | Boolean toggle switch (`Switch`) |

**Common props of the field components:**

- `value`: two-way bound value.
- `label`: field label; `hint`: helper text; `icon`: an optional icon.
- `isModified`: highlights the field if changed.
- `isNonDefault`: shows a «Reset to Default» action, only while the field has no pending edit (`SettingActions.svelte`).
- `isLocked`: disables input; `isSaving`: a save runs.
- `onsave`, `onundo`, `onreset`, `onchange`: callbacks.

**`embedded`.** `SettingSelect`, `SettingCurrency` and `SettingTheme` also accept **`embedded`**: when `true`, the row
drops its own padding and bottom border so it can sit inside a parent card without a double separator.

- The Preferences tab renders rows in a list and keeps the default.
- The Global Settings tab embeds these wrappers in its own per-setting cards and passes `embedded`
  ([GlobalSettingsTab](global-settings.md#globalsettingstab-admin-only)).

**`wide`.** `SettingSelect` also accepts **`wide`**, for long options: the field is wider and the row's buttons go below
it. Its list opens upwards when there is no room below, as in the last row of a page.

---

## 💻 Usage Example {: #usage-example }

Both components take callback props (`onsaveAll`, `onundoAll`, `onresetAll` on the layout; `onsave`, `onundo`,
`onreset` on a field), not component events:

```svelte
<script lang="ts">
  import SettingsLayout from '$lib/features/settings/SettingsLayout.svelte';
  import SettingSelect from '$lib/features/settings/SettingSelect.svelte';

  let original = $state('option1');
  let value = $state('option1');
  let hasChanges = $derived(value !== original);

  function save() {
    // persist `value`, then:
    original = value;
  }
</script>

<SettingsLayout title="My Settings" {hasChanges} onsaveAll={save} onundoAll={() => (value = original)}>
  <SettingSelect
    bind:value
    label="Choose Option"
    options={[{value: 'option1', label: 'One'}]}
    isModified={hasChanges}
    onsave={save}
    onundo={() => (value = original)}
  />
</SettingsLayout>
```
