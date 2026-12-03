// @vitest-environment jsdom
/**
 * DataTableToolbar — the selection bar, in its two variants (lane 65 UX, U8). Vitest + jsdom.
 *
 * Contract.
 * - `variant="inline"` (the default: the bar inside a modal, as it always was) renders where it is placed and draws the
 *   actions as icons.
 * - `variant="floating"` (the pages) is a `role="toolbar"` fixed at the bottom of the content: it exists only while at least one
 *   row is selected, shows the words of the actions (`toolbar-action-<id>-label`, the short label when an action has one),
 *   keeps a gap before the destructive action, and reserves room at the bottom of the page (`--lf-selbar-space` on the
 *   root element) so the last row is never hidden behind it.
 * - In both: `selection-toolbar` carries `data-selected-count`, the count button (`selection-toolbar-clear`) clears the
 *   selection, an action calls its `onClick`.
 * - `Esc` deselects only while the focus is inside the floating bar.
 * - No assertion reads a translated text.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {flushSync} from 'svelte';
import {Pencil, Trash2} from 'lucide-svelte';
import {fireEvent, render, screen, setupI18n} from '$test/component';
import {touch} from '$test/longPress';
import DataTableToolbar from './DataTableToolbar.svelte';

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => {
    document.documentElement.style.removeProperty('--lf-selbar-space');
});

/**
 * The bubble of a standard Button (85 BTN-3): a bold first line, the name, drawn only while the word is out of view, then
 * the help or the reason. `name` is that bold line ('' when there is none), `text` the rest.
 */
function tipParts(tip: HTMLElement): {name: string; text: string} {
    const strong = tip.querySelector('strong');
    const full = tip.textContent ?? '';
    const name = strong?.textContent?.trim() ?? '';
    return {name, text: (strong ? full.replace(strong.textContent ?? '', '') : full).trim()};
}

/** A focus brought by Tab (the keydown first: `pressable` shows a name only to a keyboard focus), and the bubble it opens. */
async function tabTo(button: HTMLElement): Promise<HTMLElement> {
    await fireEvent.keyDown(document, {key: 'Tab'});
    button.focus();
    flushSync();
    return screen.findByTestId('tooltip-content');
}

function actions() {
    const edit = vi.fn();
    const remove = vi.fn();
    return {
        edit,
        remove,
        list: [
            {id: 'edit', icon: Pencil, label: 'Edit selected (3)', shortLabel: 'Edit', primary: true, onClick: edit},
            {id: 'delete', icon: Trash2, label: 'Delete', variant: 'danger' as const, onClick: remove},
        ],
    };
}

