// @vitest-environment jsdom
/**
 * OwnerChoiceModal — which user of an uploaded backup becomes the paying administrator (lot A5-2, developer decision of
 * 23/10/2026; mounted by workstream B's restore).
 *
 * On a managed instance a backup an administrator uploads by hand is restored only after the owner is chosen: the chosen
 * account gets the owner's email, is made an administrator, is protected, and its password is reset through a link sent to
 * that email. The modal asks which one; it calls no server and answers with the user's id alone.
 *
 * The contract under test (the signature sent to B):
 *   - props `open`, `ownerEmail`, `users: OwnerCandidate[]` (`{id, username, email, is_superuser, is_active}`), `onConfirm(id)`,
 *     `onCancel()`, `busy?`; closed: nothing is drawn;
 *   - `owner-choice-modal` (the root, `data-locked="true|false"`), one `owner-choice-option` per user (`data-user-id`,
 *     `data-matches-owner`, `data-selected`, `data-admin`, `data-active`) holding `owner-choice-name`, `owner-choice-email` and
 *     one `owner-choice-badge` per badge (the layout is measured in a browser: `e2e/settings/backup.spec.ts`, FBKP-112 and FBKP-113),
 *     `owner-choice-notice` (always: the user gets the
 *     owner's email, the password is reset by a link — `backup.ownerChoice.notice` given the owner's email as `{email}`),
 *     `owner-choice-empty`, `owner-choice-confirm`, `owner-choice-cancel`;
 *   - a user whose email is the owner's (any A–Z case) is selected at once and the choice is forced: `data-locked="true"`, the
 *     other options are off, «confirm» is usable; otherwise nobody is selected, «confirm» is off until one is chosen, and
 *     the choice can change;
 *   - «confirm» calls `onConfirm` once with the selected id; «cancel» and Escape call `onCancel`; with `busy` every control is off
 *     and Escape does nothing; no users: `owner-choice-empty` and «confirm» off;
 *   - the keys are sentences in the four catalogues, the notice naming `{email}` and nothing else.
 *
 * The password of the backup (OCM-15…25), only with `mayUsePassword` (the report's `may_use_password`: whoever confirms is
 * the owner now); without it, everything above and nothing below:
 *   - the opening words ask for the password only while an account that may be chosen has one;
 *   - nothing under the list until an account is chosen; then `owner-choice-password` (a secret no browser offers to save, 1024 characters at most, as the server takes),
 *     `owner-choice-password-toggle` («I do not have this password» / «I have the password») and the notice of that way:
 *     `owner-choice-notice` publishes `data-way="password|link"`. «Confirm» is off until a password is typed or the link
 *     way is taken;
 *   - an account with no password (`has_password`): `owner-choice-without-password` and the link way, no field;
 *   - «confirm» with a password calls `onConfirm(id, password)` and waits: everything is off until it answers. `null`: done.
 *     A code of `OWNER_PASSWORD_KEYS`: the window says it (`owner-choice-refusal`, `data-code`), the field empty again;
 *   - after `owner_no_password` that account has no password; after `owner_password_not_owner` nobody is asked for one.
 *
 * Mocks: a translator that spies its values (the identity otherwise).
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {readable} from 'svelte/store';
import {cleanup, fireEvent, render, screen, within} from '$test/component';
import {hasTint, mutedOnTint} from '$test/mutedOnTint';
import en from '$lib/i18n/en.json';
import itCatalogue from '$lib/i18n/it.json';
import fr from '$lib/i18n/fr.json';
import es from '$lib/i18n/es.json';

const translate = vi.hoisted(() => vi.fn((key: string, _options?: {values?: Record<string, unknown>}) => key));
vi.mock('$lib/i18n', () => ({_: readable(translate)}));

import OwnerChoiceModal from './OwnerChoiceModal.svelte';

type Candidate = {id: number; username: string; email: string; is_superuser: boolean; is_active: boolean; has_password: boolean};

const OWNER_EMAIL = 'Owner@Example.com';
const MARIO: Candidate = {id: 11, username: 'mario', email: 'mario@example.com', is_superuser: true, is_active: true, has_password: true};
const ANNA: Candidate = {id: 12, username: 'anna', email: 'anna@example.com', is_superuser: true, is_active: true, has_password: true};
const LUCA: Candidate = {id: 13, username: 'luca', email: 'luca@example.com', is_superuser: false, is_active: false, has_password: true};
/** The user who already has the owner's email, in another case. */
const HOLDER: Candidate = {id: 14, username: 'titolare', email: 'owner@example.com', is_superuser: true, is_active: true, has_password: true};
/** An administrator who signed in with a provider only. */
const SARA: Candidate = {id: 15, username: 'sara', email: 'sara@example.com', is_superuser: true, is_active: true, has_password: false};

