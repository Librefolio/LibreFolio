<script lang="ts">
    import {t} from '$lib/i18n';
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import ButtonGroup from '$lib/components/ui/button/ButtonGroup.svelte';
    import CloseButton from '$lib/components/ui/button/CloseButton.svelte';
    import type {FilePreviewResponse} from '$lib/types';
    import {formatBytes} from '$lib/utils/files/upload';
    import {writeTextToClipboard} from '$lib/utils/clipboard';
    import {AlertCircle, Copy, Download, FileImage, FileSpreadsheet, FileText, LoaderCircle, Minus, Plus, RotateCcw} from 'lucide-svelte';
    import ImagePreview from './preview/ImagePreview.svelte';
    import MarkdownPreview from './preview/MarkdownPreview.svelte';
    import PdfPreview from './preview/PdfPreview.svelte';
    import SheetPreview from './preview/SheetPreview.svelte';
    import TextPreview from './preview/TextPreview.svelte';
    import {formatDetectedEncoding, normalizeNumber, normalizeString, normalizeTableRows} from './preview/previewFields';

    interface Props {
        open?: boolean;
        preview?: FilePreviewResponse | null;
        loading?: boolean;
        error?: string | null;
        onRequestClose?: () => void;
        onSheetChange?: (sheetName: string) => void;
        /**
         * 1-based lines in the source file to tint, scrolling to the first of them. Set
         * when the preview is opened *from* specific rows: the point of looking at the
         * file is usually the rows around the ones being questioned, which a plain
         * preview cannot show.
         */
        highlightRows?: number[];
        zIndex?: number;
    }

    let {open = false, preview = null, loading = false, error = null, onRequestClose = () => {}, onSheetChange = () => {}, highlightRows = [], zIndex = 50}: Props = $props();

    let markdownMode: 'rendered' | 'raw' = $state('rendered');
    let copied = $state(false);
    let imagePreview: ImagePreview | null = $state(null);

    const previewType = $derived(preview?.preview_type ?? null);
    const sizeBytes = $derived(normalizeNumber(preview?.size_bytes));
    const textContent = $derived(normalizeString(preview?.text_content));
    const tableRows = $derived(normalizeTableRows(preview?.table_rows));
    const tableCols = $derived.by(() => {
        const explicitCols = normalizeNumber(preview?.total_cols);
        return explicitCols > 0 ? explicitCols : Math.max(...tableRows.map((row) => row.length), 0);
    });
    const totalRows = $derived(normalizeNumber(preview?.total_rows));
    const totalLines = $derived(normalizeNumber(preview?.total_lines));
    const imageWidth = $derived(normalizeNumber(preview?.image_width));
    const imageHeight = $derived(normalizeNumber(preview?.image_height));
    const detectedEncoding = $derived(normalizeString(preview?.detected_encoding));
    const formattedSize = $derived(preview ? formatBytes(sizeBytes) : '');
    const encodingLabel = $derived(formatDetectedEncoding(detectedEncoding));
    const tableSizeLabel = $derived(preview ? `${totalRows} × ${tableCols}` : '');

    // Each body resets itself when the dialog closes; this is the state the header keeps.
    $effect(() => {
        if (!open) {
            markdownMode = 'rendered';
            copied = false;
        }
    });

    async function copyCurrentText() {
        if (!textContent) return;

        try {
            await writeTextToClipboard(textContent);
            copied = true;
            window.setTimeout(() => {
                copied = false;
            }, 1500);
        } catch {
            copied = false;
        }
    }
</script>