describe('variant floating', () => {
    it('is a labelled toolbar that exists only with a selection', async () => {
        const {list} = actions();
        const view = render(DataTableToolbar, {selectedCount: 0, bulkActions: list, variant: 'floating'});
        expect(screen.queryByTestId('selection-toolbar')).toBeNull();

        await view.rerender({selectedCount: 3, bulkActions: list, variant: 'floating'});
        const bar = screen.getByTestId('selection-toolbar');
        expect(bar).toHaveAttribute('role', 'toolbar');
        expect(bar).toHaveAttribute('aria-label');
        expect(bar).toHaveAttribute('data-variant', 'floating');
        expect(bar).toHaveAttribute('data-selected-count', '3');

        await view.rerender({selectedCount: 0, bulkActions: list, variant: 'floating'});
        expect(screen.queryByTestId('selection-toolbar')).toBeNull();
    });

    it('shows the words of the actions, the short one where there is one, and the primary and destructive ones marked', () => {
        const {list} = actions();
        render(DataTableToolbar, {selectedCount: 3, bulkActions: list, variant: 'floating'});
        expect(screen.getByTestId('toolbar-action-edit-label')).toHaveTextContent('Edit');
        expect(screen.getByTestId('toolbar-action-edit-label')).not.toHaveTextContent('selected');
        expect(screen.getByTestId('toolbar-action-delete-label')).toHaveTextContent('Delete');
        expect(screen.getByTestId('toolbar-action-edit')).toHaveAttribute('data-primary', 'true');
        expect(screen.getByTestId('toolbar-action-delete')).toHaveAttribute('data-danger', 'true');
        // The full label stays the name of the button for the pointer and the readers.
        expect(screen.getByTestId('toolbar-action-edit')).toHaveAttribute('aria-label', 'Edit selected (3)');
    });

    it('reserves room at the bottom of the page while it shows, and gives it back', async () => {
        const {list} = actions();
        const view = render(DataTableToolbar, {selectedCount: 2, bulkActions: list, variant: 'floating'});
        expect(document.documentElement.style.getPropertyValue('--lf-selbar-space')).not.toBe('');
        await view.rerender({selectedCount: 0, bulkActions: list, variant: 'floating'});
        expect(document.documentElement.style.getPropertyValue('--lf-selbar-space')).toBe('');
    });

    it('the count button clears the selection and an action calls its handler', async () => {
        const {list, edit} = actions();
        const onClearSelection = vi.fn();
        render(DataTableToolbar, {selectedCount: 3, bulkActions: list, variant: 'floating', onClearSelection});
        await fireEvent.click(screen.getByTestId('toolbar-action-edit'));
        expect(edit).toHaveBeenCalledTimes(1);
        await fireEvent.click(screen.getByTestId('selection-toolbar-clear'));
        expect(onClearSelection).toHaveBeenCalledTimes(1);
    });

    it('Esc deselects only while the focus is inside the bar', async () => {
        const {list} = actions();
        const onClearSelection = vi.fn();
        render(DataTableToolbar, {selectedCount: 3, bulkActions: list, variant: 'floating', onClearSelection});

        await fireEvent.keyDown(document.body, {key: 'Escape'});
        expect(onClearSelection).not.toHaveBeenCalled();

        await fireEvent.keyDown(screen.getByTestId('toolbar-action-edit'), {key: 'Escape'});
        expect(onClearSelection).toHaveBeenCalledTimes(1);
    });
});

describe('variant inline (the default)', () => {
    it('keeps the bar as it was: in place, icons only, nothing reserved at the bottom of the page', async () => {
        const {list, remove} = actions();
        const onClearSelection = vi.fn();
        render(DataTableToolbar, {selectedCount: 3, bulkActions: list, onClearSelection});
        const bar = screen.getByTestId('selection-toolbar');
        expect(bar).toHaveAttribute('data-variant', 'inline');
        expect(bar).toHaveAttribute('data-selected-count', '3');
        expect(bar).not.toHaveAttribute('role', 'toolbar');
        expect(screen.queryByTestId('toolbar-action-edit-label')).toBeNull();
        expect(document.documentElement.style.getPropertyValue('--lf-selbar-space')).toBe('');

        await fireEvent.click(screen.getByTestId('toolbar-action-delete'));
        expect(remove).toHaveBeenCalledTimes(1);
        await fireEvent.click(screen.getByTestId('selection-toolbar-clear'));
        expect(onClearSelection).toHaveBeenCalledTimes(1);
    });

    it('Esc does nothing in the inline bar', async () => {
        const {list} = actions();
        const onClearSelection = vi.fn();
        render(DataTableToolbar, {selectedCount: 3, bulkActions: list, onClearSelection});
        await fireEvent.keyDown(screen.getByTestId('toolbar-action-edit'), {key: 'Escape'});
        expect(onClearSelection).not.toHaveBeenCalled();
    });
});

// ---------------------------------------------------------------------------
// 66 F6 — the reason of a disabled action: `hint` (its tooltip) and `reason` (`data-disabled-reason`)
// ---------------------------------------------------------------------------

/**
 * An action may carry `hint?: string | (() => string)` — what its tooltip says while it is disabled, instead of the label —
 * and `reason?: string`, published as `data-disabled-reason` on `toolbar-action-<id>` while it is disabled. Both are
 * optional and additive: an action without them renders exactly as before (the shared bar of every other page).
 *
 * 85 BTN-3: every action is a standard `Button`, with no native `title` and no `Tooltip` wrapper. Its name is its
 * `aria-label` (the label); its bubble (`tooltip-content`) opens at a Tab focus, and for a disabled action with a hint at a
 * click too. In the inline bar (icons) the bubble is the name in bold, then the hint of a disabled action; in the floating
 * bar (`display="auto"`) the bold name depends on whether the word is in view, which jsdom does not measure, so only the
 * text under it is asserted there. The texts are the test's own: nothing here is translated.
 */
