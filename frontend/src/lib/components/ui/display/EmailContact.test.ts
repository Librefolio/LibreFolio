// @vitest-environment jsdom
/**
 * EmailContact — one e-mail address as a `mailto:` link plus a button that copies it (lot PV-A1).
 *
 * Shared by the "ask your administrator" dialog and the broker sharing panel, so a person who cannot change a list
 * can still see whom to write to.
 *
 * - The link is `mailto:` the WHOLE address; the address is cut only visually (CSS), never in the text, the href or
 *   the clipboard.
 * - The copy button is an icon Button named `common.copyEmail`, with no native title. A click copies the whole
 *   address, toasts `common.emailCopied`, and for 1.5 s shows the success state (the icon changes and the `success`
 *   tone, the recipe `buttonClasses` draws); then it goes back. A refused copy toasts `common.error` and shows no
 *   success.
 * - An empty, null or undefined address renders nothing at all.
 *
 * The clipboard and the toast store are mocked: the subject is what is handed to them. Words are read by key.
 * Vacuous-pass trap: while a key does not exist, a label and `get(_)(key)` both resolve to the raw key and look equal,
 * so every key read below is also asserted NOT to be its own key (`resolved`).
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {get} from 'svelte/store';
import {fireEvent, render, screen, setupI18n, within} from '$test/component';
import {_} from '$lib/i18n';
import {buttonClasses} from '$lib/components/ui/button/buttonClasses';
import {toasts} from '$lib/stores/app/toastStore.svelte';
import EmailContact from './EmailContact.svelte';

const clipboard = vi.hoisted(() => ({writeTextToClipboard: vi.fn<(text: string) => Promise<void>>()}));
vi.mock('$lib/utils/clipboard', async (importOriginal) => ({...(await importOriginal<object>()), writeTextToClipboard: clipboard.writeTextToClipboard}));
vi.mock('$lib/stores/app/toastStore.svelte', () => ({
    toasts: {success: vi.fn(), error: vi.fn(), warning: vi.fn(), info: vi.fn()},
}));

const EMAIL = 'zq.contact+tag@sub.example.test';
const LONG = 'zq.a.very.long.local.part.that.the.row.will.have.to.cut@a-long-subdomain.example.test';
const PREFIX = 'zq-contact';

/** The class the recipe gives the copy button, in the copy state and in the success state. */
const COPY = buttonClasses({variant: 'ghost', size: 'xs', shape: 'icon', dense: true});
const COPIED = buttonClasses({variant: 'ghost', size: 'xs', shape: 'icon', dense: true, tone: 'success'});

/** A word read by key — and proved to be a real word, not the key standing in for a missing one. */
function resolved(key: string): string {
    const text = get(_)(key);
    expect(text, `the catalogue must hold ${key}`).not.toBe(key);
    expect(text.trim()).not.toBe('');
    return text;
}

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    clipboard.writeTextToClipboard.mockReset();
    clipboard.writeTextToClipboard.mockResolvedValue(undefined);
    vi.mocked(toasts.success).mockClear();
    vi.mocked(toasts.error).mockClear();
});

afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
});

const link = (prefix = PREFIX) => screen.getByTestId(`${prefix}-mailto`);
const copyButton = (prefix = PREFIX) => screen.getByTestId(`${prefix}-copy`);

describe('EmailContact — the link', () => {
    it('is an anchor to mailto: the whole address, showing the whole address', () => {
        render(EmailContact, {email: EMAIL, testIdPrefix: PREFIX});
        expect(link().tagName).toBe('A');
        expect(link()).toHaveAttribute('href', `mailto:${EMAIL}`);
        expect(link()).toHaveTextContent(EMAIL);
    });

    it('never cuts a long address in the text or the href: the cut is visual only', () => {
        render(EmailContact, {email: LONG, testIdPrefix: PREFIX});
        expect(link()).toHaveAttribute('href', `mailto:${LONG}`);
        expect(link().textContent).toContain(LONG);
    });

    it('takes its test ids from testIdPrefix', () => {
        render(EmailContact, {email: EMAIL, testIdPrefix: 'zq-one'});
        render(EmailContact, {email: 'zq.two@example.test', testIdPrefix: 'zq-two'});
        expect(link('zq-one')).toHaveAttribute('href', `mailto:${EMAIL}`);
        expect(link('zq-two')).toHaveAttribute('href', 'mailto:zq.two@example.test');
        expect(copyButton('zq-one').tagName).toBe('BUTTON');
        expect(copyButton('zq-two').tagName).toBe('BUTTON');
    });
});

