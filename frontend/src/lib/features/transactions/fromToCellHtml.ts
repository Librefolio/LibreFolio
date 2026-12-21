/**
 * From/To cells of a linked pair (D3, plan 31_brimDegiro): the bulk editor and the import wizard draw them alike (H2-2).
 * Callers pass already-escaped HTML for the values.
 */

/** Two lines, "From:" and "To:", with labels padded to the longer one. */
export function renderFromToHtml(fromHtml: string, toHtml: string, labels: {from: string; to: string}): string {
    const maxCh = Math.max(labels.from.length, labels.to.length) + 2;
    const labelCls = 'inline-block text-lf-muted font-medium';
    const labelStyle = `min-width:${maxCh}ch`;
    return `<div class="flex flex-col gap-0.5 text-xs leading-tight min-h-[2.5rem] justify-center"><span><span class="${labelCls}" style="${labelStyle}">${labels.from}:</span> ${fromHtml}</span><hr class="border-lf-subtle my-0.5"/><span><span class="${labelCls}" style="${labelStyle}">${labels.to}:</span> ${toHtml}</span></div>`;
}
