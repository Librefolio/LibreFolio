/**
 * profileChanges — one change of the asset profile as the tables show it (plan 68, E6a; 87, A3): its kind, the value
 * before, the value after, and the note the two values do not say.
 *
 * The kind is a pure function of the change (`FAProfileChange`) and its voice; the tests assert the kind, the two values
 * and what the translation is handed, never a translated text.
 */
import {describe, expect, it} from 'vitest';
import type {ProfileVoice} from './profileStore';
import {changeKind, changeParts, type ProfileChange} from './profileChanges';

function voice(key: string, shape: string, extra: Partial<ProfileVoice> = {}): ProfileVoice {
    return {key, shape, groups: ['other'], volatile: false, ...extra} as unknown as ProfileVoice;
}

const TER = voice('ter', 'percentage');
const YIELD = voice('yield_gross', 'percentage', {volatile: true});
const DESCRIPTION = voice('description', 'text');
const GEOGRAPHY = voice('geography', 'map', {map_keys: 'country'});

function change(fields: Partial<ProfileChange>): ProfileChange {
    return {
        id: 1,
        key: 'ter',
        value: '0.0014',
        previous: null,
        has_previous: false,
        source: 'justetf',
        user_name: null,
        user_avatar_url: null,
        read_on: '2026-11-08',
        source_date: null,
        previous_source: null,
        previous_user_name: null,
        previous_read_on: null,
        previous_source_date: null,
        ...fields,
    } as ProfileChange;
}

describe('changeKind', () => {
    it('names the first value of a voice by who gave it', () => {
        expect(changeKind(change({}), TER)).toBe('first');
        expect(changeKind(change({source: 'user'}), TER)).toBe('firstByHand');
        expect(changeKind(change({source: 'legacy'}), TER)).toBe('firstLegacy');
    });

    it('says a value left empty, by hand or by a source', () => {
        expect(changeKind(change({value: null, has_previous: true, previous: '0.0012', source: 'user'}), TER)).toBe('emptied');
        expect(changeKind(change({value: null, has_previous: true, previous: '0.0012'}), TER)).toBe('emptiedBySource');
    });

    it('never says «from» an empty value: a voice written again after it was emptied', () => {
        expect(changeKind(change({source: 'user', has_previous: true, previous: null, value: '0.0012', previous_source: 'user'}), TER)).toBe('firstByHand');
        expect(changeKind(change({has_previous: true, previous: null, value: '0.0014', previous_source: 'user'}), TER)).toBe('refilled');
        expect(changeKind(change({has_previous: true, previous: null, value: '0.0014', previous_source: 'justetf'}), TER)).toBe('refilled');
    });

    it('says a correction by hand, and a source value that replaces one', () => {
        expect(changeKind(change({source: 'user', has_previous: true, previous: '0.0014', value: '0.0012'}), TER)).toBe('byHand');
        expect(changeKind(change({has_previous: true, previous: '0.0012', value: '0.0014', previous_source: 'user', previous_user_name: 'anna'}), TER)).toBe('backFromHand');
    });

    it('moves a number up or down, and changes anything else', () => {
        expect(changeKind(change({key: 'yield_gross', has_previous: true, previous: '0.034', value: '0.0361', previous_source: 'borsa_italiana'}), YIELD)).toBe('up');
        expect(changeKind(change({key: 'yield_gross', has_previous: true, previous: '0.0361', value: '0.034', previous_source: 'borsa_italiana'}), YIELD)).toBe('down');
        expect(changeKind(change({key: 'description', has_previous: true, previous: 'A fund', value: 'An ETF', previous_source: 'justetf'}), DESCRIPTION)).toBe('changed');
    });

    it('says the new data date of a breakdown whose source dated it', () => {
        const fields = {key: 'geography', has_previous: true, previous: {USA: '1'}, value: {USA: '0.6', JPN: '0.4'}, previous_source: 'justetf', source_date: '2026-09-30', previous_source_date: '2026-08-31'};
        expect(changeKind(change(fields), GEOGRAPHY)).toBe('newSourceDate');
        expect(changeKind(change({...fields, previous_source_date: null}), GEOGRAPHY)).toBe('changed');
    });
});

