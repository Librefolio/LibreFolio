# 🧩 Kinds, Off and Busy

A kind changes the button's role and ARIA, not its look; off and busy change whether it acts and stays reachable.

## 🧩 The kinds {: #kinds }

### 🔀 `pressed` — a toggle {: #kind-pressed }

`pressed` (a boolean) gives `aria-pressed="true"` or `"false"` and draws the selected control when true, whatever the
`variant`. Absent, there is no `aria-pressed`. From `lib/features/brokers/lots/LotsAnalysisPanel.svelte`:

```svelte
<Button label={method} help={$_(method === 'FIFO' ? 'brokers.lots.methodFifoHint' : 'brokers.lots.methodLifoHint')} size="sm" compact pressed={activeMethod === method} onclick={() => (activeMethod = method)} data-testid="lots-method-{method}" />
```

### 📋 `menu` — a menu button {: #kind-menu }

`menu` is a snippet: the button gets `aria-haspopup="menu"`, `aria-expanded`, the ▾, and renders the snippet right
after itself while `open` is true. A click toggles `open`, so bind it:

```svelte
<Button label={…} bind:open={moreOpen}>
    {#snippet menu({close, anchor})}
        <!-- the menu, anchored on `anchor`; `close()` closes it -->
    {/snippet}
</Button>
```

This shape is the contract of `Button.svelte` and is covered by `Button.test.ts`; no production component uses it.
The app's header menus (`HelpMenu.svelte`, `LanguageSelector.svelte`) are disclosures instead: `expanded={isOpen}` plus
`aria-haspopup="menu"` and `aria-controls` passed through the rest props, with the panel rendered by the component.

### 🔽 `expanded` — a disclosure {: #kind-expanded }

`expanded` gives `aria-expanded` and a ▾ that turns while open. It never goes with `menu`, which has its own: the
component throws at mount if both are given. From `lib/components/ui/input/TagInput.svelte`:

```svelte
<Button variant="ghost" size="xs" dense display="icon" label={$t('common.showSuggestions')} expanded={dropdownOpen} onclick={toggleDropdown} data-testid="tag-input-toggle" />
```

### 🔗 `href` — a link that looks like a button {: #kind-href }

With `href`, `Button` renders an `<a>` with the same classes and the same `pressable` behaviour; `target` and `rel`
pass through. From `lib/features/portfolio-view/PortfolioTransactionsBar.svelte` (the broker page passes it
`transactionsUrl`):

```svelte
<Button size="sm" display="auto" hideWordBelow="sm" icon={ArrowRightLeft} label={$_('brokers.viewInTransactions')} help={$_('brokers.viewInTransactionsHint')} href={transactionsUrl} data-testid={`${testIdPrefix}-view-in-transactions`} />
```

- The `<a>` branch carries only `aria-label`, `aria-disabled` (with `reason`, a reachable icon, or `busy`) and
  `data-disabled-reason`. It has no `aria-busy`, `aria-pressed` or `aria-expanded`, and renders no `menu`.
- Keep `href` for plain navigation, and never rely on `disabled` alone on a link with a word: an `<a>` has no native
  `disabled`, so it stays live.
- A link that needs an attribute `Button` does not pass (`download`) is written by hand — see
  [Hand-written elements](hand-written.md#hand-written).

### 💡 `help` and `math` — an explanation under the name {: #kind-help }

`help` is a plain-text explanation shown in the bubble under the name (or alone, when the word is in view). It is the
element's description for a screen reader (`aria-describedby`); the name stays the name. From
`lib/components/ui/modals/SyncResultRow.svelte`:

```svelte
<Button variant="ghost" tone={result.status === 'failed' ? 'danger' : 'warning'} size="xs" dense icon={RotateCw} display="icon" label={$t('common.retry')} help={statusTooltip} tipPosition="top" onclick={() => onRetry(result.id)} data-testid="sync-retry-row" />
```

- `math` renders the bubble's inline `$…$` with KaTeX. `DocsLink` passes it with no `help`, because its name is a
  signal's description sentence, which may hold a formula (`lib/components/ui/DocsLink.svelte`). A help with `math` is
  read to a screen reader as its MathML, never as the TeX source.
- `tipPosition` (`top`, `bottom`, `left`, `right`) chooses the side for the mouse and the keyboard; a finger always
  opens the bubble above, below only when there is no room.
- A text that only explains, with no action, is not a `Button`: it is an `ExplainLabel` (rule R1) — see
  [ExplainLabel](../feedback.md#explainlabel).

## ⛔ Off and busy {: #off-busy }

There are three ways to be off, and they differ in whether the button stays reachable:

| Props | DOM | Reachable | What a tap, click or Tab focus shows |
|-------|-----|-----------|--------------------------------------|
| `disabled` alone, word shown (`display` `text` or `icon-text`) | native `disabled` | No | Nothing |
| `disabled` alone, `display="icon"` or `display="auto"` | `aria-disabled="true"` | Yes | The name (nothing for an `auto` whose word is in view; the click is still stopped) |
| `reason` (with `reasonCode`) | `aria-disabled="true"`, `data-disabled-reason` | Yes | The reason |
| `busy` (with `busyLabel`) | `aria-busy="true"`, `aria-disabled="true"` | Yes | The spinner; Tab still shows the name as for any button |

- **An icon stays reachable** because its name must reach the finger even while it is off. The explicit `display`
  decides, never the measured width, so the tests stay deterministic: an `icon-text` button with `disabled` is natively
  disabled.
- **`reason`** is the sentence, from an i18n key; **`reasonCode`** a stable code published as `data-disabled-reason`,
  which the tests read instead of the text. From `lib/components/ui/media/ImageEditModal.svelte`:

    ```svelte
    <Button label={$_('uploads.qualityDown')} icon={Minus} display="icon" size="sm" reason={notReadyReason} reasonCode="edit-not-ready" onclick={decrementQuality} data-testid="image-edit-quality-down" />
    ```

- **`busy`** never sets native `disabled`, so the focus stays where it is. The icon (or the `leading`) becomes the
  spinner without changing the width, and `busyLabel` replaces the word meanwhile («Saving…»). From
  `lib/features/auth/RegisterCard.svelte`:

    ```svelte
    <Button label={$_('auth.register')} variant="primary" size="lg" type="submit" busy={loading} busyLabel={$_('common.loading')} class="mt-2" data-testid="register-submit" />
    ```

In every reachable case the click is stopped in the capture phase (`preventDefault` and `stopImmediatePropagation`),
before any handler of the element. So a `type="submit"` button that is off or busy does not send its form — neither by
a click nor by the Enter of a field, whose implicit submission clicks the default button. `Button.test.ts` checks
both.

The base classes draw every off state the same way for every variant: `opacity-50`, the not-allowed cursor
(`aria-busy:cursor-progress` while busy), and the hover colours only on a live button
(`not-disabled:not-aria-disabled:hover:`). Never add a grey of your own.
