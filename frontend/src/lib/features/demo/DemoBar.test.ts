// @vitest-environment jsdom
/**
 * The demo's bar (SD-3): what it reads from the demo's first script, when it goes back to normal, its two links, and the
 * height it gives the rest of the app. The words are tested in `demoBarText.test.ts`; here `$lib/i18n` is an identity
 * translator. jsdom lays nothing out, so where the bar and the app end up on screen is not tested here.
 */
import {readFileSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {readable} from 'svelte/store';
import {tick} from 'svelte';
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, render, screen, waitFor} from '$test/component';
import {currentLanguage} from '$lib/stores/app/language';
import {PUBLIC_PROJECT_URL} from '$lib/features/support/supportLinks';
import {fetchReport, peekReport, resetPortfolioCache} from '$lib/stores/portfolio/portfolioStore.svelte';
import {assetChartAnswers, clearAssetPageAnswers, comparisonSeriesAnswers, fxSignalAnswers} from '$lib/stores/signalResultCache';
import {createNoticeBoard} from './demoNotice';

type Navigation = {from: {url: URL} | null; to: {url: URL} | null};
const navigation = vi.hoisted(() => ({leaving: [] as ((nav: unknown) => void)[]}));

vi.mock('$app/navigation', () => ({onNavigate: (callback: (nav: unknown) => void) => void navigation.leaving.push(callback)}));
const report = vi.hoisted(() => vi.fn(async () => ({summary: null})));
vi.mock('$lib/api', async (original) => ({...(await original<typeof import('$lib/api')>()), zodiosApi: {get_portfolio_report_api_v1_portfolio_report_post: report}}));
vi.mock('$lib/i18n', async () => {
    const {writable} = await import('svelte/store');
    return {_: readable((key: string) => key), locale: writable('en'), DEFAULT_LOCALE: 'en', SUPPORTED_LOCALES: ['en', 'it', 'fr', 'es'], LOCALE_NAMES: {}, LOCALE_FLAGS: {}, saveLocalePreference: () => undefined};
});

interface DemoGlobals {
    __lfDemo?: {notice?: unknown; clearNotices?: () => void};
    __LF_DEMO_MANIFEST__?: {recordedOn: string};
}
const demo = globalThis as unknown as DemoGlobals;

const links = (body: unknown, ok = true) => vi.fn(async () => ({ok, json: async () => body}) as unknown as Response);
const announce = async (notice: unknown) => {
    window.dispatchEvent(new CustomEvent('lf-demo-notice', {detail: notice}));
    await tick();
};
const leave = (from: string, to: string) => {
    const nav: Navigation = {from: {url: new URL(from, 'https://demo.test')}, to: {url: new URL(to, 'https://demo.test')}};
    for (const callback of navigation.leaving) callback(nav);
};
const mount = async () => render((await import('./DemoBar.svelte')).default);
const bar = () => screen.getByTestId('demo-bar');

beforeEach(() => {
    navigation.leaving.length = 0;
    demo.__lfDemo = {notice: null, clearNotices: vi.fn()};
    demo.__LF_DEMO_MANIFEST__ = {recordedOn: '2027-02-11'};
    vi.stubGlobal('fetch', links(null, false));
    currentLanguage.set('en');
});
afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
    delete demo.__lfDemo;
    delete demo.__LF_DEMO_MANIFEST__;
});

describe('the notice it shows', () => {
    it('is the normal bar when the demo has nothing to say', async () => {
        await mount();
        expect(bar().getAttribute('data-state')).toBe('normal');
        expect(bar().textContent).toContain('demoBar.headline');
        expect(bar().textContent).toContain('demoBar.data');
        expect(bar().textContent).toContain('legal.disclaimerShort');
    });

    it('is the one already standing when the bar arrives', async () => {
        demo.__lfDemo = {notice: {kind: 'filter'}, clearNotices: vi.fn()};
        await mount();
        expect(bar().getAttribute('data-state')).toBe('filter');
    });

    it('follows every change, and goes back to normal', async () => {
        await mount();
        for (const notice of [{kind: 'period', start: '2027-01-11', end: '2027-02-11'}, {kind: 'filter'}, {kind: 'curve', indexes: ['World']}, {kind: 'example'}, {kind: 'download'}, {kind: 'signed_in'}]) {
            await announce(notice);
            expect(bar().getAttribute('data-state')).toBe(notice.kind);
            expect(bar().textContent).toContain(`demoBar.notice.${notice.kind === 'signed_in' ? 'signedIn' : notice.kind}.title`);
            expect(bar().textContent).not.toContain('legal.disclaimerShort');
        }
        await announce(null);
        expect(bar().getAttribute('data-state')).toBe('normal');
    });

    it('draws no second line under a notice of one sentence', async () => {
        await mount();
        for (const kind of ['missing', 'read_only'] as const) {
            await announce({kind});
            expect(bar().getAttribute('data-state')).toBe(kind);
            expect(screen.queryByTestId('demo-bar-body'), kind).toBeNull();
        }
        await announce(null);
        expect(screen.getByTestId('demo-bar-body').textContent).toContain('legal.disclaimerShort');
    });

    it('works without the first script: no notice, no day, nothing thrown', async () => {
        delete demo.__lfDemo;
        delete demo.__LF_DEMO_MANIFEST__;
        await mount();
        expect(bar().getAttribute('data-state')).toBe('normal');
        expect(bar().textContent).not.toContain('demoBar.data');
        expect(() => leave('/assets', '/fx')).not.toThrow();
    });

    it('stops listening once it is gone', async () => {
        const removed = vi.spyOn(window, 'removeEventListener');
        const {unmount} = await mount();
        unmount();
        expect(removed.mock.calls.map(([type]) => type)).toContain('lf-demo-notice');
        removed.mockRestore();
    });
});

