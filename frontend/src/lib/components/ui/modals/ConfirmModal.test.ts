// @vitest-environment jsdom
/**
 * ConfirmModal — the label of a long list with no `itemsLabel` (O-6a).
 *
 * The toggle over a list of several items used to read "3 items" in every language. It now takes the count with the
 * catalogue's word for "items", so a non-English interface never shows an English one. The test reads the label
 * back from the catalogue, never from a literal.
 */
import {get} from 'svelte/store';
import {_, locale, waitLocale} from 'svelte-i18n';
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {createRawSnippet, tick} from 'svelte';
import {Unlink} from 'lucide-svelte';
import {cleanup, fireEvent, render, screen, setupI18n} from '$test/component';
import ConfirmModal from './ConfirmModal.svelte';

vi.mock('$app/environment', () => ({browser: true, dev: true, building: false, version: 'test'}));

/** DLG-2: jsdom measures nothing, so the footer's layout is forced here; `null` leaves the real action (no report: row). */
const fit = vi.hoisted(() => ({forced: null as 'row' | 'column' | null}));
vi.mock('$lib/actions/buttonsFit', async (importOriginal) => {
    const real = await importOriginal<typeof import('$lib/actions/buttonsFit')>();
    return {
        ...real,
        buttonsFit: (node: HTMLElement, params: {onchange: (layout: 'row' | 'column') => void}) => {
            if (!fit.forced) return real.buttonsFit(node, params);
            params.onchange(fit.forced);
            return {update: () => undefined, destroy: () => undefined};
        },
    };
});

beforeAll(async () => {
    await setupI18n();
});

describe('ConfirmModal — default list label', () => {
    it('writes the count with the catalogue word in the interface language, not a hard-coded English "items"', async () => {
        locale.set('it');
        await waitLocale('it');
        render(ConfirmModal, {open: true, title: 't', message: 'm', items: ['a', 'b', 'c'], onConfirm: vi.fn(), onCancel: vi.fn()});

        const word = get(_)('table.items', {values: {count: 3}});
        expect(word).not.toBe('items');
        expect(screen.getByText(`3 ${word}`)).toBeInTheDocument();
        locale.set('en');
        await waitLocale('en');
    });
});

/**
 * The standard buttons (85 BTN-2a). The confirm button publishes its tone in `data-tone` — the one handle a test reads,
 * never a class; the ✕ is `CloseButton`, named «Close» in the interface's language; the toggle of a long list says
 * whether it is open (`aria-expanded`).
 */
describe('ConfirmModal — the standard buttons (85 BTN-2a)', () => {
    const base = () => ({open: true, title: 't', message: 'm', onConfirm: vi.fn(), onCancel: vi.fn()});

    it.each([
        [{danger: true}, 'danger'],
        [{warning: true}, 'warning'],
        [{}, 'primary'],
        [{danger: true, warning: true}, 'danger'],
    ] as const)('the confirm button of %o publishes data-tone="%s"', (mode, tone) => {
        render(ConfirmModal, {...base(), ...mode});
        expect(screen.getByTestId('confirm-modal-confirm')).toHaveAttribute('data-tone', tone);
        cleanup();
    });

    it('the ✕ is named «Close» in the interface’s language, and closes', async () => {
        locale.set('it');
        await waitLocale('it');
        try {
            const props = base();
            render(ConfirmModal, props);
            const close = get(_)('common.close');
            expect(close, 'premise: the catalogue word is not the English one').not.toBe('Close');
            const x = screen.getAllByRole('button').find((button) => button.getAttribute('aria-label') === close);
            expect(x, `a button named «${close}»`).toBeDefined();
            await fireEvent.click(x!);
            expect(props.onCancel).toHaveBeenCalledTimes(1);
            expect(props.onConfirm).not.toHaveBeenCalled();
        } finally {
            locale.set('en');
            await waitLocale('en');
        }
    });

    it('the toggle of a long list says whether it is open', async () => {
        render(ConfirmModal, {...base(), items: ['a', 'b', 'c']});
        const toggles = [...document.querySelectorAll<HTMLButtonElement>('button[aria-expanded]')];
        expect(toggles, 'one disclosure in the dialog').toHaveLength(1);
        const [toggle] = toggles;
        expect(toggle).toHaveAttribute('aria-expanded', 'false');
        expect(screen.queryByText('b')).toBeNull();
        await fireEvent.click(toggle);
        expect(toggle).toHaveAttribute('aria-expanded', 'true');
        expect(screen.getByText('b')).toBeInTheDocument();
    });
});

