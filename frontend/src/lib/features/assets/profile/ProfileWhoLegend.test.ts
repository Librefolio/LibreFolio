// @vitest-environment jsdom
/**
 * ProfileWhoLegend — the legend of a timeline of versions (GR-8, GR-D46): one for «Versions over time» and the history of a
 * datum. One entry for each sign, not for each source: two discs with two names would not say which is which.
 *
 * Pinned: an entry for a source, a hand and before the profile only when one of theirs is given (`data-who`); the names in a
 * row beside the sign, each with its code (`data-source`); the three signs differ by shape, not only by colour; the note, when
 * there is one. The words come from the caller (`versionAuthorName`, its own spec).
 */
import {afterEach, beforeAll, describe, expect, it} from 'vitest';

import {cleanup, render, screen, setupI18n} from '$test/component';
import ProfileWhoLegend from './ProfileWhoLegend.svelte';

const TEST_ID = 'legend-under-test';
const mount = (sources: string[], note?: string) => {
    render(ProfileWhoLegend, {props: {sources, name: (code: string) => `name of ${code}`, testId: TEST_ID, note}});
    return screen.getByTestId(TEST_ID);
};
const entry = (who: string) => screen.getByTestId(TEST_ID).querySelector<HTMLElement>(`[data-who="${who}"]`);
const entries = () => [...screen.getByTestId(TEST_ID).querySelectorAll<HTMLElement>('[data-who]')];
const namesIn = (element: HTMLElement | null) => [...(element?.querySelectorAll<HTMLElement>('[data-source]') ?? [])].map((name) => [name.dataset.source, name.textContent!.replace(/[,·]/g, '').trim()]);

beforeAll(async () => {
    await setupI18n('en');
});

afterEach(() => cleanup());

describe('ProfileWhoLegend', () => {
    it('has one entry for each sign, the names of the sources in a row beside the one they share', () => {
        mount(['legacy', 'justetf', 'user', 'borsa_italiana']);
        expect(
            entries()
                .map((element) => element.dataset.who)
                .sort(),
        ).toEqual(['before', 'hand', 'source']);
        expect(namesIn(entry('source'))).toEqual([
            ['justetf', 'name of justetf'],
            ['borsa_italiana', 'name of borsa_italiana'],
        ]);
        expect(namesIn(entry('hand'))).toEqual([['user', 'name of user']]);
        expect(namesIn(entry('before'))).toEqual([['legacy', 'name of legacy']]);
    });

    it('has only the signs that are drawn', () => {
        mount(['user']);
        expect(entries().map((element) => element.dataset.who)).toEqual(['hand']);
    });

    it('tells the three signs apart without their colours: a disc, a diamond, a hollow one', () => {
        mount(['justetf', 'user', 'legacy']);
        // The sign is what is left of an entry without its names, and without the classes that only give a colour role
        const shapes = entries().map((element) => {
            const sign = element.cloneNode(true) as HTMLElement;
            sign.querySelectorAll('[data-source]').forEach((name) => name.remove());
            expect(sign.querySelector('[aria-hidden="true"]'), 'the sign is for the eye: its words are the names').not.toBeNull();
            return sign.innerHTML.replace(/[\w-]*lf-[\w-]*|\b\w+-current\b|<!--.*?-->/g, '').replace(/\s+/g, ' ');
        });
        expect(new Set(shapes).size).toBe(3);
    });

    it('writes the note after the entries, when it is given one', () => {
        expect(mount(['user'], 'values in percent (fixture)')).toHaveTextContent('values in percent (fixture)');
        cleanup();
        expect(mount(['user']).textContent).not.toContain('fixture');
    });
});