describe('EmailContact — the copy button', () => {
    it('is an icon Button named common.copyEmail, with no native title', () => {
        render(EmailContact, {email: EMAIL, testIdPrefix: PREFIX});
        const copy = copyButton();
        expect(copy.tagName).toBe('BUTTON');
        expect(copy).toHaveAccessibleName(resolved('common.copyEmail'));
        expect(copy).not.toHaveAttribute('title');
        expect(copy.className).toBe(COPY);
        expect(copy.querySelector('svg'), 'an icon').not.toBeNull();
    });

    it('is a sibling of the link, never inside it (a button inside a link is invalid)', () => {
        render(EmailContact, {email: EMAIL, testIdPrefix: PREFIX});
        expect(within(link()).queryByTestId(`${PREFIX}-copy`)).toBeNull();
        expect(link().contains(copyButton())).toBe(false);
    });

    it('a click copies the whole address, toasts common.emailCopied, shows the success state for 1.5 s, then the copy state again', async () => {
        render(EmailContact, {email: LONG, testIdPrefix: PREFIX});
        const copy = copyButton();
        const iconBefore = copy.querySelector('svg')?.outerHTML;
        vi.useFakeTimers();
        await fireEvent.click(copy);
        await vi.advanceTimersByTimeAsync(0);
        expect(clipboard.writeTextToClipboard).toHaveBeenCalledExactlyOnceWith(LONG);
        expect(toasts.success).toHaveBeenCalledExactlyOnceWith(resolved('common.emailCopied'));
        expect(toasts.error).not.toHaveBeenCalled();
        expect(copy.className, 'the success tone').toBe(COPIED);
        expect(copy.querySelector('svg')?.outerHTML, 'another icon').not.toBe(iconBefore);
        expect(copy, 'the name stays').toHaveAccessibleName(resolved('common.copyEmail'));
        await vi.advanceTimersByTimeAsync(1_499);
        expect(copy.className, 'still the success state just before 1.5 s').toBe(COPIED);
        await vi.advanceTimersByTimeAsync(1);
        expect(copy.className).toBe(COPY);
        expect(copy.querySelector('svg')?.outerHTML).toBe(iconBefore);
    });

    it('a refused copy toasts common.error, no success toast, no success state', async () => {
        clipboard.writeTextToClipboard.mockRejectedValue(new Error('denied'));
        render(EmailContact, {email: EMAIL, testIdPrefix: PREFIX});
        const copy = copyButton();
        vi.useFakeTimers();
        await fireEvent.click(copy);
        await vi.advanceTimersByTimeAsync(0);
        expect(clipboard.writeTextToClipboard).toHaveBeenCalledExactlyOnceWith(EMAIL);
        expect(toasts.error).toHaveBeenCalledExactlyOnceWith(resolved('common.error'));
        expect(toasts.success).not.toHaveBeenCalled();
        expect(copy.className).toBe(COPY);
    });

    it('a click on the copy button does not follow the mailto link', async () => {
        render(EmailContact, {email: EMAIL, testIdPrefix: PREFIX});
        const followed = vi.fn();
        link().addEventListener('click', followed);
        await fireEvent.click(copyButton());
        expect(followed).not.toHaveBeenCalled();
    });
});

describe('EmailContact — no address, nothing', () => {
    it.each([
        ['an empty string', ''],
        ['null', null],
        ['undefined', undefined],
    ])('%s renders nothing at all', (_label, email) => {
        render(EmailContact, {email, testIdPrefix: PREFIX});
        expect(screen.queryByTestId(`${PREFIX}-mailto`)).toBeNull();
        expect(screen.queryByTestId(`${PREFIX}-copy`)).toBeNull();
        expect(document.body.querySelector('a, button, svg')).toBeNull();
        expect(document.body.textContent?.trim()).toBe('');
    });

    it('goes from an address to none, and back, as the prop changes', async () => {
        const {rerender} = render(EmailContact, {email: EMAIL, testIdPrefix: PREFIX});
        expect(link()).toHaveAttribute('href', `mailto:${EMAIL}`);
        await rerender({email: null, testIdPrefix: PREFIX});
        expect(screen.queryByTestId(`${PREFIX}-mailto`)).toBeNull();
        expect(screen.queryByTestId(`${PREFIX}-copy`)).toBeNull();
        await rerender({email: 'zq.next@example.test', testIdPrefix: PREFIX});
        expect(link()).toHaveAttribute('href', 'mailto:zq.next@example.test');
        await fireEvent.click(copyButton());
        await vi.waitFor(() => expect(clipboard.writeTextToClipboard).toHaveBeenCalledExactlyOnceWith('zq.next@example.test'));
    });
});