<ModalBase {open} {onRequestClose} maxWidth="5xl" contentClass="file-preview-modal" testId="file-preview-modal" {zIndex}>
    <div class="preview-shell" data-testid="file-preview-shell" aria-busy={loading} data-busy={loading}>
        <div class="preview-header">
            <div class="preview-heading">
                <div class="preview-title-row">
                    {#if previewType === 'image'}
                        <FileImage size={18} />
                    {:else if previewType === 'table'}
                        <FileSpreadsheet size={18} />
                    {:else}
                        <FileText size={18} />
                    {/if}
                    <h3 class="preview-title">{preview?.filename || $t('common.preview')}</h3>
                </div>

                {#if preview}
                    <div class="preview-meta">
                        <span>{preview.mime_type}</span>
                        <span>•</span>
                        <span>{formattedSize}</span>
                        {#if previewType === 'text' || previewType === 'markdown'}
                            <span>•</span>
                            <span>{totalLines} {$t('uploads.previewLines')}</span>
                            {#if encodingLabel}
                                <span>•</span>
                                <span>{encodingLabel}</span>
                            {/if}
                        {:else if previewType === 'table'}
                            <span>•</span>
                            <span>{tableSizeLabel}</span>
                        {:else if previewType === 'image'}
                            <span>•</span>
                            <span>{imageWidth} × {imageHeight}</span>
                        {/if}
                    </div>
                {/if}
            </div>

            <div class="preview-actions">
                {#if previewType === 'markdown'}
                    <ButtonGroup label={$t('uploads.previewMode')} data-testid="file-preview-markdown-toggle">
                        <Button label={$t('uploads.previewRendered')} size="sm" pressed={markdownMode === 'rendered'} onclick={() => (markdownMode = 'rendered')} data-testid="file-preview-markdown-rendered-btn" />
                        <Button label={$t('uploads.previewRaw')} size="sm" pressed={markdownMode === 'raw'} onclick={() => (markdownMode = 'raw')} data-testid="file-preview-markdown-raw-btn" />
                    </ButtonGroup>
                {/if}

                {#if previewType === 'image'}
                    <ButtonGroup label={$t('uploads.zoom')}>
                        <Button label={$t('uploads.zoomOut')} icon={Minus} display="icon" onclick={() => imagePreview?.zoomOut()} />
                        <Button label={$t('common.reset')} icon={RotateCcw} display="icon" onclick={() => imagePreview?.resetZoom()} />
                        <Button label={$t('uploads.zoomIn')} icon={Plus} display="icon" onclick={() => imagePreview?.zoomIn()} data-testid="file-preview-zoom-in" />
                    </ButtonGroup>
                {/if}

                {#if preview && (previewType === 'text' || previewType === 'markdown')}
                    <Button label={copied ? $t('common.copied') : $t('uploads.previewCopy')} icon={Copy} onclick={copyCurrentText} data-testid="file-preview-copy" />
                {/if}

                {#if preview}
                    <a class="icon-btn" href={preview.download_url} download={preview.filename} data-testid="file-preview-download">
                        <Download size={16} />
                        <span>{$t('uploads.download')}</span>
                    </a>
                {/if}

                <CloseButton onclick={onRequestClose} />
            </div>
        </div>

        {#if loading}
            <div class="preview-state">
                <div class="preview-spinner">
                    <LoaderCircle size={28} />
                </div>
                <p>{$t('common.loading')}</p>
            </div>
        {:else if error}
            <div class="preview-state error-state" data-testid="file-preview-error">
                <AlertCircle size={28} />
                <p>{error}</p>
            </div>
        {:else if preview}
            <div class="preview-body">
                {#if previewType === 'image'}
                    <ImagePreview bind:this={imagePreview} {open} {preview} />
                {:else if previewType === 'pdf'}
                    <PdfPreview {open} {preview} {onRequestClose} />
                {:else if previewType === 'table'}
                    <SheetPreview {open} {preview} rows={tableRows} cols={tableCols} sizeLabel={tableSizeLabel} {highlightRows} {onSheetChange} />
                {:else if previewType === 'markdown' && markdownMode === 'rendered'}
                    <MarkdownPreview {open} markdownText={textContent} />
                {:else}
                    <TextPreview {textContent} />
                {/if}
            </div>
        {:else}
            <div class="preview-state">
                <p>{$t('common.noData')}</p>
            </div>
        {/if}
    </div>
</ModalBase>

<style>
    .preview-shell {
        display: flex;
        flex-direction: column;
        height: 100%;
        min-height: 0;
        overflow: hidden;
    }

    .preview-header {
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        gap: 1rem;
        border-bottom: 1px solid var(--lf-border-subtle);
        padding: 1rem 1.25rem;
        flex-shrink: 0;
    }

    .preview-heading {
        min-width: 0;
    }

    .preview-title-row {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        font-weight: 600;
    }

    .preview-title {
        margin: 0;
        font-size: 1.05rem;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }

    .preview-meta {
        margin-top: 0.35rem;
        display: flex;
        flex-wrap: wrap;
        gap: 0.4rem;
        color: var(--lf-text-muted);
        font-size: 0.85rem;
    }

    .preview-actions {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        flex-wrap: wrap;
        justify-content: flex-end;
    }

    .icon-btn {
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        border: 1px solid var(--lf-border-subtle);
        border-radius: 0.5rem;
        background: var(--lf-surface-card);
        color: var(--lf-text-primary);
        cursor: pointer;
        text-decoration: none;
        padding: 0.55rem 0.8rem;
        font-size: 0.85rem;
    }

    .preview-body {
        display: flex;
        flex-direction: column;
        flex: 1;
        min-height: 0;
        padding: 1rem 1.25rem 1.25rem;
        overflow: hidden;
        overscroll-behavior: contain;
    }

    .preview-state {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 0.75rem;
        padding: 1.25rem;
        color: var(--lf-text-muted);
    }

    .error-state {
        color: var(--lf-danger);
    }

    .preview-spinner {
        display: inline-flex;
        animation: spin 1s linear infinite;
    }

    .preview-spinner :global(svg) {
        animation: spin 1s linear infinite;
    }

    :global(.file-preview-modal) {
        height: min(86dvh, 58rem);
        max-height: calc(100dvh - 2rem);
    }

    @keyframes spin {
        from {
            transform: rotate(0deg);
        }

        to {
            transform: rotate(360deg);
        }
    }
</style>