/**
 * A third, optional button (66 TL-15): `extraAction: {label, onclick, testId}`, drawn as the buttons that delete
 * (`danger-solid`). The form's role-break window offers «Delete…» with it beside «Cancel» and «Unlink». The look is read
 * from `data-tone="danger"` on that button, as the confirm button publishes its own — never a class. Without it, nothing
 * of today's two buttons changes. RED until ConfirmModal takes `extraAction`.
 */
describe('ConfirmModal — the optional third button (66 TL-15)', () => {
    type ExtraAction = {label: string; onclick: () => void; testId: string};
    const base = () => ({open: true, title: 't', message: 'm', onConfirm: vi.fn(), onCancel: vi.fn()});

    /** The buttons of the footer (the one that holds «Cancel»), in their order. */
    function footerButtons(): HTMLElement[] {
        const cancel = screen.getByTestId('confirm-modal-cancel');
        return [...(cancel.parentElement?.querySelectorAll<HTMLElement>('button') ?? [])];
    }

    it('with extraAction: three buttons in the footer, the third its own, with the deleting tone; a click calls it alone', async () => {
        const props = base();
        const extra: ExtraAction = {label: 'Extra label of the test', onclick: vi.fn(), testId: 'tl15-extra'};
        render(ConfirmModal, {...props, extraAction: extra} as never);

        const button = screen.queryByTestId('tl15-extra');
        expect(button, '66 TL-15: ConfirmModal draws no extraAction button').not.toBeNull();
        expect(
            footerButtons().map((b) => b.getAttribute('data-testid')),
            'the three buttons of the footer',
        ).toEqual(expect.arrayContaining(['confirm-modal-cancel', 'confirm-modal-confirm', 'tl15-extra']));
        expect(footerButtons()).toHaveLength(3);
        expect(button, 'named by its label').toHaveAccessibleName('Extra label of the test');
        expect(button, 'the look of the buttons that delete').toHaveAttribute('data-tone', 'danger');

        await fireEvent.click(button!);
        expect(extra.onclick).toHaveBeenCalledTimes(1);
        expect(props.onConfirm).not.toHaveBeenCalled();
        expect(props.onCancel).not.toHaveBeenCalled();
    });

    it('with extraAction and warning: the confirm button keeps its own tone, the third stays danger', () => {
        render(ConfirmModal, {...base(), warning: true, extraAction: {label: 'x', onclick: vi.fn(), testId: 'tl15-extra'}} as never);
        expect(screen.getByTestId('confirm-modal-confirm')).toHaveAttribute('data-tone', 'warning');
        expect(screen.queryByTestId('tl15-extra'), '66 TL-15: no extraAction button').toHaveAttribute('data-tone', 'danger');
    });

    it('guard: without extraAction, the footer holds today’s two buttons, nothing else', () => {
        render(ConfirmModal, base());
        expect(footerButtons().map((b) => b.getAttribute('data-testid'))).toEqual(['confirm-modal-cancel', 'confirm-modal-confirm']);
    });

    // 66 FIX-1: `tone: 'primary'` when the third button is the way forward («Apply and go» beside «Discard»).
    it('extraAction with tone primary: the third button publishes the primary tone, and a click still calls it alone', async () => {
        const props = base();
        const extra = {label: 'Extra label of the test', onclick: vi.fn(), testId: 'fix1-extra', tone: 'primary'};
        render(ConfirmModal, {...props, extraAction: extra} as never);

        const button = screen.queryByTestId('fix1-extra');
        expect(button, 'premise: the third button is drawn').not.toBeNull();
        expect(footerButtons()).toHaveLength(3);
        expect(button, '66 FIX-1: tone primary is not published').toHaveAttribute('data-tone', 'primary');

        await fireEvent.click(button!);
        expect(extra.onclick).toHaveBeenCalledTimes(1);
        expect(props.onConfirm).not.toHaveBeenCalled();
        expect(props.onCancel).not.toHaveBeenCalled();
    });

    it('extraAction with tone danger, or with no tone: the deleting tone', () => {
        render(ConfirmModal, {...base(), extraAction: {label: 'x', onclick: vi.fn(), testId: 'fix1-danger', tone: 'danger'}} as never);
        expect(screen.getByTestId('fix1-danger')).toHaveAttribute('data-tone', 'danger');
        cleanup();

        render(ConfirmModal, {...base(), extraAction: {label: 'x', onclick: vi.fn(), testId: 'fix1-default'}} as never);
        expect(screen.getByTestId('fix1-default'), 'no tone is the deleting one, as before').toHaveAttribute('data-tone', 'danger');
    });
});

