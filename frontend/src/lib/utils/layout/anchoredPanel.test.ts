// @vitest-environment jsdom
/**
 * dismissOnOutsideClick — the backdrop's job without the backdrop (FS-P3).
 *
 * A full-screen backdrop under a panel took the click outside, closed the panel and kept the click from anything under
 * it: one click, one layer. The listener does the same from the window, in the capture phase.
 */
import {afterEach, beforeEach, describe, expect, it, vi, type Mock} from 'vitest';
import {fireEvent} from '@testing-library/dom';
import {dismissOnOutsideClick} from './anchoredPanel';

let panel: HTMLDivElement;
let outsideButton: HTMLButtonElement;
let pressedOutside: Mock<(event: MouseEvent) => void>;
let close: Mock<() => void>;
let stop: () => void;

/** A pointer click: a press, then the click (`detail` 1, as a real pointer's). */
async function pointerClick(target: Element, pressOn: Element = target): Promise<void> {
    await fireEvent.pointerDown(pressOn);
    await fireEvent.click(target, {detail: 1});
}

beforeEach(() => {
    panel = document.createElement('div');
    panel.innerHTML = '<button type="button">inside</button>';
    outsideButton = document.createElement('button');
    pressedOutside = vi.fn<(event: MouseEvent) => void>();
    outsideButton.addEventListener('click', pressedOutside);
    document.body.append(panel, outsideButton);
    close = vi.fn<() => void>();
    stop = dismissOnOutsideClick((el) => panel.contains(el), close);
});

afterEach(() => {
    stop();
    document.body.innerHTML = '';
});

describe('dismissOnOutsideClick', () => {
    it('closes on a click outside, and the click goes no further', async () => {
        await pointerClick(outsideButton);
        expect(close).toHaveBeenCalledTimes(1);
        expect(pressedOutside).not.toHaveBeenCalled();
    });

    it('leaves a click inside alone', async () => {
        await pointerClick(panel.querySelector('button')!);
        expect(close).not.toHaveBeenCalled();
    });

    it('a drag that starts inside and ends outside does not close', async () => {
        await pointerClick(outsideButton, panel.querySelector('button')!);
        expect(close).not.toHaveBeenCalled();
        // The next click outside does.
        await pointerClick(outsideButton);
        expect(close).toHaveBeenCalledTimes(1);
    });

    it('a click from the keyboard is not the pointer the backdrop caught', async () => {
        await fireEvent.click(outsideButton, {detail: 0});
        expect(close).not.toHaveBeenCalled();
        expect(pressedOutside).toHaveBeenCalledTimes(1);
    });

    it('a target already detached is not outside', async () => {
        const gone = document.createElement('span');
        gone.addEventListener('pointerdown', () => gone.remove());
        document.body.append(gone);
        await fireEvent.pointerDown(gone);
        await fireEvent.click(gone, {detail: 1});
        expect(close).not.toHaveBeenCalled();
    });

    it('a click whose press came before it listened (the press that opened the panel) is left alone', async () => {
        await fireEvent.click(outsideButton, {detail: 1});
        expect(close).not.toHaveBeenCalled();
        expect(pressedOutside).toHaveBeenCalledTimes(1);
    });

    it('stops listening once cleaned up', async () => {
        stop();
        await pointerClick(outsideButton);
        expect(close).not.toHaveBeenCalled();
        expect(pressedOutside).toHaveBeenCalledTimes(1);
    });
});
