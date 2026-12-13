/**
 * Where a field row puts its label and its control (TL-E, 01/12/2026): on a phone the developer wants the label on the left
 * and the field on the right of its box, as the simulator's rows do. Measured, not looked at.
 *
 * The group is the element that holds the two parts: its first element child is the label part, its last the control part
 * (for `RiskFreeRateField`, the «%» ends it). The box is the row they must span: its content edges, padding excluded.
 */
import type {Locator} from '@playwright/test';

export interface FieldRowEdges {
    /** The box's content edges. */
    boxLeft: number;
    boxRight: number;
    /** The label part's left edge, the control part's right edge. */
    labelLeft: number;
    controlRight: number;
    /** How far apart the two parts' vertical centres are: near 0 when they share one line. */
    centreGap: number;
}

export async function measureFieldRow(group: Locator, box: Locator): Promise<FieldRowEdges> {
    const content = await box.evaluate((element) => {
        const rect = element.getBoundingClientRect();
        const style = getComputedStyle(element);
        return {left: rect.left + parseFloat(style.borderLeftWidth) + parseFloat(style.paddingLeft), right: rect.right - parseFloat(style.borderRightWidth) - parseFloat(style.paddingRight)};
    });
    const parts = await group.evaluate((element) => {
        const first = element.firstElementChild!.getBoundingClientRect();
        const last = element.lastElementChild!.getBoundingClientRect();
        return {labelLeft: first.left, controlRight: last.right, centreGap: Math.abs(first.top + first.height / 2 - (last.top + last.height / 2))};
    });
    return {boxLeft: content.left, boxRight: content.right, ...parts};
}
