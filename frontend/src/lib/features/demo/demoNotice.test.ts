/** demoNotice: which notice the bar shows, as answers come in and pages change. */
import {describe, expect, it, vi} from 'vitest';
import {createNoticeBoard, type DemoNotice} from './demoNotice';

const JANUARY: DemoNotice = {kind: 'period', start: '2027-01-11', end: '2027-02-11'};
const YEAR: DemoNotice = {kind: 'period', start: '2026-02-11', end: '2027-02-11'};
const EXAMPLE: DemoNotice = {kind: 'example'};

function board() {
    const changed = vi.fn<(notice: DemoNotice | null) => void>();
    const notices = createNoticeBoard(changed);
    const answer = (family: string, notice: DemoNotice | null) => notices.answered(notices.ask(), [[family, notice]]);
    return {notices, changed, answer};
}

it('starts with nothing to say', () => {
    const {notices, changed} = board();
    expect(notices.notice).toBeNull();
    expect(changed).not.toHaveBeenCalled();
});

describe('the notice of a family', () => {
    it('is told, and goes away with an exact answer of the same family', () => {
        const {notices, changed, answer} = board();
        answer('report', JANUARY);
        expect(notices.notice).toEqual(JANUARY);
        answer('report', null);
        expect(notices.notice).toBeNull();
        expect(changed.mock.calls).toEqual([[JANUARY], [null]]);
    });

    it('stays when another family is answered exactly', () => {
        const {notices, answer} = board();
        answer('risk stress', EXAMPLE);
        answer('report', null);
        answer('risk simulation', null);
        expect(notices.notice).toEqual(EXAMPLE);
    });

    it('is replaced by the next one of the same family', () => {
        const {notices, answer} = board();
        answer('report', JANUARY);
        answer('report', YEAR);
        expect(notices.notice).toEqual(YEAR);
        answer('report', null);
        expect(notices.notice).toBeNull();
    });
});

it('the most recent one is shown, and the one before comes back when it goes', () => {
    const {notices, answer} = board();
    answer('report', JANUARY);
    answer('risk stress', EXAMPLE);
    expect(notices.notice).toEqual(EXAMPLE);
    answer('risk stress', null);
    expect(notices.notice).toEqual(JANUARY);
});

it('one said again by an old card does not pass before a newer one', () => {
    const {notices, answer} = board();
    answer('report', JANUARY);
    answer('risk stress', EXAMPLE);
    answer('report', {...JANUARY});
    expect(notices.notice).toEqual(EXAMPLE);
});

it('figures of another period are told before a line that follows the days chosen, whichever came last', () => {
    const {notices, answer} = board();
    answer('report', JANUARY);
    answer('changes', {kind: 'series'});
    expect(notices.notice).toEqual(JANUARY);
    answer('report', null);
    expect(notices.notice).toEqual({kind: 'series'});
    answer('risk stress', EXAMPLE);
    expect(notices.notice, 'any other: the most recent').toEqual(EXAMPLE);
    answer('risk stress', null);
    answer('changes', null);
    expect(notices.notice).toBeNull();
});

it('one answer speaks for several families', () => {
    const {notices, answer} = board();
    notices.answered(notices.ask(), [
        ['risk kpi', EXAMPLE],
        ['risk var', null],
    ]);
    answer('risk var', null);
    expect(notices.notice).toEqual(EXAMPLE);
});

it('a late answer to an old question does not speak over a newer one', () => {
    const {notices} = board();
    const old = notices.ask();
    const recent = notices.ask();
    notices.answered(recent, [['report', null]]);
    notices.answered(old, [['report', JANUARY]]);
    expect(notices.notice).toBeNull();
});

describe('what the visitor did', () => {
    it('comes first, done twice too', () => {
        const {notices, answer} = board();
        notices.tell({kind: 'download'});
        answer('report', JANUARY);
        expect(notices.notice).toEqual(JANUARY);
        notices.tell({kind: 'download'});
        expect(notices.notice).toEqual({kind: 'download'});
        notices.tell({kind: 'signed_in'});
        expect(notices.notice).toEqual({kind: 'signed_in'});
    });
});

it('on another page nothing is left, and the change is told once', () => {
    const {notices, changed, answer} = board();
    answer('report', JANUARY);
    notices.tell({kind: 'download'});
    changed.mockClear();
    notices.clearNotices();
    notices.clearNotices();
    expect(notices.notice).toBeNull();
    expect(changed.mock.calls).toEqual([[null]]);
    answer('report', JANUARY);
    expect(notices.notice).toEqual(JANUARY);
});

it('the same notice said again changes nothing', () => {
    const {changed, answer} = board();
    answer('report', JANUARY);
    answer('report', {...JANUARY});
    expect(changed).toHaveBeenCalledOnce();
});
