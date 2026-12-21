// @vitest-environment jsdom
/**
 * KaTeX is loaded with the first formula (FS-A2), and a `$derived` that renders one draws again when it arrives.
 *
 * One case in the file on purpose: it needs a module state where KaTeX was never asked for, and the runtime of the
 * test and of the code under test must be the same, which `vi.resetModules()` would break.
 */
import {flushSync} from 'svelte';
import {describe, expect, it} from 'vitest';
import {renderInlineMath} from '$lib/utils/inlineMath';

describe('renderInlineMath inside a $derived', () => {
    it('gives the source while KaTeX loads, without writing state, then typesets by itself', async () => {
        const seen: string[] = [];
        const stop = $effect.root(() => {
            const rendered = $derived(renderInlineMath('$x^2$'));
            $effect(() => {
                seen.push(rendered);
            });
        });

        flushSync(); // `state_unsafe_mutation` would be thrown here
        expect(seen).toEqual(['$x^2$']);

        const {loadKatex} = await import('$lib/utils/katexLoader.svelte');
        await loadKatex();
        flushSync();
        expect(seen).toHaveLength(2);
        expect(seen[1]).toContain('class="katex"');
        stop();
    });
});
