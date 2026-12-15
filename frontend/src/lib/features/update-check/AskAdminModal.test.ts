// @vitest-environment jsdom
/**
 * AskAdminModal — the administrators to ask for an update (85 BTN-8a: its buttons are standard Buttons).
 *
 * - The copy button of an administrator with an e-mail is an icon Button named `common.copyEmail` (the shared EmailContact, test ids `ask-admin-mailto` / `ask-admin-copy`) (no native title).
 *   A click copies the address; then, for 1.5 s, it shows the success state — its icon and its `success` tone, the
 *   recipe `buttonClasses` draws — and goes back to the copy state after.
 * - An administrator without an e-mail has no copy button.
 * - Close is a primary Button named `common.close` and calls `onClose`.
 * The clipboard is mocked: the subject is what is handed to it. Words are read by key.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {get} from 'svelte/store';
import {fireEvent, render, screen, setupI18n, within} from '$test/component';
import {_} from '$lib/i18n';
import {buttonClasses} from '$lib/components/ui/button/buttonClasses';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import AskAdminModal from './AskAdminModal.svelte';

const clipboard = vi.hoisted(() => ({writeTextToClipboard: vi.fn<(text: string) => Promise<void>>()}));
vi.mock('$lib/utils/clipboard', async (importOriginal) => ({...(await importOriginal<object>()), writeTextToClipboard: clipboard.writeTextToClipboard}));

const ADMINS = [
    {username: 'zq_root', email: 'root@example.test'},
    {username: 'zq_quiet', email: null},
];

/** A word read by key — and proved to be a real word: while a key is missing, a label and `get(_)(key)` both resolve to the raw key and look equal. */
function resolved(key: string): string {
    const text = get(_)(key);
    expect(text, `the catalogue must hold ${key}`).not.toBe(key);
    return text;
}

/** The class the recipe gives the copy button, in the copy state and in the success state. */
const COPY = buttonClasses({variant: 'ghost', size: 'xs', shape: 'icon', dense: true});
const COPIED = buttonClasses({variant: 'ghost', size: 'xs', shape: 'icon', dense: true, tone: 'success'});

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    clipboard.writeTextToClipboard.mockReset();
    clipboard.writeTextToClipboard.mockResolvedValue(undefined);
    vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
});

afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
});

function mount() {
    const onClose = vi.fn();
    render(AskAdminModal, {open: true, admins: ADMINS, onClose});
    return {onClose};
}

const rowOf = (username: string) => screen.getAllByTestId('ask-admin-row').find((row) => row.textContent?.includes(username))!;

describe('AskAdminModal — the copy button (85 BTN-8a)', () => {
    it('is an icon Button named common.copyEmail, with no native title; an administrator without an e-mail has none', () => {
        mount();
        const copy = within(rowOf('zq_root')).getByTestId('ask-admin-copy');
        expect(copy.tagName).toBe('BUTTON');
        expect(copy).toHaveAccessibleName(resolved('common.copyEmail'));
        expect(copy).not.toHaveAttribute('title');
        expect(copy.className).toBe(COPY);
        expect(within(rowOf('zq_root')).getByTestId('ask-admin-mailto')).toHaveAttribute('href', 'mailto:root@example.test');
        expect(within(rowOf('zq_quiet')).queryByTestId('ask-admin-copy')).toBeNull();
        expect(within(rowOf('zq_quiet')).queryByTestId('ask-admin-mailto')).toBeNull();
    });

    it('a click copies the address and shows the success state for 1.5 s, then the copy state again', async () => {
        mount();
        const copy = within(rowOf('zq_root')).getByTestId('ask-admin-copy');
        const iconBefore = copy.querySelector('svg')?.outerHTML;
        const success = vi.spyOn(toasts, 'success');
        vi.useFakeTimers();
        await fireEvent.click(copy);
        await vi.advanceTimersByTimeAsync(0);
        expect(clipboard.writeTextToClipboard).toHaveBeenCalledExactlyOnceWith('root@example.test');
        expect(success).toHaveBeenCalledExactlyOnceWith(resolved('common.emailCopied'));
        expect(copy.className, 'the success tone').toBe(COPIED);
        expect(copy.querySelector('svg')?.outerHTML, 'another icon').not.toBe(iconBefore);
        expect(copy, 'the name stays').toHaveAccessibleName(resolved('common.copyEmail'));
        await vi.advanceTimersByTimeAsync(1_500);
        expect(copy.className).toBe(COPY);
        expect(copy.querySelector('svg')?.outerHTML).toBe(iconBefore);
    });

    it('a refused copy shows no success state', async () => {
        clipboard.writeTextToClipboard.mockRejectedValue(new Error('denied'));
        mount();
        const copy = within(rowOf('zq_root')).getByTestId('ask-admin-copy');
        const success = vi.spyOn(toasts, 'success');
        const failure = vi.spyOn(toasts, 'error');
        await fireEvent.click(copy);
        await Promise.resolve();
        expect(copy.className).toBe(COPY);
        await vi.waitFor(() => expect(failure).toHaveBeenCalledExactlyOnceWith(resolved('common.error')));
        expect(success).not.toHaveBeenCalled();
    });
});

describe('AskAdminModal — close (85 BTN-8a)', () => {
    it('is a primary Button named common.close that calls onClose', async () => {
        const {onClose} = mount();
        const close = screen.getByTestId('ask-admin-close');
        expect(close).toHaveAccessibleName(get(_)('common.close'));
        await fireEvent.click(close);
        expect(onClose).toHaveBeenCalledTimes(1);
    });
});
