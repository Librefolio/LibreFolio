// @vitest-environment jsdom
/**
 * AssetIcon — what the request for a custom icon tells the site that holds it (release 1.5, privacy).
 *
 * The asset forms hand the component an address as typed, before the save: the browser then asks that site, and
 * `referrerpolicy="no-referrer"` keeps the instance's address out of the request.
 */
import {describe, expect, it} from 'vitest';
import {render, screen} from '$test/component';
import AssetIcon from './AssetIcon.svelte';

describe('AssetIcon', () => {
    it('asks for the custom icon without saying which instance asks', () => {
        render(AssetIcon, {iconUrl: 'https://icons.example.org/acme.png', altText: 'Acme'});

        const image = screen.getByRole('img', {name: 'Acme'});
        expect(image).toHaveAttribute('src', 'https://icons.example.org/acme.png');
        expect(image).toHaveAttribute('referrerpolicy', 'no-referrer');
    });
});
