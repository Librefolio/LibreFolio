import {expect, type Locator} from './playwright';

/**
 * Every control and text of `scope` stands inside the page, and no button cuts its word. The page hides what overflows it
 * and keeps the space of its scrollbar, so its own scroll width tells nothing. Inside the app give the part under test: the
 * closed sidebar and a scrolling row of tabs lie outside a phone on purpose.
 */
export async function expectNothingOutside(scope: Locator): Promise<void> {
    const outside = await scope.evaluate((root) => {
        const width = document.documentElement.getBoundingClientRect().width;
        return [...root.querySelectorAll<HTMLElement>('button, a, input, p, h1, h2, li, span')]
            .filter((element) => element.checkVisibility())
            .map((element) => ({name: element.dataset.testid ?? element.tagName, box: element.getBoundingClientRect(), cut: element.matches('button, a') && element.scrollWidth > element.clientWidth + 1}))
            .filter(({box, cut}) => box.width > 0 && (cut || box.left < -0.5 || box.right > width + 0.5))
            .map(({name, box}) => `${name}: ${Math.round(box.left)}-${Math.round(box.right)} of ${Math.round(width)}`);
    });
    expect(outside, 'controls and texts outside the page, or cut').toEqual([]);
}
