/**
 * `utils/katexLoader.svelte.ts` (FS-A2): KaTeX and its style are fetched by the first formula, once, and by nothing
 * else. Each case loads fresh modules, so each starts with KaTeX never asked for.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';

/** How many times the `katex` module was really asked for, and whether the next request fails. */
const requests = vi.hoisted(() => ({count: 0, fail: false}));

async function fresh() {
    vi.resetModules();
    vi.doMock('katex', async () => {
        requests.count += 1;
        if (requests.fail) throw new Error('offline');
        return vi.importActual('katex');
    });
    const math = await import('$lib/utils/inlineMath');
    const loader = await import('$lib/utils/katexLoader.svelte');
    return {...math, ...loader};
}

beforeEach(() => {
    requests.count = 0;
    requests.fail = false;
});
afterEach(() => {
    vi.doUnmock('katex');
    vi.restoreAllMocks();
});

describe('the first load of KaTeX', () => {
    it.each(['Gain and loss', 'Price in $', '$ 5 fee', ''])('a text without a $…$ pair never asks for it: %j', async (text) => {
        const {renderInlineMath, renderInlineMathText} = await fresh();

        expect(renderInlineMath(text)).toBe(text);
        expect(renderInlineMathText(text)).toBe(text);
        await new Promise((resolve) => setTimeout(resolve, 0));
        expect(requests.count).toBe(0);
    });

    it('gives the escaped source while it loads, asks once for any number of formulas, then typesets', async () => {
        const {renderInlineMathText, loadKatex} = await fresh();

        expect(renderInlineMathText('<b> $x^2$ and $y$')).toBe('&lt;b&gt; $x^2$ and $y$');
        expect(renderInlineMathText('$z$')).toBe('$z$');
        expect(loadKatex(), 'one promise for every caller').toBe(loadKatex());
        await loadKatex();

        const html = renderInlineMathText('<b> $x^2$');
        expect(html).toContain('class="katex"');
        expect(html.startsWith('&lt;b&gt; ')).toBe(true);
        expect(requests.count).toBe(1);
    });

    it('a failed load leaves the source, rejects nothing and is asked again by the next formula', async () => {
        const warn = vi.spyOn(console, 'warn').mockImplementation(() => {});
        const {renderInlineMath, loadKatex, whenKatexReady} = await fresh();
        requests.fail = true;
        const waiting = vi.fn();
        whenKatexReady(waiting);

        await expect(loadKatex()).resolves.toBeUndefined();
        expect(warn).toHaveBeenCalledTimes(1);

        requests.fail = false;
        expect(renderInlineMath('$x$')).toBe('$x$');
        await loadKatex();
        expect(renderInlineMath('$x$')).toContain('class="katex"');
        expect(waiting, 'who waited through the failure is still told, once').toHaveBeenCalledTimes(1);
    });

    it('calls back who waits, unless it stopped waiting; a caller that comes later has nothing to wait for', async () => {
        const {whenKatexReady, loadKatex} = await fresh();
        const waiting = vi.fn();
        const gone = vi.fn();

        whenKatexReady(waiting);
        whenKatexReady(gone)?.();
        await loadKatex();

        expect(waiting).toHaveBeenCalledTimes(1);
        expect(gone).not.toHaveBeenCalled();
        expect(whenKatexReady(vi.fn())).toBeNull();
    });
});