describe('hint and reason of an action (66 F6)', () => {
    const LABEL = 'Link the charges';
    const HINT = 'The charges are on another broker';
    const REASON = 'brokerMismatch';

    function linkAction(extra: Record<string, unknown>) {
        return {id: 'link-charges', icon: Pencil, label: LABEL, onClick: vi.fn(), ...extra};
    }

    /** The inline bar's bubble for an action (an icon: its name in bold, then the hint of a disabled one), opened by Tab. */
    async function inlineTip(id: string): Promise<{name: string; text: string}> {
        return tipParts(await tabTo(screen.getByTestId(`toolbar-action-${id}`)));
    }

    describe('variant floating', () => {
        it('backward compatibility: an action without hint or reason has its label as name and no title, enabled or disabled, and no data-disabled-reason', () => {
            const {list} = actions();
            render(DataTableToolbar, {selectedCount: 3, bulkActions: [...list, linkAction({disabled: true})], variant: 'floating'});

            for (const [id, label] of [
                ['edit', 'Edit selected (3)'],
                ['delete', 'Delete'],
                ['link-charges', LABEL],
            ]) {
                const button = screen.getByTestId(`toolbar-action-${id}`);
                expect(button, `${id}: no title (a Button has none)`).not.toHaveAttribute('title');
                expect(button, `${id}: name`).toHaveAttribute('aria-label', label);
                expect(button, `${id}: no reason`).not.toHaveAttribute('data-disabled-reason');
            }
        });

        // 66 F7: was «the title is the hint» on a natively disabled button; the hint now goes through the shared Tooltip.
        it('a disabled action with a hint: aria-disabled, the name stays the label, no title, the reason is published', () => {
            render(DataTableToolbar, {selectedCount: 3, bulkActions: [linkAction({disabled: true, hint: HINT, reason: REASON})], variant: 'floating'});

            const button = screen.getByTestId('toolbar-action-link-charges');
            expect(button).toHaveAttribute('aria-disabled', 'true');
            expect(button).not.toHaveAttribute('disabled');
            expect(button).not.toHaveAttribute('title');
            expect(button).toHaveAttribute('aria-label', LABEL);
            expect(button).toHaveAttribute('data-disabled-reason', REASON);
        });

        it('a hint given as a function is read like a string', async () => {
            render(DataTableToolbar, {selectedCount: 3, bulkActions: [linkAction({disabled: true, hint: () => HINT, reason: REASON})], variant: 'floating'});

            await fireEvent.click(screen.getByTestId('toolbar-action-link-charges'));
            expect(tipParts(await screen.findByTestId('tooltip-content')).text).toBe(HINT);
        });

        it('an enabled action with a hint: the hint is not shown, the name is the label, no title, no data-disabled-reason', () => {
            render(DataTableToolbar, {selectedCount: 3, bulkActions: [linkAction({disabled: false, hint: HINT, reason: REASON})], variant: 'floating'});

            const button = screen.getByTestId('toolbar-action-link-charges');
            expect(button).toBeEnabled();
            expect(button).not.toHaveAttribute('title');
            expect(button).toHaveAttribute('aria-label', LABEL);
            expect(button).not.toHaveAttribute('data-disabled-reason');
        });
    });

    describe('variant inline', () => {
        it('backward compatibility: an action without hint or reason has its label as tooltip, no title, no data-disabled-reason', async () => {
            render(DataTableToolbar, {selectedCount: 3, bulkActions: [linkAction({disabled: true})]});

            const button = screen.getByTestId('toolbar-action-link-charges');
            expect(button).not.toHaveAttribute('title');
            expect(button).not.toHaveAttribute('data-disabled-reason');
            expect(await inlineTip('link-charges')).toEqual({name: LABEL, text: ''});
        });

        it('backward compatibility: an enabled action without hint has its label as tooltip', async () => {
            const {list} = actions();
            render(DataTableToolbar, {selectedCount: 3, bulkActions: list});

            expect(screen.getByTestId('toolbar-action-delete')).not.toHaveAttribute('data-disabled-reason');
            expect(await inlineTip('delete')).toEqual({name: 'Delete', text: ''});
        });

        // 66 F7: was `toBeDisabled()` (native `disabled`); a disabled action with a hint is now aria-disabled.
        it('a disabled action with a hint: the tooltip is the hint, the hint is not the name, the reason is published', async () => {
            render(DataTableToolbar, {selectedCount: 3, bulkActions: [linkAction({disabled: true, hint: () => HINT, reason: REASON})]});

            const button = screen.getByTestId('toolbar-action-link-charges');
            expect(button).toHaveAttribute('aria-disabled', 'true');
            expect(button).not.toHaveAttribute('disabled');
            expect(button).toHaveAttribute('data-disabled-reason', REASON);
            expect([null, LABEL], 'the name, if any, stays the label').toContain(button.getAttribute('aria-label'));
            expect(await inlineTip('link-charges'), 'the name in bold, then the hint').toEqual({name: LABEL, text: HINT});
        });

        it('an enabled action with a hint: the tooltip is the label, no data-disabled-reason', async () => {
            render(DataTableToolbar, {selectedCount: 3, bulkActions: [linkAction({disabled: false, hint: HINT, reason: REASON})]});

            const button = screen.getByTestId('toolbar-action-link-charges');
            expect(button).toBeEnabled();
            expect(button).not.toHaveAttribute('data-disabled-reason');
            expect(await inlineTip('link-charges'), 'the name alone: the hint of an enabled action is never shown').toEqual({name: LABEL, text: ''});
        });
    });
});

