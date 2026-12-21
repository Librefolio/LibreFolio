# 🔘 Buttons

Every button in the app is the standard `Button`, in `lib/components/ui/button/`. The family holds:

| Piece | File | What it is |
|-------|------|------------|
| `Button` | `Button.svelte` | The component: look, behaviour and ARIA wired together. Its header comment is the contract |
| `CloseButton` | `CloseButton.svelte` | The ✕ of a dialog, a panel or a banner |
| `ButtonGroup` | `ButtonGroup.svelte` + `buttonGroup.ts` | Buttons joined into segments: view toggles, period presets |
| `buttonClasses()` | `buttonClasses.ts` | The look alone: one string of classes, colour roles only |
| `use:pressable` | `pressable.svelte.ts` | The behaviour alone: tap, long press, name, reason |
| `button.css` | `button.css` | What utility classes cannot say: the finger target, no callout, the long-press outline, the spinner |

`$lib/components/ui/button` (`index.ts`) exports the components and `pressable`. Import the rest from its own file:
`buttonClasses()` and the look's types from `buttonClasses.ts`; the timing constants `LONG_PRESS_MS`,
`MOVE_TOLERANCE_PX`, `HOVER_DELAY_MS` and `LONG_PRESS_CLICK_WINDOW_MS` from `pressable.svelte.ts`.

These pages are the long version, with examples, for a contributor. The short rules live in
`.github/instructions/frontend.instructions.md` («Buttons» and «Help beside a text (R1–R5)»). The variants and the
colour roles each one draws live in the skill `.claude/skills/design-system/SKILL.md` («13. Buttons»). When these pages
and the code disagree, the code wins: the header comment of `Button.svelte` and the tests in `Button.test.ts`.

A debug build also serves a bench with every case, to try with a finger on a real phone: `/button-lab`
(`lib/dev/button-lab/ButtonLab.svelte`). A release build answers 404 there.

## 📑 Pages {: #pages }

- 👆 **[Behaviour, `label` and `display`](behaviour.md)** — press, name, what is drawn
- 🧩 **[Kinds, Off and Busy](kinds.md)** — toggle, menu, disclosure, link, help; off and busy
- 🎨 **[Look and Content](look.md)** — variants, shapes, slots, `CloseButton`, `ButtonGroup`
- 🛠️ **[Not Buttons and Hand-Written Controls](hand-written.md)** — roles, `buttonClasses()` + `use:pressable`, pitfalls
- 🧪 **[Tests and the Gate](tests-and-gate.md)** — assertions, the ratchet, `EXCEPTIONS`
