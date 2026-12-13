// @vitest-environment jsdom
/**
 * AssetEnricherSources (82 ENR-LINK): the asset's enrichers in priority order, each with a link to its page on the source.
 *
 * Pinned through the contract (test ids, `data-*`, link attributes), never through translated text:
 * - the rows follow the key order of `enrichers.config`, published as `data-position` 1, 2, 3…;
 * - a row's name comes from the enrichers' catalogue; a code the catalogue does not hold shows the code;
 * - a row with a page has one link with the exact `href`, a new tab, `noopener noreferrer`, `data-has-page="true"`;
 *   a row without one (no entry, `page_urls` missing or null, an empty address) has no link and `data-has-page="false"`;
 * - no enricher (`null`, `config: {}`, `config: null`) draws nothing;
 * - a failed catalogue read still draws the rows, named by their codes.
 *
 * How it is tested: the real component and `profileSources`, real i18n; `$lib/api` mocked, because the catalogue's
 * answer is the subject. The session cache of `profileSources` is cleared between tests.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

vi.mock('$lib/api', () => ({
    zodiosApi: {
        list_enrichers_api_v1_assets_enrichers_get: vi.fn(),
    },
}));

import {tick} from 'svelte';
import {cleanup, render, screen, setupI18n, waitFor, within} from '$test/component';
import {zodiosApi} from '$lib/api';
import {clearProfileSources} from '$lib/features/assets/profile/profileSources';
import AssetEnricherSources from './AssetEnricherSources.svelte';

const listEnrichers = vi.mocked(zodiosApi.list_enrichers_api_v1_assets_enrichers_get as never as ReturnType<typeof vi.fn>);

/** The catalogue answers with these enrichers, by code and name. */
function catalogue(entries: Record<string, string>) {
    listEnrichers.mockResolvedValue({enrichers: Object.entries(entries).map(([code, name]) => ({code, name, icon: null})), default_order: {}});
}

const BI_URL = 'https://www.borsaitaliana.it/borsa/etf/scheda/IE00BK5BQT80.html';
const JUSTETF_URL = 'https://www.justetf.com/en/etf-profile.html?isin=IE00BK5BQT80';

type Enrichers = {config?: Record<string, unknown> | null; page_urls?: Record<string, string> | null} | null;

function mount(enrichers: Enrichers) {
    return render(AssetEnricherSources, {props: {enrichers}});
}

const root = () => screen.queryByTestId('asset-enricher-sources');
const rows = () => within(screen.getByTestId('asset-enricher-sources')).getAllByTestId(/^asset-enricher-source-(?!link-)/);
const row = (code: string) => screen.getByTestId(`asset-enricher-source-${code}`);
const link = (code: string) => screen.queryByTestId(`asset-enricher-source-link-${code}`);
/** The name a row shows: the one text that is neither the position, the tile, nor the link or its absence. */
const shownName = (code: string, name: string) => within(row(code)).queryByText(name, {exact: true});

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    clearProfileSources();
    listEnrichers.mockReset();
    catalogue({borsa_italiana: 'Borsa Italiana', justetf: 'justETF', esma: 'ESMA FIRDS'});
});

afterEach(() => {
    cleanup();
});

describe('the order', () => {
    it('follows the key order of config, positions 1, 2, 3', async () => {
        mount({config: {borsa_italiana: {}, justetf: {}, esma: {}}, page_urls: {borsa_italiana: BI_URL, justetf: JUSTETF_URL}});

        const drawn = rows();
        expect(drawn.map((element) => element.dataset.code)).toEqual(['borsa_italiana', 'justetf', 'esma']);
        expect(drawn.map((element) => element.dataset.position)).toEqual(['1', '2', '3']);
    });

    it('follows config, not page_urls nor the catalogue, when they disagree', async () => {
        mount({config: {esma: {}, justetf: {}, borsa_italiana: {}}, page_urls: {borsa_italiana: BI_URL, justetf: JUSTETF_URL}});

        const drawn = rows();
        expect(drawn.map((element) => element.dataset.code)).toEqual(['esma', 'justetf', 'borsa_italiana']);
        expect(drawn.map((element) => element.dataset.position)).toEqual(['1', '2', '3']);
    });
});