// ---------------------------------------------------------------------------
// 66 F7 — a disabled action with a reason stays reachable: aria-disabled, the shared Tooltip, no action
// ---------------------------------------------------------------------------

/**
 * A disabled action with a non-empty `hint`, in both variants:
 *  - the button is `aria-disabled="true"` and has no native `disabled` — a natively disabled button takes no focus and no
 *    click, so its reason would be out of reach on touch and from the keyboard (precedent: CorrelationHeatmap's
 *    unavailable orderings);
 *  - a click (or a tap: the click its release makes) on the button opens its bubble (`tooltip-content`) with the hint
 *    under the name, and the action's `onClick` is NOT called (85 BTN-3: the standard Button's `reason`, no wrapper);
 *  - Enter and Space on the focused button do not call `onClick` either;
 *  - `data-disabled-reason` is published as before; in the floating bar the name (`aria-label`) stays the label and there
 *    is no native `title` any more (the bubble replaces it).
 * A disabled action without a hint (or with an empty one) is an icon or an `auto` Button (85 BTN-3): `aria-disabled`, not
 * native `disabled`, so it stays reachable for its name; it never runs, and `data-disabled-reason` is still published. An
 * enabled action has neither, runs its `onClick` on a click and ignores its hint.
 *
 * jsdom never turns a keydown into a click (a browser does, for Enter and Space on a focused button), so here the click
 * stands for the keyboard activation; the key events are a guard against a keydown handler that would run the action.
 * The real keyboard path is proved in the browser by `e2e/transactions/tx-charges-link-delete.spec.ts`.
 */
