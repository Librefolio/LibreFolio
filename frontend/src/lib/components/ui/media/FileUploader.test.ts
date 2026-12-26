// @vitest-environment jsdom
/**
 * FileUploader — the size of a picked file in the UI language, (M-18 CP1).
 *
 * The twin of FileEditModal.test.ts, for the uploader that lists every file the user picks with its size.
 * The size is printed by `formatBytes`, which wrote `toFixed(1)` — `1.5 KB` for an Italian reader, who
 * writes `1,5 KB` — and now writes its number through `formatFixed`, with a `locale` defaulting to
 * `uiLocale()`, and its unit through `translate`, defaulting to `get(_)`.
 *
 * The trap this file guards (wiki: problems/legacy-component-language-untracked). FileUploader was a legacy
 * component when this was written (runes since 1.5), and a legacy template compiles a call inside
 * an expression to `$.untrack`, tracking only what the expression names. So the template names both sources
 * — `formatBytes(file.size, $t, $uiLocaleStore)` — and only an in-place switch can tell: a mount in the new
 * language passes either way. Why both: `$uiLocaleStore` moves the moment the language does, while the
 * catalogue that carries the unit arrives later on the first switch to a language. FileEditModal.test.ts
 * measured it on a prototype: without the translator in the expression, the first switch to French ends as
 * `1,5 KB` — French number, English unit.
 *
 * Steps. English at mount, today's exact text. Italian at mount, and English → Italian in place: the number
 * follows (Italian keeps the `KB` of English, so these steps are about the number alone). The first switch to
 * French, whose catalogue is not loaded yet: the number and the unit both follow once it arrives. That test
 * runs last and checks its own precondition — no other test of this file loads French.
 *
 * The file gets in the way a user puts it in: picked through the uploader's own input (`file-input`), with
 * the `files` testing-library sets on the change event. A control checks the file is listed before its size
 * is read.
 *
 * Expectations. The number comes from `Intl.NumberFormat` in this runtime, never typed; the unit is read from
 * the shipped catalogue of the step's language — `common.kilobytes`, a plain message `$t` returns as it is —
 * so no translation is written here. The controls check that the Italian number and the French unit differ
 * from English: otherwise a step would compare equal strings and prove nothing.
 *
 * Selection. The uploader by its `data-testid`; the size is its one leaf whose whole text is a number and a
 * unit, as the list publishes no handle of its own for it. jsdom's browser is en-US, so the English UI keeps
 * en-US notation.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {flushSync, tick} from 'svelte';
import {get} from 'svelte/store';
import {dictionary, locale, waitLocale} from 'svelte-i18n';

// `uploadFile` shares the module of `formatBytes`; nothing here uploads, and the API client stays out of the graph.
vi.mock('$lib/api', () => ({axiosInstance: {post: vi.fn()}}));

import {fireEvent, render, screen, setupI18n} from '$test/component';
import enCatalogue from '$lib/i18n/en.json';
import frCatalogue from '$lib/i18n/fr.json';
import itCatalogue from '$lib/i18n/it.json';
import {currentLanguage} from '$lib/stores/app/language';
import FileUploader from './FileUploader.svelte';

type UiLanguage = 'en' | 'it' | 'fr';

/** The shipped catalogues the unit is read from, as the component's `$t` reads it. */
const CATALOGUES = {en: enCatalogue, it: itCatalogue, fr: frCatalogue};

const FILE_NAME = 'statement.pdf';

/** 1.5 KB exactly: one decimal in every notation, no rounding involved. */
const SIZE_BYTES = 1536;
const SIZE_KB = 1.5;

/** Today's English text: the number exactly as `toFixed(1)` printed it, the unit as the English catalogue has it. */
const ENGLISH = `1.5 ${CATALOGUES.en.common.kilobytes}`;

/** The kilobyte unit of `lang`'s shipped catalogue: what `$t('common.kilobytes')` returns in that language. */
function unitIn(lang: UiLanguage): string {
    return CATALOGUES[lang].common.kilobytes;
}

/** The size as `formatBytes` must write it in `lang`: the number from Intl, the unit from the catalogue of `lang`. */
function expectedSize(lang: UiLanguage): string {
    const number = new Intl.NumberFormat(lang, {minimumFractionDigits: 1, maximumFractionDigits: 1}).format(SIZE_KB);
    return `${number} ${unitIn(lang)}`;
}

/** `text` with its no-break spaces spelled out, so a message tells U+00A0 and U+202F from a space. */
function spelled(text: string): string {
    return text.replace(/[\u00a0\u202f]/g, (space) => `\\u${space.charCodeAt(0).toString(16).padStart(4, '0')}`);
}

