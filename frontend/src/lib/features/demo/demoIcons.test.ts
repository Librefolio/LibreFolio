/**
 * The only images the public demo publishes (`scripts/demo/icons.mjs`): the invented drawings of the sample assets and of
 * the brokers of «Demo», known by their exact address. Any other icon is somebody's mark, or a file the site lacks.
 */
import {mkdtempSync, readdirSync, readFileSync, rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {afterEach, beforeEach, describe, expect, it} from 'vitest';
import {copyIcons, SAMPLE_ICONS, siteIcon} from '../../../../scripts/demo/icons.mjs';
import {scrub} from '../../../../scripts/demo/scrub.mjs';
import {leftovers, showcase} from '../../../../scripts/demo/showcase.mjs';

const uploaded = (id: string) => `/api/v1/uploads/file/${id}`;
const of = (owner: string) => SAMPLE_ICONS.find(({asset, broker}) => (asset ?? broker) === owner)!;
const HARBOURLANE = uploaded(of('Harbourlane Savings').id);
const APPLE = uploaded(of('Apple Inc.').id);
const HIDDEN = uploaded(of('Hidden Admin Broker').id);
const shown = (answer: unknown, route = '/api/v1/brokers') => showcase(scrub(route, answer));

describe('an icon of the demo', () => {
    it('is a file of the site, wherever its address is written', () => {
        const answer = {items: [{icon_url: HARBOURLANE}], by_asset: {7: {icon: APPLE}}, logos: [APPLE]};
        const clean = shown(answer);
        expect(clean).toEqual({items: [{icon_url: '/demo/icons/harbourlane.png'}], by_asset: {7: {icon: '/demo/icons/apple.png'}}, logos: ['/demo/icons/apple.png']});
        expect(leftovers(clean)).toEqual([]);
        expect(shown(clean), 'a second time changes nothing').toEqual(clean);
    });

    it('is no other: another upload, an address that only looks like one, a broker the demo never shows', () => {
        for (const other of [uploaded('d0000000-0000-5000-8000-000000000000'), `${HARBOURLANE}?img_preview=48x48`, `${HARBOURLANE}/`, HARBOURLANE.toUpperCase(), `https://example.com${HARBOURLANE}`, '/demo/icons/other.png', HIDDEN]) expect(shown({icon_url: other}), other).toEqual({icon_url: null});
    });

    it('that is not one of them stops the recording, if it is still there', () => {
        expect(leftovers({a: '/demo/icons/broker-hidden.png', b: HARBOURLANE, c: '/demo/icons/apple.png'})).toHaveLength(2);
    });
});

it('the list of the files holds the ones the site has: the others have no picture to show, nor a file to open', () => {
    const file = (id: string) => ({id, original_name: 'a', url: uploaded(id)});
    const sample = file('d0000000-0000-5000-8000-000000000000');
    const clean = shown({items: [file(of('Apple Inc.').id), sample, file(of('Hidden Admin Broker').id)]}, '/api/v1/uploads');
    expect(clean).toEqual({items: [{id: of('Apple Inc.').id, original_name: 'a', url: '/demo/icons/apple.png'}]});
});

it('the preview of a file has the drawing of the site, to see, to download and in small', () => {
    const {id} = of('Apple Inc.');
    const preview = (address: string) => ({preview_type: 'image', filename: 'apple.png', source_url: address, download_url: `${address}?download=true`, preview_url: `${address}?img_preview=1600x1600`});
    const icon = '/demo/icons/apple.png';
    expect(shown(preview(uploaded(id)), `/api/v1/uploads/${id}/preview`)).toMatchObject({source_url: icon, download_url: icon, preview_url: icon});
    const other = 'd0000000-0000-5000-8000-000000000000';
    expect(shown(preview(uploaded(other)), `/api/v1/uploads/${other}/preview`)).toMatchObject({source_url: null, download_url: null, preview_url: null});
});

describe('the site', () => {
    let folder: string;
    beforeEach(() => (folder = mkdtempSync(path.join(tmpdir(), 'lf-icons-'))));
    afterEach(() => rmSync(folder, {recursive: true, force: true}));

    it('has each drawing under the address of the answers, and not the one of the broker nobody sees', () => {
        copyIcons(folder);
        const files = readdirSync(path.join(folder, 'demo/icons'));
        expect(files.sort()).toEqual(
            SAMPLE_ICONS.flatMap(({id}) => siteIcon(uploaded(id)) ?? [])
                .map((address) => path.basename(address))
                .sort(),
        );
        expect(files).toHaveLength(SAMPLE_ICONS.length - 1);
        expect([...readFileSync(path.join(folder, 'demo/icons/apple.png')).subarray(1, 4)].map((code) => String.fromCharCode(code)).join('')).toBe('PNG');
    });

    it('is not made without one of them', () => {
        expect(() => copyIcons(folder, path.join(folder, 'nowhere'))).toThrow(/apple\.png/);
    });
});
