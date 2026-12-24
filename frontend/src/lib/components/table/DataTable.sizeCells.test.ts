// @vitest-environment jsdom
/**
 * DataTable — a `size` cell follows a language change: the number and the unit, in place.
 *
 * `formatBytes` reads the unit with a one-off `get()` unless it is handed the translator. The number's locale is
 * tracked and moves with the language at once, while the catalogue that carries the unit arrives later on the first
 * switch to a language: a cell that does not hand over `$t` keeps the previous language's unit («1,5 KB» in French).
 * Same trap as `ui/media/FileUploader.test.ts`; the expected texts come from Intl and the shipped catalogues.
 *
 * @module lib/components/table/DataTable.sizeCells.test
 */
import {afterEach, beforeAll, describe, expect, it} from 'vitest';
import {flushSync, tick} from 'svelte';
import {get} from 'svelte/store';
import {locale, waitLocale} from 'svelte-i18n';

import {cleanup, render, setupI18n} from '$test/component';
import enCatalogue from '$lib/i18n/en.json';
import frCatalogue from '$lib/i18n/fr.json';
import itCatalogue from '$lib/i18n/it.json';
import {currentLanguage} from '$lib/stores/app/language';
import DataTable from './DataTable.svelte';
import type {ColumnDef} from './types';

type UiLanguage = 'en' | 'it' | 'fr';

const CATALOGUES = {en: enCatalogue, it: itCatalogue, fr: frCatalogue};

/** 1.5 KB exactly: one decimal in every notation, no rounding involved. */
const SIZE_BYTES = 1536;

/** The size as the cell must write it in `lang`: the number from Intl, the unit from the catalogue of `lang`. */
function expectedSize(lang: UiLanguage): string {
    const number = new Intl.NumberFormat(lang, {minimumFractionDigits: 1, maximumFractionDigits: 1}).format(1.5);
    return `${number} ${CATALOGUES[lang].common.kilobytes}`;
}

type Row = {id: string; bytes: number};

function mount(): () => string | undefined {
    const {container} = render(DataTable, {
        data: [{id: 'r1', bytes: SIZE_BYTES}],
        columns: [{id: 'size', header: 'Size', type: 'size', cell: (row: Row) => ({type: 'size', bytes: row.bytes})}] as unknown as ColumnDef<unknown>[],
        getRowId: (row: unknown) => (row as Row).id,
        storageKey: 'sizeCellsTest',
        enableSelection: false,
        enablePagination: false,
    });
    return () => container.querySelector('tbody td[data-column-id="size"]')?.textContent?.trim();
}

/** Change the UI language as LanguageSelector does: the language moves at once, the catalogue follows when loaded. */
async function switchLanguage(lang: UiLanguage): Promise<void> {
    currentLanguage.set(lang);
    flushSync();
    await tick();
    await waitLocale(lang);
    flushSync();
    await tick();
    expect(get(locale), `control: the svelte-i18n locale is ${lang}`).toBe(lang);
}

// French and Italian are left to load at the switch: the late arrival of a catalogue is the subject.
beforeAll(async () => {
    await setupI18n();
    expect(CATALOGUES.fr.common.kilobytes, 'control: the French unit differs from the English one').not.toBe(CATALOGUES.en.common.kilobytes);
});

afterEach(async () => {
    cleanup();
    // The language is module-level state.
    await switchLanguage('en');
});

describe('DataTable size cells and the interface language', () => {
    it('redraws number and unit in place, on a first switch to a language and on the next one', async () => {
        const shown = mount();
        expect(shown(), 'en, at mount').toBe(expectedSize('en'));

        await switchLanguage('fr');
        expect(shown(), 'en → fr, French loading at the switch').toBe(expectedSize('fr'));

        await switchLanguage('it');
        expect(shown(), 'fr → it').toBe(expectedSize('it'));
    });
});
