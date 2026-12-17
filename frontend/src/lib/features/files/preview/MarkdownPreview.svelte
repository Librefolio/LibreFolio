<!-- The rendered Markdown body of the file preview: marked, then DOMPurify, then KaTeX (`markdownMath.ts`). -->
<script lang="ts">
    import {browser} from '$app/environment';
    import 'katex/dist/katex.min.css';
    import {enrichMarkdownHtml} from './markdownMath';
    import PreviewInlineError from './PreviewInlineError.svelte';

    let {open, markdownText}: {open: boolean; markdownText: string} = $props();

    let renderedMarkdown = $state('');
    let markdownError: string | null = $state(null);
    let markdownToken = 0;

    $effect(() => {
        const source = open ? markdownText : '';
        if (!browser || !source) {
            renderedMarkdown = '';
            markdownError = null;
            return;
        }

        const token = ++markdownToken;
        markdownError = null;

        void (async () => {
            try {
                const [{marked}, dompurifyModule] = await Promise.all([import('marked'), import('dompurify')]);
                const cleanHtml = dompurifyModule.default.sanitize(await marked.parse(source));
                const enrichedHtml = enrichMarkdownHtml(cleanHtml);
                if (token === markdownToken) {
                    renderedMarkdown = enrichedHtml;
                }
            } catch (err) {
                if (token === markdownToken) {
                    renderedMarkdown = '';
                    markdownError = err instanceof Error ? err.message : 'Failed to render markdown';
                }
            }
        })();
    });
</script>

{#if markdownError}
    <PreviewInlineError message={markdownError} />
{/if}
<div class="markdown-stage" data-testid="file-preview-markdown-rendered">
    {@html renderedMarkdown}
</div>

<style>
    .markdown-stage {
        flex: 1;
        min-height: 0;
        overflow: auto;
        border: 1px solid var(--lf-border-subtle);
        border-radius: 0.75rem;
        background: var(--lf-surface-field);
        padding: 1.25rem;
        overscroll-behavior: contain;
        color: var(--lf-text-primary);
        line-height: 1.7;
    }

    .markdown-stage :global(h1),
    .markdown-stage :global(h2),
    .markdown-stage :global(h3) {
        margin-top: 1.2rem;
        margin-bottom: 0.6rem;
        line-height: 1.25;
        font-weight: 700;
    }

    .markdown-stage :global(h1) {
        font-size: 1.8rem;
    }

    .markdown-stage :global(h2) {
        font-size: 1.45rem;
    }

    .markdown-stage :global(h3) {
        font-size: 1.15rem;
    }

    .markdown-stage :global(h1:first-child),
    .markdown-stage :global(h2:first-child),
    .markdown-stage :global(h3:first-child),
    .markdown-stage :global(p:first-child) {
        margin-top: 0;
    }

    .markdown-stage :global(p),
    .markdown-stage :global(ul),
    .markdown-stage :global(ol) {
        margin: 0.75rem 0;
    }

    .markdown-stage :global(ul),
    .markdown-stage :global(ol) {
        padding-left: 1.4rem;
    }

    .markdown-stage :global(li + li) {
        margin-top: 0.35rem;
    }

    .markdown-stage :global(blockquote) {
        margin: 1rem 0;
        border-left: 4px solid var(--lf-border-input);
        border-radius: 0.5rem;
        background: var(--lf-surface-panel);
        padding: 0.3rem 1rem;
        color: var(--lf-text-secondary);
    }

    .markdown-stage :global(table) {
        width: 100%;
        border-collapse: collapse;
        margin: 1rem 0;
    }

    .markdown-stage :global(th),
    .markdown-stage :global(td) {
        border: 1px solid var(--lf-border-subtle);
        padding: 0.55rem 0.7rem;
        text-align: left;
        vertical-align: top;
    }

    .markdown-stage :global(th) {
        background: var(--lf-surface-panel);
        font-weight: 600;
    }

    .markdown-stage :global(pre) {
        margin: 1rem 0;
        overflow: auto;
        border-radius: 0.75rem;
        background: var(--lf-terminal-bg);
        color: var(--lf-terminal-text);
        padding: 1rem;
    }

    .markdown-stage :global(code) {
        background: var(--lf-surface-panel);
        border-radius: 0.35rem;
        padding: 0.1rem 0.3rem;
        font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    }

    .markdown-stage :global(pre code) {
        background: transparent;
        color: inherit;
        padding: 0;
    }

    .markdown-stage :global(hr) {
        border: none;
        border-top: 1px solid var(--lf-border-subtle);
        margin: 1.25rem 0;
    }

    .markdown-stage :global(.markdown-math-block) {
        overflow-x: auto;
    }

    .markdown-stage :global(.katex-display) {
        margin: 0.75rem 0;
    }
</style>
