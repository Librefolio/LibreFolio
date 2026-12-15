// @vitest-environment jsdom
/**
 * BrimEvidenceTable — the title and the columns a plugin built are worded by code (IP-10, L10c). Component test
 * (Vitest + jsdom).
 *
 * The rule: the columns of the user's file are never translated (they are the names in his own export); a title or a
 * column the plugin itself wrote (a balance, a count) carries a stable code, `title_code` and `header_codes`, and the
 * wizard shows `importWizard.evidenceTitles.<code>` / `importWizard.evidenceColumns.<code>` when the key exists, the plugin's
 * own text otherwise. `header_codes` is empty, or as long as `headers` with `""` for a column of the file.
 *
 * Three cases, each on its own: a code with a key (the catalogue's words), a code without a key (the raw text), no code
 * (the raw text, as it is today). A mixed table keeps its file column raw. The words come from the catalogue the app
 * registers (`setupI18n`), compared with `$t(key)` after a control that the key exists: nothing here freezes a translation.
 *
 * Registered in `scripts/test_runner/_frontend_transaction.py`, in the Vitest list of `front_tx_unit`.
 */
import {beforeAll, describe, expect, it} from 'vitest';
import {get} from 'svelte/store';
import {render, screen, setupI18n, within} from '$test/component';
import {t} from '$lib/i18n';
import type {BrimEvidence} from '$lib/types';
import BrimEvidenceTable from './BrimEvidenceTable.svelte';

const TITLE_KEY = 'importWizard.evidenceTitles.bank_balance';
const SOURCE_KEY = 'importWizard.evidenceColumns.source';
const BALANCE_KEY = 'importWizard.evidenceColumns.balance';

/** An evidence block as the backend sends it, with the two new optional fields written beside the typed ones. */
function evidence(extra: Record<string, unknown>): BrimEvidence {
    return {title: 'RAW-TITLE', headers: ['RAW-A', 'RAW-B'], rows: [['1', '2']], row_numbers: [3], comment: null, ...extra} as unknown as BrimEvidence;
}

const titleText = () => screen.getByTestId('brim-evidence-title').textContent?.trim();
const headerTexts = () =>
    within(screen.getByRole('table'))
        .getAllByRole('columnheader')
        .map((cell) => cell.textContent?.trim());

beforeAll(async () => {
    await setupI18n();
});

describe('BrimEvidenceTable — a built title and its columns, worded by code', () => {
    it('Control: the catalogue has the keys the cases below read', () => {
        for (const key of [TITLE_KEY, SOURCE_KEY, BALANCE_KEY]) expect(get(t)(key), key).not.toBe(key);
    });

    it('a code with a key: the title and the columns are the catalogue’s words', () => {
        render(BrimEvidenceTable, {evidence: evidence({title_code: 'bank_balance', header_codes: ['source', 'balance']})});

        expect(titleText()).toBe(get(t)(TITLE_KEY));
        expect(headerTexts()).toEqual(['#', get(t)(SOURCE_KEY), get(t)(BALANCE_KEY)]);
    });

    it('a code with no key: the plugin’s own text, as written', () => {
        render(BrimEvidenceTable, {evidence: evidence({title_code: 'probe_no_such_title', header_codes: ['probe_no_such_column', 'probe_other']})});

        expect(titleText()).toBe('RAW-TITLE');
        expect(headerTexts()).toEqual(['#', 'RAW-A', 'RAW-B']);
    });

    it('no code at all: the text as it is today', () => {
        render(BrimEvidenceTable, {evidence: evidence({})});

        expect(titleText()).toBe('RAW-TITLE');
        expect(headerTexts()).toEqual(['#', 'RAW-A', 'RAW-B']);
    });

    it('a mixed table: the column of the file (code "") stays raw, the built one is worded', () => {
        render(BrimEvidenceTable, {evidence: evidence({header_codes: ['', 'balance']})});

        expect(headerTexts()).toEqual(['#', 'RAW-A', get(t)(BALANCE_KEY)]);
    });

    it('a header_codes list of the wrong length is ignored: every column stays raw', () => {
        render(BrimEvidenceTable, {evidence: evidence({header_codes: ['source']})});

        expect(headerTexts()).toEqual(['#', 'RAW-A', 'RAW-B']);
    });

    it('the collapsible head worded by code too', () => {
        render(BrimEvidenceTable, {evidence: evidence({title_code: 'bank_balance'}), collapsible: true});

        expect(screen.getByText(get(t)(TITLE_KEY))).toBeTruthy();
    });
});
