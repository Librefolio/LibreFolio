// @vitest-environment jsdom
/**
 * PersonalDataExport — «Download my data» in Profile (release 1.5, lot PV-X1).
 *
 * The contract under test:
 *   - nothing is asked of the server before a press;
 *   - a press reads the status, then follows ONE plain link to the export (`download`, no name: the server gives it) and
 *     publishes `settings.profile.data.started`; the ZIP is never read by the page;
 *   - refused, no link is followed: `personal-data-export-refused` says why, with the wait in minutes rounded up, and the
 *     next press clears it;
 *   - a status that cannot be read is `settings.profile.data.failed`, an error toast, and the button works again;
 *   - while the status is read the button is busy and a second press asks nothing;
 *   - every key it reads is a sentence in the four catalogues.
 *
 * Mocks: the identity translator, the generated client, `notify`. No assertion reads a translated text.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {readable} from 'svelte/store';
import {cleanup, fireEvent, render, screen, waitFor} from '$test/component';
import en from '$lib/i18n/en.json';
import itCatalogue from '$lib/i18n/it.json';
import fr from '$lib/i18n/fr.json';
import es from '$lib/i18n/es.json';

vi.mock('$lib/i18n', () => ({_: readable((key: string) => key)}));

const status = vi.fn();
vi.mock('$lib/api', () => ({zodiosApi: {get_my_data_export_status_api_v1_my_data_export_status_get: (...args: unknown[]) => status(...args)}}));

const notify = vi.fn();
vi.mock('$lib/stores/app/notify.svelte', () => ({notify: (...args: unknown[]) => notify(...args)}));

import PersonalDataExport from './PersonalDataExport.svelte';

const AVAILABLE = {available: true, retry_after: 0, reason: null};
const followed: {href: string | null; download: string | null}[] = [];

beforeEach(() => {
    followed.length = 0;
    vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (this: HTMLAnchorElement) {
        followed.push({href: this.getAttribute('href'), download: this.getAttribute('download')});
    });
});

afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
    status.mockReset();
    notify.mockReset();
});

const button = () => screen.getByTestId('personal-data-export-button');
const events = () => notify.mock.calls.map(([event]) => event.name);

describe('PersonalDataExport', () => {
    it('PDE-01 asks nothing until pressed, then follows one plain link', async () => {
        status.mockResolvedValue(AVAILABLE);
        render(PersonalDataExport);
        expect(status).not.toHaveBeenCalled();

        await fireEvent.click(button());

        await waitFor(() => expect(events()).toEqual(['settings.profile.data.started']));
        expect(followed).toEqual([{href: '/api/v1/my-data/export', download: ''}]);
        expect(document.querySelector('a[download]')).toBeNull();
        expect(screen.queryByTestId('personal-data-export-refused')).toBeNull();
    });

    it.each([
        ['running', 30, 1],
        ['recent', 299, 5],
        ['recent', 60, 1],
    ])('PDE-02 refused (%s, %i s): no link, the reason and %i min; the next press clears it', async (reason, retry_after, minutes) => {
        status.mockResolvedValueOnce({available: false, retry_after, reason}).mockResolvedValueOnce(AVAILABLE);
        render(PersonalDataExport);

        await fireEvent.click(button());
        const said = await screen.findByTestId('personal-data-export-refused');
        expect(said.dataset.minutes).toBe(String(minutes));
        expect(said).toHaveTextContent(`settings.myData.${reason}`);
        expect(screen.getByTestId('personal-data-export').dataset.refused).toBe(reason);
        expect(followed).toEqual([]);

        await waitFor(() => expect(button()).toBeEnabled());
        await fireEvent.click(button());
        await waitFor(() => expect(followed).toHaveLength(1));
        expect(screen.queryByTestId('personal-data-export-refused')).toBeNull();
    });

    it('PDE-03 a status that cannot be read: an error toast, no link, and the button works again', async () => {
        vi.spyOn(console, 'error').mockImplementation(() => undefined);
        status.mockRejectedValueOnce(new Error('offline'));
        render(PersonalDataExport);

        await fireEvent.click(button());

        await waitFor(() => expect(events()).toEqual(['settings.profile.data.failed']));
        expect(notify.mock.calls[0][0].toast.variant).toBe('error');
        expect(followed).toEqual([]);
        await waitFor(() => expect(button()).toBeEnabled());
    });

    it('PDE-04 busy while it asks: a second press asks nothing', async () => {
        let answer!: (value: typeof AVAILABLE) => void;
        status.mockReturnValue(new Promise((resolve) => (answer = resolve)));
        render(PersonalDataExport);

        await fireEvent.click(button());
        await waitFor(() => expect(button()).toHaveAttribute('aria-busy', 'true'));
        await fireEvent.click(button());
        answer(AVAILABLE);

        await waitFor(() => expect(followed).toHaveLength(1));
        expect(status).toHaveBeenCalledTimes(1);
    });

    it('PDE-05 every key of settings.myData is a sentence in the four catalogues', () => {
        for (const catalogue of [en, itCatalogue, fr, es]) {
            const section = (catalogue as {settings: {myData?: Record<string, string>}}).settings.myData ?? {};
            for (const key of ['title', 'description', 'action', 'started', 'running', 'recent', 'failed']) {
                expect(section[key]?.trim(), `settings.myData.${key}`).toBeTruthy();
            }
            expect(section.recent).toContain('{minutes}');
        }
    });
});