describe('an answer the app already has', () => {
    // The first script sees only what is asked: a page drawn again from the app's memory would keep a notice no longer true.
    const PERIOD = {kind: 'period', start: '2027-01-11', end: '2027-02-11'} as const;
    const FILTER = {kind: 'filter'} as const;
    const euro = () => fetchReport([1], undefined, undefined, 'EUR');
    const board = () => createNoticeBoard((notice) => window.dispatchEvent(new CustomEvent('lf-demo-notice', {detail: notice})));

    beforeEach(() => {
        resetPortfolioCache();
        report.mockClear();
    });
    afterEach(() => {
        clearAssetPageAnswers();
        fxSignalAnswers.clear();
    });

    it('is asked again after each change of the notice, and only then', async () => {
        await mount();
        const notices = board();
        const asked = async (families: Array<[string, typeof PERIOD | typeof FILTER | null]>, times: number, when: string) => {
            notices.answered(notices.ask(), families);
            report.mockClear();
            await euro();
            await euro();
            expect(report, when).toHaveBeenCalledTimes(times);
        };
        await euro();
        await asked([['report', null]], 0, 'an exact answer, no notice before it');
        await asked([['report', PERIOD]], 1, 'a notice lit');
        await asked([['report', {...PERIOD}]], 0, 'the same notice');
        await asked([['report', FILTER]], 1, 'another notice');
        await asked([['report', null]], 1, 'the notice gone');
        notices.tell(FILTER);
        await euro();
        report.mockClear();
        notices.clearNotices();
        await euro();
        expect(report, 'the notices taken away by the change of page').toHaveBeenCalledTimes(1);
    });

    it('stays on screen until the new one comes', async () => {
        await mount();
        await euro();
        await announce(FILTER);
        expect(peekReport([1], undefined, undefined, 'EUR')).toEqual({report: {summary: null}, stale: true});
    });

    it('is asked again when the notice was there before the bar', async () => {
        demo.__lfDemo = {notice: FILTER, clearNotices: vi.fn()};
        await euro();
        await mount();
        expect(peekReport([1], undefined, undefined, 'EUR')?.stale).toBe(true);
    });

    it('is left alone by a bar that arrives with nothing to say', async () => {
        await euro();
        await mount();
        expect(peekReport([1], undefined, undefined, 'EUR')?.stale).toBe(false);
    });

    it('of the indicators of an asset or a pair is asked again too', async () => {
        await mount();
        assetChartAnswers.set('asset', [1], {items: []});
        comparisonSeriesAnswers.set('peers', [1], {} as never);
        fxSignalAnswers.set('pair', [1], []);
        await announce(PERIOD);
        expect([assetChartAnswers.size, comparisonSeriesAnswers.size, fxSignalAnswers.size]).toEqual([0, 0, 0]);
    });
});

describe('leaving a page', () => {
    it('takes the notices away when the address changes page, not when only a filter in it does', async () => {
        await mount();
        leave('/dashboard?period=1y', '/dashboard?period=3m');
        expect(demo.__lfDemo?.clearNotices).not.toHaveBeenCalled();
        leave('/dashboard', '/assets');
        expect(demo.__lfDemo?.clearNotices).toHaveBeenCalledTimes(1);
    });
});

