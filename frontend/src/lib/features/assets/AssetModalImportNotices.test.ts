// @vitest-environment jsdom
/**
 * AssetModalImportNotices — the amber banner of the broker-import advisories of an asset being created. Component test
 * (Vitest + jsdom).
 *
 * A notice carries a plugin sentence (`reason`, in the plugin's language) and optionally a stable `reason_code`. The
 * banner shows the code's own translation (`assets.modal.importNotices.reasons.<code>`) and falls back to the plugin
 * sentence when the notice has no code or the catalogue has no key for it. Which words the translation holds is not
 * asserted: it is compared with the catalogue's own value for the key, after a control that the key exists.
 */
import {beforeAll, describe, expect, it} from 'vitest';
import {get} from 'svelte/store';
import {render, screen, within, setupI18n} from '$test/component';
import {t} from '$lib/i18n';
import AssetModalImportNotices from './AssetModalImportNotices.svelte';

const KEY = 'assets.modal.importNotices.reasons.maturity_detected';

beforeAll(async () => {
    await setupI18n();
});

function shown(reasons: Array<{reason: string; code: string | null}>): string[] {
    render(AssetModalImportNotices, {props: {groups: [{kind: 'maturity_suspected', reasons}]}});
    return within(screen.getByTestId('asset-import-notice'))
        .getAllByRole('listitem')
        .map((li) => li.textContent ?? '');
}

describe('AssetModalImportNotices — reason codes', () => {
    it('shows the translation of a known code, not the plugin sentence', () => {
        const translation = get(t)(KEY);
        expect(translation, 'the catalogue has the key').not.toBe(KEY);
        expect(shown([{reason: 'PLUGIN-SENTENCE', code: 'maturity_detected'}])).toEqual([translation]);
    });

    it('falls back to the plugin sentence for a code with no key', () => {
        expect(shown([{reason: 'PLUGIN-SENTENCE', code: 'probe_no_such_code'}])).toEqual(['PLUGIN-SENTENCE']);
    });

    it('shows the plugin sentence of a notice with no code', () => {
        expect(shown([{reason: 'PLUGIN-SENTENCE', code: null}])).toEqual(['PLUGIN-SENTENCE']);
    });
});
