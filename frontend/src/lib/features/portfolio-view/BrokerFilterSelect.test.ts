// @vitest-environment jsdom
/**
 * BrokerFilterSelect — the broker filter of the portfolio toolbar, on the placement engine (FS-P1; Vitest + jsdom).
 *
 * What is pinned:
 * - the menu is a fixed panel placed under its trigger (the toolbars' fixed dropdown): jsdom lays nothing out, so the
 *   trigger's and the panel's boxes are stubbed and the placement is read from the panel's `left`/`top`;
 * - a click on the trigger again, on an option or on the panel keeps or toggles it as before; a click elsewhere closes
 *   it; a click whose target left the page before the listener ran (a re-rendered node) does not close it;
 * - the chevron and the tick are icons, not text.
 *
 * No translated text is asserted: options are found by their test id.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {fireEvent, render, screen, setupI18n} from '$test/component';
import BrokerFilterSelect from './BrokerFilterSelect.svelte';

const BROKERS = [
    {id: 1, name: 'Alpha'},
    {id: 2, name: 'Beta'},
];

function mount(selectedIds: number[] = []) {
    const onselect = vi.fn();
    render(BrokerFilterSelect, {brokers: BROKERS as never, selectedIds, active: selectedIds.length > 0, onselect});
    return {onselect, trigger: screen.getByTestId('broker-filter-trigger')};
}

const panel = () => document.querySelector<HTMLElement>('[data-broker-filter-panel]');

function stubBox(el: Element, rect: {left: number; top: number; width: number; height: number}) {
    el.getBoundingClientRect = () => ({...rect, right: rect.left + rect.width, bottom: rect.top + rect.height, x: rect.left, y: rect.top, toJSON: () => ({})}) as DOMRect;
}

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    vi.stubGlobal('innerWidth', 1280);
    vi.stubGlobal('innerHeight', 800);
});

afterEach(() => {
    vi.unstubAllGlobals();
});

describe('BrokerFilterSelect — placement', () => {
    it('places the panel 4 px under the trigger, and above it near the bottom edge', async () => {
        const {trigger} = mount();
        stubBox(trigger, {left: 100, top: 50, width: 120, height: 30});
        // The panel's box is stubbed on the prototype: the panel is created by the click below.
        const proto = vi.spyOn(HTMLDivElement.prototype, 'getBoundingClientRect').mockReturnValue({left: 0, top: 0, right: 224, bottom: 200, width: 224, height: 200, x: 0, y: 0, toJSON: () => ({})} as DOMRect);
        await fireEvent.click(trigger);
        expect(panel()?.style.left).toBe('100px');
        expect(panel()?.style.top).toBe('84px');

        stubBox(trigger, {left: 100, top: 700, width: 120, height: 30});
        await fireEvent(window, new Event('resize'));
        expect(panel()?.style.top).toBe('496px');
        proto.mockRestore();
    });
});

describe('BrokerFilterSelect — outside click', () => {
    it('opens from the trigger and closes from it', async () => {
        const {trigger} = mount();
        await fireEvent.click(trigger);
        expect(panel()).not.toBeNull();
        await fireEvent.click(trigger);
        expect(panel()).toBeNull();
    });

    it('stays open on a click on an option, and tells the view the new set', async () => {
        const {trigger, onselect} = mount();
        await fireEvent.click(trigger);
        await fireEvent.click(screen.getByTestId('broker-filter-item-2'));
        expect(onselect).toHaveBeenCalledWith([2]);
        expect(panel()).not.toBeNull();
    });

    it('closes on a click elsewhere in the page', async () => {
        const {trigger} = mount();
        await fireEvent.click(trigger);
        await fireEvent.click(document.body);
        expect(panel()).toBeNull();
    });

    it('stays open when the clicked node left the page before the listener ran', async () => {
        const {trigger} = mount();
        await fireEvent.click(trigger);
        // A node that removes itself on its own click: the click still bubbles to the document, its target detached.
        const vanishing = document.body.appendChild(document.createElement('span'));
        vanishing.addEventListener('click', () => vanishing.remove());
        await fireEvent.click(vanishing);
        expect(vanishing.isConnected).toBe(false);
        expect(panel()).not.toBeNull();
    });
});

describe('BrokerFilterSelect — icons', () => {
    it('draws the chevron and the tick of a selected broker as icons', async () => {
        const {trigger} = mount([1]);
        expect(trigger.querySelector('svg')).not.toBeNull();
        await fireEvent.click(trigger);
        const icons = (id: number) => screen.getByTestId(`broker-filter-item-${id}`).querySelectorAll('svg').length;
        expect(icons(1)).toBe(icons(2) + 1);
    });
});
