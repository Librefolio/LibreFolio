/**
 * The tag chips of the transaction grids whose cells are HTML strings: the import review and the bulk editor.
 *
 * A tag is the user's own text (or a file's), so it is escaped here, once.
 */
import {getStringColor} from '$lib/utils/colors';
import {escapeHtml} from '$lib/utils/core/escapeHtml';

/** How the chips sit in their cell: on one line that the cell clips (import review), or wrapping (bulk editor). */
export type TagChipLayout = 'oneLine' | 'wrapped';

/** One chip per tag, each in the colour its text gives it. The element around them is the caller's. */
export function tagChipsHtml(tags: readonly string[], layout: TagChipLayout): string {
    const classes = layout === 'oneLine' ? 'inline-block shrink-0 px-1.5 py-0.5 text-[10px] rounded' : 'inline-block px-1.5 py-0.5 text-[10px] rounded mr-0.5 mb-0.5';
    return tags
        .map((tag) => {
            const c = getStringColor(tag);
            return `<span class="${classes}" style="background:${c.bg};color:${c.text}">${escapeHtml(tag)}</span>`;
        })
        .join('');
}
