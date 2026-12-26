// @vitest-environment jsdom
/**
 * PV-I4: an image that cannot load keeps its placeholder drawing (the silhouette of an avatar), instead of leaving an
 * empty circle. A thumbnail is asked for at low priority, so the preview a user opens passes before a folder of them.
 */
import {afterEach, describe, expect, it, vi} from 'vitest';
import {fireEvent, render} from '$test/component';
import LazyImage from './LazyImage.svelte';

const placeholder = (container: HTMLElement) => container.querySelector('img.placeholder-img');
const actual = (container: HTMLElement) => container.querySelector('img.actual-img') as HTMLImageElement;

describe('LazyImage', () => {
    it('shows the placeholder while the image loads, and drops it once loaded', async () => {
        const {container} = render(LazyImage, {src: '/one.png', placeholder: 'avatar'});
        expect(placeholder(container)).not.toBeNull();

        await fireEvent.load(actual(container));

        expect(placeholder(container)).toBeNull();
    });

    it('keeps the placeholder when the image cannot load', async () => {
        const {container} = render(LazyImage, {src: '/api/v1/icons/aWNvbg.e2e', placeholder: 'avatar'});

        await fireEvent.error(actual(container));

        expect(placeholder(container)).not.toBeNull();
        expect(actual(container), 'the broken image is out of the way').toHaveClass('hidden');
    });

    it('still shows its fallback address when it has one', async () => {
        const {container} = render(LazyImage, {src: '/one.png', fallback: '/two.png'});

        await fireEvent.error(actual(container));
        expect(actual(container)).toHaveAttribute('src', '/two.png');
        await fireEvent.load(actual(container));

        expect(placeholder(container)).toBeNull();
    });
});

describe('LazyImage thumbnails', () => {
    afterEach(() => vi.unstubAllGlobals());

    const FILE = '3f2b8c1e-5d4a-4e6f-9a7b-0c1d2e3f4a5b';
    const address = `/api/v1/uploads/file/${FILE}?img_preview=240x240`;

    it.each([
        ['given as a file and its preview', {fileId: FILE, previewUrl: address}],
        ['recognised in a plain address', {src: address}],
    ])('asks for a thumbnail at low priority, %s', async (_name, props) => {
        const asked = vi.fn((_url: string, _init?: RequestInit) => new Promise<Response>(() => {}));
        vi.stubGlobal('fetch', asked);

        render(LazyImage, props);

        await vi.waitFor(() => expect(asked).toHaveBeenCalledTimes(1));
        expect(asked.mock.calls[0]).toEqual([address, expect.objectContaining({priority: 'low'})]);
    });
});
