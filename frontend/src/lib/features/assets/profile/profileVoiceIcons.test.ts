/**
 * profileVoiceIcons (87 B1, D-17): the one list of the profile voices' icons, read by every place that names a voice.
 *
 * Pinned against the two lists a voice must be in anyway, the backend catalogue (`catalogue.py`, `_voice("key", …)`) and
 * the English labels (`assets.profile.voices.*`):
 * - every voice has an icon, and the list holds no voice that is gone;
 * - no two voices share an icon: a voice is recognised at a glance;
 * - a key the list does not know (a voice added by a newer backend) still gets an icon, the fallback, never nothing.
 */
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {describe, expect, it} from 'vitest';
import {FALLBACK_VOICE_ICON, PROFILE_VOICE_ICONS, profileVoiceIcon} from './profileVoiceIcons';

const here = (path: string) => fileURLToPath(new URL(path, import.meta.url));
const CATALOGUE_KEYS = [...readFileSync(here('../../../../../../backend/app/services/assets/profile/catalogue.py'), 'utf8').matchAll(/_voice\(\s*"([a-z0-9_]+)"/g)].map((match) => match[1]);
const LABEL_KEYS = Object.keys((JSON.parse(readFileSync(here('./i18n/en.json'), 'utf8')) as {assets: {profile: {voices: Record<string, string>}}}).assets.profile.voices);

describe('profileVoiceIcons', () => {
    it('reads the backend catalogue (positive control: the scan finds the voices)', () => {
        expect(CATALOGUE_KEYS.length).toBeGreaterThan(30);
        expect(CATALOGUE_KEYS).toContain('ter');
        expect(new Set(CATALOGUE_KEYS)).toEqual(new Set(LABEL_KEYS));
    });

    it('gives every voice of the catalogue an icon, and holds no voice that is gone', () => {
        expect(Object.keys(PROFILE_VOICE_ICONS).sort()).toEqual([...CATALOGUE_KEYS].sort());
    });

    it('gives no two voices the same icon, and never the fallback to a known voice', () => {
        const icons = Object.values(PROFILE_VOICE_ICONS);
        expect(new Set(icons).size).toBe(icons.length);
        expect(icons).not.toContain(FALLBACK_VOICE_ICON);
    });

    it('answers a voice it does not know with the fallback', () => {
        expect(profileVoiceIcon('ter')).toBe(PROFILE_VOICE_ICONS.ter);
        expect(profileVoiceIcon('a_voice_of_tomorrow')).toBe(FALLBACK_VOICE_ICON);
    });
});
