/**
 * The two months DateRangePicker shows side by side. The columns are SEMI-INDEPENDENT: each has its own
 * month and year, and the pair is swapped when the left one is driven past the right one (or the other way
 * round), so the left column is always the earlier month.
 */

function monthOrder(year: number, month: number): number {
    return year * 12 + month;
}

export function createCalendarPair() {
    let leftYear = $state(new Date().getFullYear());
    let leftMonth = $state(new Date().getMonth());
    let rightYear = $state(new Date().getFullYear());
    let rightMonth = $state(new Date().getMonth());

    function swap(): void {
        [leftYear, rightYear] = [rightYear, leftYear];
        [leftMonth, rightMonth] = [rightMonth, leftMonth];
    }

    /** After the left column moved: swap if it is now later than the right one. */
    function keepLeftFirst(): void {
        if (monthOrder(leftYear, leftMonth) > monthOrder(rightYear, rightMonth)) swap();
    }

    /** After the right column moved: swap if it is now earlier than the left one. */
    function keepRightLast(): void {
        if (monthOrder(rightYear, rightMonth) < monthOrder(leftYear, leftMonth)) swap();
    }

    return {
        get leftYear() {
            return leftYear;
        },
        get leftMonth() {
            return leftMonth;
        },
        get rightYear() {
            return rightYear;
        },
        get rightMonth() {
            return rightMonth;
        },

        leftPrevMonth(): void {
            if (leftMonth === 0) {
                leftMonth = 11;
                leftYear--;
            } else {
                leftMonth--;
            }
        },
        leftNextMonth(): void {
            if (leftMonth === 11) {
                leftMonth = 0;
                leftYear++;
            } else {
                leftMonth++;
            }
            keepLeftFirst();
        },
        rightPrevMonth(): void {
            if (rightMonth === 0) {
                rightMonth = 11;
                rightYear--;
            } else {
                rightMonth--;
            }
            keepRightLast();
        },
        rightNextMonth(): void {
            if (rightMonth === 11) {
                rightMonth = 0;
                rightYear++;
            } else {
                rightMonth++;
            }
        },
        setLeftMonth(month: number): void {
            leftMonth = month;
            keepLeftFirst();
        },
        setLeftYear(year: number): void {
            leftYear = year;
            keepLeftFirst();
        },
        setRightMonth(month: number): void {
            rightMonth = month;
            keepRightLast();
        },
        setRightYear(year: number): void {
            rightYear = year;
            keepRightLast();
        },
        goToTodayLeft(): void {
            const now = new Date();
            leftYear = now.getFullYear();
            leftMonth = now.getMonth();
        },
        goToTodayRight(): void {
            const now = new Date();
            rightYear = now.getFullYear();
            rightMonth = now.getMonth();
        },

        /** Lays the two columns out on a range as the calendar opens. A missing end falls back around today. */
        openOn(openStart: string, openEnd: string): void {
            if (openStart) {
                const [sy, sm] = openStart.split('-').map(Number);
                leftYear = sy;
                leftMonth = sm - 1;
            } else {
                const now = new Date();
                leftYear = now.getFullYear();
                leftMonth = Math.max(0, now.getMonth() - 1);
            }
            if (openEnd) {
                const [ey, em] = openEnd.split('-').map(Number);
                rightYear = ey;
                rightMonth = em - 1;
            } else {
                rightYear = leftYear;
                rightMonth = leftMonth < 11 ? leftMonth + 1 : 0;
                if (leftMonth === 11) rightYear++;
            }
            keepLeftFirst();
        },

        /** Moves each column onto its end of the range, so the months follow the text. A blank end stays put. */
        followRange(startIso: string, endIso: string): void {
            if (startIso) {
                const [y, m] = startIso.split('-').map(Number);
                leftYear = y;
                leftMonth = m - 1;
            }
            if (endIso) {
                const [y, m] = endIso.split('-').map(Number);
                rightYear = y;
                rightMonth = m - 1;
            }
        },
    };
}

export type CalendarPair = ReturnType<typeof createCalendarPair>;
