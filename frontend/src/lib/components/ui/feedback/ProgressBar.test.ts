// @vitest-environment jsdom
/**
 * ProgressBar — the one progress bar, a native `<progress>`.
 *
 * jsdom draws nothing, so what is checked here is the contract: the element, its accessible name, its value and maximum, the
 * state without a value (indeterminate), and the variants it publishes. The look is in the component's `<style>`.
 */
import {afterEach, describe, expect, it} from 'vitest';
import {cleanup, render, screen} from '$test/component';
import ProgressBar from './ProgressBar.svelte';

afterEach(cleanup);

const bar = () => screen.getByRole('progressbar', {name: 'Uploading'}) as HTMLProgressElement;

describe('ProgressBar', () => {
    it('is a native <progress> with the accessible name it is given', () => {
        render(ProgressBar, {label: 'Uploading', value: 25});

        expect(bar().tagName).toBe('PROGRESS');
    });

    it('carries its value on a maximum of 100 unless told otherwise', () => {
        render(ProgressBar, {label: 'Uploading', value: 25});

        expect([bar().value, bar().max, bar().position]).toEqual([25, 100, 0.25]);
        expect(['aria-valuemin', 'aria-valuemax', 'aria-valuenow'].map((name) => bar().getAttribute(name))).toEqual(['0', '100', '25']);
    });

    it('measures against its own maximum and never draws past it', () => {
        render(ProgressBar, {label: 'Uploading', value: 40, max: 10});

        expect([bar().max, bar().position]).toEqual([10, 1]);
    });

    it.each([undefined, null])('is indeterminate without a value (%s): no value on the element and none announced', (value) => {
        render(ProgressBar, {label: 'Uploading', value});

        expect(bar().hasAttribute('value')).toBe(false);
        expect(bar().position).toBe(-1);
        expect(bar().hasAttribute('aria-valuenow')).toBe(false);
        expect(bar().hasAttribute('aria-valuemax')).toBe(false);
    });

    it('goes from indeterminate to measured and back, on the same element', async () => {
        const view = render(ProgressBar, {label: 'Uploading', value: null});
        const element = bar();

        await view.rerender({label: 'Uploading', value: 60});
        expect([bar().position, bar().getAttribute('aria-valuenow')]).toEqual([0.6, '60']);

        await view.rerender({label: 'Uploading', value: null});
        expect(bar().hasAttribute('value')).toBe(false);
        expect(bar().hasAttribute('aria-valuenow')).toBe(false);
        expect(bar()).toBe(element);
    });

    it('a value of zero is a measure, not the indeterminate state', () => {
        render(ProgressBar, {label: 'Uploading', value: 0});

        expect([bar().hasAttribute('value'), bar().position, bar().getAttribute('aria-valuenow')]).toEqual([true, 0, '0']);
    });

    it('publishes its tone and how it moves without a value', () => {
        render(ProgressBar, {label: 'Uploading'});
        expect([bar().dataset.tone, bar().dataset.indeterminate]).toEqual(['checked', 'slide']);
        cleanup();

        render(ProgressBar, {label: 'Uploading', tone: 'ai', indeterminate: 'pulse'});
        expect([bar().dataset.tone, bar().dataset.indeterminate]).toEqual(['ai', 'pulse']);
    });

    it('passes the test id and data attributes to the bar, and lets the caller announce other figures than it draws', () => {
        render(ProgressBar, {label: 'Uploading', value: 25, 'data-testid': 'wait-bar', 'data-mode': 'elapsed', 'aria-valuenow': 15, 'aria-valuemax': 60});

        const element = screen.getByTestId('wait-bar') as HTMLProgressElement;
        expect(element).toBe(bar());
        expect(element.dataset.mode).toBe('elapsed');
        expect([element.getAttribute('aria-valuenow'), element.getAttribute('aria-valuemax'), element.position]).toEqual(['15', '60', 0.25]);
    });
});
