// @vitest-environment jsdom
/**
 * ProfileMapBars — one change of a distribution as bars (87 B3, B-3, B-4): only the entries that moved, the largest
 * move first, ten at first and then «mostra altre N», the entries that did not move counted under the legend.
 *
 * Pinned on the bars' `data-*` (percent text) and the counts on the root, never on a translated text.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
vi.mock('$lib/stores/reference/countryStore', () => ({ensureCountriesLoaded: vi.fn(async () => undefined), getCountryInfo: (iso3: string) => ({iso3, name: iso3, flag_emoji: ''})}));
vi.mock('$lib/stores/reference/sectorStore', () => ({ensureSectorsLoaded: vi.fn(async () => undefined), getSectorEmoji: () => ''}));

import {cleanup, fireEvent, render, screen, setupI18n} from '$test/component';
import ProfileMapBars from './ProfileMapBars.svelte';

import type {ProfileVoice} from './profileStore';

type MapVoice = Pick<ProfileVoice, 'key' | 'map_keys'>;
const GEOGRAPHY = {key: 'geography', map_keys: 'country'} as MapVoice;
const keys = () => [...screen.getByTestId('profile-map-bars').querySelectorAll<HTMLElement>('[data-delta]')].map((bar) => bar.dataset.testid?.replace('profile-map-bars-bar-', ''));

beforeAll(async () => {
    await setupI18n('en');
});

afterEach(() => cleanup());

describe('ProfileMapBars', () => {
    it('draws only the entries that moved, the largest move first, with their weights and the difference', () => {
        render(ProfileMapBars, {props: {voice: GEOGRAPHY, previous: {CHN: '0.312', IND: '0.244', TWN: '0.236', THA: '0.208'}, value: {CHN: '0.304', IND: '0.231', TWN: '0.257', THA: '0.208'}}});
        expect(keys()).toEqual(['TWN', 'IND', 'CHN']);
        expect(screen.getByTestId('profile-map-bars-bar-TWN').dataset).toMatchObject({before: '23.6', after: '25.7', delta: '2.1'});
        expect(screen.getByTestId('profile-map-bars')).toHaveAttribute('data-unchanged', '1');
        expect(screen.getByTestId('profile-map-bars-unchanged')).toBeInTheDocument();
    });

    it('ten bars at first, then the rest on «show more»', async () => {
        const before = Object.fromEntries(Array.from({length: 13}, (_, index) => [`C${String(index).padStart(2, '0')}`, '0.05']));
        const after = Object.fromEntries(Array.from({length: 13}, (_, index) => [`C${String(index).padStart(2, '0')}`, String((5 + index + 1) / 100)]));
        render(ProfileMapBars, {props: {voice: GEOGRAPHY, previous: before, value: after}});
        const root = screen.getByTestId('profile-map-bars');
        expect(root).toHaveAttribute('data-shown', '10');
        expect(root).toHaveAttribute('data-hidden', '3');
        expect(keys()[0], 'the largest move first').toBe('C12');
        await fireEvent.click(screen.getByTestId('profile-map-bars-more'));
        expect(root).toHaveAttribute('data-shown', '13');
        expect(screen.queryByTestId('profile-map-bars-more')).toBeNull();
    });

    it('the first value: every entry comes in, nothing before', () => {
        render(ProfileMapBars, {props: {voice: {key: 'sector', map_keys: 'sector'} as MapVoice, previous: null, value: {Technology: '0.7', Energy: '0.3'}}});
        expect(keys()).toEqual(['Technology', 'Energy']);
        expect(screen.getByTestId('profile-map-bars-bar-Energy').dataset).toMatchObject({before: '', after: '30'});
        expect(screen.queryByTestId('profile-map-bars-unchanged')).toBeNull();
    });
});