describe('changeParts', () => {
    const asked: Array<{key: string; values: Record<string, string | number>}> = [];
    const translate = (key: string, values: Record<string, string | number> = {}) => {
        asked.push({key, values});
        return key;
    };
    const format = (_voice: ProfileVoice, value: unknown) => `«${typeof value === 'object' ? JSON.stringify(value) : String(value)}»`;
    const day = (iso: string) => `[${iso}]`;
    const source = (code: string) => `<${code}>`;
    const parts = (fields: Partial<ProfileChange>, of: ProfileVoice | null = TER) => changeParts(change(fields), of ?? undefined, {translate, format, day, source});

    it('gives the value before and the value after apart, and no note when they say it all', () => {
        asked.length = 0;
        expect(parts({key: 'yield_gross', has_previous: true, previous: '0.034', value: '0.0361', previous_source: 'borsa_italiana'}, YIELD)).toEqual({kind: 'up', before: '«0.034»', after: '«0.0361»', note: ''});
        expect(parts({key: 'description', has_previous: true, previous: 'A fund.', value: 'An ETF.', previous_source: 'justetf'}, DESCRIPTION)).toEqual({kind: 'changed', before: '«A fund.»', after: '«An ETF.»', note: ''});
        expect(asked, 'nothing asked of the translation').toEqual([]);
    });

    it('leaves a side empty where there is no value: the first one, and one left empty', () => {
        expect(parts({})).toMatchObject({kind: 'first', before: '', after: '«0.0014»', note: 'assets.profile.changes.note.first'});
        expect(parts({value: null, has_previous: true, previous: '0.0012', source: 'user'})).toMatchObject({kind: 'emptied', before: '«0.0012»', after: '', note: 'assets.profile.changes.note.emptied'});
        expect(parts({has_previous: true, previous: null, value: '0.0014', previous_source: 'user'})).toMatchObject({kind: 'refilled', before: '', after: '«0.0014»'});
    });

    it('notes who had corrected a value the source took back, and by whom it is now', () => {
        asked.length = 0;
        const back = parts({has_previous: true, previous: '0.0012', value: '0.0014', previous_source: 'user', previous_user_name: 'anna', previous_read_on: '2026-11-02'});
        expect(back).toEqual({kind: 'backFromHand', before: '«0.0012»', after: '«0.0014»', note: 'assets.profile.changes.note.backFromHand'});
        expect(asked.at(-1)?.values).toEqual({date: '[2026-11-02]', name: 'anna', source: '<justetf>'});
    });

    it('names a deleted author with the words of the profile, never an empty name', () => {
        asked.length = 0;
        parts({has_previous: true, previous: '0.0012', value: '0.0014', previous_source: 'user', previous_user_name: null, previous_read_on: '2026-11-02'});
        expect(asked.map((entry) => entry.key)).toContain('assets.profile.changes.who.deletedUser');
    });

    it('dates a breakdown by its source dates, beside its two values', () => {
        asked.length = 0;
        const dated = parts({key: 'geography', has_previous: true, previous: {USA: '1'}, value: {USA: '0.6'}, previous_source: 'justetf', source_date: '2026-09-30', previous_source_date: '2026-08-31'}, GEOGRAPHY);
        expect(dated).toMatchObject({kind: 'newSourceDate', before: '«{"USA":"1"}»', after: '«{"USA":"0.6"}»'});
        expect(asked.at(-1)).toEqual({key: 'assets.profile.changes.note.newSourceDate', values: {date: '[2026-09-30]', previousDate: '[2026-08-31]'}});
    });

    describe('a distribution lists only what moved (87 B3)', () => {
        const mapEntry = (_voice: ProfileVoice, key: string, percent: string | null) => `${key} ${percent ?? '—'}`;
        const mapParts = (fields: Partial<ProfileChange>) => changeParts(change({key: 'geography', ...fields}), GEOGRAPHY, {translate, format, day, source, mapEntry});
        const before = {CHN: '0.312', IND: '0.244', TWN: '0.236', KOR: '0.141', THA: '0.027', IDN: '0.02', MYS: '0.015', PHL: '0.005'};
        const after = {CHN: '0.304', IND: '0.231', TWN: '0.252', KOR: '0.146', THA: '0.027', IDN: '0.02', MYS: '0.015', PHL: '0.005'};

        it('the three largest moves on both sides, then how many more', () => {
            asked.length = 0;
            const result = mapParts({has_previous: true, previous: before, value: after, previous_source: 'justetf'});
            expect(result.before).toBe('TWN 23.6\nIND 24.4\nCHN 31.2\nassets.profile.changes.moreEntries');
            expect(result.after).toBe('TWN 25.2\nIND 23.1\nCHN 30.4\nassets.profile.changes.moreEntries');
            expect(asked).toContainEqual({key: 'assets.profile.changes.moreEntries', values: {count: 1}});
        });

        it('an entry that came in has a dash before; nothing more when all fit', () => {
            const result = mapParts({has_previous: true, previous: {CHN: '0.6', IND: '0.4'}, value: {CHN: '0.6', TWN: '0.4'}, previous_source: 'justetf'});
            expect(result).toMatchObject({before: 'TWN —\nIND 40', after: 'TWN 40\nIND —'});
        });

        it('the same weights under a new source date: the whole value, and the note', () => {
            const same = mapParts({has_previous: true, previous: {CHN: '0.6', IND: '0.4'}, value: {CHN: '0.6', IND: '0.4'}, previous_source: 'justetf', source_date: '2026-09-30', previous_source_date: '2026-08-31'});
            expect(same).toMatchObject({kind: 'newSourceDate', after: '«{"CHN":"0.6","IND":"0.4"}»'});
        });

        it('the first value has nothing before', () => {
            expect(mapParts({has_previous: false, value: {CHN: '0.7', IND: '0.3'}})).toMatchObject({kind: 'first', before: '', after: 'CHN 70\nIND 30'});
        });

        it('a single country, and a map emptied, keep the whole value', () => {
            expect(mapParts({has_previous: true, previous: {USA: '1'}, value: {DEU: '1'}, previous_source: 'justetf'})).toMatchObject({before: '«{"USA":"1"}»', after: '«{"DEU":"1"}»'});
            expect(mapParts({has_previous: true, previous: before, value: null, source: 'user'})).toMatchObject({kind: 'emptied', after: ''});
        });
    });

    it('shows a value of a voice the catalogue does not list as it is stored', () => {
        expect(parts({key: 'unknown', has_previous: true, previous: 'a', value: 'b', previous_source: 'justetf'}, null)).toMatchObject({before: 'a', after: 'b'});
    });
});

