/**
 * The broker each report of a BRIM upload goes to: what is chosen already, and when the upload can start.
 */
import {describe, expect, it} from 'vitest';
import {allReportsAssigned, initialBrokerAssignments} from './brimAssignments';

const brokers = [{id: 11}, {id: 22}, {id: 33}];

describe('initialBrokerAssignments', () => {
    it('preselects the only broker the user can upload to, viewer brokers excluded', () => {
        const assignments = initialBrokerAssignments(2, brokers, new Set([11, 33]));

        expect([...assignments]).toEqual([
            [0, 22],
            [1, 22],
        ]);
    });

    it.each([
        ['several brokers are editable', new Set([11])],
        ['no broker is editable', new Set([11, 22, 33])],
    ])('leaves every report unassigned when %s', (_case, viewerBrokerIds) => {
        const assignments = initialBrokerAssignments(2, brokers, viewerBrokerIds);

        expect([...assignments]).toEqual([
            [0, null],
            [1, null],
        ]);
    });
});

describe('allReportsAssigned', () => {
    it('needs at least one report', () => {
        expect(allReportsAssigned(0, new Map())).toBe(false);
    });

    it('needs a broker on every report', () => {
        const partly = new Map([
            [0, 22],
            [1, null],
        ]);
        const fully = new Map([
            [0, 22],
            [1, 33],
        ]);

        expect(allReportsAssigned(2, partly)).toBe(false);
        expect(allReportsAssigned(2, fully)).toBe(true);
    });
});
