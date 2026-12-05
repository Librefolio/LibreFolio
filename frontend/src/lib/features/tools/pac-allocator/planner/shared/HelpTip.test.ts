// @vitest-environment jsdom
/**
 * HelpTip (R3/R4 of project 85, 67 BTN-1): the planner's ⓘ beside a field's `<label for>`, or a sign with no words.
 * Its name is «About {label}» (`common.aboutLabel`); its explanation is the description, never part of the name, so a
 * screen reader reads a short name and then the help. `spoken` replaces a `math` help in the description.
 */
import {get} from 'svelte/store';
import {beforeAll, afterEach, describe, expect, it} from 'vitest';
import {cleanup, render, screen, setupI18n} from '$test/component';
import {t} from '$lib/i18n';
import HelpTip from './HelpTip.svelte';

beforeAll(async () => {
    await setupI18n();
});

afterEach(cleanup);

const LABEL = 'Minimum purchase';
const HELP = 'Applies only if the plan buys on this route.';

describe('HelpTip', () => {
    it('is named «About {label}», with the help as its description and not in its name', () => {
        render(HelpTip, {label: LABEL, help: HELP, testid: 'h'});
        const tip = screen.getByTestId('h');
        expect(tip).toHaveAccessibleName(get(t)('common.aboutLabel', {values: {label: LABEL}}));
        expect(tip).toHaveAccessibleDescription(HELP);
        expect(tip.getAttribute('aria-label') ?? '').not.toContain(HELP);
    });

    it('describes a math help with its spoken words', () => {
        const spoken = 'The distance, in percentage points.';
        render(HelpTip, {label: LABEL, help: 'The distance $d = |w - t|$.', math: true, spoken, testid: 'h'});
        expect(screen.getByTestId('h')).toHaveAccessibleDescription(spoken);
    });
});
