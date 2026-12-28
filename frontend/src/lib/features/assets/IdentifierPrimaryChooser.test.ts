// @vitest-environment jsdom
/**
 * IdentifierPrimaryChooser — the label of where a code comes from, on the row it stands on (round 5, D5), component test.
 *
 * The label «already saved» is drawn on the selection's own tint, in the link's colour. On the chosen row the row takes
 * that tint too, and a row not chosen takes the panel's colour under the pointer: on both the link falls under 4.5:1 in
 * dark, so there the label is in the primary text. The same label in the list below, on the card, stays in the link's.
 *
 * Registered in `scripts/test_runner/_frontend_utility.py`, `front_component_unit` (action `component-unit`).
 */
import {afterEach, beforeAll, describe, expect, it} from 'vitest';
import {cleanup, fireEvent, render, screen, setupI18n} from '$test/component';
import IdentifierPrimaryChooser, {type IdentifierChoice} from './IdentifierPrimaryChooser.svelte';

const SAVED = 'XS0000000001';
const FROM_PROVIDER = 'XS0000000002';
const CHOICES: IdentifierChoice[] = [
    {value: SAVED, origin: 'stored'},
    {value: FROM_PROVIDER, origin: 'provider'},
];

/** The colour roles an element draws with, whatever the variant they wait for (`group-hover/…:text-lf-…`). */
const roles = (element: Element | null) => [...(element?.classList ?? [])].filter((name) => /(?:^|:)(?:bg|text)-lf-/.test(name));

/** A row of the group, by its code: whether it is the chosen one, and the colour roles of its label, the row's last element. */
function row(value: string) {
    const option = screen.getByTestId(`identifier-primary-chooser-option-${value}`);
    return {chosen: option.getAttribute('aria-checked') === 'true', label: roles(option.lastElementChild)};
}

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => cleanup());

describe('IdentifierPrimaryChooser — the origin label on its row', () => {
    it('«already saved» is in the link’s colour at rest, in the primary text under the pointer and once its row is the chosen one', async () => {
        render(IdentifierPrimaryChooser, {props: {choices: CHOICES, assetName: 'Alba bond', primary: FROM_PROVIDER}});

        expect(row(SAVED)).toEqual({chosen: false, label: ['bg-lf-selected', 'text-lf-link', 'group-hover/choice:text-lf-primary']});
        expect([...screen.getByTestId(`identifier-primary-chooser-option-${SAVED}`).classList], 'the pointer counts on the row itself, by its name').toContain('group/choice');
        expect(roles(screen.getByTestId('identifier-primary-chooser-alternates').lastElementChild), 'below the rows, on the card').toEqual(['bg-lf-selected', 'text-lf-link']);
        const provider = row(FROM_PROVIDER);
        expect(provider).toEqual({chosen: true, label: ['bg-lf-info-soft', 'text-lf-info-on-soft']});

        await fireEvent.click(screen.getByTestId(`identifier-primary-chooser-option-${SAVED}`));

        expect(row(SAVED)).toEqual({chosen: true, label: ['bg-lf-selected', 'text-lf-primary']});
        expect(row(FROM_PROVIDER), 'a label on an opaque tint of its own does not change').toEqual({chosen: false, label: provider.label});
    });
});
