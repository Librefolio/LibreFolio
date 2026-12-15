/**
 * Upload Utilities
 *
 * Centralised file upload function to avoid duplicated FormData/axios patterns.
 */

import {axiosInstance, zodiosApi} from '$lib/api';
import {get} from 'svelte/store';
import {_} from '$lib/i18n';
import {formatFixed} from '$lib/utils/core/formatFixed';
import {uiLocale} from '$lib/stores/app/uiLocale';
import type {UploadScope, UploadedFile} from '$lib/types/files';
import {storageLimitMessageOfError} from './storageLimit';

/**
 * Upload a file to the backend static uploads endpoint.
 *
 * @param file - The File or Blob to upload
 * @param description - Optional description metadata
 * @param scope - Who sees the file: `common` (the image pickers), `personal` (the Files page). Without it, the backend
 *   decides: images common, the rest personal
 * @returns The URL of the uploaded file
 * @throws Error if upload fails or response has no URL
 */
export async function uploadFile(file: File, description?: string, scope?: UploadScope): Promise<string> {
    const formData = new FormData();
    formData.append('file', file);
    if (description) {
        formData.append('description', description);
    }
    if (scope) {
        formData.append('scope', scope);
    }

    let response;
    try {
        response = await axiosInstance.post('/api/v1/uploads', formData);
    } catch (error) {
        // The space limit refused the file (C8): the error's message is what the screens show, in the interface's language.
        const spaceLimit = storageLimitMessageOfError(error);
        if (spaceLimit !== null) throw new Error(spaceLimit, {cause: error});
        throw error;
    }
    const url = response.data.file?.url || response.data.url;

    if (!url) {
        throw new Error('No URL in upload response');
    }

    return url;
}

/**
 * Change who sees an uploaded file. Only its uploader and the admins may: the backend answers 403 or 404 otherwise.
 *
 * @returns The file as the backend now describes it
 */
export async function setUploadScope(fileId: string, scope: UploadScope): Promise<UploadedFile> {
    return (await zodiosApi.update_file_api_v1_uploads__file_id__patch({scope}, {params: {file_id: fileId}})) as UploadedFile;
}

/** The unit a size is written in, with its divisor: the same thresholds for the text and for the size filter. */
export function byteUnit(bytes: number): {unit: 'B' | 'KB' | 'MB' | 'GB'; divisor: number} {
    if (bytes >= 1024 * 1024 * 1024) return {unit: 'GB', divisor: 1024 * 1024 * 1024};
    if (bytes >= 1024 * 1024) return {unit: 'MB', divisor: 1024 * 1024};
    if (bytes >= 1024) return {unit: 'KB', divisor: 1024};
    return {unit: 'B', divisor: 1};
}

/**
 * Format byte sizes into human-readable strings with i18n-translated units.
 *
 * Uses svelte-i18n translation keys: common.bytes, common.kilobytes, common.megabytes, common.gigabytes.
 * Works both inside and outside Svelte components via get() from svelte/store.
 *
 * `get()` is a one-off read that no effect tracks: a template that must follow a language change passes its own
 * `$t`, which the template does track.
 *
 * @param bytes - Size in bytes
 * @param translate - The translator to read the units with; defaults to the current one
 * @param locale - The locale to write the number in; defaults to the interface locale
 * @returns Formatted string (e.g. "1.5 MB" in EN, "1,5 Mo" in FR)
 */
export function formatBytes(bytes: number, translate: (key: string) => string = get(_), locale: string = uiLocale()): string {
    const t = translate;
    const labels = {B: t('common.bytes') || 'B', KB: t('common.kilobytes') || 'KB', MB: t('common.megabytes') || 'MB', GB: t('common.gigabytes') || 'GB'};

    if (bytes === 0) return `0 ${labels.B}`;
    const {unit, divisor} = byteUnit(bytes);
    if (unit === 'B') return `${bytes} ${labels.B}`;
    return `${formatFixed(bytes / divisor, 1, {locale})} ${labels[unit]}`;
}
