// @vitest-environment jsdom
/**
 * ScheduledInvestmentEditor — the period algebra, pinned through the component (Vitest + jsdom).
 *
 * Characterisation tests: they record what the editor emits today for a date-range change, a split, a single delete and
 * a bulk delete, so that the functions doing the arithmetic can move out of the component without changing an answer.
 * `ScheduledInvestmentEditor.test.ts` holds the rest (split, merge, simple deletes, calendar arithmetic).
 *
 * The date cell is replaced by `$test/harness/CellDateRangeStub.svelte`, which reports the range the test writes. That is
 * why this is a file of its own: the other spec keeps mounting the real cell. The boundary dialog is the real one; a
 * date other than its default is typed into its own date field.
 *
 * Every date is synthetic, in years without a 29 February (2030 to 2032 around 2031). A period is found by its start
 * date, never by row id or position, and every assertion is on the schedule handed to `onchange`.
 */
import {beforeAll, describe, expect, it, vi} from 'vitest';
import type {Mock} from 'vitest';
import {fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import ScheduledInvestmentEditor from './ScheduledInvestmentEditor.svelte';

vi.mock('./CellDateRange.svelte', async () => ({default: (await import('$test/harness/CellDateRangeStub.svelte')).default}));

interface Period {
    start_date: string;
    end_date: string;
    annual_rate: string;
    maturation_frequency: string;
    generate_interest: boolean;
}

function period(start_date: string, end_date: string, annual_rate: string, maturation_frequency = 'MONTHLY', generate_interest = false): Period {
    return {start_date, end_date, annual_rate, maturation_frequency, generate_interest};
}

/** The same period with some fields changed: what an expected schedule is written with. */
function moved(source: Period, changes: Partial<Period>): Period {
    return {...source, ...changes};
}

// Three periods; the middle one pays coupons, so the flag is seen to travel with its period.
const A = period('2031-01-01', '2031-04-30', '0.01');
const B = period('2031-05-01', '2031-08-31', '0.02', 'MONTHLY', true);
const C = period('2031-09-01', '2031-12-31', '0.03');

// Four quarters, for a range that swallows several periods at once.
const Q1 = period('2031-01-01', '2031-03-31', '0.01');
const Q2 = period('2031-04-01', '2031-06-30', '0.02');
const Q3 = period('2031-07-01', '2031-09-30', '0.03');
const Q4 = period('2031-10-01', '2031-12-31', '0.04');

// Five periods of different lengths, for bulk deletes: every block has a midpoint of its own.
const P1 = period('2031-01-01', '2031-02-28', '0.01');
const P2 = period('2031-03-01', '2031-03-31', '0.02');
const P3 = period('2031-04-01', '2031-06-30', '0.03');
const P4 = period('2031-07-01', '2031-10-31', '0.04');
const P5 = period('2031-11-01', '2031-12-31', '0.05');

const LATE = {annual_rate: '0.08', grace_period_days: 15, interest_type: 'SIMPLE', maturation_frequency: 'DAILY', generate_interest: true};

function mount(schedule: Period[], lateInterest: typeof LATE | null = null) {
    const onchange = vi.fn();
    const value = {initial_value: {code: 'EUR', amount: '1000'}, interest_type: 'SIMPLE', day_count: 'ACT/365', schedule, late_interest: lateInterest, asset_events: []};
    render(ScheduledInvestmentEditor, {value, onchange});
    return onchange;
}

/** The schedule of the one payload emitted so far: every operation here hands the parent exactly one. */
function emitted(onchange: Mock): Period[] {
    expect(onchange).toHaveBeenCalledTimes(1);
    return onchange.mock.calls[0][0].schedule as Period[];
}

/** The date cell of the period that starts on `start`. */
function cell(start: string): HTMLElement {
    const found = document.querySelectorAll<HTMLElement>(`[data-testid="celldr-stub"][data-start="${start}"]`);
    expect(found, `one period starting on ${start}`).toHaveLength(1);
    return found[0];
}

function row(start: string): HTMLElement {
    const found = cell(start).closest<HTMLElement>('tr[data-row-id]');
    expect(found).not.toBeNull();
    return found!;
}

/** What the date cell does when the user picks a range for the period starting on `start`. */
async function setRange(start: string, newStart: string, newEnd: string) {
    await fireEvent.change(cell(start), {target: {value: `${newStart}|${newEnd}`}});
}

/** Right-click is the menu path jsdom can measure. */
async function rowAction(start: string, action: 'split' | 'delete') {
    await fireEvent.contextMenu(row(start));
    await fireEvent.click(within(screen.getByTestId('context-menu')).getByTestId(`schedule-action-${action}`));
}

async function bulkDelete(...starts: string[]) {
    for (const start of starts) {
        await fireEvent.click(screen.getByTestId(`dt-row-checkbox-${row(start).getAttribute('data-row-id')}`));
    }
    await fireEvent.click(screen.getByTestId('toolbar-action-delete'));
}

/**
 * The boundary dialog's date fields, one per gap, once they show the dates the dialog proposes. The dialog gives its
 * pickers no `testid`, so only the picker's wrapper carries one: the field is the text box inside it.
 */
async function boundaryFields(...proposed: string[]): Promise<HTMLElement[]> {
    const dialog = screen.getByRole('dialog');
    await waitFor(() => expect(within(dialog).getAllByTestId('single-date-picker-root')).toHaveLength(proposed.length));
    const fields = within(dialog)
        .getAllByTestId('single-date-picker-root')
        .map((root) => within(root).getByRole('textbox'));
    for (const [index, date] of proposed.entries()) {
        await waitFor(() => expect(fields[index]).toHaveValue(date));
    }
    return fields;
}

async function typeDate(field: HTMLElement, date: string) {
    await fireEvent.input(field, {target: {value: date}});
    await fireEvent.blur(field);
}

async function confirmBoundary() {
    await waitFor(() => expect(screen.getByTestId('boundary-modal-confirm')).toBeEnabled());
    await fireEvent.click(screen.getByTestId('boundary-modal-confirm'));
}

beforeAll(async () => {
    await setupI18n();
});

describe('ScheduledInvestmentEditor — changing a period’s range keeps the schedule contiguous', () => {
    const cases: {title: string; from: string; to: [string, string]; expected: Period[]}[] = [
        {title: 'a later end pushes the next period’s start', from: B.start_date, to: ['2031-05-01', '2031-09-15'], expected: [A, moved(B, {end_date: '2031-09-15'}), moved(C, {start_date: '2031-09-16'})]},
        {title: 'an earlier end pulls the next period’s start back', from: B.start_date, to: ['2031-05-01', '2031-07-31'], expected: [A, moved(B, {end_date: '2031-07-31'}), moved(C, {start_date: '2031-08-01'})]},
        {title: 'an earlier start pushes the previous period’s end', from: B.start_date, to: ['2031-04-01', '2031-08-31'], expected: [moved(A, {end_date: '2031-03-31'}), moved(B, {start_date: '2031-04-01'}), C]},
        {title: 'a later start stretches the previous period', from: B.start_date, to: ['2031-06-01', '2031-08-31'], expected: [moved(A, {end_date: '2031-05-31'}), moved(B, {start_date: '2031-06-01'}), C]},
        {
            title: 'both ends move in one change',
            from: B.start_date,
            to: ['2031-03-01', '2031-10-31'],
            expected: [moved(A, {end_date: '2031-02-28'}), moved(B, {start_date: '2031-03-01', end_date: '2031-10-31'}), moved(C, {start_date: '2031-11-01'})],
        },
        {title: 'the same range again still emits, unchanged', from: B.start_date, to: ['2031-05-01', '2031-08-31'], expected: [A, B, C]},
        {title: 'the first period’s start moves earlier on its own', from: A.start_date, to: ['2030-06-15', '2031-04-30'], expected: [moved(A, {start_date: '2030-06-15'}), B, C]},
        {title: 'the first period’s start moves later on its own', from: A.start_date, to: ['2031-02-01', '2031-04-30'], expected: [moved(A, {start_date: '2031-02-01'}), B, C]},
        {title: 'the last period’s end moves later on its own', from: C.start_date, to: ['2031-09-01', '2032-06-30'], expected: [A, B, moved(C, {end_date: '2032-06-30'})]},
        {title: 'the last period’s end moves earlier on its own', from: C.start_date, to: ['2031-09-01', '2031-10-31'], expected: [A, B, moved(C, {end_date: '2031-10-31'})]},
        {title: 'an end reaching the next period’s end removes it', from: B.start_date, to: ['2031-05-01', '2031-12-31'], expected: [A, moved(B, {end_date: '2031-12-31'})]},
        {
            title: 'an end one day short of it leaves a one-day period with no frequency',
            from: B.start_date,
            to: ['2031-05-01', '2031-12-30'],
            expected: [A, moved(B, {end_date: '2031-12-30'}), moved(C, {start_date: '2031-12-31', maturation_frequency: ''})],
        },
        {title: 'a start reaching the previous period’s start removes it', from: B.start_date, to: ['2031-01-01', '2031-08-31'], expected: [moved(B, {start_date: '2031-01-01'}), C]},
        {
            title: 'a start one day after it leaves a one-day period with no frequency',
            from: B.start_date,
            to: ['2031-01-02', '2031-08-31'],
            expected: [moved(A, {end_date: '2031-01-01', maturation_frequency: ''}), moved(B, {start_date: '2031-01-02'}), C],
        },
        {title: 'a range covering both neighbours removes both', from: B.start_date, to: ['2031-01-01', '2031-12-31'], expected: [moved(B, {start_date: '2031-01-01', end_date: '2031-12-31'})]},
    ];

    it.each(cases)('$title', async ({from, to, expected}) => {
        const onchange = mount([A, B, C]);

        await setRange(from, ...to);

        expect(emitted(onchange)).toEqual(expected);
    });

    const swallowing: {title: string; from: string; to: [string, string]; expected: Period[]}[] = [
        {title: 'a start moved back over several periods removes them and cuts the one it lands in', from: Q4.start_date, to: ['2031-02-15', '2031-12-31'], expected: [moved(Q1, {end_date: '2031-02-14'}), moved(Q4, {start_date: '2031-02-15'})]},
        {title: 'a start moved before the whole schedule removes every earlier period', from: Q4.start_date, to: ['2030-12-01', '2031-12-31'], expected: [moved(Q4, {start_date: '2030-12-01'})]},
        {title: 'an end moved over several periods removes them and cuts the one it lands in', from: Q1.start_date, to: ['2031-01-01', '2031-11-15'], expected: [moved(Q1, {end_date: '2031-11-15'}), moved(Q4, {start_date: '2031-11-16'})]},
        {title: 'an end moved past the whole schedule removes every later period', from: Q1.start_date, to: ['2031-01-01', '2032-03-31'], expected: [moved(Q1, {end_date: '2032-03-31'})]},
    ];

    it.each(swallowing)('$title', async ({from, to, expected}) => {
        const onchange = mount([Q1, Q2, Q3, Q4]);

        await setRange(from, ...to);

        expect(emitted(onchange)).toEqual(expected);
    });

    it('ignores an end before the start: nothing is emitted', async () => {
        const onchange = mount([A, B, C]);

        await setRange(B.start_date, '2031-05-01', '2031-04-30');
        expect(onchange).not.toHaveBeenCalled();

        // The cell is wired: a valid range on the same period does emit, and only once.
        await setRange(B.start_date, '2031-05-01', '2031-09-15');
        expect(emitted(onchange)).toEqual([A, moved(B, {end_date: '2031-09-15'}), moved(C, {start_date: '2031-09-16'})]);
    });

    it('leaves the late interest as it was, and the late row’s cell changes nothing', async () => {
        const onchange = mount([A, B, C], LATE);

        await fireEvent.change(screen.getByTestId('celldr-stub-late'), {target: {value: '2031-01-01|2031-12-31'}});
        expect(onchange).not.toHaveBeenCalled();

        await setRange(B.start_date, '2031-05-01', '2031-12-31');
        expect(emitted(onchange)).toEqual([A, moved(B, {end_date: '2031-12-31'})]);
        expect(onchange.mock.calls[0][0].late_interest).toEqual(LATE);
    });
});

describe('ScheduledInvestmentEditor — a range too short for its maturation frequency', () => {
    // The length is `end - start` in days, so a period of N calendar days counts N-1.
    const thresholds = [
        {frequency: 'WEEKLY', keeps: '2031-01-08', clears: '2031-01-07'},
        {frequency: 'MONTHLY', keeps: '2031-01-29', clears: '2031-01-28'},
        {frequency: 'QUARTERLY', keeps: '2031-04-01', clears: '2031-03-31'},
        {frequency: 'SEMIANNUAL', keeps: '2031-06-30', clears: '2031-06-29'},
        {frequency: 'ANNUAL', keeps: '2032-01-01', clears: '2031-12-31'},
    ];

    it.each(thresholds)('$frequency: kept up to $keeps, emptied at $clears', async ({frequency, keeps, clears}) => {
        const onchange = mount([period('2031-01-01', '2032-12-31', '0.01', frequency)]);

        await setRange('2031-01-01', '2031-01-01', keeps);
        expect(emitted(onchange)).toEqual([period('2031-01-01', keeps, '0.01', frequency)]);

        onchange.mockClear();
        await setRange('2031-01-01', '2031-01-01', clears);
        expect(emitted(onchange)).toEqual([period('2031-01-01', clears, '0.01', '')]);
    });

    it('keeps DAILY even on a period of one day', async () => {
        const onchange = mount([period('2031-01-01', '2031-12-31', '0.01', 'DAILY')]);

        await setRange('2031-01-01', '2031-01-01', '2031-01-01');

        expect(emitted(onchange)).toEqual([period('2031-01-01', '2031-01-01', '0.01', 'DAILY')]);
    });

    it('empties MONTHLY on a whole February (27 days by this count)', async () => {
        const january = period('2031-01-01', '2031-01-31', '0.01');
        const rest = period('2031-02-01', '2031-03-31', '0.02');
        const onchange = mount([january, rest]);

        await setRange(rest.start_date, '2031-02-01', '2031-02-28');

        expect(emitted(onchange)).toEqual([january, moved(rest, {end_date: '2031-02-28', maturation_frequency: ''})]);
    });

    it('empties the frequency of a neighbour it shrinks', async () => {
        const onchange = mount([A, B, C]);

        await setRange(B.start_date, '2031-05-01', '2031-12-17');

        expect(emitted(onchange)).toEqual([A, moved(B, {end_date: '2031-12-17'}), moved(C, {start_date: '2031-12-18', maturation_frequency: ''})]);
    });

    it('checks every period, so a stored too-short one is emptied by an edit that does not touch it', async () => {
        const short = period('2031-01-01', '2031-01-10', '0.01');
        const middle = period('2031-01-11', '2031-06-30', '0.02');
        const last = period('2031-07-01', '2031-12-31', '0.03');
        const onchange = mount([short, middle, last]);

        await setRange(last.start_date, '2031-07-01', '2032-03-31');

        expect(emitted(onchange)).toEqual([moved(short, {maturation_frequency: ''}), middle, moved(last, {end_date: '2032-03-31'})]);
    });
});

describe('ScheduledInvestmentEditor — deleting one period through the boundary dialog', () => {
    const first = period('2031-01-01', '2031-06-30', '0.01');
    const second = period('2031-07-01', '2031-12-31', '0.02');

    it('first period, proposed date (its own end): the next one does not move and the schedule starts later', async () => {
        const onchange = mount([first, second]);

        await rowAction(first.start_date, 'delete');
        await boundaryFields('2031-06-30');
        await confirmBoundary();

        expect(emitted(onchange)).toEqual([second]);
    });

    it.each([
        {boundary: '2031-02-15', nextStart: '2031-02-16'},
        // The earliest date the dialog allows: the schedule's first day is lost even so.
        {boundary: '2031-01-01', nextStart: '2031-01-02'},
    ])('first period, boundary $boundary: the next one starts on $nextStart', async ({boundary, nextStart}) => {
        const onchange = mount([first, second]);

        await rowAction(first.start_date, 'delete');
        const [field] = await boundaryFields('2031-06-30');
        await typeDate(field, boundary);
        await confirmBoundary();

        expect(emitted(onchange)).toEqual([moved(second, {start_date: nextStart})]);
    });

    it('middle period, proposed date (its midpoint): the neighbours meet there', async () => {
        const onchange = mount([A, B, C]);

        await rowAction(B.start_date, 'delete');
        await boundaryFields('2031-07-01');
        await confirmBoundary();

        expect(emitted(onchange)).toEqual([moved(A, {end_date: '2031-07-01'}), moved(C, {start_date: '2031-07-02'})]);
    });

    it('middle period, chosen date: the neighbours meet on that date', async () => {
        const onchange = mount([A, B, C]);

        await rowAction(B.start_date, 'delete');
        const [field] = await boundaryFields('2031-07-01');
        await typeDate(field, '2031-05-31');
        await confirmBoundary();

        expect(emitted(onchange)).toEqual([moved(A, {end_date: '2031-05-31'}), moved(C, {start_date: '2031-06-01'})]);
    });

    it('last period, chosen date: the previous one ends there', async () => {
        const onchange = mount([A, B, C]);

        await rowAction(C.start_date, 'delete');
        const [field] = await boundaryFields('2031-09-01');
        await typeDate(field, '2031-10-15');
        await confirmBoundary();

        expect(emitted(onchange)).toEqual([A, moved(B, {end_date: '2031-10-15'})]);
    });

    it('does not check maturation frequencies: a stored too-short survivor keeps its own', async () => {
        const short = period('2031-01-01', '2031-01-10', '0.01');
        const middle = period('2031-01-11', '2031-06-30', '0.02');
        const onchange = mount([short, middle, second]);

        await rowAction(second.start_date, 'delete');
        await boundaryFields('2031-07-01');
        await confirmBoundary();

        expect(emitted(onchange)).toEqual([short, moved(middle, {end_date: '2031-07-01'})]);
    });
});

describe('ScheduledInvestmentEditor — splitting and the maturation frequency of each half', () => {
    it('keeps it on the half long enough and empties it on the other', async () => {
        const source = period('2031-01-01', '2031-02-26', '0.04', 'MONTHLY', true);
        const onchange = mount([source]);

        await rowAction(source.start_date, 'split');
        await boundaryFields('2031-01-29');
        await confirmBoundary();

        expect(emitted(onchange)).toEqual([moved(source, {end_date: '2031-01-29'}), moved(source, {start_date: '2031-01-30', maturation_frequency: ''})]);
    });

    it('empties it on both halves when neither is long enough', async () => {
        const source = period('2031-01-01', '2031-02-19', '0.04');
        const onchange = mount([source]);

        await rowAction(source.start_date, 'split');
        await boundaryFields('2031-01-25');
        await confirmBoundary();

        expect(emitted(onchange)).toEqual([moved(source, {end_date: '2031-01-25', maturation_frequency: ''}), moved(source, {start_date: '2031-01-26', maturation_frequency: ''})]);
    });

    it('empties it on the first half only, when the chosen date leaves that one short', async () => {
        const source = period('2031-01-01', '2031-03-31', '0.04');
        const onchange = mount([source]);

        await rowAction(source.start_date, 'split');
        const [field] = await boundaryFields('2031-02-14');
        await typeDate(field, '2031-01-20');
        await confirmBoundary();

        expect(emitted(onchange)).toEqual([moved(source, {end_date: '2031-01-20', maturation_frequency: ''}), moved(source, {start_date: '2031-01-21'})]);
    });

    it('splits a middle period in place, leaving its neighbours and the late interest alone', async () => {
        const onchange = mount([A, B, C], LATE);

        await rowAction(B.start_date, 'split');
        await boundaryFields('2031-07-01');
        await confirmBoundary();

        expect(emitted(onchange)).toEqual([A, moved(B, {end_date: '2031-07-01'}), moved(B, {start_date: '2031-07-02'}), C]);
        expect(onchange.mock.calls[0][0].late_interest).toEqual(LATE);
    });
});

describe('ScheduledInvestmentEditor — bulk delete of several blocks', () => {
    const five = [P1, P2, P3, P4, P5];

    it('two middle blocks: one date per gap, each block’s midpoint proposed', async () => {
        const onchange = mount(five);

        await bulkDelete(P2.start_date, P4.start_date);
        await boundaryFields('2031-03-16', '2031-08-31');
        await confirmBoundary();

        expect(emitted(onchange)).toEqual([moved(P1, {end_date: '2031-03-16'}), moved(P3, {start_date: '2031-03-17', end_date: '2031-08-31'}), moved(P5, {start_date: '2031-09-01'})]);
    });

    it('two middle blocks: each chosen date closes its own gap', async () => {
        const onchange = mount(five);

        await bulkDelete(P2.start_date, P4.start_date);
        const [firstGap, secondGap] = await boundaryFields('2031-03-16', '2031-08-31');
        await typeDate(firstGap, '2031-03-31');
        await typeDate(secondGap, '2031-07-01');
        await confirmBoundary();

        expect(emitted(onchange)).toEqual([moved(P1, {end_date: '2031-03-31'}), moved(P3, {start_date: '2031-04-01', end_date: '2031-07-01'}), moved(P5, {start_date: '2031-07-02'})]);
    });

    const mixed: {title: string; selected: Period[]; proposed: string; expected: Period[]}[] = [
        {title: 'head and a middle block', selected: [P1, P3], proposed: '2031-05-16', expected: [moved(P2, {start_date: '2031-01-01', end_date: '2031-05-16'}), moved(P4, {start_date: '2031-05-17'}), P5]},
        {title: 'head and a middle block of two periods', selected: [P1, P3, P4], proposed: '2031-07-16', expected: [moved(P2, {start_date: '2031-01-01', end_date: '2031-07-16'}), moved(P5, {start_date: '2031-07-17'})]},
        {title: 'tail and a middle block', selected: [P2, P5], proposed: '2031-03-16', expected: [moved(P1, {end_date: '2031-03-16'}), moved(P3, {start_date: '2031-03-17'}), moved(P4, {end_date: '2031-12-31'})]},
        {title: 'head, a middle block and tail', selected: [P1, P3, P5], proposed: '2031-05-16', expected: [moved(P2, {start_date: '2031-01-01', end_date: '2031-05-16'}), moved(P4, {start_date: '2031-05-17', end_date: '2031-12-31'})]},
    ];

    it.each(mixed)('$title: one date for the middle, the ends absorbed by the survivors', async ({selected, proposed, expected}) => {
        const onchange = mount(five);

        await bulkDelete(...selected.map((p) => p.start_date));
        await boundaryFields(proposed);
        await confirmBoundary();

        expect(emitted(onchange)).toEqual(expected);
    });

    it('a head block of two and a tail, no middle: no dialog, both ends absorbed', async () => {
        const onchange = mount(five);

        await bulkDelete(P1.start_date, P2.start_date, P5.start_date);

        expect(screen.queryByRole('dialog')).toBeNull();
        expect(emitted(onchange)).toEqual([moved(P3, {start_date: '2031-01-01'}), moved(P4, {end_date: '2031-12-31'})]);
    });

    it.each([
        {title: 'one gap', selected: [P2]},
        {title: 'two gaps', selected: [P2, P4]},
    ])('cancelled with $title: nothing is emitted, and the next split is a plain split', async ({selected}) => {
        const onchange = mount(five);

        await bulkDelete(...selected.map((p) => p.start_date));
        await fireEvent.click(screen.getByTestId('boundary-modal-cancel'));
        expect(onchange).not.toHaveBeenCalled();

        await rowAction(P3.start_date, 'split');
        await boundaryFields('2031-05-16');
        await confirmBoundary();

        expect(emitted(onchange)).toEqual([P1, P2, moved(P3, {end_date: '2031-05-16'}), moved(P3, {start_date: '2031-05-17'}), P4, P5]);
    });
});
