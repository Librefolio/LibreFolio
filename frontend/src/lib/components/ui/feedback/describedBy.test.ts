// @vitest-environment jsdom
/**
 * describedBy — an element's description for a screen reader (85 BTN-9): a hidden span at the end of `body`
 * (`data-lf-description`, id `lf-described-N`), listed in the element's `aria-describedby` beside the caller's own ids.
 *
 * - `set(text)` creates the span on the first text, replaces its text after, and an empty text drops it;
 * - the caller's own ids stay in `aria-describedby`, in their order, before the description's;
 * - `drop()` (the action's `destroy`) removes the span and its id, and leaves the caller's ids alone;
 * - two elements get two descriptions, never one shared.
 * The description is read as a reader computes it (`toHaveAccessibleDescription`); the attribute is read only where it
 * is the subject (the caller's own ids).
 */
import {afterEach, describe, expect, it} from 'vitest';
import '$test/component';
import {attachDescription, describedBy} from './describedBy';

const spans = () => document.querySelectorAll<HTMLElement>('[data-lf-description]');

function host(): HTMLElement {
    const element = document.createElement('button');
    element.textContent = 'Rate';
    document.body.appendChild(element);
    return element;
}

afterEach(() => {
    document.body.innerHTML = '';
});

describe('attachDescription', () => {
    it('set: the text becomes the description, in one hidden span; a new text replaces it in the same span', () => {
        const element = host();
        const description = attachDescription(element);
        expect(spans(), 'nothing before a text').toHaveLength(0);
        description.set('What the rate counts.');
        expect(element).toHaveAccessibleDescription('What the rate counts.');
        expect(element).toHaveAccessibleName('Rate');
        const [span] = spans();
        expect(span).not.toBeVisible();
        expect(span.id).toMatch(/^lf-described-\d+$/);
        description.set('Another text.');
        expect(element).toHaveAccessibleDescription('Another text.');
        expect(spans()).toHaveLength(1);
        expect(spans()[0], 'the same span').toBe(span);
    });

    it('an empty text drops the description; a text after it brings one back', () => {
        const element = host();
        const description = attachDescription(element);
        description.set('Help.');
        description.set('');
        expect(element).not.toHaveAccessibleDescription();
        expect(element).not.toHaveAttribute('aria-describedby');
        expect(spans()).toHaveLength(0);
        description.set('Back.');
        expect(element).toHaveAccessibleDescription('Back.');
    });

    it('keeps the caller’s own ids, before its own, and leaves them when it drops', () => {
        const element = host();
        const own = document.createElement('span');
        own.id = 'caller-own';
        own.textContent = 'Own words.';
        document.body.appendChild(own);
        element.setAttribute('aria-describedby', 'caller-own');

        const description = attachDescription(element);
        description.set('Help.');
        expect(element.getAttribute('aria-describedby')).toBe(`caller-own ${spans()[0].id}`);
        expect(element).toHaveAccessibleDescription('Own words. Help.');
        description.set('Other help.');
        expect(element.getAttribute('aria-describedby')?.split(' ')[0], 'the caller’s id stays first').toBe('caller-own');

        description.drop();
        expect(element).toHaveAttribute('aria-describedby', 'caller-own');
        expect(element).toHaveAccessibleDescription('Own words.');
        expect(spans()).toHaveLength(0);
    });

    it('drop with nothing set does nothing, and twice is harmless', () => {
        const element = host();
        element.setAttribute('aria-describedby', 'caller-own');
        const description = attachDescription(element);
        description.drop();
        description.set('Help.');
        description.drop();
        description.drop();
        expect(element).toHaveAttribute('aria-describedby', 'caller-own');
        expect(spans()).toHaveLength(0);
    });

    it('two elements, two descriptions', () => {
        const a = host();
        const b = host();
        attachDescription(a).set('First.');
        attachDescription(b).set('Second.');
        expect(a).toHaveAccessibleDescription('First.');
        expect(b).toHaveAccessibleDescription('Second.');
        const ids = [...spans()].map((span) => span.id);
        expect(new Set(ids).size).toBe(2);
    });
});

describe('use:describedBy', () => {
    it('describes, follows its text, describes nothing on an empty or absent text, and goes on destroy', () => {
        const element = host();
        const action = describedBy(element, 'Help.');
        expect(element).toHaveAccessibleDescription('Help.');
        action.update('Other.');
        expect(element).toHaveAccessibleDescription('Other.');
        action.update(undefined);
        expect(element).not.toHaveAccessibleDescription();
        action.update('Again.');
        expect(spans()).toHaveLength(1);
        action.destroy();
        expect(element).not.toHaveAttribute('aria-describedby');
        expect(spans()).toHaveLength(0);
    });

    it('an absent text at first describes nothing', () => {
        const element = host();
        describedBy(element, undefined);
        expect(element).not.toHaveAccessibleDescription();
        expect(spans()).toHaveLength(0);
    });
});
