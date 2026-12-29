/** The administration of the demo (`scripts/demo/adminAnswers.mjs`): who answers each of its questions, and the answers written by hand. */
import {readdirSync, readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {describe, expect, it} from 'vitest';
import {api} from '$lib/api/generated';
import english from '$lib/i18n/en.json';
import {pluginSettingsProblems} from '../../../../scripts/demo/checks.mjs';
import {asAdministrator, ASKED_AS_ADMIN, basketOf, NAMES, NEVER_ASKED, QUIET, WRITTEN, writtenAnswers} from '../../../../scripts/demo/adminAnswers.mjs';
import {scrub} from '../../../../scripts/demo/scrub.mjs';
import {leftovers, showcase} from '../../../../scripts/demo/showcase.mjs';
import {cutPeople, isAdminSave, PEOPLE, RUNS, VISITOR} from './demoAdmin';
import {quietAnswer} from './demoQuiet';

const BACKEND = fileURLToPath(new URL('../../../../../backend/app/', import.meta.url));
const source = (file: string) => readFileSync(`${BACKEND}${file}`, 'utf8');

const RECORDED_ON = '2026-03-01';
const VERSIONS = {app_version: '1.0.0', python_version: '3.13.0', backend_dependencies: [{name: 'fastapi', version: '1.0'}], frontend_dependencies: [{name: 'svelte', version: '5.0'}]};
const answers = writtenAnswers({recordedOn: RECORDED_ON, visitorId: 3, versions: VERSIONS});

/** The GET addresses whose handler asks for an administrator, read in the backend's own code: one written tomorrow is there too. */
function adminReads(): string[] {
    const found: string[] = [];
    for (const entry of readdirSync(`${BACKEND}api/v1`, {recursive: true}) as string[]) {
        if (!entry.endsWith('.py')) continue;
        const text = source(`api/v1/${entry}`);
        const prefixes = Object.fromEntries([...text.matchAll(/^(\w+) = APIRouter\(([^)]*)\)/gm)].map(([, name, args]) => [name, /prefix="([^"]*)"/.exec(args)?.[1] ?? '']));
        for (const [, router, path, args] of text.matchAll(/@(\w+)\.get\(\s*"([^"]*)"[\s\S]*?\n(?:async )?def \w+\(([\s\S]*?)\)(?: ->|:\n)/g)) {
            if (!args.includes('require_admin')) continue;
            found.push(`/api/v1${entry.startsWith('backup/') ? '/backup' : ''}${prefixes[router] ?? ''}${path}`.replaceAll(/\{\w+\}/g, '{id}'));
        }
    }
    return found.sort();
}

const endpointOf = (path: string) => {
    const fits = (one: string) => new RegExp(`^${one.replaceAll(/:[^/]+/g, '[^/]+')}$`).test(path);
    const named = (one: string) => one.split(':').length;
    return api.api.filter((one) => one.method === 'get' && fits(one.path)).sort((a, b) => named(a.path) - named(b.path))[0];
};

describe('who answers', () => {
    const reads = adminReads();

    it('finds the administration in the backend', () => {
        // Fewer would mean the search no longer reads the code.
        expect(reads.length).toBeGreaterThanOrEqual(18);
        expect(reads).toContain('/api/v1/users');
        expect(reads).toContain('/api/v1/backup/restore/status');
    });

    it('no address for administrators is left to «Demo», who would be refused', () => {
        const known = [...WRITTEN, ...ASKED_AS_ADMIN, ...QUIET, ...Object.keys(NEVER_ASKED)];
        expect(new Set(known).size).toBe(known.length);
        // An address in no list: write its answer, or record it as the administrator, or say why nobody asks it.
        expect(reads.filter((path) => !known.includes(path))).toEqual([]);
    });

    it('each list is of addresses the app has, and is found again by address', () => {
        for (const [basket, paths] of Object.entries({written: WRITTEN, admin: ASKED_AS_ADMIN, quiet: QUIET, never: Object.keys(NEVER_ASKED)})) {
            for (const path of paths) {
                const asked = path.replaceAll('{id}', '7');
                expect(endpointOf(asked), path).toBeDefined();
                expect(basketOf('GET', asked), path).toBe(basket);
            }
        }
    });

    it('what depends on the role is asked as «Demo», and so is every other question', () => {
        const byRole = ['brokers', 'brokers/1', 'brokers/1/access', 'brokers/1/summary', 'uploads', 'brokers/import/files', 'auth/me', 'portfolio/report', 'users/me', 'settings/user'];
        expect(byRole.map((path) => basketOf('GET', `/api/v1/${path}`))).toEqual(byRole.map(() => 'demo'));
        // The handlers that look at the role without asking for it: whoever adds one decides here.
        const byHand = (readdirSync(`${BACKEND}api/v1`, {recursive: true}) as string[]).filter((entry) => entry.endsWith('.py') && /(?:current_)?user\.is_superuser/.test(source(`api/v1/${entry}`)));
        expect(byHand.sort()).toEqual(['auth.py', 'brokers/access.py', 'brokers/crud.py', 'brokers/files.py', 'brokers/guards.py', 'brokers/lookup.py', 'settings.py', 'system/block.py', 'system/latest_release.py', 'uploads.py', 'user_limit.py', 'users.py']);
    });

    it('a write has no basket', () => {
        expect(basketOf('POST', '/api/v1/users')).toBe('demo');
        expect(basketOf('PATCH', '/api/v1/settings/global')).toBe('demo');
    });
});

describe('the answers written by hand', () => {
    const entries = Object.entries(answers);

    it('there is one for each address, and for each of the other four people', () => {
        expect(new Set(entries.map(([path]) => path.replace(/\/\d+\//, '/{id}/')))).toEqual(new Set(WRITTEN));
        expect(entries.filter(([path]) => path.endsWith('/deletion-preview'))).toHaveLength(4);
    });

    it.each(entries)('%s: the app accepts it', (path, answer) => {
        const parsed = endpointOf(path).response.safeParse(answer);
        expect(parsed.success ? [] : parsed.error.issues).toEqual([]);
    });

    it('the quiet ones too', () => {
        for (const path of QUIET) expect(endpointOf(path).response.safeParse(quietAnswer('GET', path, null)).success, path).toBe(true);
    });

    it.each(entries)('%s: nothing to clean in it', (path, answer) => {
        expect(leftovers(answer)).toEqual([]);
        expect(showcase(scrub(path, answer))).toEqual(answer);
    });

    it('they follow the day of the recording and nothing else', () => {
        expect(writtenAnswers({recordedOn: RECORDED_ON, visitorId: 3, versions: VERSIONS})).toEqual(answers);
        // Older than the day in every time zone, but the end of an invitation.
        const moments = JSON.stringify(answers).match(/"(?!expires_at)\w+":"\d{4}-\d\d-\d\dT[^"]+"/g) ?? [];
        expect(moments.length).toBeGreaterThan(10);
        for (const one of moments) expect(one.slice(one.indexOf(':') + 2, -1) < `${RECORDED_ON}T00:00:00Z`, one).toBe(true);
    });

    it('of the computer they say «Linux», of the app its versions', () => {
        const told = {...VERSIONS, os_name: 'Plan9', os_version: '7.3.11-machine', platform: 'Plan9-7.3.11', deployment_mode: 'local', written_tomorrow: '/srv/someone'};
        expect(writtenAnswers({recordedOn: RECORDED_ON, visitorId: 3, versions: told})['/api/v1/system/info']).toEqual({...VERSIONS, os_name: 'Linux', os_version: '', platform: 'Linux', deployment_mode: 'docker'});
    });

    it('five people, two of them administrators, whoever «Demo» is in the database', () => {
        for (const visitorId of [1, 3, 5, 42]) {
            const {items} = writtenAnswers({recordedOn: RECORDED_ON, visitorId, versions: VERSIONS})['/api/v1/users'];
            expect(items.map(({username}: {username: string}) => username).sort()).toEqual([...NAMES].sort());
            expect(new Set(items.map(({id}: {id: number}) => id)).size).toBe(5);
            expect(items.find(({username}: {username: string}) => username === VISITOR).id).toBe(visitorId);
            expect(items.flatMap((one: {username: string; is_superuser: boolean}) => (one.is_superuser ? [one.username] : [])).sort()).toEqual(['Charlie', 'Demo']);
            for (const {email} of items) expect(email).toMatch(/@example\.com$/);
        }
    });

    it('the settings are those of a new install, with registrations by invitation', () => {
        const defaults = /GLOBAL_SETTINGS_DEFAULTS[^=]*=\s*\{([\s\S]*?)\n\}/.exec(source('schemas/settings.py'))?.[1] ?? '';
        const keys = [...defaults.matchAll(/^ {4}"(\w+)": /gm)].map(([, key]) => key);
        expect(keys.length).toBeGreaterThan(15);
        const {items} = answers['/api/v1/settings/global'];
        expect(items.map(({key}: {key: string}) => key).sort()).toEqual(keys.filter((key) => key !== 'password_login').sort());
        expect(items.find(({key}: {key: string}) => key === 'registration_mode').value).toBe('invite');
    });

    it('the scheduler last ran when its log says, job by job', () => {
        const {entries} = answers['/api/v1/settings/scheduler/log'] as {entries: {ts: string; job: string; status: string}[]};
        const state = answers['/api/v1/settings/scheduler/state'];
        const jobs = [...new Set(entries.map(({job}) => job))];
        expect(jobs.sort(), 'the page says when these two last ran').toEqual(['current_price', 'history_sync']);
        for (const job of jobs) {
            const [newest] = entries.filter((one) => one.job === job).sort((a, b) => b.ts.localeCompare(a.ts));
            expect(state[job], job).toMatchObject({last_run_at: newest.ts, last_status: newest.status, consecutive_failures: 0, retry_at: null, next_attempt_at: null});
        }
        expect(state.profile_read, 'no run of it in the log').toMatchObject({last_run_at: null, last_status: null, consecutive_failures: 0});
        const {items} = answers['/api/v1/settings/global'] as {items: {key: string; value: string}[]};
        expect(state.scheduler_timezone).toBe(items.find(({key}) => key === 'scheduler_timezone')?.value);
    });

    it('every check has its sentence, and none asks for attention', () => {
        const sentence = (key: string) => key.split('.').reduce<unknown>((node, part) => (node as Record<string, unknown> | undefined)?.[part], english);
        const {items, notices} = answers['/api/v1/security/checks'];
        expect(notices).toEqual([]);
        for (const {i18n_key, severity} of [...items, ...answers['/api/v1/email/status'].checks]) {
            expect(severity, i18n_key).toBe('ok');
            expect(sentence(i18n_key), i18n_key).toEqual(expect.any(String));
            // It would be read with its braces.
            expect(sentence(i18n_key), i18n_key).not.toMatch(/\{\w+\}/);
        }
    });

    it('the figures of the space agree with each other and with the copies', () => {
        const space = answers['/api/v1/backup/instance/storage'];
        const {items} = answers['/api/v1/backup/instance/jobs'];
        expect(space.database_bytes + space.uploads_bytes + space.broker_reports_bytes + space.backups_bytes + space.other_bytes).toBe(space.data_bytes);
        expect(items.reduce((sum: number, {file_size}: {file_size: number}) => sum + file_size, 0)).toBe(space.backups_bytes);
        for (const {content_bytes, content_parts} of items) expect(Object.values(content_parts as Record<string, number>).reduce((sum, one) => sum + one, 0)).toBe(content_bytes);
        expect(space.volume_total_bytes).toBeNull();
    });

    it('nothing of them is a code, a link or an address one could use', () => {
        const text = JSON.stringify(answers);
        expect(text).not.toMatch(/https?:|\/invite|[0-9a-f]{32}/i);
        for (const [address] of text.matchAll(/[\w.]+@[\w.]+/g)) expect(address).toMatch(/@example\.com$/);
    });
});

describe('the search of people, cut from the whole list', () => {
    const search = (query: string) => (cutPeople(answers[PEOPLE], new URLSearchParams(query)) as {items: {username: string}[]}).items;

    it('by name, without the ones already on the broker', () => {
        expect(search('q=').map(({username}) => username)).toEqual(['Alice', 'Bob', 'Carol', 'Charlie', 'Demo']);
        expect(search('q=&exclude_broker_id=1').map(({username}) => username)).toEqual(['Alice', 'Bob', 'Carol', 'Charlie']);
        expect(search('q=CAR&exclude_broker_id=1').map(({username}) => username)).toEqual(['Carol']);
        expect(search('q=nobody')).toEqual([]);
    });

    it('the addresses only of the administrators, when they are asked for', () => {
        expect(Object.keys(search('q=alice')[0]).sort()).toEqual(['avatar_url', 'id', 'username']);
        expect(search('admins=true')).toEqual([expect.objectContaining({username: 'Charlie', is_admin: true, email: 'charlie@example.com'}), expect.objectContaining({username: 'Demo', is_admin: true})]);
    });

    it('both free questions are recorded whole', () => {
        expect(WRITTEN).toContain(PEOPLE);
        expect(WRITTEN).toContain(RUNS);
    });
});

it('the visitor is shown as an administrator, and nothing else of the answer changes', () => {
    const me = {user: {id: 3, username: 'someone', is_superuser: false}, session: {kind: 'password'}};
    expect(asAdministrator('/api/v1/auth/me', me)).toEqual({...me, user: {...me.user, is_superuser: true}});
    expect(me.user.is_superuser).toBe(false);
    expect(asAdministrator('/api/v1/users', me)).toBe(me);
    expect(asAdministrator('/api/v1/auth/me', undefined)).toBeUndefined();
});

it('the caches keep their names, but for the supplier some are of', () => {
    const files = (readdirSync(BACKEND, {recursive: true}) as string[]).filter((entry) => entry.endsWith('.py'));
    const names = [...new Set(files.flatMap((entry) => [...source(entry).matchAll(/get_ttl_cache\(\s*"(\w+)"/g)].map(([, name]) => name)))];
    expect(names.length).toBeGreaterThan(10);
    const items = names.map((name) => ({name, current_size: 0, maxsize: 1, ttl_seconds: 1}));
    const shown = showcase(scrub('/api/v1/settings/cache/status', {items}));
    expect(leftovers(shown)).toEqual([]);
    const after: string[] = shown.items.map(({name}: {name: string}) => name);
    // The page makes a row of each name: two alike would stop it.
    expect(new Set(after).size).toBe(names.length);
    expect(after).toContain('portfolio_wac');
    expect(after).toContain('simulated_chart');
});

describe('the settings of the plugins, read as an administrator', () => {
    const plain = {key: 'calls_per_day', secret: false, default: 100, value: 100, is_set: false, source: 'default', locked: false, env_variable: null, updated_at: null};
    const secret = {key: 'api_key', secret: true, default: null, value: null, is_set: false, source: 'none', locked: false, env_variable: null, updated_at: null};
    const problems = (...fields: object[]) => pluginSettingsProblems({plugins: [{plugin_code: 'ecb', description: 'Rates', fields}]});

    it('pass when everything is as installed', () => {
        expect(problems(plain, secret)).toEqual([]);
        expect(pluginSettingsProblems({plugins: []})).toEqual([]);
    });

    it.each([
        ['a value written in the app', {...plain, value: 7, is_set: true, source: 'db', updated_at: '2026-01-01T00:00:00Z'}, 'ecb.calls_per_day: a value is saved, it is not its default'],
        ['the default, saved', {...plain, is_set: true, source: 'db'}, 'ecb.calls_per_day: a value is saved'],
        ['a value of the environment', {...plain, value: 7, is_set: true, source: 'env', locked: true, env_variable: 'X'}, 'ecb.calls_per_day: an environment variable sets it, a value is saved, it is not its default'],
        ['a secret that is set', {...secret, is_set: true, source: 'db'}, 'ecb.api_key: a value is saved'],
        ['a secret that is shown', {...secret, value: 'hush'}, 'ecb.api_key: a secret is in the answer, it is not its default'],
    ])('%s is named, never written', (_name, field, problem) => {
        expect(problems(secret, plain, field)).toEqual([problem]);
    });

    it('an environment variable is not named even in a text', () => {
        expect(problems({...plain, description: 'Set LIBREFOLIO_ECB_KEY'})).toEqual(['an environment variable is named']);
    });
});

it('knows the saves of an administrator from the others', () => {
    for (const path of ['settings/global/bulk', 'settings/cache/clear', 'settings/plugins/yfinance', 'users', 'users/2', 'users/invites', 'backup/instance', 'backup/restore/upload', 'security/notices/seen', 'email/test']) expect(isAdminSave('POST', `/api/v1/${path}`), path).toBe(true);
    for (const path of ['settings/user', 'brokers/1/access', 'transactions', 'uploads', 'auth/logout', 'email/password-reset']) expect(isAdminSave('POST', `/api/v1/${path}`), path).toBe(false);
    expect(isAdminSave('GET', '/api/v1/users')).toBe(false);
});
