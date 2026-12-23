/**
 * pageErrors — what the pages threw while a test ran, for the output of that test when it fails.
 *
 * An uncaught error stops the app's redraw, so the spec fails later on a figure that never came and the log says nothing
 * of why. Print only: no test turns red by it, and a test that ends as expected writes nothing. A spec that asserts on
 * page errors keeps its own collector.
 *
 * Heard on the test's own context (`weberror`: every page of it, uncaught exceptions and rejections). A context a spec
 * opens itself (`browser.newContext()`) is not heard.
 */
import type {BrowserContext, WebError} from '@playwright/test';

/** Different errors written out; a loop that throws thousands of times is one of them, counted. */
const SHOWN = 5;
const FRAMES = 6;

/** Starts listening. The returned function stops, and gives the lines to print: none when nothing was thrown. */
export function collectPageErrors(context: Pick<BrowserContext, 'on' | 'off'>): () => string[] {
    const seen = new Map<string, number>();
    const heard = (webError: WebError): void => {
        const error = webError.error();
        const frames = (error.stack ?? '')
            .split('\n')
            .filter((line) => /^\s*at /.test(line))
            .slice(0, FRAMES);
        const text = [`${error.name}: ${error.message}`, ...frames].join('\n');
        seen.set(text, (seen.get(text) ?? 0) + 1);
    };
    context.on('weberror', heard);
    return () => {
        context.off('weberror', heard);
        const lines = [...seen].slice(0, SHOWN).map(([text, times]) => `[pageerror ×${times}] ${text}`);
        if (seen.size > SHOWN) lines.push(`[pageerror] … and ${seen.size - SHOWN} more, different from these`);
        return lines;
    };
}
