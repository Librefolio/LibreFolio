/**
 * profileCorrection (PF-M2): what «Correggi» sends for one row of «Storia del dato», without a DOM.
 *
 * Pinned:
 * - the draft opens on the row's value (as the user types it) and on the day the row is true from;
 * - only what changed is sent: the value in its stored form, the day; nothing changed sends nothing;
 * - an emptied value is sent as null; a draft the light checks refuse cannot be sent;
 * - a coupon schedule's value is not edited here: only its day.
 */
import {describe, expect, it} from 'vitest';
import {correctionDraft, correctionOf} from './profileCorrection';
import type {ProfileVoice} from './profileStore';

function voice(key: string, shape: string, extra: Partial<ProfileVoice> = {}): ProfileVoice {
    return {key, shape, sign: null, unit: null, groups: [], key_figure: false, charted: false, volatile: false, choices: [], map_keys: null, ...extra} as ProfileVoice;
}

const TER = voice('ter', 'percentage');
const GEOGRAPHY = voice('geography', 'map', {map_keys: 'country'});
const SCHEDULE = voice('coupon_schedule', 'table');
const ROW = {key: 'ter', value: '0.002', read_on: '2026-10-01'};

describe('the draft of a correction', () => {
    it('opens on the value of the row, as it is typed, and on its day', () => {
        const draft = correctionDraft(ROW, TER);
        expect(draft.row.input).toBe('0.2');
        expect(draft.since).toBe('2026-10-01');
        expect(correctionOf(draft, ROW, TER)).toEqual({kind: 'unchanged'});
    });

    it('sends the value alone, in its stored form', () => {
        const draft = correctionDraft(ROW, TER);
        expect(correctionOf({...draft, row: {...draft.row, input: '0,17'}}, ROW, TER)).toEqual({kind: 'changed', fields: {value: '0.0017'}});
    });

    it('sends the day alone when only the day moved', () => {
        const draft = correctionDraft(ROW, TER);
        expect(correctionOf({...draft, since: '2026-09-30'}, ROW, TER)).toEqual({kind: 'changed', fields: {since: '2026-09-30'}});
    });

    it('a value written another way is not a change', () => {
        const draft = correctionDraft(ROW, TER);
        expect(correctionOf({...draft, row: {...draft.row, input: '0,200'}}, ROW, TER)).toEqual({kind: 'unchanged'});
    });

    it('an emptied value is sent as null', () => {
        const draft = correctionDraft(ROW, TER);
        expect(correctionOf({...draft, row: {...draft.row, emptied: true}}, ROW, TER)).toEqual({kind: 'changed', fields: {value: null}});
    });

    it('a draft the light checks refuse cannot be sent', () => {
        const draft = correctionDraft(ROW, TER);
        expect(correctionOf({...draft, row: {...draft.row, input: 'abc'}}, ROW, TER)).toEqual({kind: 'invalid'});
    });

    it('a map is edited as weights, and unchanged weights are no change', () => {
        const row = {key: 'geography', value: {USA: '0.6000', ITA: '0.4000'}, read_on: '2026-10-01'};
        const draft = correctionDraft(row, GEOGRAPHY);
        expect(correctionOf(draft, row, GEOGRAPHY)).toEqual({kind: 'unchanged'});
        expect(correctionOf({...draft, weights: {USA: 0.5, ITA: 0.5}}, row, GEOGRAPHY)).toEqual({kind: 'changed', fields: {value: {USA: '0.5', ITA: '0.5'}}});
        expect(correctionOf({...draft, weights: {}}, row, GEOGRAPHY)).toEqual({kind: 'changed', fields: {value: null}});
    });

    it('a coupon schedule keeps its value: only its day moves', () => {
        const row = {key: 'coupon_schedule', value: [{from: '2026-01-01', to: '2027-01-01', rate: '0.03'}], read_on: '2026-10-01'};
        const draft = correctionDraft(row, SCHEDULE);
        expect(correctionOf({...draft, since: '2026-09-30'}, row, SCHEDULE)).toEqual({kind: 'changed', fields: {since: '2026-09-30'}});
    });
});
