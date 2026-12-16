/**
 * The preview of an uploaded file: what `FilePreviewModal` shows, loaded on demand (H2-5). The import wizard opens it over
 * any of its steps; the files page and a broker's import files open it from their tables.
 */
import {untrack} from 'svelte';
import {resolveParseFailureMessage} from '$lib/features/transactions/import/parseFailure';
import type {FilePreviewResponse} from '$lib/types';
import {fetchFilePreview} from '$lib/utils/files/filePreview';

export interface FilePreviewDeps {
    t: (key: string, options?: {values?: Record<string, any>}) => string;
    /** The z-index of a caller that opens the preview over itself; a page needs none. */
    zIndex?: () => number;
}

export interface OpenPreviewOptions {
    /** Where the file lives: a broker report (default) or a static upload. */
    source?: 'brim' | 'static';
    /** The z-index of the dialog that asks, when it is not the caller's own. */
    callerZIndex?: number;
    /** 1-based lines to tint, when the preview is opened from specific rows. */
    highlightRows?: number[];
}

export function createFilePreview({t, zIndex = () => 0}: FilePreviewDeps) {
    let showPreviewModal = $state(false);
    let previewLoading = $state(false);
    let previewError = $state<string | null>(null);
    // Raw: a preview is replaced whole, never edited, and a sheet can hold thousands of cells.
    let previewData = $state.raw<FilePreviewResponse | null>(null);
    let target: {source: 'brim' | 'static'; fileId: string} | null = null;
    let previewRequestToken = 0;
    /** z-index for FilePreviewModal — set dynamically based on the caller's z-index. */
    let previewZIndex = $state(untrack(() => zIndex() + 20));
    let previewHighlightRows = $state<number[]>([]);

    async function openPreview(fileId: string, {source = 'brim', callerZIndex, highlightRows}: OpenPreviewOptions = {}) {
        previewZIndex = (callerZIndex ?? zIndex()) + 20;
        previewHighlightRows = highlightRows ?? [];
        target = {source, fileId};
        showPreviewModal = true;
        previewData = null;
        previewError = null;
        await loadPreview();
    }

    async function loadPreview(sheetName?: string) {
        if (!target) return;
        const token = ++previewRequestToken;
        previewLoading = true;
        previewError = null;
        try {
            const response = await fetchFilePreview(target, sheetName);
            if (token === previewRequestToken) previewData = response;
        } catch (error) {
            if (token === previewRequestToken) {
                previewData = null;
                previewError = resolveParseFailureMessage(error, t, t('importWizard.previewFailedFallback'));
            }
        } finally {
            if (token === previewRequestToken) previewLoading = false;
        }
    }

    /** The modal's sheet selector. */
    async function changeSheet(sheetName: string) {
        if (sheetName) await loadPreview(sheetName);
    }

    function closePreviewModal() {
        previewRequestToken += 1;
        showPreviewModal = false;
        previewLoading = false;
        previewError = null;
        previewData = null;
        target = null;
        previewHighlightRows = [];
    }

    return {
        get show() {
            return showPreviewModal;
        },
        get loading() {
            return previewLoading;
        },
        get error() {
            return previewError;
        },
        get data() {
            return previewData;
        },
        get zIndex() {
            return previewZIndex;
        },
        get highlightRows() {
            return previewHighlightRows;
        },
        set highlightRows(value: number[]) {
            previewHighlightRows = value;
        },
        openPreview,
        loadPreview,
        changeSheet,
        closePreviewModal,
    };
}
