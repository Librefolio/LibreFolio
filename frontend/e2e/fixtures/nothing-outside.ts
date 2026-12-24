import {expect, type Locator} from './playwright';

/**
 * Every control and text of `scope` stands inside the page, and no button cuts its word. The page hides what overflows it
 * and keeps the space of its scrollbar, so its own scroll width tells nothing. Inside the app give the part under test: the
 * closed sidebar and a scrolling row of tabs lie outside a phone on purpose. `within` narrows the page to one box, such as a card.
 */
export async function expectNothingOutside(scope: Locator, {within}: {within?: Locator} = {}): Promise<void> {
    const box = await (within ?? scope.page().locator('html')).elementHandle();
    const outside = await scope.evaluate((root, frame) => {
        const {left, right} = frame!.getBoundingClientRect();
        return [...root.querySelectorAll<HTMLElement>('button, a, input, p, h1, h2, li, span')]
            .filter((element) => element.checkVisibility())
            .map((element) => ({name: element.dataset.testid ?? element.tagName, box: element.getBoundingClientRect(), cut: element.matches('button, a') && element.scrollWidth > element.clientWidth + 1}))
            .filter(({box, cut}) => box.width > 0 && (cut || box.left < left - 0.5 || box.right > right + 0.5))
            .map(({name, box}) => `${name}: ${Math.round(box.left)}-${Math.round(box.right)} of ${Math.round(left)}-${Math.round(right)}`);
    }, box);
    expect(outside, 'controls and texts outside, or cut').toEqual([]);
}