describe('a disabled action with a hint stays reachable (66 F7)', () => {
    const LABEL = 'Link the charges';
    const HINT = 'The charges are on another broker';
    const REASON = 'brokerMismatch';
    const ID = 'link-charges';

    function mount(floating: boolean, extra: Record<string, unknown>) {
        const onClick = vi.fn();
        render(DataTableToolbar, {
            selectedCount: 3,
            bulkActions: [{id: ID, icon: Pencil, label: LABEL, onClick, ...extra}],
            ...(floating ? {variant: 'floating' as const} : {}),
        });
        return {onClick, button: screen.getByTestId(`toolbar-action-${ID}`)};
    }

    /** The texts under the name of the bubbles open right now (portaled to the body). */
    function openTooltipTexts(): string[] {
        return screen.queryAllByRole('tooltip').map((node) => tipParts(node).text);
    }

    for (const floating of [true, false]) {
        const variant = floating ? 'floating' : 'inline';

        describe(`variant ${variant}`, () => {
            it.each([
                {form: 'string', hint: HINT},
                {form: 'function', hint: () => HINT},
            ])('is aria-disabled, not natively disabled, focusable, and keeps its reason and name (hint as a $form)', ({hint}) => {
                const {button} = mount(floating, {disabled: true, hint, reason: REASON});

                expect(button).toHaveAttribute('aria-disabled', 'true');
                expect(button, 'a natively disabled button takes no focus and no click').not.toHaveAttribute('disabled');
                expect(button.tabIndex, 'the button is taken out of the tab order').not.toBe(-1);
                button.focus();
                expect(document.activeElement, 'the button cannot take the keyboard focus').toBe(button);
                expect(button).toHaveAttribute('data-disabled-reason', REASON);
                expect(button.getAttribute('title'), 'the hint is still a native title').not.toBe(HINT);
                if (floating) {
                    expect(button, 'the floating bar still has a native title: the Tooltip replaces it').not.toHaveAttribute('title');
                    expect(button).toHaveAttribute('aria-label', LABEL);
                } else {
                    expect([null, LABEL], 'the name, if any, stays the label').toContain(button.getAttribute('aria-label'));
                }
            });

            it.each([
                {form: 'string', hint: HINT},
                {form: 'function', hint: () => HINT},
            ])('a click on the button opens the shared Tooltip with the hint and does not run the action (hint as a $form)', async ({hint}) => {
                const {button, onClick} = mount(floating, {disabled: true, hint, reason: REASON});

                await fireEvent.click(button);
                const tooltip = await screen.findByRole('tooltip');
                expect(tooltip).toHaveAttribute('data-testid', 'tooltip-content');
                expect(tipParts(tooltip).text).toBe(HINT);
                // An icon's word is never in view: its bubble names it. The floating bar's word is (in a browser).
                if (!floating) expect(tipParts(tooltip).name).toBe(LABEL);
                expect(onClick, 'a click on a disabled action ran it').not.toHaveBeenCalled();
            });

            // A finger (85 BTN-3: `pressable` reads pointer events): a short press and its release, then the click a browser
            // derives from the tap. The tap acts at its release, so the derived click is what shows the reason; it must
            // not run the action.
            it('a tap (pointerdown, pointerup, then the derived click) opens the bubble with the hint and does not run the action', async () => {
                const {button, onClick} = mount(floating, {disabled: true, hint: HINT, reason: REASON});

                touch(button, 'pointerdown');
                touch(button, 'pointerup');
                await fireEvent.click(button);
                const tooltip = await screen.findByRole('tooltip');
                expect(tooltip).toHaveAttribute('data-testid', 'tooltip-content');
                expect(openTooltipTexts(), 'the tap did not show the reason, or showed it twice').toEqual([HINT]);
                // A second activation shows the reason again: it never toggles it closed (the shared `pressable` contract).
                await fireEvent.click(button);
                expect(openTooltipTexts(), 'a second activation closed the reason').toEqual([HINT]);
                expect(onClick, 'a tap on a disabled action ran it').not.toHaveBeenCalled();
            });

            it('Enter and Space on the focused button do not run the action', async () => {
                const {button, onClick} = mount(floating, {disabled: true, hint: HINT, reason: REASON});

                button.focus();
                expect(document.activeElement, 'the button cannot take the keyboard focus').toBe(button);
                for (const key of ['Enter', ' ']) {
                    await fireEvent.keyDown(button, {key});
                    await fireEvent.keyUp(button, {key});
                }
                expect(onClick, 'a key on a disabled action ran it').not.toHaveBeenCalled();
            });

            it.each([
                {form: 'no hint', extra: {}},
                {form: 'an empty hint', extra: {hint: ''}},
                {form: 'an empty hint function', extra: {hint: () => ''}},
            ])('a disabled action with $form is aria-disabled, not natively disabled (it stays reachable for its name), and never runs', async ({extra}) => {
                const {button, onClick} = mount(floating, {disabled: true, reason: REASON, ...extra});

                expect(button).toBeDisabled();
                expect(button).toHaveAttribute('aria-disabled', 'true');
                expect(button, 'an icon or an auto button stays reachable: no native disabled').not.toHaveAttribute('disabled');
                expect(button, 'the code is published with or without a hint').toHaveAttribute('data-disabled-reason', REASON);
                if (!floating) {
                    // An icon: a Tab focus shows its name, and nothing under it (no hint to tell).
                    expect(tipParts(await tabTo(button))).toEqual({name: LABEL, text: ''});
                }
                await fireEvent.click(button);
                expect(onClick, 'a click on a disabled action ran it').not.toHaveBeenCalled();
            });

            it.each([
                {form: 'without a hint', extra: {}},
                {form: 'with a hint', extra: {hint: HINT, reason: REASON}},
            ])('unchanged: an enabled action $form is neither disabled nor aria-disabled, runs on a click and never shows the hint', async ({extra}) => {
                const {button, onClick} = mount(floating, {disabled: false, ...extra});

                expect(button).toBeEnabled();
                expect(button).not.toHaveAttribute('aria-disabled');
                expect(button).not.toHaveAttribute('data-disabled-reason');
                await fireEvent.click(button);
                expect(onClick).toHaveBeenCalledTimes(1);
                expect(button.getAttribute('title')).not.toBe(HINT);
                expect(openTooltipTexts()).not.toContain(HINT);
            });
        });
    }
});

