/**
 * @vitest-environment node
 *
 * The merge of the coverage reports (`scripts/js-coverage-report.js`). A category of unit tests lists every source, the
 * ones it never loads too, at zero; Vitest compiles those apart, and a Svelte component then has other branches. Merged
 * with the copy that ran, the copy at zero added branches no test can run: 2 173 on the measure of 25/12/2026.
 */
import {execFileSync} from 'node:child_process';
import {mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {afterEach, beforeEach, describe, expect, it} from 'vitest';

const SCRIPT = join(process.cwd(), 'scripts', 'js-coverage-report.js');
// Sources that exist, because the report reads them to draw its pages; their content plays no part.
const COMPONENT = 'src/app.html';
const NEVER_LOADED = 'src/app.css';

type Count = {covered: number; total: number};

const at = (column: number) => ({start: {line: 1, column}, end: {line: 1, column: column + 1}});

/** One file's coverage: a statement, and one `if` per column given; `hits` for the statement and for each `if`'s first arm. */
function fileCoverage(path: string, ifColumns: number[], hits: number) {
    return {
        path,
        statementMap: {'0': at(0)},
        fnMap: {},
        branchMap: Object.fromEntries(ifColumns.map((column, i) => [String(i), {loc: at(column), type: 'if', line: 1, locations: [at(column), at(column + 1)]}])),
        s: {'0': hits},
        f: {},
        b: Object.fromEntries(ifColumns.map((_, i) => [String(i), [hits, 0]])),
    };
}

describe('js-coverage-report', () => {
    let dir: string;

    beforeEach(() => {
        dir = mkdtempSync(join(tmpdir(), 'lf-js-coverage-report-'));
    });
    afterEach(() => {
        rmSync(dir, {recursive: true, force: true});
    });

    /** Merge one input directory per category and return the counts the script writes. */
    function merge(categories: Record<string, ReturnType<typeof fileCoverage>[]>): {branches: Count; statements: Count; files: {read: number; skipped: number}} {
        for (const [category, files] of Object.entries(categories)) {
            mkdirSync(join(dir, 'unit', category), {recursive: true});
            writeFileSync(join(dir, 'unit', category, 'coverage-final.json'), JSON.stringify(Object.fromEntries(files.map((file) => [file.path, file]))));
        }
        execFileSync(process.execPath, [SCRIPT, join(dir, 'out'), 'unit', join(dir, 'unit')], {stdio: 'pipe'});
        return JSON.parse(readFileSync(join(dir, 'out', 'summary.json'), 'utf-8'));
    }

    it.each([
        ['before', 'a-idle', 'b-loads'],
        ['after', 'b-idle', 'a-loads'],
    ])('a category that never loads a component, read %s the one that does, adds none of its own branches', (_, idle, loads) => {
        const counts = merge({[idle]: [fileCoverage(COMPONENT, [20, 30, 40], 0)], [loads]: [fileCoverage(COMPONENT, [2, 6], 3)]});

        expect(counts.branches, 'two `if`s ran, one arm each: the three at other positions are of the copy nobody ran').toEqual({covered: 2, total: 4});
        expect(counts.files, 'both categories were read').toEqual({read: 2, skipped: 0});
    });

    it('a file no category loads still counts, once, at zero', () => {
        const counts = merge({a: [fileCoverage(NEVER_LOADED, [2, 6], 0)], b: [fileCoverage(NEVER_LOADED, [20, 30, 40], 0)]});

        expect(counts.statements).toEqual({covered: 0, total: 1});
        expect(counts.branches, 'the first copy only').toEqual({covered: 0, total: 4});
    });

    it('two categories that load the same file add up', () => {
        const second = fileCoverage(COMPONENT, [2, 6], 0);
        second.s['0'] = 1;
        second.b['1'] = [0, 1];
        const counts = merge({a: [fileCoverage(COMPONENT, [2, 6], 1)], b: [second]});

        expect(counts.branches, 'the second category runs the arm the first one missed').toEqual({covered: 3, total: 4});
    });
});
