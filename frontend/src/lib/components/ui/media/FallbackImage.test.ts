// @vitest-environment jsdom
/**
 * PV-I4: an image with a chain of addresses. It shows the first, moves on when one cannot load, and is gone once the chain
 * is spent; `SourceIcon` is the same chain ending on the instance's generic source icon.
 */
import {describe, expect, it} from 'vitest';
import {fireEvent, render, screen} from '$test/component';
import SourceIcon from '../display/SourceIcon.svelte';
import {GENERIC_SOURCE_ICON_URL} from '$lib/utils/icons/genericIcon';
import FallbackImage from './FallbackImage.svelte';

const shown = () => screen.queryByTestId('icon');

describe('FallbackImage', () => {
    it('walks its addresses, skipping the empty ones, then draws nothing', async () => {
        render(FallbackImage, {sources: [null, '/one.png', '', '/two.png'], class: 'h-4', 'data-testid': 'icon'});

        expect(shown()).toHaveAttribute('src', '/one.png');
        expect(shown()).toHaveClass('h-4');
        expect(shown()).toHaveAttribute('alt', '');

        await fireEvent.error(shown()!);
        expect(shown()).toHaveAttribute('src', '/two.png');

        await fireEvent.error(shown()!);
        expect(shown()).toBeNull();
    });

    it('with keepPlace, stays on the last address, invisible, once the chain is spent', async () => {
        render(FallbackImage, {sources: ['/one.png', '/two.png'], keepPlace: true, 'data-testid': 'icon'});
        const img = screen.getByTestId('icon');

        await fireEvent.error(img);
        expect(img).toHaveAttribute('src', '/two.png');
        expect(img).toBeVisible();

        await fireEvent.error(img);
        expect(screen.getByTestId('icon'), 'the same element: nothing asked again').toBe(img);
        expect(img).toHaveAttribute('src', '/two.png');
        expect(img).toHaveStyle({visibility: 'hidden'});
    });

    it('starts again on new addresses', async () => {
        const {rerender} = render(FallbackImage, {sources: ['/one.png'], 'data-testid': 'icon'});
        await fireEvent.error(shown()!);
        expect(shown()).toBeNull();

        await rerender({sources: ['/three.png']});

        expect(shown()).toHaveAttribute('src', '/three.png');
    });
});

describe('SourceIcon', () => {
    it("ends on the instance's generic source icon", async () => {
        render(SourceIcon, {src: '/api/v1/icons/aWNvbg.e2e', alt: 'ECB', 'data-testid': 'icon'});

        expect(shown()).toHaveAttribute('src', '/api/v1/icons/aWNvbg.e2e');

        await fireEvent.error(shown()!);

        expect(shown()).toHaveAttribute('src', GENERIC_SOURCE_ICON_URL);
        expect(shown()).toHaveAttribute('alt', 'ECB');
    });
});