/** Flush synchronously, then once more through the microtask the app itself waits on. */
async function settle(): Promise<void> {
    flushSync();
    await tick();
}

/** Mount the uploader and pick one file through its own input, as the browser's file dialog hands it over. */
async function mountWithFile(): Promise<void> {
    render(FileUploader);
    const file = new File([new Uint8Array(SIZE_BYTES)], FILE_NAME, {type: 'application/pdf'});
    expect(file.size, 'control: the file has the size put in').toBe(SIZE_BYTES);

    await fireEvent.change(screen.getByTestId('file-input'), {target: {files: [file]}});
    await settle();

    expect(screen.getByTestId('file-uploader'), 'control: the picked file is listed').toHaveTextContent(FILE_NAME);
}

/** The size the uploader lists: its one leaf whose whole text is a number and a unit. */
function shownSize(): string {
    const uploader = screen.getByTestId('file-uploader');
    const sizes = [...uploader.querySelectorAll('*')]
        .filter((element) => element.children.length === 0)
        .map((element) => (element.textContent ?? '').trim())
        .filter((text) => /^\d[\d.,\u00a0\u202f]*\s\S+$/.test(text));
    if (sizes.length !== 1) throw new Error(`expected one size in the uploader, found ${JSON.stringify(sizes)}`);
    return sizes[0];
}

/** Change the UI language as LanguageSelector does, then flush. The controls name the layer if the language did not move. */
async function switchLanguage(lang: UiLanguage): Promise<void> {
    currentLanguage.set(lang);
    await waitLocale(lang);
    await settle();
    expect(get(currentLanguage), `control: the app language is ${lang}`).toBe(lang);
    expect(get(locale), `control: the svelte-i18n locale is ${lang}`).toBe(lang);
}

beforeAll(async () => {
    await setupI18n();
    // Italian joins English up front, so a switch to it never waits on a loader. French is left to the
    // test that switches to it: the arrival of its catalogue is that test's subject.
    await waitLocale('it');
    // Controls: today's English is what the formatter writes in English, this runtime has Italian ICU
    // data, and the French unit differs from the English one.
    expect(expectedSize('en'), 'English, from Intl and the catalogue').toBe(ENGLISH);
    expect(expectedSize('it'), 'Italian differs from English').not.toBe(ENGLISH);
    expect(unitIn('fr'), 'the French kilobyte unit differs from the English one').not.toBe(unitIn('en'));
});

afterEach(async () => {
    // The language is module-level state shared by every test of the file.
    await switchLanguage('en');
});

describe('FileUploader — the size of a picked file in the UI language (M-18)', () => {
    it('English UI (control): 1.5 and the English unit, today’s exact text', async () => {
        await mountWithFile();

        expect(shownSize()).toBe(ENGLISH);
    });

    it('mounted with the UI in Italian: the size in Italian notation', async () => {
        await switchLanguage('it');
        await mountWithFile();

        const expected = expectedSize('it');
        expect(shownSize(), spelled(expected)).toBe(expected);
    });

    it('follows an in-place switch of the UI language, en → it → en: the number', async () => {
        await mountWithFile();
        expect(shownSize(), 'en, mount — today’s text').toBe(ENGLISH);

        await switchLanguage('it');
        expect(shownSize(), `en → it in place — Italian notation, ${spelled(expectedSize('it'))}`).toBe(expectedSize('it'));

        await switchLanguage('en');
        expect(shownSize(), 'it → en in place — today’s text again').toBe(ENGLISH);
    });

    it('follows the first in-place switch to French, whose catalogue arrives after the language: the number and the unit', async () => {
        expect(Object.keys(get(dictionary).fr ?? {}), 'precondition: the French catalogue is not loaded yet — another test of this file loaded it first').toHaveLength(0);
        await mountWithFile();
        expect(shownSize(), 'en, mount — today’s text').toBe(ENGLISH);

        // As LanguageSelector does: the language moves at once, the catalogue follows when it has loaded.
        currentLanguage.set('fr');
        await settle();
        await waitLocale('fr');
        await settle();
        expect(get(locale), 'control: the svelte-i18n locale is fr').toBe('fr');

        expect(shownSize(), `en → fr in place — French notation and unit, ${spelled(expectedSize('fr'))}`).toBe(expectedSize('fr'));
    });
});

/**
 * The row buttons are standard Buttons (85 BTN-2b), inside the drop zone — itself a `role="button"` that opens the
 * file dialog on a click or on Enter. A row button acts alone: its click stops at it, and (B-FU1) Enter on it no longer
 * reaches the zone, which used to open the file dialog as well. The file dialog is observed where it starts, the hidden
 * input's `click`; the zone itself still opens it, by click and by Enter (the positive controls).
 */