// ---------------------------------------------------------------------------
// 77 SEL-A — the number of each action, the bar at the top of a table and the actions row of the dock
// ---------------------------------------------------------------------------

/**
 * Plan 77, approved 19/11/2026 (Q-SEL-1, Q-SEL-8, Q-SEL-13, Q-SEL-15, Q-SEL-16).
 * - An action may carry `count`: the number of rows it acts on, drawn beside it in every variant
 *   (`toolbar-action-<id>-count`). Without it, nothing changes.
 * - `variant="top"`: the bar at the top of a table. Nothing while nothing is selected (its slot in `SelectionPanel` keeps
 *   the height, so the table does not jump at the first tick); with a selection, the count button and the actions with
 *   their words (the U8 rule) and numbers. It sits in the flow: nothing fixed, nothing reserved.
 * - `variant="dock"`: the actions row of a table's dock (the balloon at its bottom). Like the floating card's content —
 *   a `role="toolbar"`, the words, the gap before the destructive action, Esc deselects from inside — but in the flow of
 *   its dock, and it reserves nothing at the bottom of the page. Nothing without a selection.
 */
describe('the number of rows each action takes (77 SEL-A)', () => {
    for (const variant of ['floating', 'inline', 'top', 'dock'] as const) {
        it(`${variant}: an action with a count shows it; one without shows none`, () => {
            const onClick = vi.fn();
            render(DataTableToolbar, {
                selectedCount: 3,
                variant,
                bulkActions: [
                    {id: 'edit', icon: Pencil, label: 'Edit', count: 2, onClick},
                    {id: 'delete', icon: Trash2, label: 'Delete', variant: 'danger' as const, onClick},
                ],
            });
            expect(screen.getByTestId('toolbar-action-edit-count').textContent?.trim()).toBe('2');
            expect(screen.queryByTestId('toolbar-action-delete-count')).toBeNull();
        });
    }

    // 77 SEL-B (the designer, 20/11): on a phone the number is a dot on the icon's corner, drawn only; the button's name
    // carries it, so a screen reader says how many rows the action takes.
    for (const variant of ['floating', 'top', 'dock'] as const) {
        it(`${variant}: the name of an action with a count says the number`, () => {
            const onClick = vi.fn();
            render(DataTableToolbar, {
                selectedCount: 3,
                variant,
                bulkActions: [
                    {id: 'edit', icon: Pencil, label: 'Edit', count: 25, onClick},
                    {id: 'delete', icon: Trash2, label: 'Delete', variant: 'danger' as const, onClick},
                ],
            });
            expect(screen.getByTestId('toolbar-action-edit')).toHaveAttribute('aria-label', 'Edit, 25');
            expect(screen.getByTestId('toolbar-action-delete')).toHaveAttribute('aria-label', 'Delete');
        });

        it(`${variant}: with a short label and a count, the name is the shown word and the number (never the number twice)`, () => {
            render(DataTableToolbar, {
                selectedCount: 3,
                variant,
                bulkActions: [{id: 'edit', icon: Pencil, label: 'Edit 3 assets', shortLabel: 'Edit', count: 3, onClick: vi.fn()}],
            });
            expect(screen.getByTestId('toolbar-action-edit')).toHaveAttribute('aria-label', 'Edit, 3');
        });
    }
});

