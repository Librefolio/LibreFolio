// @vitest-environment jsdom
/**
 * PV-I4: an image that cannot load keeps its placeholder drawing (the silhouette of an avatar), instead of leaving an
 * empty circle.
 */
import {describe, expect, it} from 'vitest';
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
