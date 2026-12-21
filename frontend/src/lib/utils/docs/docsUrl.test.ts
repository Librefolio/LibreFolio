/**
 * docsUrl — the one way the app builds a link into the user guide: `/mkdocs/`, the language folder (none for English or
 * for no language), the page's path.
 */
import {describe, expect, it} from 'vitest';

import {docsUrl} from './docsUrl';

describe('docsUrl — the language folder', () => {
    it.each([
        ['en', '/mkdocs/user/installation/'],
        ['', '/mkdocs/user/installation/'],
        ['it', '/mkdocs/it/user/installation/'],
        ['fr', '/mkdocs/fr/user/installation/'],
        ['es', '/mkdocs/es/user/installation/'],
    ])('%j → %s', (lang, url) => {
        expect(docsUrl('user/installation/', lang)).toBe(url);
    });
});

describe('docsUrl — a path that already carries the mount is not doubled', () => {
    it.each([
        ['/user/x/', '/mkdocs/it/user/x/'],
        ['mkdocs/user/x/', '/mkdocs/it/user/x/'],
        ['/mkdocs/user/x/', '/mkdocs/it/user/x/'],
    ])('%s → %s', (path, url) => {
        expect(docsUrl(path, 'it')).toBe(url);
    });

    it('localizes a backend docs_url, and leaves it as it is in English', () => {
        expect(docsUrl('/mkdocs/user/x/', 'fr')).toBe('/mkdocs/fr/user/x/');
        expect(docsUrl('/mkdocs/user/x/', 'en')).toBe('/mkdocs/user/x/');
    });

    it('strips the prefix once', () => {
        expect(docsUrl('mkdocs/mkdocs/x/', 'en')).toBe('/mkdocs/mkdocs/x/');
    });
});

describe('docsUrl — the end of the path is the caller’s', () => {
    it.each([
        ['user/x', '/mkdocs/it/user/x'],
        ['user/x/', '/mkdocs/it/user/x/'],
        ['user/installation/#updating', '/mkdocs/it/user/installation/#updating'],
        ['user/x/#a', '/mkdocs/it/user/x/#a'],
        ['user/x#a', '/mkdocs/it/user/x#a'],
    ])('%s → %s', (path, url) => {
        expect(docsUrl(path, 'it')).toBe(url);
    });
});

describe('docsUrl — the guide’s home', () => {
    it.each(['', '/', 'mkdocs/', '/mkdocs/'])('path %j', (path) => {
        expect(docsUrl(path, 'en')).toBe('/mkdocs/');
        expect(docsUrl(path, 'it')).toBe('/mkdocs/it/');
    });
});