describe('variant top (77 SEL-A)', () => {
    it('draws nothing while nothing is selected, and comes and goes with the selection', async () => {
        const {list} = actions();
        const {container, rerender} = render(DataTableToolbar, {selectedCount: 0, bulkActions: list, variant: 'top'});
        // The bar exists only with a selection, as the floating bar always did.
        expect(container.textContent?.trim()).toBe('');
        expect(screen.queryByTestId('selection-toolbar')).toBeNull();

        await rerender({selectedCount: 1});
        expect(screen.getByTestId('selection-toolbar')).toHaveAttribute('data-variant', 'top');
        await rerender({selectedCount: 0});
        expect(screen.queryByTestId('selection-toolbar')).toBeNull();
        expect(container.textContent?.trim()).toBe('');
    });

    it('with a selection: the count button and the actions with their words, in the flow, nothing reserved', async () => {
        const {list, edit} = actions();
        const onClearSelection = vi.fn();
        render(DataTableToolbar, {selectedCount: 3, bulkActions: list, variant: 'top', onClearSelection});
        const bar = screen.getByTestId('selection-toolbar');
        expect(bar).toHaveAttribute('data-selected-count', '3');
        expect(bar).toHaveAttribute('role', 'toolbar');
        expect(screen.getByTestId('toolbar-action-edit-label').textContent?.trim()).toBe('Edit');
        expect(screen.getByTestId('toolbar-action-edit')).toHaveAttribute('data-primary', 'true');
        expect(screen.getByTestId('toolbar-action-delete')).toHaveAttribute('data-danger', 'true');
        expect(document.documentElement.style.getPropertyValue('--lf-selbar-space')).toBe('');

        await fireEvent.click(screen.getByTestId('toolbar-action-edit'));
        expect(edit).toHaveBeenCalledTimes(1);
        await fireEvent.click(screen.getByTestId('selection-toolbar-clear'));
        expect(onClearSelection).toHaveBeenCalledTimes(1);
    });
});

describe('variant top: Esc (77 SEL-A)', () => {
    it('Esc deselects from inside the top bar and stops there (a dialog around it stays open)', async () => {
        const {list} = actions();
        const onClearSelection = vi.fn();
        const outer = vi.fn();
        document.addEventListener('keydown', outer);
        render(DataTableToolbar, {selectedCount: 2, bulkActions: list, variant: 'top', onClearSelection});
        await fireEvent.keyDown(screen.getByTestId('toolbar-action-edit'), {key: 'Escape'});
        document.removeEventListener('keydown', outer);
        expect(onClearSelection).toHaveBeenCalledTimes(1);
        expect(outer).not.toHaveBeenCalled();
    });
});

describe('variant dock (77 SEL-A)', () => {
    it('exists only with a selection, is a toolbar with the words, and reserves nothing at the bottom of the page', async () => {
        const {list} = actions();
        const view = render(DataTableToolbar, {selectedCount: 0, bulkActions: list, variant: 'dock'});
        expect(screen.queryByTestId('selection-toolbar')).toBeNull();

        await view.rerender({selectedCount: 2, bulkActions: list, variant: 'dock'});
        const bar = screen.getByTestId('selection-toolbar');
        expect(bar).toHaveAttribute('data-variant', 'dock');
        expect(bar).toHaveAttribute('role', 'toolbar');
        expect(screen.getByTestId('toolbar-action-edit-label').textContent?.trim()).toBe('Edit');
        expect(document.documentElement.style.getPropertyValue('--lf-selbar-space')).toBe('');
    });

    it('Esc deselects from inside the dock row', async () => {
        const {list} = actions();
        const onClearSelection = vi.fn();
        render(DataTableToolbar, {selectedCount: 2, bulkActions: list, variant: 'dock', onClearSelection});
        await fireEvent.keyDown(screen.getByTestId('toolbar-action-edit'), {key: 'Escape'});
        expect(onClearSelection).toHaveBeenCalledTimes(1);
    });
});

// ---------------------------------------------------------------------------
// 85 BTN-0d — an action with a menu («Copy ▾»)
// ---------------------------------------------------------------------------

