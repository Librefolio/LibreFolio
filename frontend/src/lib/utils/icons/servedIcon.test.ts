/**
 * servedIcon — the way back from the address the instance serves an icon at to the one the user wrote (PV-I4).
 *
 * The twin of `original_icon_url` (`backend/app/services/icons/signing.py`): the cases are the backend's, so the two
 * cannot drift without a red.
 */

import {describe, expect, it} from 'vitest';

import {originalIconUrl} from './servedIcon';

const ADDRESS = 'https://logo.example.org/a b/ètf.png?size=64';

/** base64url without padding, as the backend writes a token. */
function encode(address: string): string {
    return Buffer.from(address, 'utf-8').toString('base64url');
}

function served(address: string): string {
    return `/api/v1/icons/${encode(address)}.c2lnbmF0dXJl`;
}

describe('originalIconUrl', () => {
    it.each([null, undefined, '', 'data:image/png;base64,AAAA', '/api/v1/uploads/file/3', '/icons/asset-types/other.png', '/icons/caffè.png', ADDRESS, 'not an address'])('leaves what is not a served address as it is: %s', (value) => {
        expect(originalIconUrl(value)).toBe(value);
    });

    it('reads the address back from a served one, without checking the signature', () => {
        expect(originalIconUrl(served(ADDRESS))).toBe(ADDRESS);
        expect(originalIconUrl(`/api/v1/icons/${encode(ADDRESS)}.wrong`)).toBe(ADDRESS);
    });

    it('reads the absolute form, as «copy image address» gives it', () => {
        for (const origin of ['https://folio.example', 'http://192.168.1.5:6040', 'HTTPS://Folio.example']) {
            expect(originalIconUrl(`${origin}${served(ADDRESS)}`), origin).toBe(ADDRESS);
        }
    });

    it('drops the query or fragment the page asked the picture with', () => {
        expect(originalIconUrl(`${served(ADDRESS)}?img_preview=64x64`)).toBe(ADDRESS);
        expect(originalIconUrl(`https://folio.example${served(ADDRESS)}#x`)).toBe(ADDRESS);
    });

    it('ignores blanks around a served address', () => {
        expect(originalIconUrl(`  ${served(ADDRESS)} \n`)).toBe(ADDRESS);
    });

    it('follows an address served more than once back to the first', () => {
        let value = ADDRESS;
        for (const origin of ['https://folio.example', 'http://192.168.1.5:6040', 'https://folio.example']) {
            value = `${origin}${served(value)}`;
            expect(originalIconUrl(value)).toBe(ADDRESS);
        }
    });

    it.each(['/api/v1/icons/', '/api/v1/icons/!!!.x', '/api/v1/icons/_w.x', '/api/v1/icons/è.x', '/api/v1/icons/abc', 'https://folio.example/api/v1/icons/!!!.x', 'https://[bad/x'])('leaves alone what it cannot read: %s', (value) => {
        expect(originalIconUrl(value)).toBe(value);
    });
});
