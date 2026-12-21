<!--
    The PDF body of the file preview: the EmbedPDF viewer, loaded on demand, or the browser's own viewer when ours cannot
    start.
-->
<script lang="ts">
    import {browser} from '$app/environment';
    import {t} from '$lib/i18n';
    import {NO_PDF_REPORTS, pdfPreviewState, type PdfPreviewReports, type PdfPreviewState} from '$lib/features/files/pdfPreviewState';
    import type {FilePreviewResponse} from '$lib/types';
    import type {DocumentManagerCapability, TilingCapability} from '@embedpdf/snippet';
    import PreviewInlineError from './PreviewInlineError.svelte';

    let {open, preview, onRequestClose}: {open: boolean; preview: FilePreviewResponse; onRequestClose: () => void} = $props();

    /**
     * The preview is a viewer only: it cannot save, so it offers nothing that edits, exports or replaces the document.
     * The viewer hides every control, and ignores every shortcut, whose command carries one of these categories: the
     * editing modes with their tools, comments and undo/redo (`history`); the document menu's open, close, print,
     * protect, capture and export; the area screenshot on Ctrl/Meta+Shift+S (`capture`). Reading, fullscreen and copying
     * selected text remain.
     */
    const PDF_PREVIEW_DISABLED = ['annotation', 'annotation-comment', 'panel-comment', 'insert', 'form', 'redaction', 'history', 'document-open', 'document-close', 'document-print', 'document-protect', 'document-capture', 'document-export', 'capture'];

    let pdfError: string | null = $state(null);
    /** Whether the PDF pages in view are drawn: the stage's data-state (pdfPreviewState.ts). */
    let pdfState: PdfPreviewState = $state('loading');
    let pdfHost: HTMLDivElement | null = $state(null);
    let pdfToken = 0;

    $effect(() => {
        const sourceUrl = open ? (preview.source_url ?? '') : '';
        const host = pdfHost;
        if (!browser || !host || !sourceUrl) {
            if (host) host.replaceChildren();
            // No stage while a file is shown means the iframe fallback took its place: keep it. Clearing the error here
            // would bring the stage back and start the failing viewer again, in a loop.
            if (!sourceUrl) pdfError = null;
            pdfState = 'loading';
            return;
        }

        const token = ++pdfToken;
        pdfError = null;
        pdfState = 'loading';
        host.replaceChildren();
        // The viewer's reports, unsubscribed with the viewer; `disposed` keeps a late subscription from outliving it.
        const stopListening: Array<() => void> = [];
        let disposed = false;

        void (async () => {
            try {
                const [{default: EmbedPDF, DocumentManagerPlugin, TilingPlugin}, {pdfViewerAssets, pdfViewerOfflineOptions}] = await Promise.all([import('@embedpdf/snippet'), import('$lib/features/files/pdfViewerAssets')]);
                // Our engine and fallback fonts, never the viewer's CDN defaults: without our engine this throws, and
                // the catch below shows the browser's own viewer (pdfViewerAssets.ts, lot H-55)
                const assets = await pdfViewerAssets(document.baseURI);
                if (disposed) return;
                const viewer = await Promise.resolve(
                    EmbedPDF.init({
                        type: 'container',
                        target: host,
                        src: sourceUrl,
                        // The viewer ships three `comment-button` entries in different
                        // slots — one in categories ['panel','panel-comment'], two in
                        // ['annotation','annotation-comment'] — and disables a category
                        // by *hiding* the control, not by unmounting it. A preview that
                        // cannot save anything must not offer to comment.
                        disabledCategories: PDF_PREVIEW_DISABLED,
                        ...assets,
                        ...pdfViewerOfflineOptions(getComputedStyle(host).fontFamily),
                    }),
                );
                if (!viewer || disposed) return;
                // Whether the pages in view are drawn, published on the stage as data-state and aria-busy
                // (pdfPreviewState.ts). Both reports replay their latest value to a late listener, so
                // listening once the viewer is up misses nothing. An open after an error — the password
                // typed into the viewer's own prompt — clears the error.
                const registry = await viewer.registry;
                if (disposed) return;
                const documents: DocumentManagerCapability | undefined = registry.getPlugin(DocumentManagerPlugin.id)?.provides?.();
                const tiling: TilingCapability | undefined = registry.getPlugin(TilingPlugin.id)?.provides?.();
                if (!documents || !tiling) return;
                let reports: PdfPreviewReports = NO_PDF_REPORTS;
                const report = (next: Partial<PdfPreviewReports>) => {
                    reports = {...reports, ...next};
                    pdfState = pdfPreviewState(reports);
                };
                stopListening.push(
                    documents.onDocumentOpened(() => report({opened: true, failed: false})),
                    documents.onDocumentError(() => report({failed: true})),
                    tiling.onTileRendering(({tiles}) => report({tiles})),
                    // The viewer must never stay on its own empty state: its «Open Document» button opens any PDF from
                    // the user's disk inside the preview, and no category turns it off (the button calls the document
                    // manager directly). The viewer empties itself on «Cancel» at its password prompt and on «Close» on
                    // its error card; the preview then closes with it. Developer's decision (release 2): close, and do
                    // not revisit. Only a viewer emptying itself on screen counts: when the preview drops the viewer
                    // (closed, another file, the fallback), the stage is gone or this listener already stopped.
                    documents.onDocumentClosed(() => {
                        if (!disposed && host.isConnected && documents.getDocumentCount() === 0) onRequestClose();
                    }),
                );
            } catch (err) {
                if (token === pdfToken) {
                    pdfError = err instanceof Error ? err.message : 'Failed to render PDF';
                    host.replaceChildren();
                }
            }
        })();

        return () => {
            disposed = true;
            for (const stop of stopListening) stop();
            host.replaceChildren();
        };
    });
</script>

{#if pdfError}
    <PreviewInlineError message={$t('uploads.previewFallbackPdf')} />
    <iframe class="pdf-fallback" src={preview.source_url} title={preview.filename} data-testid="file-preview-pdf-fallback"></iframe>
{:else}
    <div class="pdf-stage" bind:this={pdfHost} data-testid="file-preview-pdf" data-state={pdfState} aria-busy={pdfState === 'loading'}></div>
{/if}

<style>
    .pdf-stage,
    .pdf-fallback {
        flex: 1;
        min-height: 0;
        height: auto;
        width: 100%;
        border: 1px solid var(--lf-border-input);
        border-radius: 0.75rem;
        background: var(--lf-surface-field);
        overscroll-behavior: contain;
    }
</style>
