// @vitest-environment jsdom
/**
 * demoBoot, the clicks that stop at the demo's script: a link to a file of the API, which the browser follows by itself, and
 * the button to sign out, or the app would add its own red message to what the bar says.
 */
import {afterAll, beforeAll, beforeEach, expect, it, vi} from 'vitest';
import type {DemoNotices} from './demoNotice';

await vi.hoisted(async () => {
    const {DEMO_PREFIX} = await import('../../../../scripts/demo/build.mjs');
    Object.assign(globalThis, {__LF_DEMO_PREFIX__: DEMO_PREFIX});
});

const page = globalThis as unknown as {__lfDemo: DemoNotices};
/** What the app hears of a click: its own listeners are on the page, after the demo's. */
const heard = vi.fn();

beforeAll(async () => {
    vi.stubGlobal('fetch', vi.fn());
    vi.stubGlobal('XMLHttpRequest', class {});
    vi.stubGlobal('Date', Date);
    await import('./demoBoot');
    for (const name of ['click', 'auxclick']) document.addEventListener(name, heard);
});
afterAll(() => vi.unstubAllGlobals());
beforeEach(() => {
    document.body.innerHTML = '';
    heard.mockClear();
    page.__lfDemo.clearNotices();
});

function link(href: string, inside = ''): HTMLAnchorElement {
    const anchor = Object.assign(document.createElement('a'), {href, innerHTML: inside});
    document.body.append(anchor);
    return anchor;
}
const press = (target: Element, name = 'click') => target.dispatchEvent(new MouseEvent(name, {bubbles: true, cancelable: true, composed: true}));

it.each([
    ['a file', () => link('/api/v1/uploads/file/1?download=true')],
    ['the same with its whole address', () => link(`${location.origin}/api/v1/backup/instance/jobs/1/file`)],
    ['the icon inside the link', () => link('/api/v1/uploads/file/1', '<span><b>x</b></span>').querySelector('b')!],
])('%s of the API: the click stops, the app does not hear it, the bar is told', (_case, target) => {
    expect(press(target()), 'the browser would have followed it').toBe(false);
    expect(heard).not.toHaveBeenCalled();
    expect(page.__lfDemo.notice).toEqual({kind: 'download'});
});

it('a link the app makes and clicks by itself stops too, and so does the middle button', () => {
    const made = link('/api/v1/users/me/export');
    made.download = 'export.zip';
    made.click();
    expect(heard).not.toHaveBeenCalled();
    page.__lfDemo.clearNotices();
    expect(press(made, 'auxclick')).toBe(false);
    expect(page.__lfDemo.notice).toEqual({kind: 'download'});
});

function signOut(): HTMLButtonElement {
    const button = Object.assign(document.createElement('button'), {innerHTML: '<svg></svg><span>x</span>'});
    button.dataset.testid = 'logout-button';
    document.body.append(button);
    return button;
}

it.each([
    ['the button', () => signOut()],
    ['its icon', () => signOut().querySelector('svg')!],
])('to sign out, %s: the click stops, the app does not hear it, the bar is told', (_case, target) => {
    press(target());
    expect(heard).not.toHaveBeenCalled();
    expect(page.__lfDemo.notice).toEqual({kind: 'signed_in'});
});

it('the middle button on it does nothing, as in the app', () => {
    press(signOut(), 'auxclick');
    expect(heard).toHaveBeenCalledOnce();
    expect(page.__lfDemo.notice).toBeNull();
});

it.each([
    ['a page of the app', () => link('/assets/1')],
    ['a file the page made', () => link('blob:http://localhost/1')],
    ['another site', () => link('https://elsewhere.example/api/v1/file')],
    ['no link', () => document.body.appendChild(document.createElement('button'))],
])('%s goes as it went', (_case, target) => {
    const element = target();
    // jsdom does not navigate: the click must only reach the app untouched.
    element.addEventListener('click', (event) => expect(event.defaultPrevented).toBe(false));
    press(element);
    expect(heard).toHaveBeenCalledOnce();
    expect(page.__lfDemo.notice).toBeNull();
});
