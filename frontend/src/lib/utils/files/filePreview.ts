import {zodiosApi} from '$lib/api';
import type {BrimFile, FileData, FilePreviewResponse, FilePreviewType, UploadedFile} from '$lib/types';

const IMAGE_EXTENSIONS = new Set(['.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg', '.bmp', '.tiff', '.tif', '.ico']);
const MARKDOWN_EXTENSIONS = new Set(['.md', '.markdown', '.mdown']);
const TABLE_EXTENSIONS = new Set(['.csv', '.xlsx', '.xls']);
const PDF_EXTENSIONS = new Set(['.pdf']);
const TEXT_EXTENSIONS = new Set(['.txt', '.log', '.json', '.xml', '.yaml', '.yml', '.toml', '.ini', '.cfg', '.conf', '.html', '.htm', '.css', '.sql', '.csv']);
const TEXT_MIME_TYPES = new Set(['application/json', 'application/xml', 'application/x-yaml', 'application/yaml']);

export function getPreviewTypeForUploadedFile(file: UploadedFile): FilePreviewType | null {
    return detectPreviewType(file.original_name, file.mime_type);
}

export function getPreviewTypeForBrimFile(file: BrimFile): FilePreviewType | null {
    return detectPreviewType(file.filename);
}

export function canPreviewFileData(file: FileData, type: 'static' | 'brim'): boolean {
    return type === 'static' ? getPreviewTypeForUploadedFile(file as UploadedFile) !== null : getPreviewTypeForBrimFile(file as BrimFile) !== null;
}

export function detectPreviewType(filename: string, mimeType?: string | null): FilePreviewType | null {
    const ext = getExtension(filename);
    const normalizedMime = normalizeMimeType(mimeType);

    if (normalizedMime.startsWith('image/') || IMAGE_EXTENSIONS.has(ext)) {
        return 'image';
    }
    if (normalizedMime === 'application/pdf' || PDF_EXTENSIONS.has(ext)) {
        return 'pdf';
    }
    if (MARKDOWN_EXTENSIONS.has(ext)) {
        return 'markdown';
    }
    if (TABLE_EXTENSIONS.has(ext) || normalizedMime === 'text/csv' || normalizedMime === 'application/vnd.ms-excel') {
        return 'table';
    }
    if (normalizedMime.startsWith('text/') || TEXT_MIME_TYPES.has(normalizedMime) || TEXT_EXTENSIONS.has(ext)) {
        return 'text';
    }
    return null;
}

export async function fetchFilePreview(target: {source: 'static'; fileId: string} | {source: 'brim'; fileId: string}, sheetName?: string): Promise<FilePreviewResponse> {
    return target.source === 'static'
        ? ((await zodiosApi.get_upload_file_preview_api_v1_uploads__file_id__preview_get({
              params: {file_id: target.fileId},
              queries: sheetName ? {sheet_name: sheetName} : undefined,
          })) as FilePreviewResponse)
        : ((await zodiosApi.get_brim_file_preview_api_v1_brokers_import_files__file_id__preview_get({
              params: {file_id: target.fileId},
              queries: sheetName ? {sheet_name: sheetName} : undefined,
          })) as FilePreviewResponse);
}

function getExtension(filename: string): string {
    const index = filename.lastIndexOf('.');
    return index >= 0 ? filename.slice(index).toLowerCase() : '';
}

function normalizeMimeType(mimeType?: string | null): string {
    return (mimeType ?? '').split(';')[0].trim().toLowerCase();
}

/** True for an image MIME type (`image/…`); false for any other, or for none. */
export function isImageMime(mimeType: string | null | undefined): boolean {
    return mimeType?.startsWith('image/') ?? false;
}

/** The backend's resized preview of an uploaded image; `size` is `WIDTHxHEIGHT`. */
export function imagePreviewUrl(file: {url: string}, size: string): string {
    return `${file.url}?img_preview=${size}`;
}
