# 👆 Behaviour, `label` and `display`

What a button does when pressed or asked, and what `label` and `display` draw and name.

## 👆 The behaviour every button shares {: #behaviour }

A button does one thing when pressed, and tells its name when asked. The two never mix.

| Who | Gesture | Effect |
|-----|---------|--------|
| Finger, pen | Tap (released before 500 ms) | The action, on release (the browser's `click`) |
| | Long press (500 ms, moving less than 10 px) | The name, **no action**: the click that follows is dropped |
| | Moves more than 10 px | Nothing: it is a scroll |
| Mouse | Rests 500 ms | The name |
| | Click | The action; the name closes and stays closed until the pointer leaves and comes back |
| Keyboard | Focus brought by Tab | The name, at once (a focus given back by a closing dialog shows nothing) |
| | Enter, Space | The action |
| | Esc | Closes the name |

Touch is told by the event's `pointerType`, not by a media query: Playwright's `click()` stays a mouse click in the
`mobile` project, and a tablet with a mouse behaves as a computer. A plain `click` with no pointer sequence before it
(a test's `fireEvent.click`, a screen reader, `element.click()`) acts.

The press of a finger, with the timings of `pressable.svelte.ts`:

```mermaid
flowchart LR
    D["Finger or pen down"] --> G["Outline grows<br/>(lf-pressing)"]
    G -->|"moves more than 10 px"| S["Nothing: a scroll"]
    G -->|"released before 500 ms"| A["click → the action"]
    G -->|"500 ms reached"| N["The name shows<br/>(or the help, the reason)"]
    N --> X["A click within 400 ms<br/>is dropped"]
```

While the finger rests, the focus outline grows over the 500 ms (`.lf-pressing` in `button.css`; a fixed outline under
`prefers-reduced-motion`). A busy button starts no press at all.

### 👁️ The name shows only when the word is out of view {: #when-the-name-shows }

The bubble never repeats what is already written on the button:

- **The word is out of view** (an icon-only button, a word hidden by `display="auto"`, a `shortLabel` standing for a
  longer name, a `truncate` word that is cut right now): the bubble opens with the name in bold, then the help or the
  reason under it.
- **The word is in view**: the bubble is the help or the reason alone, without a title. With neither, there is no
  bubble — and a long press still does not act.

The check runs at the moment the bubble would open (`wordVisible()` in `Button.svelte`), so a word that a container
query hides is read as hidden. Only one bubble is open in the whole app at a time.

## 🏷️ `label` and `display` {: #label-display }

`label` is mandatory and comes from an i18n key. It is three things at once: the accessible name for everyone
(`aria-label` whenever the word in view is not it), the bubble's bold line, and what a long press shows.

| `display` | Drawn | Default when |
|-----------|-------|--------------|
| `text` | The word | No `icon` and no `leading` |
| `icon-text` | Icon and word | An `icon` or a `leading` is given |
| `icon` | The icon alone (square shape) | — |
| `auto` | Icon and word; the word hides by a rule the place already has | — |

`auto` measures nothing and picks no width of its own. It carries one of two rules; with neither, the word always
shows.

- **`hideWord`** — the parent decided. The page toolbars pass `hideWord={!showActionLabels}` from
  `createResponsiveLayout` (see [Toolbar & Responsive Layout](../toolbar.md)); the Sidebar's «Log out» passes
  `hideWord={collapsed}`. From `routes/(app)/brokers/[id]/+page.svelte`:

    ```svelte
    <Button label={$_('common.edit')} icon={Pencil} display="auto" hideWord={!showActionLabels} size="sm" onclick={() => (editModalOpen = true)} data-testid="broker-edit-button" />
    ```

- **`hideWordBelow`** — a threshold: a viewport breakpoint (`sm`, `md`, `lg`, `xl`: the word hides below it) or a
  container size (`@xs` … `@4xl`: while the nearest `@container` ancestor is narrower). `WORD_HIDDEN_BELOW` maps each
  value to its Tailwind class (`sm` → `max-sm:hidden`). From `routes/(app)/brokers/+page.svelte`:

    ```svelte
    <Button label={$_('brokers.addBroker')} icon={Plus} display="auto" hideWordBelow="sm" variant="primary" bind:element={addBrokerButton} onclick={openCreateModal} data-testid="add-broker-button" />
    ```

**`shortLabel`** is a shorter word drawn beside the icon while the full `label` stays the name; the bubble then shows
the full name. The chart toolbar (`lib/components/charts/ChartToolbar.svelte`) uses it for its type and view toggles:

```svelte
<Button label={$t('chart.typeLine')} shortLabel={$t('chart.typeLineShort')} pressed={chartType === 'line'} onclick={() => onChartTypeChange?.('line')} data-testid="chart-type-line" />
```
