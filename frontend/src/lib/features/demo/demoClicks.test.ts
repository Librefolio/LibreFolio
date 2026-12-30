// @vitest-environment jsdom
/** The presses of the recording and of the visit of the site (`e2e/fixtures/demoClicks.ts`), on a page made here. */
import type {Page} from '@playwright/test';
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {pressAsking, pressEverything} from '../../../../e2e/fixtures/demoClicks';
import type {Walk} from '../../../../e2e/fixtures/demoPages';
import type {Place} from '../../../../e2e/fixtures/demoPlaces';

/** A page of the browser that is this document: `press` clicks here, and what is asked is counted. */
function fakeWalk(draw: () => void, url = 'about:blank') {
    const pressed: string[] = [];
    const find = (name: string) => document.querySelector<HTMLElement>(`[data-testid="${name}"]`);
    const page = {
        evaluate: async (run: (given: unknown) => unknown, given: unknown) => run(given),
        url: () => url,
        keyboard: {press: async () => document.querySelectorAll('[role="dialog"], [data-testid*="-option-"]').forEach((one) => one.remove())},
    } as unknown as Page;
    const walk: Walk = {
        page,
        step: '',
        settle: async () => {},
        async go(step) {
            walk.step = step;
            draw();
        },
        async press(name) {
            find(name)!.click();
        },
    };
    document.addEventListener('click', ({target}) => pressed.push((target as HTMLElement).dataset.testid ?? `~${(target as HTMLElement).tagName.toLowerCase()}`));
    return {walk, pressed};
}
const button = (name: string, onclick: () => void = () => {}, parent: Element = document.body) => {
    const one = document.createElement('button');
    one.dataset.testid = name;
    one.onclick = onclick;
    parent.append(one);
    return one;
};
const dialog = () => {
    const one = document.createElement('div');
    one.setAttribute('role', 'dialog');
    button('inside-the-dialog', undefined, one);
    document.body.append(one);
};

