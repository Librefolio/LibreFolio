/**
 * The one controller of a file preview (H2-5): the import wizard, the files page and a broker's import files open it.
 */
import {beforeEach, describe, expect, it, vi} from 'vitest';
import {createFilePreview} from './filePreview.svelte';

const fetchPreview = vi.hoisted(() => vi.fn());
vi.mock('$lib/utils/files/filePreview', () => ({fetchFilePreview: fetchPreview}));

const wrap = (key: string) => `«${key}»`;

beforeEach(() => {
    fetchPreview.mockReset();
});

describe('createFilePreview', () => {
    it('asks for a broker report by default, and for a static file when told', async () => {
        fetchPreview.mockResolvedValue({kind: 'synthetic'});
        const preview = createFilePreview({t: wrap});

        await preview.openPreview('report-1');
        await preview.openPreview('upload-2', {source: 'static'});

        expect(fetchPreview.mock.calls.map(([target]) => target)).toEqual([
            {source: 'brim', fileId: 'report-1'},
            {source: 'static', fileId: 'upload-2'},
        ]);
        expect(preview.show).toBe(true);
        expect(preview.data).toEqual({kind: 'synthetic'});
    });

    it('a failure with no message of its own says «preview failed» in the interface language', async () => {
        fetchPreview.mockRejectedValue(new Error(''));
        const preview = createFilePreview({t: wrap});

        await preview.openPreview('report-1');

        expect(preview.error).toBe(wrap('importWizard.previewFailedFallback'));
        expect(preview.loading).toBe(false);
    });

    it('an answer that arrives after the preview closed is dropped', async () => {
        let answer: (value: unknown) => void = () => {};
        fetchPreview.mockReturnValue(new Promise((resolve) => (answer = resolve)));
        const preview = createFilePreview({t: wrap});

        const opened = preview.openPreview('report-1');
        preview.closePreviewModal();
        answer({kind: 'late'});
        await opened;

        expect(preview.show).toBe(false);
        expect(preview.data).toBeNull();
    });

    it('opens above its caller and tints the rows it was given, until it closes', async () => {
        fetchPreview.mockResolvedValue({});
        const preview = createFilePreview({t: wrap, zIndex: () => 70});

        await preview.openPreview('report-1', {callerZIndex: 100, highlightRows: [3, 4]});
        expect([preview.zIndex, preview.highlightRows]).toEqual([120, [3, 4]]);

        preview.closePreviewModal();
        expect(preview.highlightRows).toEqual([]);
    });
});
