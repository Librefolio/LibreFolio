/** demoChoices: the few writes the demo accepts, kept in the page. The recorded answers are invented. */
import {describe, expect, it} from 'vitest';
import {createKeptChoices} from './demoChoices';

const PREFERENCES = '/api/v1/settings/user';
const GUIDES = '/api/v1/settings/onboarding';
const VISITOR = '/api/v1/auth/me';
const SEEN = '/api/v1/auth/whats-new/seen';

const step = (step_id: string) => ({step_id, status: 'pending', version: 1, current_version: 2, update_available: true});
const TOUR = {flow: 'intro_tour', status: 'pending', version: 1, current_version: 3, update_available: true};
const IMPORT = {flow: 'import_guide', status: 'pending', version: 1, current_version: 2, update_available: true, steps: [step('upload'), step('review')]};
const RECORDED: Record<string, unknown> = {
    [PREFERENCES]: {language: 'en', base_currency: 'EUR', ui_preferences: {theme: 'light'}},
    [GUIDES]: {flows: [TOUR, IMPORT]},
    [VISITOR]: {user: {id: 1, username: 'Demo', whats_new: {since: null, release: '1.5.0'}}},
};
const page = (recorded = RECORDED, language?: string) => {
    const choices = createKeptChoices(async (path) => recorded[path], language);
    return {...choices, now: (path: string) => choices.read(path, RECORDED[path])};
};

describe('the preferences', () => {
    it('are answered whole and stay for the next read', async () => {
        const {write, now} = page();
        const after = {language: 'it', base_currency: 'EUR', ui_preferences: {theme: 'dark'}};
        expect(await write('PUT', PREFERENCES, {language: 'it', ui_preferences: {theme: 'dark'}})).toEqual({body: after});
        expect(now(PREFERENCES)).toEqual(after);
    });

    it('are joined key by key, as the backend does: a key left out stays, a null one goes, a null field is not a change', async () => {
        const {write, now} = page();
        const ui = async (ui_preferences: Record<string, unknown>) => ((await write('PUT', PREFERENCES, {ui_preferences, language: null}))?.body as {ui_preferences: unknown}).ui_preferences;
        expect(await ui({chart: 'line'})).toEqual({theme: 'light', chart: 'line'});
        expect(await ui({theme: null})).toEqual({chart: 'line'});
        expect(now(PREFERENCES)).toEqual({language: 'en', base_currency: 'EUR', ui_preferences: {chart: 'line'}});
        // Only the picture is taken away by a null.
        expect((await write('PUT', PREFERENCES, {avatar_url: null}))?.body).toMatchObject({avatar_url: null, language: 'en'});
    });
});

describe('the language', () => {
    it('is the one the demo opened in, until the visitor saves another', async () => {
        const {write, now} = page(RECORDED, 'it');
        expect(now(PREFERENCES)).toEqual({...(RECORDED[PREFERENCES] as object), language: 'it'});
        expect((await write('PUT', PREFERENCES, {ui_preferences: {theme: 'dark'}}))?.body).toMatchObject({language: 'it'});
        expect((await write('PUT', PREFERENCES, {language: 'fr'}))?.body).toMatchObject({language: 'fr'});
        expect(now(PREFERENCES)).toMatchObject({language: 'fr'});
    });
});

describe('a guide', () => {
    it.each([
        ['complete', 'completed'],
        ['skip', 'skipped'],
    ])('%s: its answer and the next list say %s, at the version of today', async (verb, status) => {
        const {write, now} = page();
        const done = {...TOUR, status, version: 3, update_available: false};
        expect(await write('POST', `${GUIDES}/intro_tour/${verb}`, {expected_version: 3})).toEqual({body: done});
        expect(now(GUIDES)).toEqual({flows: [done, IMPORT]});
    });

    it('one step at a time, the ones before it kept', async () => {
        const {write, now} = page();
        const done = (step_id: string, status: string) => ({...step(step_id), status, version: 2, update_available: false});
        await write('POST', `${GUIDES}/import_guide/steps/upload/complete`, {expected_version: 2});
        const after = {...IMPORT, steps: [done('upload', 'completed'), done('review', 'skipped')]};
        expect(await write('POST', `${GUIDES}/import_guide/steps/review/skip`, {expected_version: 2})).toEqual({body: after});
        expect(now(GUIDES)).toEqual({flows: [TOUR, after]});
    });

    it('that nobody recorded is not accepted', async () => {
        expect(await page().write('POST', `${GUIDES}/unknown_guide/complete`, {})).toBeNull();
        expect(await page({}).write('POST', `${GUIDES}/intro_tour/complete`, {})).toBeNull();
    });
});

it('the news, once read, are not offered again', async () => {
    const {write, now} = page();
    expect(now(VISITOR)).toBe(RECORDED[VISITOR]);
    expect(await write('POST', SEEN, null)).toEqual({body: null});
    expect(now(VISITOR)).toEqual({user: {id: 1, username: 'Demo', whats_new: null}});
});

it.each([
    ['POST', PREFERENCES],
    ['PUT', `${GUIDES}/intro_tour/complete`],
    ['POST', `${GUIDES}/intro_tour/reset`],
    ['POST', `${GUIDES}/intro_tour/complete/again`],
    ['DELETE', SEEN],
    ['PUT', '/api/v1/settings/global'],
    ['POST', '/api/v1/auth/logout'],
])('%s %s is not in the list', async (method, path) => {
    expect(await page().write(method, path, {})).toBeNull();
});

it('leaves any other answer as it is', async () => {
    const {write, read} = page();
    await write('PUT', PREFERENCES, {language: 'it'});
    const brokers = [{id: 1}];
    expect(read('/api/v1/brokers', brokers)).toBe(brokers);
});