describe('the presses', () => {
    const place: Place = {route: '/x', ready: 'x', opens: ['fold-*'], asks: {'switch-*': 'again', 'history-*': 'close', edit: 'reopen'}};
    let stop: AbortController;
    const listen = document.addEventListener.bind(document);

    beforeEach(() => {
        stop = new AbortController();
        document.addEventListener = ((type: string, run: EventListener) => listen(type, run, {signal: stop.signal})) as typeof document.addEventListener;
        HTMLElement.prototype.checkVisibility = function () {
            return !this.closest('[hidden]');
        };
    });
    afterEach(() => {
        stop.abort();
        document.addEventListener = listen;
        document.body.replaceChildren();
        Reflect.deleteProperty(HTMLElement.prototype, 'checkVisibility');
        vi.unstubAllGlobals();
    });

    it('leave nothing for the page opened next, not even a choice that the app saves as it leaves', async () => {
        const kept = new Map<string, string>();
        for (const name of ['localStorage', 'sessionStorage']) vi.stubGlobal(name, {clear: () => kept.clear()});
        const found: (string | undefined)[] = [];
        let isPending = false;
        const leave = () => {
            if (isPending) kept.set('view', 'chosen');
            isPending = false;
        };
        window.addEventListener('pagehide', leave, {signal: stop.signal});
        const {walk} = fakeWalk(() => {
            window.dispatchEvent(new Event('pagehide'));
            found.push(kept.get('view'));
            document.body.replaceChildren();
            for (const name of ['edit', 'edit-more']) button(name, () => (isPending = true));
        }, 'http://localhost/x');
        await pressAsking(walk, {route: '/x', ready: 'x', asks: {'edit*': 'reopen'}});
        expect(found).toEqual([undefined, undefined]);
    });

    it('of the recording are those that ask, each from the page as it opens, the ones in a fold too', async () => {
        let opened = 0;
        const {walk, pressed} = fakeWalk(() => {
            opened += 1;
            document.body.replaceChildren();
            button('fold-a', () => button('switch-2'));
            button('switch-1');
            button('history-x', dialog);
            button('edit');
            button('something-else');
        });
        expect(await pressAsking(walk, place)).toEqual(['switch-1', 'history-x', 'edit', 'switch-2']);
        // The edit changes the page: it is opened again, its fold too, and the switches are left as they were.
        expect(pressed).toEqual(['fold-a', 'switch-1', 'switch-1', 'history-x', 'edit', 'fold-a', 'switch-2', 'switch-2']);
        expect(opened).toBe(2);
    });

    it('of the site are all those there, what a press unfolds after them, and never what is inside a dialog', async () => {
        let questions = 0;
        let opened = 0;
        const {walk, pressed} = fakeWalk(() => {
            opened += 1;
            document.body.replaceChildren();
            button('more', () => button('unfolded', () => button('two-presses-away')));
            button('row-1');
            button('row-2');
            button('opens-a-dialog', dialog);
            button('filter-switch', () => (questions += 1));
            button('view', () => (questions += 1));
            button('currency', () => ['EUR', 'USD', 'GBP'].forEach((code) => button(`x-select-option-${code}`).setAttribute('aria-selected', String(code === 'EUR'))));
            button('risk-l3-docs');
            button('gone').disabled = true;
            document.body.append(document.createElement('summary'));
        });
        const after: string[] = [];
        const lost: string[] = [];
        const counted = await pressEverything(walk, place, undefined, {asked: async () => questions, after: async (name) => (after.push(name), true), lost: (name) => lost.push(name)});
        expect(counted.pressed).toEqual(['more', 'row-*', 'opens-a-dialog', 'filter-switch', 'view', 'currency', '~<summary>', 'unfolded', 'currency *-select-option-*']);
        expect(counted.left).toEqual({'it opens the guide in another tab': ['risk-l3-docs']});
        expect(after).toEqual(['more', 'row-1', 'opens-a-dialog', 'filter-switch', 'view', 'currency', '~<summary>', 'unfolded', 'x-select-option-USD']);
        expect(pressed.filter((name) => ['row-2', 'inside-the-dialog', 'two-presses-away', 'risk-l3-docs', 'gone'].includes(name))).toEqual([]);
        expect(
            pressed.filter((name) => ['filter-switch', 'view'].includes(name)),
            'a filter is undone, a view stays',
        ).toEqual(['filter-switch', 'filter-switch', 'view']);
        // A dialog and a list are closed, and the list is opened again for its entry: the page is always the first one.
        expect(opened).toBe(1);
        expect(lost).toEqual([]);
    });

    it('leave what this site is not recorded for, say it, and still press another entry of the same list', async () => {
        const chosenFrom = async (codes: string[]) => {
            const {walk} = fakeWalk(() => {
                document.body.replaceChildren();
                button('currency', () => codes.forEach((code) => button(`x-select-option-${code}`).setAttribute('aria-selected', String(code === 'EUR'))));
            });
            const after: string[] = [];
            const {left} = await pressEverything(walk, place, undefined, {asked: async () => 0, after: async (name) => (after.push(name), true), lost: () => {}, absent: ['x-select-option-USD']});
            return {after, left};
        };
        const left = {'this site is not recorded for it': ['currency x-select-option-USD']};
        expect(await chosenFrom(['EUR', 'USD'])).toEqual({after: ['currency'], left});
        expect(await chosenFrom(['EUR', 'USD', 'GBP'])).toEqual({after: ['currency', 'x-select-option-GBP'], left});
    });

    it('try a filter on the page as it opens, not on the choices pressed before it', async () => {
        const asked: string[] = [];
        let view = '';
        const {walk} = fakeWalk(() => {
            document.body.replaceChildren();
            view = 'now';
            button('view-history', () => asked.push((view = 'history')));
            button('filter-switch', () => asked.push(`filter on ${view}`));
        });
        await pressEverything(walk, place, undefined, {asked: async () => asked.length, after: async () => true, lost: () => {}});
        expect(asked).toEqual(['history', 'filter on now', 'filter on now']);
    });

    it('open the settings of the charts on the page as it opens: another view would ask them for its own preview', async () => {
        const asked: string[] = [];
        let view = '';
        const {walk} = fakeWalk(() => {
            document.body.replaceChildren();
            view = 'prices';
            button('fx-global-view-calendar-return', () => asked.push((view = 'rolling')));
            button('fx-chart-settings-button', () => asked.push(`settings on ${view}`));
        });
        await pressEverything(walk, place, undefined, {asked: async () => asked.length, after: async () => true, lost: () => {}});
        expect(asked).toEqual(['rolling', 'settings on prices']);
    });

    it('name what unfolded a control: the bar still says what it said of that one', async () => {
        const {walk} = fakeWalk(() => {
            document.body.replaceChildren();
            button('export', () => button('toast-dismiss'));
        });
        const after: Array<[string, string | undefined]> = [];
        await pressEverything(walk, place, undefined, {asked: async () => 0, after: async (name, opener) => (after.push([name, opener]), name !== 'export'), lost: () => {}});
        expect(after).toEqual([
            ['export', undefined],
            ['toast-dismiss', 'export'],
        ]);
    });

    it('leave what needs two other presses, and say it', async () => {
        const {walk} = fakeWalk(() => {
            document.body.replaceChildren();
            let isChosen = false;
            button('first', () => (isChosen = true));
            button('second', () => isChosen && button('both'));
            button('told-by-the-bar');
        });
        const lost: string[] = [];
        const {pressed, left} = await pressEverything(walk, place, undefined, {asked: async () => 0, after: async (name) => name !== 'told-by-the-bar', lost: (name) => lost.push(name)});
        expect(pressed).toEqual(['first', 'second', 'told-by-the-bar']);
        expect(left).toEqual({'more than one press away': ['both']});
        expect(lost).toEqual([]);
    });

    it('that find a control gone say so', async () => {
        let isFirst = true;
        const {walk} = fakeWalk(() => {
            document.body.replaceChildren();
            button('first');
            if (isFirst) button('only-once');
            isFirst = false;
        });
        const lost: string[] = [];
        await pressEverything(walk, place, undefined, {asked: async () => 0, after: async (name) => name !== 'first', lost: (name) => lost.push(name)});
        expect(lost).toEqual(['only-once']);
    });
});
