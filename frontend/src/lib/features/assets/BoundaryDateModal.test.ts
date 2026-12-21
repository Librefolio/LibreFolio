// @vitest-environment jsdom
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import BoundaryDateModal from './BoundaryDateModal.svelte';

// ModalBase manages focus only in a browser.
vi.mock('$app/environment', () => ({browser: true, dev: true, building: false, version: 'test'}));

// In a browser the language store reads `localStorage` as it loads, and this jsdom build has none.
vi.hoisted(() => {
    Object.defineProperty(globalThis, 'localStorage', {configurable: true, value: {getItem: () => null, setItem: () => undefined, removeItem: () => undefined}});
});

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
    // jsdom lays nothing out: the focus trap counts an element only if it has a box.
    vi.spyOn(Element.prototype, 'getClientRects').mockImplementation(() => [{width: 1, height: 1}] as unknown as DOMRectList);
});

afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
});

/** The single-date window, open. */
function mountModal() {
    const oncancel = vi.fn();
    const onconfirm = vi.fn();
    render(BoundaryDateModal, {open: true, mode: 'delete', minDate: '2024-02-01', maxDate: '2024-02-29', defaultDate: '2024-02-10', oncancel, onconfirm});
    return {dialog: screen.getByRole('dialog'), oncancel, onconfirm};
}

describe('BoundaryDateModal — keyboard', () => {
    it('keeps Tab inside: from the last control to the first, and back with Shift', async () => {
        const {dialog} = mountModal();
        // The window takes the focus as it opens, on its first control.
        await waitFor(() => expect(dialog.contains(document.activeElement) && document.activeElement !== dialog).toBe(true));
        const first = document.activeElement as HTMLElement;
        const confirm = screen.getByTestId('boundary-modal-confirm');

        confirm.focus();
        await fireEvent.keyDown(confirm, {key: 'Tab'});
        expect(first).toHaveFocus();

        await fireEvent.keyDown(first, {key: 'Tab', shiftKey: true});
        expect(confirm).toHaveFocus();
    });

    it('closes once on Escape, without the key reaching what is underneath', async () => {
        const {oncancel} = mountModal();
        const underneath = vi.fn();
        document.body.addEventListener('keydown', underneath);
        try {
            await fireEvent.keyDown(screen.getByTestId('boundary-modal-confirm'), {key: 'Escape'});
        } finally {
            document.body.removeEventListener('keydown', underneath);
        }

        expect(oncancel).toHaveBeenCalledTimes(1);
        expect(underneath).not.toHaveBeenCalled();
        await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull());
    });

    it.each([
        ['in the date field', (dialog: HTMLElement) => dialog.querySelector('input')!],
        ['on the window itself, after a click on a blank spot', (dialog: HTMLElement) => dialog],
    ])('confirms on Enter %s', async (_name, target) => {
        const {dialog, onconfirm} = mountModal();

        await fireEvent.keyDown(target(dialog), {key: 'Enter'});

        expect(onconfirm).toHaveBeenCalledExactlyOnceWith('2024-02-10');
    });

    it('leaves Enter on a button to that button: Enter on Cancel does not confirm', async () => {
        const {onconfirm} = mountModal();

        await fireEvent.keyDown(screen.getByTestId('boundary-modal-cancel'), {key: 'Enter'});

        expect(onconfirm).not.toHaveBeenCalled();
    });

    it('gives the focus back to what opened it', async () => {
        const opener = document.createElement('button');
        document.body.appendChild(opener);
        opener.focus();
        try {
            const {dialog} = mountModal();
            await waitFor(() => expect(dialog.contains(document.activeElement)).toBe(true));

            await fireEvent.click(screen.getByTestId('boundary-modal-cancel'));

            await waitFor(() => expect(opener).toHaveFocus());
        } finally {
            opener.remove();
        }
    });
});