/**
 * An action with `menu` opens a small menu anchored to it instead of running: `aria-haspopup="menu"`, `aria-expanded`,
 * no native title (its name is in its Tooltip), `aria-busy` while `busy` — and busy it opens nothing. An item runs on its
 * own and closes the menu; Escape closes the menu and stops there, so the bar's own Escape (clear the selection) does not
 * run. jsdom measures every box as zero and an anchored menu closes on a zero box: the button gets a real one.
 */
describe('an action with a menu (85 BTN-0d)', () => {
    function menuAction(extra: Record<string, unknown> = {}) {
        const rows = vi.fn();
        const header = vi.fn();
        const onClick = vi.fn();
        const action = {
            id: 'copy',
            icon: Pencil,
            label: 'Copy',
            testid: 'probe-copy',
            disabled: false,
            onClick,
            menu: [
                {id: 'rows', label: 'Rows', testid: 'probe-copy-rows', onClick: rows},
                {id: 'rows-header', label: 'Rows and heads', testid: 'probe-copy-header', onClick: header},
            ],
            ...extra,
        };
        return {action, rows, header, onClick};
    }

    function button(): HTMLElement {
        const el = screen.getByTestId('probe-copy');
        el.getBoundingClientRect = () => ({x: 10, y: 10, left: 10, top: 10, right: 90, bottom: 40, width: 80, height: 30, toJSON: () => ({})});
        return el;
    }

    for (const variant of ['top', 'dock', 'floating', 'inline'] as const) {
        it(`${variant}: opens its menu, an item runs once and closes it; the action’s own click never runs`, async () => {
            const {action, rows, header, onClick} = menuAction();
            render(DataTableToolbar, {selectedCount: 2, bulkActions: [action], variant});
            const copy = button();
            expect(copy).toHaveAttribute('aria-haspopup', 'menu');
            expect(copy).toHaveAttribute('aria-expanded', 'false');
            await fireEvent.click(copy);
            expect(copy).toHaveAttribute('aria-expanded', 'true');
            const items = [...screen.getByTestId('context-menu').querySelectorAll('[role="menuitem"]')].map((el) => el.getAttribute('data-testid'));
            expect(items).toEqual(['probe-copy-rows', 'probe-copy-header']);
            await fireEvent.click(screen.getByTestId('probe-copy-header'));
            expect(header).toHaveBeenCalledTimes(1);
            expect(rows).not.toHaveBeenCalled();
            expect(onClick).not.toHaveBeenCalled();
            expect(screen.queryByTestId('context-menu')).toBeNull();
            expect(copy).toHaveAttribute('aria-expanded', 'false');
        });
    }

    it('a second press closes the menu; it has no native title and no number', async () => {
        const {action} = menuAction();
        render(DataTableToolbar, {selectedCount: 2, bulkActions: [action], variant: 'top'});
        const copy = button();
        expect(copy.hasAttribute('title')).toBe(false);
        expect(screen.queryByTestId('probe-copy-count')).toBeNull();
        await fireEvent.click(copy);
        expect(screen.getByTestId('context-menu')).toBeInTheDocument();
        await fireEvent.click(copy);
        expect(screen.queryByTestId('context-menu')).toBeNull();
    });

    it('Escape closes the menu and does not clear the selection; with the menu closed, Escape in the bar does', async () => {
        const {action} = menuAction();
        const onClearSelection = vi.fn();
        render(DataTableToolbar, {selectedCount: 2, bulkActions: [action], variant: 'top', onClearSelection});
        await fireEvent.click(button());
        await fireEvent.keyDown(screen.getByTestId('context-menu'), {key: 'Escape'});
        expect(screen.queryByTestId('context-menu')).toBeNull();
        expect(onClearSelection).not.toHaveBeenCalled();
        await fireEvent.keyDown(screen.getByTestId('probe-copy'), {key: 'Escape'});
        expect(onClearSelection).toHaveBeenCalledTimes(1);
    });

    it('busy: aria-busy, and a press opens nothing', async () => {
        const {action, onClick} = menuAction({busy: true});
        render(DataTableToolbar, {selectedCount: 2, bulkActions: [action], variant: 'top'});
        const copy = button();
        expect(copy).toHaveAttribute('aria-busy', 'true');
        await fireEvent.click(copy);
        expect(screen.queryByTestId('context-menu')).toBeNull();
        expect(onClick).not.toHaveBeenCalled();
    });
});
