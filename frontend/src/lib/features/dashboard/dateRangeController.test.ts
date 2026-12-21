/**
 * FB-7 — "All" (MAX) means the whole history: from the first real movement, whatever its year.
 *
 * The defect (D-P4 slip): while "All" was pending the page asked the backend for `2000-01-01`, so a history that
 * starts in 1850 (or 1926, or 1998) lost everything before 2000. The backend already resolves the `"min"` sentinel
 * of the report routes to the user's first transaction; the pages must send `"min"` there, never a floor.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';
import {settleOnListedDays} from '$lib/stores/allPeriod';
import {getEnd, getStart, historyStart, setDateRange} from '$lib/stores/dateRangeStore.svelte';
import {forgetAllFirstDates, isFirstDateKnown, rememberFirstDate} from '$lib/stores/firstSeriesDates';
import {createDateRangeController} from './dateRangeController.svelte';

describe('historyStart — the start a report-like request carries', () => {
    it('is the "min" sentinel while "All" is pending: the backend resolves it to the first movement', () => {
        expect(historyStart(true, '2000-01-01')).toBe('min');
    });

    it('is the concrete start once "All" has resolved or for any other period', () => {
        expect(historyStart(false, '1850-03-02')).toBe('1850-03-02');
        expect(historyStart(false, '2026-07-28')).toBe('2026-07-28');
    });
});

describe('date range controller — "All" pending', () => {
    it('sends "min", not a 2000 floor', () => {
        setDateRange('min', '2026-10-28');
        const controller = createDateRangeController();
        expect(controller.isMaxPending).toBe(true);
        expect(controller.historyStart).toBe('min');
    });

    it('moves to the first real movement once the page has seen it, before the year 2000 too', () => {
        setDateRange('min', '2026-10-28');
        const controller = createDateRangeController();
        controller.markMaxResolved('1850-03-02');
        expect(controller.isMaxPending).toBe(false);
        expect(controller.historyStart).toBe('1850-03-02');
        expect(controller.start).toBe('1850-03-02');
    });

    it('picking "All" from another period asks for "min" again', () => {
        setDateRange('2026-07-28', '2026-10-28');
        const controller = createDateRangeController();
        expect(controller.historyStart).toBe('2026-07-28');
        controller.onDateRangeChange('min', '2026-10-28');
        expect(controller.historyStart).toBe('min');
    });

    it('a concrete period is sent as it is', () => {
        setDateRange('2026-01-01', '2026-10-28');
        const controller = createDateRangeController();
        expect(controller.isMaxPending).toBe(false);
        expect(controller.historyStart).toBe('2026-01-01');
    });
});

/**
 * The asset and FX lists keep their first days for the session: a reload that may have moved them (a sync, Refresh) makes
 * «All» wait again (`rearm`), and a load whose days are all known starts from the oldest at once (`adoptKnown`).
 */
describe('date range controller — «All» over the days a list already knows', () => {
    beforeEach(() => forgetAllFirstDates());

    /** A controller on «All», settled on `day`, as a list leaves it once its answers are in. */
    function settled(day: string) {
        setDateRange('min', '2026-10-28');
        const controller = createDateRangeController();
        controller.markMaxResolved(day);
        return controller;
    }

    it('«rearm» forgets the listed days and waits again, so a day older than the one settled on is found', () => {
        rememberFirstDate('asset', 1, '2020-03-02');
        const controller = settled('2020-03-02');
        expect(controller.isMaxPending).toBe(false);

        controller.rearm('asset', () => [1]);

        expect(isFirstDateKnown('asset', 1)).toBe(false);
        expect(controller.isMaxPending).toBe(true);
        expect(controller.historyStart).toBe('min');
        expect(controller.displayStart).toBe('min');
    });

    it('«rearm» on another period leaves the days and the period alone, and does not read the list', () => {
        rememberFirstDate('fx', 'EUR-USD', '2020-03-02');
        setDateRange('2026-07-28', '2026-10-28');
        const controller = createDateRangeController();
        const ids = vi.fn(() => ['EUR-USD']);

        controller.rearm('fx', ids);

        expect(ids).not.toHaveBeenCalled();
        expect(isFirstDateKnown('fx', 'EUR-USD')).toBe(true);
        expect(controller.isMaxPending).toBe(false);
        expect(controller.start).toBe('2026-07-28');
    });

    it('«adoptKnown» starts a pending «All» on the oldest of the days it knows', () => {
        rememberFirstDate('asset', 1, '2021-05-04');
        rememberFirstDate('asset', 2, '1998-01-07');
        setDateRange('min', '2026-10-28');
        const controller = createDateRangeController();

        controller.adoptKnown('asset', () => [1, 2]);

        expect(controller.isMaxPending).toBe(false);
        expect(controller.start).toBe('1998-01-07');
        expect(controller.displayStart).toBe('1998-01-07');
    });

    it('«adoptKnown» keeps waiting while one day is unknown', () => {
        rememberFirstDate('asset', 1, '2021-05-04');
        setDateRange('min', '2026-10-28');
        const controller = createDateRangeController();

        controller.adoptKnown('asset', () => [1, 2]);

        expect(controller.isMaxPending).toBe(true);
        expect(controller.historyStart).toBe('min');
    });

    it('hands its «All» to the shared steps, so the answers of a list settle it', () => {
        setDateRange('min', '2026-10-28');
        const controller = createDateRangeController();

        settleOnListedDays(controller.allPeriod, 'fx', () => [{id: 'EUR-USD', firstDay: '2015-02-03'}]);

        expect(controller.isMaxPending).toBe(false);
        expect(controller.start).toBe('2015-02-03');
        expect(isFirstDateKnown('fx', 'EUR-USD')).toBe(true);
    });
});

describe('date range controller — «widen», a period the page widened itself', () => {
    it('moves the dates of the page only: not the global store, and no change is announced', () => {
        setDateRange('2024-01-01', '2024-06-30');
        const onchange = vi.fn();
        const controller = createDateRangeController(onchange);

        controller.widen('2023-03-01', '2024-09-30');

        expect(controller.start).toBe('2023-03-01');
        expect(controller.end).toBe('2024-09-30');
        expect(controller.displayStart).toBe('2023-03-01');
        expect(controller.isMaxPending).toBe(false);
        expect(getStart()).toBe('2024-01-01');
        expect(getEnd()).toBe('2024-06-30');
        expect(onchange).not.toHaveBeenCalled();
    });

    it('leaves a pending «All» pending, its picker still on «min», and its preset alone', () => {
        setDateRange('min', '2026-10-28');
        const controller = createDateRangeController();

        controller.widen('2019-05-02', '2026-11-30');

        expect(controller.isMaxPending).toBe(true);
        expect(controller.displayStart).toBe('min');
        expect(controller.activePreset).toBe('MAX');
        expect(controller.start).toBe('2019-05-02');
        expect(controller.end).toBe('2026-11-30');
        expect(getStart()).toBe('min');
    });
});
