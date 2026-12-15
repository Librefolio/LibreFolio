/**
 * PERF-1 wiring: the user's «Ricarica» of the FX list, an FX pair, the asset list and an asset page reads the
 * configured FX routes again.
 *
 * The routes last the session (`fxRoutesStore`), so a page's refresh has to age them (`invalidateFxRoutes()`) before it
 * reads: without that it redraws the routes held, with no error anywhere. A reload the page starts by itself
 * (`handleRefresh`: after a sync, a new period, a new pair) does not.
 *
 * Mounting four route pages loads dozens of endpoints, so this is proven from the source with its comments blanked, each
 * check scoped to the body of one handler: a floor, not a proof. What invalidating does is `fxRoutesStore.test.ts`'s.
 */
import {describe, expect, it} from 'vitest';
import {readFileSync} from 'node:fs';

const ROUTES = '../../../routes/(app)/';
const STORE_IMPORT = /import\s*\{[^}]*(?<![\w$])invalidateFxRoutes(?![\w$])[^}]*\}\s*from\s*['"]\$lib\/stores\/reference\/fxRoutesStore['"]/;

/** A source with its comments blanked: a name in a comment is no code. `//` after `:` stays (`https://`). */
function withoutComments(source: string): string {
    const blank = (text: string, pattern: RegExp): string => text.replace(pattern, (found) => found.replace(/[^\n]/g, ' '));
    return blank(blank(blank(source, /<!--[\s\S]*?-->/g), /\/\*[\s\S]*?\*\//g), /(?<![:\\])\/\/[^\n]*/g);
}

/** The text from `open` (an opening bracket of `code`) to its closing one, brackets included; `null` when it never closes. */
function balanced(code: string, open: number): string | null {
    const pairs: Record<string, string> = {'(': ')', '{': '}', '[': ']'};
    const closer = pairs[code[open]];
    if (!closer) return null;
    let depth = 0;
    for (let index = open; index < code.length; index++) {
        if (code[index] === code[open]) depth++;
        else if (code[index] === closer && --depth === 0) return code.slice(open, index + 1);
    }
    return null;
}

/** The body, braces included, of `function name(…) {…}`; `null` when there is none. */
function bodyOf(code: string, name: string): string | null {
    const found = new RegExp(`(?<![\\w$])function\\s+${name}\\s*\\(`).exec(code);
    if (!found) return null;
    const paren = found.index + found[0].length - 1;
    const parameters = balanced(code, paren);
    if (parameters === null) return null;
    const brace = code.indexOf('{', paren + parameters.length);
    return brace === -1 ? null : balanced(code, brace);
}

/** The arguments, brackets included, of every call of `callee` (a pattern) in `code`. */
function argumentsOf(code: string, callee: string): string[] {
    return [...code.matchAll(new RegExp(`(?<![\\w$])${callee}\\s*\\(`, 'g'))].map((found) => balanced(code, found.index + found[0].length - 1) ?? '');
}

/** Where `code` first calls `name`, or -1. A method of another object (`x.name(…)`) is no call of it. */
function callAt(code: string, name: string): number {
    return code.search(new RegExp(`(?<![\\w$.])${name}\\s*\\(`));
}

const calls = (code: string, name: string): boolean => callAt(code, name) !== -1;

/** The `{…}` of `attribute` on the `<Button … />` that carries `testId`, whatever the order of its attributes. */
function buttonAttribute(code: string, testId: string, attribute: string): string | null {
    const marker = code.search(new RegExp(`data-testid=["']${testId}["']`));
    if (marker === -1) return null;
    let index = code.lastIndexOf('<Button', marker);
    if (index === -1) return null;
    let value: string | null = null;
    // Walk the opening tag, jumping over every `{…}` whole, so a `>` inside an arrow function does not end it.
    while (index < code.length && code[index] !== '>') {
        if (code[index] !== '{') {
            index++;
            continue;
        }
        const block = balanced(code, index);
        if (block === null) return null;
        if (new RegExp(`(?<![\\w-])${attribute}=$`).test(code.slice(0, index))) value = block;
        index += block.length;
    }
    // The tag walked is the one that holds the test id, not an earlier one.
    return index > marker ? value : null;
}

const page = (file: string): string => withoutComments(readFileSync(new URL(`${ROUTES}${file}`, import.meta.url), 'utf8'));

/** A body the check can trust: found, and holding a call it has whatever the lot does. */
function handler(code: string, name: string, control: string): string {
    const body = bodyOf(code, name);
    expect(body, `no function ${name}(…) {…} found`).not.toBeNull();
    expect(calls(body!, control), `control: ${name} calls ${control}(…), so its body was read`).toBe(true);
    return body!;
}

describe('PERF-1 wiring · the reader of a handler', () => {
    const SOURCE = `
        // function handleRefresh() { invalidateFxRoutes(); }
        async function handleRefreshAll(a = (1)) { invalidateFxRoutes(); }
        function handleRefresh(): void { if (x) { go(); } store.invalidateFxRoutes(); }
        <Button onclick={() => other()} data-testid="a" />
        <Button label={x > 1 ? 'y' : 'z'} data-testid="b" onclick={(e) => { if (e) go(); }} />
    `;
    const code = withoutComments(SOURCE);

    it('takes the body of the very function named, not of a longer name nor of a comment', () => {
        const body = bodyOf(code, 'handleRefresh');
        expect(body).toBe('{ if (x) { go(); } store.invalidateFxRoutes(); }');
        expect(calls(body!, 'invalidateFxRoutes'), 'a method of another object is no call of it').toBe(false);
        expect(calls(bodyOf(code, 'handleRefreshAll')!, 'invalidateFxRoutes')).toBe(true);
    });

    it('takes an attribute of the very button that carries the test id', () => {
        expect(buttonAttribute(code, 'b', 'onclick')).toBe('{(e) => { if (e) go(); }}');
        expect(buttonAttribute(code, 'a', 'onclick')).toBe('{() => other()}');
        expect(buttonAttribute(code, 'a', 'label')).toBeNull();
        expect(buttonAttribute(code, 'missing', 'onclick')).toBeNull();
    });
});

describe('PERF-1 wiring · FX list, «Ricarica»', () => {
    const code = page('fx/+page.svelte');
    const refresh = () => handler(code, 'handleRefreshAll', 'markAssetCatalogueStale');

    it('the refresh button runs handleRefreshAll', () => {
        expect(buttonAttribute(code, 'fx-refresh-all-button', 'onclick')).toMatch(/handleRefreshAll\s*\(/);
    });

    it('imports invalidateFxRoutes from the routes store', () => {
        expect(code).toMatch(STORE_IMPORT);
    });

    it('ages the routes, then reloads the pairs softly: the reload reads the routes and fetches the rates', () => {
        const body = refresh();
        const aged = callAt(body, 'invalidateFxRoutes');
        const reloaded = body.search(/(?<![\w$.])loadPairSources\s*\(\s*false\s*,\s*\{\s*soft\s*:\s*true\s*,?\s*\}\s*,?\s*\)/);
        expect(aged, 'handleRefreshAll calls invalidateFxRoutes()').not.toBe(-1);
        expect(reloaded, 'handleRefreshAll calls loadPairSources(false, {soft: true})').not.toBe(-1);
        expect(aged, 'the routes are aged before they are read').toBeLessThan(reloaded);
    });

    it('the reload stays inside pageBusy.track(«fx-refresh», …)', () => {
        const tracked = argumentsOf(refresh(), 'pageBusy\\s*\\.\\s*track').find((args) => /['"`]fx-refresh['"`]/.test(args));
        expect(tracked, 'handleRefreshAll tracks «fx-refresh»').toBeDefined();
        expect(tracked).toMatch(/loadPairSources\s*\(/);
    });

    it('no longer fetches the rates itself: loadPairSources does, once', () => {
        expect(calls(refresh(), 'fetchAllPairData'), 'handleRefreshAll calls fetchAllPairData(…) too: the rates would be asked twice').toBe(false);
    });

    it('loadPairSources reads the routes and then fetches the rates', () => {
        const body = handler(code, 'loadPairSources', 'fetchFxRoutes');
        expect(calls(body, 'fetchAllPairData')).toBe(true);
    });

    it('asks the asset catalogue again, as it does today', () => {
        expect(refresh()).toMatch(/(?<![\w$])void\s+loadAssetList\s*\(\s*\{\s*comparisons\s*:\s*false\s*,?\s*\}\s*,?\s*\)/);
    });
});

describe('PERF-1 wiring · FX pair page, «Ricarica»', () => {
    const code = page('fx/[pair]/+page.svelte');
    const userRefresh = () => handler(code, 'handleUserRefresh', 'handleRefresh');

    it('the refresh button runs handleUserRefresh', () => {
        expect(buttonAttribute(code, 'fx-detail-refresh-btn', 'onclick')).toContain('handleUserRefresh');
    });

    it('imports invalidateFxRoutes from the routes store', () => {
        expect(code).toMatch(STORE_IMPORT);
    });

    it('handleUserRefresh ages the routes, then reads the pair’s providers again without waiting', () => {
        const body = userRefresh();
        const aged = callAt(body, 'invalidateFxRoutes');
        const read = body.search(/(?<![\w$])void\s+loadProviders\s*\(\s*\)/);
        expect(aged, 'handleUserRefresh calls invalidateFxRoutes()').not.toBe(-1);
        expect(read, 'handleUserRefresh calls void loadProviders()').not.toBe(-1);
        expect(aged, 'the routes are aged before they are read').toBeLessThan(read);
    });

    it('loadProviders reads the routes', () => {
        handler(code, 'loadProviders', 'fetchFxRoutes');
    });

    it('keeps asking the asset catalogue again', () => {
        const body = userRefresh();
        expect(calls(body, 'markAssetCatalogueStale')).toBe(true);
        expect(calls(body, 'loadAssetList')).toBe(true);
    });

    it('handleRefresh, which is not the user’s, does not age the routes', () => {
        expect(calls(handler(code, 'handleRefresh', 'rearmMaxPendingBeforeReload'), 'invalidateFxRoutes')).toBe(false);
    });
});

describe('PERF-1 wiring · asset list, «Ricarica»', () => {
    const code = page('assets/+page.svelte');
    const onclick = () => {
        const handlerOfButton = buttonAttribute(code, 'assets-refresh-button', 'onclick');
        expect(handlerOfButton, 'no onclick={…} on the button «assets-refresh-button»').not.toBeNull();
        expect(handlerOfButton, 'control: the button reloads the prices').toMatch(/fetchAllPriceData\s*\(/);
        return handlerOfButton!;
    };

    it('imports invalidateFxRoutes from the routes store', () => {
        expect(code).toMatch(STORE_IMPORT);
    });

    it('the button ages the routes, then reads the configured pairs again without waiting', () => {
        const body = onclick();
        const aged = callAt(body, 'invalidateFxRoutes');
        const read = body.search(/(?<![\w$])void\s+loadFxPairSlugs\s*\(\s*\)/);
        expect(aged, 'the button calls invalidateFxRoutes()').not.toBe(-1);
        expect(read, 'the button calls void loadFxPairSlugs()').not.toBe(-1);
        expect(aged, 'the routes are aged before they are read').toBeLessThan(read);
    });

    it('loadFxPairSlugs reads the routes', () => {
        // The reader of the pairs lives in the list's signals module (the page calls it, destructured)
        const signalsModule = withoutComments(readFileSync(new URL('../../features/assets/list/assetListSignals.ts', import.meta.url), 'utf8'));
        handler(signalsModule, 'loadFxPairSlugs', 'fetchFxRoutes');
    });

    it('keeps rereading the catalogue rows before the prices', () => {
        expect(onclick()).toMatch(/rereadCatalogueRows\s*\(/);
    });
});

describe('PERF-1 wiring · asset page, «Ricarica»', () => {
    const code = page('assets/[id]/+page.svelte');
    const userRefresh = () => handler(code, 'handleUserRefresh', 'markAssetCatalogueStale');

    it('the toolbar’s refresh runs handleUserRefresh', () => {
        expect(code).toMatch(/onrefresh=\{[^\n]*handleUserRefresh\s*\(/);
    });

    it('imports invalidateFxRoutes from the routes store', () => {
        expect(code).toMatch(STORE_IMPORT);
    });

    it('handleUserRefresh ages the routes first, and reads the configured pairs again with the rest', () => {
        const body = userRefresh();
        const aged = callAt(body, 'invalidateFxRoutes');
        const together = body.search(/(?<![\w$])Promise\s*\.\s*all\s*\(/);
        expect(aged, 'handleUserRefresh calls invalidateFxRoutes()').not.toBe(-1);
        expect(together, 'control: handleUserRefresh still waits on Promise.all(…)').not.toBe(-1);
        expect(aged, 'the routes are aged before anything is read').toBeLessThan(together);
        const [awaited] = argumentsOf(body, 'Promise\\s*\\.\\s*all');
        expect(awaited, 'loadFxPairSlugs() is one of what Promise.all waits on').toMatch(/(?<![\w$.])loadFxPairSlugs\s*\(\s*\)/);
        expect(awaited, 'control: so is the page’s own refresh').toMatch(/(?<![\w$.])handleRefresh\s*\(/);
    });

    it('loadFxPairSlugs reads the routes', () => {
        handler(code, 'loadFxPairSlugs', 'fetchFxRoutes');
    });

    it('handleRefresh, which is not the user’s, does not age the routes', () => {
        expect(calls(handler(code, 'handleRefresh', 'loadChartData'), 'invalidateFxRoutes')).toBe(false);
    });
});