const onConfirm = vi.fn();
const onCancel = vi.fn();

function mount(users: Candidate[], extra: {open?: boolean; busy?: boolean; mayUsePassword?: boolean} = {}) {
    return render(OwnerChoiceModal, {props: {open: true, ownerEmail: OWNER_EMAIL, users, onConfirm, onCancel, busy: false, ...extra}});
}

const modal = () => screen.getByTestId('owner-choice-modal');
const options = () => within(modal()).getAllByTestId('owner-choice-option');
const optionOf = (id: number) => options().find((option) => option.getAttribute('data-user-id') === String(id)) as HTMLElement;
const confirm = () => within(modal()).getByTestId('owner-choice-confirm');

beforeEach(() => {
    onConfirm.mockReset();
    onCancel.mockReset();
    translate.mockClear();
});
afterEach(cleanup);

describe('OwnerChoiceModal — drawing (OCM-01…03)', () => {
    it('OCM-01: closed, nothing is drawn', () => {
        mount([MARIO, ANNA], {open: false});

        expect(screen.queryByTestId('owner-choice-modal')).toBeNull();
    });

    it('OCM-02: one option per user, in the order given, each saying who it is; the notice is always there', () => {
        mount([MARIO, ANNA, LUCA]);

        expect(options().map((option) => option.getAttribute('data-user-id'))).toEqual(['11', '12', '13']);
        expect(optionOf(11)).toHaveTextContent('mario');
        expect(optionOf(11)).toHaveAttribute('data-admin', 'true');
        expect(optionOf(13)).toHaveAttribute('data-admin', 'false');
        expect(optionOf(13)).toHaveAttribute('data-active', 'false');
        expect(within(modal()).getByTestId('owner-choice-notice')).toBeInTheDocument();
        expect(translate).toHaveBeenCalledWith('backup.ownerChoice.notice', {values: {email: OWNER_EMAIL}});
    });

    it('OCM-03: no users → the empty message, no option, «confirm» off', () => {
        mount([]);

        expect(within(modal()).getByTestId('owner-choice-empty')).toBeInTheDocument();
        expect(within(modal()).queryAllByTestId('owner-choice-option')).toHaveLength(0);
        expect(confirm()).toBeDisabled();
    });
});

describe('OwnerChoiceModal — nobody has the owner’s email yet: the person chooses (OCM-04…06)', () => {
    it('OCM-04: nobody is selected, the choice is free, «confirm» is off', () => {
        mount([MARIO, ANNA]);

        expect(modal()).toHaveAttribute('data-locked', 'false');
        for (const option of options()) {
            expect(option).toHaveAttribute('data-selected', 'false');
            expect(option).toHaveAttribute('data-matches-owner', 'false');
            expect(option).toBeEnabled();
        }
        expect(confirm()).toBeDisabled();
    });

    it('OCM-05: choosing selects that user alone and turns «confirm» on; choosing another moves the choice', async () => {
        mount([MARIO, ANNA]);

        await fireEvent.click(optionOf(11));
        expect(optionOf(11)).toHaveAttribute('data-selected', 'true');
        expect(optionOf(12)).toHaveAttribute('data-selected', 'false');
        expect(confirm()).toBeEnabled();
        await fireEvent.click(optionOf(12));

        expect(optionOf(11)).toHaveAttribute('data-selected', 'false');
        expect(optionOf(12)).toHaveAttribute('data-selected', 'true');
    });

    it('OCM-06: «confirm» answers with the id of the chosen user, once', async () => {
        mount([MARIO, ANNA]);
        await fireEvent.click(optionOf(12));

        await fireEvent.click(confirm());

        expect(onConfirm).toHaveBeenCalledTimes(1);
        expect(onConfirm).toHaveBeenCalledWith(12);
        expect(onCancel).not.toHaveBeenCalled();
    });
});