describe('«Confermato da»: a source that repeats the value written by hand before it (PF-D14)', () => {
    const afterHand = (fields: Partial<ProfileChange>) => change({has_previous: true, previous_source: 'user', previous_user_name: 'anna', previous_read_on: '2026-10-01', ...fields});

    it('the same value is a confirmation, not a return', () => {
        expect(changeKind(afterHand({previous: '0.0017', value: '0.0017'}), TER)).toBe('confirmed');
    });

    it('a map equal in another key order is the same value', () => {
        expect(changeKind(afterHand({key: 'geography', previous: {USA: '0.6000', ITA: '0.4000'}, value: {ITA: '0.4000', USA: '0.6000'}}), GEOGRAPHY)).toBe('confirmed');
    });

    it('another value stays «back from a hand»', () => {
        expect(changeKind(afterHand({previous: '0.0017', value: '0.0020'}), TER)).toBe('backFromHand');
    });

    it('its note names the source', () => {
        const calls: Array<{key: string; values?: Record<string, string | number>}> = [];
        const parts = changeParts(afterHand({previous: '0.0017', value: '0.0017'}), TER, {
            translate: (key, values) => {
                calls.push({key, values});
                return key;
            },
            format: (_voice, value) => `«${value}»`,
            day: (iso) => iso,
            source: (code) => `source:${code}`,
        });
        expect(parts.note).toBe('assets.profile.changes.note.confirmed');
        expect(calls.find((call) => call.key === 'assets.profile.changes.note.confirmed')?.values).toMatchObject({source: 'source:justetf'});
    });
});

describe('«Scritto a mano il …» (PF-D13)', () => {
    const context = {translate: (key: string) => key, format: (_voice: ProfileVoice, value: unknown) => String(value), day: (iso: string) => iso, source: (code: string) => code};
    // Noon by the local clock: the day it was written is 8 November in every time zone.
    const WRITTEN_AT = new Date(2026, 10, 8, 12).toISOString();
    const byHand = (fields: Partial<ProfileChange>) => change({source: 'user', created_at: WRITTEN_AT, read_on: '2026-11-08', ...fields});

    it('says when a value written by hand was written, if that is not the day it is true from', () => {
        expect(changeParts(byHand({read_on: '2026-10-01'}), TER, context).written).toBe('assets.profile.changes.writtenOn');
    });

    it('says nothing when the two days are the same, nor for a source', () => {
        expect(changeParts(byHand({}), TER, context).written).toBeUndefined();
        expect(changeParts(change({read_on: '2026-10-01', created_at: WRITTEN_AT}), TER, context).written).toBeUndefined();
    });
});