describe('the links', () => {
    it.each([
        ['en', 'user/installation/'],
        ['it', 'it/user/installation/'],
        ['fr', 'fr/user/installation/'],
        ['es', 'es/user/installation/'],
    ] as const)('%s: to install it yourself opens the public guide in that language, in a new tab', async (language, page) => {
        currentLanguage.set(language);
        await mount();
        const link = screen.getByTestId('demo-bar-install');
        expect(link.getAttribute('href')).toBe(`${PUBLIC_PROJECT_URL}${page}`);
        expect(link.getAttribute('target')).toBe('_blank');
        expect(link.getAttribute('rel')).toContain('noopener');
    });

    it('shows the button only when the file beside the demo gives its address, and it opens that one in a new tab', async () => {
        const fetched = links({cloud: 'https://cloud.example/'});
        vi.stubGlobal('fetch', fetched);
        await mount();
        const button = await screen.findByTestId('demo-bar-cloud');
        expect(button.getAttribute('href')).toBe('https://cloud.example/');
        expect(button.getAttribute('target')).toBe('_blank');
        expect(button.getAttribute('rel')).toContain('noopener');
        expect(fetched).toHaveBeenCalledWith('/demo/links.json', {cache: 'no-cache'});
    });

    it('says to who cannot see it that a link opens a new tab, and where the button goes', async () => {
        vi.stubGlobal('fetch', links({cloud: 'https://cloud.example/'}));
        await mount();
        expect((await screen.findByTestId('demo-bar-cloud')).textContent?.replaceAll(/\s+/g, ' ').trim()).toBe('demoBar.cloud (demoBar.cloudNewTab)');
        expect(screen.getByTestId('demo-bar-install').textContent?.replaceAll(/\s+/g, ' ').trim()).toBe('demoBar.install (demoBar.newTab)');
        // The logo says nothing the words do not.
        expect(screen.getByTestId('demo-bar-cloud').querySelector('img')?.getAttribute('alt')).toBe('');
    });

    it('has a short sentence for a narrow screen beside the button alone; a notice says its own whole, and the two choices stay', async () => {
        await mount();
        await tick();
        expect(screen.queryByTestId('demo-bar-short'), 'no button').toBeNull();
        cleanup();
        vi.stubGlobal('fetch', links({cloud: 'https://cloud.example/'}));
        await mount();
        expect((await screen.findByTestId('demo-bar-short')).textContent).toBe('demoBar.simulated legal.disclaimerShort');
        expect(screen.getByTestId('demo-bar-body').textContent, 'the whole sentence is there for a wide one').toContain('demoBar.data');
        await announce({kind: 'example'});
        expect(screen.queryByTestId('demo-bar-short')).toBeNull();
        expect(screen.getByTestId('demo-bar-body').textContent).toContain('demoBar.notice.example.body');
        for (const choice of ['demo-bar-install', 'demo-bar-cloud']) expect(screen.getByTestId(choice).className, choice).not.toContain('hidden');
    });

    it.each([
        ['there is no file', links(null, false)],
        [
            'the server answers a page instead',
            vi.fn(async () => ({
                ok: true,
                json: async () => {
                    throw new SyntaxError('not JSON');
                },
            })) as unknown as typeof fetch,
        ],
        ['the address is not a secure one', links({cloud: 'javascript:alert(1)'})],
        ['the file names none', links({})],
        ['the request fails', vi.fn(async () => Promise.reject(new TypeError('offline')))],
    ])('shows none when %s', async (_case, fetched) => {
        vi.stubGlobal('fetch', fetched);
        await mount();
        await waitFor(() => expect(fetched).toHaveBeenCalled());
        await tick();
        expect(screen.queryByTestId('demo-bar-cloud')).toBeNull();
    });
});

describe('the room it takes', () => {
    it('tells the page its height while it is on screen, and takes it back', async () => {
        const {unmount} = await mount();
        const root = document.documentElement;
        expect(root.classList.contains('lf-demo-bar')).toBe(true);
        expect(root.style.getPropertyValue('--lf-demo-bar')).toMatch(/px$/);
        unmount();
        expect(root.classList.contains('lf-demo-bar')).toBe(false);
        expect(root.style.getPropertyValue('--lf-demo-bar')).toBe('');
    });
});

describe('the parts of the app it moves', () => {
    const source = (file: string) => readFileSync(path.join(path.dirname(fileURLToPath(import.meta.url)), '../../..', file), 'utf8');

    // The bar moves them from its own style sheet, so a renamed hook would fail silently.
    it.each([
        ['lib/components/layout/Header.svelte', 'data-testid="app-header"'],
        ['routes/(app)/+layout.svelte', 'data-testid="app-shell"'],
        ['lib/components/ui/feedback/ToastContainer.svelte', 'data-testid="toast-region"'],
        ['lib/components/ui/modals/ModalBase.svelte', 'class="modal-backdrop"'],
        ['lib/features/settings/SettingsCategoryNav.svelte', '}-category-nav"'],
        ['lib/features/settings/SettingsCategoryNav.svelte', '}-mobile-category-box"'],
    ])('%s still has %s', (file, hook) => {
        expect(source(file)).toContain(hook);
    });

    it('the layout asks for the bar in the demo build only', () => {
        const layout = source('routes/(app)/+layout.svelte');
        expect(layout).toContain("__LF_DEMO__ ? import('$lib/features/demo/DemoBar.svelte') : null");
        expect(layout).not.toMatch(/import\s+\w+\s+from\s+'\$lib\/features\/demo\//);
    });
});
