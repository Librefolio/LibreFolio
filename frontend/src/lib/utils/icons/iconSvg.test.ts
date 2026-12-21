// @vitest-environment jsdom
/**
 * iconSvg — a lucide icon as an HTML string, for the markup built by hand. jsdom, for the round trip through
 * `sanitizeHtml`: every one of these strings ends in a sanitised `{@html}` sink or in a table cell.
 */
import {describe, expect, it} from 'vitest';
import crownRaw from 'lucide-static/icons/crown.svg?raw';
import eyeRaw from 'lucide-static/icons/eye.svg?raw';
import lockRaw from 'lucide-static/icons/lock.svg?raw';
import pencilRaw from 'lucide-static/icons/pencil.svg?raw';
import {ROLE_SVG} from '$lib/utils/broker/brokerRoleHelpers';
import {sanitizeHtml} from '$lib/utils/core/sanitizeHtml';
import {iconSvg} from './iconSvg';

/** The drawing of an SVG string: its children, as the DOM reads them. */
function shapes(svg: string): string[] {
    const host = document.createElement('div');
    host.innerHTML = svg;
    return [...host.querySelectorAll('svg > *')].map((el) => `${el.localName} ${[...el.attributes].map((a) => `${a.name}=${a.value}`).join(' ')}`);
}

function root(html: string): SVGSVGElement {
    const host = document.createElement('div');
    host.innerHTML = html;
    expect(host.querySelectorAll('svg')).toHaveLength(1);
    return host.querySelector('svg')!;
}

describe('iconSvg', () => {
    it('draws the lucide icon at the size asked for, with its presentation attributes', () => {
        const svg = root(iconSvg(crownRaw, {width: 14}));

        expect(shapes(svg.outerHTML)).toEqual(shapes(crownRaw));
        expect(shapes(svg.outerHTML).length, 'control: the icon has a drawing').toBeGreaterThan(0);
        expect(svg.getAttribute('width')).toBe('14');
        expect(svg.getAttribute('height')).toBe('14');
        expect(svg.getAttribute('viewBox')).toBe('0 0 24 24');
        expect(svg.getAttribute('stroke')).toBe('currentColor');
        expect(svg.getAttribute('stroke-width')).toBe('2');
        expect(svg.getAttribute('fill')).toBe('none');
    });

    it('is one line with nothing around the element: toasts and tooltips keep line breaks', () => {
        const html = iconSvg(crownRaw, {width: 14});

        expect(html.startsWith('<svg ')).toBe(true);
        expect(html.endsWith('</svg>')).toBe(true);
        expect(html).not.toMatch(/\n|<!--|>\s+</);
    });

    it('carries only the class and the style the caller passes', () => {
        const bare = root(iconSvg(crownRaw, {width: 14}));
        expect(bare.hasAttribute('class')).toBe(false);
        expect(bare.hasAttribute('style')).toBe(false);

        const dressed = root(iconSvg(crownRaw, {width: 18, height: 12, className: 'a "b"', style: 'vertical-align:middle'}));
        expect(dressed.getAttribute('width')).toBe('18');
        expect(dressed.getAttribute('height')).toBe('12');
        expect(dressed.getAttribute('class')).toBe('a "b"');
        expect(dressed.getAttribute('style')).toBe('vertical-align:middle');
    });

    it('survives the sanitiser of the {@html} sinks', () => {
        const svg = root(sanitizeHtml(iconSvg(crownRaw, {width: 14, style: 'display:inline-block'})));

        expect(shapes(svg.outerHTML)).toEqual(shapes(crownRaw));
        expect(svg.getAttribute('width')).toBe('14');
        expect(svg.getAttribute('style')).toBe('display:inline-block');
        expect(svg.getAttribute('viewBox')).toBe('0 0 24 24');
    });
});

describe('broker role icons in HTML strings', () => {
    it.each([
        ['OWNER', crownRaw],
        ['EDITOR', pencilRaw],
        ['VIEWER', eyeRaw],
        ['LOCKED', lockRaw],
    ])('%s is the lucide drawing, as the components show it', (role, raw) => {
        expect(shapes(ROLE_SVG[role])).toEqual(shapes(raw));
    });
});
