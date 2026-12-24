/** The LONG/SHORT pill of an HTML table cell: the Lots table and the Dashboard's position tables draw the same one. */
import {escapeHtml} from '$lib/utils/core/escapeHtml';

/** `label` is the translated `brokers.lots.directionLong` / `directionShort`; `extraClasses` carries size and position only. */
export function directionBadgeHtml(direction: 'LONG' | 'SHORT', label: string, extraClasses = ''): string {
    const long = direction === 'LONG';
    /* colour: closest role, to review: LONG/SHORT is a direction, not a state; success and danger tints are the nearest (not gain/loss, rule 7) */
    const tone = long ? 'border border-lf-success-line bg-lf-success-soft text-lf-success-on-soft' : 'border border-lf-danger-line bg-lf-danger-soft text-lf-danger-on-soft';
    const arrow = long ? '↗' : '↘';
    return `<span class="inline-flex items-center gap-1 rounded-full px-2 py-1 text-xs font-semibold ${tone} ${extraClasses}" data-testid="direction-badge" data-direction="${direction}">${arrow}<span>${escapeHtml(label)}</span></span>`;
}