describe('OwnerChoiceModal — the chosen user is on the selection tint', () => {
    it('writes the email in the secondary text while chosen, in the muted one before', async () => {
        mount([MARIO, ANNA]);
        expect(optionOf(11).querySelector('.text-lf-muted'), 'premise: a quiet email at rest').not.toBeNull();

        await fireEvent.click(optionOf(11));

        expect(hasTint(optionOf(11)), 'premise: the chosen user is tinted').toBe(true);
        expect(mutedOnTint(optionOf(11))).toEqual([]);
    });
});

describe('OwnerChoiceModal — a user already has the owner’s email: the choice is forced (OCM-07…09)', () => {
    it('OCM-07: it is selected at once, whatever the case of the address, and the modal is locked', () => {
        mount([MARIO, HOLDER, ANNA]);

        expect(modal()).toHaveAttribute('data-locked', 'true');
        expect(optionOf(14)).toHaveAttribute('data-selected', 'true');
        expect(optionOf(14)).toHaveAttribute('data-matches-owner', 'true');
        expect(confirm()).toBeEnabled();
    });

    it('OCM-08: the others are off, and a click on one changes nothing', async () => {
        mount([MARIO, HOLDER, ANNA]);

        expect(optionOf(11)).toBeDisabled();
        expect(optionOf(12)).toBeDisabled();
        optionOf(11).click();

        expect(optionOf(14)).toHaveAttribute('data-selected', 'true');
        expect(optionOf(11)).toHaveAttribute('data-selected', 'false');
    });

    it('OCM-09: «confirm» answers with the holder’s id', async () => {
        mount([MARIO, HOLDER, ANNA]);

        await fireEvent.click(confirm());

        expect(onConfirm).toHaveBeenCalledTimes(1);
        expect(onConfirm).toHaveBeenCalledWith(14);
    });
});

describe('OwnerChoiceModal — leaving and waiting (OCM-10…12)', () => {
    it('OCM-10: «cancel» and Escape call onCancel, never onConfirm', async () => {
        mount([MARIO, ANNA]);
        await fireEvent.click(optionOf(11));

        await fireEvent.click(within(modal()).getByTestId('owner-choice-cancel'));
        await fireEvent.keyDown(window, {key: 'Escape'});

        expect(onCancel).toHaveBeenCalled();
        expect(onConfirm).not.toHaveBeenCalled();
    });

    it('OCM-11: busy — every control is off, and Escape does nothing', async () => {
        mount([MARIO, HOLDER], {busy: true});

        expect(confirm()).toBeDisabled();
        expect(within(modal()).getByTestId('owner-choice-cancel')).toBeDisabled();
        for (const option of options()) expect(option).toBeDisabled();
        await fireEvent.keyDown(window, {key: 'Escape'});
        expect(onCancel).not.toHaveBeenCalled();
    });

    it('OCM-12: «confirm» without a choice does not answer', () => {
        mount([MARIO, ANNA]);

        confirm().click();

        expect(onConfirm).not.toHaveBeenCalled();
    });
});

