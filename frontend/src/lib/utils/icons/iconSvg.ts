/**
 * A lucide icon as an HTML string, for the markup built by hand (toasts, tooltips, table cells): `lucide-svelte` only
 * draws components. The drawing is `lucide-static`'s, imported one file per icon, so only the icons used are bundled:
 *
 *     import crownRaw from 'lucide-static/icons/crown.svg?raw';
 *     iconSvg(crownRaw, {width: 14});
 *
 * `lucide-static` stays on the version of `lucide-svelte` (`lucideVersions.gate.test.ts`).
 */
import {escapeHtml} from '$lib/utils/core/escapeHtml';

export interface IconSvgOptions {
    /** Width in pixels, and height when `height` is not given. */
    width: number;
    height?: number;
    className?: string;
    style?: string;
}

/**
 * The icon on one line, with nothing around the element: the sinks that keep line breaks would show them. The size,
 * the class and the style are the caller's; the file's own `lucide` classes are dropped.
 */
export function iconSvg(raw: string, {width, height = width, className, style}: IconSvgOptions): string {
    const svg = raw
        .slice(raw.indexOf('<svg')) // the file opens with a licence comment
        .replace(/\s+/g, ' ')
        .replace(/> </g, '><')
        .replace(/ (\/?>)/g, '$1')
        .trim();
    const end = svg.indexOf('>');
    const root = svg
        .slice(0, end)
        .replace(/ class="[^"]*"/, '')
        .replace(/ width="[^"]*"/, ` width="${width}"`)
        .replace(/ height="[^"]*"/, ` height="${height}"`);
    const extra = (className ? ` class="${escapeHtml(className)}"` : '') + (style ? ` style="${escapeHtml(style)}"` : '');
    return root + extra + svg.slice(end);
}
