/**
 * The only images the public demo publishes: the invented drawings of the sample assets and of the brokers of «Demo».
 * The test database uploads them under the ids of the same list (`sample_icons.py`), so an address says which one it is.
 */
import {copyFileSync, mkdirSync, readFileSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const DRAWINGS = fileURLToPath(new URL('../../../backend/test_scripts/fixtures/sample_icons/', import.meta.url));

/** @type {Array<{id: string, file: string, asset?: string, broker?: string, in_the_demo?: boolean}>} */
export const SAMPLE_ICONS = JSON.parse(readFileSync(path.join(DRAWINGS, 'icons.json'), 'utf8'));

const PUBLISHED = SAMPLE_ICONS.filter(({in_the_demo}) => in_the_demo !== false);
const ON_THE_SITE = new Map(PUBLISHED.map(({id, file}) => [`/api/v1/uploads/file/${id}`, `/demo/icons/${file}`]));
const SITE_ICONS = new Set(ON_THE_SITE.values());

/**
 * Where the site has the icon of this address, exactly as the backend writes it or as the site does; null for any other.
 * @param {unknown} address
 * @returns {string | null}
 */
export function siteIcon(address) {
    if (typeof address !== 'string') return null;
    return SITE_ICONS.has(address) ? address : (ON_THE_SITE.get(address) ?? null);
}

/**
 * The list of the uploaded files with the ones the site has: the others have no picture to show, nor a file to open.
 * Any other answer is given back as it is.
 * @param {string} path
 * @param {any} answer
 * @returns {any}
 */
export function withoutFiles(path, answer) {
    if (path !== '/api/v1/uploads' || !Array.isArray(answer?.items)) return answer;
    return {...answer, items: answer.items.filter((/** @type {{url: unknown}} */ {url}) => siteIcon(url) !== null)};
}

/** Puts the drawings in the site; one that is not there stops it. */
export function copyIcons(/** @type {string} */ site, from = DRAWINGS) {
    const folder = path.join(site, 'demo/icons');
    mkdirSync(folder, {recursive: true});
    for (const {file} of PUBLISHED) copyFileSync(path.join(from, file), path.join(folder, file));
}