describe('OwnerChoiceModal — the owner chosen with the password of the backup (OCM-15…25)', () => {
    const SECRET = 'the password of then';
    const withPassword = (users: Candidate[]) => mount(users, {mayUsePassword: true});
    const field = () => within(modal()).queryByTestId('owner-choice-password') as HTMLInputElement | null;
    const toggle = () => within(modal()).queryByTestId('owner-choice-password-toggle');
    const notice = () => within(modal()).queryByTestId('owner-choice-notice');
    const refusal = () => within(modal()).queryByTestId('owner-choice-refusal');
    const withoutPassword = () => within(modal()).queryByTestId('owner-choice-without-password');
    const typePassword = (text: string = SECRET) => fireEvent.input(field() as HTMLInputElement, {target: {value: text}});

    /** The account chosen, its password typed, «confirm» pressed and answered with `code`. */
    async function refusedWith(code: string, id: number = MARIO.id): Promise<void> {
        onConfirm.mockResolvedValueOnce(code);
        await fireEvent.click(optionOf(id));
        await typePassword();
        await fireEvent.click(confirm());
        await vi.waitFor(() => expect(confirm()).not.toHaveAttribute('aria-busy'));
    }

    it.each([
        ['not said', {}],
        ['false', {mayUsePassword: false}],
    ])('OCM-15: the password way %s — no field and no way to one, the words and the notice of the link, «confirm» on with the choice alone', async (_case, extra) => {
        mount([MARIO, SARA], extra);
        expect(notice(), 'the notice is there before the choice').toHaveAttribute('data-way', 'link');

        for (const {id} of [MARIO, SARA]) {
            await fireEvent.click(optionOf(id));
            expect([field(), toggle(), withoutPassword()]).toEqual([null, null, null]);
            expect(notice()).toHaveTextContent('backup.ownerChoice.notice');
            expect(confirm()).toBeEnabled();
        }
        expect(modal()).toHaveTextContent(/backup\.ownerChoice\.intro(?!Password)/);
        expect(modal()).not.toHaveTextContent('backup.ownerChoice.introPassword');
    });

    it('OCM-16: opened with a free choice — it asks for the user and the password in words, and shows no field and no notice yet', () => {
        withPassword([MARIO, ANNA]);

        expect(modal()).toHaveTextContent('backup.ownerChoice.introPassword');
        expect([field(), toggle(), notice()]).toEqual([null, null, null]);
        expect(confirm()).toBeDisabled();
    });

    it.each([
        ['the only account has none', [SARA]],
        ['no account has one', [SARA, {...LUCA, has_password: false}]],
        ['the choice is forced on an account with none', [MARIO, {...HOLDER, has_password: false}]],
    ])('OCM-16b: %s — the opening words ask for no password', (_case, users) => {
        withPassword(users);

        expect(modal()).toHaveTextContent(/backup\.ownerChoice\.intro(?!Password)/);
        expect(modal()).not.toHaveTextContent('backup.ownerChoice.introPassword');
    });

    it('OCM-16c: one account with a password is enough for the opening words to ask for it, whoever is chosen', async () => {
        withPassword([MARIO, SARA]);

        await fireEvent.click(optionOf(SARA.id));

        expect(modal()).toHaveTextContent('backup.ownerChoice.introPassword');
    });

    it('OCM-16d: the server finds the only account without a password — the opening words stop asking for it', async () => {
        withPassword([MARIO]);
        expect(modal()).toHaveTextContent('backup.ownerChoice.introPassword');

        await refusedWith('owner_no_password');

        expect(modal()).not.toHaveTextContent('backup.ownerChoice.introPassword');
    });

    it('OCM-17: an account chosen — its password is asked by name, the notice says it stays, and «confirm» waits for it', async () => {
        withPassword([MARIO, ANNA]);

        await fireEvent.click(optionOf(MARIO.id));

        expect(within(modal()).getByLabelText('backup.ownerChoice.passwordLabel'), 'the label names the field').toBe(field());
        expect(translate).toHaveBeenCalledWith('backup.ownerChoice.passwordLabel', {values: {username: 'mario'}});
        expect(field(), 'a password no browser offers to save').toHaveAttribute('data-masked', 'true');
        expect(notice()).toHaveAttribute('data-way', 'password');
        expect(translate).toHaveBeenCalledWith('backup.ownerChoice.keepsNotice', {values: {username: 'mario', email: OWNER_EMAIL}});
        expect(confirm()).toBeDisabled();
        await typePassword();
        expect(confirm()).toBeEnabled();
        await fireEvent.click(confirm());

        expect(onConfirm.mock.calls).toEqual([[MARIO.id, SECRET]]);
    });

    it('OCM-17b: the field takes no more characters than the server does (1024)', async () => {
        withPassword([MARIO]);
        await fireEvent.click(optionOf(MARIO.id));

        expect(field()).toHaveAttribute('maxlength', '1024');
    });

    it('OCM-18: Enter in the field confirms once there is a password, and does nothing without one', async () => {
        withPassword([MARIO, ANNA]);
        await fireEvent.click(optionOf(MARIO.id));

        await fireEvent.keyDown(field() as HTMLInputElement, {key: 'Enter'});
        expect(onConfirm).not.toHaveBeenCalled();
        await typePassword();
        await fireEvent.keyDown(field() as HTMLInputElement, {key: 'Enter'});

        expect(onConfirm.mock.calls).toEqual([[MARIO.id, SECRET]]);
    });

    it('OCM-19: a forced choice — its password is asked at once', async () => {
        withPassword([HOLDER]);

        expect(field()).toBeInTheDocument();
        expect(confirm()).toBeDisabled();
        await typePassword();
        await fireEvent.click(confirm());

        expect(onConfirm.mock.calls).toEqual([[HOLDER.id, SECRET]]);
    });

    it('OCM-20: another account — what was typed is gone; the same one pressed again keeps it', async () => {
        withPassword([MARIO, ANNA]);
        await fireEvent.click(optionOf(MARIO.id));
        await typePassword();

        await fireEvent.click(optionOf(MARIO.id));
        expect(field()).toHaveValue(SECRET);
        await fireEvent.click(optionOf(ANNA.id));

        expect(field()).toHaveValue('');
        expect(confirm()).toBeDisabled();
    });

    it('OCM-21: «I do not have this password» — the notice of the link, «confirm» with the id alone; «I have the password» brings an empty field back', async () => {
        withPassword([MARIO, ANNA]);
        await fireEvent.click(optionOf(MARIO.id));
        await typePassword();
        expect(toggle()).toHaveTextContent('backup.ownerChoice.noPassword');

        await fireEvent.click(toggle() as HTMLElement);
        expect(field()).toBeNull();
        expect(notice()).toHaveAttribute('data-way', 'link');
        expect(notice()).toHaveTextContent('backup.ownerChoice.notice');
        expect(confirm()).toBeEnabled();
        expect(toggle()).toHaveTextContent('backup.ownerChoice.havePassword');

        await fireEvent.click(toggle() as HTMLElement);
        expect(field()).toHaveValue('');
        expect(confirm()).toBeDisabled();

        await fireEvent.click(toggle() as HTMLElement);
        await fireEvent.click(confirm());
        expect(onConfirm.mock.calls).toEqual([[MARIO.id]]);
    });

    it('OCM-21b: «I do not have this password» is said of one account: the next one is asked for its own', async () => {
        withPassword([MARIO, ANNA]);
        await fireEvent.click(optionOf(MARIO.id));
        await fireEvent.click(toggle() as HTMLElement);

        await fireEvent.click(optionOf(ANNA.id));

        expect(field()).toBeInTheDocument();
        expect(confirm()).toBeDisabled();
    });

    it('OCM-22: an account with no password — it is said by name, with the notice of the link: no field, no way to one, «confirm» with the id alone', async () => {
        withPassword([MARIO, SARA]);

        await fireEvent.click(optionOf(SARA.id));

        expect(withoutPassword()).toBeInTheDocument();
        expect(translate).toHaveBeenCalledWith('backup.ownerChoice.withoutPassword', {values: {username: 'sara'}});
        expect([field(), toggle()]).toEqual([null, null]);
        expect(notice()).toHaveAttribute('data-way', 'link');
        await fireEvent.click(confirm());
        expect(onConfirm.mock.calls).toEqual([[SARA.id]]);
    });

    it.each([
        ['owner_password_wrong', 'backup.ownerChoice.wrongPassword'],
        ['TOO_MANY_ATTEMPTS', 'settings.tooManyPasswordAttempts'],
    ])('OCM-23: refused with %s — the window says it, the field empty and ready to type again; the same refusal is said again', async (code, key) => {
        withPassword([MARIO, ANNA]);

        await refusedWith(code);
        expect(refusal()).toHaveAttribute('data-code', code);
        expect(refusal()).toHaveTextContent(key);
        expect(translate).toHaveBeenCalledWith(key, {values: {username: 'mario'}});
        expect(field()).toHaveValue('');
        await vi.waitFor(() => expect(field()).toHaveFocus());
        expect(confirm()).toBeDisabled();

        onConfirm.mockResolvedValueOnce(code);
        await typePassword('another one');
        expect(refusal(), 'gone while a new one is typed').toBeNull();
        await fireEvent.click(confirm());
        await vi.waitFor(() => expect(refusal()).toHaveAttribute('data-code', code));
        expect(onConfirm.mock.calls).toEqual([
            [MARIO.id, SECRET],
            [MARIO.id, 'another one'],
        ]);

        await fireEvent.click(optionOf(ANNA.id));
        expect(refusal(), 'it was about the other account').toBeNull();
    });

    it('OCM-23b: refused with owner_no_password — that account has no password from now on, the others are still asked for theirs', async () => {
        withPassword([MARIO, ANNA]);

        await refusedWith('owner_no_password');

        expect(withoutPassword()).toHaveTextContent('backup.ownerChoice.withoutPassword');
        expect([field(), toggle(), refusal()]).toEqual([null, null, null]);
        expect(notice()).toHaveAttribute('data-way', 'link');
        await vi.waitFor(() => expect(optionOf(MARIO.id), 'the focus is on nothing that confirms').toHaveFocus());
        await fireEvent.click(optionOf(ANNA.id));
        expect(field()).toBeInTheDocument();
        await fireEvent.click(optionOf(MARIO.id));
        expect(field()).toBeNull();
        onConfirm.mockClear();
        await fireEvent.click(confirm());
        expect(onConfirm.mock.calls).toEqual([[MARIO.id]]);
    });

    it('OCM-23c: refused with owner_password_not_owner — it is said, and nobody is asked for a password any more', async () => {
        withPassword([MARIO, SARA, ANNA]);

        await refusedWith('owner_password_not_owner');

        expect(refusal()).toHaveTextContent('backup.restore.errors.owner_password_not_owner');
        expect([field(), toggle()]).toEqual([null, null]);
        expect(notice()).toHaveAttribute('data-way', 'link');
        await fireEvent.click(optionOf(ANNA.id));
        expect([field(), toggle(), refusal()]).toEqual([null, null, null]);
        onConfirm.mockClear();
        await fireEvent.click(confirm());
        expect(onConfirm.mock.calls).toEqual([[ANNA.id]]);
    });

    it('OCM-24: while the answer is out everything is off, nothing is sent twice and nothing closes', async () => {
        let answer!: (code: string | null) => void;
        onConfirm.mockReturnValueOnce(new Promise<string | null>((resolve) => (answer = resolve)));
        withPassword([MARIO, ANNA]);
        await fireEvent.click(optionOf(MARIO.id));
        await typePassword();
        await fireEvent.click(confirm());

        expect(confirm()).toHaveAttribute('aria-busy', 'true');
        expect(field()).toBeDisabled();
        expect(toggle()).toBeDisabled();
        expect(within(modal()).getByTestId('owner-choice-cancel')).toBeDisabled();
        for (const option of options()) expect(option).toBeDisabled();
        await fireEvent.click(confirm());
        await fireEvent.keyDown(field() as HTMLInputElement, {key: 'Enter'});
        await fireEvent.keyDown(modal(), {key: 'Escape'});
        expect(onConfirm).toHaveBeenCalledTimes(1);
        expect(onCancel).not.toHaveBeenCalled();

        answer('owner_password_wrong');
        await vi.waitFor(() => expect(field()).toBeEnabled());
        await fireEvent.keyDown(modal(), {key: 'Escape'});
        expect(onCancel, 'control: Escape closes again').toHaveBeenCalledTimes(1);
    });

    it('OCM-25: opened again — nothing chosen, nothing typed, nothing said', async () => {
        const view = withPassword([HOLDER]);
        onConfirm.mockResolvedValueOnce('owner_password_wrong');
        await typePassword();
        await fireEvent.click(confirm());
        await vi.waitFor(() => expect(refusal()).toBeInTheDocument());
        await typePassword('half a passw');

        await view.rerender({open: false});
        await vi.waitFor(() => expect(screen.queryByTestId('owner-choice-modal')).toBeNull());
        await view.rerender({open: true});

        expect(field()).toHaveValue('');
        expect(refusal()).toBeNull();
        expect(confirm()).toBeDisabled();
    });
});

