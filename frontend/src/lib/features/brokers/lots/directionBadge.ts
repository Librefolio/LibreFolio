/** The LONG/SHORT pill of an HTML table cell: the Lots table and the Dashboard's position tables draw the same one. */
import {escapeHtml} from '$lib/utils/core/escapeHtml';

/** `label` is the translated `brokers.lots.directionLong` / `directionShort`; `extraClasses` carries size and position only. */
export function directionBadgeHtml(direction: 'LONG' | 'SHORT', label: string, extraClasses = ''): string {
    const long = direction === 'LONG';
    const tone = long ? 'border border-lf-side-long/40 bg-lf-side-long-soft text-lf-side-long' : 'border border-lf-side-short/40 bg-lf-side-short-soft text-lf-side-short';
    const arrow = long ? '↗' : '↘';
    return `<span class="inline-flex items-center gap-1 rounded-full px-2 py-1 text-xs font-semibold ${tone} ${extraClasses}" data-testid="direction-badge" data-direction="${direction}">${arrow}<span>${escapeHtml(label)}</span></span>`;
}
