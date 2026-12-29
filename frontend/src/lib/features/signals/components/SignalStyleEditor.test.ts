// @vitest-environment jsdom
/**
 * SignalStyleEditor — the style of a signal's line (85 BTN-8b).
 *
 * - The preview is a standard Button named after the setting it opens (`chartSettings.style.lineType`, or
 *   `chartSettings.style.width` when the line type is hidden), with `aria-expanded` following the popover.
 * - The choices are radios (`role="radio"`, `aria-checked`) in radiogroups named `chartSettings.style.markerStart`,
 *   `.lineType`, `.width`, `.markerEnd`; each radio named from the catalogue (`style.marker.*`, `style.line.*`,
 *   `style.widthPx`), never by its raw code («arrow», «width 2»). The one in force is checked; a click hands the key and
 *   the value to `onstylechange`.
 * - `simplified` drops the marker groups; `hideLineType` drops the line-type group.
 * - A colour dragged in the picker is handed over 100 ms after the last move; closing the editor hands over the one
 *   still waiting, once (FM-5).
 * Names are read by key; the style is the test's own.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {get} from 'svelte/store';
import {fireEvent, render, screen, setupI18n, within} from '$test/component';
import {_} from '$lib/i18n';
import type {SignalStyle} from '$lib/features/signals';
import SignalStyleEditor from './SignalStyleEditor.svelte';

const STYLE = {color: '#3366cc', lineWidth: 2, lineType: 'dashed', markerStart: 'circle', markerEnd: null} as unknown as SignalStyle;
const tr = (key: string, values?: Record<string, unknown>) => get(_)(key, values ? {values: values as Record<string, string>} : undefined);

beforeAll(async () => {
    await setupI18n();
});

function mount(props: Record<string, unknown> = {}) {
    const onstylechange = vi.fn();
    render(SignalStyleEditor, {style: STYLE, onstylechange, ...props});
    return {onstylechange};
}

async function openPopover(name = tr('chartSettings.style.lineType')) {
    const toggle = screen.getByRole('button', {name});
    expect(toggle).toHaveAttribute('aria-expanded', 'false');
    await fireEvent.click(toggle);
    expect(toggle).toHaveAttribute('aria-expanded', 'true');
    return screen.getByTestId('signal-style-popover');
}

const group = (popover: HTMLElement, key: string) => within(popover).getByRole('radiogroup', {name: tr(`chartSettings.style.${key}`)});
const checked = (radiogroup: HTMLElement) =>
    within(radiogroup)
        .getAllByRole('radio')
        .filter((radio) => radio.getAttribute('aria-checked') === 'true')
        .map((radio) => radio.getAttribute('aria-label'));

describe('SignalStyleEditor — the preview button (85 BTN-8b)', () => {
    it('is a Button named after the line type, its aria-expanded following the popover', async () => {
        mount();
        expect(screen.queryByTestId('signal-style-popover')).toBeNull();
        await openPopover();
        expect(screen.getByTestId('signal-style-popover')).toBeInTheDocument();
    });

    it('named after the width when the line type is hidden, with no line-type group', async () => {
        mount({hideLineType: true});
        const popover = await openPopover(tr('chartSettings.style.width'));
        expect(within(popover).queryByRole('radiogroup', {name: tr('chartSettings.style.lineType')})).toBeNull();
        expect(group(popover, 'width')).toBeInTheDocument();
    });
});

describe('SignalStyleEditor — the choices are named radios (85 BTN-8b)', () => {
    it('four radiogroups, each radio named from the catalogue, the style in force checked', async () => {
        mount();
        const popover = await openPopover();

        const start = group(popover, 'markerStart');
        expect(
            within(start)
                .getAllByRole('radio')
                .map((radio) => radio.getAttribute('aria-label')),
        ).toEqual(['none', 'arrow', 'circle', 'diamond', 'rect', 'pin'].map((mk) => tr(`chartSettings.style.marker.${mk}`)));
        expect(checked(start)).toEqual([tr('chartSettings.style.marker.circle')]);
        expect(checked(group(popover, 'markerEnd'))).toEqual([tr('chartSettings.style.marker.none')]);

        const lineType = group(popover, 'lineType');
        expect(
            within(lineType)
                .getAllByRole('radio')
                .map((radio) => radio.getAttribute('aria-label')),
        ).toEqual(['solid', 'dashed', 'dotted'].map((lt) => tr(`chartSettings.style.line.${lt}`)));
        expect(checked(lineType)).toEqual([tr('chartSettings.style.line.dashed')]);

        const width = group(popover, 'width');
        expect(
            within(width)
                .getAllByRole('radio')
                .map((radio) => radio.getAttribute('aria-label')),
        ).toEqual([1, 2, 3, 4].map((n) => tr('chartSettings.style.widthPx', {n})));
        expect(checked(width)).toEqual([tr('chartSettings.style.widthPx', {n: 2})]);

        for (const radio of within(popover).getAllByRole('radio')) {
            const label = radio.getAttribute('aria-label') ?? '';
            expect(label, 'no raw code as a name').not.toMatch(/^(none|arrow|circle|diamond|rect|pin|solid|dashed|dotted|width \d)$/);
            expect(label).not.toMatch(/^chartSettings\./);
        }
    });

    it.each([
        {groupKey: 'markerStart', name: () => tr('chartSettings.style.marker.arrow'), key: 'markerStart', value: 'arrow'},
        {groupKey: 'markerEnd', name: () => tr('chartSettings.style.marker.pin'), key: 'markerEnd', value: 'pin'},
        {groupKey: 'markerStart', name: () => tr('chartSettings.style.marker.none'), key: 'markerStart', value: null},
        {groupKey: 'lineType', name: () => tr('chartSettings.style.line.dotted'), key: 'lineType', value: 'dotted'},
        {groupKey: 'width', name: () => tr('chartSettings.style.widthPx', {n: 4}), key: 'lineWidth', value: 4},
    ])('a click on $groupKey → onstylechange($key, $value)', async ({groupKey, name, key, value}) => {
        const {onstylechange} = mount();
        const popover = await openPopover();
        await fireEvent.click(within(group(popover, groupKey)).getByRole('radio', {name: name()}));
        expect(onstylechange).toHaveBeenCalledExactlyOnceWith(key, value);
    });

    it('writes the ✕ of «no marker» in the secondary text on the tinted radio, in the muted text elsewhere (round 5, D5)', async () => {
        mount();
        const popover = await openPopover();
        const cross = (groupKey: string) =>
            within(group(popover, groupKey))
                .getByRole('radio', {name: tr('chartSettings.style.marker.none')})
                .querySelector('span');

        // markerEnd is null: its ✕ sits on the selected tint. markerStart is a circle: its ✕ does not.
        expect(cross('markerEnd')).toHaveClass('text-lf-secondary');
        expect(cross('markerEnd')).not.toHaveClass('text-lf-muted');
        expect(cross('markerStart')).toHaveClass('text-lf-muted');
        expect(cross('markerStart')).not.toHaveClass('text-lf-secondary');
    });

    it('simplified: no marker groups, the line type and width still there', async () => {
        mount({simplified: true});
        const popover = await openPopover();
        expect(within(popover).queryByRole('radiogroup', {name: tr('chartSettings.style.markerStart')})).toBeNull();
        expect(within(popover).queryByRole('radiogroup', {name: tr('chartSettings.style.markerEnd')})).toBeNull();
        expect(group(popover, 'lineType')).toBeInTheDocument();
        expect(group(popover, 'width')).toBeInTheDocument();
    });
});

describe('SignalStyleEditor — where the popover opens and how it closes (FS-P3)', () => {
    const PREVIEW = {left: 400, top: 500, width: 120, height: 28};
    const POPOVER = {width: 300, height: 150};

    function rect(left: number, top: number, width: number, height: number): DOMRect {
        return {left, top, width, height, right: left + width, bottom: top + height, x: left, y: top, toJSON: () => ({})} as DOMRect;
    }

    async function openAt(previewLeft: number) {
        vi.stubGlobal('innerWidth', 1000);
        vi.stubGlobal('innerHeight', 800);
        const spy = vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockImplementation(function (this: HTMLElement) {
            if (this.dataset.testid === 'signal-style-popover') return rect(0, 0, POPOVER.width, POPOVER.height);
            if (this.querySelector(':scope > button[aria-expanded]')) return rect(previewLeft, PREVIEW.top, PREVIEW.width, PREVIEW.height);
            return rect(0, 0, 0, 0);
        });
        mount();
        const popover = await openPopover();
        return {popover, restore: () => (spy.mockRestore(), vi.unstubAllGlobals())};
    }

    it('centred over the preview, 4 px above it: the place the CSS gave it', async () => {
        const {popover, restore} = await openAt(PREVIEW.left);
        // Offsets inside the preview's box: (120 − 300) / 2 = −90; −4 − 150 = −154.
        expect(popover.style.left).toBe('-90px');
        expect(popover.style.top).toBe('-154px');
        restore();
    });

    it('near the right edge it stays 8 px inside the viewport (declared: the CSS let it cross the edge)', async () => {
        const {popover, restore} = await openAt(900);
        // Centred it would start at 900 + 60 − 150 = 810 and end at 1110; kept at 1000 − 8 − 300 = 692 → 692 − 900.
        expect(popover.style.left).toBe('-208px');
        restore();
    });

    it('a click outside closes it and presses nothing under it', async () => {
        const under = document.createElement('button');
        const pressed = vi.fn();
        under.addEventListener('click', pressed);
        document.body.append(under);
        const {restore} = await openAt(PREVIEW.left);
        await fireEvent.pointerDown(under);
        await fireEvent.click(under, {detail: 1});
        expect(screen.queryByTestId('signal-style-popover')).toBeNull();
        expect(pressed).not.toHaveBeenCalled();
        under.remove();
        restore();
    });
});

describe('SignalStyleEditor — the colour picker hands over the last colour, once (FM-5)', () => {
    beforeEach(() => void vi.useFakeTimers());
    afterEach(() => void vi.useRealTimers());

    function mountPicker() {
        const onstylechange = vi.fn();
        const {container, unmount} = render(SignalStyleEditor, {style: STYLE, onstylechange});
        const picker = container.querySelector<HTMLInputElement>('input[type="color"]')!;
        return {onstylechange, picker, unmount};
    }

    it('while dragging: only the last colour, 100 ms after the last move', async () => {
        const {onstylechange, picker} = mountPicker();
        await fireEvent.input(picker, {target: {value: '#111111'}});
        vi.advanceTimersByTime(99);
        await fireEvent.input(picker, {target: {value: '#222222'}});
        vi.advanceTimersByTime(99);
        expect(onstylechange).not.toHaveBeenCalled();
        vi.advanceTimersByTime(1);
        expect(onstylechange.mock.calls).toEqual([['color', '#222222']]);
    });

    it('closed before the wait ends: the last colour is handed over at the closing, and nothing afterwards', async () => {
        const {onstylechange, picker, unmount} = mountPicker();
        await fireEvent.input(picker, {target: {value: '#111111'}});
        await fireEvent.input(picker, {target: {value: '#222222'}});
        unmount();
        expect(onstylechange.mock.calls).toEqual([['color', '#222222']]);
        vi.advanceTimersByTime(1000);
        expect(onstylechange).toHaveBeenCalledTimes(1);
    });

    it('confirmed before the wait ends: handed over once', async () => {
        const {onstylechange, picker, unmount} = mountPicker();
        await fireEvent.input(picker, {target: {value: '#222222'}});
        await fireEvent.change(picker);
        vi.advanceTimersByTime(1000);
        unmount();
        expect(onstylechange.mock.calls).toEqual([['color', '#222222']]);
    });

    it('closed with nothing waiting: nothing is handed over', () => {
        const {onstylechange, unmount} = mountPicker();
        unmount();
        expect(onstylechange).not.toHaveBeenCalled();
    });
});