describe('ConfirmModal — a block before the message, an icon on the confirm, the buttons in a column (66 DLG-2)', () => {
    const base = () => ({open: true, title: 't', message: 'm', onConfirm: vi.fn(), onCancel: vi.fn()});
    const footer = () => screen.getByTestId('confirm-modal-footer');
    const order = () => [...footer().querySelectorAll<HTMLElement>('button')].map((b) => b.getAttribute('data-testid'));
    const lead = createRawSnippet(() => ({render: () => '<div data-testid="dlg2-lead">lead</div>'}));

    afterEach(() => {
        fit.forced = null;
        cleanup();
    });

    it('lead: drawn before the message', () => {
        render(ConfirmModal, {...base(), lead} as never);
        const block = screen.getByTestId('dlg2-lead');
        const message = screen.getByTestId('confirm-modal-message');
        expect(block.compareDocumentPosition(message) & Node.DOCUMENT_POSITION_FOLLOWING, 'the block comes first').toBeTruthy();
    });

    it('an empty message leaves no empty paragraph', () => {
        render(ConfirmModal, {...base(), message: '', lead} as never);
        expect(screen.queryByTestId('confirm-modal-message')).toBeNull();
        expect(screen.getByTestId('dlg2-lead')).toBeInTheDocument();
    });

    it('confirmIcon: the icon on the confirm button; without it, none', () => {
        render(ConfirmModal, {...base(), confirmIcon: Unlink} as never);
        expect(screen.getByTestId('confirm-modal-confirm').querySelector('svg.lucide-unlink'), 'the Unlink icon').not.toBeNull();
        cleanup();
        render(ConfirmModal, base());
        expect(screen.getByTestId('confirm-modal-confirm').querySelector('svg'), 'no icon by default').toBeNull();
    });

    it('three buttons that fit: data-layout row, the order of today (the third, then Cancel, then the confirm)', () => {
        render(ConfirmModal, {...base(), warning: true, extraAction: {label: 'x', onclick: vi.fn(), testId: 'dlg2-extra'}} as never);
        expect(footer()).toHaveAttribute('data-layout', 'row');
        expect(order()).toEqual(['dlg2-extra', 'confirm-modal-cancel', 'confirm-modal-confirm']);
    });

    it('three buttons that do not fit: data-layout column, Cancel first, then the confirm (warning), then Delete… (danger) — in the DOM', async () => {
        fit.forced = 'column';
        render(ConfirmModal, {...base(), warning: true, extraAction: {label: 'x', onclick: vi.fn(), testId: 'dlg2-extra'}} as never);
        await tick();
        expect(footer()).toHaveAttribute('data-layout', 'column');
        expect(order()).toEqual(['confirm-modal-cancel', 'confirm-modal-confirm', 'dlg2-extra']);
    });

    it('in a column, «Apply and go» (primary) comes before «Discard» (warning)', async () => {
        fit.forced = 'column';
        render(ConfirmModal, {...base(), warning: true, extraAction: {label: 'x', onclick: vi.fn(), testId: 'dlg2-go', tone: 'primary'}} as never);
        await tick();
        expect(order()).toEqual(['confirm-modal-cancel', 'dlg2-go', 'confirm-modal-confirm']);
    });

    // The focus kept across the reorder is proved in the E2E (tx-bulk-role-break, case c): jsdom keeps the focus on a moved
    // node, a browser does not, so a case here would pass without the fix.

    it('guard: two buttons and no extraAction — no layout, no action, the footer of today', () => {
        render(ConfirmModal, base());
        expect(footer()).not.toHaveAttribute('data-layout');
        expect(order()).toEqual(['confirm-modal-cancel', 'confirm-modal-confirm']);
    });
});
