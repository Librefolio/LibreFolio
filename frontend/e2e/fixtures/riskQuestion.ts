/**
 * The Risk tab's questions as a reader reaches them (release 1.5, TJ-F8): on a narrow tab one shows at a time and the
 * others are hidden; on a wide one they are all on the page. One helper for every spec, the static demo's included.
 */
import {expect, type Locator, type Page} from '@playwright/test';

export type RiskQuestion = 'l1' | 'move' | 'l2' | 'l3' | 'l4';

/** Below this width of the tab — not of the screen — one question shows at a time (`NARROW_TAB`, `riskLevelNav.ts`). */
const NARROW_TAB = 576;

/** The row of the questions, once it is drawn for the width the tab has now: right after a resize it may still be the other. */
export async function riskQuestionRow(scope: Page | Locator): Promise<Locator> {
    const panel = 'goto' in scope ? scope.getByTestId('risk-levels-panel') : scope;
    const row = panel.getByTestId('risk-level-nav');
    await expect(async () => {
        const width = await panel.evaluate((element) => element.clientWidth);
        await expect(row).toHaveAttribute('data-layout', width < NARROW_TAB ? 'narrow' : 'wide', {timeout: 500});
    }, 'the row of the questions never settled on the tab’s width').toPass({timeout: 15_000});
    return row;
}

/** Bring a question on screen before reading it: chosen from the menu on a narrow tab, nothing to do on a wide one. */
export async function showRiskQuestion(scope: Page | Locator, question: RiskQuestion): Promise<void> {
    const row = await riskQuestionRow(scope);
    if ((await row.getAttribute('data-layout')) === 'wide' || (await row.getAttribute('data-current')) === question) return;
    await row.getByTestId('risk-level-nav-name').click();
    await row.getByTestId(`risk-level-nav-option-${question}`).click();
    await expect(row).toHaveAttribute('data-current', question);
}
