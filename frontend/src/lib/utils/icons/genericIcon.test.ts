// @vitest-environment jsdom
/**
 * PV-I4: the end of an icon's chain (the plan's D15). An icon of a price or rate source, or of an import plugin, that
 * cannot load ends on a generic icon of the instance, never on a broken square.
 */
import {existsSync, readFileSync} from 'node:fs';
import {afterEach, beforeAll, describe, expect, it} from 'vitest';
import {startImageErrorFallback} from '$lib/features/security/imageErrorFallback';
import {assetIconFallbackAttributes, GENERIC_BROKER_ICON_URL, GENERIC_SOURCE_ICON_URL, iconFallbackAttributes} from './genericIcon';

function image(attributes: string): HTMLImageElement {
    document.body.innerHTML = `<img src="/api/v1/icons/aWNvbg.e2e"${attributes}>`;
    return document.body.querySelector('img') as HTMLImageElement;
}

const fail = (img: HTMLImageElement) => img.dispatchEvent(new Event('error'));

beforeAll(() => {
    startImageErrorFallback();
});

afterEach(() => {
    document.body.innerHTML = '';
});

describe('the generic icons', () => {
    it.each([
        ['source', GENERIC_SOURCE_ICON_URL],
        ['broker', GENERIC_BROKER_ICON_URL],
    ])('the %s one is a file of the instance, drawn in the repository', (name, url) => {
        expect(url).toBe(`/icons/generic/${name}.svg`);
        const path = `static${url}`;
        expect(existsSync(path)).toBe(true);
        const svg = readFileSync(path, 'utf8');
        expect(svg).toContain('<svg');
        expect(svg, 'it asks no other site for anything').not.toMatch(/href=|url\(|<image|<script/i);
    });
});

describe('assetIconFallbackAttributes', () => {
    it("gives an asset's own icon way to its type's drawing", () => {
        const img = image(assetIconFallbackAttributes(true, 'ETF'));

        fail(img);
        expect(img.getAttribute('src')).toMatch(/^\/icons\/asset-types\/.+\.png$/);

        fail(img);
        expect(img.style.display).toBe('none');
    });

    it('adds nothing to walk when the image already is the type drawing', () => {
        expect(assetIconFallbackAttributes(false, 'ETF')).toBe(' data-hide-on-error="display"');
    });
});

describe('iconFallbackAttributes', () => {
    it('walks the addresses given, then hides the image', () => {
        const img = image(iconFallbackAttributes([GENERIC_SOURCE_ICON_URL]));

        fail(img);
        expect(img.getAttribute('src')).toBe(GENERIC_SOURCE_ICON_URL);
        expect(img.style.display).toBe('');

        fail(img);
        expect(img.style.display).toBe('none');
    });

    it('can keep the room of the image once the chain is spent', () => {
        const img = image(iconFallbackAttributes([], 'visibility'));

        fail(img);
        expect(img.style.visibility).toBe('hidden');
    });

    it('writes an address as data, never as markup', () => {
        const hostile = '/icons/a"><b>.png';

        const img = image(iconFallbackAttributes([hostile]));
        expect(document.body.querySelector('b')).toBeNull();

        fail(img);
        expect(img.getAttribute('src')).toBe(hostile);
    });
});
