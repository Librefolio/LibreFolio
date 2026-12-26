/**
 * Publishes the site of the demo in its own repository, as one commit without a past: the recordings of old versions
 * would fill it. The address of the repository comes from outside; whoever runs this holds its key.
 *
 *     node frontend/scripts/demo/publish.mjs --to <repository> --version <app version> [--cloud https://…]   the whole site
 *     node frontend/scripts/demo/publish.mjs --to <repository> --links-only [--cloud https://…]   the «Cloud» link alone
 */
import {execFileSync} from 'node:child_process';
import {cpSync, existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {parseArgs} from 'node:util';

const BRANCH = 'main';
const LINKS = 'demo/links.json';

/**
 * The file the demo's bar reads at every visit.
 * @param {string | null} cloud The address «Cloud» opens; null for no link.
 */
export function linksText(cloud) {
    if (cloud === null) return '{}';
    if (!URL.canParse(cloud) || !cloud.startsWith('https://')) throw new Error(`«${cloud}» is not an https:// address`);
    return JSON.stringify({cloud});
}

/**
 * Stops when a file no visitor could do without is missing, or the recording is not whole. `version`: the one being published;
 * null when the site is out already and only its links change.
 */
export function publishable(/** @type {string} */ folder, /** @type {string | null} */ version) {
    const missing = ['200.html', '404.html', '.nojekyll', LINKS, 'demo/manifest.js', 'demo/recording.json'].filter((name) => !existsSync(path.join(folder, name)));
    if (missing.length > 0) throw new Error(`${folder} is not a whole site of the demo, it lacks ${missing.join(', ')}: make it with ./dev.py mkdocs demo`);
    if (version === null) return;
    const {missing: holes, versions} = JSON.parse(readFileSync(path.join(folder, 'demo/recording.json'), 'utf8'));
    if (holes.length > 0) throw new Error(`Parts of the demo are missing, a visitor would find them: ${holes.join(', ')}`);
    if (versions.join() !== version) throw new Error(`The demo was recorded by ${versions.join(' and ')}, not by ${version}: record it again`);
}

function publish(/** @type {string} */ site, /** @type {{to: string, cloud: string | null, version: string | null}} */ {to, cloud, version}) {
    const links = linksText(cloud);
    const linksOnly = version === null;
    if (!linksOnly) publishable(site, version);
    const work = mkdtempSync(path.join(tmpdir(), 'lf-demo-publish-'));
    const git = (/** @type {string[]} */ ...args) => execFileSync('git', args, {cwd: work, stdio: ['ignore', 'inherit', 'inherit']});
    try {
        if (linksOnly) {
            git('clone', '--quiet', '--depth', '1', '--branch', BRANCH, to, '.');
            publishable(work, null);
        } else cpSync(site, work, {recursive: true});
        writeFileSync(path.join(work, LINKS), links);
        rmSync(path.join(work, '.git'), {recursive: true, force: true});
        git('init', '--quiet', '--initial-branch', BRANCH);
        git('add', '--all', '--force');
        git('commit', '--quiet', '--message', linksOnly ? 'The links of the demo' : 'The demo');
        git('push', '--quiet', '--force', to, BRANCH);
    } finally {
        rmSync(work, {recursive: true, force: true});
    }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
    const {values} = parseArgs({options: {to: {type: 'string'}, cloud: {type: 'string'}, version: {type: 'string'}, 'links-only': {type: 'boolean', default: false}}});
    try {
        if (!values.to) throw new Error('Say where: --to <repository>');
        if (!values.version && !values['links-only']) throw new Error('Say which version of the app: --version <version>');
        publish(path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../demo-site'), {to: values.to, cloud: values.cloud ?? null, version: values['links-only'] ? null : (values.version ?? null)});
        console.log(`✅ ${values['links-only'] ? 'The links are' : 'The demo is'} published`);
    } catch (error) {
        console.error(`❌ Nothing was published: ${error instanceof Error ? error.message : error}`);
        process.exitCode = 1;
    }
}