describe('FileUploader — the row buttons act alone (85 BTN-2b, B-FU1)', () => {
    const IMAGE = 'portrait.png';
    const PDF = 'statement.pdf';

    async function mountWithTwo() {
        const editImage = vi.fn();
        const editFile = vi.fn();
        const change = vi.fn();
        const view = render(FileUploader, {props: {multiple: true, oneditImage: editImage, oneditFile: editFile, onchange: change}});
        const files = [new File(['png'], IMAGE, {type: 'image/png'}), new File(['%PDF'], PDF, {type: 'application/pdf'})];
        await fireEvent.change(screen.getByTestId('file-input'), {target: {files}});
        await settle();
        const dialog = vi.spyOn(screen.getByTestId('file-input') as HTMLInputElement, 'click').mockImplementation(() => {});
        return {editImage, editFile, change, dialog, view};
    }

    /** A row button of the file named `name`: the row is the file name's parent. */
    function rowButton(name: string, testId: string): HTMLElement {
        const row = screen.getByText(name).parentElement;
        if (!row) throw new Error(`no row for ${name}`);
        const button = row.querySelector<HTMLElement>(`[data-testid="${testId}"]`);
        if (!button) throw new Error(`no ${testId} in the row of ${name}`);
        return button;
    }

    it('positive controls: a click and Enter on the zone itself open the file dialog', async () => {
        const {dialog} = await mountWithTwo();
        const zone = screen.getByTestId('file-drop-zone');
        await fireEvent.click(zone);
        expect(dialog).toHaveBeenCalledTimes(1);
        await fireEvent.keyDown(zone, {key: 'Enter'});
        expect(dialog).toHaveBeenCalledTimes(2);
    });

    it('edit (an image) and rename (a file) act without opening the file dialog', async () => {
        const {editImage, editFile, dialog} = await mountWithTwo();
        await fireEvent.click(rowButton(IMAGE, 'file-edit-btn'));
        expect(editImage).toHaveBeenCalledTimes(1);
        expect(editImage.mock.calls[0][0].file.name).toBe(IMAGE);
        await fireEvent.click(rowButton(PDF, 'file-edit-btn'));
        expect(editFile).toHaveBeenCalledTimes(1);
        expect(editFile.mock.calls[0][0].file.name).toBe(PDF);
        expect(dialog, 'the zone did not see the clicks').not.toHaveBeenCalled();
    });

    it('remove takes the file out without opening the file dialog', async () => {
        const {change, dialog} = await mountWithTwo();
        await fireEvent.click(rowButton(PDF, 'file-remove-btn'));
        await settle();
        expect(screen.queryByText(PDF)).toBeNull();
        expect(screen.getByText(IMAGE)).toBeInTheDocument();
        expect(change.mock.calls.at(-1)?.[0].files.map((f: File) => f.name)).toEqual([IMAGE]);
        expect(dialog).not.toHaveBeenCalled();
    });

    it('restore puts the original back without opening the file dialog', async () => {
        const {dialog, view} = await mountWithTwo();
        (view.component as unknown as {replaceFile: (index: number, file: File) => void}).replaceFile(0, new File(['edited'], 'portrait-edited.png', {type: 'image/png'}));
        await settle();
        const restore = rowButton('portrait-edited.png', 'file-restore-btn');
        await fireEvent.click(restore);
        await settle();
        expect(screen.getByText(IMAGE)).toBeInTheDocument();
        expect(screen.queryByTestId('file-restore-btn')).toBeNull();
        expect(dialog).not.toHaveBeenCalled();
    });

    it('B-FU1: Enter on a row button does not open the file dialog', async () => {
        const {dialog} = await mountWithTwo();
        for (const [name, testId] of [
            [IMAGE, 'file-edit-btn'],
            [PDF, 'file-edit-btn'],
            [PDF, 'file-remove-btn'],
        ]) {
            await fireEvent.keyDown(rowButton(name, testId), {key: 'Enter'});
        }
        expect(dialog, 'Enter on a row button reached the zone').not.toHaveBeenCalled();
    });
});

/**
 * A renamed (or cropped) file is listed with «Restore», which puts its original back. The mark is the file's own: it
 * moves with it, and leaves with it. Kept by the row's number, it stayed where the row had been — on another file,
 * which «Restore» then overwrote with someone else's original.
 */
