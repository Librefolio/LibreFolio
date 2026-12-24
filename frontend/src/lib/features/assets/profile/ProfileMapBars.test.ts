// @vitest-environment jsdom
/**
 * ProfileMapBars — one change of a distribution as bars (87 B3, B-3, B-4): only the entries that moved, the largest
 * move first, ten at first and then «mostra altre N», the entries that did not move counted under the legend.
 *
 * Pinned on the bars' `data-*` (percent text) and the counts on the root, never on a translated text.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {get} from 'svelte/store';
vi.mock('$lib/stores/reference/countryStore', () => ({ensureCountriesLoaded: vi.fn(async () => undefined), getCountryInfo: (iso3: string) => ({iso3, name: iso3, flag_emoji: ''})}));
vi.mock('$lib/stores/reference/sectorStore', () => ({ensureSectorsLoaded: vi.fn(async () => undefined), getSectorEmoji: () => ''}));

import {cleanup, fireEvent, render, screen, setupI18n} from '$test/component';
import {_} from '$lib/i18n';
import ProfileMapBars from './ProfileMapBars.svelte';
import {countryColors} from '$lib/theme/chartCategories';
import {shadePoles} from '$lib/theme/chartShades';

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
        render(ProfileMapBars, {props: {voice: GEOGRAPHY, previous: {CHN: '0.312', IND: '0.244', TWN: '0.236', THA: '0.208'}, value: {CHN: '0.304', IND: '0.231', TWN: '0.257', THA: '0.208'}, colorOrder: ['CHN', 'IND', 'TWN', 'THA']}});
        expect(keys()).toEqual(['TWN', 'IND', 'CHN']);
        expect(screen.getByTestId('profile-map-bars-bar-TWN').dataset).toMatchObject({before: '23.6', after: '25.7', delta: '2.1'});
        expect(screen.getByTestId('profile-map-bars')).toHaveAttribute('data-unchanged', '1');
        expect(screen.getByTestId('profile-map-bars-unchanged')).toBeInTheDocument();
    });

    it('ten bars at first, then the rest on «show more»', async () => {
        const before = Object.fromEntries(Array.from({length: 13}, (_, index) => [`C${String(index).padStart(2, '0')}`, '0.05']));
        const after = Object.fromEntries(Array.from({length: 13}, (_, index) => [`C${String(index).padStart(2, '0')}`, String((5 + index + 1) / 100)]));
        render(ProfileMapBars, {props: {voice: GEOGRAPHY, previous: before, value: after, colorOrder: Object.keys(after)}});
        const root = screen.getByTestId('profile-map-bars');
        expect(root).toHaveAttribute('data-shown', '10');
        expect(root).toHaveAttribute('data-hidden', '3');
        expect(keys()[0], 'the largest move first').toBe('C12');
        await fireEvent.click(screen.getByTestId('profile-map-bars-more'));
        expect(root).toHaveAttribute('data-shown', '13');
        expect(screen.queryByTestId('profile-map-bars-more')).toBeNull();
    });

    it('the first value: every entry comes in, nothing before', () => {
        render(ProfileMapBars, {props: {voice: {key: 'sector', map_keys: 'sector'} as MapVoice, previous: null, value: {Technology: '0.7', Energy: '0.3'}, colorOrder: []}});
        expect(keys()).toEqual(['Technology', 'Energy']);
        expect(screen.getByTestId('profile-map-bars-bar-Energy').dataset).toMatchObject({before: '', after: '30'});
        expect(screen.queryByTestId('profile-map-bars-unchanged')).toBeNull();
    });

    it("a country wears the colour of its place in the order handed in — the whole history's, the same as «Area» — not of its rank in the value after (87 B3b)", () => {
        // After the change CHN weighs most; over the history IND does, and the order says so.
        const order = ['IND', 'CHN'];
        render(ProfileMapBars, {props: {voice: GEOGRAPHY, previous: {IND: '0.7', CHN: '0.3'}, value: {IND: '0.45', CHN: '0.55'}, colorOrder: order}});
        const root = screen.getByTestId('profile-map-bars');
        // Ranks under fourteen take no shade: the poles do not change the colours compared here.
        const colours = countryColors(order, false, shadePoles(false, '#ffffff'), root);
        expect(screen.getByTestId('profile-map-bars-bar-IND')).toHaveAttribute('data-color', colours.get('IND'));
        expect(screen.getByTestId('profile-map-bars-bar-CHN')).toHaveAttribute('data-color', colours.get('CHN'));
    });

    it('an entry the order lacks (gone before the history read) still takes a colour after the others', () => {
        render(ProfileMapBars, {props: {voice: GEOGRAPHY, previous: {USA: '0.5', DEU: '0.5'}, value: {USA: '0.6', GBR: '0.4'}, colorOrder: ['USA', 'GBR']}});
        const colours = countryColors(['USA', 'GBR', 'DEU'], false, shadePoles(false, '#ffffff'), screen.getByTestId('profile-map-bars'));
        expect(screen.getByTestId('profile-map-bars-bar-DEU')).toHaveAttribute('data-color', colours.get('DEU'));
    });
});

describe('ProfileMapBars — the arrow says the direction, the difference has no sign (FM-1b)', () => {
    it('a weight that rose and one that fell read the same difference, each with its direction in words', () => {
        render(ProfileMapBars, {props: {voice: GEOGRAPHY, previous: {USA: '0.5', DEU: '0.5'}, value: {USA: '0.55', DEU: '0.45'}, colorOrder: ['USA', 'DEU']}});
        for (const [key, direction, word] of [
            ['USA', 'up', 'trend.up'],
            ['DEU', 'down', 'trend.down'],
        ]) {
            const bar = screen.getByTestId(`profile-map-bars-bar-${key}`);
            const shown = bar.querySelector<HTMLElement>('[data-direction]');
            expect(shown, `${key} publishes its direction`).toHaveAttribute('data-direction', direction);
            expect((shown?.textContent ?? '').trim()).toBe('5');
            expect((bar.textContent ?? '').replace(/\s+/g, ' ')).toContain(`5 ${get(_)(word)}`);
        }
    });

    it('a weight that moved less than the two decimals shown reads 0, with no arrow and no word', () => {
        render(ProfileMapBars, {props: {voice: GEOGRAPHY, previous: {USA: '0.5', DEU: '0.5'}, value: {USA: '0.50001', DEU: '0.49999'}, colorOrder: ['USA', 'DEU']}});
        for (const key of ['USA', 'DEU']) {
            const bar = screen.getByTestId(`profile-map-bars-bar-${key}`);
            const shown = bar.querySelector<HTMLElement>('[data-direction]');
            expect(shown).toHaveAttribute('data-direction', 'flat');
            expect((shown?.textContent ?? '').trim()).toBe('0');
            expect(shown?.querySelector('svg')).toBeNull();
            for (const word of ['trend.up', 'trend.down']) expect(bar.textContent).not.toContain(get(_)(word));
        }
    });
});
