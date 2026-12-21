<!-- The text body of the file preview: the file's lines, numbered. -->
<script lang="ts">
    let {textContent}: {textContent: string} = $props();

    const textLines = $derived(textContent.length > 0 ? textContent.split('\n') : []);
</script>

<div class="text-stage" data-testid="file-preview-text">
    <div class="text-lines">
        {#each textLines as line, index}
            <div class="text-line">
                <span class="line-number">{index + 1}</span>
                <code>{line || ' '}</code>
            </div>
        {/each}
    </div>
</div>

<style>
    .text-stage {
        flex: 1;
        min-height: 0;
        border: 1px solid var(--lf-border-subtle);
        border-radius: 0.75rem;
        background: var(--lf-surface-field);
        color: var(--lf-text-primary);
        overflow: auto;
        padding: 0.75rem 0 1rem;
        overscroll-behavior: contain;
    }

    .text-lines {
        display: flex;
        flex-direction: column;
        padding-block: 0.25rem;
    }

    .text-line {
        display: grid;
        grid-template-columns: 3rem minmax(0, 1fr);
        gap: 0.9rem;
        padding: 0.15rem 1.25rem 0.15rem 1.5rem;
        font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
        font-size: 0.85rem;
        line-height: 1.55;
    }

    .text-line:hover {
        background: var(--lf-surface-hover);
    }

    .line-number {
        color: var(--lf-text-muted);
        text-align: right;
        user-select: none;
    }

    .text-line code {
        white-space: pre-wrap;
        word-break: break-word;
        color: inherit;
        background: transparent;
        padding: 0;
    }
</style>