describe('FileUploader — «Restore» belongs to the renamed file', () => {
    type Uploader = {replaceFile: (index: number, file: File) => void};

    const csv = (name: string) => new File([name], name, {type: 'text/csv'});

    async function mountList(names: string[], props: Record<string, unknown> = {}) {
        let listed: File[] = [];
        const view = render(FileUploader, {props: {multiple: true, onchange: ({files}: {files: File[]}) => (listed = files), ...props}});
        const uploader = view.component as unknown as Uploader;
        const pick = async (picked: string[]) => {
            await fireEvent.change(screen.getByTestId('file-input'), {target: {files: picked.map(csv)}});
            await settle();
        };
        const rename = async (index: number, to: string) => {
            uploader.replaceFile(index, csv(to));
            await settle();
        };
        const click = async (element: HTMLElement) => {
            await fireEvent.click(element);
            await settle();
        };
        await pick(names);
        return {
            pick,
            rename,
            remove: (row: number) => click(screen.getAllByTestId('file-remove-btn')[row]),
            restore: () => click(screen.getByTestId('file-restore-btn')),
            click,
            names: () => listed.map((file) => file.name),
        };
    }

    /** For each row named `name`, whether it offers «Restore». */
    const marks = (name: string) => screen.getAllByText(name).map((label) => label.parentElement!.querySelector('[data-testid="file-restore-btn"]') !== null);

    const restoreButtons = () => screen.queryAllByTestId('file-restore-btn').length;

    it('a file removed before the renamed one leaves the mark on the renamed one', async () => {
        const list = await mountList(['a.csv', 'b.csv', 'c.csv']);
        await list.rename(1, 'b-renamed.csv');

        await list.remove(0);

        expect(marks('b-renamed.csv')).toEqual([true]);
        expect(restoreButtons()).toBe(1);
        await list.restore();
        expect(list.names()).toEqual(['b.csv', 'c.csv']);
    });

    it('a file removed after the renamed one changes nothing for it', async () => {
        const list = await mountList(['a.csv', 'b.csv', 'c.csv']);
        await list.rename(0, 'a-renamed.csv');

        await list.remove(2);

        expect(marks('a-renamed.csv')).toEqual([true]);
        expect(restoreButtons()).toBe(1);
        await list.restore();
        expect(list.names()).toEqual(['a.csv', 'b.csv']);
    });

    it('the renamed file removed takes its mark with it', async () => {
        const list = await mountList(['a.csv', 'b.csv', 'c.csv']);
        await list.rename(1, 'b-renamed.csv');

        await list.remove(1);

        expect(restoreButtons()).toBe(0);
        expect(list.names()).toEqual(['a.csv', 'c.csv']);
    });

    it('«Clear» forgets the marks: what is picked next is new', async () => {
        const list = await mountList(['a.csv']);
        await list.rename(0, 'a-renamed.csv');

        await list.click(screen.getByTestId('file-clear'));
        await list.pick(['d.csv']);

        expect(restoreButtons()).toBe(0);
    });

    it('«Upload» forgets the marks: what is picked next is new', async () => {
        const list = await mountList(['a.csv'], {onupload: () => {}});
        await list.rename(0, 'a-renamed.csv');

        await list.click(screen.getByTestId('file-upload-submit'));
        await list.pick(['d.csv']);

        expect(restoreButtons()).toBe(0);
    });

    it('one file at a time: the file picked in place of a renamed one is new', async () => {
        const list = await mountList(['a.csv'], {multiple: false});
        await list.rename(0, 'a-renamed.csv');

        await list.pick(['d.csv']);

        expect(screen.getByText('d.csv')).toBeInTheDocument();
        expect(restoreButtons()).toBe(0);
    });

    it('renamed twice, «Restore» brings back the file as it was picked', async () => {
        const list = await mountList(['a.csv']);
        await list.rename(0, 'a-once.csv');
        await list.rename(0, 'a-twice.csv');

        await list.restore();

        expect(list.names()).toEqual(['a.csv']);
        expect(restoreButtons()).toBe(0);
    });

    it('the same file picked twice: each row has its own mark', async () => {
        const list = await mountList(['a.csv']);
        await list.pick(['a.csv']);
        await list.rename(1, 'a-renamed.csv');
        expect(marks('a.csv')).toEqual([false]);

        await list.remove(0);

        expect(marks('a-renamed.csv')).toEqual([true]);
        await list.restore();
        expect(list.names()).toEqual(['a.csv']);
    });

    it('one File listed twice: renaming one row marks that row alone', async () => {
        const list = await mountList([]);
        const twice = csv('a.csv');
        await fireEvent.change(screen.getByTestId('file-input'), {target: {files: [twice, twice]}});
        await settle();

        await list.rename(1, 'a-renamed.csv');

        expect(marks('a.csv')).toEqual([false]);
        expect(marks('a-renamed.csv')).toEqual([true]);
        await list.restore();
        expect(list.names()).toEqual(['a.csv', 'a.csv']);
        expect(restoreButtons()).toBe(0);
    });
});
