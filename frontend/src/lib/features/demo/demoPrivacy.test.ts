/** The site of the demo says nothing of the computer it was made on (`scripts/demo/privacy.mjs`). The computer here is invented. */
import {mkdirSync, mkdtempSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {gzipSync} from 'node:zlib';
import {afterEach, beforeEach, describe, expect, it} from 'vitest';
import {writtenAnswers} from '../../../../scripts/demo/adminAnswers.mjs';
import {marksOf, privacyProblems, thisComputer} from '../../../../scripts/demo/privacy.mjs';

const COMPUTER = {user: 'zelda', home: '/home/zelda', host: 'attic-box', system: 'Linux', kernel: '9.8.7-custom1', addresses: ['203.0.113.45', '172.17.0.1', '2001:db8::7'], folders: ['/srv/finance/data']};

let site: string;
beforeEach(() => {
    site = mkdtempSync(path.join(tmpdir(), 'lf-privacy-'));
    mkdirSync(path.join(site, 'demo/answers'), {recursive: true});
    mkdirSync(path.join(site, '_app'));
    write('index.html', '<title>LibreFolio</title>');
    write('_app/app.js', 'const os="Linux",version="1.98.7",mark="arc",path="M10.1.2.3";');
    answer('clean', {name: 'Apple Inc.', email: 'demo@example.com', platform: 'Linux'});
});
afterEach(() => rmSync(site, {recursive: true, force: true}));

const write = (name: string, content: string | Uint8Array) => writeFileSync(path.join(site, name), content);
const answer = (name: string, body: unknown) => write(`demo/answers/${name}.json.gz`, gzipSync(JSON.stringify(body)));
const problems = (computer: Partial<typeof COMPUTER> = {}, appTexts = '') => privacyProblems(site, marksOf({...COMPUTER, ...computer}, appTexts).marks);

describe('a site is stopped', () => {
    it('never when there is nothing to say of the computer: «Linux» is not a mark', () => {
        expect(problems()).toEqual([]);
    });

    it.each([
        ['the home folder', '/home/zelda/notes.txt'],
        ['a folder of the app', '/srv/finance/data/custom-uploads'],
        ['the version of the system', 'Linux-9.8.7-custom1-x86_64'],
        ['the version of the system', '9.8.7-custom1'],
        ['a network address of this computer', 'http://203.0.113.45:6040'],
        ['a network address of this computer', '[2001:db8::7]'],
        ['an address of a private network', '192.168.4.20'],
        ['the name of the user', 'made by Zelda'],
        ['the name of the computer', 'attic-box'],
    ])('by %s in a compressed answer, and the value is not repeated', (what, value) => {
        answer('told', {detail: {source: value}});
        write('demo/manifest.js', 'globalThis.x={"answers":{"GET /api/v1/system/info":"told.json.gz"}}');
        const found = problems();
        expect(found).toContain(`demo/answers/told.json.gz (GET /api/v1/system/info): ${what}`);
        expect(found.join()).not.toContain(value);
    });

    it.each(['index.html', '_app/app.js', '_app/picture.png', 'demo/recording.json', 'demo/refusals.js'])('whatever the file: %s', (name) => {
        write(name, 'x /home/zelda/build y');
        expect(problems()).toContain(`${name}: the home folder`);
    });

    it('by a path however it is written: in an address, in a JSON text, in the name of a file', () => {
        answer('address', {url: 'file=%2Fhome%2Fzelda%2Fa'});
        expect(problems()).toContain('demo/answers/address.json.gz: the home folder');
        write('_app/windows.js', JSON.stringify({at: 'C:\\Users\\Zoë\\app'}));
        expect(problems({home: 'C:\\Users\\Zoë'})).toContain('_app/windows.js: the home folder');
        write('demo/zelda.json', '{}');
        expect(problems()).toContain('demo/zelda.json: the name of the user');
    });
});

describe('no false alarm', () => {
    it('of a name in the code of the app: only a path says it there', () => {
        write('_app/app.js', 'zelda("attic-box")');
        expect(problems()).toEqual([]);
    });

    it.each(['al', 'root', 'runner', 'linux', 'Demo', 'alice'])('of the user «%s», too short or common, and it is said', (user) => {
        answer('told', {text: `${user} and /${user}/`, name: user});
        const computer = {...COMPUTER, user, home: '/root'};
        expect(privacyProblems(site, marksOf(computer).marks)).toEqual([]);
        expect(marksOf(computer).skipped).toEqual([expect.stringContaining('the home folder'), expect.stringContaining('the name of the user')]);
    });

    it('of a name that is a word of the app, but where it can only be a name', () => {
        answer('text', {hint: 'A mark on the chart', note: 'remark'});
        expect(problems({user: 'mark'})).toHaveLength(1);
        expect(problems({user: 'mark'}, 'Put a mark')).toEqual([]);
        for (const [name, value] of Object.entries({whole: 'mark', step: '/data/mark/file', login: 'mark@attic', at: 'ssh me@mark'})) {
            answer('told', {value});
            expect(problems({user: 'mark'}, 'Put a mark'), name).toEqual(['demo/answers/told.json.gz: the name of the user']);
        }
    });

    it('of a name inside another word, or of a version that looks like the system', () => {
        answer('text', {link: 'zeldastar', file: 'attic-boxes', versions: ['9.8.70', '25.1.0', '19.8.7-custom1']});
        expect(problems()).toEqual([]);
        // A kernel that is only numbers counts beside the name of its system.
        expect(problems({system: 'Darwin', kernel: '25.1.0'})).toEqual([]);
        answer('told', {platform: 'Darwin-25.1.0-arm64'});
        expect(problems({system: 'Darwin', kernel: '25.1.0'})).toEqual(['demo/answers/told.json.gz: the version of the system']);
    });

    it('of the address every Docker has, when it is not in an answer', () => {
        write('_app/app.js', '"172.17.0.1"');
        expect(problems()).toEqual([]);
    });
});

it('reads this computer when it is asked, and the written answers are clean of it', () => {
    const computer = thisComputer(['/srv/finance/data']);
    expect(computer.folders).toEqual(['/srv/finance/data']);
    for (const one of [computer.user, computer.home, computer.host, computer.kernel]) expect(one.length).toBeGreaterThan(0);
    answer('written', writtenAnswers({recordedOn: '2026-03-01', visitorId: 1, versions: {app_version: '1.0.0', python_version: '3.13.0', backend_dependencies: [], frontend_dependencies: []}}));
    expect(privacyProblems(site, marksOf(computer).marks)).toEqual([]);
    answer('told', {os_version: computer.kernel, platform: `${computer.system}-${computer.kernel}`});
    expect(privacyProblems(site, marksOf(computer).marks)).toEqual(['demo/answers/told.json.gz: the version of the system']);
});
