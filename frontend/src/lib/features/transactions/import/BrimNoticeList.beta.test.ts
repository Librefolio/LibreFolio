// @vitest-environment jsdom
/**
 * BrimNoticeList — the beta importer's help under a skipped-row notice (Vitest + jsdom).
 *
 * A plugin in beta marks the notice that skips a row with `context.beta === true` (with `report_issue: true`). The
 * contract: inside that notice's own `brim-notice` item the list renders, instead of the plain «open an issue» link,
 *   - the beta sentences (`brim-notice-beta`): `importWizard.betaImporter.help` and `importWizard.betaImporter.totals`;
 *   - one link `brim-notice-beta-issue`, new tab, `noopener noreferrer`, worded by `importWizard.fixStep.reportIssueLink`,
 *     to the project's new-issue page with `template=beta_importer_problem.yml`, `broker=<plugin code>` and
 *     `notice-code=<notice code>`, in that order. Without a plugin code the `broker` parameter is left out (the issue form
 *     asks for it). Nothing else is ever in the address: no row, no count, no value of the file.
 * Without `beta === true` (false, the string `"true"`, 1, no key) the plain link of `report_issue` stays, and no sentence.
 *
 * The plugin code comes from the file the notice belongs to: the list asks `pluginCodeOf(notice)`.
 *
 * Nothing here asserts translated words: the sentences are compared with `$t(key)` after a control that the catalogue has
 * the key. Notices use codes no catalogue names (`probe_*`): each shows its own `message`, the needle the test finds it by.
 *
 * Registered in `scripts/test_runner/_frontend_transaction.py`, next to `BrimNoticeList.test.ts`.
 */
import {beforeAll, describe, expect, it} from 'vitest';
import {get} from 'svelte/store';
import {render, screen, setupI18n, within} from '$test/component';
import {t} from '$lib/i18n';
import type {BrimNotice} from '$lib/types';
import BrimNoticeList from './BrimNoticeList.svelte';

const ISSUE = 'https://github.com/Librefolio/LibreFolio/issues/new';
const TEMPLATE = 'template=beta_importer_problem.yml';

function notice(code: string, context: BrimNotice['context']): BrimNotice {
    return {severity: 'warning', code, message: `NEEDLE-${code}`, evidence: [], context};
}

function itemOf(code: string): HTMLElement {
    const needle = `NEEDLE-${code}`;
    const item = screen.getAllByTestId('brim-notice').find((li) => within(li).getByTestId('brim-notice-message').textContent?.includes(needle));
    if (!item) throw new Error(`no brim-notice item shows the message ${needle}`);
    return item;
}

beforeAll(async () => {
    await setupI18n();
});