describe('OwnerChoiceModal — its words (OCM-13)', () => {
    const KEYS: Array<[string, string[]]> = [
        ['backup.ownerChoice.title', []],
        ['backup.ownerChoice.intro', []],
        ['backup.ownerChoice.notice', ['email']],
        ['backup.ownerChoice.locked', []],
        ['backup.ownerChoice.adminBadge', []],
        ['backup.ownerChoice.inactiveBadge', []],
        ['backup.ownerChoice.ownerBadge', []],
        ['backup.ownerChoice.empty', []],
        ['backup.ownerChoice.confirm', []],
        ['backup.ownerChoice.introPassword', []],
        ['backup.ownerChoice.passwordLabel', ['username']],
        ['backup.ownerChoice.keepsNotice', ['email', 'username']],
        ['backup.ownerChoice.noPassword', []],
        ['backup.ownerChoice.havePassword', []],
        ['backup.ownerChoice.withoutPassword', ['username']],
        ['backup.ownerChoice.wrongPassword', ['username']],
        ['settings.tooManyPasswordAttempts', []],
        ['backup.restore.errors.owner_password_not_owner', []],
        ['common.cancel', []],
    ];
    const leafOf = (catalogue: unknown, key: string): unknown => key.split('.').reduce<unknown>((node, part) => (node !== null && typeof node === 'object' ? (node as Record<string, unknown>)[part] : undefined), catalogue);
    const placeholdersOf = (message: string): string[] => [...new Set([...message.matchAll(/\{\s*([A-Za-z_]\w*)\s*[,}]/g)].map((match) => match[1]))].sort();

    it.each(KEYS)('OCM-13: %s is a sentence in the four catalogues, naming only the values the modal fills', (key, filled) => {
        for (const [language, catalogue] of Object.entries({en, it: itCatalogue, fr, es})) {
            const message = leafOf(catalogue, key);
            expect(typeof message === 'string' && message.trim() !== '', `${language}: ${key}`).toBe(true);
            expect(placeholdersOf(message as string), `${language}: ${key}`).toEqual(filled);
        }
    });

    // The owner's link is in no log: whoever reads the notice is sent to the host, never to a log.
    it.each([
        ['en', en, /\blogs?\b/i],
        ['it', itCatalogue, /\blog\b/i],
        ['fr', fr, /\bjourna(l|ux)\b/i],
        ['es', es, /\bregistros?\b/i],
    ])('OCM-14: the notice in %s names no log', (_language, catalogue, log) => {
        const notice = leafOf(catalogue, 'backup.ownerChoice.notice');

        expect(typeof notice).toBe('string');
        expect(notice).not.toMatch(log);
    });
});
