import {describe, expect, it, vi} from 'vitest';
import {DEFAULT_CALENDAR_RETURN_WINDOW, type CalendarReturnWindowSelection} from '$lib/components/charts/calendarReturnWindow';
import {customWindowSelection, presetWindowSelection, problemTranslator} from './pageSignalHelpers';

const preset = (key: CalendarReturnWindowSelection['preset']): CalendarReturnWindowSelection => ({...DEFAULT_CALENDAR_RETURN_WINDOW, kind: 'preset', preset: key});

describe('problemTranslator', () => {
    it('passes values only when there are some', () => {
        const translate = vi.fn((key: string) => key);
        const translator = problemTranslator(translate);
        translator('a.plain');
        translator('a.with.values', {count: 3});
        expect(translate.mock.calls).toEqual([['a.plain'], ['a.with.values', {values: {count: 3}}]]);
    });
});

describe('presetWindowSelection', () => {
    it('is null for the preset already on', () => {
        expect(presetWindowSelection(preset('1m'), '1m')).toBeNull();
    });

    it('is null for an unknown preset', () => {
        expect(presetWindowSelection(preset('1m'), 'nope' as CalendarReturnWindowSelection['preset'])).toBeNull();
    });

    it('keeps the custom fields and turns the window into the picked preset', () => {
        const custom: CalendarReturnWindowSelection = {...preset('1m'), kind: 'custom', customAmount: 45};
        expect(presetWindowSelection(custom, '1m')).toEqual({...custom, kind: 'preset', preset: '1m'});
    });
});

describe('customWindowSelection', () => {
    it('is null for a length that is not usable', () => {
        expect(customWindowSelection(preset('1m'), 0, 'weeks')).toBeNull();
    });

    it('says the window changed when it was a preset', () => {
        expect(customWindowSelection(preset('1m'), 10, 'weeks')).toEqual({selection: {...preset('1m'), kind: 'custom', customAmount: 10, customUnit: 'weeks'}, changed: true});
    });

    it('says nothing changed when the same custom length is typed again', () => {
        const custom: CalendarReturnWindowSelection = {...preset('1m'), kind: 'custom', customAmount: 10, customUnit: 'weeks'};
        expect(customWindowSelection(custom, 10, 'weeks')?.changed).toBe(false);
    });
});