describe('BrimNoticeList — beta importer help', () => {
    it('shows the beta sentences and the beta link, and not the plain link', () => {
        const translate = get(t);
        for (const key of ['importWizard.betaImporter.help', 'importWizard.betaImporter.totals', 'importWizard.fixStep.reportIssueLink']) {
            expect(translate(key), `control: the catalogue has ${key}`).not.toBe(key);
        }
        render(BrimNoticeList, {notices: [notice('probe_skip', {count: 3, report_issue: true, beta: true})], pluginCodeOf: () => 'probe_plugin'});

        const item = itemOf('probe_skip');
        const beta = within(item).getByTestId('brim-notice-beta');
        expect(beta.textContent).toContain(translate('importWizard.betaImporter.help'));
        expect(beta.textContent).toContain(translate('importWizard.betaImporter.totals'));
        const link = within(item).getByTestId('brim-notice-beta-issue');
        expect(link.textContent?.trim()).toBe(translate('importWizard.fixStep.reportIssueLink'));
        expect(link.getAttribute('target')).toBe('_blank');
        expect(link.getAttribute('rel')).toMatch(/noopener/);
        expect(link.getAttribute('rel')).toMatch(/noreferrer/);
        expect(within(item).queryByTestId('brim-notice-report-issue')).toBeNull();
    });

    it('points to the beta issue form with the plugin and the notice code, in this order, and nothing else', () => {
        render(BrimNoticeList, {notices: [notice('probe_skip', {count: 987654, report_issue: true, beta: true})], pluginCodeOf: () => 'probe_plugin'});

        const href = within(itemOf('probe_skip')).getByTestId('brim-notice-beta-issue').getAttribute('href');
        expect(href).toBe(`${ISSUE}?${TEMPLATE}&broker=probe_plugin&notice-code=probe_skip`);
        expect(href).not.toContain('987654');
    });

    it('leaves the broker out when the notice has no plugin', () => {
        render(BrimNoticeList, {notices: [notice('probe_skip', {report_issue: true, beta: true})]});

        const href = within(itemOf('probe_skip')).getByTestId('brim-notice-beta-issue').getAttribute('href');
        expect(href).toBe(`${ISSUE}?${TEMPLATE}&notice-code=probe_skip`);
    });

    it.each([
        ['null', null],
        ['undefined', undefined],
        ['empty', ''],
    ])('leaves the broker out when the plugin code is %s', (_label, code) => {
        render(BrimNoticeList, {notices: [notice('probe_skip', {report_issue: true, beta: true})], pluginCodeOf: () => code});

        expect(within(itemOf('probe_skip')).getByTestId('brim-notice-beta-issue').getAttribute('href')).not.toContain('broker=');
    });

    it('asks the plugin of each notice: two files, two plugins', () => {
        const first = notice('probe_one', {report_issue: true, beta: true});
        const second = notice('probe_two', {report_issue: true, beta: true});
        render(BrimNoticeList, {notices: [first, second], pluginCodeOf: (n: BrimNotice) => (n === first ? 'plugin_a' : 'plugin_b')});

        expect(within(itemOf('probe_one')).getByTestId('brim-notice-beta-issue').getAttribute('href')).toContain('broker=plugin_a&');
        expect(within(itemOf('probe_two')).getByTestId('brim-notice-beta-issue').getAttribute('href')).toContain('broker=plugin_b&');
    });

    it('writes the codes as a safe query: nothing in them can add a parameter', () => {
        render(BrimNoticeList, {notices: [notice('probe&x=1#z', {report_issue: true, beta: true})], pluginCodeOf: () => 'a&b=c d'});

        const url = new URL(within(screen.getAllByTestId('brim-notice')[0]).getByTestId('brim-notice-beta-issue').getAttribute('href')!);
        expect([...url.searchParams.keys()]).toEqual(['template', 'broker', 'notice-code']);
        expect(url.searchParams.get('broker')).toBe('a&b=c d');
        expect(url.searchParams.get('notice-code')).toBe('probe&x=1#z');
        expect(url.hash).toBe('');
    });

    it.each([
        ['false', false],
        ['the string "true"', 'true'],
        ['the number 1', 1],
        ['null', null],
    ])('keeps the plain link and no beta sentence when beta is %s', (_label, beta) => {
        render(BrimNoticeList, {notices: [notice('probe_plain', {report_issue: true, beta})], pluginCodeOf: () => 'probe_plugin'});

        const item = itemOf('probe_plain');
        expect(within(item).getByTestId('brim-notice-report-issue').getAttribute('href')).toBe(ISSUE);
        expect(within(item).queryByTestId('brim-notice-beta')).toBeNull();
        expect(within(item).queryByTestId('brim-notice-beta-issue')).toBeNull();
    });

    it('shows no beta help on a notice without the flag, whatever its plugin', () => {
        render(BrimNoticeList, {notices: [notice('probe_none', {count: 1})], pluginCodeOf: () => 'probe_plugin'});

        const item = itemOf('probe_none');
        expect(within(item).queryByTestId('brim-notice-beta')).toBeNull();
        expect(within(item).queryByTestId('brim-notice-report-issue')).toBeNull();
    });
});
