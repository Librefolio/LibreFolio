/** The preview of an imported file, opened over the wizard from any of its steps. */
import {untrack} from 'svelte';
import {resolveParseFailureMessage} from '$lib/features/transactions/import/parseFailure';
import type {FilePreviewResponse} from '$lib/types';
import {fetchFilePreview} from '$lib/utils/files/filePreview';

export interface FilePreviewDeps {
    /** The wizard's own z-index: the preview opens above whoever asks for it. */
    zIndex: () => number;
    t: (key: string, options?: {values?: Record<string, any>}) => string;
}

export function createFilePreview({zIndex, t}: FilePreviewDeps) {
    let showPreviewModal = $state(false);
    let previewLoading = $state(false);
    let previewError = $state<string | null>(null);
    let previewData = $state<FilePreviewResponse | null>(null);
    let previewFileId = $state<string | null>(null);
    let previewRequestToken = 0;
    /** z-index for FilePreviewModal — set dynamically based on the caller's z-index. */
    let previewZIndex = $state(untrack(() => zIndex() + 20));
    /** 1-based lines to tint, when the preview is opened from specific rows. */
    let previewHighlightRows = $state<number[]>([]);

    async function openPreview(fileId: string, callerZIndex?: number, highlightRows?: number[]) {
        previewZIndex = (callerZIndex ?? zIndex()) + 20;
        previewHighlightRows = highlightRows ?? [];
        previewFileId = fileId;
        showPreviewModal = true;
        previewData = null;
        previewError = null;
        await loadPreview();
    }

    async function loadPreview(sheetName?: string) {
        if (!previewFileId) return;
        const token = ++previewRequestToken;
        previewLoading = true;
        previewError = null;
        try {
            const response = await fetchFilePreview({source: 'brim', fileId: previewFileId}, sheetName);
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

    function closePreviewModal() {
        previewRequestToken += 1;
        showPreviewModal = false;
        previewLoading = false;
        previewError = null;
        previewData = null;
        previewFileId = null;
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
        closePreviewModal,
    };
}