describe('the names', () => {
    it('come from the catalogue; a code it does not hold shows its code', async () => {
        mount({config: {justetf: {}, mystery_source: {}}, page_urls: {}});

        // Barrier: the catalogue has arrived (a known name replaced its code) before the unknown one is judged
        await waitFor(() => expect(shownName('justetf', 'justETF')).not.toBeNull());
        expect(shownName('justetf', 'justetf'), 'the known code is no longer shown as its code').toBeNull();
        expect(shownName('mystery_source', 'mystery_source')).not.toBeNull();
        expect(listEnrichers).toHaveBeenCalledTimes(1);
    });

    it('a failed catalogue read still draws the rows, named by their codes', async () => {
        listEnrichers.mockRejectedValue(new Error('catalogue down'));
        mount({config: {borsa_italiana: {}, justetf: {}}, page_urls: {justetf: JUSTETF_URL}});

        // Barrier: the read was made and its failure has reached the component
        await waitFor(() => expect(listEnrichers).toHaveBeenCalledTimes(1));
        await (listEnrichers.mock.results[0].value as Promise<unknown>).catch(() => undefined);
        await tick();

        expect(rows().map((element) => element.dataset.code)).toEqual(['borsa_italiana', 'justetf']);
        expect(shownName('borsa_italiana', 'borsa_italiana')).not.toBeNull();
        expect(shownName('justetf', 'justetf')).not.toBeNull();
        expect(link('justetf'), 'the page is still offered').toHaveAttribute('href', JUSTETF_URL);
    });
});

describe('the links', () => {
    it('a row with a page has the exact link, in a new tab, noopener noreferrer', async () => {
        mount({config: {borsa_italiana: {}, justetf: {}, esma: {}}, page_urls: {borsa_italiana: BI_URL, justetf: JUSTETF_URL}});

        for (const [code, url] of [
            ['borsa_italiana', BI_URL],
            ['justetf', JUSTETF_URL],
        ]) {
            expect(row(code)).toHaveAttribute('data-has-page', 'true');
            const anchor = link(code);
            expect(anchor, code).not.toBeNull();
            expect(anchor!.tagName).toBe('A');
            expect(anchor).toHaveAttribute('href', url);
            expect(anchor).toHaveAttribute('target', '_blank');
            const rel = (anchor!.getAttribute('rel') ?? '').split(/\s+/);
            expect(rel).toEqual(expect.arrayContaining(['noopener', 'noreferrer']));
            expect(row(code).contains(anchor), 'the link sits in its own row').toBe(true);
        }

        expect(row('esma')).toHaveAttribute('data-has-page', 'false');
        expect(link('esma')).toBeNull();
        expect(row('esma').querySelector('a')).toBeNull();
    });

    it.each([
        ['missing', {config: {justetf: {}, esma: {}}}],
        ['null', {config: {justetf: {}, esma: {}}, page_urls: null}],
        ['an empty address', {config: {justetf: {}, esma: {}}, page_urls: {justetf: ''}}],
    ])('page_urls %s: no row has a link', async (_label, enrichers) => {
        mount(enrichers as Enrichers);

        // Presence barrier: the rows are drawn before their links are judged absent
        expect(rows()).toHaveLength(2);
        for (const code of ['justetf', 'esma']) {
            expect(row(code)).toHaveAttribute('data-has-page', 'false');
            expect(link(code)).toBeNull();
            expect(row(code).querySelector('a')).toBeNull();
        }
    });
});

describe('nothing to show', () => {
    it.each([
        ['null', null],
        ['config {}', {config: {}, page_urls: {justetf: JUSTETF_URL}}],
        ['config null', {config: null, page_urls: null}],
        ['no config', {}],
    ])('enrichers %s: nothing is drawn', async (_label, enrichers) => {
        const {container} = mount(enrichers as Enrichers);
        // Let the catalogue arrive too: a late answer must not draw a section either
        await waitFor(() => expect(listEnrichers).toHaveBeenCalled());
        await tick();

        expect(root()).toBeNull();
        expect(container.querySelector('[data-testid^="asset-enricher-source"]')).toBeNull();
    });
});
